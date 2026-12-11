#!/usr/bin/env python3
"""Verify every operator against the host contract.

    python3 tools/verify.py                           # every operator in shaders/
    python3 tools/verify.py shaders/autumn-tree.glsl  # one operator
    python3 tools/verify.py --frame 100

For each operator, at one frame:
  compile     the operator and its state pass compile with glslangValidator (skipped with a note if not installed)
  zero mix    rendering with --mix 0 reproduces the input frame exactly
  protected   every pixel where the selection matte is 0 equals the input frame exactly
  effect      the edit changes pixels inside the matte, and the matte is neither empty nor the whole frame

Needs playwright, Pillow, ffmpeg and a Chrome/Chromium (see render.py).
"""
import argparse, os, shutil, subprocess, sys, tempfile
from PIL import Image, ImageChops, ImageStat

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import render  # noqa: E402

STUDIO = render.STUDIO


def compile_pass(path, tail, stage="frag"):
    exe = shutil.which("glslangValidator")
    if not exe:
        return None
    with tempfile.NamedTemporaryFile("w", suffix=".frag", delete=False) as f:
        f.write(render.wrap(path, [], tail))
    out = subprocess.run([exe, "-S", stage, f.name], capture_output=True, text=True)
    os.unlink(f.name)
    return out.returncode == 0, out.stdout.strip()


def still(edit, clip, frame, tmp, tag, extra=()):
    out = os.path.join(tmp, tag)
    cmd = [sys.executable, os.path.join(STUDIO, "tools", "render.py"), edit, "-i", clip, "-o", out,
           "--frames", f"0:{frame + 1}", "--still", str(frame), *extra]
    run = subprocess.run(cmd, capture_output=True, text=True)
    path = f"{out}_{frame:03d}.png"
    if run.returncode != 0 or not os.path.exists(path):
        raise RuntimeError(run.stderr[-800:] or run.stdout[-800:])
    return Image.open(path).convert("RGB")


def differs(a, b, mask=None):
    """Number of pixels where a != b (optionally only where mask is white)."""
    d = ImageChops.difference(a, b).convert("L").point(lambda v: 255 if v else 0)
    if mask is not None:
        d = ImageChops.multiply(d, mask)
    return round(ImageStat.Stat(d).sum[0] / 255.0)


def check(edit, frame):
    name = os.path.basename(edit)[:-len(".glsl")]
    clip = os.path.join(STUDIO, "originals", name + ".mp4")
    results = []
    for path, tail in ((edit, "composite.glsl"), (render.state_of(edit)[0], "statepass.glsl")):
        if path:
            r = compile_pass(path, tail)
            results.append((f"compile {os.path.basename(path)}", None if r is None else r[0], "" if r is None or r[0] else r[1][-400:]))
    with tempfile.TemporaryDirectory() as tmp:
        ref = os.path.join(tmp, "ref.png")
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", clip, "-vf", f"select='eq(n,{frame})'",
                        "-frames:v", "1", ref], check=True)
        src = Image.open(ref).convert("RGB")
        final = still(edit, clip, frame, tmp, "final")
        zero = still(edit, clip, frame, tmp, "zero", ["--mix", "0"])
        matte = still(edit, clip, frame, tmp, "matte", ["--view", "matte"]).convert("L")
    total = src.size[0] * src.size[1]
    outside = matte.point(lambda v: 255 if v == 0 else 0)
    inside = matte.point(lambda v: 255 if v > 0 else 0)
    n_in = round(ImageStat.Stat(inside).sum[0] / 255.0)
    n0 = differs(zero, src)
    results.append(("zero mix reproduces the input", n0 == 0, f"{n0} px differ"))
    n_out = differs(final, src, outside)
    results.append(("protected pixels unchanged", n_out == 0, f"{n_out} px differ outside the matte"))
    n_changed = differs(final, src, inside)
    share = n_in / total
    # a selection over nearly everything is usually a broken key; a style edit declares it with '// @whole-frame'
    whole = "@whole-frame" in open(edit).read()
    ok = 0.001 < share and (whole or share < 0.95) and n_changed > 0.2 * n_in
    results.append(("edit acts inside the matte", ok, f"matte covers {share:.1%}, {n_changed / max(n_in, 1):.0%} of it changed"))
    return results


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("edits", nargs="*")
    ap.add_argument("--frame", type=int, default=80)
    a = ap.parse_args()
    root = os.path.join(STUDIO, "shaders")
    hosts = {"common.glsl", "composite.glsl", "statepass.glsl"}
    edits = a.edits or [os.path.join(root, f) for f in sorted(os.listdir(root))
                        if f.endswith(".glsl") and not f.endswith(".state.glsl") and f not in hosts]
    failed = 0
    for edit in edits:
        print(os.path.basename(edit))
        try:
            results = check(edit, a.frame)
        except Exception as exc:  # render or shader failure
            print("  FAIL render:", str(exc).strip()[-600:])
            failed += 1
            continue
        for label, ok, note in results:
            mark = "skip" if ok is None else ("ok  " if ok else "FAIL")
            print(f"  {mark} {label}" + (f"  ({note})" if note and ok is not None else ""))
            failed += ok is False
    if shutil.which("glslangValidator") is None:
        print("note: glslangValidator not found, compile checks were skipped")
    sys.exit(1 if failed else 0)


if __name__ == "__main__":
    main()
