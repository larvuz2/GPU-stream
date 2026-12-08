/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * The studio (`/app/`): the three-pane workspace where a person and the agent make a project.
 *
 * The sidebar lists the projects; the center holds the open project's conversation; the right
 * column holds the Screen over the Environment, Socials, Plan, and Library panels. The sidebar and the
 * right column fold away, the right column is as wide as the person drags it, and focus mode puts
 * the screen above the conversation and folds the sidebar for as long as it lasts. These are the
 * viewer's own preferences and are remembered in this browser.
 *
 * Below 1024 pixels the conversation fills the window under the project's header, which gains an
 * icon at each end: the left one slides the sidebar in as a drawer over a dim backdrop (a tap on
 * the backdrop, Escape, or choosing a project closes it, and the page behind it is inert until
 * then, so the focus stays in the drawer), and the right one switches between the
 * conversation and the right column, the Screen over the panels. That switch is not the wide
 * layout's preference to fold the column, which it leaves as it was. With no project open there is
 * no header, so a bar of its own carries the sidebar's icon.
 *
 * The open project is named in the address (`?project=`), so a reload or a shared link opens it;
 * without one, or with one the account does not have, the most recently updated project opens.
 * Whether the account has it is known once the list has been read: the list the last visit
 * showed (`lastKnown.ts`), which the studio opens on so that it draws at once, may predate a
 * project the address names, which then waits for the reading, whichever way it ends. That
 * screen is kept again as the tab is hidden or left.
 *
 * Where there is nothing to show yet, quiet shapes of what is coming stand in (`Placeholder.tsx`):
 * the sidebar's rows, and the conversation in the center while the list loads. So does the whole
 * page while the sign-in is read on a visit with no last known screen ({@link StudioShell}).
 *
 * What is the person's to set is in Settings (`settings/SettingsDialog.tsx`), opened from the
 * account menu and by what leads to one of its tabs: a turn that stopped at a limit to Agent. Its
 * open tab is in the address too (`?settings=`).
 *
 * Running out of credits leads to one small dialog instead (`billing/CreditsDialog.tsx`): the plans
 * for an account without one, the top-ups for one with a plan. The studio gives the action that
 * opens it to every part that may need it through a context (`billing/credits.ts`), so a refused
 * request, a turn that stopped for want of credits, and a low balance in the sidebar all offer the
 * same way on, and where the control plane sells no credits (its health says billing is off) none
 * of them offers anything. A return from a payment page (`?billing=`) is settled as the studio opens and
 * celebrated once (`billing/useCheckoutReturn.ts`, `billing/Celebration.tsx`).
 *
 * It is written against the {@link ControlPlane} interface and renders the same whatever answers
 * it: the HTTP client, the demo's fixtures, or none at all (no API address in the build), which it
 * says in one notice and requests nothing.
 * @module
 */
import { useCallback, useEffect, useMemo, useRef, useState, type KeyboardEvent, type PointerEvent } from 'react';
import { Plus } from 'lucide-react';
import type { ControlPlane, NewProject } from '../lib/api';
import { asksKind, brand, catalog, shortcutDiscipline, type Shortcut } from '../lib/catalog';
import { engineInAddress } from '../lib/engineHost';
import { midSentence } from '../lib/format';
import { isBoolean, isNumber } from '../lib/narrow';
import type { EpicReturn, GitHubReturn } from './EnvironmentPanel';
import type { SocialReturn } from './SocialsPanel';
import { Celebration } from './billing/Celebration';
import { CreditsDialog } from './billing/CreditsDialog';
import { CreditsWayContext, wayFor, type CreditsOffer, type CreditsWay } from './billing/credits';
import { useCheckoutReturn } from './billing/useCheckoutReturn';
import { useMediaQuery, usePreference } from './hooks';
import { useKeepLastKnown, type Keeping } from './lastKnown';
import { NewProjectDialog, type ProjectDraft } from './NewProjectDialog';
import { ErrorNotice, Notice } from './Notice';
import { Placeholder } from './Placeholder';
import { DisciplineIcon } from '../components/DisciplineIcon';
import { SettingsDialog } from './settings/SettingsDialog';
import { AGENT, BILLING, CONNECTIONS, PROFILE, targetInAddress, writeTabToAddress, type SettingsTarget } from './settings/tabs';
import { Sidebar } from './Sidebar';
import type { StreamStandIn } from './Stage';
import { Uninvited } from './Uninvited';
import { connected, useAccount, useAgentChoices, useEpic, useGitHub, useProjects, useSocials } from './useAccount';
import { SidebarButton, Workspace } from './Workspace';

/** The query parameter that names the open project. */
const PROJECT_PARAMETER = 'project';

/** The narrowest and widest the right column can be dragged, in pixels. */
const PANE_MIN = 320;
const PANE_MAX = 760;
/** The share of the window the right column never exceeds, as `studio.css` caps it. */
const PANE_SHARE = 0.36;
/** The right column's width for a new viewer. */
const PANE_DEFAULT = 416;
/** How far one arrow key moves the column's edge. */
const PANE_STEP = 24;

/** The media query under which the sidebar is a drawer and the right column a view of its own. */
const NARROW = '(max-width: 1023.98px)';

/** The preference that folds the sidebar away. */
const SIDE_COLLAPSED = 'side-collapsed';

/** Props of {@link Studio}. */
interface StudioProps {
  /** What answers the studio's requests, or `null` when no control plane is connected. */
  client: ControlPlane | null;
  /** The signed-in account's email address. */
  email: string;
  /** Whether the studio is showing the demo's sample data. */
  demo: boolean;
  /** Signs the person out. */
  onSignOut: () => void;
  /** What a link into the studio asks the new-project dialog to open with, or `null`. */
  draft: ProjectDraft | null;
  /** Called once that draft has been used or dismissed. */
  onDraftDone: () => void;
  /** The outcome of a return from GitHub, shown once. */
  githubReturned: GitHubReturn;
  /** The outcome of a return from connecting Epic, shown once. */
  epicReturned: EpicReturn;
  /** The outcome of a return from Discord's page, shown once by the Socials panel of the project open then. */
  socialReturned: SocialReturn;
  /** Drawn instead of the stream, where there is none to show. */
  standIn?: StreamStandIn;
  /** Whose screen is kept between visits and what the last one left, or absent where none is, as in the demo. */
  keeping?: Keeping;
}

/**
 * Reads the project the address names.
 *
 * @returns The project's identifier, or `null`.
 */
function projectInAddress(): string | null {
  return new URLSearchParams(window.location.search).get(PROJECT_PARAMETER);
}

/**
 * Renders the studio.
 *
 * @param props The component's props.
 * @returns The page.
 */
export function Studio({
  client,
  email,
  demo,
  onSignOut,
  draft,
  onDraftDone,
  githubReturned,
  epicReturned,
  socialReturned,
  standIn,
  keeping,
}: StudioProps) {
  const restored = keeping?.restored ?? null;
  const account = useAccount(client, restored);
  const projects = useProjects(client, restored?.projects ?? null);
  const github = useGitHub(client);
  const epic = useEpic(client);
  const socials = useSocials(client);
  // Held here rather than in a project, so that switching projects does not show the return again.
  const [socialReturn, setSocialReturn] = useState(socialReturned);
  const agent = useAgentChoices(client, restored?.offer ?? null);
  const narrow = useMediaQuery(NARROW);

  const [selectedId, setSelectedId] = useState<string | null>(projectInAddress);
  const [newProject, setNewProject] = useState<ProjectDraft | null>(draft);
  const [creating, setCreating] = useState(draft !== null);
  // What Settings is open on, or `null` while it is closed; a link that names a tab opens it there.
  const [settings, setSettings] = useState<SettingsTarget | null>(targetInAddress);
  // A tab opened to run an app in the browser opens on that app, at the Screen's full size.
  const [focusWanted, setFocusWanted] = useState(() => engineInAddress() !== null);
  // On a narrow screen: whether the right column is shown instead of the conversation, and whether
  // the sidebar's drawer is open.
  const [panelsShown, setPanelsShown] = useState(false);
  const [drawerOpen, setDrawerOpen] = useState(false);
  const [firstMessage, setFirstMessage] = useState<{ project: string; text: string } | null>(null);
  const [sideCollapsed, setSideCollapsed] = usePreference(SIDE_COLLAPSED, false, isBoolean);
  const [paneCollapsed, setPaneCollapsed] = usePreference('pane-collapsed', false, isBoolean);
  const [paneWidth, setPaneWidth] = usePreference('pane-width', PANE_DEFAULT, isNumber);
  const returned = useCheckoutReturn(client, account.accept);
  // What the dialog for more credits offers while it is open.
  const [creditsOffer, setCreditsOffer] = useState<CreditsOffer | null>(null);
  const { offer, label } = wayFor(account.me);
  const paymentsOff = account.health?.billing === false;
  const creditsWay = useMemo(
    (): CreditsWay | null =>
      client === null || paymentsOff
        ? null
        : {
            offer,
            label,
            open: () => {
              if (offer === 'billing') {
                setSettings({ tab: BILLING.id });
              } else {
                setCreditsOffer(offer);
              }
            },
          },
    [client, paymentsOff, offer, label],
  );

  const found = projects.list.find((project) => project.id === selectedId);
  const mostRecent = projects.list[0];
  // A project the last visit's list lacks may be newer than it: the reading says whether it is there.
  const awaited = found === undefined && selectedId !== null && !projects.settled && projects.status === 'ready';
  if (found === undefined && mostRecent !== undefined && !awaited) {
    // The address named no project, or one the account no longer has: the most recent one opens,
    // and stays open while the list reorders under it.
    setSelectedId(mostRecent.id);
  }
  const selected = found ?? (awaited ? null : mostRecent) ?? null;
  useKeepLastKnown(
    client,
    keeping?.owner ?? null,
    projects.status === 'ready'
      ? { me: account.me, health: account.health, projects: projects.list, offer: agent.offer }
      : null,
  );
  const focus = focusWanted && !narrow && selected !== null;
  if (drawerOpen && !narrow) {
    // The drawer is the narrow layout's: a window that narrows again opens on the conversation.
    setDrawerOpen(false);
  }

  useEffect(() => {
    const address = new URL(window.location.href);
    if (selected === null || address.searchParams.get(PROJECT_PARAMETER) === selected.id) {
      return;
    }
    address.searchParams.set(PROJECT_PARAMETER, selected.id);
    window.history.replaceState(null, '', address);
  }, [selected]);

  const select = useCallback(
    (id: string): void => {
      setSelectedId(id);
      setFocusWanted(false);
      setPanelsShown(false);
      setDrawerOpen(false);
    },
    [],
  );

  const create = useCallback(
    async (project: NewProject, prompt: string): Promise<void> => {
      const made = await projects.create(project);
      setCreating(false);
      setNewProject(null);
      onDraftDone();
      if (prompt !== '') {
        setFirstMessage({ project: made.id, text: prompt });
      }
      select(made.id);
    },
    [projects, onDraftDone, select],
  );

  const openNewProject = (preset: ProjectDraft | null = null): void => {
    setNewProject(preset);
    setCreating(true);
  };

  /**
   * Starts from a shortcut of the Create list.
   *
   * A shortcut that names a format, or whose discipline asks nothing first, opens the new-project
   * dialog on it. One whose discipline asks its kind makes the project at once, since the
   * conversation asks the rest. So that a stray click leaves nothing behind, a project of that
   * discipline with no kind yet, in which the person has said nothing, is opened again instead of
   * a second one being made.
   *
   * @param shortcut The shortcut chosen.
   * @throws ApiError When the project could not be made, or the one waiting could not be read.
   */
  const startShortcut = async (shortcut: Shortcut): Promise<void> => {
    const discipline = shortcutDiscipline(shortcut);
    if (discipline === undefined) {
      return;
    }
    if (shortcut.format !== undefined || !asksKind(discipline)) {
      openNewProject({ discipline: discipline.id, format: shortcut.format });
      return;
    }
    const plane = connected(client);
    for (const waiting of projects.list.filter((project) => project.discipline === discipline.id && project.format === '')) {
      const { events } = await plane.listEvents(waiting.id, 0);
      if (!events.some((event) => event.kind === 'user_message')) {
        select(waiting.id);
        return;
      }
    }
    const made = await projects.create({ discipline: discipline.id, name: `Untitled ${midSentence(shortcut.label)}` });
    select(made.id);
  };

  const takeFirstMessage = useCallback(() => {
    setFirstMessage(null);
  }, []);

  const takeSocialReturn = useCallback(() => {
    setSocialReturn(null);
  }, []);

  if (account.refused !== null) {
    return <Uninvited message={account.refused} onRetry={account.refreshMe} onSignOut={onSignOut} />;
  }

  const clampedWidth = Math.min(PANE_MAX, Math.max(PANE_MIN, paneWidth));
  const paneFolded = narrow ? !panelsShown : paneCollapsed;
  // The width the person sized is set only while the column shows: set while it is hidden, it would hold the column open.
  const paneShown = !paneFolded && selected !== null;
  const openDrawer = (): void => {
    setDrawerOpen(true);
  };
  return (
    <CreditsWayContext value={creditsWay}>
      <div
        className="studio"
        data-side={sideCollapsed || focus ? 'collapsed' : 'open'}
        data-pane={paneShown ? 'open' : 'collapsed'}
        data-focus={focus}
        style={paneShown ? { '--pane-w': `${clampedWidth}px` } : undefined}
      >
        <Sidebar
          projects={projects}
          selectedId={selected?.id ?? null}
          onSelect={select}
          onNewProject={() => {
            openNewProject();
          }}
          onShortcut={startShortcut}
          collapsed={(sideCollapsed || focus) && !narrow}
          onCollapse={(collapsed) => {
            setSideCollapsed(collapsed);
            if (!collapsed) {
              setFocusWanted(false);
            }
          }}
          me={account.me}
          health={account.health}
          email={email}
          demo={demo}
          onSettings={(tab = PROFILE.id) => {
            setSettings({ tab });
          }}
          onSignOut={onSignOut}
          drawer={
            narrow
              ? {
                  open: drawerOpen,
                  onClose: () => {
                    setDrawerOpen(false);
                  },
                }
              : null
          }
        />

        <div className="contents" inert={narrow && drawerOpen}>
          {selected === null ? (
            <EmptyCenter
              status={awaited ? 'loading' : projects.status}
              error={projects.error}
              connectedPlane={client !== null}
              onOpenSidebar={narrow ? openDrawer : null}
              onNewProject={openNewProject}
            />
          ) : (
            <Workspace
              key={selected.id}
              client={client}
              project={selected}
              account={account}
              agent={agent.offer}
              projects={projects}
              github={github}
              githubReturned={githubReturned}
              epic={epic}
              epicReturned={epicReturned}
              socials={socials}
              socialReturned={socialReturn}
              onSocialReturnTaken={takeSocialReturn}
              focus={focus}
              onFocus={setFocusWanted}
              narrow={narrow}
              onOpenSidebar={openDrawer}
              paneCollapsed={paneFolded}
              onPaneCollapsed={(collapsed) => {
                if (narrow) {
                  setPanelsShown(!collapsed);
                } else {
                  setPaneCollapsed(collapsed);
                }
              }}
              firstMessage={firstMessage?.project === selected.id ? firstMessage.text : null}
              onFirstMessageTaken={takeFirstMessage}
              onConnections={() => {
                setSettings({ tab: CONNECTIONS.id });
              }}
              onLimits={
                account.me?.limits === undefined
                  ? null
                  : (limit) => {
                      setSettings({ tab: AGENT.id, limit });
                    }
              }
              standIn={standIn}
            />
          )}
        </div>

        {narrow || selected === null || paneCollapsed ? null : (
          <ResizeHandle width={clampedWidth} onWidth={setPaneWidth} />
        )}

        <NewProjectDialog
          open={creating}
          draft={newProject}
          github={github}
          onClose={() => {
            setCreating(false);
            setNewProject(null);
            onDraftDone();
          }}
          onCreate={create}
        />
        <SettingsDialog
          target={settings}
          onTarget={setSettings}
          onClose={() => {
            setSettings(null);
            writeTabToAddress(null);
          }}
          client={client}
          account={account}
          agent={agent}
          email={email}
          github={github}
          epic={epic}
          githubReturned={githubReturned}
          epicReturned={epicReturned}
          onSignOut={onSignOut}
        />
        <CreditsDialog
          offer={creditsOffer}
          onClose={() => {
            setCreditsOffer(null);
          }}
          client={client}
          me={account.me}
          health={account.health}
          onStale={account.refreshMe}
        />
        {returned.outcome === null ? null : <Celebration outcome={returned.outcome} onDone={returned.dismiss} />}
      </div>
    </CreditsWayContext>
  );
}

/** Props of {@link EmptyCenter}. */
interface EmptyCenterProps {
  /** How far the project list has come. */
  status: string;
  /** Why the list failed, while it has. */
  error: unknown;
  /** Whether a control plane is connected. */
  connectedPlane: boolean;
  /** Opens the sidebar's drawer, on a narrow screen; `null` on a wide one, where the sidebar is always there. */
  onOpenSidebar: (() => void) | null;
  /** Opens the new-project dialog, at a discipline when one is given. */
  onNewProject: (preset?: ProjectDraft | null) => void;
}

/**
 * Renders the center with no project open: loading, a server without projects, or the start.
 *
 * @param props The component's props.
 * @returns The center.
 */
function EmptyCenter({ status, error, connectedPlane, onOpenSidebar, onNewProject }: EmptyCenterProps) {
  if (connectedPlane && status === 'loading') {
    return <LoadingCenter onOpenSidebar={onOpenSidebar} />;
  }
  let content;
  if (!connectedPlane) {
    content = (
      <Notice tone="warn" title="Control plane not connected.">
        {brand} cannot reach its backend from this build, so projects, engines, and credits are unavailable for now. You
        are signed in, and everything appears here once it is connected.
      </Notice>
    );
  } else if (status === 'missing') {
    content = (
      <div className="text-center">
        <h1 className="display text-3xl">Projects are on their way</h1>
        <p className="lede mx-auto mt-3 max-w-md text-sm">
          This server runs a control plane from before the studio, so projects cannot be made here yet. Your credits and
          API keys work as before, in Settings from the account menu.
        </p>
        <a className="btn btn-ghost btn-sm mt-6" href="/app/?demo">
          See the studio with sample data
        </a>
      </div>
    );
  } else if (status === 'failed') {
    content = <ErrorNotice error={error} />;
  } else {
    content = (
      <div className="text-center">
        <h1 className="display text-3xl sm:text-4xl">What are we making?</h1>
        <p className="lede mx-auto mt-3 max-w-md text-sm">
          Start a project and the agent builds it with you, opening the engines it needs on cloud GPUs and asking you at
          every decision that is yours.
        </p>
        <button
          type="button"
          className="btn btn-primary mt-7"
          onClick={() => {
            onNewProject();
          }}
        >
          <Plus className="size-4" aria-hidden="true" />
          New project
        </button>
        <ul className="mx-auto mt-8 flex max-w-lg flex-wrap justify-center gap-2">
          {catalog.disciplines.map((discipline) => {
            return (
              <li key={discipline.id}>
                <button
                  type="button"
                  className="chip"
                  onClick={() => {
                    onNewProject({ discipline: discipline.id });
                  }}
                >
                  <DisciplineIcon id={discipline.id} className="size-3" />
                  {discipline.name}
                </button>
              </li>
            );
          })}
        </ul>
      </div>
    );
  }
  return (
    <main className="studio-center thin-scroll overflow-y-auto" aria-label="Studio">
      {onOpenSidebar === null ? null : (
        <div className="flex min-h-14 flex-none items-center px-4 py-2">
          <SidebarButton onOpen={onOpenSidebar} />
        </div>
      )}
      <div className="m-auto w-full max-w-xl px-5 py-16">{content}</div>
    </main>
  );
}

/** Props of {@link LoadingCenter}. */
interface LoadingCenterProps {
  /** Opens the sidebar's drawer, on a narrow screen; `null` where there is none to open. */
  onOpenSidebar: (() => void) | null;
}

/**
 * Renders the center while the project list loads: the conversation most accounts open on, as
 * quiet shapes under a bar of the project header's height, so the workspace that follows takes
 * their place without a jump. No loader and no words.
 *
 * @param props The component's props.
 * @returns The center.
 */
function LoadingCenter({ onOpenSidebar }: LoadingCenterProps) {
  return (
    <main className="studio-center" aria-label="Studio" aria-busy="true">
      <div className="flex min-h-14 flex-none items-center border-b border-[var(--studio-line)] px-4 py-2">
        {onOpenSidebar === null ? null : <SidebarButton onOpen={onOpenSidebar} />}
      </div>
      <div className="mx-auto w-full max-w-[46rem] px-4 pt-6 sm:px-6">
        <Placeholder shape="conversation" />
      </div>
    </main>
  );
}

/**
 * Renders the studio's frame before the studio can open, while the sign-in is read on a visit
 * with no last known screen to open on: the sidebar's column, folded as the person left it, and
 * the center as it is while the project list loads.
 *
 * @returns The frame.
 */
export function StudioShell() {
  const [sideCollapsed] = usePreference(SIDE_COLLAPSED, false, isBoolean);
  return (
    <div className="studio" data-side={sideCollapsed ? 'collapsed' : 'open'} data-pane="collapsed">
      <nav className="studio-side" aria-label="Projects" aria-busy="true" />
      <LoadingCenter onOpenSidebar={null} />
    </div>
  );
}

/** Props of {@link ResizeHandle}. */
interface ResizeHandleProps {
  /** The right column's width, in pixels. */
  width: number;
  /** Sets it. */
  onWidth: (width: number) => void;
}

/**
 * Renders the edge of the right column that is dragged to resize it.
 *
 * It is a separator the keyboard can move too (the arrow keys, Home and End), and a double click
 * puts it back where it started.
 *
 * @param props The component's props.
 * @returns The handle.
 */
function ResizeHandle({ width, onWidth }: ResizeHandleProps) {
  const start = useRef<{ x: number; width: number } | null>(null);
  const [dragging, setDragging] = useState(false);
  /**
   * Keeps a width within the column's bounds, which the window's own width narrows.
   *
   * @param value The width asked for.
   * @returns The width the column can take.
   */
  const clamp = (value: number): number =>
    Math.round(Math.min(PANE_MAX, window.innerWidth * PANE_SHARE, Math.max(PANE_MIN, value)));

  /**
   * Starts a drag.
   *
   * @param event The press.
   */
  function onPointerDown(event: PointerEvent<HTMLDivElement>): void {
    event.currentTarget.setPointerCapture(event.pointerId);
    // The column's width as drawn, which the window may have capped below the width stored.
    const edge = event.currentTarget.getBoundingClientRect();
    start.current = { x: event.clientX, width: clamp(window.innerWidth - (edge.left + edge.width / 2)) };
    setDragging(true);
  }

  /**
   * Follows a drag: the column grows as the edge moves left.
   *
   * @param event The move.
   */
  function onPointerMove(event: PointerEvent<HTMLDivElement>): void {
    if (start.current !== null) {
      onWidth(clamp(start.current.width + start.current.x - event.clientX));
    }
  }

  /** Ends a drag. */
  function onPointerUp(): void {
    start.current = null;
    setDragging(false);
  }

  /**
   * Moves the edge from the keyboard.
   *
   * @param event The key press.
   */
  function onKeyDown(event: KeyboardEvent<HTMLDivElement>): void {
    const moves: Readonly<Record<string, number>> = {
      ArrowLeft: width + PANE_STEP,
      ArrowRight: width - PANE_STEP,
      Home: PANE_MAX,
      End: PANE_MIN,
    };
    const next = Object.hasOwn(moves, event.key) ? moves[event.key] : undefined;
    if (next !== undefined) {
      event.preventDefault();
      onWidth(clamp(next));
    }
  }

  return (
    <div
      role="separator"
      aria-orientation="vertical"
      aria-label="Resize the panels"
      aria-valuemin={PANE_MIN}
      aria-valuemax={PANE_MAX}
      aria-valuenow={width}
      tabIndex={0}
      className="resize-handle"
      data-dragging={dragging}
      onPointerDown={onPointerDown}
      onPointerMove={onPointerMove}
      onPointerUp={onPointerUp}
      onPointerCancel={onPointerUp}
      onDoubleClick={() => {
        onWidth(PANE_DEFAULT);
      }}
      onKeyDown={onKeyDown}
    />
  );
}
