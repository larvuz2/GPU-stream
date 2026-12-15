/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * What the studio shows once a payment has come back: a small card in the middle of the window
 * that names what happened, a burst of pixel confetti from it, and the balance counting up.
 *
 * The card says the plan the person is now on, or the credits a top-up added, over the balance as
 * it counts up from the one remembered before the checkout to the new one; the sidebar's balance
 * counts with it (`countUp.ts`). Moody's eyes sit on the card, pleased. The confetti leaves from
 * the card's top edge (`components/PixelConfetti.tsx`) and is gone in about two seconds. A soft dim
 * comes over the window behind the card and the confetti, so both read clearly over the
 * conversation; it takes no pointer, so the page under it still scrolls and answers clicks. Nothing
 * is blocked: the card takes no more of the window than it needs, leaves by itself a few seconds
 * after the count lands, and goes on its button or on Escape (one no dialog has taken), fading out
 * with its dim.
 *
 * Its words are a status line of its own that holds the final numbers, so a screen reader reads
 * what happened once, not every step of the count. The line is mounted empty and filled a moment
 * later, since some screen readers say nothing of a live region that arrives with its text.
 *
 * A payment whose credits have not reached the account yet (or whose settling failed) shows no
 * number, which would read as what was received: the card says calmly that the payment was
 * received and the credits will appear shortly, and stays while the account is settled again.
 * When they come, the same card turns into the celebration, count and confetti included. With
 * motion turned down there is no confetti and no count, the card shows the final numbers, and it
 * and its dim come and go at once.
 * @module
 */
import { useCallback, useEffect, useLayoutEffect, useRef, useState } from 'react';
import { X } from 'lucide-react';
import { MoodyEyes } from '../../components/MoodyEyes';
import { PixelConfetti, type ConfettiOrigin } from '../../components/PixelConfetti';
import { findPlan } from '../../lib/catalog';
import { creditCount, dayText } from '../../lib/format';
import { useReducedMotion } from '../ui/hooks';
import { COUNT_MS, countUp, useCountedCredits } from './countUp';
import type { CheckoutOutcome } from './useCheckoutReturn';

/** How long the card stays once the count has landed, in milliseconds. */
const LINGER_MS = 4200;
/** How long a card whose credits are still on their way stays once the settling stops, in milliseconds. */
const PENDING_MS = 9000;
/** How long the card and its dim take to fade out, in milliseconds, as `studio.css` fades them. */
const LEAVE_MS = 200;

/** Props of {@link Celebration}. */
interface CelebrationProps {
  /** What the return found. */
  outcome: CheckoutOutcome;
  /** Takes the card away. */
  onDone: () => void;
}

/**
 * Words what happened: a small line over the number and the line under it.
 *
 * @param outcome What the return found.
 * @returns The eyebrow and the detail.
 */
function wording(outcome: CheckoutOutcome): { eyebrow: string; detail: string } {
  const { me } = outcome;
  if (!outcome.arrived || me === null) {
    return { eyebrow: 'Payment received', detail: 'Your credits will appear shortly.' };
  }
  const plan = me.plan === undefined || me.plan === null ? undefined : findPlan(me.plan.id);
  const renews =
    me.plan?.renews_at === undefined || me.plan.renews_at === null
      ? null
      : `${me.plan.ends ? 'Ends' : 'Renews'} ${dayText(me.plan.renews_at)}`;
  const added = me.credits - outcome.before;
  if (outcome.kind === 'topup' || plan === undefined) {
    return {
      eyebrow: 'Credits added',
      detail: added < 1 ? 'Your balance is up to date.' : `+${creditCount(added)} credits`,
    };
  }
  return {
    eyebrow: outcome.kind === 'plan' ? `Welcome to ${plan.name}` : `You’re on ${plan.name}`,
    detail: [`${creditCount(me.plan?.credits_per_month ?? plan.credits)} credits a month`, renews]
      .filter((part) => part !== null)
      .join(' · '),
  };
}

/**
 * Renders the celebration.
 *
 * @param props The component's props.
 * @returns The dim, the card, and the confetti while it plays.
 */
export function Celebration({ outcome, onDone }: CelebrationProps) {
  const reduced = useReducedMotion();
  const card = useRef<HTMLDivElement>(null);
  const [origin, setOrigin] = useState<ConfettiOrigin | null>(null);
  const [confetti, setConfetti] = useState(true);
  const [landed, setLanded] = useState(false);
  const [leaving, setLeaving] = useState(false);
  const [voiced, setVoiced] = useState(false);
  const counted = useCountedCredits();
  const { arrived, settling, before } = outcome;
  const after = arrived ? (outcome.me?.credits ?? null) : null;
  const festive = arrived && !reduced;
  const counts = festive && after !== null && after > before;
  const { eyebrow, detail } = wording(outcome);

  const close = useCallback((): void => {
    setLeaving(true);
  }, []);

  useEffect(() => {
    if (!leaving) {
      return;
    }
    const timer = window.setTimeout(onDone, reduced ? 0 : LEAVE_MS);
    return () => {
      window.clearTimeout(timer);
    };
  }, [leaving, reduced, onDone]);

  useLayoutEffect(() => {
    // The card grows when the number arrives, which moves its top edge, where the confetti leaves.
    const box = card.current?.getBoundingClientRect();
    if (box !== undefined) {
      setOrigin({ x: box.left + box.width / 2, y: box.top + 8 });
    }
  }, [arrived]);

  useEffect(() => {
    if (counts) {
      countUp(before, after, () => {
        setLanded(true);
      });
    }
  }, [counts, before, after]);

  useEffect(() => {
    if (!arrived && settling) {
      return;
    }
    const stay = arrived ? (festive ? COUNT_MS : 0) + LINGER_MS : PENDING_MS;
    const timer = window.setTimeout(close, stay);
    return () => {
      window.clearTimeout(timer);
    };
  }, [arrived, settling, festive, close]);

  useEffect(() => {
    const timer = window.setTimeout(() => {
      setVoiced(true);
    }, 0);
    return () => {
      window.clearTimeout(timer);
    };
  }, []);

  useEffect(() => {
    /**
     * Takes the card away on an Escape that nothing else took: no dialog is open, and no control
     * already answered it.
     *
     * @param event The key press.
     */
    const onKey = (event: KeyboardEvent): void => {
      if (event.key === 'Escape' && !event.defaultPrevented && document.querySelector('dialog[open]') === null) {
        close();
      }
    };
    window.addEventListener('keydown', onKey);
    return () => {
      window.removeEventListener('keydown', onKey);
    };
  }, [close]);

  // Until the count's first frame the balance before stands, so the number never flashes the new one first.
  const shown = after === null ? null : (counted ?? (counts && !landed ? before : after));
  const spoken = [eyebrow, after === null ? null : `${creditCount(after)} credits`, detail]
    .filter((part) => part !== null)
    .join('. ');
  return (
    <>
      <div className="celebration-scrim" data-leaving={leaving} aria-hidden="true" />
      {festive && confetti && !leaving && origin !== null ? (
        <PixelConfetti
          origin={origin}
          onDone={() => {
            setConfetti(false);
          }}
        />
      ) : null}
      <div className="celebration-layer">
        <div ref={card} className="celebration glass" data-leaving={leaving}>
          <p className="sr-only" role="status">
            {voiced ? spoken : ''}
          </p>
          <button
            type="button"
            className="btn btn-quiet absolute top-2 right-2 size-8 px-0"
            aria-label="Close"
            onClick={close}
          >
            <X className="size-4" aria-hidden="true" />
          </button>
          <MoodyEyes expression="satisfied" tone={arrived ? 'default' : 'faint'} still={reduced} className="celebration-eyes" />
          <div aria-hidden="true">
            <p className="eyebrow mt-4 justify-center">{eyebrow}</p>
            {shown === null ? null : (
              <p className="mt-2 flex items-baseline justify-center gap-2">
                <span className="display text-5xl tabular-nums">{creditCount(shown)}</span>
                <span className="text-sm text-muted">credits</span>
              </p>
            )}
            <p className="mt-2 text-sm text-muted tabular-nums">{detail}</p>
          </div>
        </div>
      </div>
    </>
  );
}
