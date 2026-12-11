/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * Where the `headless_*` tools may read files from and write packages to.
 *
 * The tools answer anyone who reaches the loopback MCP server, and a caller names files and packages in their
 * arguments, so each name is checked here before it is used, at the one place every tool goes through:
 *
 * - A file the tools read (`file_path`, `source_file`, `skybox_file`) is made absolute against the file root, every
 *   link in it resolved (`realpath`), and must then lie under that root, also resolved, followed by `/`. The root is
 *   `-MoodyFileRoot=` on the command line, else the `SELKIES_MODAL_WORKSPACE` environment variable (the session's
 *   workspace), else the project's folder. Resolving first means a link inside the workspace that points out of it
 *   reads as outside, and a path that does not exist is refused rather than guessed at.
 * - A package the tools write (`dest_folder`, `map_path`, `save_map`) must be a valid long package name under
 *   `/Game/`, with no `..`, so nothing is saved into another mount point's content (`/Engine`, a plugin's) whose
 *   folder the session's user could write.
 */

#pragma once

#include "CoreMinimal.h"

namespace UE::UnrealHeadlessMCP
{
	/** The folder files are read from as it was named (the workspace's own path, which a link may lead elsewhere), without a trailing slash. */
	FString NamedFileRoot();

	/** `NamedFileRoot` with every link resolved, which a resolved file must lie under. */
	FString FileRoot();

	/**
	 * Resolves a file a caller named, and checks it lies under `FileRoot`.
	 *
	 * @param RawPath  The path as given: absolute, or relative to the file root.
	 * @param OutPath  The resolved absolute path, where it is allowed.
	 * @param OutError A sentence saying why it is not: it does not exist, or "... is outside this project's workspace".
	 * @return Whether the file may be read.
	 */
	bool ConfineFile(const FString& RawPath, FString& OutPath, FString& OutError);

	/**
	 * Checks a package path or folder a caller named for writing lies under `/Game/`.
	 *
	 * @param RawPath  The package path (`/Game/Maps/Arena`) or folder (`/Game/Imported`), a trailing slash allowed.
	 * @param OutPath  The path without its trailing slash, where it is allowed.
	 * @param OutError A sentence saying why it is not.
	 * @return Whether packages may be saved there.
	 */
	bool ConfineGamePackage(const FString& RawPath, FString& OutPath, FString& OutError);
}
