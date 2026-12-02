/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * The shell every panel of the right column shares: a header that folds the panel away over its
 * body.
 *
 * The header reads as a quiet list's section title: the panel's name in a small plain weight, the
 * arrow that folds it, and one summary at its right end (a count, the plan's progress), with the
 * panel's own controls after it while it is unfolded. The summary is part of the folding button,
 * so its name says both, title first. Panels stand apart by an inset hairline (`.studio-pane` in
 * `studio.css`), never by a box. The body is unmounted while folded, so a folded panel does no
 * work. The arrow is quiet (`.panel-chevron`): it shows while the pointer or the keyboard is on the
 * header, and stays faintly while the panel is folded.
 * @module
 */
import { useId, type ReactNode } from 'react';
import { ChevronDown } from 'lucide-react';

/** Props of {@link Panel}. */
interface PanelProps {
  /** The panel's title. */
  title: string;
  /** Whether it is unfolded. */
  open: boolean;
  /** Folds or unfolds it. */
  onToggle: () => void;
  /** The summary at the header's right end, such as a count; folded or not. */
  badge?: ReactNode;
  /** Controls at the header's end, shown while unfolded. */
  actions?: ReactNode;
  /** The body. */
  children: ReactNode;
}

/**
 * Renders a foldable panel.
 *
 * @param props The component's props.
 * @returns The panel.
 */
export function Panel({ title, open, onToggle, badge, actions, children }: PanelProps) {
  const bodyId = useId();
  return (
    <section className="panel" data-open={open} aria-label={title}>
      <div className="panel-header">
        <button type="button" className="panel-toggle" aria-expanded={open} aria-controls={bodyId} onClick={onToggle}>
          <span className="truncate">{title}</span>
          <ChevronDown className="panel-chevron" aria-hidden="true" />
          {badge === undefined ? null : <span className="panel-summary">{badge}</span>}
        </button>
        {open ? actions : null}
      </div>
      {open ? (
        <div id={bodyId} className="panel-body">
          {children}
        </div>
      ) : null}
    </section>
  );
}
