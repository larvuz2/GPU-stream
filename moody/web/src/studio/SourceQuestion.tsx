/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * How a person found the product: the arrival this browser remembered, reported once they are
 * signed in, and one quiet question, asked once per account.
 *
 * The arrival (`lib/arrival.ts`) goes to the control plane (`POST /v1/me/source`) once the account
 * is read from a control plane that keeps one (`Me.source` is present), and is settled only once
 * that was accepted, so a failure leaves it for the next visit and an accepted one is not sent again.
 *
 * The question is asked where the account says it was not asked yet ({@link shouldAsk}), never in
 * the demo, and never over the work: not while a turn runs, while anything the studio opens over
 * itself is up (Settings, the plans, a checkout's celebration, a guest's reply becoming a project,
 * which the studio says through `busy`), nor while any other dialog is open on the page, such as
 * Epic's license, which it checks before it opens and waits out. It comes a moment after the
 * studio settles, so it never jumps at a page still drawing, and a turn running as the studio opens
 * delays it until the turn ends.
 *
 * One click on an answer reports it and closes the dialog; the answer that asks where opens one
 * short field instead, sent with its button or Enter. The quiet Skip in the corner reports a skip,
 * after which the account is not asked again. Escape or a click outside closes it for this visit
 * only, reporting nothing. The dialog closes at once whatever is reported; a report that fails is
 * dropped without a word, and the account, still unasked, is asked on a later visit.
 * @module
 */
import { useEffect, useId, useRef, useState } from 'react';
import { readArrival, settleArrival } from '../lib/arrival';
import type { AccountSource, ControlPlane, Me, SourceReport } from '../lib/api';
import { catalog, OTHER_SOURCE } from '../lib/catalog';
import { Dialog } from '../components/Dialog';
import { answerReport, DETAIL_LIMIT, shouldAsk } from './sourceQuestion';

/** How long the studio is left to settle before the question comes up, in milliseconds. */
const SETTLE_MS = 2_500;

/** How long the question waits out another dialog before it looks again, in milliseconds. */
const WAIT_MS = 4_000;

/** Props of {@link SourceQuestion}. */
interface SourceQuestionProps {
  /** The control plane, or `null`. */
  client: ControlPlane | null;
  /** The account, or `null` while it loads. */
  me: Me | null;
  /** Whether the studio is showing the demo, where nothing is reported or asked. */
  demo: boolean;
  /** Whether the person is busy: a turn running, or something the studio opened over itself. */
  busy: boolean;
  /** Takes the account's standing with the question, once a report is accepted. */
  onSource: (source: AccountSource) => void;
}

/**
 * Reports the remembered arrival and asks the question when the time is right.
 *
 * @param props The component's props.
 * @returns The dialog, while it asks.
 */
export function SourceQuestion({ client, me, demo, busy, onSource }: SourceQuestionProps) {
  // `waiting` until the question may come up, `open` while it is up, `done` for the rest of the visit.
  const [phase, setPhase] = useState<'waiting' | 'open' | 'done'>('waiting');
  const reported = useRef(false);
  const plane = demo ? null : client;
  const keeps = me?.source !== undefined;

  useEffect(() => {
    if (plane === null || !keeps || reported.current) {
      return;
    }
    reported.current = true;
    const arrival = readArrival();
    if (arrival === null) {
      return;
    }
    plane
      .reportSource({ arrival })
      .then(settleArrival)
      .catch(() => {
        // Kept for the next visit.
      });
  }, [plane, keeps]);

  const due = plane !== null && phase === 'waiting' && !busy && shouldAsk(me);
  useEffect(() => {
    if (!due) {
      return;
    }
    let timer = 0;
    /** Opens the question, or waits again while another dialog is open. */
    const look = (): void => {
      if (document.querySelector('dialog[open]') === null) {
        setPhase('open');
      } else {
        timer = window.setTimeout(look, WAIT_MS);
      }
    };
    timer = window.setTimeout(look, SETTLE_MS);
    return () => {
      window.clearTimeout(timer);
    };
  }, [due]);

  /**
   * Closes the question for the visit and reports what was chosen, without a word if it fails.
   *
   * @param report What to report.
   */
  const report = (report: SourceReport): void => {
    setPhase('done');
    plane
      ?.reportSource(report)
      .then(onSource)
      .catch(() => {
        // Asked again on a later visit.
      });
  };

  return (
    <Dialog
      open={phase === 'open'}
      onClose={() => {
        setPhase('done');
      }}
      labelledBy="source-question-title"
      focusTitle
      sheet
      closeButton={false}
    >
      <Question onAnswer={report} />
    </Dialog>
  );
}

/** Props of {@link Question}. */
interface QuestionProps {
  /** Reports an answer or a skip, and closes the dialog. */
  onAnswer: (report: SourceReport) => void;
}

/**
 * Renders the dialog's content: the title, the answers as small buttons, the field the answer that
 * asks where opens, and Skip in the corner.
 *
 * @param props The component's props.
 * @returns The content.
 */
function Question({ onAnswer }: QuestionProps) {
  const [writing, setWriting] = useState(false);
  const [detail, setDetail] = useState('');
  const field = useRef<HTMLInputElement>(null);
  const fieldId = useId();

  useEffect(() => {
    if (writing) {
      field.current?.focus();
    }
  }, [writing]);

  return (
    <>
      <h2 id="source-question-title" tabIndex={-1} className="pr-14 text-lg font-semibold tracking-tight outline-none">
        How did you find {catalog.brand}?
      </h2>
      <div className="mt-4 flex flex-wrap gap-2">
        {catalog.signup_sources.map((source) =>
          source.id === OTHER_SOURCE ? (
            <button
              key={source.id}
              type="button"
              className="chip"
              aria-expanded={writing}
              aria-controls={writing ? fieldId : undefined}
              onClick={() => {
                setWriting(true);
              }}
            >
              {source.name}
            </button>
          ) : (
            <button
              key={source.id}
              type="button"
              className="chip"
              onClick={() => {
                onAnswer(answerReport(source.id));
              }}
            >
              {source.name}
            </button>
          ),
        )}
      </div>
      {writing ? (
        <form
          className="mt-3 flex items-center gap-2"
          onSubmit={(event) => {
            event.preventDefault();
            onAnswer(answerReport(OTHER_SOURCE, detail));
          }}
        >
          <input
            ref={field}
            id={fieldId}
            type="text"
            className="field field-sm min-w-0 flex-1"
            placeholder="Where?"
            aria-label="Where did you find it?"
            maxLength={DETAIL_LIMIT}
            value={detail}
            onChange={(event) => {
              setDetail(event.target.value);
            }}
          />
          <button type="submit" className="btn btn-primary btn-sm">
            Send
          </button>
        </form>
      ) : null}
      {/* Last in the order, so Tab reaches the answers first; drawn in the corner. */}
      <button
        type="button"
        className="absolute top-4 right-5 rounded text-xs text-muted transition-colors hover:text-fg focus-visible:text-fg"
        onClick={() => {
          onAnswer({ skipped: true });
        }}
      >
        Skip
      </button>
    </>
  );
}
