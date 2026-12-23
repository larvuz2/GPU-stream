/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * The connect dialog's first step (`ConnectSocial.tsx`): a page of everything there is to connect,
 * what works here beside what is only announced.
 *
 * The page's title stays above it, clear of the dialog's close button, and the rest scrolls under
 * it. With nothing connected it opens on a mark, a headline, and what connecting is for; once
 * something is, on how much is connected, what it is, and what needs signing in to again. A row of
 * chips under that goes to each section: a chip scrolls the page to the section and moves the
 * focus to its heading, so the next Tab is the section's first button.
 *
 * A section is a small label with a rule to the page's edge, then a card for each service
 * (`connectionRows.ts`): its mark in its brand's colors, its name over what of it is connected, and a button in
 * the brand's own colors, which is what a person looks for before they sign in anywhere. A service
 * whose sign-in runs in another tab says under its line what to do where no tab appears. One that cannot
 * be connected here is muted, with "Soon" where the button would be, in text alone, so nothing in
 * it looks as if it could be pressed. The page's own dress is Moody's: lavender for the glow, since
 * what is connected is what the agent works with, and lime for the focus.
 *
 * The focus starts on the title, so the page is read from its top, or, coming back from a
 * service's step, on that service's button.
 * @module
 */
import { useId, useMemo, useRef, type ReactNode, type Ref } from 'react';
import { ArrowRight, Check, Lightbulb, RotateCw } from 'lucide-react';
import { brand } from '../lib/catalog';
import { cx } from '../lib/cx';
import { countOf, listText } from '../lib/format';
import { BrandTile } from './BrandTile';
import { buttonBackground, CONNECT_BUTTONS, type Connectable } from './brandTiles';
import {
  connectionSections,
  type ConnectAction,
  type ConnectionRow,
  type ConnectionSection,
  type ConnectStart,
  type Reach,
} from './connectionRows';
import { useFirstFocus } from './hooks';
import { PlugMark } from './PlugMark';
import './connections.css';

/** Props of {@link Connections}. */
interface ConnectionsProps {
  /** The `id` the title takes. */
  titleId: string;
  /** What the services depend on. */
  reach: Reach;
  /** The service whose step the person came back from, where they did. */
  left?: Connectable;
  /** What stands between the top of the page and the sections: the socials of the person's other projects. */
  children: ReactNode;
  /** Goes on to a service's step. */
  onPick: (start: ConnectStart) => void;
}

/**
 * Renders the page of everything there is to connect.
 *
 * @param props The component's props.
 * @returns The step.
 */
export function Connections({ titleId, reach, left, children, onPick }: ConnectionsProps) {
  const prefix = useId();
  const title = useRef<HTMLHeadingElement>(null);
  const returned = useRef<HTMLButtonElement>(null);
  const headings = useRef(new Map<string, HTMLHeadingElement>());
  const { health, adWays, socials, adAccounts } = reach;
  const sections = useMemo(
    () => connectionSections({ health, adWays, socials, adAccounts }),
    [health, adWays, socials, adAccounts],
  );
  const adsOpen = sections.some(({ rows }) => rows.some((row) => row.opensTab));
  const back = sections.some(({ rows }) => rows.some(({ action }) => action !== null && action.service === left));
  useFirstFocus(title, !back);
  useFirstFocus(returned, back);

  return (
    <div className="connections">
      <h2 ref={title} id={titleId} tabIndex={-1} className="connections-title display">
        Connections
      </h2>
      <div className="connections-body thin-scroll">
        <Opening sections={sections} adsOpen={adsOpen} />
        <nav className="connections-chips" aria-label="Kinds of connections">
          {sections.map((section) => (
            <button
              key={section.id}
              type="button"
              className="chip connections-chip"
              onClick={() => {
                const heading = headings.current.get(section.id);
                heading?.focus({ preventScroll: true });
                heading?.scrollIntoView({ block: 'start' });
              }}
            >
              {section.title}
            </button>
          ))}
        </nav>
        {children}
        {sections.map((section) => (
          <section key={section.id} aria-labelledby={`${prefix}${section.id}`} className="connections-section">
            <h3
              ref={(node) => {
                if (node === null) {
                  headings.current.delete(section.id);
                } else {
                  headings.current.set(section.id, node);
                }
              }}
              id={`${prefix}${section.id}`}
              tabIndex={-1}
              className="connections-label"
            >
              {section.title}
            </h3>
            <ul className="connections-list">
              {section.rows.map((row) => (
                <Row
                  key={row.id}
                  row={row}
                  buttonRef={row.action !== null && row.action.service === left ? returned : undefined}
                  onPick={onPick}
                />
              ))}
            </ul>
          </section>
        ))}
      </div>
    </div>
  );
}

/** Props of {@link Opening}. */
interface OpeningProps {
  /** Every section. */
  sections: readonly ConnectionSection[];
  /** Whether an ad platform can be connected here. */
  adsOpen: boolean;
}

/**
 * Renders the top of the page: what connecting is for while nothing is connected, else what is.
 *
 * Ads are spoken of only where the person can connect them.
 *
 * @param props The component's props.
 * @returns The opening.
 */
function Opening({ sections, adsOpen }: OpeningProps) {
  const connected = sections.flatMap((section) => section.rows).filter((row) => row.connected > 0);
  const lapsed = connected.filter((row) => row.lapsed).map((row) => row.name);
  if (connected.length > 0) {
    const total = connected.reduce((sum, row) => sum + row.connected, 0);
    return (
      <header className="connections-opening" data-connected="true">
        <p className="connections-headline display">{countOf(total, 'connection')} in this project</p>
        <p className="lede mt-2 text-sm">{listText(connected.map((row) => row.name))}.</p>
        {lapsed.length === 0 ? null : (
          <p className="mt-1 text-sm text-warn">
            {listText(lapsed)} {lapsed.length === 1 ? 'needs' : 'need'} a new sign-in.
          </p>
        )}
      </header>
    );
  }
  return (
    <header className="connections-opening">
      <PlugMark className="connections-plug" />
      <p className="connections-headline display">Nothing is connected to this project yet.</p>
      <p className="lede mt-4 text-[0.9375rem]">
        {adsOpen
          ? `Connect your socials so ${brand} can post there, and your ad accounts so it can read and run your campaigns.`
          : `Connect your socials so ${brand} can post what it makes there.`}
      </p>
      <p className="connections-note">
        A connection belongs to this project alone. Disconnect it whenever you like. Anything marked Soon cannot be
        connected yet.
      </p>
    </header>
  );
}

/** Props of {@link Row}. */
interface RowProps {
  /** The service. */
  row: ConnectionRow;
  /** Holds its button, for the row that takes the focus. */
  buttonRef?: Ref<HTMLButtonElement>;
  /** Goes on to its step. */
  onPick: (start: ConnectStart) => void;
}

/**
 * Renders a service's card.
 *
 * @param props The component's props.
 * @returns The card.
 */
function Row({ row, buttonRef, onPick }: RowProps) {
  const { action, waiting, connected, lapsed } = row;
  return (
    <li className="connection" data-waiting={waiting !== null}>
      <div className="connection-line">
        <BrandTile mark={row.mark} name={row.name} />
        <div className="min-w-0 flex-1">
          <p className="connection-name">
            {row.name}
            {connected === 0 ? null : (
              <span className={cx('connection-mark', lapsed ? 'text-warn' : 'text-ok')}>
                {lapsed ? <RotateCw aria-hidden="true" /> : <Check aria-hidden="true" />}
                {lapsed ? 'Needs a new sign-in' : connected === 1 ? 'Connected' : `${String(connected)} connected`}
              </span>
            )}
          </p>
          <p className="connection-detail">{row.detail}</p>
        </div>
        {action === null ? null : <ConnectButton action={action} name={row.name} buttonRef={buttonRef} onPick={onPick} />}
        {waiting === null ? null : <span className="connection-waiting">{waiting}</span>}
      </div>
      {row.opensTab ? (
        <p className="connection-hint">
          <Lightbulb aria-hidden="true" />
          The sign-in opens in another tab. If none appears, allow pop-ups for this site.
        </p>
      ) : null}
    </li>
  );
}

/** Props of {@link ConnectButton}. */
interface ConnectButtonProps {
  /** What the button does. */
  action: ConnectAction;
  /** The service's name. */
  name: string;
  /** Holds the button. */
  buttonRef?: Ref<HTMLButtonElement>;
  /** Goes on to its step. */
  onPick: (start: ConnectStart) => void;
}

/**
 * Renders a service's button, in its brand's colors.
 *
 * @param props The component's props.
 * @returns The button.
 */
function ConnectButton({ action, name, buttonRef, onPick }: ConnectButtonProps) {
  const colors = CONNECT_BUTTONS[action.service];
  return (
    <button
      ref={buttonRef}
      type="button"
      className="btn connection-button"
      style={{ background: buttonBackground(colors), color: colors.ink, borderColor: colors.edge }}
      aria-label={`${action.label} ${name}`}
      onClick={() => {
        onPick(action.start);
      }}
    >
      <ArrowRight className="size-4" aria-hidden="true" />
      {action.label}
    </button>
  );
}
