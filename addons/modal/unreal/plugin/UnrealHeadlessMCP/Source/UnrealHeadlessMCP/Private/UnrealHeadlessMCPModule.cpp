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

#include "UnrealHeadlessMCPModule.h"
#include "UnrealHeadlessMCPTools.h"

#include "IModelContextProtocolModule.h"
#include "IModelContextProtocolTool.h"
#include "HAL/PlatformTime.h"
#include "Modules/ModuleManager.h"

DEFINE_LOG_CATEGORY(LogUnrealHeadlessMCP);

double FUnrealHeadlessMCPModule::ModuleStartTimeSeconds = 0.0;

void FUnrealHeadlessMCPModule::StartupModule()
{
	ModuleStartTimeSeconds = FPlatformTime::Seconds();

	// Both modules load in the same phase, in an order that differs between runs; this one needs the server first
	FModuleManager::Get().LoadModule(TEXT("ModelContextProtocol"));
	if (IModelContextProtocolModule* McpModule = IModelContextProtocolModule::Get())
	{
		RegisterTools();
		RefreshToolsHandle = McpModule->OnRefreshTools().AddRaw(this, &FUnrealHeadlessMCPModule::RegisterTools);
		GatherInstructionsHandle = McpModule->OnGatherInstructions().AddRaw(this, &FUnrealHeadlessMCPModule::HandleGatherInstructions);
	}
	else
	{
		UE_LOG(LogUnrealHeadlessMCP, Warning, TEXT("ModelContextProtocol module not loaded during UnrealHeadlessMCP startup."));
	}
}

void FUnrealHeadlessMCPModule::ShutdownModule()
{
	if (IModelContextProtocolModule* McpModule = IModelContextProtocolModule::Get())
	{
		if (RefreshToolsHandle.IsValid())
		{
			McpModule->OnRefreshTools().Remove(RefreshToolsHandle);
			RefreshToolsHandle.Reset();
		}
		if (GatherInstructionsHandle.IsValid())
		{
			McpModule->OnGatherInstructions().Remove(GatherInstructionsHandle);
			GatherInstructionsHandle.Reset();
		}
		UnregisterTools();
	}
	RegisteredTools.Reset();
}

double FUnrealHeadlessMCPModule::GetStartTimeSeconds()
{
	return ModuleStartTimeSeconds;
}

void FUnrealHeadlessMCPModule::RegisterTools()
{
	IModelContextProtocolModule* McpModule = IModelContextProtocolModule::Get();
	if (!McpModule)
	{
		return;
	}

	UnregisterTools();
	RegisteredTools = UE::UnrealHeadlessMCP::CreateHeadlessTools();

	int32 AddedCount = 0;
	for (const TSharedRef<IModelContextProtocolTool>& Tool : RegisteredTools)
	{
		if (McpModule->AddTool(Tool))
		{
			++AddedCount;
		}
	}

	UE_LOG(LogUnrealHeadlessMCP, Display, TEXT("Registered %d UnrealHeadlessMCP tools."), AddedCount);
}

void FUnrealHeadlessMCPModule::UnregisterTools()
{
	if (IModelContextProtocolModule* McpModule = IModelContextProtocolModule::Get())
	{
		for (const TSharedRef<IModelContextProtocolTool>& Tool : RegisteredTools)
		{
			McpModule->RemoveTool(Tool);
		}
	}
	RegisteredTools.Reset();
}

void FUnrealHeadlessMCPModule::HandleGatherInstructions(TArray<FString>& OutInstructions)
{
	OutInstructions.Add(FString::Printf(
		TEXT("%s\n")
		TEXT("Beside Epic's toolsets, these tools work on the open level and need no picture: ")
		TEXT("headless_status (the engine, its memory, the open level, and the level it started on), ")
		TEXT("headless_inspect_scene (every actor of the open level as JSON: label, class, transform, mesh, bounds), ")
		TEXT("headless_apply_scene (build a level from a JSON description of meshes, lights, sky, fog, and post process), ")
		TEXT("headless_import_asset (bring a .glb, .png, .jpg, or .fbx file of the workspace into /Game/, and place it), ")
		TEXT("headless_upsert_actor (add or change one actor by its label), ")
		TEXT("headless_delete_actor (remove one actor by its label), ")
		TEXT("headless_set_game_mode (set the open level's game mode), ")
		TEXT("headless_save_map (save the open level under /Game/), ")
		TEXT("headless_save_all (save every changed level and asset), ")
		TEXT("and headless_shutdown (save nothing and close the project)."),
		EngineNotice));
}

IMPLEMENT_MODULE(FUnrealHeadlessMCPModule, UnrealHeadlessMCP)
