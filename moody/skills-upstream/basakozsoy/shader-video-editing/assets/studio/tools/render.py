#!/usr/bin/env python3
"""Render a shader-only video edit in headless WebGL2.

Each video frame is uploaded as uPlate. An optional state pass (a ping-pong float buffer that reads its own
previous output) tracks on the GPU; the composite draws the edit. Nothing but GLSL touches the pixels.

    render.py shaders/soap-bubble.glsl                  # originals/soap-bubble.mp4 -> renders/soap-bubble.mp4
    render.py shaders/my-edit.glsl -i clip.mp4 -o out.mp4
    render.py shaders/soap-bubble.glsl --still 0 80 --view matte    # lossless PNG stills
    render.py shaders/autumn-tree.glsl --mix 0.5

An operator is one <name>.glsl with selection() and material() (see shaders/composite.glsl), and optionally
<name>.state.glsl with update(), whose header carries the buffer size:  @state 4x1
Chrome: $CHROME, else a system Chrome/Chromium, else Playwright's Chromium.
"""
import argparse, base64, glob, os, re, shutil, subprocess, sys, tempfile, time
from playwright.sync_api import sync_playwright

STUDIO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def host(name):
    return open(os.path.join(STUDIO, "shaders", name)).read()


VIEWS = {"edit": 0, "base": 1, "wipe": 2, "matte": 3}


CHROME_PATHS = ["/usr/bin/google-chrome", "/usr/bin/chromium", "/usr/bin/chromium-browser",
                "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"]

PAGE = r"""
<canvas id=c></canvas>
<script>
let VERT, VIEW = 0, MIX = 1, gl, W, H, progImg, progState, vid, state = [], fbo = [], cur = 0, SW = 0, SH = 0, vao;
function compile(src) {
  const vs = gl.createShader(gl.VERTEX_SHADER);
  gl.shaderSource(vs, VERT); gl.compileShader(vs);
  const fs = gl.createShader(gl.FRAGMENT_SHADER);
  gl.shaderSource(fs, src); gl.compileShader(fs);
  if (!gl.getShaderParameter(fs, gl.COMPILE_STATUS)) throw new Error(gl.getShaderInfoLog(fs));
  const p = gl.createProgram(); gl.attachShader(p, vs); gl.attachShader(p, fs); gl.linkProgram(p);
  if (!gl.getProgramParameter(p, gl.LINK_STATUS)) throw new Error(gl.getProgramInfoLog(p));
  return p;
}
function setup(w, h, vert, imgSrc, stateSrc, sw, sh, view, mix) {
  VERT = vert; VIEW = view; MIX = mix; W = w; H = h; const c = document.getElementById('c'); c.width = w; c.height = h;
  gl = c.getContext('webgl2', {preserveDrawingBuffer: true, antialias: false, alpha: false, premultipliedAlpha: false});
  if (!gl) throw new Error('no webgl2');
  gl.getExtension('EXT_color_buffer_float');
  vao = gl.createVertexArray(); gl.bindVertexArray(vao);
  progImg = compile(imgSrc);
  vid = gl.createTexture();
  if (stateSrc) {
    progState = compile(stateSrc); SW = sw; SH = sh;
    for (let i = 0; i < 2; i++) {
      const t = gl.createTexture(); gl.bindTexture(gl.TEXTURE_2D, t);
      gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA32F, sw, sh, 0, gl.RGBA, gl.FLOAT, null);
      gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, gl.NEAREST);
      gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MAG_FILTER, gl.NEAREST);
      gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_S, gl.CLAMP_TO_EDGE);
      gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE);
      const f = gl.createFramebuffer(); gl.bindFramebuffer(gl.FRAMEBUFFER, f);
      gl.framebufferTexture2D(gl.FRAMEBUFFER, gl.COLOR_ATTACHMENT0, gl.TEXTURE_2D, t, 0);
      gl.clearColor(0,0,0,0); gl.clear(gl.COLOR_BUFFER_BIT);
      state.push(t); fbo.push(f);
    }
  }
  return gl.getParameter(gl.RENDERER) + ' | ' + (gl.getExtension('WEBGL_debug_renderer_info') ?
    gl.getParameter(gl.getExtension('WEBGL_debug_renderer_info').UNMASKED_RENDERER_WEBGL) : '');
}
function bindUniforms(p, frame, time, phase, prevState) {
  gl.useProgram(p);
  gl.uniform2f(gl.getUniformLocation(p, 'uSize'), W, H);
  gl.uniform1f(gl.getUniformLocation(p, 'uTime'), time);
  gl.uniform1i(gl.getUniformLocation(p, 'uFrame'), frame);
  gl.uniform1f(gl.getUniformLocation(p, 'uPhase'), phase);
  gl.uniform1f(gl.getUniformLocation(p, 'uMix'), MIX);
  gl.uniform1i(gl.getUniformLocation(p, 'uView'), VIEW);
  gl.uniform1f(gl.getUniformLocation(p, 'uWipe'), 0.5);
  gl.activeTexture(gl.TEXTURE0); gl.bindTexture(gl.TEXTURE_2D, vid);
  gl.uniform1i(gl.getUniformLocation(p, 'uPlate'), 0);
  gl.activeTexture(gl.TEXTURE1); gl.bindTexture(gl.TEXTURE_2D, prevState);
  gl.uniform1i(gl.getUniformLocation(p, 'uState'), 1);
}
async function frame(b64, n, time, phase, quality, png) {
  const img = new Image(); img.src = 'data:image/png;base64,' + b64; await img.decode();
  gl.activeTexture(gl.TEXTURE0); gl.bindTexture(gl.TEXTURE_2D, vid);
  gl.pixelStorei(gl.UNPACK_FLIP_Y_WEBGL, true);
  gl.pixelStorei(gl.UNPACK_COLORSPACE_CONVERSION_WEBGL, gl.NONE);
  gl.pixelStorei(gl.UNPACK_PREMULTIPLY_ALPHA_WEBGL, false);
  gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA8, gl.RGBA, gl.UNSIGNED_BYTE, img);
  gl.generateMipmap(gl.TEXTURE_2D);
  gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, gl.LINEAR_MIPMAP_LINEAR);
  gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MAG_FILTER, gl.LINEAR);
  gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_S, gl.MIRRORED_REPEAT);
  gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_T, gl.MIRRORED_REPEAT);
  let st = null;
  if (progState) {
    const nxt = 1 - cur;
    gl.bindFramebuffer(gl.FRAMEBUFFER, fbo[nxt]); gl.viewport(0, 0, SW, SH);
    bindUniforms(progState, n, time, phase, state[cur]);
    gl.drawArrays(gl.TRIANGLES, 0, 3);
    cur = nxt; st = state[cur];
  }
  gl.bindFramebuffer(gl.FRAMEBUFFER, null); gl.viewport(0, 0, W, H);
  bindUniforms(progImg, n, time, phase, st);
  gl.drawArrays(gl.TRIANGLES, 0, 3);
  gl.finish();
  const err = gl.getError();
  if (gl.isContextLost() || err) throw new Error('WebGL ' + (gl.isContextLost() ? 'context lost' : 'error ' + err) + ' at frame ' + n);
  const c = document.getElementById('c');
  return (png ? c.toDataURL('image/png') : c.toDataURL('image/jpeg', quality)).split(',')[1];
}
function readState() {
  if (!progState) return null;
  gl.bindFramebuffer(gl.FRAMEBUFFER, fbo[cur]);
  const a = new Float32Array(SW * SH * 4); gl.readPixels(0, 0, SW, SH, gl.RGBA, gl.FLOAT, a);
  return Array.from(a);
}
</script>
"""


def wrap(path, defines, tail):
    """common.glsl + #defines + the operator + its host entry (composite for an edit, statepass for a state pass)."""
    version, rest = host("common.glsl").split("\n", 1)
    d = "".join(f"#define {k} {v}\n" for k, v in defines)
    return version + "\n" + d + rest + open(path).read() + "\n" + host(tail)


def state_of(shader):
    """(path, 'WxH') of the operator's state pass, or (None, None)."""
    path = shader[:-len(".glsl")] + ".state.glsl"
    if not os.path.exists(path):
        return None, None
    m = re.search(r"@state\s+(\d+x\d+)", open(path).readline())
    return path, m.group(1) if m else "4x1"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("shader", help="operator: shaders/<name>.glsl (and <name>.state.glsl beside it, if any)")
    ap.add_argument("-i", "--input", help="clip to edit (default: originals/<name>.mp4)")
    ap.add_argument("-o", "--out")
    ap.add_argument("--frames", default=":")
    ap.add_argument("--still", nargs="*", help="frame indices: write stills instead of a video")
    ap.add_argument("--view", choices=VIEWS, default="edit", help="edit, base, wipe (base | edit) or the selection matte")
    ap.add_argument("--mix", type=float, default=1.0, help="strength of the edit; 0 reproduces the clip")
    ap.add_argument("--define", action="append", default=[], help="NAME=VALUE macro, for operators with compile-time variants")
    ap.add_argument("--fps", type=float, default=24.0)
    a = ap.parse_args()
    name = os.path.basename(a.shader)[:-len(".glsl")]
    a.src = a.input or os.path.join(STUDIO, "originals", name + ".mp4")
    if not os.path.exists(a.src):
        sys.exit(f"no clip: pass -i CLIP.mp4 (looked for {a.src})")
    a.state, size = state_of(a.shader)
    if not a.out:
        os.makedirs(os.path.join(STUDIO, "renders"), exist_ok=True)
        a.out = os.path.join(STUDIO, "renders", name if a.still else name + ".mp4")
    defines = [d.split("=", 1) if "=" in d else [d, "1"] for d in a.define]

    tmp = tempfile.mkdtemp(prefix="frames_")
    subprocess.run(["ffmpeg", "-v", "error", "-i", a.src, "-compression_level", "1", f"{tmp}/%05d.png"], check=True)
    files = sorted(glob.glob(f"{tmp}/*.png"))
    n_total = len(files)
    w, h = map(int, subprocess.check_output(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries",
                                             "stream=width,height", "-of", "csv=p=0", a.src]).decode().strip().split(","))
    lo, hi = a.frames.split(":")
    lo = int(lo) if lo else 0; hi = int(hi) if hi else n_total
    stills = set(int(s) for s in a.still) if a.still else None
    sw, sh = map(int, (size or "4x1").split("x"))

    with sync_playwright() as p:
        chrome = os.environ.get("CHROME") or next((c for c in CHROME_PATHS if os.path.exists(c)), None)
        b = p.chromium.launch(executable_path=chrome, headless=True,   # None -> Playwright's own Chromium
                              args=["--no-sandbox", "--use-gl=angle", "--use-angle=swiftshader",
                                    "--enable-unsafe-swiftshader", "--ignore-gpu-blocklist"])
        pg = b.new_page(viewport={"width": 200, "height": 200})
        pg.set_content(PAGE)
        info = pg.evaluate("([w,h,v,i,s,sw,sh,view,mix]) => setup(w,h,v,i,s,sw,sh,view,mix)",
                           [w, h, host("fullscreen.vert"), wrap(a.shader, defines, "composite.glsl"),
                            wrap(a.state, defines, "statepass.glsl") if a.state else None, sw, sh, VIEWS[a.view], a.mix])
        print("GL:", info, flush=True)
        ff = None
        if stills is None:
            tmp_out = a.out + ".part.mp4"
            ff = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "image2pipe", "-framerate", str(a.fps),
                                   "-c:v", "mjpeg", "-i", "-", "-c:v", "libx264", "-crf", "16", "-preset", "medium",
                                   "-pix_fmt", "yuv420p", "-movflags", "+faststart", tmp_out], stdin=subprocess.PIPE)
        t0 = time.time()
        # State is causal: always run from frame 0 so the tracker sees the whole history.
        for i in range(0, hi):
            b64 = base64.b64encode(open(files[i], "rb").read()).decode()
            need = (stills is None and i >= lo) or (stills is not None and i in stills)
            if not need and not a.state:
                continue
            out = pg.evaluate("([b,n,t,d,q,p]) => frame(b,n,t,d,q,p)", [b64, i, i / a.fps, i / n_total, 0.97, stills is not None])
            if stills is not None:
                if i in stills:
                    open(f"{a.out}_{i:03d}.png", "wb").write(base64.b64decode(out))
                    st = pg.evaluate("readState()")
                    if st:
                        print("state @", i, [[round(v, 4) for v in st[k:k + 4]] for k in range(0, min(len(st), 4 * sw), 4)], flush=True)
            elif i >= lo:
                ff.stdin.write(base64.b64decode(out))
            if i % 20 == 0:
                print(f"frame {i}/{hi} {time.time()-t0:.1f}s", flush=True)
        if ff:
            ff.stdin.close()
            if ff.wait() == 0:
                os.replace(tmp_out, a.out)
            else:
                sys.exit("ffmpeg failed")
        b.close()
    shutil.rmtree(tmp, ignore_errors=True)
    print("done", round(time.time() - t0, 1), "s")


if __name__ == "__main__":
    main()
