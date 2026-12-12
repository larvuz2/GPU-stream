#!/usr/bin/env python3
"""Look at a clip before writing a shader for it.

    inspect_clip.py CLIP.mp4 [-o DIR] [--frames 6] [--grid 10]

Writes into DIR (default: next to the clip):
  sheet.jpg   evenly spaced frames in one row: does the camera move? does the subject move?
  grid.jpg    the middle frame at full size with a labelled pixel grid, for placing masks and anchor points
Prints size, frame rate and frame count. Needs ffmpeg and ffprobe.
"""
import argparse, os, subprocess


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("clip"); ap.add_argument("-o", "--out")
    ap.add_argument("--frames", type=int, default=6); ap.add_argument("--grid", type=int, default=10)
    a = ap.parse_args()
    out = a.out or os.path.dirname(os.path.abspath(a.clip))
    os.makedirs(out, exist_ok=True)
    probe = subprocess.check_output(["ffprobe", "-v", "error", "-select_streams", "v:0", "-count_frames",
                                     "-show_entries", "stream=width,height,r_frame_rate,nb_read_frames",
                                     "-of", "csv=p=0", a.clip]).decode().strip().split(",")
    w, h, rate, n = int(probe[0]), int(probe[1]), probe[2], int(probe[3])
    print(f"{w}x{h}  {rate} fps  {n} frames")
    step = max((n - 1) // max(a.frames - 1, 1), 1)
    picks = "+".join(f"eq(n,{min(i * step, n - 1)})" for i in range(a.frames))
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", a.clip, "-vf",
                    f"select='{picks}',scale=480:-1,tile={a.frames}x1", "-frames:v", "1", "-q:v", "3",
                    os.path.join(out, "sheet.jpg")], check=True)
    cw, ch = w / a.grid, h / a.grid
    labels = "".join(
        f",drawtext=text='{int(i * cw)}':x={i * cw + 3}:y=3:fontsize=14:fontcolor=cyan"
        f",drawtext=text='{int(i * ch)}':x=3:y={i * ch + 3}:fontsize=14:fontcolor=cyan" for i in range(1, a.grid))
    vf = f"select='eq(n,{n // 2})',drawgrid=w={cw}:h={ch}:t=1:c=cyan@0.5"
    try:
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", a.clip, "-vf", vf + labels, "-frames:v", "1",
                        "-q:v", "3", os.path.join(out, "grid.jpg")], check=True)
    except subprocess.CalledProcessError:  # ffmpeg built without drawtext
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", a.clip, "-vf", vf, "-frames:v", "1",
                        "-q:v", "3", os.path.join(out, "grid.jpg")], check=True)
        print(f"grid cells are {cw:.1f} x {ch:.1f} px (no labels: ffmpeg lacks drawtext)")
    print("wrote", os.path.join(out, "sheet.jpg"), os.path.join(out, "grid.jpg"))


if __name__ == "__main__":
    main()
