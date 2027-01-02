/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * Who may open a published page, in the viewer's header (`ArtifactViewer.tsx`): a lock and
 * "Private", or a globe and "Public", which opens a popover to choose between the two
 * ({@link SharePage}).
 *
 * The popover offers both as toggle buttons, the one in force marked. They are not radio buttons,
 * whose arrow keys choose as they move: making a page public takes a press. Choosing Public makes
 * the link and shows it at once, with a button that copies it and a link that opens the public page
 * (`/page/<id>` on this site, `page/pageLink.ts`); the link shows whatever version of the page was
 * published last. Choosing Private ends the link for everyone who has it, and making the page
 * public again makes a new one. While a change is under way both choices are held with
 * `aria-disabled`, which keeps the focus where it is, and one that fails says why and leaves the
 * page as it was.
 *
 * Nothing is said of a page until the control plane has answered for it (`pageShare.ts`): its place
 * is kept empty, since "Private" for a page anyone can open would be the worst thing to say. A
 * control plane that offers no sharing gets the plain label and no button.
 *
 * The popover hangs from the header's right edge rather than from its button, which stands left of
 * four others, so it lies inside a phone's window. It closes on a press outside, on the button, on
 * Escape wherever the focus is, and as the focus moves into the page's frame (`popover.ts`).
 * @module
 */
import { useCallback, useId, useRef, useState } from 'react';
import { Check, Copy, ExternalLink, Globe, Lock, type LucideIcon } from 'lucide-react';
import { publicPageAddress } from '../page/pageLink';
import { describeError } from './messages';
import { changePageSharing, readPageSharing, usePageShare, type PageShareCalls } from './pageShare';
import { useCopy, useDismiss, useRefocus } from './popover';

/** What making a page private says once it is done. */
const ENDED = 'The link no longer works. Going public again makes a new one.';

/** Props of {@link Choice}. */
interface ChoiceProps {
  /** Its icon. */
  icon: LucideIcon;
  /** Its word. */
  word: string;
  /** What it means, in a line. */
  line: string;
  /** Whether it is the one in force. */
  chosen: boolean;
  /** Whether a change is under way, which holds it. */
  held: boolean;
  /** Whether the focus goes to it as the popover opens. */
  first: boolean;
  /** Chooses it. */
  onChoose: () => void;
}

/**
 * Renders one of the two choices of who may open a page.
 *
 * @param props The component's props.
 * @returns The choice.
 */
function Choice({ icon: Icon, word, line, chosen, held, first, onChoose }: ChoiceProps) {
  return (
    <button
      type="button"
      className="page-choice"
      aria-pressed={chosen}
      aria-disabled={held}
      data-first={first ? '' : undefined}
      onClick={() => {
        if (!held) {
          onChoose();
        }
      }}
    >
      <Icon className="size-4 flex-none text-muted" aria-hidden="true" />
      <span className="min-w-0 flex-1">
        <span className="block text-[0.8125rem] font-semibold">{word}</span>
        <span className="block text-xs text-muted">{line}</span>
      </span>
      <Check className={chosen ? 'size-4 flex-none' : 'invisible size-4 flex-none'} aria-hidden="true" />
    </button>
  );
}

/**
 * Renders a public page's link: the address, ready to select, the button that copies it, and the
 * link that opens it.
 *
 * @param props The component's props.
 * @param props.link The address.
 * @returns The link and its controls.
 */
function PublicLink({ link }: { link: string }) {
  const field = useRef<HTMLInputElement>(null);
  const { copied, copy } = useCopy(link, field);
  const said = copied === 'copied' ? 'Copied' : copied === 'failed' ? 'Copy it by hand' : '';
  return (
    <>
      <div className="flex items-center gap-1">
        <input
          ref={field}
          className="field field-sm mr-0.5 min-w-0 flex-1 text-xs"
          readOnly
          value={link}
          aria-label="Link"
          onFocus={(event) => {
            event.target.select();
          }}
        />
        <button type="button" data-first className="icon-btn" aria-label="Copy link" title="Copy link" onClick={copy}>
          {copied === 'copied' ? <Check className="text-fg" aria-hidden="true" /> : <Copy aria-hidden="true" />}
        </button>
        <a
          href={link}
          target="_blank"
          rel="noopener"
          className="icon-btn"
          aria-label="Open the public page"
          title="Open the public page"
        >
          <ExternalLink aria-hidden="true" />
        </a>
      </div>
      {/* Always here, so that what it comes to hold is announced; seen only where copying failed. */}
      <p className={copied === 'failed' ? 'mt-1.5 text-xs text-soft' : 'sr-only'} role="status">
        {said}
      </p>
      <p className="mt-1.5 text-xs text-muted">The link always shows the newest version.</p>
    </>
  );
}

/** Props of {@link SharePage}. */
interface SharePageProps {
  /** The calls for the project on screen. */
  calls: PageShareCalls;
  /** The page's name. A view of another page is another element (`key`), so nothing of one shows on the other. */
  name: string;
}

/**
 * Renders who may open a published page, and the popover that changes it.
 *
 * @param props The component's props.
 * @returns The button and its popover, the plain label where nothing can be changed, or the label's
 *   empty place before that is known.
 */
export function SharePage({ calls, name }: SharePageProps) {
  const { sharing, changing } = usePageShare(calls, name);
  const [open, setOpen] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [ended, setEnded] = useState(false);
  const [focusRequest, setFocusRequest] = useState(0);
  const container = useRef<HTMLDivElement>(null);
  const button = useRef<HTMLButtonElement>(null);
  const popover = useRef<HTMLDivElement>(null);
  const id = useId();
  const close = useCallback((): void => {
    setOpen(false);
  }, []);
  // A popover whose page turns out to offer nothing is gone with its button, and must answer no more Escapes.
  useDismiss({ open: open && sharing.kind === 'known', container, trigger: button, close, everywhere: true });
  const refocus = useRefocus(popover, open, changing, focusRequest);

  if (sharing.kind === 'unknown') {
    return (
      <span className="artifact-private invisible" aria-hidden="true">
        <Lock className="size-3.5" />
        <span>Private</span>
      </span>
    );
  }
  if (sharing.kind === 'unoffered') {
    return (
      <span className="artifact-private" title="Only you can open this" aria-label="Private: only you can open this">
        <Lock className="size-3.5" aria-hidden="true" />
        <span aria-hidden="true">Private</span>
      </span>
    );
  }

  const link = sharing.share === null ? null : publicPageAddress(sharing.share);
  const Icon = link === null ? Lock : Globe;
  const word = link === null ? 'Private' : 'Public';
  const line = link === null ? 'Only you can open it' : 'Anyone with the link can open it';

  /**
   * Makes the page public or private, saying why where that fails. The focus moves to the new link
   * once it is drawn, unless the person has taken it elsewhere meanwhile.
   *
   * @param anyone Whether anyone with the link may open it.
   */
  async function choose(anyone: boolean): Promise<void> {
    if (anyone === (link !== null)) {
      return;
    }
    setError(null);
    setEnded(false);
    try {
      if (!(await changePageSharing(calls, name, anyone))) {
        return;
      }
      if (!anyone) {
        setEnded(true);
      } else if (container.current?.contains(document.activeElement) === true) {
        setFocusRequest((request) => request + 1);
      }
    } catch (failure) {
      setError(describeError(failure));
    }
  }

  const note = error ?? (ended && link === null ? ENDED : '');

  return (
    <div ref={container} className="flex-none">
      <button
        ref={button}
        type="button"
        className="artifact-private"
        title={line}
        aria-label={`${word}: ${line.charAt(0).toLowerCase()}${line.slice(1)}`}
        aria-haspopup="dialog"
        aria-expanded={open}
        aria-controls={open ? id : undefined}
        onClick={() => {
          refocus(!open);
          setOpen(!open);
          if (!open) {
            setError(null);
            setEnded(false);
            void readPageSharing(calls, name);
          }
        }}
      >
        <Icon className="size-3.5" aria-hidden="true" />
        <span>{word}</span>
      </button>
      {open ? (
        <div
          ref={popover}
          id={id}
          role="dialog"
          aria-label="Who can open this page"
          tabIndex={-1}
          className="share-popover page-popover"
        >
          <Choice
            icon={Lock}
            word="Private"
            line="Only you can open it"
            chosen={link === null}
            held={changing}
            first={link === null}
            onChoose={() => {
              void choose(false);
            }}
          />
          <Choice
            icon={Globe}
            word="Public"
            line="Anyone with the link can open it"
            chosen={link !== null}
            held={changing}
            first={false}
            onChoose={() => {
              void choose(true);
            }}
          />
          {link !== null ? (
            <div className="mt-2 border-t border-line px-2 pt-2.5 pb-1">
              <PublicLink link={link} />
            </div>
          ) : changing ? (
            <div className="mt-2 border-t border-line px-2 pt-2.5 pb-1" aria-hidden="true">
              <span className="share-shape h-8 w-full" />
              <span className="share-shape mt-2.5 w-52" />
            </div>
          ) : null}
          {/* Always here, so that what it comes to hold is announced. */}
          <p className={note === '' ? 'sr-only' : 'mt-2 px-2 pb-1 text-xs text-soft'} role="status">
            {note}
          </p>
        </div>
      ) : null}
    </div>
  );
}
