// Paints scene.glsl at 1080x1920 and writes it twice: as painted, and flat and cold, as a camera's unprocessed frame looks.
const { chromium } = require('playwright');
const fs = require('fs');
const out = process.argv[2];
(async () => {
  const browser = await chromium.launch({ args: ['--use-gl=swiftshader', '--enable-unsafe-swiftshader'] });
  const page = await browser.newPage();
  const shader = fs.readFileSync(__dirname + '/scene.glsl', 'utf8');
  const shots = await page.evaluate((shader) => {
    const c = document.createElement('canvas'); c.width = 1080; c.height = 1920;
    const gl = c.getContext('webgl', { preserveDrawingBuffer: true });
    const p = gl.createProgram();
    for (const [type, src] of [[gl.VERTEX_SHADER, 'attribute vec2 a;void main(){gl_Position=vec4(a,0,1);}'], [gl.FRAGMENT_SHADER, shader]]) {
      const s = gl.createShader(type); gl.shaderSource(s, src); gl.compileShader(s);
      if (!gl.getShaderParameter(s, gl.COMPILE_STATUS)) throw new Error(gl.getShaderInfoLog(s));
      gl.attachShader(p, s);
    }
    gl.linkProgram(p); gl.useProgram(p);
    gl.bindBuffer(gl.ARRAY_BUFFER, gl.createBuffer());
    gl.bufferData(gl.ARRAY_BUFFER, new Float32Array([-1, -1, 3, -1, -1, 3]), gl.STATIC_DRAW);
    gl.enableVertexAttribArray(0); gl.vertexAttribPointer(0, 2, gl.FLOAT, false, 0, 0);
    gl.uniform2f(gl.getUniformLocation(p, 'res'), 1080, 1920);
    gl.drawArrays(gl.TRIANGLES, 0, 3);
    const painted = c.toDataURL('image/jpeg', 0.95);
    const flat = document.createElement('canvas'); flat.width = 1080; flat.height = 1920;
    const x = flat.getContext('2d'); x.drawImage(c, 0, 0);
    const im = x.getImageData(0, 0, 1080, 1920); const d = im.data;
    for (let i = 0; i < d.length; i += 4) {
      const l = 0.2126 * d[i] + 0.7152 * d[i + 1] + 0.0722 * d[i + 2];
      // less color, less contrast, a stop darker, a blue cast, and a veil of haze
      const f = (v, cast) => (34 + 0.40 * (l + 0.42 * (v - l))) * cast;
      d[i] = f(d[i], 0.90); d[i + 1] = f(d[i + 1], 0.99); d[i + 2] = f(d[i + 2], 1.13);
    }
    x.putImageData(im, 0, 0);
    return { painted, flat: flat.toDataURL('image/jpeg', 0.95) };
  }, shader);
  for (const [k, v] of Object.entries(shots)) fs.writeFileSync(`${out}/${k}.jpg`, Buffer.from(v.split(',')[1], 'base64'));
  await browser.close();
})();
