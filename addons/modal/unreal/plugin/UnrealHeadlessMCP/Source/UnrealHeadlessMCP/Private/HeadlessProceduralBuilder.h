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

namespace UE::UnrealHeadlessMCP
{
	/**
	 * Creates (or loads) a persistent PBR + HDR Emissive + world-space procedural
	 * surface-breakup master material at /Game/Materials/M_HeadlessPBR.
	 */
	UMaterial* GetOrCreateHeadlessPBRMaterial(bool bForceRebuild = false);

	/**
	 * Builds (or loads) a watertight, outward-wound procedural UStaticMesh saved
	 * under /Game/Meshes/ with real per-poly collision and Lumen Distance Fields.
	 * Supported names:
	 *   "Octahedron"       - Faceted brushed-obsidian monolith crystal
	 *   "PortalRing"       - 96-segment 360-deg chamfered monumental ring
	 *   "GlowRing"         - 96-segment 360-deg luminous outer halo tube
	 *   "PedestalGlowRing" - 96-segment horizontal cyan rim ring around the dais
	 *   "SteppedPedestal"  - 96-segment 3-tier stone dais + ring cradle buttresses
	 *   "CanyonTerrain"    - 112x112 smooth procedural volcanic canyon basin
	 *   "BasaltCliff:<N>"  - Seeded watertight stratified volcanic cliff formation
	 *   "Boulder:<N>"      - Seeded watertight sculpted volcanic boulder
	 */
	UStaticMesh* GetOrCreateProceduralMesh(const FString& SpecName, bool bForceRebuild = false);
}
