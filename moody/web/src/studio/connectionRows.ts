/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * What the connect dialog's first step lists, apart from the page that draws it (`Connections.tsx`):
 * four sections of services, and for each service whether it can be connected here, what its button
 * does, and how many of its accounts the project has.
 *
 * The services Moody connects are the catalog's (`socials` and `ads` in `catalog.json`), in its
 * order, and whether one can be connected is asked of the server at every reading, never written
 * here: a network can be where this dialog has a step for it and the server reports a way to connect
 * it (`Health.socials`; before the server answers, where the catalog says it is `available`), and an
 * ad platform where the server connects it through the ads service and ads are for the person
 * (`adWaysFor`).
 *
 * The services Moody only announces are {@link ANNOUNCED}, the one place that names them. They are
 * not the catalog's: the control plane reads the same file, holds its ad platforms to those it
 * connects, and has no use for a name this dialog alone shows. One leaves this list for the catalog
 * with the code that connects it.
 *
 * A service with accounts in the project offers what its network allows. A project has many Discord
 * channels and ad accounts, so those say "Add another"; it has one account of a hosted network, which
 * signing in as someone else replaces, so those say "Change account". Where the network asks for one
 * to be signed in to again, the button says "Reconnect", and opens the step that says so. A service
 * whose accounts were connected while it could be, and cannot be now, still says they are there, and
 * offers nothing.
 * @module
 */
import {
  isAdPlatform,
  isHostedNetwork,
  type AdAccount,
  type AdPlatform,
  type Health,
  type HostedNetwork,
  type Social,
  type SocialWay,
} from '../lib/api';
import { adPlatforms, catalog, type AdPlatformEntry, type SocialNetwork } from '../lib/catalog';
import type { Connectable } from './brandTiles';

/** The network with a step of its own. */
export const DISCORD = 'discord';

/** The way the networks of the hosted sign-in page are connected. */
const HOSTED_WAY = 'upload-post';

/** The way the ads service connects an ad platform, as `Health.ads` names it. */
const ADS_WAY = 'pipeboard';

/** Where the connect dialog opens, and the step it shows. */
export type ConnectStart =
  /** Everything there is to connect; the service whose step the person came back from, by its identifier, takes the focus. */
  | { step: 'networks'; left?: Connectable }
  /** Discord's way in, saying where it was left that the last attempt did not connect. */
  | { step: 'discord'; failed: boolean }
  /** A hosted network's way in, to connect an account or to sign in to one again. */
  | { step: 'hosted'; network: HostedNetwork; reconnect: boolean }
  /** An ad platform's way in, to connect its accounts or to sign in to them again. */
  | { step: 'ad'; platform: AdPlatform; reconnect: boolean }
  /** A social connected, by its identifier. */
  | { step: 'connected'; id: string };

/** A service's button: what it says, and the step it opens. */
export interface ConnectAction {
  /** What it connects, which its colors are named by. */
  service: Connectable;
  /** What it says. */
  label: string;
  /** The step it opens. */
  start: ConnectStart;
}

/** One service, as its row shows it. */
export interface ConnectionRow {
  /** Its identifier, unlike any other row's. */
  id: string;
  /** The identifier of its mark (`brandTiles.ts`). */
  mark: string;
  /** Its name. */
  name: string;
  /** What of it is connected, in a few words. */
  detail: string;
  /** Its button, or `null` where it cannot be connected here. */
  action: ConnectAction | null;
  /** Why there is no button, where there is none and nothing of it is connected: that it is to come. */
  waiting: string | null;
  /** How many of its accounts the project has. */
  connected: number;
  /** Whether one of those needs signing in to again. */
  lapsed: boolean;
  /** Whether connecting it opens another tab. */
  opensTab: boolean;
}

/** One kind of service. */
export interface ConnectionSection {
  /** Its identifier. */
  id: string;
  /** Its name, as its chip and its heading say it. */
  title: string;
  /** Its services, in order. */
  rows: ConnectionRow[];
}

/** What the rows depend on. */
export interface Reach {
  /** What the control plane can do, or `null` until it answers. */
  health: Pick<Health, 'socials'> | null;
  /** The ways the person can connect each ad platform (`adWaysFor`). */
  adWays: Health['ads'];
  /** The project's socials. */
  socials: readonly Pick<Social, 'network' | 'needs_reconnect'>[];
  /** The project's ad accounts. */
  adAccounts: readonly Pick<AdAccount, 'platform' | 'needs_reconnect'>[];
}

/** What of each of the catalog's services is connected, by its identifier. */
const DETAILS: Readonly<Record<string, string>> = {
  discord: 'A channel in your server',
  youtube: 'Your channel',
  tiktok: 'Your account',
  instagram: 'Business or Creator account',
  x: 'Your account',
  linkedin: 'Profiles and company pages',
  facebook: 'Pages',
  threads: 'Your profile',
  bluesky: 'Your profile',
  meta: 'Facebook and Instagram campaigns',
  google: 'Search, YouTube, and Display campaigns',
};

/** A service that is only announced: nothing in Moody connects it yet. */
type Announced = Pick<ConnectionRow, 'id' | 'mark' | 'name' | 'detail'>;

/** Every service that is only announced, by its section, in order. */
const ANNOUNCED = {
  ads: [
    { id: 'tiktok-ads', mark: 'tiktok', name: 'TikTok Ads', detail: 'TikTok Ads Manager' },
    { id: 'linkedin-ads', mark: 'linkedin', name: 'LinkedIn Ads', detail: 'LinkedIn Campaign Manager' },
    { id: 'pinterest-ads', mark: 'pinterest', name: 'Pinterest Ads', detail: 'Pinterest Ads Manager' },
    { id: 'snapchat-ads', mark: 'snapchat', name: 'Snapchat Ads', detail: 'Snapchat Ads Manager' },
    { id: 'reddit-ads', mark: 'reddit', name: 'Reddit Ads', detail: 'Reddit Ads Manager' },
    { id: 'microsoft-ads', mark: 'microsoft', name: 'Microsoft Ads', detail: 'Microsoft Advertising' },
    { id: 'amazon-ads', mark: 'amazon', name: 'Amazon Ads', detail: 'Sponsored ads on Amazon' },
  ],
  analytics: [
    { id: 'google-analytics', mark: 'google-analytics', name: 'Google Analytics', detail: 'Website and app traffic' },
    {
      id: 'google-search-console',
      mark: 'google-search-console',
      name: 'Google Search Console',
      detail: 'Your site in Google Search',
    },
    { id: 'google-merchant-center', mark: 'google', name: 'Google Merchant Center', detail: 'Your products on Google' },
  ],
  assets: [
    { id: 'google-drive', mark: 'google-drive', name: 'Google Drive', detail: 'Files and folders' },
    { id: 'dropbox', mark: 'dropbox', name: 'Dropbox', detail: 'Files and folders' },
  ],
} as const satisfies Record<string, readonly Announced[]>;

/** What a service that is not connected here yet says in place of its button. */
const SOON = 'Soon';

/**
 * The ways this server connects a network.
 *
 * @param health What the control plane can do, or `null` until it answers.
 * @param network The network's identifier.
 * @returns The ways, none where the server reports none, or `null` while that is unknown.
 */
export function waysOf(health: Pick<Health, 'socials'> | null, network: string): readonly SocialWay[] | null {
  if (health === null) {
    return null;
  }
  const ways = Object.hasOwn(health.socials, network) ? health.socials[network] : undefined;
  return ways ?? [];
}

/**
 * Whether a network can be connected here: one the dialog has a step for, that the server connects
 * a way that step takes, or, while its health is unknown, that the catalog offers.
 *
 * The server's word comes first, so a network it offers is open even where the catalog served with
 * this page still announces it as coming.
 *
 * @param network The network.
 * @param health What the control plane can do.
 * @returns The network, where it can be connected, else `null`.
 */
function openNetwork(network: SocialNetwork, health: Reach['health']): typeof DISCORD | HostedNetwork | null {
  const id = network.id;
  if (!isHostedNetwork(id) && id !== DISCORD) {
    return null;
  }
  const ways = waysOf(health, id);
  const open = ways === null ? network.status === 'available' : id === DISCORD ? ways.length > 0 : ways.includes(HOSTED_WAY);
  return open ? id : null;
}

/**
 * Whether an ad platform can be connected here: one the dialog has a step for, that the person can
 * connect through the ads service.
 *
 * @param platform The catalog's platform.
 * @param adWays The ways the person can connect each ad platform.
 * @returns The platform, where it can be connected, else `null`.
 */
function openPlatform(platform: AdPlatformEntry, adWays: Health['ads']): AdPlatform | null {
  const id = platform.id;
  if (!isAdPlatform(id)) {
    return null;
  }
  const ways = Object.hasOwn(adWays, id) ? adWays[id] : undefined;
  return ways?.includes(ADS_WAY) === true ? id : null;
}

/**
 * What a service's button says.
 *
 * @param connected How many of its accounts the project has.
 * @param lapsed Whether one needs signing in to again.
 * @param more What it says beside accounts that work.
 * @returns The words.
 */
function actionLabel(connected: number, lapsed: boolean, more: string): string {
  if (lapsed) {
    return 'Reconnect';
  }
  return connected === 0 ? 'Connect' : more;
}

/**
 * The row of one of the catalog's networks.
 *
 * @param network The network.
 * @param reach What it depends on.
 * @returns The row.
 */
function networkRow(network: SocialNetwork, { health, socials }: Reach): ConnectionRow {
  const mine = socials.filter((social) => social.network === network.id);
  const lapsed = mine.some((social) => social.needs_reconnect === true);
  const open = openNetwork(network, health);
  let action: ConnectAction | null = null;
  if (open === DISCORD) {
    action = {
      service: open,
      label: actionLabel(mine.length, false, 'Add another'),
      start: { step: 'discord', failed: false },
    };
  } else if (open !== null) {
    action = {
      service: open,
      label: actionLabel(mine.length, lapsed, 'Change account'),
      start: { step: 'hosted', network: open, reconnect: lapsed },
    };
  }
  return {
    id: network.id,
    mark: network.id,
    name: network.name,
    detail: DETAILS[network.id] ?? '',
    action,
    waiting: action !== null || mine.length > 0 ? null : network.status === 'available' ? 'Not here yet' : SOON,
    connected: mine.length,
    lapsed,
    opensTab: false,
  };
}

/**
 * The row of one of the catalog's ad platforms.
 *
 * @param platform The platform.
 * @param reach What it depends on.
 * @returns The row.
 */
function platformRow(platform: AdPlatformEntry, { adWays, adAccounts }: Reach): ConnectionRow {
  const mine = adAccounts.filter((account) => account.platform === platform.id);
  const lapsed = mine.some((account) => account.needs_reconnect);
  const open = openPlatform(platform, adWays);
  return {
    id: platform.id,
    mark: platform.id,
    name: platform.name,
    detail: DETAILS[platform.id] ?? '',
    action:
      open === null
        ? null
        : {
            service: open,
            label: actionLabel(mine.length, lapsed, 'Add another'),
            start: { step: 'ad', platform: open, reconnect: lapsed },
          },
    waiting: open !== null || mine.length > 0 ? null : SOON,
    connected: mine.length,
    lapsed,
    opensTab: open !== null,
  };
}

/**
 * The row of a service that is only announced.
 *
 * @param service The service.
 * @returns The row, which offers nothing.
 */
function announcedRow(service: Announced): ConnectionRow {
  return { ...service, action: null, waiting: SOON, connected: 0, lapsed: false, opensTab: false };
}

/**
 * Every section of the connect dialog's first step.
 *
 * @param reach What the control plane, the person's account, and the project say.
 * @returns The sections, in order.
 */
export function connectionSections(reach: Reach): ConnectionSection[] {
  return [
    { id: 'socials', title: 'Socials', rows: catalog.socials.map((network) => networkRow(network, reach)) },
    {
      id: 'ads',
      title: 'Ad platforms',
      rows: [...adPlatforms.map((platform) => platformRow(platform, reach)), ...ANNOUNCED.ads.map(announcedRow)],
    },
    { id: 'analytics', title: 'Analytics and commerce', rows: ANNOUNCED.analytics.map(announcedRow) },
    { id: 'assets', title: 'Creative assets', rows: ANNOUNCED.assets.map(announcedRow) },
  ];
}
