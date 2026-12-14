/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * The Record button of an `upload` input with `record`: press to start, press again to stop.
 *
 * One button does both, so the keyboard's focus stays where it is between the two presses, and
 * while it records it shows the running time and a meter of the microphone's level, which tell
 * the person they are heard. Stopping hands the file to the input, which sends it to the library
 * as it sends a file attached by hand, and then plays it back with a button to record again. The
 * button that replaces this one after the file is in takes the focus back
 * ({@link Recorder}'s `focusKey`), so pressing Stop by keyboard does not drop the person at the
 * top of the page.
 *
 * While it records it holds the card open (`Card.hold`), so Send never locks in a card a moment
 * before the recording it was meant to carry, and it pauses the card's sounds, which a
 * microphone would otherwise take in. A recording stops by itself at {@link LONGEST_SECONDS}. A
 * button that leaves the page while the browser is still asking for the microphone releases the
 * microphone as it arrives and holds the card for nothing.
 * What is happening is told to assistive technology by the input's own live region
 * (`onSay`), which outlives this button.
 * @module
 */
import { useEffect, useEffectEvent, useRef, useState } from 'react';
import { Mic, Square } from 'lucide-react';
import { useCard } from '../context';
import { startRecording, type Recording } from '../record';

/** The longest a recording runs before it stops by itself, in seconds. */
const LONGEST_SECONDS = 300;

/** The input whose Record button takes the focus as it next appears, after its recording was sent. */
let refocus: string | null = null;

/**
 * Writes a time as minutes and seconds.
 *
 * @param seconds The time.
 * @returns The time, such as `0:07`.
 */
function clock(seconds: number): string {
  const whole = Math.max(0, Math.floor(seconds));
  return `${String(Math.floor(whole / 60))}:${String(whole % 60).padStart(2, '0')}`;
}

/** Props of {@link Recorder}. */
interface RecorderProps {
  /** The input's name, which names the button for assistive technology. */
  label: string;
  /** What the recorded file is named, before its ending. */
  stem: string;
  /** Whether the input holds a file already, so the button records again. */
  again: boolean;
  /** Unique to the input: what the card is held by, and the button that takes the focus back. */
  focusKey: string;
  /**
   * Takes the recording, as a file the person gave.
   *
   * @param file The recording.
   */
  onRecorded: (file: File) => void;
  /**
   * Tells assistive technology what happened, in the input's live region.
   *
   * @param words The words.
   */
  onSay: (words: string) => void;
}

/** What the button is doing. */
type Phase = { name: 'idle' } | { name: 'asking' } | { name: 'recording'; since: number; seconds: number; level: number };

/**
 * Renders the Record button, which is the Stop button while it records.
 *
 * @param props The component's props.
 * @returns The button, with the running time and the meter while it records.
 */
export function Recorder({ label, stem, again, focusKey, onRecorded, onSay }: RecorderProps) {
  const card = useCard();
  const hold = card.hold;
  const button = useRef<HTMLButtonElement>(null);
  const recording = useRef<Recording | null>(null);
  // Whether the button is still on the page: one that left while the browser was asking for the microphone keeps nothing.
  const shown = useRef(true);
  const [phase, setPhase] = useState<Phase>({ name: 'idle' });

  useEffect(() => {
    shown.current = true;
    if (refocus === focusKey) {
      refocus = null;
      button.current?.focus();
    }
    return () => {
      shown.current = false;
      recording.current?.discard();
      recording.current = null;
    };
  }, [focusKey]);

  const stopAtLongest = useEffectEvent(() => {
    void stop();
  });

  // The running time and the meter, read once a frame while it records.
  const since = phase.name === 'recording' ? phase.since : null;
  useEffect(() => {
    if (since === null) {
      return;
    }
    let frame = 0;
    const tick = (): void => {
      const seconds = (performance.now() - since) / 1000;
      if (seconds >= LONGEST_SECONDS) {
        stopAtLongest();
        return;
      }
      setPhase({ name: 'recording', since, seconds, level: recording.current?.level() ?? 0 });
      frame = requestAnimationFrame(tick);
    };
    frame = requestAnimationFrame(tick);
    return () => {
      cancelAnimationFrame(frame);
    };
  }, [since]);

  /** Starts a recording, asking for the microphone the first time. */
  async function start(): Promise<void> {
    setPhase({ name: 'asking' });
    const started = await startRecording(stem);
    if (!shown.current) {
      // The microphone came after the button left (the card locked, the slot changed): release it, hold nothing.
      started?.discard();
      return;
    }
    if (started === null) {
      setPhase({ name: 'idle' });
      return;
    }
    recording.current = started;
    for (const sound of card.sounds) {
      sound.pause();
    }
    hold(focusKey, 'Still recording');
    onSay('Recording. Press Stop when you are done.');
    setPhase({ name: 'recording', since: performance.now(), seconds: 0, level: 0 });
  }

  /** Stops the recording and hands its file on. */
  async function stop(): Promise<void> {
    const current = recording.current;
    if (current === null) {
      return;
    }
    recording.current = null;
    const seconds = phase.name === 'recording' ? phase.seconds : 0;
    setPhase({ name: 'idle' });
    const file = await current.stop();
    hold(focusKey, null);
    if (file === null) {
      onSay('Nothing was recorded.');
      return;
    }
    onSay(`Recorded ${clock(seconds)}.`);
    refocus = focusKey;
    onRecorded(file);
  }

  const live = phase.name === 'recording';
  const words = live ? 'Stop' : again ? 'Record again' : 'Record';
  return (
    <div className="ui-record" data-state={live ? 'recording' : undefined}>
      <button
        ref={button}
        type="button"
        className="ui-record-button"
        aria-label={`${live ? 'Stop recording' : words} for ${label}`}
        onClick={() => {
          if (phase.name === 'recording') {
            void stop();
          } else if (phase.name === 'idle') {
            void start();
          }
        }}
      >
        {live ? <Square className="size-4 flex-none" aria-hidden="true" /> : <Mic className="size-4 flex-none" aria-hidden="true" />}
        {words}
      </button>
      {live ? (
        <>
          <span className="ui-record-time">{clock(phase.seconds)}</span>
          <span className="ui-record-meter" aria-hidden="true">
            <span style={{ transform: `scaleX(${String(phase.level)})` }} />
          </span>
        </>
      ) : null}
    </div>
  );
}
