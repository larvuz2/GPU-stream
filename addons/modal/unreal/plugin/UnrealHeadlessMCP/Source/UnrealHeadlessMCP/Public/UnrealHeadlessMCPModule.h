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
 * The plugin's module: registers the `headless_*` tools with Epic's Unreal MCP and says what they are.
 *
 * The tools are registered as top-level MCP tools beside Epic's four tool-search tools, so a caller reaches them with
 * `call_tool` and no toolset name. They are registered again whenever Epic's module refreshes its tools, since a
 * refresh drops tools that were added before it. The text the server gives a client as its instructions names each
 * tool in plain words and carries `EngineNotice`, the one sentence that says whose engine this is.
 */

#pragma once

#include "Modules/ModuleManager.h"

DECLARE_LOG_CATEGORY_EXTERN(LogUnrealHeadlessMCP, Log, All);

/** The module that registers the `headless_*` tools and the server's instructions for them. */
class FUnrealHeadlessMCPModule : public IModuleInterface
{
public:
	/** Whose engine this is, as Moody says it everywhere (`engine_notice` of `headless_status`, the instructions). */
	static constexpr const TCHAR* EngineNotice =
		TEXT("Moody's Unreal engine is a fork of Unreal Engine that is independently maintained.");

	virtual void StartupModule() override;
	virtual void ShutdownModule() override;

	/** When the module started, in `FPlatformTime::Seconds`, which `headless_status` counts its uptime from. */
	static double GetStartTimeSeconds();

private:
	void RegisterTools();
	void UnregisterTools();
	void HandleGatherInstructions(TArray<FString>& OutInstructions);

	TArray<TSharedRef<struct IModelContextProtocolTool>> RegisteredTools;
	FDelegateHandle RefreshToolsHandle;
	FDelegateHandle GatherInstructionsHandle;
	static double ModuleStartTimeSeconds;
};
