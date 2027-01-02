/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * The card a stopped conversation ends on: why it stopped, in plain words, what is made and kept,
 * the step that comes next, and one press that goes on or opens the way to.
 *
 * It states only what the account, the library, and the project's plan hold. The files stay whether
 * the person goes on or not, and "Download everything" saves them as one zip.
 * @module
 */
import { useState } from 'react';
import { Download } from 'lucide-react';
import type { Asset, Me, Media } from '../lib/api';
import { canGoOn, goOnWords, nextStep, type CardLimit } from '../lib/stop';
import { canTopUp, useCreditsWay } from './billing/credits';
import { savedName } from './ui/savedName';
import { zipOf, type ZipEntry } from './ui/track/zip';
import { useFreshAddress } from './freshAddress';
import { filePicture } from './kinds';
import { saveFile } from './saveFile';

/** How many of the newest things made the card pictures. */
const PICTURED = 6;

/** The library section that holds what the person gave, which is not what was made. */
const GIVEN = 'Attachments';

/** Props of {@link StopCard}. */
interface StopCardProps {
  /** What it stopped at. */
  limit: CardLimit;
  /** The titles of the steps left, where the stop told them. */
  left: readonly string[] | undefined;
  /** The project's name, which names the zip. */
  name: string;
  /** The project's plan. */
  plan: Parameters<typeof nextStep>[1];
  /** The library, or `null` while it loads. */
  assets: readonly Asset[] | null;
  /** The account, or `null` while it loads. */
  me: Me | null;
  /** Whether a message can be sent now. */
  canSend: boolean;
  /** Sends the words that go on. */
  onGoOn: (words: string) => void;
  /** Opens the settings of the limits of a turn, or `null` where there are none to change. */
  onLimits: (() => void) | null;
  /** Opens an asset. */
  onOpen: (asset: Asset) => void;
}

/**
 * Why the work stopped, as the card's title and a sentence under it.
 *
 * @param limit What it stopped at.
 * @param me The account.
 * @param open Whether the work can go on now.
 * @returns The title and the sentence.
 */
function said(limit: CardLimit, me: Me | null, open: boolean): [string, string] {
  if (limit === 'credits' || limit === 'plan') {
    if (open) {
      return ['Ready to go on', 'What stopped the work is out of the way. Your files and plan are as you left them.'];
    }
    const way = canTopUp(me)
      ? 'A top-up lets the agent go on from here.'
      : 'A plan gives you credits every week to go on from here, and opens cloud engines and video.';
    return limit === 'plan'
      ? ['This step needs a plan', 'Cloud engines and video like this open with a plan or added credits.']
      : ['You are out of credits', way];
  }
  if (limit === 'video') {
    return ['Your idea in motion is next', 'The rest of your free credits is kept for a short glimpse of it, with sound.'];
  }
  const reached = { budget: 'spending', steps: 'step', time: 'time' }[limit];
  return [
    `This turn reached its ${reached} limit`,
    limit === 'time' ? 'Nothing is lost: go on and the agent picks up here.' : 'Go on, or raise the limit first.',
  ];
}

/**
 * Renders the card.
 *
 * @param props The component's props.
 * @returns The card.
 */
export function StopCard(props: StopCardProps) {
  const { limit, me, assets, onGoOn, onLimits, onOpen } = props;
  const way = useCreditsWay();
  const sign = useFreshAddress();
  const [saving, setSaving] = useState<'idle' | 'reading' | 'failed'>('idle');
  const made = (assets ?? []).filter((asset) => asset.section !== GIVEN && asset.media.length > 0);
  const open = canGoOn(limit, me);
  const [title, sentence] = said(limit, me, open);
  // The free clip is a glimpse of a few seconds, so longer videos in full quality are what a plan adds to it.
  const clipMade = me?.free?.clips_left === 0 && made.some((asset) => asset.media.some((media) => media.kind === 'video'));
  const step = nextStep(props.left, props.plan);

  /** Saves every file made as one zip. */
  async function takeAll(files: readonly Media[]): Promise<void> {
    setSaving('reading');
    try {
      const entries: ZipEntry[] = [];
      for (const [index, media] of files.entries()) {
        const answer = await fetch(await sign(media.url));
        if (!answer.ok) {
          throw new Error(`The file answered ${answer.status}.`);
        }
        entries.push({ name: media.name ?? `file-${index + 1}`, bytes: await answer.arrayBuffer() });
      }
      const url = URL.createObjectURL(zipOf(entries, new Date()));
      saveFile({ kind: 'file', url, name: savedName(`${props.name}.zip`, 'work.zip') }, url);
      window.setTimeout(() => {
        URL.revokeObjectURL(url);
      }, 60_000);
      setSaving('idle');
    } catch {
      setSaving('failed');
    }
  }

  return (
    <li className="stop-card mt-5" data-limit={limit}>
      <h3 className="display text-lg">{title}</h3>
      <p className="mt-1 text-sm text-soft">{sentence}</p>
      {made.length === 0 ? null : (
        <>
          <p className="mt-4 text-xs font-semibold tracking-wide text-faint uppercase">Made and kept</p>
          <ul className="stop-made">
            {made
              .slice(-PICTURED)
              .toReversed()
              .map((asset) => {
                const media = asset.media.at(-1);
                const picture = media === undefined ? null : filePicture(media);
                return (
                  <li key={asset.id}>
                    <button
                      type="button"
                      className="stop-thumb"
                      title={asset.name}
                      onClick={() => {
                        onOpen(asset);
                      }}
                    >
                      {picture === null ? <span>{asset.name}</span> : <img src={picture} alt={asset.name} />}
                    </button>
                  </li>
                );
              })}
          </ul>
          {made.length > PICTURED ? <p className="text-xs text-faint">And {made.length - PICTURED} more in the library.</p> : null}
        </>
      )}
      {open || !clipMade || (limit !== 'credits' && limit !== 'plan') ? null : (
        <p className="mt-4 text-sm text-soft">A plan also opens longer videos, in full quality.</p>
      )}
      {step === '' || limit === 'video' ? null : (
        <>
          <p className="mt-4 text-xs font-semibold tracking-wide text-faint uppercase">Next</p>
          <p className="mt-1 text-sm text-fg">{step}</p>
        </>
      )}
      <div className="mt-4 flex flex-wrap items-center gap-x-5 gap-y-3">
        {open ? (
          <button
            type="button"
            className="btn btn-primary"
            disabled={!props.canSend}
            onClick={() => {
              onGoOn(goOnWords(limit, step));
            }}
          >
            {limit === 'video' ? 'Show me it moving' : 'Continue'}
          </button>
        ) : way === null ? null : (
          <button type="button" className="btn btn-primary" onClick={way.open}>
            {way.label === 'Choose a plan' ? 'See the plans' : way.label}
          </button>
        )}
        {onLimits === null || (limit !== 'budget' && limit !== 'steps') ? null : (
          <button type="button" className="link text-sm" onClick={onLimits}>
            Change limits
          </button>
        )}
        {made.length === 0 ? null : (
          <button
            type="button"
            className="link inline-flex items-center gap-1.5 text-sm"
            disabled={saving === 'reading'}
            onClick={() => {
              void takeAll(made.flatMap((asset) => asset.media));
            }}
          >
            <Download className="size-3.5" aria-hidden="true" />
            {saving === 'reading' ? 'Gathering your files…' : 'Download everything'}
          </button>
        )}
      </div>
      {saving === 'failed' ? (
        <p className="mt-2 text-xs text-bad" role="alert">
          A file could not be read. Try again, or download them from the library.
        </p>
      ) : null}
    </li>
  );
}
