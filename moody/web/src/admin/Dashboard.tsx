/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * The admin page once the password opened it: the period picker, the overview's tiles, the first minutes, the series
 * by day, how the period divides, the pricing, and the users, turns, and engine sessions tables as
 * tabs. A switch in the header turns it to the Video and cinema view (`ApproachesSection.tsx`), which
 * has no period and reads its own route when first opened, and to the Agent view (`AgentSection.tsx`), which does
 * the same; the view is kept in the address (`approaches.ts`).
 *
 * The period scopes everything below it, so changing it reads all five routes again; showing one
 * user's turns reads the turns again for that user alone (`?user=`), which is what clicking a user
 * in the users table does. While a read is under way the page keeps what it showed, dimmed, rather
 * than blanking it. The search box narrows the open table to the users whose address or name holds
 * what is typed, on the page. A refusal of the password after it opened the page (it was changed
 * in the Secret, or the client was locked out) closes the page and says why on the password screen.
 *
 * The pricing strategy (`OffersSection.tsx`) reads beside the rest, over the same period and
 * refresh, and keeps its own reading and its own writes, so a control plane without its routes
 * leaves the rest of the page as it is.
 *
 * Everything else is read-only but a margin in the pricing section and credits granted from the users
 * table. A saved margin is taken into the figures at once, and the pricing is then read again
 * quietly, without dimming the page, since the machines' prices follow the machines margin and only
 * the control plane works them out. A grant's balance is taken into its user's row at once.
 * @module
 */
import { Lock, RefreshCw, Search, X } from 'lucide-react';
import { useCallback, useEffect, useRef, useState, type KeyboardEvent } from 'react';
import { BrandMark } from '../components/Brand';
import { brand } from '../lib/catalog';
import { cx } from '../lib/cx';
import { shortDateTime } from '../lib/format';
import {
  AdminError,
  PERIODS,
  type AdminClient,
  type CreditGrant,
  type GrantMade,
  type Overview,
  type Period,
  type Person,
  type Pricing,
  type SessionRow,
  type SourceCount,
  type Testers,
  type TurnsPage,
  type UserRow,
} from './api';
import { searchFor, VIEW_NAMES, VIEWS, viewOf, type View } from './approaches';
import { ApproachesSection } from './ApproachesSection';
import { DailyCharts } from './DailyChart';
import { FirstMinutes } from './FirstMinutes';
import { GrantDialog } from './GrantDialog';
import { OffersSection } from './OffersSection';
import { Outages, OverviewBreakdowns, OverviewTiles } from './OverviewTiles';
import { dayText, PERIOD_NAMES, personName } from './present';
import { AgentModelsSection } from './AgentModelsSection';
import { AgentSection } from './AgentSection';
import { PricingSection } from './PricingSection';
import { SessionsTable } from './SessionsTable';
import { TurnsTable } from './TurnsTable';
import { SourcesTally, TestersTally, UsersTable } from './UsersTable';

/** The tables, in the order of their tabs. */
const TABS = ['users', 'turns', 'sessions'] as const;

/** One table's tab. */
type Tab = (typeof TABS)[number];

/** What each tab is called. */
const TAB_NAMES: Record<Tab, string> = { users: 'Users', turns: 'Turns', sessions: 'Engine sessions' };

/** Props of {@link Dashboard}. */
interface DashboardProps {
  /** Reads the admin routes with the password that opened the page. */
  client: AdminClient;
  /** The period the password was checked with, and the overview that check read. */
  opened: { period: Period; overview: Overview };
  /** Whether the figures are the demo's. */
  demo: boolean;
  /** Closes the page and forgets the password. */
  onLock: () => void;
  /** Closes the page because the password was refused, with what the control plane said. */
  onRefused: (message: string) => void;
}

/**
 * Whether a person matches what was typed in the search box.
 *
 * @param person The person.
 * @param person.email Their address.
 * @param person.name Their name.
 * @param query What was typed, trimmed and in lowercase.
 * @returns `true` where the address or the name holds it.
 */
function matches({ email, name }: { email: string; name: string }, query: string): boolean {
  return query === '' || email.toLowerCase().includes(query) || name.toLowerCase().includes(query);
}

/**
 * Renders the admin page.
 *
 * @param props The component's props.
 * @returns The page.
 */
export function Dashboard({ client, opened, demo, onLock, onRefused }: DashboardProps) {
  const [period, setPeriod] = useState<Period>(opened.period);
  const [overview, setOverview] = useState<Overview>(opened.overview);
  const [users, setUsers] = useState<UserRow[] | null>(null);
  // How the users found the product, or `null` where the control plane records none.
  const [sources, setSources] = useState<SourceCount[] | null>(null);
  const [testers, setTesters] = useState<Testers | null>(null);
  const [turns, setTurns] = useState<TurnsPage | null>(null);
  const [sessions, setSessions] = useState<SessionRow[] | null>(null);
  const [pricing, setPricing] = useState<Pricing | null>(null);
  const [filter, setFilter] = useState<Person | null>(null);
  const [tab, setTab] = useState<Tab>('users');
  const [view, setView] = useState<View>(() => viewOf(window.location.search));
  // The views ever opened: one stays mounted after, so it reads once and keeps what was changed in it
  const [seen, setSeen] = useState<readonly View[]>([view]);
  const [query, setQuery] = useState('');
  const [problem, setProblem] = useState<string | null>(null);
  const [refreshed, setRefreshed] = useState(0);
  const [granting, setGranting] = useState<string | null>(null);
  // Which reads were last answered, by what they asked; a read is under way while its answer is older
  const [answered, setAnswered] = useState({ main: '', turns: '', pricing: '' });
  // The overview the password check read is the first period's, so the first read leaves it out
  const checked = useRef<Period | null>(opened.period);
  const tabs = useRef<Partial<Record<Tab, HTMLButtonElement | null>>>({});
  const mainRead = `${String(period)}:${String(refreshed)}`;
  const turnsRead = `${mainRead}:${filter?.id ?? ''}`;
  const loading = answered.main !== mainRead || answered.turns !== turnsRead || answered.pricing !== mainRead;
  // The read the page is on, so a quiet read of the pricing after a save lands only if it still is
  const latestRead = useRef(mainRead);

  /**
   * Takes a read that failed: a refused password closes the page, anything else is said above it.
   *
   * @param error What the read rejected with.
   */
  const failed = useCallback(
    (error: unknown): void => {
      const message = error instanceof Error ? error.message : 'The figures could not be read.';
      if (error instanceof AdminError && (error.status === 401 || error.status === 429)) {
        onRefused(message);
      } else {
        setProblem(message);
      }
    },
    [onRefused],
  );

  useEffect(() => {
    /** Shows the view of the address Back or Forward went to. */
    const follow = (): void => {
      const next = viewOf(window.location.search);
      setView(next);
      setSeen((was) => (was.includes(next) ? was : [...was, next]));
    };
    window.addEventListener('popstate', follow);
    return () => {
      window.removeEventListener('popstate', follow);
    };
  }, []);

  /**
   * Turns the page to a view and keeps it in the address.
   *
   * @param next The view.
   */
  const show = (next: View): void => {
    if (next !== view) {
      const { pathname, search, hash } = window.location;
      window.history.pushState(null, '', `${pathname}${searchFor(search, next)}${hash}`);
      setView(next);
      setSeen((was) => (was.includes(next) ? was : [...was, next]));
    }
  };

  useEffect(() => {
    let current = true;
    const skipOverview = checked.current === period;
    checked.current = null;
    Promise.all([skipOverview ? null : client.overview(period), client.users(period), client.sessions(period)])
      .then(([read, readUsers, readSessions]) => {
        if (current) {
          if (read !== null) {
            setOverview(read);
          }
          setUsers(readUsers.users);
          setSources(readUsers.sources);
          setTesters(readUsers.testers);
          setSessions(readSessions);
        }
      })
      .catch((error: unknown) => {
        if (current) {
          failed(error);
        }
      })
      .finally(() => {
        if (current) {
          setAnswered((was) => ({ ...was, main: mainRead }));
        }
      });
    return () => {
      current = false;
    };
  }, [client, period, mainRead, failed]);

  useEffect(() => {
    let current = true;
    latestRead.current = mainRead;
    client
      .pricing(period)
      .then((read) => {
        if (current) {
          setPricing(read);
        }
      })
      .catch((error: unknown) => {
        if (current) {
          failed(error);
        }
      })
      .finally(() => {
        if (current) {
          setAnswered((was) => ({ ...was, pricing: mainRead }));
        }
      });
    return () => {
      current = false;
    };
  }, [client, period, mainRead, failed]);

  /**
   * Saves an item's margin, takes it into the figures, and reads the pricing again quietly.
   *
   * A refused password closes the page as any read's does; any other refusal is the field's to
   * say, so it is passed on.
   *
   * @param id The item's id.
   * @param percent The margin.
   * @throws AdminError Where the control plane refused it or did not answer.
   */
  const saveMargin = useCallback(
    async (id: string, percent: number): Promise<void> => {
      const saved = await client.setMargin(id, percent).catch((error: unknown) => {
        if (error instanceof AdminError && (error.status === 401 || error.status === 429)) {
          failed(error);
        }
        throw error;
      });
      setPricing((was) =>
        was === null
          ? was
          : { ...was, items: was.items.map((item) => (item.id === saved.id ? { ...item, percent: saved.percent } : item)) },
      );
      const readFor = latestRead.current;
      client.pricing(period).then(
        (read) => {
          if (latestRead.current === readFor) {
            setPricing(read);
          }
        },
        () => {
          // The saved margin is already shown; the next read of the period brings the rest
        },
      );
    },
    [client, period, failed],
  );

  /**
   * Passes on a refusal of the dialog's request, closing the page first where it was the password's.
   *
   * @param error What the request rejected with.
   * @throws The same error, for the dialog to say.
   */
  const refusedGrant = useCallback(
    (error: unknown): never => {
      if (error instanceof AdminError && (error.status === 401 || error.status === 429)) {
        failed(error);
      }
      throw error;
    },
    [failed],
  );

  /**
   * Grants an account credits by hand and takes its balance after it into the users table.
   *
   * @param user The account's id.
   * @param credits The credits.
   * @param reference The attempt's reference.
   * @returns The grant, as the control plane recorded it.
   * @throws AdminError Where the control plane refused it or did not answer.
   */
  const grantCredits = useCallback(
    async (user: string, credits: number, reference: string): Promise<GrantMade> => {
      const made = await client.grantCredits(user, credits, reference).catch(refusedGrant);
      setUsers((was) => was?.map((row) => (row.id === user ? { ...row, credits: made.balance } : row)) ?? was);
      return made;
    },
    [client, refusedGrant],
  );

  /**
   * Reads an account's grants for the dialog.
   *
   * @param user The account's id.
   * @returns Its grants, newest first.
   * @throws AdminError Where the control plane refused it or did not answer.
   */
  const readGrants = useCallback(
    (user: string): Promise<CreditGrant[]> => client.grants(user).catch(refusedGrant),
    [client, refusedGrant],
  );

  useEffect(() => {
    let current = true;
    client
      .turns(period, filter?.id ?? null)
      .then((read) => {
        if (current) {
          setTurns(read);
        }
      })
      .catch((error: unknown) => {
        if (current) {
          failed(error);
        }
      })
      .finally(() => {
        if (current) {
          setAnswered((was) => ({ ...was, turns: turnsRead }));
        }
      });
    return () => {
      current = false;
    };
  }, [client, period, filter, turnsRead, failed]);

  /**
   * Reads the figures of another period, or the same one again.
   *
   * @param days The period.
   */
  const read = (days: Period): void => {
    setProblem(null);
    if (days === period) {
      setRefreshed((count) => count + 1);
    } else {
      setPeriod(days);
    }
  };

  /**
   * Shows one user's turns.
   *
   * @param person The user.
   */
  const showTurns = (person: Person): void => {
    setFilter({ id: person.id, email: person.email, name: person.name });
    setQuery('');
    setTab('turns');
    tabs.current.turns?.focus();
  };

  /**
   * Moves between tabs with the arrow keys, as a tab list does.
   *
   * @param event The key pressed on a tab.
   */
  const stepTabs = (event: KeyboardEvent<HTMLButtonElement>): void => {
    const offset = event.key === 'ArrowRight' ? 1 : event.key === 'ArrowLeft' ? -1 : 0;
    if (offset === 0) {
      return;
    }
    event.preventDefault();
    const next = TABS[(TABS.indexOf(tab) + offset + TABS.length) % TABS.length] ?? 'users';
    setTab(next);
    tabs.current[next]?.focus();
  };

  const first = overview.daily[0];
  const last = overview.daily.at(-1);
  const searched = query.trim().toLowerCase();
  const phrase = PERIOD_NAMES[period].phrase;
  const shownUsers = (users ?? []).filter((row) => matches(row, searched));
  const shownTurns = (turns?.turns ?? []).filter((row) => matches(row.user, searched));
  const shownSessions = (sessions ?? []).filter((row) => matches(row.user, searched));
  const counts: Record<Tab, number | null> = {
    users: users?.length ?? null,
    turns: turns?.total ?? null,
    sessions: sessions?.length ?? null,
  };
  const emptyFor = (what: string, none: string): string =>
    searched === '' ? none : `No ${what} match “${query.trim()}”.`;

  return (
    <div className="admin-page">
      <header className="admin-header">
        <div className="admin-shell admin-header-row">
          <div className="flex min-w-0 items-center gap-3">
            <BrandMark className="h-5 shrink-0 text-fg" />
            <h1 className="truncate text-base font-semibold">{brand} admin</h1>
            {demo && <span className="pill">Demo data</span>}
          </div>
          <div className="segmented admin-views max-md:order-last max-md:w-full" role="group" aria-label="View">
            {VIEWS.map((name) => (
              <button
                key={name}
                type="button"
                className="segment max-md:flex-1 max-md:justify-center"
                aria-pressed={name === view}
                onClick={() => {
                  show(name);
                }}
              >
                {VIEW_NAMES[name]}
              </button>
            ))}
          </div>
          <div
            className="segmented max-md:order-last max-md:w-full"
            role="group"
            aria-label="Period"
            hidden={view !== 'figures'}
          >
            {PERIODS.map((days) => (
              <button
                key={days}
                type="button"
                className="segment max-md:flex-1 max-md:justify-center"
                aria-pressed={days === period}
                onClick={() => {
                  if (days !== period) {
                    read(days);
                  }
                }}
              >
                {PERIOD_NAMES[days].short}
              </button>
            ))}
          </div>
          <div className="flex items-center gap-2">
            <button
              type="button"
              className="btn btn-ghost btn-sm"
              hidden={view !== 'figures'}
              onClick={() => {
                read(period);
              }}
              disabled={loading}
            >
              <RefreshCw className={cx('size-4', loading && 'animate-spin')} aria-hidden="true" />
              <span className="max-sm:sr-only">Refresh</span>
            </button>
            <button type="button" className="btn btn-quiet btn-sm" onClick={onLock}>
              <Lock className="size-4" aria-hidden="true" />
              <span className="max-sm:sr-only">Lock</span>
            </button>
          </div>
        </div>
      </header>

      {seen.includes('video') && (
        <main className="admin-shell admin-main" hidden={view !== 'video'}>
          <ApproachesSection client={client} onPasswordRefused={failed} />
        </main>
      )}
      {seen.includes('agent') && (
        <main className="admin-shell admin-main" hidden={view !== 'agent'}>
          <AgentSection client={client} onPasswordRefused={failed} />
        </main>
      )}
      <main
        className="admin-shell admin-main"
        aria-busy={loading}
        data-loading={loading}
        hidden={view !== 'figures'}
      >
        <p className="admin-period-line">
          {first === undefined || last === undefined
            ? ''
            : first === last
              ? `${dayText(first.day)} (UTC) · `
              : `${dayText(first.day)} to ${dayText(last.day)} (UTC) · `}
          read {shortDateTime(overview.generated_at)}
        </p>
        {problem !== null && (
          <p className="admin-problem" role="alert">
            {problem}
          </p>
        )}

        <Outages overview={overview} />
        <OverviewTiles overview={overview} phrase={phrase} />
        <FirstMinutes client={client} period={period} readKey={mainRead} onPasswordRefused={failed} />
        <DailyCharts
          days={overview.daily}
          turns={overview.turns.total}
          spend={overview.spend.model_usd + overview.spend.generation_usd}
        />
        <OverviewBreakdowns overview={overview} phrase={phrase} />
        <PricingSection pricing={pricing} phrase={phrase} onSaveMargin={saveMargin} />
        <AgentModelsSection client={client} readKey={mainRead} onPasswordRefused={failed} />
        <OffersSection client={client} period={period} phrase={phrase} readKey={mainRead} onPasswordRefused={failed} />

        <section className="admin-card admin-tables" aria-label="Tables">
          <div className="admin-toolbar">
            <div className="segmented" role="tablist" aria-label="Tables">
              {TABS.map((name) => (
                <button
                  key={name}
                  ref={(element) => {
                    tabs.current[name] = element;
                  }}
                  id={`tab-${name}`}
                  type="button"
                  role="tab"
                  className={cx('segment', tab === name && 'bg-white/10 text-fg')}
                  aria-selected={tab === name}
                  aria-controls={`panel-${name}`}
                  tabIndex={tab === name ? 0 : -1}
                  onClick={() => {
                    setTab(name);
                  }}
                  onKeyDown={stepTabs}
                >
                  {TAB_NAMES[name]}
                  {counts[name] !== null && <span className="admin-tab-count">{counts[name]}</span>}
                </button>
              ))}
            </div>
            <label className="admin-search">
              <Search className="size-4 text-muted" aria-hidden="true" />
              <span className="sr-only">Search by email or name</span>
              <input
                type="search"
                className="field"
                placeholder="Search by email"
                value={query}
                onChange={(event) => {
                  setQuery(event.target.value);
                }}
              />
            </label>
          </div>

          {tab === 'turns' && filter !== null && (
            <p className="admin-filter">
              Turns of <strong>{personName(filter)}</strong>
              {filter.name !== '' && <span className="text-muted"> ({filter.email})</span>}
              <button
                type="button"
                className="btn btn-quiet btn-sm"
                onClick={() => {
                  setFilter(null);
                }}
              >
                <X className="size-4" aria-hidden="true" />
                Show everyone
              </button>
            </p>
          )}

          <div id={`panel-${tab}`} role="tabpanel" aria-labelledby={`tab-${tab}`} className="admin-panel">
            {tab === 'users' &&
              (users === null ? (
                <p className="admin-empty">Reading the users…</p>
              ) : (
                <>
                  {testers === null ? null : <TestersTally testers={testers} />}
                  {sources === null ? null : <SourcesTally sources={sources} />}
                  <UsersTable
                    rows={shownUsers}
                    onShowTurns={showTurns}
                    onGrant={(row) => {
                      setGranting(row.id);
                    }}
                    empty={emptyFor('users', 'No users yet.')}
                  />
                </>
              ))}
            {tab === 'turns' &&
              (turns === null ? (
                <p className="admin-empty">Reading the turns…</p>
              ) : (
                <>
                  {turns.total > turns.turns.length && (
                    <p className="admin-note">
                      Showing the newest {turns.turns.length.toLocaleString('en-US')} of{' '}
                      {turns.total.toLocaleString('en-US')} turns {phrase}.
                    </p>
                  )}
                  <TurnsTable
                    rows={shownTurns}
                    empty={emptyFor(
                      'turns',
                      filter === null ? `No turns ${phrase}.` : `${personName(filter)} began no turns ${phrase}.`,
                    )}
                  />
                </>
              ))}
            {tab === 'sessions' &&
              (sessions === null ? (
                <p className="admin-empty">Reading the engine sessions…</p>
              ) : (
                <SessionsTable rows={shownSessions} empty={emptyFor('engine sessions', `No engine sessions ${phrase}.`)} />
              ))}
          </div>
        </section>
      </main>
      <GrantDialog
        account={users?.find((row) => row.id === granting) ?? null}
        onClose={() => {
          setGranting(null);
        }}
        onGrant={grantCredits}
        onReadGrants={readGrants}
      />
    </div>
  );
}
