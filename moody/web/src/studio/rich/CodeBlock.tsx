/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * Source code in a reply, highlighted for its language, with a button that copies it.
 *
 * The highlighter (`highlight.ts`) splits the code into tokens whose text, put back together, is
 * the code exactly, and each becomes a span of its kind's class, so the code stays text React
 * escapes and nothing in it is ever markup. A block still being written is highlighted as it grows;
 * the work is linear in its length.
 * @module
 */
import { Fragment, useMemo } from 'react';
import { BlockFrame } from './BlockFrame';
import { highlight, languageLabel } from './highlight';
import './highlight.css';

/** Props of {@link CodeBody} and {@link CodeBlock}. */
interface CodeProps {
  /** The language of the block's info string, or `''`. */
  language: string;
  /** The code. */
  text: string;
}

/**
 * Renders highlighted code without a frame, for a block that shows it as one of its views.
 *
 * @param props The component's props.
 * @returns The code.
 */
export function CodeBody({ language, text }: CodeProps) {
  const tokens = useMemo(() => highlight(text, language), [text, language]);
  return (
    <pre className="rich-code">
      <code>
        {tokens.map((token, index) =>
          token.kind === null ? (
            <Fragment key={index}>{token.text}</Fragment>
          ) : (
            <span key={index} className={`hl-${token.kind}`}>
              {token.text}
            </span>
          ),
        )}
      </code>
    </pre>
  );
}

/**
 * Renders a code block in its frame.
 *
 * @param props The component's props.
 * @returns The block.
 */
export function CodeBlock({ language, text }: CodeProps) {
  return (
    <BlockFrame label={languageLabel(language)} copy={text} flush>
      <CodeBody language={language} text={text} />
    </BlockFrame>
  );
}
