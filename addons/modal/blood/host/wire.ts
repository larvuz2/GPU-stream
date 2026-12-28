/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * The host's side of the wire `kit/moody/gl.blood` writes: the table of numbers and a runner that turns a frame's
 * words into WebGL2 calls. The runner reads the module's memory in place, keeps what it has set so that a command
 * repeating it costs nothing, and allocates only where an object is created. A test reads this table and the
 * encoder's and holds them equal.
 * @module
 */

import type { Memory } from './wasm.ts';

/** Every number of the wire, under the names `gl.blood` gives them. */
export const WIRE = {
    OP_PROGRAM: 1,
    OP_BLOCK: 2,
    OP_UNIFORM_NAME: 3,
    OP_UNIFORM: 4,
    OP_USE: 5,
    OP_BUFFER: 6,
    OP_BUFFER_SUB: 7,
    OP_VAO: 8,
    OP_BIND_VAO: 9,
    OP_TEXTURE: 10,
    OP_SAMPLER: 11,
    OP_TEXTURE_DATA: 12,
    OP_MIPMAPS: 13,
    OP_BIND_TEXTURE: 14,
    OP_RENDERBUFFER: 15,
    OP_TARGET: 16,
    OP_BIND_TARGET: 17,
    OP_BLIT: 18,
    OP_INVALIDATE: 19,
    OP_BIND_UNIFORM: 20,
    OP_VIEWPORT: 21,
    OP_SCISSOR: 22,
    OP_CLEAR: 23,
    OP_CLEAR_ATTACHMENT: 24,
    OP_DEPTH: 25,
    OP_CULL: 26,
    OP_BLEND: 27,
    OP_COLOR_MASK: 28,
    OP_POLYGON_OFFSET: 29,
    OP_DRAW: 30,
    OP_DRAW_ELEMENTS: 31,
    OP_DELETE: 32,
    OP_LEVELS: 33,
    FMT_R8: 1,
    FMT_RG8: 2,
    FMT_RGBA8: 3,
    FMT_SRGB8_ALPHA8: 4,
    FMT_R16F: 5,
    FMT_RG16F: 6,
    FMT_RGBA16F: 7,
    FMT_R11F_G11F_B10F: 8,
    FMT_R32F: 9,
    FMT_RGBA32F: 10,
    FMT_DEPTH16: 11,
    FMT_DEPTH24: 12,
    FMT_DEPTH32F: 13,
    FMT_DEPTH24_STENCIL8: 14,
    TEX_2D: 0,
    TEX_CUBE: 1,
    TEX_3D: 2,
    TEX_ARRAY: 3,
    FILTER_NEAREST: 0,
    FILTER_LINEAR: 1,
    FILTER_NEAREST_MIP_NEAREST: 2,
    FILTER_LINEAR_MIP_NEAREST: 3,
    FILTER_LINEAR_MIP_LINEAR: 4,
    FILTER_NEAREST_MIP_LINEAR: 5,
    WRAP_CLAMP: 0,
    WRAP_REPEAT: 1,
    WRAP_MIRROR: 2,
    FUNC_NEVER: 0,
    FUNC_LESS: 1,
    FUNC_EQUAL: 2,
    FUNC_LEQUAL: 3,
    FUNC_GREATER: 4,
    FUNC_NOTEQUAL: 5,
    FUNC_GEQUAL: 6,
    FUNC_ALWAYS: 7,
    FUNC_NONE: 8,
    MODE_POINTS: 0,
    MODE_LINES: 1,
    MODE_LINE_STRIP: 3,
    MODE_TRIANGLES: 4,
    MODE_TRIANGLE_STRIP: 5,
    ELEM_F32: 0,
    ELEM_U8: 1,
    ELEM_I8: 2,
    ELEM_U16: 3,
    ELEM_I16: 4,
    ELEM_U32: 5,
    ELEM_I32: 6,
    ELEM_F16: 7,
    ATTR_NORMALIZED: 1,
    ATTR_INTEGER: 2,
    BUF_VERTEX: 0,
    BUF_INDEX: 1,
    BUF_UNIFORM: 2,
    USAGE_STATIC: 0,
    USAGE_DYNAMIC: 1,
    USAGE_STREAM: 2,
    UNI_F1: 1,
    UNI_F2: 2,
    UNI_F3: 3,
    UNI_F4: 4,
    UNI_I1: 5,
    UNI_I2: 6,
    UNI_I3: 7,
    UNI_I4: 8,
    UNI_M3: 9,
    UNI_M4: 10,
    UNI_U1: 11,
    BLEND_ZERO: 0,
    BLEND_ONE: 1,
    BLEND_SRC_COLOR: 2,
    BLEND_ONE_MINUS_SRC_COLOR: 3,
    BLEND_SRC_ALPHA: 4,
    BLEND_ONE_MINUS_SRC_ALPHA: 5,
    BLEND_DST_ALPHA: 6,
    BLEND_ONE_MINUS_DST_ALPHA: 7,
    BLEND_DST_COLOR: 8,
    BLEND_ONE_MINUS_DST_COLOR: 9,
    EQUATION_ADD: 0,
    EQUATION_SUBTRACT: 1,
    EQUATION_REVERSE_SUBTRACT: 2,
    EQUATION_MIN: 3,
    EQUATION_MAX: 4,
    CULL_NONE: 0,
    CULL_BACK: 1,
    CULL_FRONT: 2,
    ATTACH_TEXTURE: 0,
    ATTACH_RENDERBUFFER: 1,
    ATTACH_NONE: 2,
    PART_COLOR: 1,
    PART_DEPTH: 2,
    PART_STENCIL: 4,
    DROP_COLOR0: 1,
    DROP_COLOR1: 2,
    DROP_COLOR2: 4,
    DROP_COLOR3: 8,
    DROP_DEPTH: 16,
    DROP_STENCIL: 32,
    KIND_PROGRAM: 0,
    KIND_BUFFER: 1,
    KIND_VAO: 2,
    KIND_TEXTURE: 3,
    KIND_RENDERBUFFER: 4,
    KIND_TARGET: 5,
} as const;

/** A program and the uniform locations its slots name. */
interface Program {
    handle: WebGLProgram;
    label: string;
    slots: (WebGLUniformLocation | null)[];
}

/** A buffer and the binding point it is uploaded through, which WebGL fixes at its first bind. */
interface Buffer {
    handle: WebGLBuffer;
    target: number;
}

/** A format's WebGL names and how its uploads are read. */
interface Format {
    internal: number;
    format: number;
    type: number;
    floats: boolean;
    depth: boolean;
    wide: boolean;
}

/** A texture and what its uploads need. */
interface Texture {
    handle: WebGLTexture;
    target: number;
    format: Format;
}

/** A render target and the draw buffers it writes. */
interface Target {
    handle: WebGLFramebuffer;
    buffers: number[];
}

const UPLOAD_UNIT = 31;
const UNITS = 32;

/**
 * The WebGL names of the wire's formats.
 * @param gl The context.
 * @returns The formats, indexed by their `FMT_` number.
 */
function formats(gl: WebGL2RenderingContext): (Format | undefined)[] {
    const f = (internal: number, format: number, type: number, floats = false, depth = false, wide = false): Format =>
        ({ internal, format, type, floats, depth, wide });
    return [
        undefined,
        f(gl.R8, gl.RED, gl.UNSIGNED_BYTE),
        f(gl.RG8, gl.RG, gl.UNSIGNED_BYTE),
        f(gl.RGBA8, gl.RGBA, gl.UNSIGNED_BYTE),
        f(gl.SRGB8_ALPHA8, gl.RGBA, gl.UNSIGNED_BYTE),
        f(gl.R16F, gl.RED, gl.FLOAT, true),
        f(gl.RG16F, gl.RG, gl.FLOAT, true),
        f(gl.RGBA16F, gl.RGBA, gl.FLOAT, true),
        f(gl.R11F_G11F_B10F, gl.RGB, gl.FLOAT, true),
        f(gl.R32F, gl.RED, gl.FLOAT, true, false, true),
        f(gl.RGBA32F, gl.RGBA, gl.FLOAT, true, false, true),
        f(gl.DEPTH_COMPONENT16, gl.DEPTH_COMPONENT, gl.UNSIGNED_SHORT, false, true),
        f(gl.DEPTH_COMPONENT24, gl.DEPTH_COMPONENT, gl.UNSIGNED_INT, false, true),
        f(gl.DEPTH_COMPONENT32F, gl.DEPTH_COMPONENT, gl.FLOAT, true, true),
        f(gl.DEPTH24_STENCIL8, gl.DEPTH_STENCIL, gl.UNSIGNED_INT_24_8, false, true),
    ];
}

/** Runs frames on one context. A lost context takes every object with it, so a restored one gets a new runner. */
export class Runner {
    private readonly gl: WebGL2RenderingContext;
    private readonly formats: (Format | undefined)[];
    private readonly anisotropy: EXT_texture_filter_anisotropic | null;
    private readonly anisotropyMax: number;
    private readonly floatLinear: boolean;
    private readonly maxSamples: number;
    private readonly decoder = new TextDecoder();
    private readonly programs: (Program | undefined)[] = [];
    private readonly buffers: (Buffer | undefined)[] = [];
    private readonly vaos: (WebGLVertexArrayObject | undefined)[] = [];
    private readonly textures: (Texture | undefined)[] = [];
    private readonly renderbuffers: (WebGLRenderbuffer | undefined)[] = [];
    private readonly targets: (Target | undefined)[] = [];
    private readonly drops: (number[] | undefined)[] = [];
    private readonly single: number[][];
    private readonly screen: number[];
    private program = 0;
    private vao = 0;
    private target = 0;
    private unit = 0;
    private readonly bound = new Int32Array(UNITS);
    private readonly state = new Float64Array(24).fill(Number.NaN);
    private readonly uniformBindings = new Float64Array(3 * 36).fill(Number.NaN);

    /**
     * @param gl A context whose `EXT_color_buffer_float` the caller has enabled.
     */
    constructor(gl: WebGL2RenderingContext) {
        this.gl = gl;
        this.formats = formats(gl);
        this.anisotropy = gl.getExtension('EXT_texture_filter_anisotropic');
        const most: unknown = this.anisotropy === null ? 1 : gl.getParameter(this.anisotropy.MAX_TEXTURE_MAX_ANISOTROPY_EXT);
        this.anisotropyMax = typeof most === 'number' ? most : 1;
        this.floatLinear = gl.getExtension('OES_texture_float_linear') !== null;
        const samples: unknown = gl.getParameter(gl.MAX_SAMPLES);
        this.maxSamples = typeof samples === 'number' ? samples : 0;
        this.single = [0, 1, 2, 3].map((i) => [0, 1, 2, 3].slice(0, i + 1).map((j) => (i === j ? gl.COLOR_ATTACHMENT0 + j : gl.NONE)));
        this.screen = [gl.BACK];
        gl.pixelStorei(gl.UNPACK_ALIGNMENT, 1);
    }

    /**
     * Runs one frame.
     * @param m The module's memory.
     * @param at The frame's first word.
     * @param length The frame's length in words.
     * @throws {Error} On a shader that does not compile, a target that is not complete, or an unknown command.
     */
    run(m: Memory, at: number, length: number): void {
        const end = at + length;
        let next = at;
        while (next < end) {
            const header = m.u32[next] ?? 0;
            const op = header & 0xff;
            const words = header >>> 8;
            this.command(m, op, next + 1, words);
            next += words + 1;
        }
    }

    /** One word as an unsigned number. */
    private word(m: Memory, at: number): number {
        return m.u32[at] ?? 0;
    }

    /** One word as a float. */
    private float(m: Memory, at: number): number {
        return m.f32[at] ?? 0;
    }

    /** The text at `at`; the next field starts `words(length)` words later. */
    private text(m: Memory, at: number): string {
        const length = this.word(m, at);
        return this.decoder.decode(m.u8.slice((at + 1) * 4, (at + 1) * 4 + length));
    }

    /** The words a text or byte field takes, its length word included. */
    private skip(m: Memory, at: number): number {
        return 1 + ((this.word(m, at) + 3) >>> 2);
    }

    /** Whether the cached values from `key` on differ from these, which become the cached ones. */
    private changed(key: number, a: number, b = 0, c = 0, d = 0, e = 0, f = 0, g = 0): boolean {
        const s = this.state;
        if (s[key] === a && s[key + 1] === b && s[key + 2] === c && s[key + 3] === d && s[key + 4] === e && s[key + 5] === f
            && s[key + 6] === g) return false;
        s[key] = a;
        s[key + 1] = b;
        s[key + 2] = c;
        s[key + 3] = d;
        s[key + 4] = e;
        s[key + 5] = f;
        s[key + 6] = g;
        return true;
    }

    /** Turns a capability on or off. */
    private toggle(capability: number, on: boolean): void {
        if (on) this.gl.enable(capability);
        else this.gl.disable(capability);
    }

    /** Binds a vertex array by its number. */
    private bindVao(id: number): void {
        if (this.vao === id) return;
        this.vao = id;
        this.gl.bindVertexArray(this.vaos[id] ?? null);
    }

    /** Makes a program current. */
    private use(id: number): void {
        if (this.program === id) return;
        this.program = id;
        this.gl.useProgram(this.programs[id]?.handle ?? null);
    }

    /** Selects a texture unit. */
    private activate(unit: number): void {
        if (this.unit === unit) return;
        this.unit = unit;
        this.gl.activeTexture(this.gl.TEXTURE0 + unit);
    }

    /** Binds a texture on the upload unit so that it can be changed without disturbing the units draws read. */
    private edit(id: number): Texture | undefined {
        const texture = this.textures[id];
        if (texture === undefined) return undefined;
        this.activate(UPLOAD_UNIT);
        this.gl.bindTexture(texture.target, texture.handle);
        return texture;
    }

    /** Compiles one stage, naming the pass and the source line where it fails. */
    private compile(kind: number, label: string, source: string): WebGLShader {
        const gl = this.gl;
        const shader = gl.createShader(kind);
        if (shader === null) throw new Error(`${label}: no shader could be created`);
        gl.shaderSource(shader, source);
        gl.compileShader(shader);
        if (gl.getShaderParameter(shader, gl.COMPILE_STATUS) !== true && !gl.isContextLost()) {
            const log = gl.getShaderInfoLog(shader) ?? '';
            const line = /ERROR: \d+:(\d+)/.exec(log)?.[1];
            const code = line === undefined ? '' : `\n  line ${line}: ${source.split('\n')[Number(line) - 1]?.trim() ?? ''}`;
            const stage = kind === gl.VERTEX_SHADER ? 'vertex' : 'fragment';
            throw new Error(`shader ${label} (${stage}): ${log.trim()}${code}`);
        }
        return shader;
    }

    /** `OP_PROGRAM`. */
    private createProgram(m: Memory, at: number): void {
        const gl = this.gl;
        const id = this.word(m, at);
        let next = at + 1;
        const label = this.text(m, next);
        next += this.skip(m, next);
        const vertex = this.text(m, next);
        next += this.skip(m, next);
        const fragment = this.text(m, next);
        next += this.skip(m, next);
        const handle = gl.createProgram();
        const vs = this.compile(gl.VERTEX_SHADER, label, vertex);
        const fs = this.compile(gl.FRAGMENT_SHADER, label, fragment);
        gl.attachShader(handle, vs);
        gl.attachShader(handle, fs);
        const attributes = this.word(m, next);
        next += 1;
        for (let location = 0; location < attributes; location += 1) {
            gl.bindAttribLocation(handle, location, this.text(m, next));
            next += this.skip(m, next);
        }
        gl.linkProgram(handle);
        if (gl.getProgramParameter(handle, gl.LINK_STATUS) !== true && !gl.isContextLost()) {
            throw new Error(`shader ${label} (link): ${(gl.getProgramInfoLog(handle) ?? '').trim()}`);
        }
        gl.deleteShader(vs);
        gl.deleteShader(fs);
        this.remove(WIRE.KIND_PROGRAM, id);
        this.programs[id] = { handle, label, slots: [] };
    }

    /** `OP_UNIFORM`, applied to the program in use. */
    private uniform(m: Memory, at: number, words: number): void {
        const gl = this.gl;
        const location = this.programs[this.program]?.slots[this.word(m, at)] ?? null;
        if (location === null) return;
        const from = at + 2;
        const count = words - 2;
        switch (this.word(m, at + 1)) {
            case WIRE.UNI_F1: gl.uniform1fv(location, m.f32, from, count); break;
            case WIRE.UNI_F2: gl.uniform2fv(location, m.f32, from, count); break;
            case WIRE.UNI_F3: gl.uniform3fv(location, m.f32, from, count); break;
            case WIRE.UNI_F4: gl.uniform4fv(location, m.f32, from, count); break;
            case WIRE.UNI_I1: gl.uniform1iv(location, m.i32, from, count); break;
            case WIRE.UNI_I2: gl.uniform2iv(location, m.i32, from, count); break;
            case WIRE.UNI_I3: gl.uniform3iv(location, m.i32, from, count); break;
            case WIRE.UNI_I4: gl.uniform4iv(location, m.i32, from, count); break;
            case WIRE.UNI_U1: gl.uniform1uiv(location, m.u32, from, count); break;
            case WIRE.UNI_M3: gl.uniformMatrix3fv(location, false, m.f32, from, count); break;
            case WIRE.UNI_M4: gl.uniformMatrix4fv(location, false, m.f32, from, count); break;
            default: throw new Error('unknown uniform type');
        }
    }

    /** `OP_BUFFER`: creates or replaces a buffer's storage. */
    private createBuffer(m: Memory, at: number): void {
        const gl = this.gl;
        const id = this.word(m, at);
        const target = this.word(m, at + 1) === WIRE.BUF_INDEX ? gl.ELEMENT_ARRAY_BUFFER : gl.ARRAY_BUFFER;
        const usage = [gl.STATIC_DRAW, gl.DYNAMIC_DRAW, gl.STREAM_DRAW][this.word(m, at + 2)] ?? gl.STATIC_DRAW;
        const size = this.word(m, at + 3);
        const data = this.word(m, at + 4);
        let buffer = this.buffers[id];
        if (buffer === undefined || buffer.target !== target) {
            this.remove(WIRE.KIND_BUFFER, id);
            buffer = { handle: gl.createBuffer(), target };
            this.buffers[id] = buffer;
        }
        if (target === gl.ELEMENT_ARRAY_BUFFER) this.bindVao(0);
        gl.bindBuffer(target, buffer.handle);
        if (data === 0) gl.bufferData(target, size, usage);
        else gl.bufferData(target, m.u8, usage, (at + 5) * 4, data);
    }

    /** `OP_BUFFER_SUB`. */
    private writeBuffer(m: Memory, at: number): void {
        const gl = this.gl;
        const buffer = this.buffers[this.word(m, at)];
        const length = this.word(m, at + 2);
        if (buffer === undefined || length === 0) return;
        if (buffer.target === gl.ELEMENT_ARRAY_BUFFER) this.bindVao(0);
        gl.bindBuffer(buffer.target, buffer.handle);
        gl.bufferSubData(buffer.target, this.word(m, at + 1), m.u8, (at + 3) * 4, length);
    }

    /** `OP_VAO`. */
    private createVao(m: Memory, at: number): void {
        const gl = this.gl;
        const id = this.word(m, at);
        const types = [gl.FLOAT, gl.UNSIGNED_BYTE, gl.BYTE, gl.UNSIGNED_SHORT, gl.SHORT, gl.UNSIGNED_INT, gl.INT, gl.HALF_FLOAT];
        this.remove(WIRE.KIND_VAO, id);
        const vao = gl.createVertexArray();
        this.vaos[id] = vao;
        this.bindVao(id);
        gl.bindBuffer(gl.ELEMENT_ARRAY_BUFFER, this.buffers[this.word(m, at + 1)]?.handle ?? null);
        const count = this.word(m, at + 2);
        for (let i = 0; i < count; i += 1) {
            const a = at + 3 + i * 8;
            const location = this.word(m, a + 1);
            const size = this.word(m, a + 2);
            const type = types[this.word(m, a + 3)] ?? gl.FLOAT;
            const flags = this.word(m, a + 4);
            const stride = this.word(m, a + 5);
            const offset = this.word(m, a + 6);
            gl.bindBuffer(gl.ARRAY_BUFFER, this.buffers[this.word(m, a)]?.handle ?? null);
            gl.enableVertexAttribArray(location);
            if ((flags & WIRE.ATTR_INTEGER) !== 0) gl.vertexAttribIPointer(location, size, type, stride, offset);
            else gl.vertexAttribPointer(location, size, type, (flags & WIRE.ATTR_NORMALIZED) !== 0, stride, offset);
            gl.vertexAttribDivisor(location, this.word(m, a + 7));
        }
    }

    /** Sets a texture's filters on the upload unit, keeping to what its format can be filtered by. */
    private filter(texture: Texture, min: number, mag: number, compare: number): void {
        const gl = this.gl;
        const nearest = (texture.format.wide && !this.floatLinear) || (texture.format.depth && compare === WIRE.FUNC_NONE);
        const filters = [
            gl.NEAREST, gl.LINEAR, gl.NEAREST_MIPMAP_NEAREST, gl.LINEAR_MIPMAP_NEAREST, gl.LINEAR_MIPMAP_LINEAR,
            gl.NEAREST_MIPMAP_LINEAR,
        ];
        const reduced = min < WIRE.FILTER_NEAREST_MIP_NEAREST ? gl.NEAREST : gl.NEAREST_MIPMAP_NEAREST;
        gl.texParameteri(texture.target, gl.TEXTURE_MIN_FILTER, nearest ? reduced : filters[min] ?? gl.LINEAR);
        gl.texParameteri(texture.target, gl.TEXTURE_MAG_FILTER, nearest ? gl.NEAREST : filters[mag] ?? gl.LINEAR);
    }

    /** `OP_TEXTURE`. */
    private createTexture(m: Memory, at: number): void {
        const gl = this.gl;
        const id = this.word(m, at);
        const shape = this.word(m, at + 1);
        const format = this.formats[this.word(m, at + 2)];
        if (format === undefined) throw new Error(`texture ${id}: unknown format`);
        const width = this.word(m, at + 3);
        const height = this.word(m, at + 4);
        const depth = this.word(m, at + 5);
        const target = [gl.TEXTURE_2D, gl.TEXTURE_CUBE_MAP, gl.TEXTURE_3D, gl.TEXTURE_2D_ARRAY][shape] ?? gl.TEXTURE_2D;
        const full = 1 + Math.floor(Math.log2(Math.max(width, height, shape === WIRE.TEX_3D ? depth : 1)));
        const levels = Math.min(this.word(m, at + 6) || full, full);
        this.remove(WIRE.KIND_TEXTURE, id);
        const texture = { handle: gl.createTexture(), target, format };
        this.textures[id] = texture;
        this.edit(id);
        if (shape === WIRE.TEX_3D || shape === WIRE.TEX_ARRAY) {
            gl.texStorage3D(target, levels, format.internal, width, height, depth);
        } else {
            gl.texStorage2D(target, levels, format.internal, width, height);
        }
        this.filter(texture, levels > 1 ? WIRE.FILTER_LINEAR_MIP_LINEAR : WIRE.FILTER_LINEAR, WIRE.FILTER_LINEAR, WIRE.FUNC_NONE);
        gl.texParameteri(target, gl.TEXTURE_WRAP_S, gl.CLAMP_TO_EDGE);
        gl.texParameteri(target, gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE);
        gl.texParameteri(target, gl.TEXTURE_WRAP_R, gl.CLAMP_TO_EDGE);
    }

    /** `OP_SAMPLER`. */
    private sample(m: Memory, at: number): void {
        const gl = this.gl;
        const texture = this.edit(this.word(m, at));
        if (texture === undefined) return;
        const wraps = [gl.CLAMP_TO_EDGE, gl.REPEAT, gl.MIRRORED_REPEAT];
        const compare = this.word(m, at + 7);
        this.filter(texture, this.word(m, at + 1), this.word(m, at + 2), compare);
        gl.texParameteri(texture.target, gl.TEXTURE_WRAP_S, wraps[this.word(m, at + 3)] ?? gl.CLAMP_TO_EDGE);
        gl.texParameteri(texture.target, gl.TEXTURE_WRAP_T, wraps[this.word(m, at + 4)] ?? gl.CLAMP_TO_EDGE);
        gl.texParameteri(texture.target, gl.TEXTURE_WRAP_R, wraps[this.word(m, at + 5)] ?? gl.CLAMP_TO_EDGE);
        if (this.anisotropy !== null) {
            const wanted = Math.max(1, Math.min(this.word(m, at + 6), this.anisotropyMax));
            gl.texParameterf(texture.target, this.anisotropy.TEXTURE_MAX_ANISOTROPY_EXT, wanted);
        }
        gl.texParameteri(texture.target, gl.TEXTURE_COMPARE_MODE, compare === WIRE.FUNC_NONE ? gl.NONE : gl.COMPARE_REF_TO_TEXTURE);
        if (compare !== WIRE.FUNC_NONE) gl.texParameteri(texture.target, gl.TEXTURE_COMPARE_FUNC, gl.NEVER + compare);
    }

    /** `OP_TEXTURE_DATA`. */
    private writeTexture(m: Memory, at: number): void {
        const gl = this.gl;
        const texture = this.edit(this.word(m, at));
        if (texture === undefined) return;
        const { format, target } = texture;
        const level = this.word(m, at + 1);
        const x = this.word(m, at + 2);
        const y = this.word(m, at + 3);
        const z = this.word(m, at + 4);
        const width = this.word(m, at + 5);
        const height = this.word(m, at + 6);
        const depth = this.word(m, at + 7);
        const view = format.floats ? m.f32 : m.u8;
        const offset = format.floats ? at + 9 : (at + 9) * 4;
        if (target === gl.TEXTURE_3D || target === gl.TEXTURE_2D_ARRAY) {
            gl.texSubImage3D(target, level, x, y, z, width, height, depth, format.format, format.type, view, offset);
        } else {
            const face = target === gl.TEXTURE_CUBE_MAP ? gl.TEXTURE_CUBE_MAP_POSITIVE_X + z : target;
            gl.texSubImage2D(face, level, x, y, width, height, format.format, format.type, view, offset);
        }
    }

    /** `OP_RENDERBUFFER`. */
    private createRenderbuffer(m: Memory, at: number): void {
        const gl = this.gl;
        const id = this.word(m, at);
        const format = this.formats[this.word(m, at + 1)];
        if (format === undefined) throw new Error(`renderbuffer ${id}: unknown format`);
        const wanted = Math.min(this.word(m, at + 4), this.maxSamples);
        const held: unknown = wanted > 1 ? gl.getInternalformatParameter(gl.RENDERBUFFER, format.internal, gl.SAMPLES) : null;
        const most = held instanceof Int32Array ? held[0] ?? 0 : 0;
        this.remove(WIRE.KIND_RENDERBUFFER, id);
        const handle = gl.createRenderbuffer();
        this.renderbuffers[id] = handle;
        gl.bindRenderbuffer(gl.RENDERBUFFER, handle);
        const samples = wanted > 1 ? Math.min(wanted, most) : 0;
        gl.renderbufferStorageMultisample(gl.RENDERBUFFER, samples, format.internal, this.word(m, at + 2), this.word(m, at + 3));
    }

    /** Attaches what the four words at `at` name to the bound framebuffer. */
    private attach(m: Memory, at: number, point: number): void {
        const gl = this.gl;
        const kind = this.word(m, at);
        const id = this.word(m, at + 1);
        if (kind === WIRE.ATTACH_RENDERBUFFER) {
            gl.framebufferRenderbuffer(gl.FRAMEBUFFER, point, gl.RENDERBUFFER, this.renderbuffers[id] ?? null);
            return;
        }
        if (kind !== WIRE.ATTACH_TEXTURE) return;
        const texture = this.textures[id];
        if (texture === undefined) return;
        const level = this.word(m, at + 2);
        const layer = this.word(m, at + 3);
        if (texture.target === gl.TEXTURE_3D || texture.target === gl.TEXTURE_2D_ARRAY) {
            gl.framebufferTextureLayer(gl.FRAMEBUFFER, point, texture.handle, level, layer);
        } else {
            const face = texture.target === gl.TEXTURE_CUBE_MAP ? gl.TEXTURE_CUBE_MAP_POSITIVE_X + layer : gl.TEXTURE_2D;
            gl.framebufferTexture2D(gl.FRAMEBUFFER, point, face, texture.handle, level);
        }
    }

    /** `OP_TARGET`. */
    private createTarget(m: Memory, at: number): void {
        const gl = this.gl;
        const id = this.word(m, at);
        const colors = this.word(m, at + 1);
        const kept = this.target;
        this.remove(WIRE.KIND_TARGET, id);
        const handle = gl.createFramebuffer();
        gl.bindFramebuffer(gl.FRAMEBUFFER, handle);
        const buffers: number[] = [];
        for (let i = 0; i < colors; i += 1) {
            this.attach(m, at + 2 + i * 4, gl.COLOR_ATTACHMENT0 + i);
            buffers.push(this.word(m, at + 2 + i * 4) === WIRE.ATTACH_NONE ? gl.NONE : gl.COLOR_ATTACHMENT0 + i);
        }
        const depth = at + 2 + colors * 4;
        const kind = this.word(m, depth);
        const stencil = kind === WIRE.ATTACH_TEXTURE
            && this.textures[this.word(m, depth + 1)]?.format.internal === gl.DEPTH24_STENCIL8;
        this.attach(m, depth, stencil ? gl.DEPTH_STENCIL_ATTACHMENT : gl.DEPTH_ATTACHMENT);
        if (buffers.length === 0) buffers.push(gl.NONE);
        gl.drawBuffers(buffers);
        const status = gl.checkFramebufferStatus(gl.FRAMEBUFFER);
        this.targets[id] = { handle, buffers };
        this.target = kept;
        gl.bindFramebuffer(gl.FRAMEBUFFER, this.targets[kept]?.handle ?? null);
        if (status !== gl.FRAMEBUFFER_COMPLETE && !gl.isContextLost()) {
            throw new Error(`target ${id}: the framebuffer is not complete (0x${status.toString(16)})`);
        }
    }

    /** `OP_BLIT`. */
    private blit(m: Memory, at: number): void {
        const gl = this.gl;
        const from = this.targets[this.word(m, at)];
        const to = this.targets[this.word(m, at + 2)];
        const parts = this.word(m, at + 4);
        const toColor = this.word(m, at + 3);
        gl.bindFramebuffer(gl.READ_FRAMEBUFFER, from?.handle ?? null);
        gl.bindFramebuffer(gl.DRAW_FRAMEBUFFER, to?.handle ?? null);
        let mask = 0;
        if ((parts & WIRE.PART_COLOR) !== 0) {
            mask |= gl.COLOR_BUFFER_BIT;
            gl.readBuffer(from === undefined ? gl.BACK : gl.COLOR_ATTACHMENT0 + this.word(m, at + 1));
            gl.drawBuffers(to === undefined ? this.screen : this.single[toColor] ?? this.screen);
        }
        if ((parts & WIRE.PART_DEPTH) !== 0) mask |= gl.DEPTH_BUFFER_BIT;
        if ((parts & WIRE.PART_STENCIL) !== 0) mask |= gl.STENCIL_BUFFER_BIT;
        gl.blitFramebuffer(0, 0, this.word(m, at + 5), this.word(m, at + 6), 0, 0, this.word(m, at + 7), this.word(m, at + 8), mask,
            this.word(m, at + 9) === WIRE.FILTER_LINEAR ? gl.LINEAR : gl.NEAREST);
        if (to !== undefined && (parts & WIRE.PART_COLOR) !== 0) gl.drawBuffers(to.buffers);
        gl.bindFramebuffer(gl.FRAMEBUFFER, this.targets[this.target]?.handle ?? null);
    }

    /** `OP_INVALIDATE`. */
    private invalidate(bits: number): void {
        const gl = this.gl;
        const screen = this.target === 0;
        const key = bits | (screen ? 64 : 0);
        let list = this.drops[key];
        if (list === undefined) {
            list = [];
            for (let i = 0; i < 4; i += 1) {
                if ((bits & (1 << i)) !== 0) list.push(screen ? gl.COLOR : gl.COLOR_ATTACHMENT0 + i);
            }
            if ((bits & WIRE.DROP_DEPTH) !== 0) list.push(screen ? gl.DEPTH : gl.DEPTH_ATTACHMENT);
            if ((bits & WIRE.DROP_STENCIL) !== 0) list.push(screen ? gl.STENCIL : gl.STENCIL_ATTACHMENT);
            this.drops[key] = list;
        }
        gl.invalidateFramebuffer(gl.FRAMEBUFFER, list);
    }

    /** The WebGL name of a `BLEND_` factor. */
    private factor(code: number): number {
        const gl = this.gl;
        if (code === WIRE.BLEND_ZERO) return gl.ZERO;
        if (code === WIRE.BLEND_ONE) return gl.ONE;
        return gl.SRC_COLOR + code - WIRE.BLEND_SRC_COLOR;
    }

    /** The WebGL name of an `EQUATION_`. */
    private equation(code: number): number {
        const gl = this.gl;
        switch (code) {
            case WIRE.EQUATION_SUBTRACT: return gl.FUNC_SUBTRACT;
            case WIRE.EQUATION_REVERSE_SUBTRACT: return gl.FUNC_REVERSE_SUBTRACT;
            case WIRE.EQUATION_MIN: return gl.MIN;
            case WIRE.EQUATION_MAX: return gl.MAX;
            default: return gl.FUNC_ADD;
        }
    }

    /** `OP_DELETE`; a number naming nothing is left alone. */
    private remove(kind: number, id: number): void {
        const gl = this.gl;
        switch (kind) {
            case WIRE.KIND_PROGRAM: {
                if (this.program === id) this.use(0);
                gl.deleteProgram(this.programs[id]?.handle ?? null);
                this.programs[id] = undefined;
                break;
            }
            case WIRE.KIND_BUFFER: {
                gl.deleteBuffer(this.buffers[id]?.handle ?? null);
                this.buffers[id] = undefined;
                this.uniformBindings.fill(Number.NaN);
                break;
            }
            case WIRE.KIND_VAO: {
                if (this.vao === id) this.bindVao(0);
                gl.deleteVertexArray(this.vaos[id] ?? null);
                this.vaos[id] = undefined;
                break;
            }
            case WIRE.KIND_TEXTURE: {
                gl.deleteTexture(this.textures[id]?.handle ?? null);
                this.textures[id] = undefined;
                for (let unit = 0; unit < UNITS; unit += 1) if (this.bound[unit] === id) this.bound[unit] = 0;
                break;
            }
            case WIRE.KIND_RENDERBUFFER: {
                gl.deleteRenderbuffer(this.renderbuffers[id] ?? null);
                this.renderbuffers[id] = undefined;
                break;
            }
            case WIRE.KIND_TARGET: {
                if (this.target === id) {
                    this.target = 0;
                    gl.bindFramebuffer(gl.FRAMEBUFFER, null);
                }
                gl.deleteFramebuffer(this.targets[id]?.handle ?? null);
                this.targets[id] = undefined;
                break;
            }
            default: throw new Error('unknown object kind');
        }
    }

    /** One command whose `words` words start at `at`. */
    private command(m: Memory, op: number, at: number, words: number): void {
        const gl = this.gl;
        const a = this.word(m, at);
        switch (op) {
            case WIRE.OP_PROGRAM: this.createProgram(m, at); break;
            case WIRE.OP_BLOCK: {
                const program = this.programs[a];
                if (program === undefined) break;
                const index = gl.getUniformBlockIndex(program.handle, this.text(m, at + 2));
                if (index !== gl.INVALID_INDEX) gl.uniformBlockBinding(program.handle, index, this.word(m, at + 1));
                break;
            }
            case WIRE.OP_UNIFORM_NAME: {
                const program = this.programs[a];
                if (program === undefined) break;
                program.slots[this.word(m, at + 1)] = gl.getUniformLocation(program.handle, this.text(m, at + 2));
                break;
            }
            case WIRE.OP_UNIFORM: this.uniform(m, at, words); break;
            case WIRE.OP_USE: this.use(a); break;
            case WIRE.OP_BUFFER: this.createBuffer(m, at); break;
            case WIRE.OP_BUFFER_SUB: this.writeBuffer(m, at); break;
            case WIRE.OP_VAO: this.createVao(m, at); break;
            case WIRE.OP_BIND_VAO: this.bindVao(a); break;
            case WIRE.OP_TEXTURE: this.createTexture(m, at); break;
            case WIRE.OP_SAMPLER: this.sample(m, at); break;
            case WIRE.OP_TEXTURE_DATA: this.writeTexture(m, at); break;
            case WIRE.OP_MIPMAPS: {
                const texture = this.edit(a);
                if (texture !== undefined) gl.generateMipmap(texture.target);
                break;
            }
            case WIRE.OP_BIND_TEXTURE: {
                const id = this.word(m, at + 1);
                if (this.bound[a] === id) break;
                const before = this.textures[this.bound[a] ?? 0];
                const texture = this.textures[id];
                this.activate(a);
                if (before !== undefined && before.target !== texture?.target) gl.bindTexture(before.target, null);
                if (texture !== undefined) gl.bindTexture(texture.target, texture.handle);
                this.bound[a] = id;
                break;
            }
            case WIRE.OP_RENDERBUFFER: this.createRenderbuffer(m, at); break;
            case WIRE.OP_TARGET: this.createTarget(m, at); break;
            case WIRE.OP_BIND_TARGET: {
                if (this.target === a) break;
                this.target = a;
                gl.bindFramebuffer(gl.FRAMEBUFFER, this.targets[a]?.handle ?? null);
                break;
            }
            case WIRE.OP_BLIT: this.blit(m, at); break;
            case WIRE.OP_INVALIDATE: this.invalidate(a); break;
            case WIRE.OP_BIND_UNIFORM: {
                const id = this.word(m, at + 1);
                const offset = this.word(m, at + 2);
                const size = this.word(m, at + 3);
                const kept = this.uniformBindings;
                const key = a * 3;
                if (kept[key] === id && kept[key + 1] === offset && kept[key + 2] === size) break;
                kept[key] = id;
                kept[key + 1] = offset;
                kept[key + 2] = size;
                const handle = this.buffers[id]?.handle ?? null;
                if (size === 0) gl.bindBufferBase(gl.UNIFORM_BUFFER, a, handle);
                else gl.bindBufferRange(gl.UNIFORM_BUFFER, a, handle, offset, size);
                break;
            }
            case WIRE.OP_VIEWPORT: {
                const y = this.word(m, at + 1);
                const width = this.word(m, at + 2);
                const height = this.word(m, at + 3);
                if (this.changed(0, a, y, width, height)) gl.viewport(a, y, width, height);
                break;
            }
            case WIRE.OP_SCISSOR: {
                const y = this.word(m, at + 1);
                const width = this.word(m, at + 2);
                const height = this.word(m, at + 3);
                if (!this.changed(4, a, y, width, height)) break;
                this.toggle(gl.SCISSOR_TEST, width !== 0);
                gl.scissor(a, y, width, height);
                break;
            }
            case WIRE.OP_CLEAR: {
                let mask = 0;
                if ((a & WIRE.PART_COLOR) !== 0) {
                    mask |= gl.COLOR_BUFFER_BIT;
                    gl.clearColor(this.float(m, at + 1), this.float(m, at + 2), this.float(m, at + 3), this.float(m, at + 4));
                }
                if ((a & WIRE.PART_DEPTH) !== 0) {
                    mask |= gl.DEPTH_BUFFER_BIT;
                    gl.clearDepth(this.float(m, at + 5));
                }
                if ((a & WIRE.PART_STENCIL) !== 0) mask |= gl.STENCIL_BUFFER_BIT;
                gl.clear(mask);
                break;
            }
            case WIRE.OP_CLEAR_ATTACHMENT: gl.clearBufferfv(gl.COLOR, a, m.f32, at + 1); break;
            case WIRE.OP_DEPTH: {
                const write = this.word(m, at + 1);
                const func = this.word(m, at + 2);
                if (!this.changed(8, a, write, func)) break;
                this.toggle(gl.DEPTH_TEST, a !== 0);
                gl.depthMask(write !== 0);
                gl.depthFunc(gl.NEVER + func);
                break;
            }
            case WIRE.OP_CULL: {
                if (!this.changed(15, a)) break;
                this.toggle(gl.CULL_FACE, a !== WIRE.CULL_NONE);
                gl.cullFace(a === WIRE.CULL_FRONT ? gl.FRONT : gl.BACK);
                break;
            }
            case WIRE.OP_BLEND: {
                const sc = this.word(m, at + 1);
                const dc = this.word(m, at + 2);
                const sa = this.word(m, at + 3);
                const da = this.word(m, at + 4);
                const ec = this.word(m, at + 5);
                const ea = this.word(m, at + 6);
                if (!this.changed(16, a, sc, dc, sa, da, ec, ea)) break;
                this.toggle(gl.BLEND, a !== 0);
                if (a === 0) break;
                gl.blendFuncSeparate(this.factor(sc), this.factor(dc), this.factor(sa), this.factor(da));
                gl.blendEquationSeparate(this.equation(ec), this.equation(ea));
                break;
            }
            case WIRE.OP_COLOR_MASK: {
                const green = this.word(m, at + 1);
                const blue = this.word(m, at + 2);
                const alpha = this.word(m, at + 3);
                if (this.changed(11, a, green, blue, alpha)) gl.colorMask(a !== 0, green !== 0, blue !== 0, alpha !== 0);
                break;
            }
            case WIRE.OP_POLYGON_OFFSET: {
                const factor = this.float(m, at);
                const units = this.float(m, at + 1);
                this.toggle(gl.POLYGON_OFFSET_FILL, factor !== 0 || units !== 0);
                gl.polygonOffset(factor, units);
                break;
            }
            case WIRE.OP_DRAW: {
                const instances = this.word(m, at + 3);
                if (instances === 1) gl.drawArrays(a, this.word(m, at + 1), this.word(m, at + 2));
                else gl.drawArraysInstanced(a, this.word(m, at + 1), this.word(m, at + 2), instances);
                break;
            }
            case WIRE.OP_DRAW_ELEMENTS: {
                const count = this.word(m, at + 1);
                const type = this.word(m, at + 2) === WIRE.ELEM_U32 ? gl.UNSIGNED_INT : gl.UNSIGNED_SHORT;
                const offset = this.word(m, at + 3);
                const instances = this.word(m, at + 4);
                if (instances === 1) gl.drawElements(a, count, type, offset);
                else gl.drawElementsInstanced(a, count, type, offset, instances);
                break;
            }
            case WIRE.OP_DELETE: this.remove(a, this.word(m, at + 1)); break;
            case WIRE.OP_LEVELS: {
                const texture = this.edit(a);
                if (texture === undefined) break;
                gl.texParameteri(texture.target, gl.TEXTURE_BASE_LEVEL, this.word(m, at + 1));
                gl.texParameteri(texture.target, gl.TEXTURE_MAX_LEVEL, this.word(m, at + 2));
                break;
            }
            default: throw new Error(`unknown command ${op}`);
        }
    }
}
