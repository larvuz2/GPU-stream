/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * What Enter does in a message box, one rule for every box that sends.
 *
 * With a mouse or a trackpad, Enter sends and Shift+Enter starts a new line, as in any chat
 * composer. A phone's keyboard has no Shift+Enter, so on a device whose main pointer is a finger the
 * return key starts a new line and the button sends; Ctrl+Enter or Command+Enter still sends from a
 * keyboard attached to a tablet. Enter that confirms an input method's composition (a word chosen in
 * a Japanese or Chinese IME) never sends.
 * @module
 */

/** Matches a device whose main pointer is a finger, a phone or a tablet. */
export const TOUCH = '(pointer: coarse)';

/** What {@link sendsOnEnter} reads of a key press. */
interface KeyPress {
  key: string;
  shiftKey: boolean;
  ctrlKey: boolean;
  metaKey: boolean;
  nativeEvent: { isComposing: boolean };
}

/**
 * Whether a key pressed in a message box sends the message.
 *
 * @param event The key press.
 * @returns Whether to send; otherwise the key is the field's own.
 */
export function sendsOnEnter(event: KeyPress): boolean {
  if (event.key !== 'Enter' || event.shiftKey || event.nativeEvent.isComposing) {
    return false;
  }
  return event.ctrlKey || event.metaKey || !window.matchMedia(TOUCH).matches;
}
