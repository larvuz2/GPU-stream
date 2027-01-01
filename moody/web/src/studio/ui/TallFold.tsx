/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * Keeps a card of many choices no taller than about 60% of the screen.
 *
 * A pick or gallery card shows its first choices and "More" under them; the rest, and the
 * card's own foot, stay where they are once it is pressed. Content that fits is drawn as it is.
 * The clipped part is `overflow: clip`, which cannot scroll, so a focus that moves into it (by
 * the keyboard) opens the card rather than leaving the person on a control out of sight.
 * @module
 */
import { useEffect, useRef, useState, type FocusEvent, type ReactNode } from 'react';

/** Props of {@link TallFold}. */
interface TallFoldProps {
  /** The card's body. */
  children: ReactNode;
}

/**
 * Renders a body that folds where it is too tall.
 *
 * @param props The component's props.
 * @returns The body, with "More" under it while clipped.
 */
export function TallFold({ children }: TallFoldProps) {
  const body = useRef<HTMLDivElement>(null);
  const [open, setOpen] = useState(false);
  const [clipped, setClipped] = useState(false);
  useEffect(() => {
    const element = body.current;
    const content = element?.firstElementChild;
    if (element === null || content === null || content === undefined || open) {
      return;
    }
    const observer = new ResizeObserver(() => {
      setClipped(element.scrollHeight > element.clientHeight + 1);
    });
    observer.observe(element);
    observer.observe(content);
    return () => {
      observer.disconnect();
    };
  }, [open]);

  /**
   * Opens the card where focus moves into what is out of sight.
   *
   * @param event The focus.
   */
  const onFocus = (event: FocusEvent<HTMLDivElement>): void => {
    const element = body.current;
    if (element !== null && event.target.getBoundingClientRect().bottom > element.getBoundingClientRect().bottom) {
      setOpen(true);
    }
  };
  return (
    <>
      <div ref={body} className="ui-tall" data-open={open || undefined} data-clipped={(!open && clipped) || undefined} onFocus={onFocus}>
        <div>{children}</div>
      </div>
      {!open && clipped ? (
        <button
          type="button"
          className="ui-more"
          onClick={() => {
            setOpen(true);
          }}
        >
          More
        </button>
      ) : null}
    </>
  );
}
