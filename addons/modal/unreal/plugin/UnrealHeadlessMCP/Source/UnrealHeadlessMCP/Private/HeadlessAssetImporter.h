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

#pragma once

#include "CoreMinimal.h"

class UMaterial;
class UStaticMesh;
class UTexture2D;

namespace UE::UnrealHeadlessMCP
{
	struct FImportedAssetResult
	{
		bool bSuccess = false;
		FString AssetPath;
		FString AssetType;
		FString TextureAssetPath;
		int32 VertexCount = 0;
		int32 TriangleCount = 0;
		FString Error;
	};

	/** Creates (or loads) /Game/Materials/M_HeadlessTexturedPBR for imported textured meshes. */
	UMaterial* GetOrCreateTexturedPBRMaterial(bool bForceRebuild = false);

	/** Creates (or loads) /Game/Materials/M_HeadlessSkybox (unlit two-sided equirectangular skybox material). */
	UMaterial* GetOrCreateSkyboxMaterial(bool bForceRebuild = false);

	/** Headlessly decodes PNG/JPEG/BMP/TGA bytes into a persistent UTexture2D .uasset (works under -nullrhi). */
	UTexture2D* ImportTextureFromBytes(
		const TArray<uint8>& ImageBytes,
		const FString& DestFolder,
		const FString& AssetName,
		bool bSRGB,
		FString& OutError);

	/** Headlessly imports a PNG/JPEG/BMP/TGA file into a persistent UTexture2D .uasset. */
	FImportedAssetResult ImportTextureFromFile(
		const FString& FilePath,
		const FString& DestFolder,
		const FString& AssetName,
		bool bSRGB = true);

	/**
	 * Imports a glTF 2.0 binary (.glb) file of the workspace into a static mesh under a `/Game/` folder, converted to
	 * Unreal's Z-up centimeters, with its first embedded picture as its base color, per-polygon collision, and mesh
	 * distance fields, under `-nullrhi` as well. A malformed file answers `Error` (the module docblock of the .cpp).
	 */
	FImportedAssetResult ImportGlbStaticMesh(
		const FString& FilePath,
		const FString& DestFolder,
		const FString& AssetName,
		float UniformScale = 1.0f,
		bool bBuildCollision = true);

	/**
	 * Imports a file of the workspace into a `/Game/` folder: .glb with `ImportGlbStaticMesh`, .png/.jpg/.tga/.bmp
	 * with ImageWrapper, and anything else but .gltf through Unreal's own importers (`UAssetImportTask`), such as
	 * .fbx, a scene file's first static mesh named in the answer. A file outside the workspace or a folder outside
	 * `/Game/` is refused with a sentence in `Error`.
	 */
	FImportedAssetResult ImportExternalAsset(
		const FString& FilePath,
		const FString& DestFolder,
		const FString& AssetName,
		float UniformScale = 1.0f,
		bool bBuildCollision = true);
}
