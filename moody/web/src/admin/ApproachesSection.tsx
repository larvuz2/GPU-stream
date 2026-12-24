/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * The Video and cinema view (`GET /v1/admin/approaches`): every way Moody makes video, film, animation,
 * and music, by group, and under them the models the generation tools offer.
 *
 * A way shows its name, what it makes, and where it comes from; opening it shows what a person says to get
 * it, its steps, and what does the work. A source is a link only where it is an `https` address, opened in
 * a new tab with no referrer. The filter narrows the ways on the page, and each group counts what it shows.
 * The route is read when the view first opens, and the read is kept while the page is open.
 * @module
 */
import { ChevronDown, ChevronRight, Search } from 'lucide-react';
import { useEffect, useState, type ReactNode } from 'react';
import { AdminError, MEDIA_KINDS, type AdminClient, type Approach, type ApproachList, type MediaModel } from './api';
import { grouped, isSecure, secondsText } from './approaches';
import { Table, type Column } from './Table';

/** What each kind of model makes. */
const MAKES: Record<(typeof MEDIA_KINDS)[number], string> = { video: 'Video', image: 'Pictures', audio: 'Sound' };

/**
 * Writes a group's name as a heading.
 *
 * @param name The name, as the list has it.
 * @returns It with its first letter capital.
 */
function titled(name: string): string {
  return name.charAt(0).toUpperCase() + name.slice(1);
}

/** A model as a row of the table. */
type ModelRow = MediaModel & { makes: string };

/** The models table's columns. */
const MODEL_COLUMNS: Column<ModelRow>[] = [
  {
    id: 'model',
    label: 'Model',
    sort: (row) => row.title ?? row.name,
    render: (row) => (
      <span className="admin-stack">
        <span>{row.title ?? row.name}</span>
        {row.title !== null && <span className="admin-sub">{row.name}</span>}
      </span>
    ),
  },
  { id: 'makes', label: 'Makes', sort: (row) => row.makes, render: (row) => row.makes },
  {
    id: 'endpoints',
    label: 'Endpoint',
    className: 'admin-endpoints',
    render: (row) => (
      <span className="admin-stack">
        {row.endpoints.map((endpoint) => (
          <span key={endpoint} className="admin-sub">
            {endpoint}
          </span>
        ))}
      </span>
    ),
  },
  { id: 'seconds', label: 'Length', sort: (row) => row.seconds?.[1] ?? null, numeric: true, render: (row) => secondsText(row.seconds) },
  { id: 'resolutions', label: 'Resolutions', render: (row) => row.resolutions.join(', ') || '—' },
  { id: 'sound', label: 'Sound', sort: (row) => (row.sound ? 1 : 0), render: (row) => (row.sound ? 'Yes' : 'No') },
  {
    id: 'references',
    label: 'References',
    numeric: true,
    sort: (row) => (typeof row.references === 'number' ? row.references : null),
    render: (row) =>
      typeof row.references === 'number' ? (row.references === 0 ? '—' : row.references) : row.references ? 'Yes' : '—',
  },
];

/**
 * Renders where a way comes from: a link to it where there is one to make.
 *
 * @param props The component's props.
 * @param props.approach The way.
 * @returns The line.
 */
function Source({ approach }: { approach: Approach }) {
  const { title, creator, url } = approach.source;
  if (title === undefined) {
    return creator;
  }
  return (
    <>
      {isSecure(url) ? (
        <a className="link" href={url} target="_blank" rel="noreferrer">
          {title}
        </a>
      ) : (
        title
      )}
      <span className="admin-way-creator"> by {creator}</span>
    </>
  );
}

/**
 * Renders one labeled part of an opened way, or nothing where it has nothing.
 *
 * @param props The component's props.
 * @param props.label The part's name.
 * @param props.children What it holds.
 * @returns The part.
 */
function Part({ label, children }: { label: string; children: ReactNode }) {
  return (
    <>
      <dt>{label}</dt>
      <dd>{children}</dd>
    </>
  );
}

/**
 * Renders what a way shows when opened.
 *
 * @param props The component's props.
 * @param props.approach The way.
 * @returns Its details.
 */
function Details({ approach }: { approach: Approach }) {
  const { source } = approach;
  const about = [
    source.published === undefined ? null : `published ${source.published}`,
    source.language ?? null,
    source.length_seconds === undefined ? null : `${String(Math.round(source.length_seconds / 60))} min`,
  ].filter((part) => part !== null);
  return (
    <dl className="admin-way-detail">
      <Part label="Good for">{approach.good_for}</Part>
      <Part label="A person says">
        <ul>
          {approach.asks.map((ask) => (
            <li key={ask}>“{ask}”</li>
          ))}
        </ul>
      </Part>
      <Part label="Steps">
        <ol>
          {approach.steps.map((step) => (
            <li key={step}>{step}</li>
          ))}
        </ol>
      </Part>
      <Part label="Skill">
        {[approach.skill, ...(approach.references ?? [])].join(' · ')}
      </Part>
      {approach.tools.length > 0 && <Part label="Tools">{approach.tools.join(', ')}</Part>}
      {approach.commands.length > 0 && <Part label="Commands">{approach.commands.join(', ')}</Part>}
      {approach.models.length > 0 && <Part label="Models">{approach.models.join(', ')}</Part>}
      {(about.length > 0 || source.note !== undefined || isSecure(source.channel)) && (
        <Part label="About the source">
          {about.length > 0 && <p>{about.join(', ')}</p>}
          {isSecure(source.channel) && (
            <p>
              <a className="link" href={source.channel} target="_blank" rel="noreferrer">
                {source.creator}’s channel
              </a>
            </p>
          )}
          {source.note !== undefined && <p>{source.note}</p>}
        </Part>
      )}
      <Part label="Added">{approach.added}</Part>
    </dl>
  );
}

/**
 * Renders one way: a button that opens it, and its source beside.
 *
 * @param props The component's props.
 * @param props.approach The way.
 * @param props.open Whether it is open.
 * @param props.onToggle Opens or closes it.
 * @returns The row.
 */
function Way({ approach, open, onToggle }: { approach: Approach; open: boolean; onToggle: () => void }) {
  const Arrow = open ? ChevronDown : ChevronRight;
  const details = `way-${approach.id}`;
  return (
    <li className="admin-way">
      <div className="admin-way-row">
        <button type="button" className="admin-way-open" aria-expanded={open} aria-controls={open ? details : undefined} onClick={onToggle}>
          <Arrow className="size-4 shrink-0 text-muted" aria-hidden="true" />
          <span className="admin-stack">
            <span className="admin-way-name">
              {approach.name}
              {approach.status === 'draft' && <span className="pill">Draft</span>}
            </span>
            <span className="admin-way-what">{approach.what}</span>
          </span>
        </button>
        <p className="admin-way-source">
          <Source approach={approach} />
        </p>
      </div>
      {open && (
        <div id={details}>
          <Details approach={approach} />
        </div>
      )}
    </li>
  );
}

/** Props of {@link ApproachesSection}. */
export interface ApproachesSectionProps {
  /** Reads the list. */
  client: AdminClient;
  /** Closes the page on a refused password. */
  onPasswordRefused: (error: unknown) => void;
}

/**
 * Renders the view.
 *
 * @param props The component's props.
 * @returns The view.
 */
export function ApproachesSection({ client, onPasswordRefused }: ApproachesSectionProps) {
  const [list, setList] = useState<ApproachList | null>(null);
  const [problem, setProblem] = useState<string | null>(null);
  const [query, setQuery] = useState('');
  const [open, setOpen] = useState<ReadonlySet<string>>(new Set());

  useEffect(() => {
    let current = true;
    client.approaches().then(
      (read) => {
        if (current) {
          setList(read);
          setProblem(null);
        }
      },
      (error: unknown) => {
        if (current) {
          setProblem(error instanceof Error ? error.message : 'The list could not be read.');
          if (error instanceof AdminError && (error.status === 401 || error.status === 429)) {
            onPasswordRefused(error);
          }
        }
      },
    );
    return () => {
      current = false;
    };
  }, [client, onPasswordRefused]);

  if (list === null) {
    return (
      <p className="admin-empty" role={problem === null ? 'status' : 'alert'}>
        {problem ?? 'Reading the list…'}
      </p>
    );
  }

  /**
   * Opens a way, or closes it.
   *
   * @param id The way's id.
   */
  const toggle = (id: string): void => {
    setOpen((current) => {
      const next = new Set(current);
      if (!next.delete(id)) {
        next.add(id);
      }
      return next;
    });
  };

  const groups = grouped(list.groups, list.approaches, query);
  const found = groups.reduce((count, group) => count + group.approaches.length, 0);
  const models = MEDIA_KINDS.flatMap((kind) => list.models[kind].map((model) => ({ ...model, makes: MAKES[kind] })));

  return (
    <>
      <div className="admin-toolbar">
        <p className="admin-note" role="status">
          {query.trim() === ''
            ? `${String(found)} ways to make video and music`
            : `${String(found)} of ${String(list.approaches.length)} ways`}
        </p>
        <label className="admin-search">
          <Search className="size-4 text-muted" aria-hidden="true" />
          <span className="sr-only">Filter the ways</span>
          <input
            type="search"
            className="field"
            placeholder="Filter"
            value={query}
            onChange={(event) => {
              setQuery(event.target.value);
            }}
          />
        </label>
      </div>
      {groups.length === 0 && <p className="admin-empty">No way matches “{query.trim()}”.</p>}
      {groups.map((group) => (
        <section key={group.name} className="admin-card admin-ways" aria-label={titled(group.name)}>
          <h2 className="admin-ways-title">
            {titled(group.name)}
            <span className="admin-tab-count">{group.approaches.length}</span>
          </h2>
          <ul>
            {group.approaches.map((approach) => (
              <Way
                key={approach.id}
                approach={approach}
                open={open.has(approach.id)}
                onToggle={() => {
                  toggle(approach.id);
                }}
              />
            ))}
          </ul>
        </section>
      ))}
      <section className="admin-card admin-tables" aria-label="Models">
        <h2 className="admin-ways-title">Models on offer</h2>
        <Table
          label="Models on offer"
          columns={MODEL_COLUMNS}
          rows={models}
          rowKey={(row) => `${row.makes}:${row.name}`}
          initialSort={{ column: 'makes', direction: 'desc' }}
          empty="No models."
        />
      </section>
    </>
  );
}
