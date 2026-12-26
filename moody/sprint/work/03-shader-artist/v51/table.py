# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""V51's physics: the color a soap film reflects at each thickness, and how fast its hole opens.

The color matching functions are the analytic fit of Wyman, Sloan, and Shirley, "Simple Analytic
Approximations to the CIE XYZ Color Matching Functions", JCGT 2(2), 2013. The hole's edge moves at the
Taylor-Culick speed, sqrt(2 sigma / (rho h)).
"""

from __future__ import annotations

import numpy as np

FILM_SIZE, FILM_REACH = 320, 2400.0
RIM_SIZE = 64
SIGMA, RHO, BUBBLE = 0.030, 1000.0, 0.03
"""Surface tension in N/m and density in kg/m^3 of soapy water, and the bubble's radius in m."""


def lobe(x: np.ndarray, mean: float, below: float, above: float) -> np.ndarray:
    """A Gaussian with its own width on each side."""
    return np.exp(-0.5 * ((x - mean) / np.where(x < mean, below, above)) ** 2)


def film() -> np.ndarray:
    """Linear sRGB of `sin^2(2 pi path / wavelength)` under even light, one row per optical path in nm."""
    wave = np.arange(380.0, 781.0, 4.0)
    xyz = np.stack(
        (
            1.056 * lobe(wave, 599.8, 37.9, 31.0) + 0.362 * lobe(wave, 442.0, 16.0, 26.7) - 0.065 * lobe(wave, 501.1, 20.4, 26.2),
            0.821 * lobe(wave, 568.8, 46.9, 40.5) + 0.286 * lobe(wave, 530.9, 16.3, 31.1),
            1.217 * lobe(wave, 437.0, 11.8, 36.0) + 0.681 * lobe(wave, 459.0, 26.0, 13.8),
        )
    )
    matrix = np.array([[3.2406, -1.5372, -0.4986], [-0.9689, 1.8758, 0.0415], [0.0557, -0.2040, 1.0570]])
    paths = np.linspace(0, FILM_REACH, FILM_SIZE)
    seen = np.sin(2 * np.pi * paths[:, None] / wave) ** 2
    white = matrix @ xyz.sum(axis=1)
    return np.clip((matrix @ (xyz @ seen.T)) / white[:, None], 0, 1).T


def skin_at_burst(share: np.ndarray) -> np.ndarray:
    """Thickness in nm along a meridian as the bubble bursts, `share` 0 at the top and 1 at the bottom."""
    return np.where(share < 0.31, 14.0, 110.0 + 650.0 * (share - 0.31))


def rim() -> tuple[np.ndarray, float]:
    """The angle of the hole's edge at even steps of the burst, and how long the burst takes in seconds."""
    angle = np.linspace(0, np.pi, 2000)
    # The black cap is taken at 100 nm: at its own 14 nm the edge would cross it in no visible time.
    thick = np.maximum(skin_at_burst(angle / np.pi), 100.0) * 1e-9
    slow = BUBBLE * np.sqrt(RHO * thick / (2 * SIGMA))
    when = np.concatenate(([0], np.cumsum((slow[1:] + slow[:-1]) / 2 * np.diff(angle))))
    steps = np.linspace(0, when[-1], RIM_SIZE)
    edge = np.interp(steps, when, angle)
    edge[-1] = np.pi + 0.1
    return edge, float(when[-1])


def glsl() -> str:
    """The two tables as GLSL constants."""
    colors = ",".join(f"vec3({r:.4f},{g:.4f},{b:.4f})" for r, g, b in film())
    angles = ",".join(f"{a:.4f}" for a in rim()[0])
    return (
        f"const int FILM_SIZE = {FILM_SIZE};\nconst float FILM_REACH = {FILM_REACH};\n"
        f"const vec3 FILM[{FILM_SIZE}] = vec3[]({colors});\n"
        f"const int RIM_SIZE = {RIM_SIZE};\nconst float RIM[{RIM_SIZE}] = float[]({angles});\n"
    )
