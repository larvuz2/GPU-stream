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
 * Once the account is read, the studio reports how the person first arrived and, once per account,
 * asks them in one quiet dialog how they found the product (`SourceQuestion.tsx`), never over the
 * work: not while a turn runs or anything else is open.
 *
 * An Unreal game is published or shared only once the person agreed to Epic's license, which one
 * small dialog asks at that moment (`UnrealAgreement.tsx`), through a gate the studio gives its
 * parts in a context.
 *
 * A visitor who wrote a first prompt before signing in arrives with it (`GuestStudio.tsx`): the reply
 * they were written becomes a new project's first two messages (`GuestHandover`), which opens with
 * the whole reply, the message box focused, and a polite word that they are signed in; where no
 * reply was written, or it is gone, the prompt is sent as a new project's first message. One who
 * chose a style and wrote nothing yet arrives in a new project of that style, whose empty
 * conversation asks the style's question as the guest studio does (`StyleQuestion.tsx`).
 *
 * It is written against the {@link ControlPlane} interface and renders the same whatever answers
 * it: the HTTP client, the demo's fixtures, or none at all (no API address in the build), which it
 * says in one notice and requests nothing.
 * @module
 */
import { useCallback, useEffect, useMemo, useRef, useState, type KeyboardEvent, type PointerEvent } from 'react';
import type { ControlPlane, GuestReplyKey, Project } from '../lib/api';
import type { GuestService } from '../lib/guest';
import { brand, catalog, findDiscipline, shortcutDiscipline, type Discipline, type Shortcut } from '../lib/catalog';
import { unfinished } from '../lib/starts';
import { engineInAddress } from '../lib/engineHost';
import { isBoolean, isNumber } from '../lib/narrow';
import { planChoiceIn, withoutPlanChoice } from '../lib/offers';
import type { EpicReturn, GitHubReturn } from './EnvironmentPanel';
import type { SocialReturn } from './SocialsPanel';
import { Celebration } from './billing/Celebration';
import { CreditsDialog } from './billing/CreditsDialog';
import { CreditsWayContext, projectBeforeCheckout, wayFor, type CreditsOffer, type CreditsWay } from './billing/credits';
import { BILLING_PARAMETER, useCheckoutReturn } from './billing/useCheckoutReturn';
import { useMediaQuery, usePreference } from './hooks';
import { useKeepLastKnown, type Keeping } from './lastKnown';
import type { ScheduleView } from './schedule/SchedulePanel';
import { SEND_FIRST, type ProjectDraft } from './deeplink';
import { GuestHandover } from './GuestStudio';
import { NewChat } from './NewChat';
import { ErrorNotice, Notice } from './Notice';
import { Placeholder } from './Placeholder';
import { SettingsDialog } from './settings/SettingsDialog';
import { SourceQuestion } from './SourceQuestion';
import { AGENT, BILLING, CONNECTIONS, MEMORY, PROFILE, targetInAddress, writeTabToAddress, type SettingsTarget } from './settings/tabs';
import { Sidebar } from './Sidebar';
import type { StreamStandIn } from './Stage';
import { PROJECT_PARAMETER, connected, useAccount, useAgentChoices, useEpic, useGitHub, useMediaModels, useProjects } from './useAccount';
import { UnrealAgreement } from './UnrealAgreement';
import { AGENT_OFF, SidebarButton, Workspace, type FirstMessage } from './Workspace';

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

/** What pressing "Continue" sends to the session left unfinished. */
const CONTINUE = 'Continue where we left off.';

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
  /** What a link into the studio starts a new conversation with, or `null`. */
  draft: ProjectDraft | null;
  /** Called once that draft has been used or dismissed. */
  onDraftDone: () => void;
  /** The control plane's routes for a reply written before a sign-in, which a draft may claim; `null` for none. */
  guest: GuestService | null;
  /** The outcome of a return from GitHub, shown once. */
  githubReturned: GitHubReturn;
  /** The outcome of a return from connecting Epic, shown once. */
  epicReturned: EpicReturn;
  /** The outcome of a return from Discord's page or a hosted sign-in page, shown once by the Socials panel of the project open then. */
  socialReturned: SocialReturn;
  /** What the scheduled tasks' dialog opens on with the first project, which only the demo asks for. */
  scheduleStart?: ScheduleView | null;
  /** Drawn instead of the stream, where there is none to show. */
  standIn?: StreamStandIn;
  /** Whose screen is kept between visits and what the last one left, or absent where none is, as in the demo. */
  keeping?: Keeping;
}

/**
 * Reads the kind a link into the studio names: a discipline of the catalog, and one of its formats
 * where the link names one the discipline has.
 *
 * @param draft What the link carries.
 * @returns The kind, or `null` where the link names no discipline the catalog has.
 */
function linkedKind(draft: ProjectDraft): { discipline: Discipline; format: string | undefined } | null {
  const discipline = draft.discipline === undefined ? undefined : findDiscipline(draft.discipline);
  if (discipline === undefined) {
    return null;
  }
  const format = draft.format !== undefined && discipline.formats.includes(draft.format) ? draft.format : undefined;
  return { discipline, format };
}

/**
 * The style a project was started in: the one the control plane returns on it, else the one the
 * studio just made it with, before a control plane that returns none says so.
 *
 * @param project The project.
 * @param made The project the studio last made in a style, and that style, or `null`.
 * @returns The style's identifier, or `undefined` for none.
 */
function styleOf(project: Project, made: { project: string; style: string } | null): string | undefined {
  if (project.style !== undefined && project.style !== '') {
    return project.style;
  }
  return made !== null && made.project === project.id ? made.style : undefined;
}

/**
 * Reads the project the address names; a return from a payment page names none and opens the project
 * the person left it from.
 *
 * @returns The project's identifier, or `null`.
 */
function projectInAddress(): string | null {
  const parameters = new URLSearchParams(window.location.search);
  return parameters.get(PROJECT_PARAMETER) ?? (parameters.has(BILLING_PARAMETER) ? projectBeforeCheckout() : null);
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
  guest,
  githubReturned,
  epicReturned,
  socialReturned,
  scheduleStart,
  standIn,
  keeping,
}: StudioProps) {
  const restored = keeping?.restored ?? null;
  const account = useAccount(client, restored);
  const projects = useProjects(client, restored?.projects ?? null);
  const github = useGitHub(client);
  const epic = useEpic(client);
  // Held here rather than in a project, so that switching projects does not show the return again.
  const [socialReturn, setSocialReturn] = useState(socialReturned);
  const agent = useAgentChoices(client, restored?.offer ?? null);
  const media = useMediaModels(client);
  const narrow = useMediaQuery(NARROW);

  const [selectedId, setSelectedId] = useState<string | null>(projectInAddress);
  // The new conversation shown in place of the open project, keyed so that each "New project" opens a fresh one; a
  // link that names no kind opens on one with its prompt.
  const [newChat, setNewChat] = useState<{ key: number; text: string } | null>(() =>
    draft !== null && draft.guest === undefined && linkedKind(draft) === null ? { key: 1, text: draft.prompt ?? '' } : null,
  );
  // A reply written before the sign-in, while it becomes a project.
  const [handover, setHandover] = useState<{ prompt: string | null; key: GuestReplyKey } | null>(() =>
    draft?.guest === undefined || draft.guest === SEND_FIRST ? null : { prompt: draft.prompt ?? null, key: draft.guest },
  );
  // The project such a reply became, which opens with its message box focused.
  const [arrived, setArrived] = useState<string | null>(null);
  // The style a project was just made in, for as long as the control plane's project does not say it itself.
  const [styled, setStyled] = useState<{ project: string; style: string } | null>(null);
  // Whether the link's draft has been started yet, which waits for the project list.
  const linkTaken = useRef(false);
  // What Settings is open on, or `null` while it is closed; a link that names a tab opens it there.
  const [settings, setSettings] = useState<SettingsTarget | null>(targetInAddress);
  // A tab opened to run an app in the browser opens on that app, at the Screen's full size.
  const [focusWanted, setFocusWanted] = useState(() => engineInAddress() !== null);
  // On a narrow screen: whether the right column is shown instead of the conversation, and whether
  // the sidebar's drawer is open.
  const [panelsShown, setPanelsShown] = useState(false);
  const [drawerOpen, setDrawerOpen] = useState(false);
  const [firstMessage, setFirstMessage] = useState<(FirstMessage & { project: string }) | null>(null);
  // How many starts of a kind are making or finding their project, while the open one still shows.
  const [starting, setStarting] = useState(0);
  // What was sent from the open project while a start ran, for the box of the project it opens.
  const heldText = useRef('');
  const [sideCollapsed, setSideCollapsed] = usePreference(SIDE_COLLAPSED, false, isBoolean);
  const [paneCollapsed, setPaneCollapsed] = usePreference('pane-collapsed', false, isBoolean);
  const [paneWidth, setPaneWidth] = usePreference('pane-width', PANE_DEFAULT, isNumber);
  const returned = useCheckoutReturn(client, account.accept);
  // Whether a turn of the open project is running, which the question of how the person found us waits out.
  const [turnRunning, setTurnRunning] = useState(false);
  // A plan picked on the public page before signing up, which opens the plans on it once.
  const [planChoice] = useState(() => planChoiceIn(window.location.search));
  // What the dialog for more credits offers while it is open.
  const [creditsOffer, setCreditsOffer] = useState<CreditsOffer | null>(planChoice === null ? null : 'plans');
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
  // A new conversation stands in for the open project, and an account with no project opens on one.
  const blank = selected === null && client !== null && projects.status === 'ready' && !awaited;
  const chat = newChat ?? (blank ? { key: 0, text: '' } : null);
  const open = chat === null && handover === null ? selected : null;
  // The ideas of a new conversation are read again as one opens, and as Settings closes over it,
  // since memory may have been turned off or something learned since the account was last read.
  const { refreshMe } = account;
  const chatKey = settings === null ? chat?.key : undefined;
  useEffect(() => {
    if (chatKey !== undefined) {
      refreshMe();
    }
  }, [chatKey, refreshMe]);
  useKeepLastKnown(
    client,
    keeping?.owner ?? null,
    projects.status === 'ready'
      ? { me: account.me, health: account.health, projects: projects.list, offer: agent.offer }
      : null,
  );
  const focus = focusWanted && !narrow && open !== null;
  if (drawerOpen && !narrow) {
    // The drawer is the narrow layout's: a window that narrows again opens on the conversation.
    setDrawerOpen(false);
  }

  useEffect(() => {
    // The choice is taken once: a reload or a shared address does not open the plans again.
    if (planChoice !== null) {
      window.history.replaceState(null, '', withoutPlanChoice(new URL(window.location.href)));
    }
  }, [planChoice]);

  useEffect(() => {
    const address = new URL(window.location.href);
    if (selected === null || address.searchParams.get(PROJECT_PARAMETER) === selected.id) {
      return;
    }
    address.searchParams.set(PROJECT_PARAMETER, selected.id);
    window.history.replaceState(null, '', address);
  }, [selected]);

  // A scheduled run asked to be shown in a project, until another project is chosen.
  const [askedRun, setAskedRun] = useState<{ project: string; run: string } | null>(null);
  const [startView, setStartView] = useState(scheduleStart ?? null);

  /**
   * Forgets a message that waits to go on with a session other than the one now shown: sent on a
   * later visit, it would no longer be what was asked.
   *
   * @param id The project shown, or `null` for none.
   */
  const dropContinue = useCallback((id: string | null): void => {
    setFirstMessage((waiting) => (waiting?.idleOnly === true && waiting.project !== id ? null : waiting));
  }, []);

  const select = useCallback((id: string): void => {
    dropContinue(id);
    setAskedRun(null);
    setStartView(null);
    setSelectedId(id);
    setNewChat(null);
    setFocusWanted(false);
    setPanelsShown(false);
    setDrawerOpen(false);
  }, [dropContinue]);

  /**
   * Opens a new conversation in the center, with nothing made yet.
   *
   * @param text What its message box starts with.
   */
  const startNewChat = useCallback((text = ''): void => {
    dropContinue(null);
    setNewChat((previous) => ({ key: (previous?.key ?? 0) + 1, text }));
    setFocusWanted(false);
    setPanelsShown(false);
    setDrawerOpen(false);
  }, [dropContinue]);

  /**
   * Keeps what was sent from the open project while a start of a kind ran, for the new project.
   *
   * @param text The words.
   */
  const holdText = useCallback((text: string): void => {
    heldText.current = heldText.current === '' ? text : `${heldText.current}\n\n${text}`;
  }, []);

  /**
   * Opens a project just made, or found waiting, with what the new conversation held, and what was
   * sent from the project it replaces while it was being made.
   *
   * @param id The project.
   * @param given What its conversation starts with.
   */
  const openMade = useCallback(
    (id: string, given: FirstMessage): void => {
      const held = heldText.current;
      heldText.current = '';
      const first = held === '' ? given : { ...given, text: given.text === '' ? held : `${given.text}\n\n${held}` };
      if (first.text !== '' || first.files.length > 0) {
        setFirstMessage({ ...first, project: id });
      }
      select(id);
    },
    [select],
  );

  /**
   * Starts a project of a kind: what picking a kind in a new conversation, a shortcut of the Create
   * list, and a link that names a discipline do.
   *
   * The project is made of the discipline, on the format where one is given, so that its opening
   * starts: the card that asks the kind, for a discipline that asks it. So that a stray pick leaves
   * nothing behind, a project of that kind still waiting for its first word (unnamed, and with no
   * message of the person's) is opened again instead of a second one being made. What was typed
   * waits in its message box. A project started in a style of the style library is always made
   * afresh, since one waiting was made without it. Until the new project opens, the project still
   * on screen sends nothing: its choices wait, and what is sent from its message box is kept for
   * the new project's box (`onHeld`), so nothing typed in that moment lands in the project being left.
   *
   * @param discipline The discipline.
   * @param format The format, or `undefined` for none.
   * @param text What was typed.
   * @param style The style's identifier, or `undefined` for none.
   * @throws ApiError When the project could not be made, or the one waiting could not be read.
   */
  const startKind = async (
    discipline: Discipline,
    format: string | undefined,
    text: string,
    style?: string,
  ): Promise<void> => {
    const plane = connected(client);
    const first: FirstMessage = { text, send: false, files: [] };
    setStarting((count) => count + 1);
    try {
      await openKind(plane, discipline, format, first, style);
    } finally {
      // Kept words a start that failed did not open a project with are not carried to a later one.
      heldText.current = '';
      setStarting((count) => count - 1);
    }
  };

  /**
   * Opens the project a start of a kind goes to: one of that kind still waiting, else one made.
   *
   * @param plane The control plane.
   * @param discipline The discipline.
   * @param format The format, or `undefined` for none.
   * @param first What its conversation starts with.
   * @param style The style's identifier, or `undefined` for none.
   * @throws ApiError When the project could not be made, or the one waiting could not be read.
   */
  const openKind = async (
    plane: ControlPlane,
    discipline: Discipline,
    format: string | undefined,
    first: FirstMessage,
    style: string | undefined,
  ): Promise<void> => {
    const waiting = projects.list.filter(
      (project) =>
        style === undefined &&
        project.name === catalog.untitled &&
        project.discipline === discipline.id &&
        project.format === (format ?? ''),
    );
    for (const candidate of waiting) {
      const { events } = await plane.listEvents(candidate.id, 0);
      if (!events.some((event) => event.kind === 'user_message')) {
        openMade(candidate.id, first);
        return;
      }
    }
    const made = await projects.create({
      discipline: discipline.id,
      ...(format === undefined ? {} : { format }),
      ...(style === undefined ? {} : { style }),
    });
    if (style !== undefined) {
      setStyled({ project: made.id, style });
    }
    openMade(made.id, first);
  };

  /**
   * Starts from a kind of the catalog's shortcuts, in a new conversation or the sidebar's Create list.
   *
   * @param shortcut The shortcut chosen.
   * @param text What was typed.
   * @throws ApiError When the project could not be made.
   */
  const startShortcut = async (shortcut: Shortcut, text = ''): Promise<void> => {
    const discipline = shortcutDiscipline(shortcut);
    if (discipline !== undefined) {
      await startKind(discipline, shortcut.format, text);
    }
  };

  /**
   * Makes a project with neither a name nor a kind, which its first message gives it, and opens it.
   *
   * @param first What its conversation starts with.
   * @throws ApiError When the project could not be made.
   */
  const startUnnamed = async (first: FirstMessage): Promise<void> => {
    const made = await projects.create({});
    openMade(made.id, first);
  };

  /**
   * Makes a project of what a visitor wrote before signing in, with no reply to claim, and sends
   * it as the project's first message; in the kind the link named, where it named one, and in the
   * style it named.
   *
   * @param prompt What they wrote.
   * @param first The draft it came with.
   */
  const sendFirst = (prompt: string, first: ProjectDraft): void => {
    const kind = linkedKind(first);
    if (prompt.trim() === '') {
      if (kind !== null && first.style !== undefined) {
        // A style chosen before signing in, with nothing written yet: its project, its box waiting.
        startKind(kind.discipline, kind.format, '', first.style).catch(() => {
          startNewChat();
        });
        return;
      }
      startNewChat();
      return;
    }
    projects
      .create({
        ...(kind === null
          ? {}
          : { discipline: kind.discipline.id, ...(kind.format === undefined ? {} : { format: kind.format }) }),
        ...(first.style === undefined ? {} : { style: first.style }),
      })
      .then((made) => {
        openMade(made.id, { text: prompt, send: true, files: [] });
      })
      .catch(() => {
        startNewChat(prompt);
      });
  };

  const linkedStyle = draft?.style;
  const claimReply = useCallback(
    (key: GuestReplyKey): Promise<Project> =>
      projects.create({ guest: key, ...(linkedStyle === undefined ? {} : { style: linkedStyle }) }),
    [projects, linkedStyle],
  );
  const replyClaimed = useCallback(
    (project: Project): void => {
      setHandover(null);
      setArrived(project.id);
      select(project.id);
    },
    [select],
  );
  const replyGone = (): void => {
    const prompt = handover?.prompt ?? '';
    setHandover(null);
    sendFirst(prompt, draft ?? {});
  };

  // A link that names a kind starts it once the list is read, so that a project of that kind still waiting is found.
  useEffect(() => {
    if (draft === null || linkTaken.current || client === null || projects.status !== 'ready') {
      return;
    }
    linkTaken.current = true;
    onDraftDone();
    const kind = linkedKind(draft);
    const prompt = draft.prompt ?? '';
    if (draft.guest !== undefined) {
      // Written before a sign-in: a reply to claim is the handover's; none is sent as the first message.
      if (draft.guest === SEND_FIRST) {
        window.setTimeout(() => {
          sendFirst(prompt, draft);
        }, 0);
      }
      return;
    }
    if (kind !== null) {
      // Started as a task of its own, so that this render is not changed under it; nothing cancels it.
      window.setTimeout(() => {
        startKind(kind.discipline, kind.format, prompt, draft.style).catch(() => {
          startNewChat(prompt);
        });
      }, 0);
    }
  });

  /**
   * Opens the session left unfinished and goes on with it: its plan's next step is asked for once
   * the session is read and no turn of it runs, while one still working, or one waiting on an answer,
   * is only opened.
   *
   * @param project The session.
   */
  const continueWork = (project: Project): void => {
    select(project.id);
    if (project.attention !== 'input') {
      setFirstMessage({ text: CONTINUE, send: true, files: [], idleOnly: true, project: project.id });
    }
  };

  const takeFirstMessage = useCallback(() => {
    setFirstMessage(null);
  }, []);

  const takeSocialReturn = useCallback(() => {
    setSocialReturn(null);
  }, []);

  const clampedWidth = Math.min(PANE_MAX, Math.max(PANE_MIN, paneWidth));
  const paneFolded = narrow ? !panelsShown : paneCollapsed;
  // The width the person sized is set only while the column shows: set while it is hidden, it would hold the column open.
  const paneShown = !paneFolded && open !== null;
  const openDrawer = (): void => {
    setDrawerOpen(true);
  };
  return (
    <CreditsWayContext value={creditsWay}>
      <UnrealAgreement client={client} me={account.me} onMe={account.accept} onAmend={account.amend}>
        <div
          className="studio"
          data-side={sideCollapsed || focus ? 'collapsed' : 'open'}
          data-pane={paneShown ? 'open' : 'collapsed'}
          data-focus={focus}
          style={paneShown ? { '--pane-w': `${clampedWidth}px` } : undefined}
        >
          <a
            href="#main"
            className="btn btn-primary fixed top-3 left-3 z-[60] -translate-y-20 focus-visible:translate-y-0"
          >
            Skip to content
          </a>
          <Sidebar
            projects={projects}
            selectedId={open?.id ?? null}
            onSelect={select}
            onNewProject={() => {
              startNewChat();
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
            {handover !== null ? (
              <GuestHandover
                prompt={handover.prompt}
                replyKey={handover.key}
                service={guest}
                ready={client !== null && projects.status !== 'loading'}
                claim={claimReply}
                onClaimed={replyClaimed}
                onGone={replyGone}
                onOpenSidebar={narrow ? openDrawer : null}
              />
            ) : chat !== null ? (
              <NewChat
                key={chat.key}
                initialText={chat.text}
                blocked={account.health?.agent === false ? AGENT_OFF : null}
                onOpenSidebar={narrow ? openDrawer : null}
                onSend={(text) => startUnnamed({ text, send: true, files: [] })}
                onKind={startShortcut}
                onAttach={(files, text) => startUnnamed({ text, send: false, files })}
                ideas={account.me?.ideas ?? []}
                sessions={projects.list}
                left={unfinished(projects.list, null, catalog.untitled)}
                onContinue={continueWork}
              />
            ) : open === null ? (
              <EmptyCenter
                status={awaited ? 'loading' : projects.status}
                error={projects.error}
                connectedPlane={client !== null}
                onOpenSidebar={narrow ? openDrawer : null}
              />
            ) : (
              <Workspace
                key={open.id}
                client={client}
                project={open}
                account={account}
                agent={agent.offer}
                projects={projects}
                github={github}
                githubReturned={githubReturned}
                epic={epic}
                epicReturned={epicReturned}
                openRun={askedRun?.project === open.id ? askedRun.run : null}
                onOpenRun={(projectId, runId) => {
                  select(projectId);
                  setAskedRun(runId === null ? null : { project: projectId, run: runId });
                }}
                scheduleStart={startView}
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
                onHeld={starting > 0 ? holdText : null}
                firstMessage={firstMessage?.project === open.id ? firstMessage : null}
                arrived={arrived === open.id}
                styleId={styleOf(open, styled)}
                onFirstMessageTaken={takeFirstMessage}
                onContinue={continueWork}
                onConnections={() => {
                  setSettings({ tab: CONNECTIONS.id });
                }}
                onMemory={() => {
                  setSettings({ tab: MEMORY.id });
                }}
                onLimits={
                  account.me?.limits === undefined
                    ? null
                    : (limit) => {
                        setSettings({ tab: AGENT.id, limit });
                      }
                }
                onAwaySettings={
                  account.me?.settings === undefined
                    ? null
                    : () => {
                        setSettings({ tab: AGENT.id });
                      }
                }
                standIn={standIn}
                onRunning={setTurnRunning}
              />
            )}
          </div>

          {narrow || open === null || paneCollapsed ? null : (
            <ResizeHandle width={clampedWidth} onWidth={setPaneWidth} />
          )}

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
            media={media}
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
            choice={planChoice}
          />
          {returned.outcome === null ? null : <Celebration outcome={returned.outcome} onDone={returned.dismiss} />}
          <SourceQuestion
            client={client}
            me={account.me}
            demo={demo}
            busy={
              turnRunning ||
              settings !== null ||
              creditsOffer !== null ||
              returned.outcome !== null ||
              handover !== null ||
              drawerOpen
            }
            onSource={(source) => {
              account.amend({ source });
            }}
          />
        </div>
      </UnrealAgreement>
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
}

/**
 * Renders the center with no project and no new conversation open: loading, no control plane, a
 * server without projects, or a list that could not be read. With the list read, a new
 * conversation takes the center instead (`NewChat.tsx`).
 *
 * @param props The component's props.
 * @returns The center.
 */
function EmptyCenter({ status, error, connectedPlane, onOpenSidebar }: EmptyCenterProps) {
  if (connectedPlane && status !== 'missing' && status !== 'failed') {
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
  } else {
    content = <ErrorNotice error={error} />;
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
