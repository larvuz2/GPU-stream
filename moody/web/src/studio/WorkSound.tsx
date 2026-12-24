/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * A sound on the Screen: its name, its waveform, which is the seek bar, and the button that plays it.
 *
 * It is a `track` card's player and drawing (`ui/track/`) without what a card adds to them: no
 * parts, no markers, no files to take away. It plays from an address kept live, stops for any other
 * sound of the page and stops them, and never starts by itself.
 * @module
 */
import { useEffect, useRef, useState, useSyncExternalStore } from 'react';
import { Pause, Play } from 'lucide-react';
import type { Media } from '../lib/api';
import { useLiveSource } from './freshAddress';
import { joinPage } from './ui/oneSound';
import type { Marker } from './ui/track/mix';
import { TrackPlayer } from './ui/track/player';
import { SeekWave } from './ui/track/Waveform';
import { clock, useWave } from './ui/wave';
import './ui/track/track.css';
import './ui/ui.css';

/** How many slices the waveform is read in: a bar for every 4 CSS pixels at the widest it is shown. */
const BARS = 240;

/** A sound here names no moments; one list, so the waveform is laid out once. */
const NO_MARKERS: readonly Marker[] = [];

/** Props of {@link WorkSound}. */
interface WorkSoundProps {
  /** The sound. */
  media: Media;
  /** What it is called. */
  name: string;
  /** Whether it can be seen; one that cannot be stops. */
  live: boolean;
}

/**
 * Renders the sound.
 *
 * @param props The component's props.
 * @returns The player, or a line in its place where the sound is gone.
 */
export function WorkSound({ media, name, live }: WorkSoundProps) {
  const element = useRef<HTMLAudioElement>(null);
  const [player] = useState(() => new TrackPlayer(0));
  const { playing, time } = useSyncExternalStore(player.subscribe, player.read);
  const source = useLiveSource(media.url);
  const wave = useWave(source.src, BARS);
  const [heard, setHeard] = useState(0);
  const [gone, setGone] = useState(false);

  useEffect(() => {
    const audio = element.current;
    player.attach(audio);
    const leave = joinPage(player, audio);
    return () => {
      leave();
      player.pause();
      player.attach(null);
    };
  }, [player]);
  useEffect(() => {
    if (!live) {
      player.pause();
    }
  }, [player, live]);

  if (gone) {
    return <p className="work-gone">{name} is no longer available here.</p>;
  }
  // The file's own length, once it is read, is the true one.
  const length = heard > 0 ? heard : (wave?.seconds ?? 0);
  return (
    <div
      className="track work-sound"
      role="group"
      aria-label={name}
      data-playing={playing}
      style={{ '--track-played': length > 0 ? `${Math.min(100, (time / length) * 100)}%` : '0%' }}
      onPointerEnter={() => {
        source.warm(element.current);
      }}
      onFocus={() => {
        source.warm(element.current);
      }}
    >
      <audio
        ref={element}
        src={source.src}
        preload="metadata"
        onLoadedMetadata={({ currentTarget }) => {
          if (Number.isFinite(currentTarget.duration)) {
            setHeard(currentTarget.duration);
          }
          source.resume(currentTarget)?.catch(() => {
            player.mixRests();
          });
        }}
        onPlay={({ currentTarget }) => {
          source.renewIfLapsing(currentTarget);
          player.mixPlays();
        }}
        onWaiting={({ currentTarget }) => {
          source.renewIfLapsing(currentTarget);
        }}
        onTimeUpdate={() => {
          player.tell();
        }}
        onPause={() => {
          player.mixRests();
        }}
        onError={() => {
          if (!source.renewing()) {
            setGone(true);
          }
        }}
      />
      <div className="track-top">
        <button
          type="button"
          className="track-play"
          aria-label={playing ? `Pause ${name}` : `Play ${name}`}
          onClick={() => {
            player.toggle();
          }}
        >
          {playing ? <Pause className="size-5" aria-hidden="true" /> : <Play className="size-5" aria-hidden="true" />}
        </button>
        <p className="track-title min-w-0 flex-1 truncate">{name}</p>
        <span className="ui-readout track-time">
          {clock(time)} / {clock(length)}
        </span>
      </div>
      <SeekWave
        title={name}
        peaks={wave?.peaks ?? null}
        markers={NO_MARKERS}
        time={time}
        length={length}
        onSeek={(to) => {
          player.seek(to);
        }}
      />
    </div>
  );
}
