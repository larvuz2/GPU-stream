/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * A formula in the agent's text, typeset by the browser as MathML.
 *
 * `math.ts` turns the TeX into a tree of plain data; this component builds the elements from
 * that tree itself, with `createElementNS` and `textContent`, into a span React renders empty
 * and never touches again. No string of markup is ever parsed: an element is created only when
 * its name is one of `MATH_TAGS`, an attribute is set only when its name is one of
 * `MATH_ATTRIBUTES`, and a class only when it is one of `MATH_CLASSES`, so whatever the agent
 * writes, a formula can hold no link, handler, or style.
 *
 * Inline math sits on the line's baseline; display math is a centered block that scrolls
 * sideways when it is wider than the conversation. The source is the `math` element's
 * `alttext`, for screen readers and for copying. A formula that cannot be read as a whole shows
 * its source as quiet code in the error color, and why in its title.
 * @module
 */
import { useLayoutEffect, useMemo, useRef } from 'react';
import { MATH_ATTRIBUTES, MATH_CLASSES, MATH_TAGS, texToMathml, type MathNode } from './math';
import './math.css';

/** The MathML namespace, which every element of a formula is created in. */
const MATHML = 'http://www.w3.org/1998/Math/MathML';

/** Props of {@link MathView}. */
interface MathViewProps {
  /** The formula, without its `$` delimiters. */
  tex: string;
  /** Whether it is display math, set as a block of its own. */
  display: boolean;
}

/**
 * Builds the elements of a formula's tree.
 *
 * @param node The tree.
 * @returns The element, or `null` for one whose name is not allowed (and so for its children).
 */
function build(node: MathNode): Element | null {
  if (!MATH_TAGS.has(node.tag)) {
    return null;
  }
  const built = document.createElementNS(MATHML, node.tag);
  for (const [name, value] of Object.entries(node.attrs ?? {})) {
    if (!MATH_ATTRIBUTES.has(name)) {
      continue;
    }
    if (name === 'class') {
      const kept = value.split(/\s+/).filter((one) => MATH_CLASSES.has(one));
      if (kept.length > 0) {
        built.setAttribute('class', kept.join(' '));
      }
      continue;
    }
    built.setAttribute(name, value);
  }
  if (node.text !== undefined) {
    built.textContent = node.text;
    return built;
  }
  for (const child of node.children ?? []) {
    const element = build(child);
    if (element !== null) {
      built.append(element);
    }
  }
  return built;
}

/**
 * Renders one formula.
 *
 * @param props The component's props.
 * @returns The typeset formula, or its source where it cannot be read.
 */
export function MathView({ tex, display }: MathViewProps) {
  const result = useMemo(() => texToMathml(tex, display), [tex, display]);
  const host = useRef<HTMLSpanElement>(null);

  useLayoutEffect(() => {
    const element = host.current;
    if (element === null || !result.ok) {
      return;
    }
    const built = build(result.node);
    element.replaceChildren(...(built === null ? [] : [built]));
    return () => {
      element.replaceChildren();
    };
  }, [result]);

  if (!result.ok) {
    return (
      <span className={display ? 'math-display' : 'math-inline'}>
        <code className="math-failed" title={result.error}>
          {tex}
        </code>
      </span>
    );
  }
  return <span ref={host} className={display ? 'math-display' : 'math-inline'} />;
}
