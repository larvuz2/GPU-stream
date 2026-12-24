/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * The `track` component: one piece of music as a card, to hear, to listen into, and to take away.
 *
 * The mix comes first: a large play button, the title and its facts, the time, and a waveform that
 * is the seek bar, with the agent's markers under it. Under that stand two buttons. Parts opens a
 * row for each stem, with its own waveform, Mute, Solo, and volume, all playing in exact time from
 * one clock (`player.ts`, `parts.ts`). Download opens the list of every file the card carries
 * (`files.ts`), or is the download itself where there is one file.
 *
 * Nothing plays until the person presses play, and nothing is fetched until the card is near the
 * view; then it is the mix alone, for its waveform and its play. The parts are fetched as they are
 * opened. The mix is played from an address kept live (`useLiveSource`), as every sound of the
 * studio is, and a part and a download from one signed as it is asked for.
 *
 * It is the one sound of the page while it plays (`oneSound.ts`), and joins the card's set of
 * sounds as the `audio` component does.
 *
 * Space plays and pauses from anywhere in the card that does not take the key itself. Where the
 * person asked for less motion, the playhead moves four times a second rather than with every
 * frame.
 * @module
 */
import { useEffect, useId, useMemo, useRef, useState, useSyncExternalStore, type RefObject } from 'react';
import { ChevronDown, Download, Pause, Play } from 'lucide-react';
import { isNumber, isString } from '../../../lib/narrow';
import { FileLink } from '../../FileLink';
import { useFreshAddress, useLiveSource } from '../../freshAddress';
import { useNearView } from '../../nearView';
import { Missing } from '../components/Adjusted';
import { useCard } from '../context';
import { useReducedMotion } from '../hooks';
import { joinPage } from '../oneSound';
import { items, number, text, type UiMedia, type UiNode } from '../tree';
import type { ViewProps } from '../view';
import { clock, useWave } from '../wave';
import { takeAway } from './files';
import type { Marker } from './mix';
import { PartRows } from './PartRows';
import { TrackPlayer } from './player';
import { TakeAway } from './TakeAway';
import { SeekWave } from './Waveform';
import './track.css';

/** How many slices the mix's waveform is read in: a bar for every four pixels of the widest card. */
const BARS = 320;

/** How often the time is told while the track plays, in milliseconds. */
const TELL_MS = 250;

/**
 * Renders the `track` component.
 *
 * @param props The component's props.
 * @returns The track, or a placeholder where the card does not carry its mix.
 */
export function Track({ node }: ViewProps) {
  const card = useCard();
  const mix = card.media(node.props.src);
  const title = text(node, 'title') ?? 'Untitled';
  if (mix === null) {
    return <Missing name={title} />;
  }
  return <Piece node={node} title={title} mix={mix} />;
}

/**
 * Follows where a track is and paints it on the track's waveforms.
 *
 * The place is written on the element itself with every frame, since a render for each would draw
 * the whole card again to move one line; what is said in words is told to the player's state.
 *
 * @param player What plays.
 * @param playing Whether it plays.
 * @param length How long the track is, in seconds.
 * @returns The ref to put on the track's element.
 */
function usePlayhead(player: TrackPlayer, playing: boolean, length: number): RefObject<HTMLDivElement | null> {
  const painted = useRef<HTMLDivElement>(null);
  const still = useReducedMotion();
  useEffect(() => {
    if (!playing) {
      return;
    }
    let told = performance.now();
    let frame = requestAnimationFrame(function follow(now) {
      const due = now - told >= TELL_MS;
      if (due) {
        told = now;
        player.tell();
      }
      if (length > 0 && (due || !still)) {
        painted.current?.style.setProperty('--track-played', `${(player.position() / length) * 100}%`);
      }
      frame = requestAnimationFrame(follow);
    });
    return () => {
      cancelAnimationFrame(frame);
    };
  }, [player, playing, length, still]);
  return painted;
}

/** Props of {@link Piece}. */
interface PieceProps {
  /** The component. */
  node: UiNode;
  /** The piece's title. */
  title: string;
  /** The mix that plays. */
  mix: UiMedia;
}

/**
 * Renders a track whose mix the card carries.
 *
 * @param props The component's props.
 * @returns The track.
 */
function Piece({ node, title, mix }: PieceProps) {
  const card = useCard();
  const id = useId();
  const sign = useFreshAddress();
  const [frame, near] = useNearView<HTMLDivElement>();
  const live = useLiveSource(near ? mix.url : undefined);
  const wave = useWave(live.src, BARS);
  const [heard, setHeard] = useState(0);
  const [failed, setFailed] = useState(false);
  const [taking, setTaking] = useState(false);

  const { media, sounds } = card;
  const { stems, files, markers } = useMemo(() => {
    const carried = items(node, 'stems', 'stem').map((stem, part) => ({
      name: isString(stem.name) ? stem.name : `Part ${part + 1}`,
      file: media(stem.src),
    }));
    const others = items(node, 'files', 'track_file').map((one) => ({
      name: isString(one.label) ? one.label : null,
      file: media(one.src),
    }));
    return {
      stems: carried.map(({ name, file }) => ({ name, url: file?.url ?? null })),
      files: takeAway(
        title,
        mix,
        carried.flatMap(({ name, file }) => (file === null ? [] : [{ name, file }])),
        others.flatMap(({ name, file }) => (file === null ? [] : [{ name, file }])),
      ),
      markers: items(node, 'markers', 'marker').flatMap(({ name, at }): Marker[] =>
        isString(name) && isNumber(at) ? [{ name, at }] : [],
      ),
    };
  }, [node, title, mix, media]);
  const facts = Array.isArray(node.props.facts) ? node.props.facts.filter(isString) : [];

  const mixElement = useRef<HTMLAudioElement>(null);
  const [player] = useState(() => new TrackPlayer(stems.length));
  const state = useSyncExternalStore(player.subscribe, player.read);
  useEffect(() => {
    const element = mixElement.current;
    player.attach(element);
    sounds.add(player);
    const leave = joinPage(player, element);
    return () => {
      sounds.delete(player);
      leave();
      player.release();
      player.attach(null);
    };
  }, [player, sounds]);

  // The file's own length, once it is read, is the true one; the agent's places the markers until then.
  const length = heard > 0 ? heard : (wave?.seconds ?? number(node, 'length') ?? 0);
  const { playing, time, open } = state;
  const track = usePlayhead(player, playing, length);
  const only = files.length === 1 ? files[0] : undefined;
  const plays = !failed || (open && state.parts.phase === 'ready');

  return (
    <div
      ref={track}
      className="track"
      role="group"
      aria-label={title}
      style={{ '--track-played': length > 0 ? `${Math.min(100, (time / length) * 100)}%` : '0%' }}
      onPointerEnter={() => {
        live.warm(mixElement.current);
      }}
      onFocus={() => {
        live.warm(mixElement.current);
      }}
      onKeyDown={(event) => {
        // A button and a link take the key themselves.
        const taken = event.target instanceof Element && event.target.closest('button, a') !== null;
        if (event.key === ' ' && !taken && plays) {
          event.preventDefault();
          player.toggle();
        }
      }}
    >
      <audio
        ref={mixElement}
        src={live.src}
        preload="metadata"
        onLoadedMetadata={(event) => {
          const audio = event.currentTarget;
          setFailed(false);
          if (Number.isFinite(audio.duration)) {
            setHeard(audio.duration);
          }
          live.resume(audio)?.catch(() => {
            player.mixRests();
          });
        }}
        onPlay={(event) => {
          live.renewIfLapsing(event.currentTarget);
          player.mixPlays();
        }}
        onWaiting={(event) => {
          live.renewIfLapsing(event.currentTarget);
        }}
        onPause={() => {
          player.mixRests();
        }}
        onError={() => {
          if (!live.renewing()) {
            setFailed(true);
          }
        }}
      />
      <div ref={frame} className="track-top">
        <button
          type="button"
          className="track-play"
          aria-label={playing ? `Pause ${title}` : `Play ${title}`}
          disabled={!plays}
          onClick={() => {
            player.toggle();
          }}
        >
          {playing ? <Pause className="size-6" aria-hidden="true" /> : <Play className="size-6" aria-hidden="true" />}
        </button>
        <div className="track-name">
          {title.trim().toLowerCase() === card.title.trim().toLowerCase() ? null : <p className="track-title">{title}</p>}
          {facts.length === 0 ? null : (
            <ul className="track-facts">
              {facts.map((fact) => (
                <li key={fact}>{fact}</li>
              ))}
            </ul>
          )}
        </div>
        <span className="ui-readout track-time">
          {clock(time)} / {clock(length)}
        </span>
      </div>
      {failed ? (
        <p className="ui-text-muted" role="status">
          This browser cannot play the mix. You can still download it.
        </p>
      ) : null}
      <SeekWave
        title={title}
        peaks={wave?.peaks ?? null}
        markers={markers}
        time={time}
        length={length}
        onSeek={(to) => {
          player.seek(to);
        }}
      />
      <div className="track-foot">
        {stems.length === 0 ? null : (
          <button
            type="button"
            className="btn btn-ghost btn-sm track-opens"
            aria-expanded={open}
            aria-controls={`${id}-parts`}
            onClick={() => {
              if (open) {
                player.close();
              } else {
                player.open(stems, sign);
              }
            }}
          >
            Parts
            <span className="track-count">{stems.length}</span>
            <ChevronDown className="size-4" aria-hidden="true" />
          </button>
        )}
        {only === undefined ? (
          <button
            type="button"
            className="btn btn-ghost btn-sm track-opens"
            aria-expanded={taking}
            aria-controls={`${id}-files`}
            onClick={() => {
              setTaking((shown) => !shown);
            }}
          >
            <Download className="size-4" aria-hidden="true" />
            Download
            <ChevronDown className="size-4" aria-hidden="true" />
          </button>
        ) : (
          <FileLink download={only.media} className="btn btn-ghost btn-sm" aria-label={`Download ${only.label}`}>
            <Download className="size-4" aria-hidden="true" />
            Download
          </FileLink>
        )}
      </div>
      {taking ? <TakeAway id={`${id}-files`} title={title} files={files} /> : null}
      {open ? (
        <PartRows
          id={`${id}-parts`}
          stems={stems}
          player={player}
          state={state}
          onRetry={() => {
            player.open(stems, sign);
          }}
        />
      ) : null}
    </div>
  );
}
