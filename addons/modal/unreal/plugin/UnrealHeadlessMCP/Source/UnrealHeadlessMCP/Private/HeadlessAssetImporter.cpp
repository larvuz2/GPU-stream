/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 *
 * This file incorporates work covered by the following copyright and
 * permission notice:
 *
 *   MIT License
 *
 *   Copyright (c) 2026 ue5-headless-mcp Contributors
 *
 *   Permission is hereby granted, free of charge, to any person obtaining a copy
 *   of this software and associated documentation files (the "Software"), to deal
 *   in the Software without restriction, including without limitation the rights
 *   to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
 *   copies of the Software, and to permit persons to whom the Software is
 *   furnished to do so, subject to the following conditions:
 *
 *   The above copyright notice and this permission notice shall be included in all
 *   copies or substantial portions of the Software.
 *
 *   THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
 *   IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
 *   FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
 *   AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
 *   LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
 *   OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
 *   SOFTWARE.
 */

/**
 * The importers behind `headless_import_asset`, `headless_apply_scene`'s `source_file` and `skybox_file`, and
 * `headless_upsert_actor`'s `source_file`.
 *
 * Every public entry point first confines what it is given (`HeadlessConfinement.h`): the file must lie in the
 * workspace and the destination under `/Game/`. A `.glb` is read by the binary glTF reader here, which builds one
 * static mesh from every triangle primitive and its first embedded base color texture. The reader takes the file as
 * untrusted: every chunk, buffer view, and accessor is bounded by the bytes that hold it in 64-bit arithmetic, an
 * accessor's elements must fit its buffer view, and every index must name a vertex of its own primitive, so a
 * malformed file answers an error rather than reading past its buffer, looping, or tripping an engine check.
 * Pictures are decoded with ImageWrapper, and any other extension goes to Unreal's own importers
 * (`UAssetImportTask`, Interchange or FBX), save glTF. Interchange imports a well-formed `.glb` under `-nullrhi`,
 * but its glTF reader (`GLTF::FFileReader::ReadFile`) ended the daemon with SIGSEGV on a `.glb` whose BIN chunk
 * declares 0xFFFFFFF0 bytes (5.9.0-61469031), so a `.glb` stays with this reader, which a corpus of malformed files
 * passes, and a `.gltf`, which Interchange's same reader would take, is refused.
 */

#include "HeadlessAssetImporter.h"
#include "HeadlessConfinement.h"
#include "HeadlessProceduralBuilder.h"

#include "AssetImportTask.h"
#include "AssetToolsModule.h"
#include "Engine/StaticMesh.h"
#include "Engine/Texture2D.h"
#include "IAssetTools.h"
#include "IImageWrapper.h"
#include "IImageWrapperModule.h"
#include "Materials/Material.h"
#include "Materials/MaterialExpressionMultiply.h"
#include "Materials/MaterialExpressionScalarParameter.h"
#include "Materials/MaterialExpressionTextureSampleParameter2D.h"
#include "Materials/MaterialExpressionVectorParameter.h"
#include "Materials/MaterialInstanceConstant.h"
#include "MeshDescription.h"
#include "Misc/FileHelper.h"
#include "Misc/PackageName.h"
#include "Misc/Paths.h"
#include "Modules/ModuleManager.h"
#include "PhysicsEngine/BodySetup.h"
#include "Serialization/JsonReader.h"
#include "Serialization/JsonSerializer.h"
#include "StaticMeshAttributes.h"
#include "UObject/Package.h"
#include "UObject/SavePackage.h"

namespace UE::UnrealHeadlessMCP
{
	namespace
	{
		FString SanitizeAssetName(const FString& RawName, const FString& Fallback)
		{
			FString Out;
			Out.Reserve(RawName.Len());
			for (TCHAR C : RawName)
			{
				if (FChar::IsAlnum(C) || C == TEXT('_'))
				{
					Out.AppendChar(C);
				}
				else if (C == TEXT('-') || C == TEXT(' ') || C == TEXT('.'))
				{
					Out.AppendChar(TEXT('_'));
				}
			}
			if (Out.IsEmpty() || FChar::IsDigit(Out[0]))
			{
				Out = Fallback + (Out.IsEmpty() ? TEXT("") : (TEXT("_") + Out));
			}
			return Out;
		}

		FString NormalizeDestFolder(const FString& RawFolder)
		{
			FString Folder = RawFolder.IsEmpty() ? TEXT("/Game/Generated") : RawFolder;
			if (!Folder.StartsWith(TEXT("/")))
			{
				Folder = TEXT("/Game/") + Folder;
			}
			while (Folder.EndsWith(TEXT("/")) && Folder.Len() > 1)
			{
				Folder.LeftChopInline(1);
			}
			return Folder;
		}

		bool SavePackageObject(UPackage* Package, UObject* Asset)
		{
			if (!Package || !Asset)
			{
				return false;
			}
			Package->MarkPackageDirty();
			FString Filename;
			if (!FPackageName::TryConvertLongPackageNameToFilename(Package->GetName(), Filename, FPackageName::GetAssetPackageExtension()))
			{
				return false;
			}
			FSavePackageArgs SaveArgs;
			SaveArgs.TopLevelFlags = RF_Public | RF_Standalone;
			SaveArgs.SaveFlags = SAVE_NoError;
			return UPackage::SavePackage(Package, Asset, *Filename, SaveArgs);
		}

		// glTF 2.0 right-handed Y-up meters -> Unreal Engine left-handed Z-up centimeters
		FORCEINLINE FVector3f ConvertGltfPositionToUE(const FVector3f& P, float ScaleCm)
		{
			return FVector3f(P.Z * ScaleCm, P.X * ScaleCm, P.Y * ScaleCm);
		}

		FORCEINLINE FVector3f ConvertGltfNormalToUE(const FVector3f& N)
		{
			return FVector3f(N.Z, N.X, N.Y).GetSafeNormal(1e-6f, FVector3f::UpVector);
		}

		struct FGltfAccessorView
		{
			const uint8* Data = nullptr;
			int32 Count = 0;
			int32 Stride = 0;
			int32 ComponentType = 0; // 5121=u8, 5123=u16, 5125=u32, 5126=f32
			int32 Components = 0;
		};

		/** A whole number field of a glTF object in [0, Max], where it is one; JSON numbers are doubles. */
		bool ReadIndexField(const TSharedPtr<FJsonObject>& Obj, const TCHAR* Field, int64 Max, int64& Out)
		{
			double Value = 0.0;
			if (!Obj.IsValid() || !Obj->TryGetNumberField(Field, Value) || !FMath::IsFinite(Value) || Value < 0.0
				|| Value > static_cast<double>(Max) || Value != FMath::FloorToDouble(Value))
			{
				return false;
			}
			Out = static_cast<int64>(Value);
			return true;
		}

		/** The same, where a missing field reads as `Default` and a present one must be valid. */
		bool ReadOptionalIndexField(const TSharedPtr<FJsonObject>& Obj, const TCHAR* Field, int64 Max, int64 Default, int64& Out)
		{
			if (!Obj.IsValid() || !Obj->HasField(Field))
			{
				Out = Default;
				return true;
			}
			return ReadIndexField(Obj, Field, Max, Out);
		}

		int32 GetComponentByteSize(int32 ComponentType)
		{
			switch (ComponentType)
			{
			case 5120:
			case 5121: return 1;
			case 5122:
			case 5123: return 2;
			case 5125:
			case 5126: return 4;
			default:   return 0;
			}
		}

		int32 GetTypeComponentCount(const FString& TypeStr)
		{
			if (TypeStr == TEXT("SCALAR")) return 1;
			if (TypeStr == TEXT("VEC2"))   return 2;
			if (TypeStr == TEXT("VEC3"))   return 3;
			if (TypeStr == TEXT("VEC4"))   return 4;
			return 0;
		}

		bool ResolveGltfAccessor(
			const TSharedPtr<FJsonObject>& Root,
			const uint8* BinData,
			int64 BinLen,
			int64 AccessorIndex,
			FGltfAccessorView& OutView)
		{
			const TArray<TSharedPtr<FJsonValue>>* Accessors = nullptr;
			const TArray<TSharedPtr<FJsonValue>>* BufferViews = nullptr;
			if (!Root->TryGetArrayField(TEXT("accessors"), Accessors) || !Root->TryGetArrayField(TEXT("bufferViews"), BufferViews))
			{
				return false;
			}
			if (AccessorIndex < 0 || AccessorIndex >= Accessors->Num() || !(*Accessors)[AccessorIndex].IsValid())
			{
				return false;
			}
			const TSharedPtr<FJsonObject> Acc = (*Accessors)[AccessorIndex]->AsObject();
			if (!Acc.IsValid())
			{
				return false;
			}

			int64 BufferViewIdx = -1;
			int64 Count = 0;
			int64 CompType = 0;
			int64 AccByteOffset = 0;
			FString TypeStr;
			if (!ReadIndexField(Acc, TEXT("bufferView"), MAX_int32, BufferViewIdx)
				|| !ReadIndexField(Acc, TEXT("count"), BinLen, Count)
				|| !ReadIndexField(Acc, TEXT("componentType"), MAX_int32, CompType)
				|| !Acc->TryGetStringField(TEXT("type"), TypeStr)
				|| !ReadOptionalIndexField(Acc, TEXT("byteOffset"), BinLen, 0, AccByteOffset))
			{
				return false;
			}

			if (BufferViewIdx >= BufferViews->Num() || !(*BufferViews)[BufferViewIdx].IsValid())
			{
				return false;
			}
			const TSharedPtr<FJsonObject> BV = (*BufferViews)[BufferViewIdx]->AsObject();
			if (!BV.IsValid())
			{
				return false;
			}

			int64 BvOffset = 0;
			int64 BvLength = 0;
			int64 BvStride = 0;
			if (!ReadOptionalIndexField(BV, TEXT("byteOffset"), BinLen, 0, BvOffset)
				|| !ReadIndexField(BV, TEXT("byteLength"), BinLen, BvLength)
				|| !ReadOptionalIndexField(BV, TEXT("byteStride"), 252, 0, BvStride))
			{
				return false;
			}

			const int64 CompSize = GetComponentByteSize(static_cast<int32>(CompType));
			const int64 NumComps = GetTypeComponentCount(TypeStr);
			if (CompSize <= 0 || NumComps <= 0 || Count <= 0)
			{
				return false;
			}

			const int64 TightStride = CompSize * NumComps;
			const int64 FinalStride = (BvStride > 0) ? BvStride : TightStride;
			if (FinalStride < TightStride || BvOffset + BvLength > BinLen)
			{
				return false;
			}
			// The accessor's last element must end within its buffer view, which ends within the binary chunk
			const int64 AccessorEnd = AccByteOffset + FinalStride * (Count - 1) + TightStride;
			if (AccessorEnd > BvLength)
			{
				return false;
			}

			OutView.Data = BinData + BvOffset + AccByteOffset;
			OutView.Count = static_cast<int32>(Count);
			OutView.Stride = static_cast<int32>(FinalStride);
			OutView.ComponentType = static_cast<int32>(CompType);
			OutView.Components = static_cast<int32>(NumComps);
			return true;
		}

		uint32 ReadScalarIndex(const FGltfAccessorView& View, int32 i)
		{
			const uint8* Ptr = View.Data + static_cast<SIZE_T>(i) * View.Stride;
			if (View.ComponentType == 5121) return *Ptr;
			if (View.ComponentType == 5123)
			{
				uint16 Val = 0;
				FMemory::Memcpy(&Val, Ptr, sizeof(uint16));
				return Val;
			}
			if (View.ComponentType == 5125)
			{
				uint32 Val = 0;
				FMemory::Memcpy(&Val, Ptr, sizeof(uint32));
				return Val;
			}
			return 0;
		}

		FVector3f ReadVec3f(const FGltfAccessorView& View, int32 i)
		{
			const uint8* Ptr = View.Data + static_cast<SIZE_T>(i) * View.Stride;
			float F[3] = { 0.0f, 0.0f, 0.0f };
			FMemory::Memcpy(F, Ptr, sizeof(float) * 3);
			return FVector3f(F[0], F[1], F[2]);
		}

		FVector2f ReadVec2f(const FGltfAccessorView& View, int32 i)
		{
			const uint8* Ptr = View.Data + static_cast<SIZE_T>(i) * View.Stride;
			float F[2] = { 0.0f, 0.0f };
			FMemory::Memcpy(F, Ptr, sizeof(float) * 2);
			return FVector2f(F[0], F[1]);
		}

		// Extracts the first embedded picture of a GLB (its first image held in a buffer view), if there is one
		bool ExtractFirstEmbeddedTexture(
			const TSharedPtr<FJsonObject>& Root,
			const uint8* BinData,
			int64 BinLen,
			TArray<uint8>& OutBytes)
		{
			const TArray<TSharedPtr<FJsonValue>>* Images = nullptr;
			const TArray<TSharedPtr<FJsonValue>>* BufferViews = nullptr;
			if (!Root->TryGetArrayField(TEXT("images"), Images) || !Root->TryGetArrayField(TEXT("bufferViews"), BufferViews))
			{
				return false;
			}
			for (const TSharedPtr<FJsonValue>& ImgVal : *Images)
			{
				const TSharedPtr<FJsonObject> ImgObj = ImgVal.IsValid() ? ImgVal->AsObject() : nullptr;
				int64 BvIdx = -1;
				if (!ReadIndexField(ImgObj, TEXT("bufferView"), MAX_int32, BvIdx) || BvIdx >= BufferViews->Num() || !(*BufferViews)[BvIdx].IsValid())
				{
					continue;
				}
				const TSharedPtr<FJsonObject> BV = (*BufferViews)[BvIdx]->AsObject();
				int64 Offset = 0;
				int64 Length = 0;
				if (ReadOptionalIndexField(BV, TEXT("byteOffset"), BinLen, 0, Offset) && ReadIndexField(BV, TEXT("byteLength"), BinLen, Length)
					&& Length > 0 && Offset + Length <= BinLen)
				{
					OutBytes.SetNumUninitialized(static_cast<int32>(Length));
					FMemory::Memcpy(OutBytes.GetData(), BinData + Offset, Length);
					return true;
				}
			}
			return false;
		}
	}

	UMaterial* GetOrCreateTexturedPBRMaterial(bool bForceRebuild)
	{
		const FString PackagePath = TEXT("/Game/Materials/M_HeadlessTexturedPBR");
		const FString ObjectPath = TEXT("/Game/Materials/M_HeadlessTexturedPBR.M_HeadlessTexturedPBR");
		if (!bForceRebuild)
		{
			if (UMaterial* Existing = LoadObject<UMaterial>(nullptr, *ObjectPath))
			{
				return Existing;
			}
		}

		UPackage* Package = CreatePackage(*PackagePath);
		Package->FullyLoad();

		UMaterial* Mat = NewObject<UMaterial>(Package, TEXT("M_HeadlessTexturedPBR"), RF_Public | RF_Standalone);
		UMaterialEditorOnlyData* EditorData = Mat->GetEditorOnlyData();

		auto* TexParam = NewObject<UMaterialExpressionTextureSampleParameter2D>(Mat);
		TexParam->ParameterName = TEXT("BaseColorTexture");
		TexParam->Texture = LoadObject<UTexture2D>(nullptr, TEXT("/Engine/EngineResources/WhiteSquareTexture.WhiteSquareTexture"));
		EditorData->ExpressionCollection.Expressions.Add(TexParam);

		auto* TintParam = NewObject<UMaterialExpressionVectorParameter>(Mat);
		TintParam->ParameterName = TEXT("BaseColor");
		TintParam->DefaultValue = FLinearColor::White;
		EditorData->ExpressionCollection.Expressions.Add(TintParam);

		auto* MulBase = NewObject<UMaterialExpressionMultiply>(Mat);
		MulBase->A.Expression = TexParam;
		MulBase->B.Expression = TintParam;
		EditorData->ExpressionCollection.Expressions.Add(MulBase);
		EditorData->BaseColor.Expression = MulBase;

		auto* EmissiveParam = NewObject<UMaterialExpressionVectorParameter>(Mat);
		EmissiveParam->ParameterName = TEXT("EmissiveColor");
		EmissiveParam->DefaultValue = FLinearColor::Black;
		EditorData->ExpressionCollection.Expressions.Add(EmissiveParam);
		EditorData->EmissiveColor.Expression = EmissiveParam;

		auto* MetallicParam = NewObject<UMaterialExpressionScalarParameter>(Mat);
		MetallicParam->ParameterName = TEXT("Metallic");
		MetallicParam->DefaultValue = 0.05f;
		EditorData->ExpressionCollection.Expressions.Add(MetallicParam);
		EditorData->Metallic.Expression = MetallicParam;

		auto* RoughnessParam = NewObject<UMaterialExpressionScalarParameter>(Mat);
		RoughnessParam->ParameterName = TEXT("Roughness");
		RoughnessParam->DefaultValue = 0.55f;
		EditorData->ExpressionCollection.Expressions.Add(RoughnessParam);
		EditorData->Roughness.Expression = RoughnessParam;

		Mat->PreEditChange(nullptr);
		Mat->PostEditChange();
		SavePackageObject(Package, Mat);
		return Mat;
	}

	UMaterial* GetOrCreateSkyboxMaterial(bool bForceRebuild)
	{
		const FString PackagePath = TEXT("/Game/Materials/M_HeadlessSkybox");
		const FString ObjectPath = TEXT("/Game/Materials/M_HeadlessSkybox.M_HeadlessSkybox");
		if (!bForceRebuild)
		{
			if (UMaterial* Existing = LoadObject<UMaterial>(nullptr, *ObjectPath))
			{
				return Existing;
			}
		}

		UPackage* Package = CreatePackage(*PackagePath);
		Package->FullyLoad();

		UMaterial* Mat = NewObject<UMaterial>(Package, TEXT("M_HeadlessSkybox"), RF_Public | RF_Standalone);
		Mat->SetShadingModel(MSM_Unlit);
		Mat->TwoSided = true;
		UMaterialEditorOnlyData* EditorData = Mat->GetEditorOnlyData();

		auto* TexParam = NewObject<UMaterialExpressionTextureSampleParameter2D>(Mat);
		TexParam->ParameterName = TEXT("SkyboxTexture");
		TexParam->Texture = LoadObject<UTexture2D>(nullptr, TEXT("/Engine/EngineResources/WhiteSquareTexture.WhiteSquareTexture"));
		EditorData->ExpressionCollection.Expressions.Add(TexParam);

		auto* ExposureParam = NewObject<UMaterialExpressionScalarParameter>(Mat);
		ExposureParam->ParameterName = TEXT("Exposure");
		ExposureParam->DefaultValue = 1.0f;
		EditorData->ExpressionCollection.Expressions.Add(ExposureParam);

		auto* MulEmissive = NewObject<UMaterialExpressionMultiply>(Mat);
		MulEmissive->A.Expression = TexParam;
		MulEmissive->B.Expression = ExposureParam;
		EditorData->ExpressionCollection.Expressions.Add(MulEmissive);
		EditorData->EmissiveColor.Expression = MulEmissive;

		Mat->PreEditChange(nullptr);
		Mat->PostEditChange();
		SavePackageObject(Package, Mat);
		return Mat;
	}

	UTexture2D* ImportTextureFromBytes(
		const TArray<uint8>& ImageBytes,
		const FString& DestFolder,
		const FString& AssetName,
		bool bSRGB,
		FString& OutError)
	{
		if (ImageBytes.IsEmpty())
		{
			OutError = TEXT("Image buffer is empty.");
			return nullptr;
		}

		IImageWrapperModule& ImageWrapperModule = FModuleManager::LoadModuleChecked<IImageWrapperModule>(TEXT("ImageWrapper"));
		const EImageFormat Format = ImageWrapperModule.DetectImageFormat(ImageBytes.GetData(), ImageBytes.Num());
		if (Format == EImageFormat::Invalid)
		{
			OutError = TEXT("Unsupported or unrecognized image format (expected PNG/JPEG/BMP/TGA).");
			return nullptr;
		}

		TSharedPtr<IImageWrapper> Wrapper = ImageWrapperModule.CreateImageWrapper(Format);
		if (!Wrapper.IsValid() || !Wrapper->SetCompressed(ImageBytes.GetData(), ImageBytes.Num()))
		{
			OutError = TEXT("Failed to decode compressed image header.");
			return nullptr;
		}

		TArray<uint8> RawBGRA;
		if (!Wrapper->GetRaw(ERGBFormat::BGRA, 8, RawBGRA))
		{
			OutError = TEXT("Failed to decompress image pixels to BGRA8.");
			return nullptr;
		}

		const int32 Width = Wrapper->GetWidth();
		const int32 Height = Wrapper->GetHeight();
		FString SafeFolder;
		if (!ConfineGamePackage(NormalizeDestFolder(DestFolder), SafeFolder, OutError))
		{
			return nullptr;
		}
		const FString SafeName = SanitizeAssetName(AssetName, TEXT("T_Generated"));
		const FString PackagePath = SafeFolder / SafeName;

		UPackage* Package = CreatePackage(*PackagePath);
		Package->FullyLoad();

		UTexture2D* Tex = NewObject<UTexture2D>(Package, *SafeName, RF_Public | RF_Standalone);
		Tex->SRGB = bSRGB;
		Tex->CompressionSettings = TC_Default;
		Tex->MipGenSettings = TMGS_FromTextureGroup;
		Tex->Source.Init(Width, Height, 1, 1, TSF_BGRA8, RawBGRA.GetData());
		Tex->UpdateResource();
		Tex->PostEditChange();

		if (!SavePackageObject(Package, Tex))
		{
			OutError = FString::Printf(TEXT("Failed to save texture package: %s"), *PackagePath);
			return nullptr;
		}

		return Tex;
	}

	FImportedAssetResult ImportTextureFromFile(
		const FString& FilePath,
		const FString& DestFolder,
		const FString& AssetName,
		bool bSRGB)
	{
		FImportedAssetResult Result;
		FString Confined;
		if (!ConfineFile(FilePath, Confined, Result.Error))
		{
			return Result;
		}
		TArray<uint8> Bytes;
		if (!FFileHelper::LoadFileToArray(Bytes, *Confined))
		{
			Result.Error = FString::Printf(TEXT("Could not read image file: %s"), *FilePath);
			return Result;
		}

		const FString FinalName = AssetName.IsEmpty() ? FPaths::GetBaseFilename(FilePath) : AssetName;
		UTexture2D* Tex = ImportTextureFromBytes(Bytes, DestFolder, FinalName, bSRGB, Result.Error);
		if (!Tex)
		{
			return Result;
		}

		Result.bSuccess = true;
		Result.AssetPath = Tex->GetPathName();
		Result.AssetType = TEXT("Texture2D");
		return Result;
	}

	FImportedAssetResult ImportGlbStaticMesh(
		const FString& FilePath,
		const FString& DestFolder,
		const FString& AssetName,
		float UniformScale,
		bool bBuildCollision)
	{
		FImportedAssetResult Result;

		FString Confined;
		FString SafeFolder;
		if (!ConfineFile(FilePath, Confined, Result.Error) || !ConfineGamePackage(NormalizeDestFolder(DestFolder), SafeFolder, Result.Error))
		{
			return Result;
		}
		TArray<uint8> FileBytes;
		if (!FFileHelper::LoadFileToArray(FileBytes, *Confined))
		{
			Result.Error = FString::Printf(TEXT("Could not read GLB file: %s"), *FilePath);
			return Result;
		}
		if (FileBytes.Num() < 20)
		{
			Result.Error = TEXT("GLB file is too small to contain a valid header.");
			return Result;
		}

		uint32 Magic = 0, Version = 0, TotalLength = 0;
		FMemory::Memcpy(&Magic, FileBytes.GetData() + 0, 4);
		FMemory::Memcpy(&Version, FileBytes.GetData() + 4, 4);
		FMemory::Memcpy(&TotalLength, FileBytes.GetData() + 8, 4);
		if (Magic != 0x46546C67 || Version != 2) // "glTF"
		{
			Result.Error = TEXT("Invalid GLB header (expected glTF 2.0 binary magic 0x46546C67).");
			return Result;
		}

		FString JsonText;
		const uint8* BinData = nullptr;
		int64 BinLen = 0;

		// Each chunk is 8 bytes of length and type, then its bytes, which must lie within the file
		const int64 FileLen = FileBytes.Num();
		int64 Offset = 12;
		while (Offset + 8 <= FileLen)
		{
			uint32 ChunkLen = 0, ChunkType = 0;
			FMemory::Memcpy(&ChunkLen, FileBytes.GetData() + Offset, 4);
			FMemory::Memcpy(&ChunkType, FileBytes.GetData() + Offset + 4, 4);
			Offset += 8;
			if (static_cast<int64>(ChunkLen) > FileLen - Offset)
			{
				Result.Error = TEXT("GLB chunk runs past the end of the file.");
				return Result;
			}
			if (ChunkType == 0x4E4F534A && JsonText.IsEmpty()) // "JSON"
			{
				FUTF8ToTCHAR Conv(reinterpret_cast<const ANSICHAR*>(FileBytes.GetData() + Offset), static_cast<int32>(ChunkLen));
				JsonText = FString(Conv.Length(), Conv.Get());
			}
			else if (ChunkType == 0x004E4942 && !BinData) // "BIN\0"
			{
				BinData = FileBytes.GetData() + Offset;
				BinLen = ChunkLen;
			}
			Offset += ChunkLen;
		}

		if (JsonText.IsEmpty() || !BinData || BinLen <= 0)
		{
			Result.Error = TEXT("GLB is missing required JSON or BIN chunk.");
			return Result;
		}

		TSharedPtr<FJsonObject> Root;
		const TSharedRef<TJsonReader<>> Reader = TJsonReaderFactory<>::Create(JsonText);
		if (!FJsonSerializer::Deserialize(Reader, Root) || !Root.IsValid())
		{
			Result.Error = TEXT("Failed to parse glTF JSON chunk.");
			return Result;
		}

		const TArray<TSharedPtr<FJsonValue>>* Meshes = nullptr;
		if (!Root->TryGetArrayField(TEXT("meshes"), Meshes) || !Meshes || Meshes->IsEmpty())
		{
			Result.Error = TEXT("GLB contains no meshes.");
			return Result;
		}

		// Accumulate all mesh primitives into one clean UE StaticMesh
		TArray<FVector3f> AllPositions;
		TArray<FVector3f> AllNormals;
		TArray<FVector2f> AllUVs;
		TArray<FIntVector> AllTris;
		bool bHasSourceNormals = true;

		const float ScaleCm = 100.0f * FMath::Max(UniformScale, 0.001f);

		for (const TSharedPtr<FJsonValue>& MeshVal : *Meshes)
		{
			const TSharedPtr<FJsonObject> MeshObj = MeshVal.IsValid() ? MeshVal->AsObject() : nullptr;
			const TArray<TSharedPtr<FJsonValue>>* Prims = nullptr;
			if (!MeshObj.IsValid() || !MeshObj->TryGetArrayField(TEXT("primitives"), Prims) || !Prims)
			{
				continue;
			}

			for (const TSharedPtr<FJsonValue>& PrimVal : *Prims)
			{
				const TSharedPtr<FJsonObject> Prim = PrimVal.IsValid() ? PrimVal->AsObject() : nullptr;
				const TSharedPtr<FJsonObject>* AttrsObj = nullptr;
				if (!Prim.IsValid() || !Prim->TryGetObjectField(TEXT("attributes"), AttrsObj) || !AttrsObj || !AttrsObj->IsValid())
				{
					continue;
				}

				int64 PosIdx = -1;
				if (!ReadIndexField(*AttrsObj, TEXT("POSITION"), MAX_int32, PosIdx))
				{
					continue;
				}

				FGltfAccessorView PosView;
				if (!ResolveGltfAccessor(Root, BinData, BinLen, PosIdx, PosView) || PosView.ComponentType != 5126 || PosView.Components != 3)
				{
					continue;
				}

				FGltfAccessorView NormView;
				int64 NormIdx = -1;
				const bool bPrimHasNorm = ReadIndexField(*AttrsObj, TEXT("NORMAL"), MAX_int32, NormIdx)
					&& ResolveGltfAccessor(Root, BinData, BinLen, NormIdx, NormView)
					&& NormView.ComponentType == 5126 && NormView.Components == 3 && NormView.Count == PosView.Count;
				if (!bPrimHasNorm)
				{
					bHasSourceNormals = false;
				}

				FGltfAccessorView UvView;
				int64 UvIdx = -1;
				const bool bPrimHasUv = ReadIndexField(*AttrsObj, TEXT("TEXCOORD_0"), MAX_int32, UvIdx)
					&& ResolveGltfAccessor(Root, BinData, BinLen, UvIdx, UvView)
					&& UvView.ComponentType == 5126 && UvView.Components == 2 && UvView.Count == PosView.Count;

				const int32 BaseVert = AllPositions.Num();
				AllPositions.Reserve(BaseVert + PosView.Count);
				AllNormals.Reserve(BaseVert + PosView.Count);
				AllUVs.Reserve(BaseVert + PosView.Count);

				for (int32 i = 0; i < PosView.Count; ++i)
				{
					AllPositions.Add(ConvertGltfPositionToUE(ReadVec3f(PosView, i), ScaleCm));
					AllNormals.Add(bPrimHasNorm ? ConvertGltfNormalToUE(ReadVec3f(NormView, i)) : FVector3f::UpVector);
					AllUVs.Add(bPrimHasUv ? ReadVec2f(UvView, i) : FVector2f::ZeroVector);
				}

				int64 IndicesIdx = -1;
				if (Prim->HasField(TEXT("indices")))
				{
					FGltfAccessorView IdxView;
					if (!ReadIndexField(Prim, TEXT("indices"), MAX_int32, IndicesIdx) || !ResolveGltfAccessor(Root, BinData, BinLen, IndicesIdx, IdxView)
						|| IdxView.Components != 1 || (IdxView.ComponentType != 5121 && IdxView.ComponentType != 5123 && IdxView.ComponentType != 5125))
					{
						Result.Error = TEXT("GLB has a primitive whose indices are not an accessor of unsigned integers within its buffer.");
						return Result;
					}
					// Each index names a vertex of this primitive, compared unsigned before it is offset into the whole mesh
					const uint32 PrimVerts = static_cast<uint32>(PosView.Count);
					for (int32 t = 0; t + 2 < IdxView.Count; t += 3)
					{
						const uint32 A = ReadScalarIndex(IdxView, t + 0);
						const uint32 B = ReadScalarIndex(IdxView, t + 1);
						const uint32 C = ReadScalarIndex(IdxView, t + 2);
						if (A >= PrimVerts || B >= PrimVerts || C >= PrimVerts)
						{
							Result.Error = FString::Printf(TEXT("GLB has an index past its primitive's %u vertices."), PrimVerts);
							return Result;
						}
						// Swapping the second and third converts glTF's counterclockwise right-handed winding to Unreal's
						AllTris.Add(FIntVector(BaseVert + static_cast<int32>(A), BaseVert + static_cast<int32>(C), BaseVert + static_cast<int32>(B)));
					}
				}
				else
				{
					for (int32 t = 0; t + 2 < PosView.Count; t += 3)
					{
						AllTris.Add(FIntVector(BaseVert + t, BaseVert + t + 2, BaseVert + t + 1));
					}
				}
			}
		}

		if (AllPositions.IsEmpty() || AllTris.IsEmpty())
		{
			Result.Error = TEXT("GLB contained no valid triangle geometry.");
			return Result;
		}

		// Compute area-weighted smooth normals if source GLB omitted NORMAL attributes
		if (!bHasSourceNormals)
		{
			AllNormals.Init(FVector3f::ZeroVector, AllPositions.Num());
			for (const FIntVector& T : AllTris)
			{
				const FVector3f N = FVector3f::CrossProduct(
					AllPositions[T.Z] - AllPositions[T.X],
					AllPositions[T.Y] - AllPositions[T.X]);
				AllNormals[T.X] += N;
				AllNormals[T.Y] += N;
				AllNormals[T.Z] += N;
			}
			for (FVector3f& N : AllNormals)
			{
				N = N.GetSafeNormal(1e-6f, FVector3f::UpVector);
			}
		}

		const FString BaseName = AssetName.IsEmpty() ? FPaths::GetBaseFilename(FilePath) : AssetName;
		const FString SafeName = SanitizeAssetName(BaseName, TEXT("SM_Generated"));
		const FString PackagePath = SafeFolder / SafeName;

		// Extract embedded baseColorTexture if present in GLB
		UMaterialInterface* AssignedMat = GetOrCreateHeadlessPBRMaterial();
		TArray<uint8> EmbeddedTexBytes;
		if (ExtractFirstEmbeddedTexture(Root, BinData, BinLen, EmbeddedTexBytes))
		{
			FString TexErr;
			if (UTexture2D* ImportedTex = ImportTextureFromBytes(EmbeddedTexBytes, SafeFolder / TEXT("Textures"), TEXT("T_") + SafeName, /*bSRGB=*/true, TexErr))
			{
				Result.TextureAssetPath = ImportedTex->GetPathName();
				const FString MatPkgPath = SafeFolder / (TEXT("MI_") + SafeName);
				UPackage* MatPkg = CreatePackage(*MatPkgPath);
				MatPkg->FullyLoad();
				UMaterialInstanceConstant* MIC = NewObject<UMaterialInstanceConstant>(MatPkg, *(TEXT("MI_") + SafeName), RF_Public | RF_Standalone);
				MIC->SetParentEditorOnly(GetOrCreateTexturedPBRMaterial());
				MIC->SetTextureParameterValueEditorOnly(FMaterialParameterInfo(TEXT("BaseColorTexture")), ImportedTex);
				MIC->PostEditChange();
				SavePackageObject(MatPkg, MIC);
				AssignedMat = MIC;
			}
		}

		UPackage* Package = CreatePackage(*PackagePath);
		Package->FullyLoad();

		UStaticMesh* StaticMesh = NewObject<UStaticMesh>(Package, *SafeName, RF_Public | RF_Standalone);
		StaticMesh->GetStaticMaterials().Add(FStaticMaterial(AssignedMat, FName(TEXT("MainMaterial"))));

		FMeshDescription MeshDesc;
		FStaticMeshAttributes Attrs(MeshDesc);
		Attrs.Register();

		MeshDesc.ReserveNewVertices(AllPositions.Num());
		MeshDesc.ReserveNewVertexInstances(AllTris.Num() * 3);
		MeshDesc.ReserveNewPolygons(AllTris.Num());

		const FPolygonGroupID PolyGroup = MeshDesc.CreatePolygonGroup();
		Attrs.GetPolygonGroupMaterialSlotNames()[PolyGroup] = FName(TEXT("MainMaterial"));

		TArray<FVertexID> VertexIDs;
		VertexIDs.SetNumUninitialized(AllPositions.Num());
		TVertexAttributesRef<FVector3f> VertexPositions = Attrs.GetVertexPositions();
		for (int32 i = 0; i < AllPositions.Num(); ++i)
		{
			const FVertexID VID = MeshDesc.CreateVertex();
			VertexIDs[i] = VID;
			VertexPositions[VID] = AllPositions[i];
		}

		TVertexInstanceAttributesRef<FVector3f> Normals = Attrs.GetVertexInstanceNormals();
		TVertexInstanceAttributesRef<FVector2f> UVs = Attrs.GetVertexInstanceUVs();
		UVs.SetNumChannels(1);

		for (const FIntVector& T : AllTris)
		{
			TArray<FVertexInstanceID> TriInstances;
			TriInstances.Reserve(3);
			const int32 Idx[3] = { T.X, T.Y, T.Z };
			for (int32 c = 0; c < 3; ++c)
			{
				const FVertexInstanceID VI = MeshDesc.CreateVertexInstance(VertexIDs[Idx[c]]);
				Normals[VI] = AllNormals[Idx[c]];
				UVs.Set(VI, 0, AllUVs[Idx[c]]);
				TriInstances.Add(VI);
			}
			MeshDesc.CreateTriangle(PolyGroup, TriInstances);
		}

		UStaticMesh::FBuildMeshDescriptionsParams BuildParams;
		BuildParams.bBuildSimpleCollision = bBuildCollision;
		BuildParams.bFastBuild = true;
		StaticMesh->BuildFromMeshDescriptions({ &MeshDesc }, BuildParams);

		if (bBuildCollision)
		{
			StaticMesh->CreateBodySetup();
			if (UBodySetup* BodySetup = StaticMesh->GetBodySetup())
			{
				BodySetup->CollisionTraceFlag = CTF_UseComplexAsSimple;
				BodySetup->InvalidatePhysicsData();
				BodySetup->CreatePhysicsMeshes();
			}
		}

		StaticMesh->bGenerateMeshDistanceField = true;
		StaticMesh->PostEditChange();

		if (!SavePackageObject(Package, StaticMesh))
		{
			Result.Error = FString::Printf(TEXT("Failed to save StaticMesh package: %s"), *PackagePath);
			return Result;
		}

		Result.bSuccess = true;
		Result.AssetPath = StaticMesh->GetPathName();
		Result.AssetType = TEXT("StaticMesh");
		Result.VertexCount = AllPositions.Num();
		Result.TriangleCount = AllTris.Num();
		return Result;
	}

	FImportedAssetResult ImportExternalAsset(
		const FString& FilePath,
		const FString& DestFolder,
		const FString& AssetName,
		float UniformScale,
		bool bBuildCollision)
	{
		FImportedAssetResult Result;
		FString Confined;
		FString SafeFolder;
		if (!ConfineFile(FilePath, Confined, Result.Error) || !ConfineGamePackage(NormalizeDestFolder(DestFolder), SafeFolder, Result.Error))
		{
			return Result;
		}
		if (!FPaths::FileExists(Confined))
		{
			Result.Error = FString::Printf(TEXT("%s is not a file."), *FilePath);
			return Result;
		}

		const FString Ext = FPaths::GetExtension(FilePath).ToLower();
		if (Ext == TEXT("glb"))
		{
			return ImportGlbStaticMesh(Confined, SafeFolder, AssetName, UniformScale, bBuildCollision);
		}
		if (Ext == TEXT("gltf"))
		{
			Result.Error = TEXT("A .gltf is not imported here; export the model as one .glb file and import that.");
			return Result;
		}
		if (Ext == TEXT("png") || Ext == TEXT("jpg") || Ext == TEXT("jpeg") || Ext == TEXT("bmp") || Ext == TEXT("tga"))
		{
			return ImportTextureFromFile(Confined, SafeFolder, AssetName, /*bSRGB=*/true);
		}

		// Generic fallback via UE AssetTools (for .fbx, .wav, .hdr, etc. when corresponding plugins are enabled)
		const FString SafeName = SanitizeAssetName(AssetName.IsEmpty() ? FPaths::GetBaseFilename(Confined) : AssetName, TEXT("ImportedAsset"));

		UAssetImportTask* Task = NewObject<UAssetImportTask>();
		Task->Filename = Confined;
		Task->DestinationPath = SafeFolder;
		Task->DestinationName = SafeName;
		Task->bAutomated = true;
		Task->bReplaceExisting = true;
		Task->bSave = true;

		FAssetToolsModule& AssetToolsModule = FModuleManager::LoadModuleChecked<FAssetToolsModule>(TEXT("AssetTools"));
		AssetToolsModule.Get().ImportAssetTasks({ Task });

		if (Task->ImportedObjectPaths.IsEmpty())
		{
			Result.Error = FString::Printf(TEXT("No importer of this project takes '.%s' files; .glb, .fbx, .png, and .jpg are imported."), *Ext);
			return Result;
		}

		Result.bSuccess = true;
		Result.AssetPath = Task->ImportedObjectPaths[0];
		Result.AssetType = TEXT("AssetToolsImport");
		// A scene file (.fbx) imports one static mesh per mesh it holds, with their materials; the answer names the
		// first mesh, which is what an actor is spawned with
		for (const FString& Imported : Task->ImportedObjectPaths)
		{
			if (const UStaticMesh* Mesh = LoadObject<UStaticMesh>(nullptr, *Imported))
			{
				Result.AssetPath = Mesh->GetPathName();
				Result.AssetType = TEXT("StaticMesh");
				Result.VertexCount = Mesh->GetNumVertices(0);
				Result.TriangleCount = Mesh->GetNumTriangles(0);
				break;
			}
		}
		return Result;
	}
}
