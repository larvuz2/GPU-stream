/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * What the project's agent works with, in the Environment panel under the engines and the
 * repositories: its connectors.
 *
 * The connectors are the control plane's answer for the project (`GET
 * /v1/projects/{pid}/environment`). Each is a row of a small icon, which says what it is for, and
 * its name; what it gives the agent is the row's title. Moody's own tools, the generation models
 * and the outside data tools the control plane serves, are one connector named for the brand,
 * marked with its eyes (`BrandMark`). One the agent cannot use yet, which the person connects or
 * this server has off, reads dimmer, and its name for assistive technology says which. Pressing any
 * of them opens Settings on Connections, where the accounts the studio works with are managed and
 * Moody's card lists everything its tools do. Nothing is drawn while the answer is on its way, and a control plane that does
 * not serve the route shows no connectors.
 *
 * The tools the person answered "always allow" for in an approval (the project's `permissions`)
 * are not listed here: the answer holds for the project, and the panel stays on what the agent
 * works with.
 *
 * The connectors are a section that folds (`FoldSection.tsx`).
 * @module
 */
import { FolderGit2, Globe, KeyRound, Plug, Sparkles, Wrench, type LucideIcon } from 'lucide-react';
import type { ConnectorKind, ConnectorState, Environment } from '../lib/api';
import { BrandMark } from '../components/Brand';
import { FoldSection } from './FoldSection';
import { GitHubMark } from './Menu';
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
  /** Opens Settings on Connections. */
  onConnections: () => void;
}

/**
 * Renders the agent's connectors.
 *
 * @param props The component's props.
 * @returns The section, or nothing while there are no connectors to show.
 */
export function AgentEnvironment({ environment, status, onConnections }: AgentEnvironmentProps) {
  const connectors = status === 'failed' || (environment !== null && environment.connectors.length > 0);
  if (!connectors) {
    return null;
  }
  return (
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
                  {connector.id === 'github' ? (
                    <GitHubMark className="size-4" />
                  ) : connector.id === 'moody' ? (
                    <BrandMark />
                  ) : (
                    <Icon aria-hidden="true" />
                  )}
                  <span className="min-w-0 flex-1 truncate">{connector.name}</span>
                </button>
              </li>
            );
          })}
        </ul>
      )}
    </FoldSection>
  );
}
