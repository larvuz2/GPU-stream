/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * What a scene hears. A scene's own media, a file the person picks or drops, the built-in loop, or the microphone,
 * each read through one analyser whose newest samples are what the frame is given, so picture trails sound by less
 * than a frame. Nothing sounds before a press: the context is created and resumed inside the gesture, which iOS
 * requires, and `navigator.audioSession` is set to playback so that the silent switch does not mute it. A context
 * the system interrupts reads as paused, and the next press resumes it.
 * @module
 */

import { loop } from './signal.ts';

/** Where the sound comes from. */
export type Source = 'loop' | 'media' | 'file' | 'mic';

/** The player and what it is playing. */
export class Player {
    /** Whether the person asked for sound and it is running. */
    playing = false;
    source: Source = 'loop';
    /** Samples per second, 0 before the first press. */
    rate = 0;
    private context: AudioContext | null = null;
    private analyser: AnalyserNode | null = null;
    private element: HTMLAudioElement | null = null;
    private elementNode: MediaElementAudioSourceNode | null = null;
    private buffer: AudioBufferSourceNode | null = null;
    private stream: MediaStreamAudioSourceNode | null = null;
    private loopSeconds = 1;
    private started = 0;
    private paused = false;
    private readonly changed: () => void;
    private readonly problem: (text: string) => void;

    /**
     * @param media The scene's own sound, a `moody-media://` name that Moody has replaced with an address, or null.
     * @param changed Called when `playing` or `source` changes.
     * @param problem Takes what went wrong, for `window.__moody.problems`.
     */
    constructor(media: string | null, changed: () => void, problem: (text: string) => void) {
        this.changed = changed;
        this.problem = problem;
        if (media === null) return;
        if (media.startsWith('moody-media:')) {
            problem(`the scene's sound ${media} was not given an address; the built-in loop plays instead`);
            return;
        }
        this.source = 'media';
        this.open(media, true);
    }

    /** Seconds into what is playing. */
    get seconds(): number {
        if (this.source === 'media' || this.source === 'file') return this.element?.currentTime ?? 0;
        if (this.context === null) return 0;
        const elapsed = this.context.currentTime - this.started;
        return this.source === 'loop' ? elapsed % this.loopSeconds : elapsed;
    }

    /**
     * Writes the newest samples.
     * @param into Where they go; its length is the analyser's window.
     * @returns Whether there is anything to hear.
     */
    samples(into: Float32Array<ArrayBuffer>): boolean {
        if (!this.playing || this.analyser === null) return false;
        this.analyser.getFloatTimeDomainData(into);
        return true;
    }

    /** Makes the audio element for an address; an address that fails gives way to the loop. */
    private open(address: string, crossOrigin: boolean): void {
        this.element?.pause();
        this.elementNode?.disconnect();
        this.elementNode = null;
        const element = new Audio();
        if (crossOrigin) element.crossOrigin = 'anonymous';
        element.loop = true;
        element.preload = 'auto';
        element.setAttribute('playsinline', '');
        element.addEventListener('error', () => {
            if (this.element !== element) return;
            this.problem(`the sound could not be loaded (media error ${element.error?.code ?? 0}); the built-in loop plays instead`);
            this.element = null;
            this.source = 'loop';
            if (this.playing) this.start();
            this.changed();
        });
        element.src = address;
        this.element = element;
    }

    /** The context and analyser, made on the first gesture. */
    private wake(): AudioContext {
        if (this.context !== null) return this.context;
        if (navigator.audioSession !== undefined) navigator.audioSession.type = 'playback';
        const context = new AudioContext();
        const analyser = context.createAnalyser();
        analyser.fftSize = 2048;
        context.addEventListener('statechange', () => {
            if (context.state !== 'running' && this.playing && !this.paused) {
                this.playing = false;
                this.element?.pause();
                this.changed();
            }
        });
        this.context = context;
        this.analyser = analyser;
        this.rate = context.sampleRate;
        return context;
    }

    /** Makes and resumes the context inside a press whose sound starts later, as a file's does. */
    unlock(): void {
        void this.wake().resume();
    }

    /** Stops whatever feeds the analyser. */
    private silence(): void {
        this.element?.pause();
        this.buffer?.stop();
        this.buffer?.disconnect();
        this.buffer = null;
        this.stream?.mediaStream.getTracks().forEach((track) => { track.stop(); });
        this.stream?.disconnect();
        this.stream = null;
        this.analyser?.disconnect();
    }

    /** Starts the current source; called inside a gesture, or after one has unlocked the context. */
    private start(): void {
        const context = this.wake();
        const analyser = this.analyser;
        if (analyser === null) return;
        this.silence();
        void context.resume();
        if (this.element !== null && (this.source === 'media' || this.source === 'file')) {
            this.elementNode ??= context.createMediaElementSource(this.element);
            this.elementNode.connect(analyser);
            analyser.connect(context.destination);
            this.element.play().catch((error: unknown) => {
                this.problem(`the sound could not start: ${String(error)}`);
                this.playing = false;
                this.changed();
            });
        } else {
            this.source = 'loop';
            const samples = loop(context.sampleRate);
            const sound = context.createBuffer(1, samples.length, context.sampleRate);
            sound.copyToChannel(samples, 0);
            const node = context.createBufferSource();
            node.buffer = sound;
            node.loop = true;
            node.connect(analyser);
            analyser.connect(context.destination);
            node.start();
            this.buffer = node;
            this.loopSeconds = samples.length / context.sampleRate;
            this.started = context.currentTime;
        }
        this.playing = true;
        this.paused = false;
    }

    /** Play or pause, from a press. */
    press(): void {
        if (this.playing) {
            this.playing = false;
            this.paused = true;
            this.element?.pause();
            void this.context?.suspend();
        } else if (this.paused && this.context !== null) {
            this.paused = false;
            this.playing = true;
            void this.context.resume();
            if (this.source === 'media' || this.source === 'file') void this.element?.play();
        } else {
            this.start();
        }
        this.changed();
    }

    /**
     * Holds the sound while the page is hidden, and lets it go on where it was.
     * @param hidden Whether the page is hidden.
     */
    hold(hidden: boolean): void {
        if (!this.playing || this.context === null) return;
        this.paused = hidden;
        if (hidden) {
            this.element?.pause();
            void this.context.suspend();
        } else {
            void this.context.resume();
            if (this.source === 'media' || this.source === 'file') void this.element?.play();
        }
    }

    /**
     * Plays a file of the person's own.
     * @param file What they picked or dropped.
     */
    load(file: File): void {
        this.silence();
        if (this.element?.src.startsWith('blob:') === true) URL.revokeObjectURL(this.element.src);
        this.source = 'file';
        this.open(URL.createObjectURL(file), false);
        this.paused = false;
        this.start();
        this.changed();
    }

    /** Listens to the microphone, which is not played back. */
    listen(): void {
        const context = this.wake();
        void context.resume();
        navigator.mediaDevices.getUserMedia({ audio: { echoCancellation: false, noiseSuppression: false, autoGainControl: false } })
            .then((stream) => {
                if (this.analyser === null) return;
                this.silence();
                this.stream = context.createMediaStreamSource(stream);
                this.stream.connect(this.analyser);
                this.source = 'mic';
                this.playing = true;
                this.paused = false;
                this.started = context.currentTime;
                this.changed();
            })
            .catch((error: unknown) => { this.problem(`the microphone is not available: ${String(error)}`); });
    }
}
