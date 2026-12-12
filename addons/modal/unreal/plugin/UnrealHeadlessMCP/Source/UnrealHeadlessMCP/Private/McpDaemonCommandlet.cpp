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

#include "McpDaemonCommandlet.h"
#include "UnrealHeadlessMCPModule.h"

#include "IModelContextProtocolModule.h"
#include "ModelContextProtocolServer.h"
#include "ModelContextProtocolSettings.h"

#include "Editor.h"
#include "EngineUtils.h"
#include "FileHelpers.h"
#include "GameMapsSettings.h"
#include "HAL/PlatformProcess.h"
#include "HAL/PlatformTime.h"
#include "Misc/CommandLine.h"
#include "Misc/EngineVersion.h"
#include "Misc/PackageName.h"
#include "Misc/Parse.h"
#include "RHI.h"
#include "WorldPartition/LoaderAdapter/LoaderAdapterShape.h"
#include "WorldPartition/WorldPartition.h"
#include "WorldPartition/WorldPartitionEditorLoaderAdapter.h"

FString UMcpDaemonCommandlet::StartMap;
FString UMcpDaemonCommandlet::StartMapSource;

namespace
{
	/** A map setting's package path (`/Game/Maps/Main` of `/Game/Maps/Main.Main`), where it names a map that exists. */
	FString ExistingMap(const FSoftObjectPath& Setting)
	{
		const FString Package = Setting.GetLongPackageName();
		return !Package.IsEmpty() && FPackageName::DoesPackageExist(Package) ? Package : FString();
	}

	/**
	 * Loads every actor of a World Partition level, as the editor's "Load All" does.
	 *
	 * An editor loads a partitioned level's actors region by region as its viewport asks for them; a commandlet has no
	 * viewport, so the level would read as empty to every tool. A loader adapter over the whole world's bounds loads
	 * them all once. A level without World Partition, or one whose actors are loaded already, is left as it is.
	 */
	void LoadAllActors(UWorld* World)
	{
		UWorldPartition* Partition = World ? World->GetWorldPartition() : nullptr;
		if (!Partition)
		{
			return;
		}
		const FBox Bounds = Partition->GetEditorWorldBounds();
		if (!Bounds.IsValid)
		{
			return;
		}
		UWorldPartitionEditorLoaderAdapter* Adapter =
			Partition->CreateEditorLoaderAdapter<FLoaderAdapterShape>(World, Bounds, TEXT("Moody: every actor"));
		if (Adapter && Adapter->GetLoaderAdapter())
		{
			Adapter->GetLoaderAdapter()->SetUserCreated(true);
			Adapter->GetLoaderAdapter()->Load();
		}
		int32 Actors = 0;
		for (TActorIterator<AActor> It(World); It; ++It)
		{
			++Actors;
		}
		UE_LOG(LogUnrealHeadlessMCP, Display, TEXT("Loaded the World Partition level's actors: %d in the world."), Actors);
	}
}

UMcpDaemonCommandlet::UMcpDaemonCommandlet()
{
	IsClient = false;
	IsEditor = true;
	IsServer = false;
	LogToConsole = true;
	ShowErrorCount = false;
	// The engine logs errors of its own on a machine with no GPU (renderer settings it cannot find), which would
	// otherwise turn an exit asked for into status 1
	UseCommandletResultAsExitCode = true;
}

/**
 * Opens the start level, starts the MCP server, and ticks the engine until an exit is requested.
 *
 * The level is `-Map=` where given; else the project's `EditorStartupMap`, the level its editor opens on; else its
 * `GameDefaultMap`; else an untitled level, which `headless_save_all` saves under `/Game/Moody/Kept`. Which it was is
 * kept in `StartMap` and `StartMapSource` and said by `headless_status`. A partitioned level then has all its actors
 * loaded (`LoadAllActors`).
 *
 * @return 0 once an exit was requested; 1 where the MCP server could not start, as when its port is still taken.
 */
int32 UMcpDaemonCommandlet::Main(const FString& Params)
{
	GIsRunning = true;

	const TCHAR* FullCmdLine = FCommandLine::Get();

	uint32 Port = UE::ModelContextProtocol::GetServerPortNumber();
	if (!FParse::Value(*Params, TEXT("-Port="), Port))
	{
		FParse::Value(FullCmdLine, TEXT("-Port="), Port);
	}

	FString UrlPath = UE::ModelContextProtocol::GetServerUrlPath();
	if (!FParse::Value(*Params, TEXT("UrlPath="), UrlPath))
	{
		FParse::Value(FullCmdLine, TEXT("UrlPath="), UrlPath);
	}
	if (UrlPath.IsEmpty())
	{
		UrlPath = TEXT("/mcp");
	}

	float TickHz = 20.0f;
	if (!FParse::Value(*Params, TEXT("TickHz="), TickHz))
	{
		FParse::Value(FullCmdLine, TEXT("TickHz="), TickHz);
	}
	TickHz = FMath::Clamp(TickHz, 2.0f, 120.0f);
	const float TickInterval = 1.0f / TickHz;

	FString MapPath;
	if ((FParse::Value(*Params, TEXT("-Map="), MapPath) || FParse::Value(FullCmdLine, TEXT("-Map="), MapPath)) && !MapPath.IsEmpty())
	{
		StartMapSource = TEXT("argument");
	}
	else if (const UGameMapsSettings* Maps = GetDefault<UGameMapsSettings>())
	{
		MapPath = ExistingMap(Maps->EditorStartupMap);
		StartMapSource = TEXT("EditorStartupMap");
		if (MapPath.IsEmpty())
		{
			MapPath = ExistingMap(FSoftObjectPath(UGameMapsSettings::GetGameDefaultMap()));
			StartMapSource = TEXT("GameDefaultMap");
		}
	}
	if (!MapPath.IsEmpty())
	{
		UE_LOG(LogUnrealHeadlessMCP, Display, TEXT("Opening %s (%s)."), *MapPath, *StartMapSource);
		FEditorFileUtils::LoadMap(MapPath, /*bLoadAsTemplate=*/false, /*bShowProgress=*/false);
	}
	UWorld* World = GEditor ? GEditor->GetEditorWorldContext().World() : nullptr;
	if (MapPath.IsEmpty() || !World || World->GetOutermost()->GetName() != MapPath)
	{
		if (!MapPath.IsEmpty())
		{
			UE_LOG(LogUnrealHeadlessMCP, Warning, TEXT("%s did not open; starting on an untitled level."), *MapPath);
		}
		if (GEditor && !World)
		{
			GEditor->NewMap(/*bIsPartitionedWorld=*/false);
			World = GEditor->GetEditorWorldContext().World();
		}
		StartMapSource = TEXT("new");
	}
	else
	{
		LoadAllActors(World);
	}
	StartMap = World ? World->GetOutermost()->GetName() : FString();

	IModelContextProtocolModule* McpModule = IModelContextProtocolModule::Get();
	if (!McpModule)
	{
		UE_LOG(LogUnrealHeadlessMCP, Error, TEXT("ModelContextProtocol module is unavailable. Ensure ModelContextProtocol plugin is enabled."));
		return 1;
	}

	// The server Epic's module may have auto-started on another port is moved to the one asked for
	FModelContextProtocolServer* Server = McpModule->GetServer();
	if (Server && Server->IsRunning() && Server->GetPort() != Port)
	{
		UE_LOG(LogUnrealHeadlessMCP, Display, TEXT("Restarting MCP server from port %u -> requested port %u..."), Server->GetPort(), Port);
		McpModule->StopServer();
		Server = nullptr;
	}
	if (!Server || !Server->IsRunning())
	{
		McpModule->StartServer(Port, UrlPath);
		Server = McpModule->GetServer();
	}

	if (!Server || !Server->IsRunning())
	{
		UE_LOG(LogUnrealHeadlessMCP, Error, TEXT("Failed to start MCP HTTP server on port %u (path %s)."), Port, *UrlPath);
		return 1;
	}

	// Every loaded plugin's toolsets are published before the line that says the daemon is ready
	McpModule->RefreshTools();

	UE_LOG(LogUnrealHeadlessMCP, Display, TEXT("MCP daemon ready: UE %s, %s, %s, %d tools, level %s (%s), %.0f Hz. %s"),
		*FEngineVersion::Current().ToString(), *Server->GetUrl(), GDynamicRHI ? GDynamicRHI->GetName() : TEXT("NullRHI"),
		McpModule->GetTools().Num(), *StartMap, *StartMapSource, TickHz, FUnrealHeadlessMCPModule::EngineNotice);

	double LastTickTime = FPlatformTime::Seconds();
	while (!IsEngineExitRequested())
	{
		const double Now = FPlatformTime::Seconds();
		const float DeltaTime = FMath::Clamp(static_cast<float>(Now - LastTickTime), 0.001f, 0.25f);
		LastTickTime = Now;

		CommandletHelpers::TickEngine(nullptr, DeltaTime);

		const double Elapsed = FPlatformTime::Seconds() - Now;
		const double SleepSeconds = static_cast<double>(TickInterval) - Elapsed;
		if (SleepSeconds > 0.001)
		{
			FPlatformProcess::Sleep(static_cast<float>(SleepSeconds));
		}
	}

	UE_LOG(LogUnrealHeadlessMCP, Display, TEXT("MCP daemon exiting, as asked."));
	McpModule->StopServer();
	GIsRunning = false;
	return 0;
}
