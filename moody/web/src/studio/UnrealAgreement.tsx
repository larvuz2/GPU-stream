/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * The person's agreement to Epic's license before an Unreal game leaves Moody: one small dialog
 * where they publish the game for the browser or make its link again. Starting Unreal asks nothing.
 *
 * A published game contains Unreal Engine code, which Epic licenses to each person, so the control
 * plane refuses a publish or a share (409, `needsUnrealLicense` in `lib/api.ts`) until the account
 * agreed to the current version of Epic's license (`Me.unreal_license`), and only the person's own
 * request records it (`POST /v1/me/licenses/unreal`). The studio asks before such a step rather
 * than after it fails: the step's caller awaits the gate's `agree` (`unrealGate.ts`), which answers
 * at once where nothing is to be asked (an account that agreed, or a control plane that reports no
 * license), and otherwise opens the dialog and answers once the person has agreed, which the dialog
 * records before it closes, or declined. A refusal that still arrives, because the account read
 * earlier is out of date or Epic's text changed since, goes through the gate's `refused`: the
 * account is read again and the same dialog asked, so the person sees the question and never the
 * refusal, and the caller tries its step again on a yes; a step refused again asks again, a bounded
 * number of times (`LICENSE_ASKS` in `ShareGame.tsx`), after which the refusal's own sentence shows.
 * The agent's own publishes are refused the same way on the control plane and say so in the
 * conversation, whose line offers this same dialog through the gate's `agree`; nothing here answers
 * for the agent.
 *
 * The dialog says in two plain lines what publishing means for the game, links Epic's license in a
 * new tab, and opens with focus on its title, so a stray Enter agrees to nothing. "Not now",
 * Escape, and the close button all decline.
 * @module
 */
import { useCallback, useEffect, useMemo, useRef, useState, type ReactNode } from 'react';
import { ExternalLink } from 'lucide-react';
import { ApiError, needsUnrealLicense, type ControlPlane, type Me, type UnrealLicense } from '../lib/api';
import { Dialog } from '../components/Dialog';
import { ErrorNotice } from './Notice';
import { connected } from './useAccount';
import { UnrealGateContext, type UnrealGate } from './unrealGate';

/**
 * Whether an account has yet to agree to Epic's license.
 *
 * @param me The account, or `null` while it loads.
 * @returns The license to ask about, or `null` where nothing is to be asked: an account that agreed,
 *   one not read yet, or a control plane that reports no license.
 */
function toAsk(me: Me | null): UnrealLicense | null {
  const license = me?.unreal_license;
  return license === undefined || license.accepted ? null : license;
}

/** Props of {@link UnrealAgreement}. */
interface UnrealAgreementProps {
  /** The control plane, or `null`. */
  client: ControlPlane | null;
  /** The account, or `null` while it loads. */
  me: Me | null;
  /** Takes the account as it was read again. */
  onMe: (me: Me) => void;
  /** Changes fields of the account, as the agreement does. */
  onAmend: (changes: Partial<Me>) => void;
  /** The studio, which the gate is given to. */
  children: ReactNode;
}

/**
 * Gives the studio its gate for the steps that need Epic's license, and draws the dialog it asks
 * with.
 *
 * @param props The component's props.
 * @returns The studio, and the dialog while it asks.
 */
export function UnrealAgreement({ client, me, onMe, onAmend, children }: UnrealAgreementProps) {
  const [asking, setAsking] = useState<UnrealLicense | null>(null);
  const answer = useRef<((agreed: boolean) => void) | null>(null);
  // The account as last read, which the gate's calls consult when they run rather than when they were made.
  const meRef = useRef(me);
  useEffect(() => {
    meRef.current = me;
  });

  const ask = useCallback(
    (license: UnrealLicense): Promise<boolean> =>
      new Promise((resolve) => {
        answer.current?.(false);
        answer.current = resolve;
        setAsking(license);
      }),
    [],
  );

  /**
   * Closes the dialog and answers the step that asked.
   *
   * @param agreed Whether the person agreed.
   */
  const settle = useCallback((agreed: boolean): void => {
    answer.current?.(agreed);
    answer.current = null;
    setAsking(null);
  }, []);

  const gate = useMemo(
    (): UnrealGate => ({
      agree: () => {
        const license = toAsk(meRef.current);
        return license === null ? Promise.resolve(true) : ask(license);
      },
      refused: async (failure) => {
        if (!needsUnrealLicense(failure) || client === null) {
          return false;
        }
        const fresh = await client.me().catch(() => null);
        if (fresh !== null) {
          onMe(fresh);
        }
        const license = (fresh ?? meRef.current)?.unreal_license;
        if (license === undefined) {
          return false;
        }
        // An account that reads as agreed now agreed elsewhere since: the step is tried again.
        return license.accepted ? true : ask(license);
      },
    }),
    [ask, client, onMe],
  );

  return (
    <UnrealGateContext value={gate}>
      {children}
      <Dialog
        open={asking !== null}
        onClose={() => {
          settle(false);
        }}
        labelledBy="unreal-license-title"
        describedBy="unreal-license-lines"
        focusTitle
      >
        {asking === null ? null : (
          <LicenseQuestion
            license={asking}
            onAgree={async () => {
              try {
                onAmend({ unreal_license: await connected(client).acceptUnrealLicense(asking.version) });
                settle(true);
              } catch (failure) {
                if (failure instanceof ApiError && failure.status === 409) {
                  // Epic's text changed since the page read it: the dialog takes the current version.
                  const fresh = await connected(client)
                    .me()
                    .catch(() => null);
                  if (fresh !== null) {
                    onMe(fresh);
                    const license = toAsk(fresh);
                    if (license === null) {
                      settle(true);
                      return;
                    }
                    setAsking(license);
                  }
                }
                throw failure;
              }
            }}
            onDecline={() => {
              settle(false);
            }}
          />
        )}
      </Dialog>
    </UnrealGateContext>
  );
}

/** Props of {@link LicenseQuestion}. */
interface LicenseQuestionProps {
  /** The license asked about. */
  license: UnrealLicense;
  /** Records the agreement and closes the dialog; rejects with what recording it failed with. */
  onAgree: () => Promise<void>;
  /** Closes the dialog without agreeing. */
  onDecline: () => void;
}

/**
 * Renders the dialog's content: the title, the lines, the link to Epic's license, and the two
 * answers.
 *
 * @param props The component's props.
 * @returns The content.
 */
function LicenseQuestion({ license, onAgree, onDecline }: LicenseQuestionProps) {
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<unknown>(null);

  /** Records the agreement, or shows why it could not be. */
  async function agree(): Promise<void> {
    setBusy(true);
    setError(null);
    try {
      await onAgree();
    } catch (failure) {
      setError(failure);
    } finally {
      setBusy(false);
    }
  }

  return (
    <>
      <h2 id="unreal-license-title" tabIndex={-1} className="pr-10 text-xl font-semibold tracking-tight outline-none">
        Before you publish
      </h2>
      <div id="unreal-license-lines" className="lede mt-2 grid gap-2 text-sm">
        <p>The published game contains Unreal Engine code.</p>
        <p>Epic licenses it to you under its own license, royalty terms included.</p>
      </div>
      <a href={license.url} target="_blank" rel="noopener noreferrer" className="link mt-4 inline-flex items-center gap-1.5 text-sm">
        Read Epic&rsquo;s license
        <ExternalLink className="size-3.5" aria-hidden="true" />
      </a>
      {error === null ? null : (
        <div className="mt-4">
          <ErrorNotice error={error} />
        </div>
      )}
      <div className="mt-6 flex justify-end gap-2">
        <button type="button" className="btn btn-quiet btn-sm" onClick={onDecline}>
          Not now
        </button>
        <button
          type="button"
          className="btn btn-primary btn-sm"
          disabled={busy}
          onClick={() => {
            void agree();
          }}
        >
          I agree
        </button>
      </div>
    </>
  );
}
