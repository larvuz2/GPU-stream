/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * A content page's prose as text and anchors (`prose.ts`): a link to a page of the site is a plain
 * anchor to its address, and a link to an outside source opens in the same tab with no hold on this
 * one. Everything else is text, which React escapes.
 * @module
 */
import { Fragment } from 'react';
import { pagePath } from './links';
import { inlines } from './prose';

/** Props of {@link Prose}. */
interface ProseProps {
  /** The prose string, inline links allowed. */
  text: string;
}

/**
 * Renders a prose string, to sit inside the caller's own paragraph or list item.
 *
 * @param props The component's props.
 * @returns The runs.
 */
export function Prose({ text }: ProseProps) {
  return inlines(text).map((run, index) => {
    const key = `${String(index)}-${run.kind}`;
    switch (run.kind) {
      case 'page':
        return (
          <a key={key} href={pagePath(run.slug)} className="link">
            {run.text}
          </a>
        );
      case 'external':
        return (
          <a key={key} href={run.href} rel="noopener" className="link">
            {run.text}
          </a>
        );
      case 'text':
      case 'invalid':
        return <Fragment key={key}>{run.text}</Fragment>;
    }
  });
}
