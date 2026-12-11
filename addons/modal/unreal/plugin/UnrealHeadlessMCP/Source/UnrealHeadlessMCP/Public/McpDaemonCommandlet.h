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
 * The MCP daemon: a commandlet that opens a project with no renderer and serves Unreal MCP until it is told to stop.
 *
 *     UnrealEditor-Cmd PROJECT.uproject -run=McpDaemon -nullrhi [-Map=/Game/LEVEL] -Port=8000 -unattended -nosplash
 *
 * Under `-nullrhi` nothing is drawn, so the editor's world, its asset tools, Python, and Epic's toolsets work on a
 * machine with no GPU, at a fraction of an editor's memory. The commandlet opens the level it starts on
 * (`UMcpDaemonCommandlet::Main` says which), starts Epic's MCP server on `-Port=` and `-UrlPath=`, publishes every
 * toolset, and then ticks the engine at `-TickHz=` (20 by default) so the server answers and asynchronous work
 * finishes, until an exit is requested: by `headless_shutdown`, by Python's `unreal.SystemLibrary.quit_editor()`, or
 * by a signal. Its exit status is what `Main` returns (`UseCommandletResultAsExitCode`), 0 for an exit asked for, and
 * not 1 because the engine logged an error on its way up, which it does on a machine with no GPU.
 */

#pragma once

#include "Commandlets/Commandlet.h"
#include "McpDaemonCommandlet.generated.h"

/** The daemon commandlet, `-run=McpDaemon`. */
UCLASS()
class UNREALHEADLESSMCP_API UMcpDaemonCommandlet : public UCommandlet
{
	GENERATED_BODY()

public:
	UMcpDaemonCommandlet();

	virtual int32 Main(const FString& Params) override;

	/** The level the daemon opened, as a package path, and where that choice came from (`StartMapSource`). */
	static FString StartMap;

	/** `argument` (`-Map=`), `EditorStartupMap`, `GameDefaultMap`, or `new` (an untitled level). */
	static FString StartMapSource;
};
