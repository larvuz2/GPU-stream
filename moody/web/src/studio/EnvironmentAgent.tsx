/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * What the project's agent works with, in the Environment panel under the engines and the
 * repositories: its connectors, and the tools the person lets it run without asking.
 *
 * The connectors are the control plane's answer for the project (`GET
 * /v1/projects/{pid}/environment`). Each is a row of a small icon, which says what it is for, and
 * its name; what it gives the agent is the row's title. One the agent cannot use yet, which the
 * person connects or this server has off, reads dimmer, and its name for assistive technology says
 * which. Pressing any of them opens Settings on Connections, where the accounts the studio works
 * with are managed. Nothing is drawn while the answer is on its way, and a control plane that does
 * not serve the route shows no connectors, as it showed none before.
 *
 * The last is the project's own `permissions`: each tool the person answered "always allow" for in
 * an approval, with "Ask again" where the pointer or the keyboard is, after which the agent asks
 * again. The section shows only while there are any.
 *
 * Each is a section that folds (`FoldSection.tsx`).
 * @module
 */
import { useState } from 'react';
import { FolderGit2, Globe, KeyRound, Plug, ShieldCheck, Sparkles, Wrench, type LucideIcon } from 'lucide-react';
import { ALWAYS, type ConnectorKind, type ConnectorState, type Environment } from '../lib/api';
import { FoldSection } from './FoldSection';
import { GitHubMark } from './Menu';
import { ErrorNotice } from './Notice';
import type { Availability } from './useAccount';

/** The icon that says what each kind of connector is for. */
const KIND_ICONS: Readonly<Record<ConnectorKind, LucideIcon>> = {
  generation: Sparkles,
  repository: FolderGit2,
  search: Globe,
  tools: Wrench,
  license: KeyRound,
  mcp: Plug,
};

/** What a connector's name adds for assistive technology in each state the agent cannot use it in. */
const UNUSABLE: Readonly<Partial<Record<ConnectorState, string>>> = {
  available: 'not connected',
  off: 'off on this server',
};

/** Props of {@link AgentEnvironment}. */
interface AgentEnvironmentProps {
  /** What the control plane says the agent works with, or `null` until it has answered. */
  environment: Environment | null;
  /** How far that has come. */
  status: Availability;
  /** The project's kept answers, by tool name. */
  permissions: Readonly<Record<string, string>>;
  /** Takes back the person's "always allow" for a tool. */
  onRevoke: (tool: string) => Promise<void>;
  /** Opens Settings on Connections. */
  onConnections: () => void;
}

/**
 * Renders the agent's connectors, and the tools it may run without asking.
 *
 * @param props The component's props.
 * @returns The sections.
 */
export function AgentEnvironment({ environment, status, permissions, onRevoke, onConnections }: AgentEnvironmentProps) {
  const allowed = Object.entries(permissions)
    .filter(([, answer]) => answer === ALWAYS)
    .map(([tool]) => tool)
    .sort();
  const connectors = status === 'failed' || (environment !== null && environment.connectors.length > 0);
  return (
    <>
      {!connectors ? null : (
        <FoldSection id="environment.connectors" label="Connectors">
          {environment === null || status === 'failed' ? (
            <p className="env-note text-bad">Could not read what the agent is connected to.</p>
          ) : (
            <ul aria-label="Connectors">
              {environment.connectors.map((connector) => {
                const Icon = KIND_ICONS[connector.kind];
                const unusable = UNUSABLE[connector.state];
                return (
                  <li key={connector.id}>
                    <button
                      type="button"
                      className="env-main w-full"
                      data-dim={unusable === undefined ? undefined : 'true'}
                      aria-label={unusable === undefined ? connector.name : `${connector.name}, ${unusable}`}
                      title={connector.detail}
                      onClick={onConnections}
                    >
                      {connector.id === 'github' ? <GitHubMark className="size-4" /> : <Icon aria-hidden="true" />}
                      <span className="min-w-0 flex-1 truncate">{connector.name}</span>
                    </button>
                  </li>
                );
              })}
            </ul>
          )}
        </FoldSection>
      )}
      {allowed.length === 0 ? null : (
        <FoldSection id="environment.allowed" label="Always allowed">
          <ul aria-label="Always allowed">
            {allowed.map((tool) => (
              <Permission key={tool} tool={tool} onRevoke={onRevoke} />
            ))}
          </ul>
        </FoldSection>
      )}
    </>
  );
}

/**
 * A tool's name in words: `engine_start` reads "Engine start".
 *
 * @param tool The tool's name.
 * @returns The name with its separators as spaces and its first letter raised.
 */
function toolTitle(tool: string): string {
  const words = tool.replaceAll(/[_-]+/g, ' ').trim();
  return words.charAt(0).toUpperCase() + words.slice(1);
}

/** Props of {@link Permission}. */
interface PermissionProps {
  /** The tool the person always allows. */
  tool: string;
  /** Takes that back. */
  onRevoke: (tool: string) => Promise<void>;
}

/**
 * Renders one tool the agent may run without asking, with the button that takes that back.
 *
 * @param props The component's props.
 * @returns The list item.
 */
function Permission({ tool, onRevoke }: PermissionProps) {
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<unknown>(null);

  /** Takes the answer back, after which the row goes with the project's next reading. */
  async function revoke(): Promise<void> {
    setBusy(true);
    setError(null);
    try {
      await onRevoke(tool);
    } catch (failure) {
      setError(failure);
      setBusy(false);
    }
  }

  return (
    <li>
      <div className="env-line">
        <span className="env-main" title={tool}>
          <ShieldCheck aria-hidden="true" />
          <span className="min-w-0 flex-1 truncate">{toolTitle(tool)}</span>
        </span>
        <span className="env-end">
          <span className="env-actions" data-shown={busy ? 'true' : undefined}>
            <button
              type="button"
              className="btn btn-quiet btn-sm h-7 px-2 text-xs"
              disabled={busy}
              aria-label={`Ask again before ${toolTitle(tool)}`}
              title="The agent asks before this tool again"
              onClick={() => {
                void revoke();
              }}
            >
              {busy ? <span className="spinner size-3" aria-hidden="true" /> : null}
              Ask again
            </button>
          </span>
        </span>
      </div>
      {error === null ? null : (
        <div className="mt-1.5">
          <ErrorNotice error={error} />
        </div>
      )}
    </li>
  );
}
