/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * The studio's inline messages: a banner, and the notice a failed request leaves beside the
 * control that made it.
 *
 * Every tone is the same quiet card, a hairline on the raised ground, told apart by its icon and
 * its words (something that went through, such as a social connected, edges it in the LED's lime): an error takes no red border or ground, since a message the person has to read is
 * not made easier to read by alarm. Only a caution's dashed edge differs, as it asks for a choice.
 * A request refused for want of credits offers the studio's way on beside its words ("Choose a
 * plan" or "Top up", `billing/credits.ts`), wherever it was made.
 * @module
 */
import type { ReactNode } from 'react';
import { CircleAlert, CircleCheck, Info, TriangleAlert, type LucideIcon } from 'lucide-react';
import { ApiError } from '../lib/api';
import { cx } from '../lib/cx';
import { useCreditsWay } from './billing/credits';
import { describeError, OUT_OF_CREDITS } from './messages';

/** How serious a message is, which picks its icon and edge. */
type Tone = 'info' | 'ok' | 'warn' | 'bad';

/** The class each tone is drawn with, its icon, and the icon's ink. */
const TONES: Readonly<Record<Tone, { className: string; icon: LucideIcon; ink?: string }>> = {
  info: { className: 'notice-info', icon: Info },
  ok: { className: 'notice-ok', icon: CircleCheck, ink: 'text-ok' },
  warn: { className: 'notice-warn', icon: TriangleAlert },
  bad: { className: 'notice-info', icon: CircleAlert, ink: 'text-muted' },
};

/** Props of {@link Notice}. */
interface NoticeProps {
  /** How serious the message is. */
  tone: Tone;
  /** The message's bold first words. */
  title?: string;
  /** The message. */
  children: ReactNode;
  /** A control shown after the message, such as a button that resolves it. */
  action?: ReactNode;
  /** Whether a screen reader announces the message when it appears. */
  announce?: boolean;
}

/**
 * Renders a message in a quiet card.
 *
 * @param props The component's props.
 * @returns The message.
 */
export function Notice({ tone, title, children, action, announce = false }: NoticeProps) {
  const { className, icon: Icon, ink } = TONES[tone];
  return (
    <div className={cx('notice', className)} role={announce ? 'alert' : undefined}>
      <Icon className={cx('mt-0.5 size-4 flex-none', ink)} aria-hidden="true" />
      <div className="min-w-0 flex-1">
        {title === undefined ? null : <strong className="font-semibold text-fg">{title} </strong>}
        {children}
      </div>
      {action}
    </div>
  );
}

/** Props of {@link ErrorNotice}. */
interface ErrorNoticeProps {
  /** What a request rejected with, or `null` when nothing failed. */
  error: unknown;
}

/**
 * Renders what a failed request came to, with the way to more credits when that is the cure.
 *
 * @param props The component's props.
 * @returns The notice, or nothing while there is no error.
 */
export function ErrorNotice({ error }: ErrorNoticeProps) {
  const way = useCreditsWay();
  if (error === null) {
    return null;
  }
  const outOfCredits = error instanceof ApiError && error.status === OUT_OF_CREDITS;
  return (
    <Notice
      tone={outOfCredits ? 'warn' : 'bad'}
      announce
      action={
        outOfCredits && way !== null ? (
          <button type="button" className="btn btn-ghost btn-sm -my-1 flex-none" onClick={way.open}>
            {way.label}
          </button>
        ) : undefined
      }
    >
      {describeError(error)}
    </Notice>
  );
}
