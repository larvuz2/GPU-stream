/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * A section inside a panel that folds: its title, which is the control, and its body.
 *
 * The title is small and plain, and a hairline parts it from the section above (`.fold-section` in
 * `studio.css`). The arrow beside it is quiet (`.fold-arrow`): it shows while the pointer or the
 * keyboard is on the title, and stays faintly while the section is folded. At the title's right is
 * the section's one control, such as the plus that adds to it, while it is open, and its summary,
 * such as how many engines run, while it is folded. What is folded is the workspace's to remember
 * (`folds.ts`); the body is unmounted while folded, so a folded section does no work.
 * @module
 */
import { useId, type ReactNode } from 'react';
import { ChevronDown } from 'lucide-react';
import { useFold } from './folds';

/** Props of {@link FoldSection}. */
interface FoldSectionProps {
  /** The section's id among what folds in the right column, such as `environment.engines`. */
  id: string;
  /** The title. */
  label: string;
  /** The control at the title's right while the section is open, such as the plus that adds to it. */
  action?: ReactNode;
  /** A few words at the title's right while the section is folded. */
  summary?: string;
  /** The body. */
  children: ReactNode;
}

/**
 * Renders a section that folds.
 *
 * @param props The component's props.
 * @returns The section.
 */
export function FoldSection({ id, label, action, summary, children }: FoldSectionProps) {
  const { open, toggle } = useFold(id);
  const bodyId = useId();
  return (
    <div className="fold-section">
      <div className="flex min-h-7 items-center gap-2">
        <h3 className="fold-title min-w-0 flex-1">
          <button type="button" className="fold-head" aria-expanded={open} aria-controls={bodyId} onClick={toggle}>
            {label}
            <ChevronDown className="fold-arrow" aria-hidden="true" />
          </button>
        </h3>
        {open ? action : summary === undefined ? null : <span className="truncate text-xs text-faint">{summary}</span>}
      </div>
      {open ? (
        <div id={bodyId} className="mt-1">
          {children}
        </div>
      ) : null}
    </div>
  );
}
