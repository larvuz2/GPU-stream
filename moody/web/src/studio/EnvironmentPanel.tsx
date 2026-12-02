/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * The Environment panel: the project's engines, and its repositories. What the agent itself
 * works with (its connectors, and the tools it may run without asking) follows them, from
 * `EnvironmentAgent.tsx`. Every part is a quiet row: a small mark and a name, a right-aligned value
 * at most, and the row's actions where the pointer or the keyboard is (`.env-line` in `studio.css`).
 *
 * Engines are catalog apps running as sessions of the project. Each row is a light and the app's
 * name; pressing it puts the engine on the screen, and its stop sits at the right. One that is not
 * up yet reads as work under way, which is lavender here as everywhere: its light and its value,
 * which counts the time since it was asked for ("Waiting", then "Starting"), so nobody mistakes a
 * machine being built for one that is ready, whose light is lime and whose value is its clock.
 *
 * With no engine the section is one row, "Add engine"; with engines, the same plus sits beside the
 * section's title. Either opens a menu of the apps the project can start, the discipline's first and
 * the rest behind "Other apps", less the engines the person's settings set aside (`appsSetAside`: of
 * two engines Settings chooses between, the one not chosen). Choosing an app starts it at once where
 * it starts best: in this tab for an app with a build for the browser, which costs nothing, else on
 * the first open tier with a GPU. An app that runs on more than one kind of machine unfolds the
 * others under it, each a choice of its own, and a tier the control plane does not list as open is
 * not offered. Where starting on a machine needs something first, the app's row says so and leads
 * there: "Add credits" opens Billing, and "At your limit" says the account runs all the machines it
 * may. Unreal Engine, whose editor runs on the person's Epic account, starts at once whatever that
 * account, as its desktop; where the editor does not come with it yet, the menu offers "Connect
 * Epic" under it, whose title holds the catalog's steps that link a GitHub account to Epic.
 *
 * A running Unreal engine's row unfolds the Unreal projects in its workspace, each with what it is
 * and an "Open in Unreal" button that asks the agent to open it, the way the person would in a
 * message. An engine of a project linked to a repository clones it as it starts; its row's value
 * says so ("Cloning") and the unfolded list says how far until the machine reports it done, then
 * lists what it found; a clone that failed says why, with the Desktop view a click away to clone by
 * hand. Before there is a project, the list says how one gets there. It is read when it unfolds,
 * when the clone finishes, whenever the agent starts or ends a turn (it may have cloned or made one),
 * and when the person asks to look again, never on a timer: reading the machine counts as use of
 * it, and a page left open must not keep an engine from shutting down once it is idle.
 *
 * The repositories are a few plain rows, each a mark and a name, as a coding tool's file tree is:
 * the linked repository under GitHub's mark, and under it the branch the agent works on, under a
 * branch mark (`agent_branch`, named from the project's id, so it shows before the agent first
 * saves). With none linked the section is one row, "Link a repository", which opens the picker. A
 * row says more in its title, and pressing it shows what it can do as a line of icons: the
 * repository's open, change, and unlink, with the account's add repositories, reconnect, and
 * disconnect; the branch's copy, open, and its pull requests. GitHub is the person's own account,
 * connected once through the control plane's GitHub App; a repository the picker lacks is one the
 * app is not installed on, and "Don't see your repository?" opens the app's installation page, where
 * the person installs it, or asks their organization's owners to. The app makes no repositories, so
 * a new one is made on GitHub's own page and then linked. The section says plainly when this server
 * has no GitHub configured, or no studio routes yet, instead of failing.
 * @module
 */
import { useEffect, useId, useMemo, useRef, useState, type MouseEvent, type ReactNode, type SubmitEvent } from 'react';
import {
  ArrowLeftRight,
  Box,
  Check,
  ChevronDown,
  CircleStop,
  Copy,
  ExternalLink,
  FolderGit2,
  GitBranch,
  GitPullRequest,
  LogOut,
  Monitor,
  Plus,
  RefreshCw,
  Unlink,
} from 'lucide-react';
import {
  BROWSER_TIER,
  BROWSER_TIER_NAME,
  DESKTOP_STREAM,
  inBrowser,
  isActive,
  isMissing,
  type GitHubRepo,
  type Health,
  type Me,
  type Project,
  type EngineClone,
  type RepoLink,
  type Session,
  type UnrealProject,
} from '../lib/api';
import {
  catalog,
  findApp,
  findDiscipline,
  findTier,
  gpuLabel,
  tierFits,
  isOwnLicense,
  minutesFor,
  type CatalogApp,
} from '../lib/catalog';
import { cx } from '../lib/cx';
import { clock, minutesText, sizeText, timestamp } from '../lib/format';
import { FoldSection } from './FoldSection';
import { useNow } from './hooks';
import type { LocalEngine } from './useBrowserEngine';
import { GitHubMark, Menu } from './Menu';
import { describeEndReason, describeError } from './messages';
import { ErrorNotice, Notice } from './Notice';
import { RepoList } from './RepoList';
import { appsSetAside, canStart, GPU_STARTING, GPU_STARTING_TIME, startingOnGpu } from './present';
import type { Epic, GitHub } from './useAccount';

/** Props of {@link EngineSection}. */
interface EngineSectionProps {
  /** The open project. */
  project: Project;
  /** Its engines. */
  engines: Session[];
  /** Whether the engines could be read, and how far that has come. */
  enginesStatus: string;
  /** The engine on screen, or `null`. */
  screenId: string | null;
  /** What the control plane can do. */
  health: Health | null;
  /** The signed-in account. */
  me: Me | null;
  /** The Epic connection, through which Unreal Engine's editor, on the person's own license, is pulled. */
  epic: Epic;
  /** The outcome of a return from connecting Epic, shown once. */
  epicReturned: EpicReturn;
  /** Starts an engine. */
  onStart: (app: string, tier: string) => Promise<void>;
  /** Stops an engine. */
  onStop: (id: string) => Promise<void>;
  /** Puts an engine on screen. */
  onShow: (id: string) => void;
  /** Puts one picture of an engine on screen, such as an Unreal engine's Desktop. */
  onShowPicture: (id: string, stream: string) => void;
  /** Opens Settings on Billing, where credits are bought. */
  onAddCredits: () => void;
  /** Lists the Unreal projects in a running Unreal engine's workspace. */
  unrealProjects: (engineId: string) => Promise<UnrealProject[]>;
  /** Whether the agent is working on a turn, when nothing more can be asked of it. */
  agentRunning: boolean;
  /** Whether the agent can be asked at all on this server. */
  canAsk: boolean;
  /** Asks the agent, as the person's message. */
  onAsk: (text: string) => Promise<void>;
  /** The engines that run in this browser and are open in another of its tabs. */
  elsewhere: readonly LocalEngine[];
  /** Takes such an engine over from the tab that has it. */
  onTakeOver: (local: LocalEngine) => void;
}

/**
 * Renders the project's engines as rows, and the menu that starts one.
 *
 * @param props The component's props.
 * @returns The engines.
 */
export function EngineSection({
  project,
  engines,
  enginesStatus,
  screenId,
  health,
  me,
  epic,
  epicReturned,
  onStart,
  onStop,
  onShow,
  onShowPicture,
  onAddCredits,
  unrealProjects,
  agentRunning,
  canAsk,
  onAsk,
  elsewhere,
  onTakeOver,
}: EngineSectionProps) {
  // The app asked for while the control plane answers, and what starting came to where it failed
  const [pending, setPending] = useState<string | null>(null);
  const [error, setError] = useState<unknown>(null);
  // The plus beside the title, which takes the focus from the "Add engine" row once rows replace it
  const plus = useRef<HTMLSpanElement>(null);
  const fromRow = useRef(false);
  // Whether a start is under way, held apart from what is drawn so two quick choices cannot both pass
  const starting = useRef(false);
  const active = engines.filter(isActive);
  const ended = engines
    .filter((engine) => !isActive(engine))
    .sort((a, b) => Date.parse(b.ended_at ?? b.created_at) - Date.parse(a.ended_at ?? a.created_at))
    .slice(0, 3);
  const canAdd = enginesStatus !== 'missing';
  const rows = active.length > 0 || pending !== null || elsewhere.length > 0;
  useEffect(() => {
    if (rows && fromRow.current) {
      fromRow.current = false;
      plus.current?.querySelector('button')?.focus();
    }
  }, [rows]);

  /**
   * Starts an app, showing it as asked for until the control plane has answered. One start at a
   * time: a second choice made before the answer would start, and bill, a second machine.
   *
   * @param app The app.
   * @param where The tier it starts on, or {@link BROWSER_TIER}.
   */
  async function start(app: CatalogApp, where: string): Promise<void> {
    if (starting.current) {
      return;
    }
    starting.current = true;
    fromRow.current = !rows;
    setPending(app.name);
    setError(null);
    try {
      await onStart(app.id, where);
    } catch (failure) {
      setError(failure);
    } finally {
      starting.current = false;
      setPending(null);
    }
  }

  /**
   * Runs an action of the Epic connection, keeping what it failed with.
   *
   * @param action The action.
   */
  function withEpic(action: () => Promise<void> | void): void {
    setError(null);
    Promise.resolve(action()).catch((failure: unknown) => {
      setError(failure);
    });
  }

  /**
   * Renders the menu that starts an engine.
   *
   * @param row Whether it is the section's only row rather than the plus beside its title.
   * @returns The menu.
   */
  const addMenu = (row: boolean) => (
    <Menu
      label="Add engine"
      trigger={
        row ? (
          <>
            <Plus aria-hidden="true" />
            <span className="min-w-0 flex-1 truncate">Add engine</span>
          </>
        ) : (
          <Plus aria-hidden="true" />
        )
      }
      triggerClassName={row ? 'env-main w-full text-muted' : 'icon-btn icon-btn-sm'}
      placement={row ? 'below-start' : 'below-end'}
      menuClassName="thin-scroll max-h-[24rem] w-64 overflow-y-auto"
      items={
        <AddEngineItems
          project={project}
          health={health}
          me={me}
          epic={epic}
          machines={active.filter((engine) => !inBrowser(engine)).length}
          onPick={(app, where) => {
            void start(app, where);
          }}
          onAddCredits={onAddCredits}
          onEpic={withEpic}
        />
      }
    />
  );

  return (
    <FoldSection
      id="environment.engines"
      label="Engines"
      summary={active.length === 0 ? undefined : `${active.length} running`}
      action={canAdd && rows ? <span ref={plus}>{addMenu(false)}</span> : undefined}
    >
      <EpicReturnNotice returned={epicReturned} epic={epic} />
      {enginesStatus === 'missing' ? (
        <p className="env-note">Engines per project arrive with the studio&rsquo;s backend.</p>
      ) : enginesStatus === 'failed' ? (
        <p className="env-note text-bad">Could not read the engines. They are read again shortly.</p>
      ) : null}
      {rows ? (
        <ul aria-label="Engines">
          {active.map((engine) => (
            <EngineRow
              key={engine.id}
              engine={engine}
              onScreen={engine.id === screenId}
              onShow={onShow}
              onStop={onStop}
              detail={
                engine.app === 'unreal' && engine.status === 'running' ? (
                  <UnrealProjects
                    engine={engine}
                    repo={project.github_repo}
                    load={unrealProjects}
                    agentRunning={agentRunning}
                    canAsk={canAsk}
                    onAsk={onAsk}
                    onShowDesktop={() => {
                      onShowPicture(engine.id, DESKTOP_STREAM);
                    }}
                  />
                ) : null
              }
            />
          ))}
          {pending === null ? null : (
            <li className="env-line" aria-busy="true">
              <span className="env-main">
                <span className="env-mark">
                  <span className="spinner size-3" aria-hidden="true" />
                </span>
                <span className="min-w-0 flex-1 truncate">{pending}</span>
              </span>
            </li>
          )}
          {elsewhere.map((one) => (
            <li key={one.engine.id} className="env-line">
              <span className="env-main" title={`${one.engine.app.name} is open in another tab of this browser.`}>
                <span className="env-mark">
                  <span className="dot dot-idle" aria-hidden="true" />
                </span>
                <span className="min-w-0 flex-1 truncate">{one.engine.app.name}</span>
              </span>
              <span className="env-end">
                <span className="env-value">In another tab</span>
                <span className="env-actions">
                  <button
                    type="button"
                    className="btn btn-quiet btn-sm h-7 px-2 text-xs"
                    onClick={() => {
                      onTakeOver(one);
                    }}
                  >
                    Use it here
                  </button>
                </span>
              </span>
            </li>
          ))}
        </ul>
      ) : canAdd && enginesStatus !== 'failed' ? (
        addMenu(true)
      ) : null}
      {error === null ? null : (
        <div className="mt-2">
          <ErrorNotice error={error} onAddCredits={onAddCredits} />
        </div>
      )}
      {ended.length === 0 ? null : (
        <details className="mt-1 text-xs text-faint">
          <summary className="w-fit rounded px-2 py-1">Earlier engines</summary>
          <ul className="grid grid-cols-1 gap-1.5 px-2 pt-1 pb-1">
            {ended.map((engine) => (
              <li key={engine.id} className="flex items-center gap-2">
                <span className={cx('dot', engine.status === 'failed' ? 'dot-bad' : 'dot-idle')} aria-hidden="true" />
                <span className="text-muted">{findApp(engine.app)?.name ?? engine.app}</span>
                <span className="truncate">
                  {describeEndReason(engine.end_reason) ?? (engine.status === 'failed' ? 'Failed' : 'Ended')}
                </span>
              </li>
            ))}
          </ul>
        </details>
      )}
    </FoldSection>
  );
}

/** A place an app can start: this tab, or a tier of machine. */
interface Place {
  /** The tier's identifier, or {@link BROWSER_TIER}. */
  id: string;
  /** What the place is called. */
  name: string;
  /** What it is, in a few words, as the right of its row says. */
  short: string;
  /** What it is and costs, as its row's title says. */
  note: string;
}

/** Props of {@link AddEngineItems}. */
interface AddEngineItemsProps {
  /** The open project. */
  project: Project;
  /** What the control plane can do. */
  health: Health | null;
  /** The signed-in account. */
  me: Me | null;
  /** The Epic connection, through which an app on the person's own license is linked. */
  epic: Epic;
  /** How many of the project's engines run on machines, which an account's cap counts. */
  machines: number;
  /** Starts an app on a place. */
  onPick: (app: CatalogApp, where: string) => void;
  /** Opens Settings on Billing, where credits are bought. */
  onAddCredits: () => void;
  /** Runs an action of the Epic connection. */
  onEpic: (action: () => Promise<void> | void) => void;
}

/**
 * Renders the content of the menu that starts an engine: an item per app, which starts it where it
 * starts best, with the app's other places and what it needs first under it.
 *
 * The items that only unfold more of the menu ("Other apps", an app's other machines) stop their
 * press short of the menu, which closes on any other item chosen.
 *
 * @param props The component's props.
 * @returns The items.
 */
function AddEngineItems({ project, health, me, epic, machines, onPick, onAddCredits, onEpic }: AddEngineItemsProps) {
  const discipline = findDiscipline(project.discipline);
  const settings = me?.settings;
  const [first, rest] = useMemo(() => {
    const aside = appsSetAside(settings);
    const offered = (app: CatalogApp): boolean => canStart(app) && !aside.has(app.id);
    const own = (discipline?.engines ?? []).map(findApp).filter((app) => app !== undefined).filter(offered);
    return [own, catalog.apps.filter((app) => offered(app) && !own.includes(app))];
  }, [discipline, settings]);
  const [unfolded, setUnfolded] = useState<string | null>(null);
  const [others, setOthers] = useState(first.length === 0);
  const openTiers = health?.tiers ?? null;
  const broke = me !== null && me.credits <= 0;
  const capped = me !== null && me.max_sessions !== null && machines >= me.max_sessions;

  /**
   * The places an app can start, the one it starts on by default first.
   *
   * @param app The app.
   * @returns Its places, or none where nothing it can run on is open.
   */
  function placesFor(app: CatalogApp): Place[] {
    const tiers = catalog.tiers.filter(
      (tier) => (openTiers === null || openTiers.includes(tier.id)) && tierFits(tier, app),
    );
    const machinesOf = tiers.map((tier): Place => {
      const minutes = me === null ? null : minutesFor(me.credits, tier);
      return {
        id: tier.id,
        name: tier.name,
        short: tier.gpu ?? 'No GPU',
        note: `${gpuLabel(tier)} · ${tier.credits_per_minute} credits a minute${minutes === null ? '' : ` · about ${minutesText(minutes)} on your credits`}`,
      };
    });
    const browser: Place[] =
      app.browser === undefined
        ? []
        : [{ id: BROWSER_TIER, name: BROWSER_TIER_NAME, short: 'Free', note: 'Runs in this tab on your own computer. No credits.' }];
    const best = browser[0] ?? machinesOf.find((place) => findTier(place.id)?.gpu !== null) ?? machinesOf[0];
    return best === undefined ? [] : [best, ...[...browser, ...machinesOf].filter((place) => place !== best)];
  }

  /**
   * Renders the item that starts an app on a place, or that leads to what starting there needs.
   *
   * @param app The app.
   * @param place The place.
   * @param main Whether it is the app's own item, which names the app, rather than one of its other places.
   * @returns The item.
   */
  function placeItem(app: CatalogApp, place: Place, main: boolean): ReactNode {
    const machine = place.id !== BROWSER_TIER;
    const need = !machine ? null : capped ? 'At your limit' : broke ? 'Add credits' : null;
    return (
      <button
        key={place.id}
        type="button"
        role="menuitem"
        className={cx('menu-item', main ? 'w-auto min-w-0 flex-1' : 'py-1.5 pl-8 text-[0.8125rem] text-muted')}
        disabled={need === 'At your limit'}
        title={
          need === 'At your limit'
            ? `Your account runs as many machines as it may (${String(me?.max_sessions)}). Stop one to start another.`
            : need === 'Add credits'
              ? 'A machine runs on credits, and there are none left.'
              : `${app.name} on ${place.name}: ${place.note}`
        }
        onClick={() => {
          if (need === 'Add credits') {
            onAddCredits();
          } else {
            onPick(app, place.id);
          }
        }}
      >
        <span className="min-w-0 flex-1 truncate">{main ? app.name : place.name}</span>
        <span className="flex-none text-xs text-faint">{need ?? (main ? place.name : place.short)}</span>
      </button>
    );
  }

  /**
   * Renders an app's item, the toggle that unfolds its other places, and, once unfolded, those.
   *
   * @param app The app.
   * @returns The items.
   */
  function appItems(app: CatalogApp): ReactNode {
    const [best, ...more] = placesFor(app);
    const open = unfolded === app.id;
    if (best === undefined) {
      return (
        <button key={app.id} type="button" role="menuitem" className="menu-item" disabled title="No machine it runs on is open now.">
          <span className="min-w-0 flex-1 truncate">{app.name}</span>
          <span className="flex-none text-xs text-faint">Off</span>
        </button>
      );
    }
    return (
      <div key={app.id} role="none">
        <div role="none" className="flex items-center">
          {placeItem(app, best, true)}
          {more.length === 0 ? null : (
            <button
              type="button"
              role="menuitem"
              className="icon-btn icon-btn-sm"
              aria-label={`${app.name}: other machines`}
              title="Other machines"
              aria-expanded={open}
              onClick={(event: MouseEvent) => {
                event.stopPropagation();
                setUnfolded(open ? null : app.id);
              }}
            >
              <ChevronDown className={cx('transition-transform', !open && '-rotate-90')} aria-hidden="true" />
            </button>
          )}
        </div>
        {open ? more.map((place) => placeItem(app, place, false)) : null}
        {isOwnLicense(app) ? <EpicItems app={app} epic={epic} health={health} onEpic={onEpic} /> : null}
      </div>
    );
  }

  return (
    <>
      {first.map(appItems)}
      {first.length === 0 ? null : (
        <>
          <div role="separator" className="mx-2 my-1 h-px bg-line" />
          <button
            type="button"
            role="menuitem"
            className="menu-item text-muted"
            aria-expanded={others}
            onClick={(event: MouseEvent) => {
              event.stopPropagation();
              setOthers(!others);
            }}
          >
            <span className="min-w-0 flex-1">Other apps</span>
            <ChevronDown className={cx('transition-transform', !others && '-rotate-90')} aria-hidden="true" />
          </button>
        </>
      )}
      {others ? rest.map(appItems) : null}
    </>
  );
}

/** Props of {@link EpicItems}. */
interface EpicItemsProps {
  /** The app with a part on the person's own license: Unreal Engine, whose editor is. */
  app: CatalogApp;
  /** The Epic connection, which the editor is pulled with. */
  epic: Epic;
  /** What the control plane can do. */
  health: Health | null;
  /** Runs an action of the Epic connection. */
  onEpic: (action: () => Promise<void> | void) => void;
}

/**
 * Renders, under Unreal Engine in the menu, what brings the person's own editor with it, where it
 * does not come yet: "Connect Epic", which connects the GitHub account linked to Epic, and once
 * connected "Check Epic again", which asks Epic's registry anew after linking on Epic's site.
 *
 * The engine starts as its desktop either way, so neither stands in the way of starting it.
 *
 * @param props The component's props.
 * @returns The items, or nothing where the editor comes already or Epic is not configured here.
 */
function EpicItems({ app, epic, health, onEpic }: EpicItemsProps) {
  const status = epic.status;
  if (health?.epic === false || status === null || !status.configured || status.linked === true) {
    return null;
  }
  // The last of the catalog's steps is connecting here, which the item does
  const steps = (app.license?.steps ?? []).slice(0, -1).join(' ');
  const why = `${app.name} starts with a desktop either way: the GitHub client, Git LFS, Firefox, and Blender. Your own Unreal Editor comes on your Epic account, through the GitHub account linked to it. ${steps}`;
  const item = 'menu-item py-1.5 pl-8 text-[0.8125rem] text-muted';
  return (
    <>
      {status.connected && status.linked === null ? null : (
        <button
          type="button"
          role="menuitem"
          className={item}
          title={why}
          onClick={() => {
            onEpic(epic.connect);
          }}
        >
          <GitHubMark className="size-3.5" />
          <span className="min-w-0 flex-1 truncate">{status.connected ? 'Connect Epic again' : 'Connect Epic'}</span>
          {status.connected ? null : <span className="flex-none text-xs text-faint">Your editor</span>}
        </button>
      )}
      {status.connected ? (
        <button
          type="button"
          role="menuitem"
          className={item}
          title={status.linked === null ? `Moody could not check your Epic link: ${status.detail ?? 'no answer'}` : why}
          onClick={() => {
            onEpic(epic.refresh);
          }}
        >
          <RefreshCw aria-hidden="true" />
          <span className="min-w-0 flex-1 truncate">Check Epic again</span>
        </button>
      ) : null}
    </>
  );
}

/** Props of {@link EngineRow}. */
interface EngineRowProps {
  /** The engine. */
  engine: Session;
  /** Whether it is on screen. */
  onScreen: boolean;
  /** Puts it on screen. */
  onShow: (id: string) => void;
  /** Stops it. */
  onStop: (id: string) => Promise<void>;
  /** What unfolds from the row, such as a running Unreal engine's projects, or `null`. */
  detail: ReactNode;
}

/**
 * Renders one active engine as a row: its light and name, which put it on screen, its state or its
 * clock at the right, and there, where the pointer or the keyboard is, its stop and the toggle of
 * what unfolds from it.
 *
 * @param props The component's props.
 * @returns The list item.
 */
function EngineRow({ engine, onScreen, onShow, onStop, detail }: EngineRowProps) {
  const running = engine.status === 'running';
  const now = useNow(true);
  const [confirming, setConfirming] = useState(false);
  const [unfolded, setUnfolded] = useState(false);
  // The confirmation takes the focus from the stop it stands in for, and "Keep" gives it back
  const keepButton = useRef<HTMLButtonElement>(null);
  const stopButton = useRef<HTMLButtonElement>(null);
  const kept = useRef(false);
  useEffect(() => {
    if (confirming) {
      keepButton.current?.focus();
    } else if (kept.current) {
      kept.current = false;
      stopButton.current?.focus();
    }
  }, [confirming]);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<unknown>(null);
  const detailId = useId();
  const name = findApp(engine.app)?.name ?? engine.app;
  const tier = findTier(engine.tier);
  const started = timestamp(engine.started_at);
  const asked = timestamp(engine.created_at);
  const waited = asked === null ? '' : ` ${clock(now - asked)}`;
  const cloning = engine.clone?.state === 'cloning';

  /** Stops the engine. */
  async function stop(): Promise<void> {
    setBusy(true);
    setError(null);
    try {
      await onStop(engine.id);
    } catch (failure) {
      setError(failure);
    } finally {
      setBusy(false);
      setConfirming(false);
    }
  }

  const value =
    engine.status === 'queued'
      ? `Waiting${engine.queue_position === null ? '' : ` #${engine.queue_position}`}${waited}`
      : engine.status === 'starting'
        ? `Starting${waited}`
        : cloning
          ? 'Cloning'
          : started === null
            ? 'Running'
            : clock(now - started);
  const where = inBrowser(engine) ? BROWSER_TIER_NAME : (tier?.name ?? null);
  const why = running
    ? null
    : inBrowser(engine)
      ? 'Its program is loading into this tab: a few seconds, longer the first time. It costs no credits.'
      : engine.status === 'queued'
        ? 'A machine is being found for it. Nothing is billed until it runs.'
        : startingOnGpu(engine)
          ? `${GPU_STARTING} ${GPU_STARTING_TIME}. Nothing is billed until it runs.`
          : 'Its machine is being built: usually about a minute. Nothing is billed until it runs.';
  return (
    <li aria-busy={!running}>
      <div className="env-line">
        <button
          type="button"
          className="env-main"
          disabled={!running}
          aria-current={onScreen && running ? 'true' : undefined}
          title={[running ? (onScreen ? 'On screen' : 'Show on screen') : why, where].filter(Boolean).join(' · ')}
          onClick={() => {
            onShow(engine.id);
          }}
        >
          <span className="env-mark">
            <span className={cx('dot dot-live', running ? '' : 'dot-busy')} aria-hidden="true" />
          </span>
          <span className="min-w-0 flex-1 truncate">{name}</span>
        </button>
        {confirming ? (
          <span className="flex flex-none items-center gap-1 pr-1">
            <button
              type="button"
              className="btn btn-danger btn-sm h-7 px-2.5 text-xs"
              disabled={busy}
              onClick={() => {
                void stop();
              }}
            >
              {busy ? <span className="spinner size-3" aria-hidden="true" /> : null}
              Stop
            </button>
            <button
              ref={keepButton}
              type="button"
              className="btn btn-quiet btn-sm h-7 px-2 text-xs"
              onClick={() => {
                kept.current = true;
                setConfirming(false);
              }}
            >
              Keep
            </button>
          </span>
        ) : (
          <span className="env-end">
            <span className={cx('env-value flex items-center gap-1.5', !running || cloning ? 'text-lavender' : '')}>
              {onScreen && running ? <Monitor className="size-3.5" aria-label="On screen" /> : null}
              {value}
            </span>
            <span className="env-actions">
              {detail === null ? null : (
                <button
                  type="button"
                  className="icon-btn icon-btn-sm"
                  aria-label={`${name} projects`}
                  title="Unreal projects"
                  aria-expanded={unfolded}
                  aria-controls={unfolded ? detailId : undefined}
                  onClick={() => {
                    setUnfolded(!unfolded);
                  }}
                >
                  <ChevronDown className={cx('transition-transform', !unfolded && '-rotate-90')} aria-hidden="true" />
                </button>
              )}
              <button
                ref={stopButton}
                type="button"
                className="icon-btn icon-btn-sm"
                aria-label={`Stop ${name}`}
                title="Stop"
                onClick={() => {
                  setConfirming(true);
                }}
              >
                <CircleStop aria-hidden="true" />
              </button>
            </span>
          </span>
        )}
      </div>
      {error === null ? null : (
        <div className="mt-1 mb-2">
          <ErrorNotice error={error} />
        </div>
      )}
      {unfolded && detail !== null ? <div id={detailId}>{detail}</div> : null}
    </li>
  );
}

/** Props of {@link UnrealProjects}. */
interface UnrealProjectsProps {
  /** The running Unreal engine. */
  engine: Session;
  /** The repository the project is linked to, which the engine clones as it starts, or `null`. */
  repo: string | null;
  /** Lists the Unreal projects in its workspace. */
  load: (engineId: string) => Promise<UnrealProject[]>;
  /** Whether the agent is working on a turn. */
  agentRunning: boolean;
  /** Whether the agent can be asked at all. */
  canAsk: boolean;
  /** Asks the agent, as the person's message. */
  onAsk: (text: string) => Promise<void>;
  /** Puts the engine's Desktop on screen. */
  onShowDesktop: () => void;
}

/**
 * The name a clone is shown by: the folder it clones into, which is the repository's name.
 *
 * @param clone The clone.
 * @param repo The repository the project is linked to, as `owner/name`, or `null`.
 * @returns The name.
 */
function cloneName(clone: EngineClone, repo: string | null): string {
  return clone.path.split('/').filter(Boolean).pop() ?? repo?.split('/').pop() ?? 'the repository';
}

/**
 * Renders the Unreal projects a running Unreal engine found in its workspace, unfolded under its
 * row, each with a button that asks the agent to open it in the editor, after the clone the engine
 * made as it started while that is still running or where it failed.
 *
 * @param props The component's props.
 * @returns The block, or nothing on a control plane that cannot list them.
 */
function UnrealProjects({ engine, repo, load, agentRunning, canAsk, onAsk, onShowDesktop }: UnrealProjectsProps) {
  const [found, setFound] = useState<UnrealProject[] | null>(null);
  const [failure, setFailure] = useState<unknown>(null);
  const [asked, setAsked] = useState<string | null>(null);
  const [askError, setAskError] = useState<unknown>(null);
  const [reading, setReading] = useState(0);

  useEffect(() => {
    let current = true;
    load(engine.id)
      .then((listed) => {
        if (current) {
          setFound(listed);
          setFailure(null);
        }
      })
      .catch((reason: unknown) => {
        if (current) {
          setFailure(reason);
        }
      });
    return () => {
      current = false;
    };
  }, [engine.id, load, agentRunning, reading, engine.clone?.state]);

  const clone = engine.clone;
  const cloning = clone?.state === 'cloning';

  /**
   * Asks the agent to open a project in the editor.
   *
   * @param project The project.
   */
  async function open(project: UnrealProject): Promise<void> {
    setAsked(project.path);
    setAskError(null);
    try {
      await onAsk(`Open ${project.name} in Unreal (${project.path}).`);
    } catch (reason) {
      setAskError(reason);
    }
  }

  if (isMissing(failure)) {
    return null;
  }
  return (
    <div className="mb-1 ml-[1.1rem] border-l border-line pl-3">
      <div aria-live="polite">
        {clone === undefined || clone.state === 'done' ? null : (
          <div className="py-1.5 text-xs leading-relaxed">
            <p className={cx('flex items-center gap-1.5', cloning ? 'text-muted' : 'text-bad')}>
              {cloning ? (
                <span className="spinner size-3" aria-hidden="true" />
              ) : (
                <FolderGit2 className="size-3.5" aria-hidden="true" />
              )}
              {cloning
                ? `Cloning ${cloneName(clone, repo)}…`
                : `Could not clone ${cloneName(clone, repo)}${clone.detail === '' ? '.' : `: ${clone.detail}`}`}
            </p>
            {cloning && clone.detail !== '' ? <p className="mt-0.5 text-faint">{clone.detail}</p> : null}
            {cloning ? null : (
              <button type="button" className="btn btn-quiet btn-sm mt-1 h-7 px-2 text-xs" onClick={onShowDesktop}>
                <Monitor className="size-3.5" aria-hidden="true" />
                Clone it in the Desktop
              </button>
            )}
          </div>
        )}
        {cloning ? null : found === null ? (
          failure === null ? null : (
            <p className="py-1.5 text-xs text-faint">Could not look for projects: {describeError(failure)}</p>
          )
        ) : found.length === 0 ? (
          <div className="py-1.5 text-xs leading-relaxed text-muted">
            <p>
              No project here yet. Link the project to your game&rsquo;s repository below and start Unreal again to clone
              it, clone it in the Desktop view&rsquo;s GitHub client, or ask the agent for a new one from a template.
            </p>
            <button type="button" className="btn btn-quiet btn-sm mt-1 h-7 px-2 text-xs" onClick={onShowDesktop}>
              <Monitor className="size-3.5" aria-hidden="true" />
              Show Desktop
            </button>
          </div>
        ) : (
          <ul aria-label="Unreal projects">
            {found.map((project) => (
              <UnrealProjectRow
                key={project.path}
                project={project}
                asked={agentRunning && asked === project.path}
                askable={canAsk && !agentRunning}
                busyReason={!canAsk ? 'The agent is not switched on here.' : agentRunning ? 'The agent is busy.' : null}
                onOpen={() => {
                  void open(project);
                }}
              />
            ))}
          </ul>
        )}
      </div>
      <button
        type="button"
        className="flex items-center gap-1.5 rounded py-1 text-xs text-faint hover:text-muted"
        onClick={() => {
          setReading(reading + 1);
        }}
      >
        <RefreshCw className="size-3" aria-hidden="true" />
        Look again
      </button>
      {askError === null ? null : (
        <div className="mt-1">
          <ErrorNotice error={askError} />
        </div>
      )}
    </div>
  );
}

/** Props of {@link UnrealProjectRow}. */
interface UnrealProjectRowProps {
  /** The project. */
  project: UnrealProject;
  /** Whether the agent was just asked to open it. */
  asked: boolean;
  /** Whether the agent can be asked now. */
  askable: boolean;
  /** Why it cannot, when it cannot. */
  busyReason: string | null;
  /** Asks the agent to open it. */
  onOpen: () => void;
}

/**
 * Renders one Unreal project: its name and version, what it is made of under them, what may not
 * come along, and the button that asks the agent to open it.
 *
 * @param props The component's props.
 * @returns The list item.
 */
function UnrealProjectRow({ project, asked, askable, busyReason, onOpen }: UnrealProjectRowProps) {
  const facts = [
    project.cpp_modules.length === 0
      ? 'Blueprints'
      : `C++, ${project.cpp_modules.length} module${project.cpp_modules.length === 1 ? '' : 's'}`,
    `${project.plugins.length} plugin${project.plugins.length === 1 ? '' : 's'}`,
    project.lfs === true ? 'Git LFS' : typeof project.lfs === 'string' ? `Git LFS: ${project.lfs}` : null,
    project.size_bytes === null ? null : sizeText(project.size_bytes),
  ].filter((fact) => fact !== null);
  const opensAsIs = project.version === 'same';
  const refused = project.version === 'newer';
  return (
    <li className="py-1.5" title={project.path}>
      <div className="flex items-center gap-2 text-sm text-soft">
        <Box className="size-3.5 flex-none text-muted" aria-hidden="true" />
        <span className="min-w-0 flex-1 truncate">{project.name}</span>
        <span className={cx('flex-none text-xs', refused ? 'text-bad' : opensAsIs ? 'text-faint' : 'text-warn')}>
          {project.engine_association === '' ? 'No version' : `UE ${project.engine_association}`}
        </span>
      </div>
      <p className="mt-0.5 pl-5.5 text-xs text-faint">{facts.join(' · ')}</p>
      {opensAsIs ? null : <p className="mt-0.5 pl-5.5 text-xs leading-relaxed text-faint">{project.opens}</p>}
      {project.plugins_to_check.length === 0 ? null : (
        <p className="mt-0.5 pl-5.5 text-xs leading-relaxed text-warn">
          May not come along: {project.plugins_to_check.join(', ')}
        </p>
      )}
      <button
        type="button"
        className="btn btn-ghost btn-sm mt-1.5 ml-5.5 h-7 px-2.5 text-xs"
        disabled={!askable || refused}
        title={refused ? project.opens : (busyReason ?? undefined)}
        onClick={onOpen}
      >
        {asked ? <span className="spinner size-3" aria-hidden="true" /> : null}
        {asked ? 'Asked the agent' : 'Open in Unreal'}
      </button>
    </li>
  );
}

/** The outcome of returning from connecting Epic, as its callback reports it. */
export type EpicReturn = 'connected' | 'failed' | null;

/** Props of {@link EpicReturnNotice}. */
interface EpicReturnNoticeProps {
  /** The outcome of a return from connecting Epic. */
  returned: EpicReturn;
  /** The Epic connection, as read since. */
  epic: Epic;
}

/**
 * Renders, once, what connecting Epic came to: the editor coming with Unreal Engine, an account not
 * linked to Epic yet, or a connection that did not go through.
 *
 * @param props The component's props.
 * @returns The notice, or nothing when the page did not come back from connecting Epic.
 */
function EpicReturnNotice({ returned, epic }: EpicReturnNoticeProps) {
  if (returned === null || (returned === 'connected' && epic.status === null)) {
    return null;
  }
  const linked = epic.status?.linked;
  return (
    <div className="mb-2">
      {returned === 'failed' ? (
        <Notice tone="warn">Epic did not connect. Try again, and approve the access GitHub asks for.</Notice>
      ) : linked === true ? (
        <Notice tone="info">Epic is connected: Unreal Engine starts with your own editor from its next start.</Notice>
      ) : (
        <Notice tone="warn">
          Epic is connected, but that GitHub account is not linked to an Epic account yet. Link it on Epic&rsquo;s site,
          then check again under Add engine.
        </Notice>
      )}
    </div>
  );
}

/** The outcome of returning from GitHub, as its callback reports it. */
export type GitHubReturn = 'connected' | 'installed' | 'requested' | 'failed' | null;

/** Props of {@link GitHubSection}. */
interface GitHubSectionProps {
  /** The open project. */
  project: Project;
  /** The GitHub connection. */
  github: GitHub;
  /** What the control plane can do. */
  health: Health | null;
  /** The outcome of a return from GitHub, shown once. */
  returned: GitHubReturn;
  /** Links the project to a repository. */
  onLink: (link: RepoLink) => Promise<void>;
  /** Unlinks it. */
  onUnlink: () => Promise<void>;
}

/**
 * Renders the project's repositories as a list, over GitHub's own block: connecting, the account,
 * and linking a repository where none is.
 *
 * @param props The component's props.
 * @returns The repositories block.
 */
export function GitHubSection({ project, github, health, returned, onLink, onUnlink }: GitHubSectionProps) {
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<unknown>(null);
  // Which row shows its actions, and whether the repository picker is open to change the link
  const [open, setOpen] = useState<'repo' | 'branch' | null>(null);
  const [picking, setPicking] = useState(false);
  const status = github.status;
  const repo = project.github_repo;

  /**
   * Runs an action, showing its progress and what it failed with.
   *
   * @param action The action.
   */
  async function run(action: () => Promise<void>): Promise<void> {
    setBusy(true);
    setError(null);
    try {
      await action();
    } catch (failure) {
      setError(failure);
    } finally {
      setBusy(false);
    }
  }

  /**
   * Shows a row's actions, or hides them where they show.
   *
   * @param row The row.
   */
  function toggle(row: 'repo' | 'branch'): void {
    setOpen((current) => (current === row ? null : row));
    setPicking(false);
  }

  let body;
  if (health?.github === false || status?.configured === false) {
    body = <p className="env-note">GitHub is not configured on this server yet.</p>;
  } else if (github.availability === 'missing' || github.availability === 'offline') {
    body = <p className="env-note">GitHub arrives with the studio&rsquo;s backend.</p>;
  } else if (github.availability === 'loading') {
    body = null;
  } else if (github.availability === 'failed' || status === null) {
    body = <p className="env-note text-bad">Could not read your GitHub connection.</p>;
  } else if (!status.connected) {
    body = (
      <button
        type="button"
        className="env-main w-full"
        disabled={busy}
        onClick={() => {
          void run(() => github.connect());
        }}
      >
        {busy ? <span className="spinner size-3.5" aria-hidden="true" /> : <GitHubMark className="size-4" />}
        <span className="min-w-0 flex-1 truncate">Connect GitHub</span>
      </button>
    );
  } else {
    const account = status.login ?? 'your account';
    const accountActions = (
      <>
        <span className="mx-1 h-4 w-px bg-line" aria-hidden="true" />
        <IconAction label="Add repositories" disabled={busy} onClick={() => void run(() => github.install())}>
          <Plus aria-hidden="true" />
        </IconAction>
        <IconAction label="Reconnect GitHub" disabled={busy} onClick={() => void run(() => github.connect())}>
          <RefreshCw aria-hidden="true" />
        </IconAction>
        <IconAction label="Disconnect GitHub" disabled={busy} onClick={() => void run(github.disconnect)}>
          <LogOut aria-hidden="true" />
        </IconAction>
      </>
    );
    const picker = (
      <div className="mt-2">
        <RepoPicker
          project={project}
          loadRepos={github.repos}
          busy={busy}
          onLink={(link) =>
            run(async () => {
              await onLink(link);
              setPicking(false);
              setOpen(null);
            })
          }
          onInstall={() => run(() => github.install())}
        />
      </div>
    );
    body = (
      <ul aria-label="GitHub">
        <GitRow
          icon={repo === null ? <Plus aria-hidden="true" /> : <GitHubMark className="size-4" />}
          label={repo ?? 'Link a repository'}
          hint={`${repo ?? 'No repository linked'} · GitHub, as ${account}`}
          expanded={open === 'repo'}
          onToggle={() => {
            toggle('repo');
          }}
        >
          {repo === null ? null : (
            <>
              <IconLink label={`Open ${repo} on GitHub`} href={`https://github.com/${repo}`}>
                <ExternalLink aria-hidden="true" />
              </IconLink>
              <IconAction
                label="Change repository"
                pressed={picking}
                disabled={busy}
                onClick={() => {
                  setPicking((now) => !now);
                }}
              >
                <ArrowLeftRight aria-hidden="true" />
              </IconAction>
              <IconAction label={`Unlink ${repo}`} disabled={busy} onClick={() => void run(onUnlink)}>
                <Unlink aria-hidden="true" />
              </IconAction>
            </>
          )}
          {accountActions}
        </GitRow>
        {open === 'repo' && (repo === null || picking) ? <li>{picker}</li> : null}
        {repo === null || project.agent_branch === undefined ? null : (
          <BranchRow
            repo={repo}
            branch={project.agent_branch}
            expanded={open === 'branch'}
            onToggle={() => {
              toggle('branch');
            }}
          />
        )}
      </ul>
    );
  }

  return (
    <FoldSection id="environment.repositories" label="Repositories" summary={repo?.split('/').pop()}>
      <div>
        {returned === 'connected' && status?.connected === true && repo === null ? (
          <div className="mb-2">
            <Notice tone="info">GitHub is connected. Link a repository below.</Notice>
          </div>
        ) : null}
        {returned === 'installed' ? (
          <div className="mb-2">
            <Notice tone="info">Moody&rsquo;s GitHub App is installed on the repositories you chose.</Notice>
          </div>
        ) : null}
        {returned === 'requested' ? (
          <div className="mb-2">
            <Notice tone="info">
              Your organization&rsquo;s owners were asked to install Moody&rsquo;s GitHub App. Its repositories appear
              once one of them approves.
            </Notice>
          </div>
        ) : null}
        {returned === 'failed' ? (
          <div className="mb-2">
            <Notice tone="warn">GitHub did not connect. Try again, and approve the access GitHub asks for.</Notice>
          </div>
        ) : null}
        {body}
        {error === null ? null : (
          <div className="mt-2">
            <ErrorNotice error={error} />
          </div>
        )}
      </div>
    </FoldSection>
  );
}

/** Props of {@link GitRow}. */
interface GitRowProps {
  /** The row's mark. */
  icon: ReactNode;
  /** What the row names. */
  label: string;
  /** What the row says more, as its title. */
  hint: string;
  /** Whether the row's actions show. */
  expanded: boolean;
  /** Shows or hides them. */
  onToggle: () => void;
  /** The actions, as icons. */
  children: ReactNode;
}

/**
 * Renders one row of the repositories: a mark and a name, which say more in their title and show
 * what the row can do as a line of icons under it when pressed.
 *
 * @param props The component's props.
 * @returns The list item.
 */
function GitRow({ icon, label, hint, expanded, onToggle, children }: GitRowProps) {
  return (
    <li>
      <button type="button" className="env-main w-full" aria-expanded={expanded} title={hint} onClick={onToggle}>
        {icon}
        <span className="min-w-0 flex-1 truncate">{label}</span>
      </button>
      {expanded ? <div className="flex flex-wrap items-center gap-0.5 py-1 pl-7">{children}</div> : null}
    </li>
  );
}

/** Props of {@link BranchRow}. */
interface BranchRowProps {
  /** The linked repository, as `owner/name`. */
  repo: string;
  /** The agent's branch in it. */
  branch: string;
  /** Whether the row's actions show. */
  expanded: boolean;
  /** Shows or hides them. */
  onToggle: () => void;
}

/**
 * Renders the branch the agent works on in the linked repository, with the ways to copy its name, open
 * it on GitHub, and see its pull requests.
 *
 * The name is the project's own (`agent_branch`), so it shows before the agent first saves and
 * makes the branch; until then GitHub has no such branch to open.
 *
 * @param props The component's props.
 * @returns The list item.
 */
function BranchRow({ repo, branch, expanded, onToggle }: BranchRowProps) {
  const [copied, setCopied] = useState(false);
  const pulls = `https://github.com/${repo}/pulls?q=${encodeURIComponent(`is:pr head:${branch}`)}`;
  return (
    <GitRow
      icon={<GitBranch aria-hidden="true" />}
      label={branch}
      hint="The agent's branch: its work goes here, then in by a pull request"
      expanded={expanded}
      onToggle={onToggle}
    >
      <IconAction
        label={copied ? 'Copied' : 'Copy the branch name'}
        onClick={() => {
          void navigator.clipboard.writeText(branch).then(() => {
            setCopied(true);
            window.setTimeout(() => {
              setCopied(false);
            }, 1500);
          });
        }}
      >
        {copied ? <Check aria-hidden="true" /> : <Copy aria-hidden="true" />}
      </IconAction>
      <IconLink label={`Open ${branch} on GitHub`} href={`https://github.com/${repo}/tree/${branch}`}>
        <ExternalLink aria-hidden="true" />
      </IconLink>
      <IconLink label="Its pull requests" href={pulls}>
        <GitPullRequest aria-hidden="true" />
      </IconLink>
    </GitRow>
  );
}

/** Props of {@link IconAction}. */
interface IconActionProps {
  /** What it does, as its accessible name and tooltip. */
  label: string;
  /** Does it. */
  onClick: () => void;
  /** Whether it is off. */
  disabled?: boolean;
  /** Whether it is on, for one that toggles. */
  pressed?: boolean;
  /** Its icon. */
  children: ReactNode;
}

/**
 * Renders a small icon button of a GitHub row's actions.
 *
 * @param props The component's props.
 * @returns The button.
 */
function IconAction({ label, onClick, disabled = false, pressed, children }: IconActionProps) {
  return (
    <button
      type="button"
      className="icon-btn icon-btn-sm"
      aria-label={label}
      title={label}
      aria-pressed={pressed}
      disabled={disabled}
      onClick={onClick}
    >
      {children}
    </button>
  );
}

/** Props of {@link IconLink}. */
interface IconLinkProps {
  /** Where it leads, as its accessible name and tooltip. */
  label: string;
  /** The page, opened in a new tab. */
  href: string;
  /** Its icon. */
  children: ReactNode;
}

/**
 * Renders a small icon link of a GitHub row's actions, to a page on GitHub.
 *
 * @param props The component's props.
 * @returns The link.
 */
function IconLink({ label, href, children }: IconLinkProps) {
  return (
    <a className="icon-btn icon-btn-sm" href={href} target="_blank" rel="noopener noreferrer" aria-label={label} title={label}>
      {children}
    </a>
  );
}

/**
 * A repository name GitHub accepts, from a project's name.
 *
 * @param name The project's name.
 * @returns Letters, digits, and hyphens, in lowercase.
 */
function repoSlug(name: string): string {
  return (
    name
      .toLowerCase()
      .normalize('NFKD')
      .replace(/[^a-z0-9._-]+/g, '-')
      .replace(/^-+|-+$/g, '')
      .slice(0, 100) || 'moody-project'
  );
}

/**
 * GitHub's page for a new repository, filled with a name and a visibility.
 *
 * @param name The repository's name.
 * @param privateRepo Whether it is private.
 * @returns The page's address.
 */
function newRepoPage(name: string, privateRepo: boolean): string {
  const page = new URL('https://github.com/new');
  page.searchParams.set('name', name);
  page.searchParams.set('visibility', privateRepo ? 'private' : 'public');
  return page.href;
}

/** Props of {@link RepoPicker}. */
interface RepoPickerProps {
  /** The open project. */
  project: Project;
  /** Lists the repositories of the GitHub App's installations the person reaches. */
  loadRepos: () => Promise<GitHubRepo[]>;
  /** Whether a link is being made. */
  busy: boolean;
  /** Links the project. */
  onLink: (link: RepoLink) => Promise<void>;
  /** Sends the browser to the GitHub App's installation page. */
  onInstall: () => Promise<void>;
}

/**
 * Renders the choice of a repository: one of the GitHub App's, or a new one made on GitHub.
 *
 * @param props The component's props.
 * @returns The picker.
 */
function RepoPicker({ project, loadRepos, busy, onLink, onInstall }: RepoPickerProps) {
  const [mode, setMode] = useState<'existing' | 'new'>('existing');
  // Bumped to read the list again, as after a repository is made on GitHub
  const [reading, setReading] = useState(0);
  const [name, setName] = useState(() => repoSlug(project.name));
  const [privateRepo, setPrivateRepo] = useState(true);
  const nameId = useId();

  /**
   * Opens GitHub's page for the new repository in a new tab, and goes back to the list, read again,
   * to link it once it is made.
   *
   * @param event The form's submission.
   */
  function create(event: SubmitEvent<HTMLFormElement>): void {
    event.preventDefault();
    window.open(newRepoPage(name.trim(), privateRepo), '_blank', 'noopener,noreferrer');
    setReading(reading + 1);
    setMode('existing');
  }

  return (
    <div className="rounded-xl border border-line p-2.5">
      <div className="segmented w-full" role="tablist" aria-label="Repository">
        {(['existing', 'new'] as const).map((choice) => (
          <button
            key={choice}
            type="button"
            role="tab"
            aria-selected={mode === choice}
            className={cx('segment flex-1 justify-center', mode === choice && 'bg-white/10 text-fg')}
            onClick={() => {
              setMode(choice);
            }}
          >
            {choice === 'existing' ? 'Link existing' : 'Create new'}
          </button>
        ))}
      </div>
      {mode === 'existing' ? (
        <div className="mt-2.5">
          <RepoList
            key={reading}
            loadRepos={loadRepos}
            busy={busy}
            onPick={(repo) => {
              void onLink({ repo: repo.full_name });
            }}
            onInstall={() => {
              void onInstall();
            }}
          />
        </div>
      ) : (
        <form className="mt-2.5 grid grid-cols-1 gap-2" onSubmit={create}>
          <label htmlFor={nameId} className="sr-only">
            Repository name
          </label>
          <input
            id={nameId}
            className="field field-sm mono"
            required
            maxLength={100}
            pattern="[A-Za-z0-9._\-]+"
            value={name}
            onChange={(event) => {
              setName(event.target.value);
            }}
          />
          <label className="flex items-center gap-2 text-xs text-muted">
            <input
              type="checkbox"
              className="accent-white"
              checked={privateRepo}
              onChange={(event) => {
                setPrivateRepo(event.target.checked);
              }}
            />
            Private repository
          </label>
          <button type="submit" className="btn btn-ghost btn-sm h-8" disabled={busy || name.trim() === ''}>
            <ExternalLink className="size-3.5" aria-hidden="true" />
            Create on GitHub
          </button>
          <p className="text-xs leading-relaxed text-faint">
            GitHub makes the repository in a new tab. Then link it under Link existing; where Moody&rsquo;s app is on
            only some of your repositories, add it to the app first.
          </p>
        </form>
      )}
    </div>
  );
}
