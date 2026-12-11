/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

#include "HeadlessConfinement.h"

#include "HAL/PlatformMisc.h"
#include "Misc/CommandLine.h"
#include "Misc/PackageName.h"
#include "Misc/Parse.h"
#include "Misc/Paths.h"

#if PLATFORM_UNIX
#include <stdlib.h>
#endif

namespace UE::UnrealHeadlessMCP
{
	namespace
	{
		/** `Path` with every link and `.`/`..` resolved, or empty where it does not exist. */
		FString Resolved(const FString& Path)
		{
#if PLATFORM_UNIX
			char* Real = realpath(TCHAR_TO_UTF8(*Path), nullptr);
			if (!Real)
			{
				return FString();
			}
			FString Out = UTF8_TO_TCHAR(Real);
			free(Real);
			return Out;
#else
			FString Out = FPaths::ConvertRelativePathToFull(Path);
			FPaths::NormalizeFilename(Out);
			return FPaths::FileExists(Out) || FPaths::DirectoryExists(Out) ? Out : FString();
#endif
		}
	}

	FString NamedFileRoot()
	{
		FString Root;
		if (!FParse::Value(FCommandLine::Get(), TEXT("-MoodyFileRoot="), Root) || Root.IsEmpty())
		{
			Root = FPlatformMisc::GetEnvironmentVariable(TEXT("SELKIES_MODAL_WORKSPACE"));
		}
		if (Root.IsEmpty())
		{
			Root = FPaths::ProjectDir();
		}
		Root = FPaths::ConvertRelativePathToFull(Root);
		while (Root.Len() > 1 && Root.EndsWith(TEXT("/")))
		{
			Root.LeftChopInline(1);
		}
		return Root;
	}

	FString FileRoot()
	{
		const FString Named = NamedFileRoot();
		const FString Out = Resolved(Named);
		return Out.IsEmpty() ? Named : Out;
	}

	bool ConfineFile(const FString& RawPath, FString& OutPath, FString& OutError)
	{
		const FString Named = NamedFileRoot();
		const FString Root = FileRoot();
		const FString Trimmed = RawPath.TrimStartAndEnd();
		if (Trimmed.IsEmpty())
		{
			OutError = TEXT("No file was named.");
			return false;
		}
		const FString Absolute = FPaths::IsRelative(Trimmed) ? FPaths::Combine(Named, Trimmed) : Trimmed;
		const FString Real = Resolved(Absolute);
		if (Real.IsEmpty())
		{
			OutError = FString::Printf(TEXT("%s does not exist."), *Trimmed);
			return false;
		}
		if (!Real.StartsWith(Root + TEXT("/"), ESearchCase::CaseSensitive))
		{
			OutError = FString::Printf(TEXT("%s is outside this project's workspace (%s)."), *Trimmed, *Named);
			return false;
		}
		OutPath = Real;
		return true;
	}

	bool ConfineGamePackage(const FString& RawPath, FString& OutPath, FString& OutError)
	{
		FString Path = RawPath.TrimStartAndEnd();
		while (Path.Len() > 1 && Path.EndsWith(TEXT("/")))
		{
			Path.LeftChopInline(1);
		}
		if (!Path.StartsWith(TEXT("/Game/"), ESearchCase::CaseSensitive) || Path.Contains(TEXT("..")) || Path.Contains(TEXT("//"))
			|| Path.Contains(TEXT("\\")))
		{
			OutError = FString::Printf(TEXT("%s is not a package path under /Game/; save and import only into this project's content, such as /Game/Imported."), *RawPath);
			return false;
		}
		FText Reason;
		if (!FPackageName::IsValidLongPackageName(Path, /*bIncludeReadOnlyRoots=*/false, &Reason))
		{
			OutError = FString::Printf(TEXT("%s is not a valid package path: %s"), *RawPath, *Reason.ToString());
			return false;
		}
		OutPath = Path;
		return true;
	}
}
