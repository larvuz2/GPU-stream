"""Draw the six wordless key pictures of stories 1 to 3 as SVG and photograph them with Chromium."""

import subprocess
import sys
from pathlib import Path

W, H = 360, 640
GAP = 16


def circle(x: float, y: float, r: float, fill: str, extra: str = "") -> str:
    """Return one circle."""
    return f'<circle cx="{x}" cy="{y}" r="{r}" fill="{fill}" {extra}/>'


def poly(points: str, fill: str, extra: str = "") -> str:
    """Return one filled polygon."""
    return f'<polygon points="{points}" fill="{fill}" {extra}/>'


def line(points: str, color: str, width: float) -> str:
    """Return one open stroke through the points."""
    return (
        f'<polyline points="{points}" fill="none" stroke="{color}" stroke-width="{width}" '
        'stroke-linecap="round" stroke-linejoin="round"/>'
    )


def rect(x: float, y: float, w: float, h: float, fill: str, extra: str = "") -> str:
    """Return one rectangle."""
    return f'<rect x="{x}" y="{y}" width="{w}" height="{h}" fill="{fill}" {extra}/>'


def person(
    x: float, y: float, s: float, coat: str, arms: str, hair: str = "#4a2f20"
) -> str:
    """Return a standing figure whose feet are at `x`, `y`; `arms` are points in its own units."""
    return (
        f'<g transform="translate({x} {y}) scale({s})">'
        + line("-8,0 -6,-30", "#333", 9)
        + line("8,0 6,-30", "#333", 9)
        + poly("-18,-28 18,-28 12,-80 -12,-80", coat)
        + line(arms, coat, 9)
        + circle(0, -96, 17, "#f2c9a0")
        + f'<path d="M-18,-98 A18,18 0 0 1 18,-98 Z" fill="{hair}"/>'
        + "</g>"
    )


def sock(x: float, y: float, s: float, turn: float = 0) -> str:
    """Return a red sock with a white rim."""
    return (
        f'<g transform="translate({x} {y}) rotate({turn}) scale({s})">'
        + poly("-9,-30 9,-30 9,8 30,16 28,30 -4,28 -10,16", "#d33a2c")
        + rect(-11, -36, 22, 9, "#fff")
        + "</g>"
    )


def shirt(x: float, y: float, s: float, color: str, turn: float = 0) -> str:
    """Return a shirt with its arms out."""
    return (
        f'<g transform="translate({x} {y}) rotate({turn}) scale({s})">'
        + poly(
            "-40,-30 -12,-36 12,-36 40,-30 34,-10 18,-16 18,34 -18,34 -18,-16 -34,-10",
            color,
        )
        + "</g>"
    )


def pants(x: float, y: float, s: float, turn: float = 0) -> str:
    """Return long white underpants with red spots."""
    dots = "".join(
        circle(a, b, 3, "#d33a2c")
        for a, b in ((-12, 0), (12, 6), (0, -16), (-13, 34), (14, 40))
    )
    return (
        f'<g transform="translate({x} {y}) rotate({turn}) scale({s})">'
        + poly("-22,-28 22,-28 24,60 6,60 0,0 -6,60 -24,60", "#fff", 'stroke="#999"')
        + dots
        + "</g>"
    )


def climber(x: float, y: float, s: float, look: str = "0") -> str:
    """Return the climber on the wall, seen from the side, with an ice axe."""
    return (
        f'<g transform="translate({x} {y}) scale({s}) rotate({look})">'
        + line("0,0 26,-6 34,14", "#33415c", 11)
        + line("0,0 22,18 32,36", "#33415c", 11)
        + line("0,0 -4,-42", "#e08a1e", 26)
        + line("-2,-36 34,-62", "#e08a1e", 10)
        + line("26,-52 40,-74 54,-66", "#555", 4)
        + circle(-6, -66, 17, "#f2c9a0")
        + '<path d="M-24,-68 A18,18 0 0 1 12,-68 Z" fill="#2d7a5f"/>'
        + poly("-20,-60 6,-60 -4,-38 -12,-38", "#e9f2f7")
        + circle(0, -67, 2.4, "#111")
        + "</g>"
    )


def peak(smoke: bool = True) -> str:
    """Return the sky and the icy mountain, with the thread of smoke behind its top."""
    out = rect(0, 0, W, H, "#bcd9ea")
    if smoke:
        out += line("262,120 268,92 256,70 266,44 258,20", "#dfe6ea", 7)
    return (
        out
        + poly("70,640 130,430 175,330 215,220 250,110 360,70 360,640", "#7f9db5")
        + poly("215,220 250,110 360,70 360,170 300,160 270,210 240,190", "#f7fbfd")
        + line("130,430 200,400 250,440", "#6a879e", 4)
        + line("200,300 260,310 300,350", "#6a879e", 4)
    )


def mountain() -> list[str]:
    """Return the six pictures of the sock on the mountain."""
    one = rect(0, 0, W, H, "#bcd9ea") + poly(
        "200,0 360,0 360,640 230,640 260,300", "#7f9db5"
    )
    one += (
        poly("0,640 60,560 130,600 200,640", "#a9c3d4")
        + climber(200, 430, 3.4)
        + sock(178, 212, 1.9, 20)
    )
    two = (
        peak()
        + climber(152, 420, 1.1)
        + sock(150, 250, 0.9, -30)
        + sock(110, 520, 0.7, 60)
    )
    three = peak() + climber(186, 330, 1.1) + shirt(170, 262, 0.8, "#5a7bd0", 14)
    four = peak() + climber(214, 236, 1.1) + pants(120, 150, 1.3, 50)
    five = rect(0, 0, W, H, "#bcd9ea") + poly(
        "0,640 60,470 150,400 360,400 360,640", "#f7fbfd"
    )
    five += line("150,400 150,180", "#6b4a2b", 7) + poly(
        "150,180 250,200 150,240", "#f0a020"
    )
    five += circle(178, 210, 11, "#7a2fa0") + person(
        105, 420, 1.1, "#e08a1e", "10,-72 30,-96 38,-100", "#2d7a5f"
    )
    five += person(262, 405, 1.1, "#a33b6b", "-10,-72 -36,-84 -78,-90", "#eee")
    six = rect(0, 0, W, H, "#bcd9ea") + poly(
        "0,640 0,120 70,190 360,430 360,640", "#6fb04a"
    )
    six += poly("0,120 0,640 14,640 30,400 70,190", "#f7fbfd")
    six += (
        line("60,200 60,90", "#6b4a2b", 6)
        + line("330,410 330,150", "#6b4a2b", 6)
        + line("60,95 190,135 330,155", "#444", 3)
    )
    six += (
        sock(92, 142, 0.8)
        + pants(140, 160, 0.8)
        + poly("172,128 238,144 172,182", "#f0a020")
    )
    six += (
        circle(192, 150, 8, "#7a2fa0")
        + pants(262, 182, 0.8)
        + shirt(304, 188, 0.6, "#5a7bd0")
    )
    six += person(120, 268, 0.75, "#e08a1e", "10,-72 24,-96 30,-120", "#2d7a5f")
    six += person(200, 330, 0.75, "#a33b6b", "-10,-72 -24,-96 -20,-130", "#eee")
    six += (
        rect(236, 470, 90, 70, "#e8d2a8")
        + poly("226,470 281,425 336,470", "#b5482f")
        + rect(300, 425, 14, 30, "#8a3a28")
    )
    six += line("307,420 312,395 302,372 310,340", "#dfe6ea", 7) + rect(
        258, 495, 22, 45, "#6b4a2b"
    )
    six += (
        '<ellipse cx="90" cy="500" rx="34" ry="18" fill="#fff"/>'
        + circle(80, 496, 9, "#222")
        + circle(104, 504, 7, "#222")
    )
    six += (
        circle(130, 484, 11, "#fff")
        + line("70,514 70,534", "#222", 5)
        + line("108,514 108,534", "#222", 5)
    )
    return [one, two, three, four, five, six]


def sea(
    sky: str,
    water: str,
    edge: float,
    moon: tuple[float, float, str],
    sand: str = "#e2c48d",
) -> str:
    """Return a beach whose water ends at height `edge`, under a Moon a few days before full."""
    x, y, light = moon
    return (
        rect(0, 0, W, 300, sky)
        + circle(x, y, 23, light)
        + f'<ellipse cx="{x - 21}" cy="{y}" rx="9" ry="22" fill="{sky}"/>'
        + rect(0, 290, W, H - 290, sand)
        + f'<path d="M0,290 H360 V{edge} Q270,{edge + 14} 180,{edge} T0,{edge} Z" fill="{water}"/>'
        + f'<path d="M0,{edge} Q90,{edge - 14} 180,{edge} T360,{edge}" fill="none" stroke="#fff" stroke-width="5"/>'
    )


def boat(x: float, y: float, turn: float) -> str:
    """Return a small sailing boat."""
    return (
        f'<g transform="translate({x} {y}) rotate({turn})">'
        + poly("-34,-12 34,-12 22,8 -22,8", "#b5482f")
        + line("0,-12 0,-62", "#5a3c22", 4)
        + poly("4,-60 4,-18 30,-18", "#fff")
        + "</g>"
    )


def plug(x: float, y: float, s: float) -> str:
    """Return a bath plug with its chain."""
    beads = "".join(circle(6 * i, -14 - 7 * i, 3, "#888") for i in range(6))
    return (
        f'<g transform="translate({x} {y}) scale({s})">'
        + poly("-20,-10 20,-10 14,10 -14,10", "#222")
        + beads
        + "</g>"
    )


def girl(x: float, y: float, s: float, arms: str) -> str:
    """Return the girl in her yellow dress with two braids."""
    braids = line("-16,-92 -24,-70", "#7a3b12", 7) + line("16,-92 24,-70", "#7a3b12", 7)
    body = person(x, y, s, "#f2c230", arms, "#7a3b12")
    return body + f'<g transform="translate({x} {y}) scale({s})">' + braids + "</g>"


def tide() -> list[str]:
    """Return the six pictures of the plug of the sea."""
    one = sea("#a9d4ee", "#3f8fb8", 430, (52, 230, "#e4eff5"))
    one += '<ellipse cx="180" cy="560" rx="60" ry="20" fill="#5b4a33"/>'
    one += '<path d="M130,560 Q180,535 230,560 Q190,585 160,566" fill="none" stroke="#bfe3f2" stroke-width="6"/>'
    one += girl(270, 610, 1.7, "-10,-70 -34,-60 -44,-62") + plug(172, 505, 1.3)
    two = (
        sea("#a9d4ee", "#3f8fb8", 360, (96, 168, "#e4eff5"))
        + boat(90, 440, 28)
        + boat(250, 330, 0)
    )
    two += (
        '<ellipse cx="240" cy="585" rx="24" ry="8" fill="#5b4a33"/>'
        + girl(180, 600, 1.0, "10,-72 26,-60 34,-52")
        + plug(222, 540, 0.8)
    )
    three = (
        sea("#f3c58d", "#3f7f9f", 312, (142, 112, "#fdf3d8"))
        + boat(80, 440, 28)
        + boat(262, 380, -30)
    )
    three += (
        circle(300, 480, 8, "#d33a2c")
        + line("290,470 284,462", "#d33a2c", 3)
        + line("310,470 316,462", "#d33a2c", 3)
    )
    three += (
        '<ellipse cx="190" cy="600" rx="24" ry="8" fill="#5b4a33"/>'
        + girl(190, 588, 1.0, "10,-72 14,-50 6,-34 -6,-34")
        + plug(190, 594, 0.9)
    )
    four = (
        sea("#56609a", "#2c5575", 350, (206, 96, "#fff6d8"), "#a08c74")
        + boat(80, 440, 20)
        + boat(256, 352, 0)
    )
    four += plug(190, 600, 0.9) + girl(190, 592, 0.9, "-10,-72 -20,-90 -14,-100")
    five = (
        sea("#2b3566", "#1f4668", 420, (270, 140, "#fff6d8"), "#7d7068")
        + boat(80, 400, 0)
        + boat(250, 360, 0)
    )
    five += plug(180, 600, 0.9) + girl(180, 592, 0.9, "10,-72 24,-86 30,-104")
    six = (
        sea("#161d42", "#16365a", 520, (300, 214, "#fffbe6"), "#5f5760")
        + boat(70, 390, 0)
        + boat(190, 350, 0)
    )
    six += "".join(
        rect(300 - 9 - i * 2 - 7 * i, 300 + 22 * i, 26 + 4 * i, 7, "#fff3c4")
        for i in range(10)
    )
    six += (
        plug(180, 610, 0.9)
        + girl(180, 602, 0.9, "10,-72 14,-50 6,-40")
        + poly("150,602 212,602 200,528 162,528", "#a33b3b")
    )
    six += person(278, 625, 1.2, "#3d5a45", "-10,-72 -30,-64 -58,-60", "#ddd")
    return [one, two, three, four, five, six]


def shoe(x: float, y: float, heel: bool, flip: int) -> str:
    """Return one shoe as a black outline, with a high heel or flat."""
    shape = (
        "-18,0 -18,-16 -10,-16 6,-6 20,0 6,0 -8,-7 -13,0"
        if heel
        else "-14,0 -14,-16 0,-16 8,-9 24,-7 24,0"
    )
    return (
        f'<g transform="translate({x} {y}) scale({flip} 1)">'
        + poly(shape, "#1a1210")
        + "</g>"
    )


def pusher(x: float, y: float, s: float, bun: bool = False, skirt: bool = False) -> str:
    """Return a black figure that leans to the right with both hands out; a negative `s` turns it round."""
    out = f'<g transform="translate({x} {y}) scale({s} {abs(s)})">' + line(
        "-60,0 -26,-54 0,-84", "#1a1210", 15
    )
    out += line("-22,0 -14,-40 0,-84", "#1a1210", 15) + line(
        "0,-84 26,-134", "#1a1210", 28
    )
    out += (
        line("22,-126 66,-122", "#1a1210", 10)
        + line("20,-112 66,-96", "#1a1210", 10)
        + circle(40, -160, 20, "#1a1210")
    )
    if bun:
        out += circle(22, -178, 11, "#1a1210")
    if skirt:
        out += poly("-6,-96 16,-80 -14,-22 -58,-34", "#1a1210")
    return out + "</g>"


def room(x: float) -> str:
    """Return the lit room, the dark one behind it with a strip of light on its floor, and the wardrobe at `x`."""
    out = rect(0, 0, W, H, "#f0b45c") + rect(0, 540, W, 100, "#1a1210")
    out += rect(226, 0, 134, 540, "#1a1210") + rect(226, 514, 134, 26, "#b9762c")
    return (
        out
        + rect(x, 210, 96, 312, "#1a1210")
        + rect(x + 6, 520, 10, 22, "#1a1210")
        + rect(x + 80, 520, 10, 22, "#1a1210")
    )


def wardrobe() -> list[str]:
    """Return the six pictures of the wardrobe that will not go through."""
    hers = shoe(306, 540, True, -1) + shoe(340, 540, True, -1)
    one = room(168) + hers + pusher(104, 540, 1.0)
    two = room(196) + hers + pusher(132, 540, 1.0)
    three = room(150) + hers + pusher(86, 540, 1.0)
    four = (
        room(182)
        + hers
        + shoe(368, 540, False, -1)
        + pusher(118, 540, 1.0)
        + pusher(62, 540, 0.86, bun=True)
    )
    five = (
        room(182)
        + hers
        + shoe(368, 540, False, -1)
        + line("40,538 100,534 112,480", "#1a1210", 15)
    )
    five += (
        line("40,520 34,440", "#1a1210", 28)
        + circle(36, 402, 21, "#1a1210")
        + line("34,470 70,520", "#1a1210", 10)
    )
    six = (
        rect(0, 0, W, H, "#f0b45c")
        + rect(0, 540, W, 100, "#1a1210")
        + rect(150, 0, 14, 200, "#1a1210")
        + rect(196, 0, 14, 200, "#1a1210")
    )
    six += (
        rect(120, 200, 120, 14, "#1a1210")
        + rect(120, 524, 120, 14, "#1a1210")
        + rect(120, 200, 6, 330, "#1a1210")
    )
    six += (
        line("132,232 228,232", "#1a1210", 4)
        + poly("140,234 158,234 162,330 136,330", "#7b3f1a")
        + poly("200,234 220,234 226,320 196,320", "#7b3f1a")
    )
    six += (
        rect(234, 200, 6, 330, "#1a1210")
        + poly("120,206 70,226 70,548 120,532", "#5a2f14")
        + poly("240,206 290,226 290,548 240,532", "#5a2f14")
    )
    six = six.replace(rect(120, 200, 6, 330, "#1a1210"), "").replace(
        rect(234, 200, 6, 330, "#1a1210"), ""
    )
    six += (
        pusher(74, 540, 0.9)
        + pusher(286, 540, -0.9, bun=False, skirt=True)
        + shoe(300, 540, True, -1)
        + shoe(336, 540, True, -1)
    )
    return [one, two, three, four, five, six]


def main() -> None:
    """Write `<story>-4.png` and `<story>-6.png` for the three stories into the folder given."""
    out = Path(sys.argv[1])
    out.mkdir(parents=True, exist_ok=True)
    for name, pictures in (("m", mountain()), ("s", tide()), ("w", wardrobe())):
        for count in (4, 6):
            cells = ""
            for i, picture in enumerate(pictures[:count]):
                x, y = (i % 3) * (W + GAP), (i // 3) * (H + GAP)
                cells += f'<svg x="{x}" y="{y}" width="{W}" height="{H}" viewBox="0 0 {W} {H}">{picture}</svg>'
            w, h = 3 * W + 2 * GAP, 2 * H + GAP
            page = out / f"{name}-{count}.html"
            page.write_text(
                f'<body style="margin:0;background:#fff"><svg width="{w}" height="{h}">{cells}</svg></body>'
            )
            shot = f"--screenshot={out / f'{name}-{count}.png'}"
            chrome = [
                "/opt/pw-browsers/chromium",
                "--headless",
                "--no-sandbox",
                shot,
                f"--window-size={w},{h}",
                page.as_uri(),
            ]
            subprocess.run(chrome, check=True, capture_output=True)
            page.unlink()


if __name__ == "__main__":
    main()
