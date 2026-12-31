/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * The marks and links a scheduled task and its runs are drawn with.
 * @module
 */
import type { MouseEvent, ReactNode } from 'react';
import { ArrowUpRight, Clock, FileText } from 'lucide-react';
import type { Run, RunLink, Task } from '../../lib/api';
import { SocialMark } from '../SocialMarks';
import { cx } from '../../lib/cx';
import { networkName } from './words';

/** Props of {@link LiveMark}. */
interface LiveMarkProps {
  /** Whether the light beats, as it does while the task is running. */
  beats?: boolean;
  /** The words beside the light. */
  children: ReactNode;
}

/**
 * Renders the green light of a task that is live, with its words.
 *
 * @param props The component's props.
 * @returns The light and the words.
 */
export function LiveMark({ beats = false, children }: LiveMarkProps) {
  return (
    <span className="sched-live">
      <span className={cx('dot dot-on', beats && 'dot-live')} aria-hidden="true" />
      {children}
    </span>
  );
}

/** Props of {@link TaskMark}. */
interface TaskMarkProps {
  /** The task. */
  task: Task;
}

/**
 * Renders the network's mark for a task that posts, else a clock.
 *
 * @param props The component's props.
 * @returns The mark.
 */
export function TaskMark({ task }: TaskMarkProps) {
  const social = task.may_post[0];
  return social === undefined ? (
    <Clock aria-hidden="true" />
  ) : (
    <SocialMark network={social.network} name={networkName(social.network)} />
  );
}

/** Opens the file a run made, in the project it made it in. */
export type OpenFile = (projectId: string, assetId: string) => void;

/** Props of {@link RunLinks}. */
interface RunLinksProps {
  /** The run. */
  run: Run;
  /** Opens a file. */
  onFile: OpenFile;
  /** How many to show. */
  most?: number;
}

/**
 * Renders what a run made as links: a post opens on its network in a new tab, a file in the media viewer.
 *
 * @param props The component's props.
 * @returns The links, or nothing where it made none.
 */
export function RunLinks({ run, onFile, most }: RunLinksProps) {
  const links = run.links.slice(0, most);
  if (links.length === 0) {
    return null;
  }
  const stop = (event: MouseEvent): void => {
    event.stopPropagation();
  };
  return (
    <span className="sched-links">
      {links.map((link) => (
        <RunLinkItem
          key={linkKey(link)}
          link={link}
          onFile={(assetId) => {
            onFile(run.project_id, assetId);
          }}
          onPress={stop}
        />
      ))}
    </span>
  );
}

/** @returns What tells a run's links apart. */
function linkKey(link: RunLink): string {
  return link.kind === 'post' ? link.url : link.asset_id;
}

/** Props of {@link RunLinkItem}. */
interface RunLinkItemProps {
  /** The link. */
  link: RunLink;
  /** Opens it where it is a file. */
  onFile: (assetId: string) => void;
  /** Keeps a press from reaching the row around it. */
  onPress: (event: MouseEvent) => void;
}

/**
 * Renders one link.
 *
 * @param props The component's props.
 * @returns The anchor of a post, or the button of a file.
 */
function RunLinkItem({ link, onFile, onPress }: RunLinkItemProps) {
  if (link.kind === 'post') {
    return (
      <a className="sched-link" href={link.url} target="_blank" rel="noopener noreferrer" onClick={onPress}>
        {link.label}
        <ArrowUpRight aria-hidden="true" />
        <span className="sr-only"> (opens {networkName(link.network)} in a new tab)</span>
      </a>
    );
  }
  return (
    <button
      type="button"
      className="sched-link"
      aria-haspopup="dialog"
      onClick={() => {
        onFile(link.asset_id);
      }}
    >
      <FileText aria-hidden="true" />
      {link.label}
    </button>
  );
}

/** Props of {@link RunConfirm}. */
interface RunConfirmProps {
  /** What is asked. */
  question: string;
  /** The classes of the two buttons. */
  buttonClass: string;
  /** Runs the task. */
  onYes: () => void;
  /** Leaves it be. */
  onNo: () => void;
}

/**
 * Renders the question asked before a run that posts, in the place of the button that would run it.
 * The focus starts on Cancel, so a key pressed twice publishes nothing, and Escape cancels.
 *
 * @param props The component's props.
 * @returns The question with its two answers.
 */
export function RunConfirm({ question, buttonClass, onYes, onNo }: RunConfirmProps) {
  return (
    <span
      className="sched-confirm"
      role="group"
      aria-label={question}
      onKeyDown={(event) => {
        if (event.key === 'Escape') {
          event.preventDefault();
          event.stopPropagation();
          onNo();
        }
      }}
    >
      <span className="sched-question">{question}</span>
      <button type="button" className={buttonClass} onClick={onYes}>
        Post now
      </button>
      <button type="button" className={buttonClass} autoFocus onClick={onNo}>
        Cancel
      </button>
    </span>
  );
}
