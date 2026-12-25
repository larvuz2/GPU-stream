/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * The studio's left sidebar: the brand, "New project", the **Create** shortcuts, the **Pinned** and
 * **Recent** projects, and the account at the foot, whose short menu opens Settings, with a small
 * ring beside it for the week's use of the plan's allowance (`billing/UsageMeter.tsx`).
 *
 * "New project" opens a new conversation at once, with nothing asked and nothing made until the
 * person writes or picks a kind there (`NewChat.tsx`). Create lists the catalog's shortcuts
 * (`catalog.shortcuts`): a kind of work by its everyday name, the same kinds that conversation
 * offers. Choosing one opens that conversation with the kind already picked: its project is made
 * and its opening starts (`Studio.tsx`, `startShortcut`). A shortcut the catalog does not offer yet is
 * drawn dimmed with "Soon": it starts nothing, and where the catalog says what to expect of it,
 * choosing it shows that (`ComingDialog.tsx`).
 *
 * A project row whose session needs the person has a small dot after its name, named for assistive
 * technology: amber while the agent waits for their answer, and the name's own color once a turn
 * finished with something they have not seen (`Project.attention`). The open project shows none:
 * looking at it is what clears it.
 *
 * Each project row has a menu to pin, rename, or delete it; a rename is edited in the row itself,
 * and a delete asks first. The search is a quiet icon at the end of the Recent heading's row (the
 * Pinned one's, for an account whose projects are all pinned). Pressing it opens the field in that
 * row, where it narrows both lists by name, discipline, or format; Escape, its close button, or
 * leaving it empty puts the heading back. The field stays where it opened while the person types:
 * under it the matches close up, and above it a pinned project that does not match keeps its
 * place and is only hidden.
 *
 * Folded, the sidebar is a rail: unfolding, a new project, the search (which unfolds it), the
 * shortcuts as icons, and the account.
 *
 * On a narrow screen it is a drawer, never folded, that slides in from the left over a dim backdrop.
 * Opening it moves the focus into it; a tap on the backdrop, which is a button named for that, or
 * Escape closes it and hands the focus back to what had it. The studio keeps the page behind it
 * inert meanwhile. Escape is left to what inside the drawer answers it first: the search field,
 * a project's rename, a menu, or a dialog. Closed, the drawer is out of sight and out of the tab
 * order, and stays mounted.
 * @module
 */
import { useEffect, useId, useMemo, useRef, useState, type KeyboardEvent, type ReactNode } from 'react';
import {
  Brain,
  Coins,
  Ellipsis,
  LogOut,
  PanelLeftClose,
  PanelLeftOpen,
  Pencil,
  Pin,
  PinOff,
  Plus,
  Search,
  Settings,
  Sparkles,
  Trash2,
  X,
} from 'lucide-react';
import { BrandMark } from '../components/Brand';
import { MoodyLogo } from '../components/Moody';
import { Dialog } from '../components/Dialog';
import type { Health, Me, Project } from '../lib/api';
import { brand, catalog, shortcutDiscipline, type Shortcut } from '../lib/catalog';
import { cx } from '../lib/cx';
import { creditCount } from '../lib/format';
import { isLow, isOut, useCreditsWay } from './billing/credits';
import { UsageButton } from './billing/UsageMeter';
import { useCountedCredits } from './billing/countUp';
import { useNow } from './hooks';
import { Menu } from './Menu';
import { ErrorNotice } from './Notice';
import { Placeholder } from './Placeholder';
import { DisciplineIcon, ShortcutIcon } from '../components/DisciplineIcon';
import { ComingDialog } from './ComingDialog';
import { ago, disciplineName } from './present';
import { BILLING } from './settings/tabs';
import type { Projects } from './useAccount';

/** Props of {@link Sidebar}. */
interface SidebarProps {
  /** The account's projects and the actions over them. */
  projects: Projects;
  /** The open project, or `null`. */
  selectedId: string | null;
  /** Opens a project. */
  onSelect: (id: string) => void;
  /** Opens a new conversation. */
  onNewProject: () => void;
  /** Starts a project from a shortcut of the Create list. Rejects with an `ApiError`. */
  onShortcut: (shortcut: Shortcut) => Promise<void>;
  /** Whether the sidebar is folded to a rail. */
  collapsed: boolean;
  /** Folds or unfolds it. */
  onCollapse: (collapsed: boolean) => void;
  /** The signed-in account, or `null` while it is not known. */
  me: Me | null;
  /** What the control plane can do, whose machine rates say when a balance is low; `null` until it answers. */
  health: Health | null;
  /** The account's email address. */
  email: string;
  /** Whether the studio is showing the demo's sample data, which the header says. */
  demo: boolean;
  /** Opens Settings, on the tab named (`settings/tabs.ts`) or on its first. */
  onSettings: (tab?: string) => void;
  /** Signs the person out. */
  onSignOut: () => void;
  /** On a narrow screen, the drawer the sidebar is shown in; `null` on a wide one. */
  drawer: Drawer | null;
}

/** The drawer a narrow screen shows the sidebar in. */
export interface Drawer {
  /** Whether it is open. */
  open: boolean;
  /** Closes it. */
  onClose: () => void;
}

/**
 * Renders the sidebar.
 *
 * @param props The component's props.
 * @returns The sidebar.
 */
export function Sidebar(props: SidebarProps) {
  const { projects, collapsed, onCollapse, onNewProject, onShortcut, drawer, demo } = props;
  const [query, setQuery] = useState('');
  const [searching, setSearching] = useState(false);
  const [deleting, setDeleting] = useState<Project | null>(null);
  const [coming, setComing] = useState<Shortcut | null>(null);
  const [startError, setStartError] = useState<unknown>(null);
  const starting = useRef(false);
  const ready = projects.status === 'ready';
  const search: ProjectSearch = {
    open: searching,
    query,
    onOpen: () => {
      setSearching(true);
    },
    onQuery: setQuery,
    onClose: () => {
      setSearching(false);
      setQuery('');
    },
  };

  /**
   * Starts a project from a shortcut, or, for one that starts nothing yet, shows what to expect of
   * it. A second press while the first is still starting is left out, so one project is made.
   *
   * @param shortcut The shortcut chosen.
   */
  const choose = async (shortcut: Shortcut): Promise<void> => {
    if (shortcutDiscipline(shortcut) === undefined) {
      setComing(shortcut);
      return;
    }
    if (starting.current) {
      return;
    }
    starting.current = true;
    setStartError(null);
    try {
      await onShortcut(shortcut);
    } catch (failure) {
      setStartError(failure);
    } finally {
      starting.current = false;
    }
  };
  const comingDialog = (
    <ComingDialog
      shortcut={coming}
      onClose={() => {
        setComing(null);
      }}
    />
  );

  const filtered = useMemo(() => {
    const words = query.trim().toLowerCase().split(/\s+/).filter(Boolean);
    if (words.length === 0) {
      return projects.list;
    }
    return projects.list.filter((project) => {
      const haystack = `${project.name} ${disciplineName(project.discipline)} ${project.format}`.toLowerCase();
      return words.every((word) => haystack.includes(word));
    });
  }, [projects.list, query]);
  const pinned = filtered.filter((project) => project.pinned);
  const recent = filtered.filter((project) => !project.pinned);

  if (collapsed) {
    return (
      <nav className="studio-side items-center gap-2 py-3" aria-label="Projects">
        <a href="/" aria-label={`${brand} home`} className="mb-1 grid size-9 place-items-center rounded-lg">
          <BrandMark className="w-7" />
        </a>
        <button
          type="button"
          className="icon-btn"
          aria-label="Show the sidebar"
          title="Show the sidebar"
          onClick={() => {
            onCollapse(false);
          }}
        >
          <PanelLeftOpen aria-hidden="true" />
        </button>
        <button
          type="button"
          className="icon-btn"
          aria-label="New project"
          title="New project"
          disabled={!ready}
          onClick={() => {
            onNewProject();
          }}
        >
          <Plus aria-hidden="true" />
        </button>
        {projects.list.length === 0 ? null : (
          <button
            type="button"
            className="icon-btn"
            aria-label="Search projects"
            title="Search projects"
            onClick={() => {
              setSearching(true);
              onCollapse(false);
            }}
          >
            <Search aria-hidden="true" />
          </button>
        )}
        <span className="h-px w-5 flex-none bg-line" aria-hidden="true" />
        <CreateList ready={ready} compact onChoose={choose} />
        <div className="mt-auto">
          <AccountMenu {...props} compact />
        </div>
        {comingDialog}
      </nav>
    );
  }

  return (
    <InDrawer drawer={drawer}>
      <div className="flex items-center gap-2 px-4 pt-4 pb-3">
        <a
          href="/"
          aria-label={`${brand} home`}
          className="flex items-center gap-2.5 rounded-lg font-semibold tracking-tight"
        >
          <MoodyLogo className="h-9" />
          <span
            className={cx(
              'mono rounded-sm border px-1.5 py-0.5 text-[0.625rem] font-semibold tracking-wider uppercase',
              demo ? 'border-line-strong bg-ink-700 text-fg' : 'border-line text-faint',
            )}
            title={demo ? 'Sample data: nothing here is a real account, and no request is sent' : undefined}
          >
            {demo ? 'Demo' : 'Studio'}
          </span>
        </a>
        <button
          type="button"
          className="icon-btn ml-auto max-lg:hidden"
          aria-label="Hide the sidebar"
          title="Hide the sidebar"
          onClick={() => {
            onCollapse(true);
          }}
        >
          <PanelLeftClose aria-hidden="true" />
        </button>
      </div>

      <div className="px-3">
        <button
          type="button"
          className="btn btn-ghost btn-sm w-full justify-start rounded-xl"
          disabled={!ready}
          title={ready ? undefined : 'Projects are not available on this server yet'}
          onClick={() => {
            onNewProject();
          }}
        >
          <Plus className="size-4 text-fg" aria-hidden="true" />
          New project
        </button>
      </div>

      <div
        className="thin-scroll mt-3 grid min-h-0 flex-1 grid-cols-1 content-start gap-4 overflow-y-auto px-3 pb-3"
        aria-busy={projects.status === 'loading'}
      >
        <CreateList ready={ready} compact={false} onChoose={choose} />
        {startError === null ? null : <ErrorNotice error={startError} />}
        <ProjectLists {...props} pinned={pinned} recent={recent} search={search} onDelete={setDeleting} />
      </div>

      <div className="border-t border-line p-2">
        <LowBalance me={props.me} health={props.health} />
        <AccountMenu {...props} compact={false} />
      </div>

      <DeleteDialog
        project={deleting}
        onClose={() => {
          setDeleting(null);
        }}
        onDelete={projects.remove}
      />
      {comingDialog}
    </InDrawer>
  );
}

/** Props of {@link CreateList}. */
interface CreateListProps {
  /** Whether a project can be started: the account's projects have loaded. */
  ready: boolean;
  /** Whether the sidebar is a rail, where a shortcut is its icon alone. */
  compact: boolean;
  /** Takes the shortcut the person chose. */
  onChoose: (shortcut: Shortcut) => Promise<void>;
}

/**
 * Renders the Create list: the catalog's shortcuts, each a way into a new project of its kind.
 *
 * A shortcut that starts a project is a control once the account's projects have loaded. One that
 * starts nothing yet is dimmed and says "Soon"; it is a control only where the catalog has a
 * preview of it to show, which needs nothing loaded.
 *
 * @param props The component's props.
 * @returns The list, as rows under their heading or, in the rail, as icons.
 */
function CreateList({ ready, compact, onChoose }: CreateListProps) {
  const items = catalog.shortcuts.map((shortcut) => {
    const soon = shortcutDiscipline(shortcut) === undefined;
    const icon = <ShortcutIcon shortcut={shortcut} className="size-3" />;
    const choose = (): void => {
      void onChoose(shortcut);
    };
    if (soon && (shortcut.preview ?? []).length === 0) {
      return (
        <li key={shortcut.id}>
          {compact ? (
            <span
              className="icon-btn"
              data-soon="true"
              role="img"
              aria-label={`${shortcut.label}: soon`}
              title={`${shortcut.label}: soon`}
            >
              {icon}
            </span>
          ) : (
            <span className="create-row" data-soon="true">
              {icon}
              <span className="min-w-0 flex-1 truncate">{shortcut.label}</span>
              <span className="text-[0.6875rem]">Soon</span>
            </span>
          )}
        </li>
      );
    }
    const name = soon ? `${shortcut.label}: soon` : `New project: ${shortcut.label}`;
    return (
      <li key={shortcut.id}>
        {compact ? (
          <button
            type="button"
            className="icon-btn"
            data-soon={soon ? true : undefined}
            aria-label={name}
            title={name}
            disabled={!soon && !ready}
            onClick={choose}
          >
            {icon}
          </button>
        ) : (
          <button
            type="button"
            className="create-row"
            data-soon={soon ? true : undefined}
            disabled={!soon && !ready}
            onClick={choose}
          >
            {icon}
            <span className="min-w-0 flex-1 truncate">{shortcut.label}</span>
            {soon ? <span className="text-[0.6875rem]">Soon</span> : null}
          </button>
        )}
      </li>
    );
  });
  if (compact) {
    return (
      <ul
        className="flex min-h-0 flex-col items-center gap-1 overflow-y-auto [scrollbar-width:none]"
        aria-label="Create"
      >
        {items}
      </ul>
    );
  }
  return (
    <section aria-label="Create">
      <h2 className="section-label section-head">Create</h2>
      <ul className="grid grid-cols-1 gap-y-0.5">{items}</ul>
    </section>
  );
}

/** Props of {@link InDrawer}. */
interface InDrawerProps {
  /** The drawer, or `null` on a wide screen, where the sidebar is a column of the grid. */
  drawer: Drawer | null;
  /** The unfolded sidebar's content. */
  children: ReactNode;
}

/**
 * Renders the unfolded sidebar's element: a column of the studio's grid, or on a narrow screen a
 * drawer over a backdrop.
 *
 * @param props The component's props.
 * @returns The sidebar, and the backdrop while the drawer is open.
 */
function InDrawer({ drawer, children }: InDrawerProps) {
  const nav = useRef<HTMLElement>(null);
  const open = drawer?.open === true;

  useEffect(() => {
    if (!open) {
      return;
    }
    const before = document.activeElement;
    const element = nav.current;
    element?.focus();
    return () => {
      // Only when the focus is still in the drawer, or was dropped with what had it: choosing a
      // project moves it on itself.
      const now = document.activeElement;
      const dropped = now === null || now === document.body || element?.contains(now) === true;
      if (dropped && before instanceof HTMLElement && before.isConnected) {
        before.focus();
      }
    };
  }, [open]);

  // Escape closes the open drawer wherever the focus is (it is dropped on the page when what had
  // it goes, such as a project that was deleted), unless something answers the key first.
  const onClose = drawer?.onClose;
  useEffect(() => {
    if (!open || onClose === undefined) {
      return;
    }
    const onKeyDown = (event: globalThis.KeyboardEvent): void => {
      const answered = event.target instanceof Element && event.target.closest('input, textarea, [role="menu"], dialog') !== null;
      if (event.key === 'Escape' && !event.defaultPrevented && !answered) {
        onClose();
      }
    };
    document.addEventListener('keydown', onKeyDown);
    return () => {
      document.removeEventListener('keydown', onKeyDown);
    };
  }, [open, onClose]);

  return (
    <>
      {drawer?.open === true ? (
        <button type="button" className="studio-scrim" aria-label="Close the sidebar" tabIndex={-1} onClick={drawer.onClose} />
      ) : null}
      <nav
        ref={nav}
        className="studio-side"
        aria-label="Projects"
        data-drawer={drawer === null ? undefined : open ? 'open' : 'closed'}
        inert={drawer !== null && !open}
        tabIndex={drawer === null ? undefined : -1}
      >
        {children}
      </nav>
    </>
  );
}

/** The search over the projects: whether its field is open, what it holds, and how both change. */
interface ProjectSearch {
  /** Whether the field is shown, in place of the heading whose row holds the search. */
  open: boolean;
  /** What the field holds. */
  query: string;
  /** Opens the field. */
  onOpen: () => void;
  /** Replaces what the field holds. */
  onQuery: (query: string) => void;
  /** Closes the field and empties it, which puts the heading back. */
  onClose: () => void;
}

/** Props of {@link ListHead}. */
interface ListHeadProps {
  /** The list's name. */
  label: string;
  /** The search, for the list whose heading's row holds it. */
  search?: ProjectSearch | undefined;
}

/**
 * Renders the heading of a list of projects, and the search in its row for the list that holds it:
 * a quiet icon at the row's end, or, once pressed, the field in the heading's place.
 *
 * Closing the field from inside it (Escape, or its close button) hands the focus back to the icon,
 * so the keyboard stays where it was; leaving the field empty closes it without moving the focus.
 *
 * @param props The component's props.
 * @returns The heading's row.
 */
function ListHead({ label, search }: ListHeadProps) {
  const opener = useRef<HTMLButtonElement>(null);
  const handBack = useRef(false);
  const open = search?.open === true;
  useEffect(() => {
    if (!open && handBack.current) {
      handBack.current = false;
      opener.current?.focus();
    }
  }, [open]);

  if (search === undefined) {
    return <h2 className="section-label section-head">{label}</h2>;
  }
  if (!search.open) {
    return (
      <div className="section-head">
        <h2 className="section-label min-w-0 flex-1">{label}</h2>
        <button
          ref={opener}
          type="button"
          className="icon-btn icon-btn-sm -mr-1.5 text-faint"
          aria-label="Search projects"
          title="Search projects"
          onClick={search.onOpen}
        >
          <Search aria-hidden="true" />
        </button>
      </div>
    );
  }
  /** Closes the search and hands the focus back to the icon that opened it. */
  const close = (): void => {
    handBack.current = true;
    search.onClose();
  };
  return (
    <div className="relative mb-0.5 h-7" role="search">
      <Search
        className="pointer-events-none absolute top-1/2 left-2.5 size-3.5 -translate-y-1/2 text-faint"
        aria-hidden="true"
      />
      <input
        type="search"
        className="field field-sm h-7 px-8 max-lg:text-base"
        aria-label="Search projects"
        placeholder="Search projects"
        autoFocus
        value={search.query}
        onChange={(event) => {
          search.onQuery(event.target.value);
        }}
        onKeyDown={(event) => {
          if (event.key === 'Escape') {
            event.preventDefault();
            close();
          }
        }}
        onBlur={() => {
          if (search.query.trim() === '') {
            search.onClose();
          }
        }}
      />
      <button
        type="button"
        className="icon-btn icon-btn-sm absolute top-1/2 right-0.5 size-6 -translate-y-1/2"
        aria-label="Close the search"
        onClick={close}
      >
        <X aria-hidden="true" />
      </button>
    </div>
  );
}

/** Props of {@link ProjectLists}. */
interface ProjectListsProps extends SidebarProps {
  /** The pinned projects that match the search. */
  pinned: Project[];
  /** The other projects that match the search. */
  recent: Project[];
  /** The search over both lists. */
  search: ProjectSearch;
  /** Asks to delete a project. */
  onDelete: (project: Project) => void;
}

/**
 * Renders the project lists, or what stands in for them before they can be shown.
 *
 * @param props The component's props.
 * @returns The lists.
 */
function ProjectLists({ projects, pinned, recent, search, selectedId, onSelect, onDelete }: ProjectListsProps) {
  const now = useNow(true, 60_000);
  switch (projects.status) {
    case 'loading':
      return <Placeholder shape="rows" />;
    case 'missing':
      return (
        <p className="px-2 pt-2 text-sm leading-relaxed text-faint">
          Projects arrive with the studio&rsquo;s backend, which this server does not run yet.{' '}
          <a className="link" href="/app/?demo">
            See the demo
          </a>
          .
        </p>
      );
    case 'offline':
      return (
        <p className="px-2 pt-2 text-sm leading-relaxed text-faint">
          Your projects appear here once the control plane is connected.
        </p>
      );
    case 'failed':
      return (
        <div className="pt-1">
          <ErrorNotice error={projects.error} />
        </div>
      );
    case 'ready':
      break;
  }

  if (projects.list.length === 0) {
    return (
      <p className="px-2 pt-2 text-sm leading-relaxed text-faint">
        No projects yet. Start one and the agent opens the conversation.
      </p>
    );
  }
  const row = (project: Project, hidden = false) => (
    <ProjectRow
      key={project.id}
      project={project}
      active={project.id === selectedId}
      hidden={hidden}
      now={now}
      onSelect={onSelect}
      onDelete={onDelete}
      onRename={async (name) => {
        await projects.update(project.id, { name });
      }}
      onPin={async (pin) => {
        await projects.update(project.id, { pinned: pin });
      }}
      onMemory={async (memory) => {
        await projects.update(project.id, { memory });
      }}
    />
  );
  // The search's row is the Recent heading's, which is there whenever a project is not pinned.
  const recents = projects.list.some((project) => !project.pinned);
  // Nothing above that row may move while the person types in it, so there every pinned project
  // keeps its place and one the search does not match is hidden, not removed.
  const matching = new Set(pinned.map((project) => project.id));
  const pins = recents ? projects.list.filter((project) => project.pinned) : pinned;
  const none =
    search.query.trim() !== '' && pinned.length === 0 && recent.length === 0 ? (
      <p className="px-2 pt-1.5 text-sm text-faint">No project matches.</p>
    ) : null;
  return (
    <div className="grid grid-cols-1 gap-4">
      {pins.length === 0 && recents ? null : (
        <section aria-label="Pinned">
          <ListHead label="Pinned" search={recents ? undefined : search} />
          {recents ? null : none}
          <ul className="grid grid-cols-1 gap-0.5">{pins.map((project) => row(project, !matching.has(project.id)))}</ul>
        </section>
      )}
      {recents ? (
        <section aria-label="Recent">
          <ListHead label="Recent" search={search} />
          {none}
          <ul className="grid grid-cols-1 gap-0.5">{recent.map((project) => row(project))}</ul>
        </section>
      ) : null}
    </div>
  );
}

/** Props of {@link ProjectRow}. */
interface ProjectRowProps {
  /** The project. */
  project: Project;
  /** Whether it is the open one. */
  active: boolean;
  /** Whether the row keeps its place without being shown: a pinned project the search does not match. */
  hidden: boolean;
  /** The current time, for how long ago it changed. */
  now: number;
  /** Opens it. */
  onSelect: (id: string) => void;
  /** Asks to delete it. */
  onDelete: (project: Project) => void;
  /** Renames it. */
  onRename: (name: string) => Promise<void>;
  /** Pins or unpins it. */
  onPin: (pinned: boolean) => Promise<void>;
  /** Turns the use of the account's memory in it on or off. */
  onMemory: (memory: boolean) => Promise<void>;
}

/**
 * Renders one project of the list, with its menu, or the field that renames it.
 *
 * The menu pins, renames, and deletes the project, and, from a control plane that keeps the
 * account's memory (a project that reports `memory`), turns its use in the project on or off: off,
 * the agent there neither reads nor saves memory, no other session opens the project, and what was
 * learned in it is forgotten. A project from a control plane without memory
 * says nothing of it, and the menu offers nothing.
 *
 * @param props The component's props.
 * @returns The list item.
 */
function ProjectRow({ project, active, hidden, now, onSelect, onDelete, onRename, onPin, onMemory }: ProjectRowProps) {
  const [renaming, setRenaming] = useState(false);
  const [draft, setDraft] = useState(project.name);
  const [error, setError] = useState<unknown>(null);
  const settled = useRef(false);

  /** Saves the rename, once, whether Enter or leaving the field asked for it. */
  async function save(): Promise<void> {
    if (settled.current) {
      return;
    }
    settled.current = true;
    setRenaming(false);
    const name = draft.trim();
    if (name === '' || name === project.name) {
      return;
    }
    try {
      await onRename(name);
    } catch (failure) {
      setError(failure);
    }
  }

  /**
   * Saves on Enter and cancels on Escape.
   *
   * @param event The key press in the field.
   */
  function onKey(event: KeyboardEvent<HTMLInputElement>): void {
    if (event.key === 'Enter') {
      event.preventDefault();
      void save();
    } else if (event.key === 'Escape') {
      settled.current = true;
      setRenaming(false);
    }
  }

  return (
    <li className={hidden ? 'invisible' : undefined} aria-hidden={hidden ? true : undefined}>
      <div className="project-row" data-active={active}>
        <DisciplineIcon
          id={project.discipline}
          className={cx('size-3', active ? 'text-fg' : 'text-faint')}
        />
        {renaming ? (
          <input
            className="field field-sm h-7 min-w-0 flex-1 px-2"
            aria-label="Project name"
            maxLength={120}
            value={draft}
            autoFocus
            onChange={(event) => {
              setDraft(event.target.value);
            }}
            onKeyDown={onKey}
            onBlur={() => {
              void save();
            }}
          />
        ) : (
          <button
            type="button"
            className="min-w-0 flex-1 truncate text-left after:absolute after:inset-0 after:content-['']"
            aria-current={active ? 'page' : undefined}
            title={[project.name, disciplineName(project.discipline), project.format]
              .filter((part) => part !== '')
              .join(' · ')}
            onClick={() => {
              onSelect(project.id);
            }}
          >
            {project.name}
          </button>
        )}
        {renaming || active || !project.attention ? null : (
          <span
            role="img"
            aria-label={project.attention === 'input' ? 'Needs your answer' : 'New'}
            title={project.attention === 'input' ? 'Needs your answer' : 'New'}
            className={cx('size-1.5 flex-none rounded-full', project.attention === 'input' ? 'bg-warn' : 'bg-current')}
          />
        )}
        <span className="row-end">
          {renaming ? null : (
            <span className="row-time text-[0.6875rem] text-faint tabular-nums">{ago(project.updated_at, now)}</span>
          )}
          <span className="relative z-10">
            <Menu
              label={`Actions for ${project.name}`}
              trigger={<Ellipsis className="size-4" aria-hidden="true" />}
              triggerClassName="icon-btn icon-btn-sm row-menu"
              menuClassName={project.memory === undefined ? undefined : 'w-60'}
              items={[
                {
                  label: project.pinned ? 'Unpin' : 'Pin',
                  icon: project.pinned ? <PinOff aria-hidden="true" /> : <Pin aria-hidden="true" />,
                  onSelect: () => {
                    onPin(!project.pinned).catch(setError);
                  },
                },
                {
                  label: 'Rename',
                  icon: <Pencil aria-hidden="true" />,
                  onSelect: () => {
                    setDraft(project.name);
                    settled.current = false;
                    setRenaming(true);
                  },
                },
                ...(project.memory === undefined
                  ? []
                  : [
                      {
                        label: 'Use my memory in this project',
                        hint: 'Off keeps this project to itself, and forgets what was learned here.',
                        icon: <Brain aria-hidden="true" />,
                        checked: project.memory,
                        onSelect: () => {
                          onMemory(project.memory !== true).catch(setError);
                        },
                      },
                    ]),
                {
                  label: 'Delete',
                  icon: <Trash2 aria-hidden="true" />,
                  danger: true,
                  onSelect: () => {
                    onDelete(project);
                  },
                },
              ]}
            />
          </span>
        </span>
      </div>
      {error === null ? null : (
        <div className="mt-1 mb-2">
          <ErrorNotice error={error} />
        </div>
      )}
    </li>
  );
}

/** Props of {@link DeleteDialog}. */
interface DeleteDialogProps {
  /** The project to delete, or `null` while none is asked about. */
  project: Project | null;
  /** Closes the dialog. */
  onClose: () => void;
  /** Deletes a project. */
  onDelete: (id: string) => Promise<void>;
}

/**
 * Renders the question that confirms deleting a project.
 *
 * @param props The component's props.
 * @returns The dialog.
 */
function DeleteDialog({ project, onClose, onDelete }: DeleteDialogProps) {
  const titleId = useId();
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<unknown>(null);

  /** Deletes the project and closes the dialog, or shows why it could not. */
  async function confirm(): Promise<void> {
    if (project === null) {
      return;
    }
    setBusy(true);
    setError(null);
    try {
      await onDelete(project.id);
      onClose();
    } catch (failure) {
      setError(failure);
    } finally {
      setBusy(false);
    }
  }

  return (
    <Dialog open={project !== null} onClose={onClose} labelledBy={titleId}>
      <h2 id={titleId} className="pr-10 text-xl font-semibold tracking-tight">
        Delete {project?.name}?
      </h2>
      <p className="lede mt-2 text-sm">Its conversation, plan, and library go with it. This cannot be undone.</p>
      {error === null ? null : (
        <div className="mt-4">
          <ErrorNotice error={error} />
        </div>
      )}
      <div className="mt-6 flex justify-end gap-2">
        <button type="button" className="btn btn-quiet btn-sm" onClick={onClose}>
          Keep it
        </button>
        <button
          type="button"
          className="btn btn-danger btn-sm"
          disabled={busy}
          onClick={() => {
            void confirm();
          }}
        >
          {busy ? <span className="spinner" aria-hidden="true" /> : <Trash2 className="size-4" aria-hidden="true" />}
          Delete project
        </button>
      </div>
    </Dialog>
  );
}

/** Props of {@link LowBalance}. */
interface LowBalanceProps {
  /** The signed-in account, or `null` while it is not known. */
  me: Me | null;
  /** What the control plane can do, whose rates say when a balance is low. */
  health: Health | null;
}

/**
 * Renders a quiet line over the account while what it can spend (the week's allowance left and
 * its credits) is low: that it is, and the way to more credits. Nothing is drawn otherwise, and nothing about it is red: a low balance is news, not a
 * fault.
 *
 * @param props The component's props.
 * @returns The line, or nothing.
 */
function LowBalance({ me, health }: LowBalanceProps) {
  const way = useCreditsWay();
  if (way === null || me === null || !isLow(me, health)) {
    return null;
  }
  return (
    <div className="mb-1 flex items-center justify-between gap-2 px-2 py-1 text-xs text-muted">
      <span className="flex items-center gap-1.5">
        <span className="size-1.5 flex-none bg-muted" aria-hidden="true" />
        {isOut(me) ? 'Out of credits' : 'Low on credits'}
      </span>
      <button type="button" className="low-balance-action" onClick={way.open}>
        {way.label}
      </button>
    </div>
  );
}

/** Props of {@link AccountMenu}. */
interface AccountMenuProps extends SidebarProps {
  /** Whether the sidebar is a rail, where the account shows only its initial. */
  compact: boolean;
}

/**
 * Renders the account's row at the sidebar's foot: the account button and the short menu it opens,
 * and beside it the usage ring (`billing/UsageMeter.tsx`).
 *
 * The menu holds Settings, the credit balance (which opens Settings on Billing), the way to more
 * credits while what the account can spend is low, and signing out. Everything else that is the
 * person's to set is in Settings. The balance counts up with the celebration after a payment
 * (`billing/countUp.ts`).
 *
 * The button names the person by the name they gave themselves, or by their email address where
 * they gave none, followed by their plan's name where they have one. The week's use is the ring's
 * to show, so no number stands beside the name. A control plane without weekly allowances reports
 * no usage, and there the row shows the balance under the name instead, with no ring. Until the
 * account has loaded the ring stands as an empty track.
 *
 * @param props The component's props.
 * @returns The account's row.
 */
function AccountMenu(props: AccountMenuProps) {
  const { me, health, compact, onSettings } = props;
  const metered = me === null || me.usage !== undefined;
  const ring = metered ? (
    <UsageButton
      me={me}
      health={health}
      compact={compact}
      onSeeAll={() => {
        onSettings(BILLING.id);
      }}
    />
  ) : null;
  if (compact) {
    return (
      <div className="flex flex-col items-center gap-1">
        {ring}
        <AccountButton {...props} metered={metered} />
      </div>
    );
  }
  return (
    <div className="relative flex items-center gap-1">
      <div className="min-w-0 flex-1">
        <AccountButton {...props} metered={metered} />
      </div>
      {ring}
    </div>
  );
}

/** Props of {@link AccountButton}. */
interface AccountButtonProps extends AccountMenuProps {
  /** Whether the control plane reports usage, which the ring beside the button shows. */
  metered: boolean;
}

/**
 * Renders the account button and its menu.
 *
 * @param props The component's props.
 * @returns The button and its menu.
 */
function AccountButton({ me, health, email, compact, metered, onSettings, onSignOut }: AccountButtonProps) {
  const name = me?.name ?? '';
  const shown = name === '' ? email : name;
  const initial = shown.charAt(0) || '?';
  const counted = useCountedCredits();
  const way = useCreditsWay();
  const low = isLow(me, health) && way !== null;
  const balance = counted !== null ? creditCount(counted) : me === null ? '—' : creditCount(me.credits);
  const planName = me?.usage?.plan?.name ?? null;
  const avatar = (
    <span className="grid size-8 flex-none place-items-center rounded-md border border-line-strong bg-ink-700 text-[0.8125rem] font-semibold uppercase">
      {initial}
    </span>
  );
  return (
    <Menu
      label="Account"
      placement="above-start"
      menuClassName="w-56"
      triggerClassName={cx(
        'flex items-center gap-2.5 rounded-xl text-left transition-colors hover:bg-white/[0.05]',
        compact ? 'p-1' : 'w-full p-2',
      )}
      trigger={
        compact ? (
          avatar
        ) : (
          <>
            {avatar}
            {metered ? (
              <span className="flex min-w-0 flex-1 items-baseline gap-1.5 text-sm" title={email}>
                <span className="truncate font-medium">{shown || 'Your account'}</span>
                {planName === null ? null : (
                  <span className="flex-none text-muted">
                    <span aria-hidden="true">· </span>
                    {planName}
                  </span>
                )}
              </span>
            ) : (
              <span className="min-w-0 flex-1">
                <span className="block truncate text-sm font-medium" title={email}>
                  {shown || 'Your account'}
                </span>
                <span className="flex items-center gap-1 text-xs text-muted">
                  <Coins className="size-3 text-fg" aria-hidden="true" />
                  <span className="tabular-nums">{balance}</span> credits
                </span>
              </span>
            )}
          </>
        )
      }
      items={
        <>
          <button
            type="button"
            role="menuitem"
            className="menu-item"
            onClick={() => {
              onSettings();
            }}
          >
            <Settings aria-hidden="true" />
            Settings
          </button>
          <button
            type="button"
            role="menuitem"
            className="menu-item"
            aria-label={`${balance} credits. Open Billing`}
            onClick={() => {
              onSettings(BILLING.id);
            }}
          >
            <Coins aria-hidden="true" />
            <span className="min-w-0 flex-1">
              <span className="font-semibold tabular-nums">{balance}</span> credits
            </span>
          </button>
          {low ? (
            <button type="button" role="menuitem" className="menu-item" onClick={way.open}>
              <Sparkles aria-hidden="true" />
              {way.label}
            </button>
          ) : null}
          <button type="button" role="menuitem" className="menu-item" onClick={onSignOut}>
            <LogOut aria-hidden="true" />
            Sign out
          </button>
        </>
      }
    />
  );
}
