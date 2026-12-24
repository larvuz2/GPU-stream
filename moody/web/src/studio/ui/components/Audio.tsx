/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * A card's sound: its waveform, with a player. {@link Audio} is the `audio` component, and
 * {@link Sound} the player itself, which a tile that plays and an uploaded sound also use.
 *
 * The file is read once for the waveform (`wave.ts`), drawn as {@link BARS} bars. Playing is an
 * ordinary `audio` element, so the browser streams and buffers as it would anywhere, and nothing
 * plays until the person presses play. The waveform is also the seek bar: a native range input
 * lies over it, so it is sought by pointer, touch, and the arrow keys, and the part already
 * played is lit. A sound with no waveform to read plays over a flat line.
 *
 * A sound the agent made ends in the icon that hands it over ({@link SaveLink}), saved under the
 * words the card shows for it (`savedName.ts`); one the person gave the card themselves has none.
 *
 * The file is read, and played, from an address kept live (`useLiveSource` in `freshAddress.ts`):
 * one about to lapse is signed afresh, at the latest as the pointer or keyboard focus reaches the
 * player, so a card read hours ago plays as one just read.
 *
 * A card plays one sound at a time: every player joins the card's set of sounds
 * (`context.ts`), and starting one pauses the others, so two takes are compared by ear without
 * reaching for a second button.
 * @module
 */
import { useEffect, useRef, useState } from 'react';
import { Pause, Play } from 'lucide-react';
import { SaveLink } from '../../FileLink';
import { useLiveSource } from '../../freshAddress';
import { useCard } from '../context';
import { savedName } from '../savedName';
import { text } from '../tree';
import type { ViewProps } from '../view';
import { clock, FLAT, useWave } from '../wave';
import { Missing } from './Adjusted';

/** How many bars the waveform is drawn with. */
const BARS = 96;

/**
 * Renders the `audio` component: a sound with its waveform and a player.
 *
 * @param props The component's props.
 * @returns The player, or its placeholder where the card does not carry the file.
 */
export function Audio({ node }: ViewProps) {
  const card = useCard();
  const media = card.media(node.props.src);
  if (media === null) {
    return <Missing name={text(node, 'src') ?? 'A sound'} />;
  }
  return <Sound url={media.url} name={text(node, 'label') ?? media.name} saves />;
}

/** Props of {@link Sound}. */
interface SoundProps {
  /** Where the sound is read from. */
  url: string;
  /** What the sound is called, which names its controls. */
  name: string;
  /** Whether the name is written over the waveform; a tile that says it elsewhere leaves it out. */
  titled?: boolean;
  /** Whether it can be downloaded: a sound the agent made, not one the person gave the card. */
  saves?: boolean;
}

/**
 * Renders a sound's player: a play button, the waveform to seek on, and the time.
 *
 * @param props The component's props.
 * @returns The player, or a placeholder where the browser cannot play the file.
 */
export function Sound({ url, name, titled = true, saves = false }: SoundProps) {
  const card = useCard();
  const element = useRef<HTMLAudioElement>(null);
  const [playing, setPlaying] = useState(false);
  const [time, setTime] = useState(0);
  const [told, setTold] = useState(0);
  const [failed, setFailed] = useState(false);
  const live = useLiveSource(url);
  const source = live.src;
  const wave = useWave(source, BARS);
  const length = told > 0 ? told : (wave?.seconds ?? 0);

  // The card knows its sounds, so that it plays one at a time.
  const sounds = card.sounds;
  useEffect(() => {
    const audio = element.current;
    if (audio === null) {
      return;
    }
    sounds.add(audio);
    return () => {
      sounds.delete(audio);
    };
  }, [sounds, failed]);

  if (failed) {
    return <Missing name={name} />;
  }
  const played = length > 0 ? time / length : 0;
  return (
    <div
      className="ui-audio"
      onPointerEnter={() => {
        live.warm(element.current);
      }}
      onFocus={() => {
        live.warm(element.current);
      }}
    >
      <audio
        ref={element}
        src={source}
        preload="metadata"
        onLoadedMetadata={(event) => {
          const audio = event.currentTarget;
          if (Number.isFinite(audio.duration)) {
            setTold(audio.duration);
          }
          live.resume(audio)?.catch(() => {
            setPlaying(false);
          });
        }}
        onTimeUpdate={(event) => {
          setTime(event.currentTarget.currentTime);
        }}
        onPlay={(event) => {
          live.renewIfLapsing(event.currentTarget);
          setPlaying(true);
          for (const other of sounds) {
            if (other !== event.currentTarget) {
              other.pause();
            }
          }
        }}
        onWaiting={(event) => {
          live.renewIfLapsing(event.currentTarget);
        }}
        onPause={() => {
          setPlaying(false);
        }}
        onError={() => {
          if (!live.renewing()) {
            setFailed(true);
          }
        }}
      />
      <button
        type="button"
        className="ui-play"
        aria-label={playing ? `Pause ${name}` : `Play ${name}`}
        onClick={() => {
          const audio = element.current;
          if (audio === null) {
            return;
          }
          if (audio.paused) {
            void audio.play();
          } else {
            audio.pause();
          }
        }}
      >
        {playing ? <Pause className="size-4" aria-hidden="true" /> : <Play className="size-4" aria-hidden="true" />}
      </button>
      <div className="ui-audio-body">
        <div className="ui-input-head">
          {titled ? <span className="ui-label truncate">{name}</span> : <span />}
          <span className="ui-readout">
            {clock(time)} / {clock(length)}
          </span>
        </div>
        <div className="ui-wave">
          <svg viewBox={`0 0 ${BARS} 1`} preserveAspectRatio="none" aria-hidden="true">
            {(wave?.peaks ?? Array.from({ length: BARS }, () => FLAT)).map((peak, bar) => {
              const height = Math.max(FLAT, peak);
              return (
                <rect
                  // The bars are the slices of one sound, in order.
                  key={bar}
                  className="ui-wave-bar"
                  data-played={(bar + 0.5) / BARS <= played ? 'true' : undefined}
                  x={bar + 0.2}
                  y={(1 - height) / 2}
                  width={0.6}
                  height={height}
                />
              );
            })}
          </svg>
          <input
            type="range"
            className="ui-seek"
            min={0}
            max={length > 0 ? length : 1}
            step={0.05}
            value={time}
            aria-label={`Position in ${name}`}
            aria-valuetext={`${clock(time)} of ${clock(length)}`}
            onChange={(event) => {
              const audio = element.current;
              if (audio !== null) {
                audio.currentTime = event.target.valueAsNumber;
                setTime(event.target.valueAsNumber);
              }
            }}
          />
        </div>
      </div>
      {saves ? <SaveLink media={{ kind: 'audio', url, name: savedName(name, url) }} /> : null}
    </div>
  );
}
