/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * The bridge to the Blood simulation: typed handles over the module of `scene/app.blood`. It imports nothing, so it
 * is the same file inside a Moody scene and inside a game that has its own three.js and render loop
 * (`moody-blood` ships it there as `blood-sim.js`).
 *
 * A system's render buffer lives in the module's memory and `data()` is a view on it: the module writes, the page
 * uploads, and no JavaScript runs per particle. Buffers are reserved when a system is made, and a view is made again
 * whenever the memory has grown, which detaches the old one; so hold the system, never the view.
 * @module
 */

/** An instantiated module, as `host/wasm.ts` gives it. */
export interface Wasm {
    memory: WebAssembly.Memory;
    call: (name: string) => (...args: (number | bigint)[]) => unknown;
}

type Call = ReturnType<Wasm['call']>;

/** A point or direction. */
export type Vec = readonly [number, number, number];

/** What a step is told of the world outside. */
export interface Outside {
    /** The pointer's ray in the scene, where the pointer is over the picture. */
    ray?: { origin: Vec; direction: Vec } | null;
    down?: boolean;
    bass?: number;
    mid?: number;
    treble?: number;
    level?: number;
    beat?: number;
}

/** How particles are born and what moves them; the units are the scene's and seconds. */
export interface ParticleOptions {
    /** The most alive at once. Fixed at creation. */
    count: number;
    /** Births a second; 0 starts with all of them. */
    rate?: number;
    /** Seconds each lives, from and to; `[0, 0]` for ever. */
    life?: readonly [number, number];
    shape?: 'ball' | 'shell' | 'disc' | 'box' | 'ring' | 'braid';
    /** The shape's size: a radius (and, for a ring, the tube's; for a box, three half sizes). */
    size?: number | readonly [number, number] | Vec;
    center?: Vec;
    speed?: number;
    /** Each particle's radius, from and to. */
    radius?: readonly [number, number];
    gravity?: number;
    drag?: number;
    /** A swirling field: its strength, how many swirls a unit, and how fast it changes. */
    swirl?: { strength: number; scale?: number; drift?: number };
    /** A pull to the center. */
    pull?: number;
    /** A pull to the shape's surface, which holds a form. */
    hold?: number;
    spin?: number;
    wind?: Vec;
    /** The pointer's ray pushes (positive strength) or gathers (negative) what is within `reach`. */
    pointer?: { push: number; reach: number };
    /** Neighbors: `reach` is fixed at creation, and must be given for a flock or a fluid. */
    flock?: { reach: number; separation?: number; alignment?: number; cohesion?: number };
    fluid?: { reach: number; stiffness?: number; density?: number };
    maxSpeed?: number;
    /** The floor's height. */
    floor?: number;
    bounce?: number;
    /** How much the sound drives the motion. */
    sound?: number;
    /** Keeps them on the floor: a crowd. */
    planar?: boolean;
}

/** Solid balls or capsules in a pen. */
export interface BodyOptions {
    count: number;
    kind?: 'ball' | 'capsule';
    radius?: readonly [number, number];
    /** A capsule's half length in radii. */
    long?: number;
    /** A round pen of radius `pen`, or a rectangular one of half sizes `[x, z]`; 0 for none. */
    pen?: number | readonly [number, number];
    /** The height they drop from. */
    drop?: number;
    gravity?: number;
    bounce?: number;
    friction?: number;
    pointer?: { push: number; reach: number };
    substeps?: number;
    /** A pull to a point: with no gravity, a floating cluster. */
    pull?: { strength: number; to: Vec };
    floor?: number;
    sound?: number;
}

/** A hanging or draped sheet, or a rope where `across` is 1. */
export interface ClothOptions {
    across?: number;
    down?: number;
    width?: number;
    height?: number;
    /** The middle of the top edge. */
    at?: Vec;
    pinned?: 'corners' | 'top' | 'none' | 'left';
    gravity?: number;
    wind?: number;
    gust?: number;
    damping?: number;
    passes?: number;
    pointer?: { push: number; reach: number };
    floor?: number;
    /** Starts level, to drape over colliders. */
    flat?: boolean;
}

/** A still shape nothing moving enters. */
export type Collider =
    | { sphere: Vec; radius: number }
    | { box: Vec; half: Vec }
    | { plane: Vec; normal: Vec };

/** The shape of a terrain. */
export interface TerrainOptions {
    size?: number;
    height?: number;
    /** Features a unit. */
    scale?: number;
    octaves?: number;
    seed?: number;
    /** The radius of a flat middle. */
    flat?: number;
    ridged?: boolean;
}

/** What a sound is doing, every value 0 to 1 but `bpm` and `beats`. */
export interface Heard {
    bass: number;
    mid: number;
    treble: number;
    level: number;
    energy: number;
    beat: number;
    phase: number;
    bpm: number;
    beats: number;
    presence: number;
    /** 64 bands, low to high. */
    bands: Float32Array;
}

/** A block of floats in the module's memory. */
export class Block {
    readonly length: number;
    private readonly at: number;
    private readonly memory: WebAssembly.Memory;
    private held: Float32Array<ArrayBuffer> | null = null;

    constructor(memory: WebAssembly.Memory, at: number, length: number) {
        this.memory = memory;
        this.at = at;
        this.length = length;
    }

    /** The view, made again when the memory has grown. */
    get view(): Float32Array<ArrayBuffer> {
        const { buffer } = this.memory;
        if (!(buffer instanceof ArrayBuffer)) throw new Error('the module\'s memory is shared');
        if (this.held === null || this.held.buffer !== buffer) this.held = new Float32Array(buffer, this.at, this.length);
        return this.held;
    }

    /** Where it starts, in bytes. */
    get pointer(): number {
        return this.at;
    }
}

const PARTICLES = 0;
const BODIES = 1;
const CLOTH = 2;

/** One particle, body, or cloth system of a world. */
export class System<O extends object = object> {
    /** Floats a particle, body, or cloth point: 8, 8, and 6. */
    readonly stride: number;
    readonly capacity: number;
    /** How many the last step wrote. */
    count = 0;
    /** Rises each time the buffer is written, so a page uploads only what changed. */
    version = 0;
    private readonly kind: number;
    private readonly id: number;
    private readonly block: Block;
    private readonly world: World;
    /** Written as a method so a system of particular options still counts as a system. */
    private readonly rules: { numbers(options: O): number[] };
    /** The options it has now. */
    private options: O;

    constructor(
        world: World, kind: number, id: number, capacity: number, stride: number, block: Block, options: O,
        numbers: (options: O) => number[],
    ) {
        this.world = world;
        this.kind = kind;
        this.id = id;
        this.capacity = capacity;
        this.stride = stride;
        this.block = block;
        this.options = options;
        this.rules = { numbers };
    }

    /** The render buffer, `stride` floats each; only the first `count` are written. */
    data(): Float32Array<ArrayBuffer> {
        return this.block.view;
    }

    /** Writes the buffer from the state as it stands. */
    draw(): void {
        this.count = this.world.drawn(this.kind, this.id, this.block);
        this.version += 1;
    }

    /** Takes new values for some options; `count` and the neighbor `reach` stay as they were. */
    configure(changed: Partial<O>): void {
        this.options = { ...this.options, ...changed };
        this.world.configure(this.kind, this.id, this.rules.numbers(this.options));
    }

    /** Drops a body system's bodies again. */
    drop(seed: number): void {
        if (this.kind === BODIES) this.world.drop(this.id, seed);
    }
}

/** A field of numbers by index, later written over by the named ones. */
function fields(length: number, entries: [number, number | undefined][]): number[] {
    const out = new Array<number>(length).fill(0);
    for (const [index, value] of entries) out[index] = value ?? 0;
    return out;
}

const SHAPES = { ball: 0, shell: 1, disc: 2, box: 3, ring: 4, braid: 5 } as const;
const PINS = { corners: 0, top: 1, none: 2, left: 3 } as const;

function isList(value: number | readonly number[]): value is readonly number[] {
    return typeof value !== 'number';
}

function particleConfig(o: ParticleOptions): number[] {
    const size = o.size ?? 3;
    const [sx = 3, sy = 0, sz = 0] = isList(size) ? size : [size];
    const reach = o.fluid?.reach ?? o.flock?.reach ?? 0;
    return fields(40, [
        [0, o.count], [1, o.rate], [2, o.life?.[0]], [3, o.life?.[1]], [4, SHAPES[o.shape ?? 'ball']], [5, sx], [6, sy],
        [7, sz], [8, o.center?.[0]], [9, o.center?.[1]], [10, o.center?.[2]], [11, o.speed],
        [12, o.radius?.[0] ?? 0.02], [13, o.radius?.[1] ?? 0.05], [14, o.gravity], [15, o.drag ?? 0.5],
        [16, o.swirl?.strength], [17, o.swirl?.scale ?? 0.25], [18, o.swirl?.drift ?? 0.3], [19, o.pull], [20, o.hold],
        [21, o.spin], [22, o.wind?.[0]], [23, o.wind?.[1]], [24, o.wind?.[2]], [25, -(o.pointer?.push ?? 0)],
        [26, o.pointer?.reach ?? 1], [27, o.flock?.separation], [28, o.flock?.alignment], [29, o.flock?.cohesion],
        [30, reach], [31, o.maxSpeed ?? 20], [32, o.fluid === undefined ? 0 : o.fluid.stiffness ?? 8],
        [33, o.fluid?.density ?? 5], [34, o.floor ?? -1e6], [35, o.bounce ?? 0.3], [36, o.sound], [37, o.planar ? 1 : 0],
    ]);
}

function bodyConfig(o: BodyOptions): number[] {
    const pen = o.pen ?? 6;
    const [wide = 6, deep = 0] = isList(pen) ? pen : [pen];
    return fields(24, [
        [0, o.count], [1, o.kind === 'capsule' ? 1 : 0], [2, o.radius?.[0] ?? 0.2], [3, o.radius?.[1] ?? 0.3],
        [4, o.long ?? 0.9], [5, wide], [6, o.drop ?? 2], [7, deep], [8, o.gravity ?? 9.8], [9, o.bounce ?? 0.1],
        [10, o.friction ?? 0.5], [11, o.pointer?.push ?? 0], [12, o.pointer?.reach ?? 1], [13, o.substeps ?? 3],
        [14, o.pull?.strength], [15, o.pull?.to[0]], [16, o.pull?.to[1]], [17, o.pull?.to[2]], [18, o.floor ?? 0],
        [19, o.sound],
    ]);
}

function clothConfig(o: ClothOptions): number[] {
    return fields(20, [
        [0, o.across ?? 32], [1, o.down ?? 32], [2, o.width ?? 2], [3, o.height ?? 2], [4, o.at?.[0]], [5, o.at?.[1] ?? 2],
        [6, o.at?.[2]], [7, PINS[o.pinned ?? 'corners']], [8, o.gravity ?? 9.8], [9, o.wind], [10, o.gust ?? 0.6],
        [11, o.damping ?? 0.02], [12, o.passes ?? 8], [13, o.pointer?.push ?? 0], [14, o.pointer?.reach ?? 0.5],
        [15, o.floor ?? -1e6], [16, o.flat ? 1 : 0],
    ]);
}

function terrainConfig(o: TerrainOptions): number[] {
    return [o.size ?? 40, o.height ?? 4, o.scale ?? 0.08, o.octaves ?? 5, o.seed ?? 1, o.flat ?? 0, o.ridged ? 1 : 0];
}

function colliderNumbers(colliders: readonly Collider[]): number[] {
    return colliders.flatMap((c) => {
        if ('sphere' in c) return [0, ...c.sphere, c.radius, 0, 0, 0];
        if ('box' in c) return [1, ...c.box, ...c.half, 0];
        return [2, ...c.plane, ...c.normal, 0];
    });
}

/** Every system of a page, stepped together on one fixed clock from one seed. */
export class World {
    readonly systems: System[] = [];
    private readonly wasm: Wasm;
    private readonly handle: bigint;
    private readonly calls = new Map<string, Call>();
    private readonly heard: Heard = {
        bass: 0, mid: 0, treble: 0, level: 0, energy: 0, beat: 0, phase: 0, bpm: 0, beats: 0, presence: 0,
        bands: new Float32Array(64),
    };
    private readonly input: Block;
    private scratch: Block;
    private samples: Block | null = null;
    private out: Block | null = null;
    private colliderList: readonly Collider[] = [];

    constructor(wasm: Wasm, seed = 1) {
        this.wasm = wasm;
        const handle = this.call('moody_world_open')(seed >>> 0);
        if (typeof handle !== 'bigint' || handle === 0n) throw new Error('the simulation did not open');
        this.handle = handle;
        this.input = this.block(16);
        this.scratch = this.block(64);
    }

    private call(name: string): Call {
        let found = this.calls.get(name);
        if (found === undefined) {
            found = this.wasm.call(name);
            this.calls.set(name, found);
        }
        return found;
    }

    private number(name: string, ...args: (number | bigint)[]): number {
        return Number(this.call(name)(...args)) >>> 0;
    }

    /** `length` floats of the module's memory, held until `free`. */
    block(length: number): Block {
        const at = this.number('blood_alloc', length * 4, 16);
        if (at === 0) throw new Error(`the simulation has no room for ${length} numbers`);
        return new Block(this.wasm.memory, at, length);
    }

    /** Gives a block back. */
    free(block: Block): void {
        this.call('blood_free')(block.pointer, block.length * 4);
    }

    /** The numbers in scratch memory. */
    private put(numbers: ArrayLike<number>): Block {
        if (numbers.length > this.scratch.length) {
            this.free(this.scratch);
            this.scratch = this.block(numbers.length);
        }
        this.scratch.view.set(numbers);
        return this.scratch;
    }

    private add<O extends object>(
        kind: number, capacity: number, stride: number, options: O, numbers: (options: O) => number[],
    ): System<O> {
        const config = numbers(options);
        const given = this.put(config);
        const id = this.number('moody_add', this.handle, kind, given.pointer, config.length);
        const system = new System(this, kind, id, capacity, stride, this.block(capacity * stride), options, numbers);
        this.systems.push(system);
        system.draw();
        return system;
    }

    particles(options: ParticleOptions): System<ParticleOptions> {
        return this.add(PARTICLES, Math.max(1, Math.floor(options.count)), 8, options, particleConfig);
    }

    bodies(options: BodyOptions): System<BodyOptions> {
        return this.add(BODIES, Math.max(1, Math.floor(options.count)), 8, options, bodyConfig);
    }

    cloth(options: ClothOptions): System<ClothOptions> {
        const across = options.across ?? 32;
        const down = options.down ?? 32;
        return this.add(CLOTH, across * down, 6, options, clothConfig);
    }

    /** Sends a system its configuration again. */
    configure(kind: number, id: number, config: number[]): void {
        const given = this.put(config);
        this.call('moody_config')(this.handle, kind, id, given.pointer, config.length);
    }

    drop(id: number, seed: number): void {
        this.call('moody_drop')(this.handle, id, seed >>> 0);
    }

    drawn(kind: number, id: number, into: Block): number {
        return this.number('moody_draw', this.handle, kind, id, into.pointer, into.length);
    }

    /** Sets the still shapes every system avoids. */
    colliders(list: readonly Collider[]): void {
        this.colliderList = list;
        const numbers = colliderNumbers(list);
        const given = this.put(numbers);
        this.call('moody_colliders')(this.handle, given.pointer, numbers.length);
    }

    /** Runs the fixed steps `dt` seconds allow and writes every system's buffer. */
    step(dt: number, outside: Outside = {}): void {
        const v = this.input.view;
        v.fill(0);
        v[0] = dt;
        const { ray } = outside;
        if (ray) {
            v.set(ray.origin, 1);
            v.set(ray.direction, 4);
            v[7] = 1;
        }
        v[8] = outside.down ? 1 : 0;
        v[9] = outside.bass ?? 0;
        v[10] = outside.mid ?? 0;
        v[11] = outside.treble ?? 0;
        v[12] = outside.level ?? 0;
        v[13] = outside.beat ?? 0;
        this.call('moody_step')(this.handle, this.input.pointer, v.length);
        for (const system of this.systems) system.draw();
    }

    /** Reads the newest 2048 samples (empty in silence), at `rate` samples a second. */
    hear(samples: Float32Array, rate: number, dt: number, time: number): Heard {
        this.samples ??= this.block(2048);
        this.out ??= this.block(76);
        this.samples.view.set(samples.subarray(0, 2048));
        this.call('moody_hear')(this.handle, this.samples.pointer, Math.min(samples.length, 2048), rate, dt, time,
            this.out.pointer, 76);
        const o = this.out.view;
        const h = this.heard;
        h.bass = o[0] ?? 0;
        h.mid = o[1] ?? 0;
        h.treble = o[2] ?? 0;
        h.level = o[3] ?? 0;
        h.energy = o[4] ?? 0;
        h.beat = o[5] ?? 0;
        h.phase = o[6] ?? 0;
        h.bpm = o[7] ?? 0;
        h.beats = o[8] ?? 0;
        h.presence = o[9] ?? 0;
        h.bands.set(o.subarray(12, 76));
        return h;
    }

    /** A terrain of `side` by `side` points: position and normal, 6 floats a point. */
    terrain(options: TerrainOptions, side: number): Float32Array<ArrayBuffer> {
        const out = this.block(side * side * 6);
        const config = terrainConfig(options);
        const given = this.put(config);
        this.call('moody_terrain')(given.pointer, config.length, side, out.pointer, out.length);
        const made = out.view.slice();
        this.free(out);
        return made;
    }

    /** The terrain's height at a point. */
    height(options: TerrainOptions, x: number, z: number): number {
        const config = terrainConfig(options);
        const given = this.put(config);
        return Number(this.call('moody_height')(given.pointer, config.length, x, z));
    }

    /**
     * Meshes metaballs `[x, y, z, radius, ...]` inside a cube of half side `half` into `into` (6 floats a vertex,
     * three vertices a triangle). Returns the vertices written.
     */
    blobs(balls: ArrayLike<number>, half: number, cells: number, into: Block): number {
        const given = this.put(balls);
        return this.number('moody_blobs', this.handle, given.pointer, balls.length, half, cells, into.pointer, into.length);
    }

    /** Seeded points no nearer than `apart`: x, z, turn, and a size in 0 to 1, each. */
    scatter(width: number, depth: number, apart: number, most: number, seed = 1): Float32Array<ArrayBuffer> {
        const out = this.block(most * 4);
        const n = this.number('moody_scatter', width, depth, apart, seed >>> 0, out.pointer, out.length);
        const made = out.view.slice(0, n * 4);
        this.free(out);
        return made;
    }

    /** The cells of the shortest way over a `w` by `h` grid, where a nonzero cell of `blocked` is a wall. */
    path(blocked: Uint8Array, w: number, h: number, from: number, to: number): number[] {
        const cells = this.block(Math.ceil(w * h / 4) + w * h);
        const bytes = new Uint8Array(cells.view.buffer, cells.pointer, w * h);
        bytes.set(blocked);
        const outAt = cells.pointer + Math.ceil(w * h / 4) * 4;
        const n = this.number('moody_path', cells.pointer, w * h, w, h, from, to, outAt, w * h);
        const made = [...new Uint32Array(cells.view.buffer, outAt, n)];
        this.free(cells);
        return made;
    }

    /** A walker's state: x, y (the feet), z, vertical speed, on the ground, distance walked, and two spare. */
    walker(x = 0, y = 0, z = 0): Block {
        const state = this.block(8);
        state.view.set([x, y, z, 0, 1, 0, 0, 0]);
        return state;
    }

    /** Moves a walker against the colliders and, where given, a terrain. */
    walk(state: Block, velocity: readonly [number, number], jump: boolean, dt: number, terrain?: TerrainOptions): void {
        const config = terrain === undefined ? [] : terrainConfig(terrain);
        const shapes = colliderNumbers(this.colliderList);
        const given = this.put([...config, ...shapes]);
        this.call('moody_walk')(state.pointer, state.length, given.pointer, config.length,
            given.pointer + config.length * 4, shapes.length, velocity[0], velocity[1], jump ? 1 : 0, dt);
    }

    /** Frees the world. The page's memory goes with the page, so only a page that remakes worlds needs this. */
    close(): void {
        this.call('moody_world_close')(this.handle);
    }
}

/** An instance's exports in the shape `World` takes. */
export function exported(instance: WebAssembly.Instance): Wasm {
    const { memory } = instance.exports;
    if (!(memory instanceof WebAssembly.Memory)) throw new Error('the module exports no memory');
    const call: Wasm['call'] = (name) => {
        const found = instance.exports[name];
        if (typeof found !== 'function') throw new Error(`the module does not export ${name}`);
        return (...args) => {
            const result: unknown = found(...args);
            return result;
        };
    };
    const constructors = instance.exports['__wasm_call_ctors'];
    if (typeof constructors === 'function') constructors();
    return { memory, call };
}

/**
 * Fetches and instantiates the module, streaming where the server says `application/wasm` and from bytes where it
 * says anything else.
 * @param address Where `blood-sim.wasm` is.
 * @returns The module, for `new World(wasm)`.
 */
export async function loadBlood(address: string | URL): Promise<Wasm> {
    const response = await fetch(address);
    if (!response.ok) throw new Error(`${response.url}: ${response.status}`);
    const typed = response.headers.get('content-type')?.startsWith('application/wasm') === true;
    const made = typed && typeof WebAssembly.instantiateStreaming === 'function'
        ? await WebAssembly.instantiateStreaming(response, {})
        : await WebAssembly.instantiate(await response.arrayBuffer(), {});
    return exported(made.instance);
}
