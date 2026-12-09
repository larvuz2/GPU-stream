/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * Many agents, one project: a drawn edit room where six agents, each a pastel cursor with its role
 * on a bubble, work along the timeline of one film at once and leave their changes behind.
 *
 * It is an illustration, coded rather than captured, so it stays sharp and costs one small picture
 * (the preview's still). Everything moves by CSS alone (`.agents` in `landing.css`), on `transform`
 * and `opacity` only. Each agent glides between four stops on its own track, pausing at each, on a
 * loop of its own length; its three changes appear as it reaches the stop each belongs to, by the
 * same keyframes started a quarter, a half, and three quarters of a loop later, so cursor and change
 * stay in step without a script. Positions are in container units of the track area (`cqw`), so the
 * picture is the same at any width. The playhead sweeps across all tracks.
 *
 * The prerendered markup is the finished picture: before the stylesheet's animations start, and
 * under reduced motion where they never do, each cursor rests at its first change and every change
 * is shown.
 * @module
 */
import type { CSSProperties } from 'react';
import { brand } from '../lib/catalog';
import { WIDES } from './media';
import { Picture } from './Picture';
import { SectionHeading } from './SectionHeading';
import { listFormat } from './studio';

/** A clip already on a track: where it starts and how long it is, in hundredths of the track. */
interface Clip {
  /** Its start. */
  x: number;
  /** Its length. */
  w: number;
}

/** A change an agent makes when it reaches one of its stops. */
interface Change {
  /** Where it lands, in hundredths of the track. */
  x: number;
  /** How long it is; a cut is a line and has none. */
  w: number;
  /** The few words on it, when it is wide enough to carry them. */
  text?: string;
}

/** An agent and the track it works on. */
interface Agent {
  /** Its role, on its bubble. */
  role: string;
  /** The track's name. */
  track: string;
  /** Its pastel. */
  color: string;
  /** Whether its changes are cuts (lines) rather than clips. */
  cuts: boolean;
  /** The clips on its track before it starts. */
  clips: readonly Clip[];
  /** Where it rests between moves: its start, and the three stops where its changes land. */
  stops: readonly [number, number, number, number];
  /** Its three changes, one per stop after the first. */
  changes: readonly [Change, Change, Change];
  /** The seconds of one loop. */
  seconds: number;
  /** How far into its loop it starts, in seconds. */
  offset: number;
}

/** The six agents, top track first. */
const AGENTS: readonly Agent[] = [
  {
    role: 'Director',
    track: 'Story',
    color: '#c6c0f5',
    cuts: false,
    clips: [
      { x: 2, w: 30 },
      { x: 34, w: 28 },
      { x: 64, w: 34 },
    ],
    stops: [6, 30, 58, 82],
    changes: [
      { x: 28, w: 7, text: 'Act 1' },
      { x: 56, w: 7, text: 'Act 2' },
      { x: 80, w: 7, text: 'End' },
    ],
    seconds: 19,
    offset: 2,
  },
  {
    role: 'Writer',
    track: 'Titles',
    color: '#a8d4f7',
    cuts: false,
    clips: [{ x: 4, w: 12 }],
    stops: [14, 22, 46, 70],
    changes: [
      { x: 20, w: 14, text: 'Title' },
      { x: 44, w: 12, text: 'Caption' },
      { x: 68, w: 16, text: 'Credits' },
    ],
    seconds: 21,
    offset: 9,
  },
  {
    role: 'Editor',
    track: 'Shots',
    color: '#9fe3c4',
    cuts: true,
    clips: [
      { x: 0, w: 19 },
      { x: 19.5, w: 23 },
      { x: 43, w: 15 },
      { x: 58.5, w: 22 },
      { x: 81, w: 19 },
    ],
    stops: [8, 30, 52, 72],
    changes: [
      { x: 31, w: 0 },
      { x: 53, w: 0 },
      { x: 73, w: 0 },
    ],
    seconds: 17,
    offset: 5,
  },
  {
    role: 'Color',
    track: 'Color',
    color: '#f4a8c6',
    cuts: false,
    clips: [],
    stops: [70, 4, 26, 50],
    changes: [
      { x: 2, w: 17, text: 'Warm' },
      { x: 24, w: 18, text: 'Night' },
      { x: 48, w: 14, text: 'Glow' },
    ],
    seconds: 23,
    offset: 14,
  },
  {
    role: 'Composer',
    track: 'Music',
    color: '#f7c59f',
    cuts: false,
    clips: [{ x: 2, w: 40 }],
    stops: [20, 44, 60, 76],
    changes: [
      { x: 43, w: 15, text: 'Theme' },
      { x: 59, w: 15, text: 'Swell' },
      { x: 75, w: 22, text: 'Finale' },
    ],
    seconds: 20,
    offset: 3,
  },
  {
    role: 'Sound',
    track: 'Effects',
    color: '#f3e29a',
    cuts: false,
    clips: [{ x: 10, w: 6 }],
    stops: [40, 18, 36, 64],
    changes: [
      { x: 17, w: 7, text: 'Wind' },
      { x: 35, w: 7, text: 'Door' },
      { x: 63, w: 8, text: 'Wave' },
    ],
    seconds: 18,
    offset: 11,
  },
];

/** The ruler's marks, one every ten seconds of a one-minute film. */
const RULER = ['0:00', '0:10', '0:20', '0:30', '0:40', '0:50'];

/**
 * Renders the section.
 *
 * @returns The section.
 */
export function Agents() {
  return (
    <section id="agents" className="section" aria-labelledby="agents-title">
      <div className="shell">
        <SectionHeading
          id="agents-title"
          eyebrow="Many agents, one project"
          title="A whole crew, working at once"
          lede={`Ask for a film and ${brand} sends a team. They share one computer and one timeline, each on its own track, and you watch every move.`}
        />
        <figure className="mt-12">
          <div
            className="agents"
            role="img"
            aria-label={`An edit room where six agents work on one film at the same time: ${listFormat.format(AGENTS.map((agent) => `the ${agent.role.toLowerCase()} on ${agent.track.toLowerCase()}`))}.`}
          >
            <div className="agents-bar" aria-hidden="true">
              <span className="dot dot-live" />
              <span className="font-semibold text-fg">Reef Mail</span>
              <span className="hidden text-faint sm:inline">· Edit room · cloud GPU</span>
              <span className="ml-auto flex items-center gap-2">
                <span className="flex -space-x-1.5">
                  {AGENTS.map((agent) => (
                    <span key={agent.role} className="agents-avatar" style={{ '--agent': agent.color }} />
                  ))}
                </span>
                <span className="text-faint">6 agents</span>
              </span>
            </div>
            <div className="agents-preview" aria-hidden="true">
              <div className="agents-monitor">
                <Picture file={WIDES.toon3d} alt="" />
                <span className="agents-timecode mono">00:00:24:12</span>
              </div>
            </div>
            <div className="agents-timeline" aria-hidden="true">
              <div className="agents-names">
                <span className="agents-ruler-gap" />
                {AGENTS.map((agent) => (
                  <span key={agent.track} className="agents-name">
                    <span className="agents-name-dot" style={{ '--agent': agent.color }} />
                    {agent.track}
                  </span>
                ))}
              </div>
              <div className="agents-tracks">
                <div className="agents-ruler">
                  {RULER.map((mark, index) => (
                    <span key={mark} style={{ '--x': String((index * 100) / RULER.length) }}>
                      {mark}
                    </span>
                  ))}
                </div>
                {AGENTS.map((agent, lane) => (
                  <Track key={agent.role} agent={agent} lane={lane} />
                ))}
                <span className="agents-playhead" />
                {AGENTS.map((agent, lane) => (
                  <Cursor key={agent.role} agent={agent} lane={lane} />
                ))}
              </div>
            </div>
          </div>
          <figcaption className="mt-5 text-[0.9375rem] text-muted">
            Six agents on one film: story, titles, shots, color, music, and sound. You can join them any time.
          </figcaption>
        </figure>
      </div>
    </section>
  );
}

/** Props of {@link Track} and {@link Cursor}. */
interface LaneProps {
  /** The agent of the track. */
  agent: Agent;
  /** Which track it is, from the top. */
  lane: number;
}

/**
 * The custom properties an agent's track and cursor share: its color, its loop, and its stops.
 *
 * @param agent The agent.
 * @param lane Which track it is, from the top.
 * @returns The properties, for a `style` attribute.
 */
function agentStyle(agent: Agent, lane: number): CSSProperties {
  return {
    '--agent': agent.color,
    '--lane': String(lane),
    '--dur': `${String(agent.seconds)}s`,
    '--delay': `${String(-agent.offset)}s`,
    '--x0': String(agent.stops[0]),
    '--x1': String(agent.stops[1]),
    '--x2': String(agent.stops[2]),
    '--x3': String(agent.stops[3]),
  };
}

/**
 * Renders a track: its clips, and the agent's changes, each timed to the stop it belongs to.
 *
 * @param props The component's props.
 * @returns The track.
 */
function Track({ agent, lane }: LaneProps) {
  return (
    <div className="agents-track" style={agentStyle(agent, lane)}>
      {agent.clips.map((clip) => (
        <span key={clip.x} className="agents-clip" style={{ '--x': String(clip.x), '--w': String(clip.w) }} />
      ))}
      {agent.changes.map((change, index) => (
        <span
          key={change.x}
          className={agent.cuts ? 'agents-cut' : 'agents-change'}
          style={{ '--x': String(change.x), '--w': String(change.w), '--at': String((index + 1) / 4) }}
        >
          {change.text}
        </span>
      ))}
    </div>
  );
}

/**
 * Renders an agent's cursor: a pastel pointer and the bubble with its role.
 *
 * @param props The component's props.
 * @returns The cursor.
 */
function Cursor({ agent, lane }: LaneProps) {
  return (
    <span className="agents-cursor" style={agentStyle(agent, lane)}>
      <svg viewBox="0 0 16 16" className="agents-pointer">
        <path d="M2 1.5 14 7.2 8.3 8.6 5.6 14.2Z" />
      </svg>
      <span className="agents-bubble">{agent.role}</span>
    </span>
  );
}
