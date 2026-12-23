/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * The dialog that connects a social, one step at a time: the networks, the chosen network's way
 * in, and the social it connected.
 *
 * Where the person connected channels or accounts in their other projects that this one has none
 * like, the first step opens with them (`socials.elsewhere`, read as the step shows, with nothing
 * drawn until they are there): a row each with the network's mark, the channel's or the account's
 * name (and a Discord channel's server, where Discord named it), and an Add that adds a Discord
 * channel at once, or, for an account of a hosted network, a Sign in that leaves for that
 * network's page for this project, since its sign-in is its own project's. Add all adds every
 * channel in one press. What is added leaves the rows and shows in the Socials panel at once, and a
 * line says so; the networks follow under "Or connect another".
 *
 * The networks are the catalog's (`socials` in `catalog.json`), in its order, each a tile with its
 * mark and name (`.discipline-card`). A
 * network can be chosen where this dialog has a step for it and the server reports a way to
 * connect it (`Health.socials`; before the server answers, where the catalog says it is
 * `available`); any other is dimmed and says "Soon", or that it is not here yet where the catalog
 * has it available. Discord has a step of its own, and Instagram, TikTok, YouTube, and X
 * ({@link HostedNetwork}) share one.
 *
 * Their step is as small as it can be: the network's mark, one sentence of what happens, the one
 * requirement that stops people where there is one (Instagram posts only from a Business or
 * Creator account), and one button that leaves for the network's sign-in page
 * (`connectHosted`), which comes back to the studio; the Socials panel finishes that return. The
 * same step reconnects an account its network stopped taking posts from.
 *
 * Under the networks is the Ads group: the catalog's ad platforms (`ads` in `catalog.json`; none
 * where it lists none), Meta Ads and Google Ads, each a tile that can be chosen where the server
 * connects it through the ads service (`Health.ads` naming `pipeboard`) and ads are for the person
 * (`adWaysFor`), and says "Soon" otherwise, as it does until both are known.
 * A platform's step is the same hosted step (`HostedWay`), saying in plain words what the person
 * is agreeing to: they sign in with Facebook or Google on a secure page Pipeboard runs, Moody never
 * sees their password, the agent asks before it changes a campaign or spends money, and the spend is
 * billed by Meta or Google to their own ad account. Its button opens that page in another tab, and
 * the step then waits there (`useAdConnect.ts`): it says to finish in the other tab, with a button to
 * press once done, checks by itself once as the person comes back, and ends on the account
 * connected, on nothing new found, or on the server's reason it could not look (`AdArrival.tsx`).
 * Closing the dialog leaves the wait to the Socials panel, and opening the platform's step again
 * takes it up.
 *
 * Discord's step offers what the server can do (`Health.socials`). Where it has a Discord
 * application (`oauth`), one button sends the person to Discord's own page, where they pick a server
 * and a channel and Moody gets to post there and nowhere else; a quiet "Paste a webhook instead"
 * unfolds the manual steps under it. Without one, the manual steps are the step: three numbered
 * lines that lead to a channel's webhook in Discord, the field its address is pasted into, and an
 * optional name. What the control plane refuses shows under the fields. Discord's page comes back to
 * the studio, which opens this dialog again on what it came to (`SocialsPanel.tsx`): the social
 * connected, or Discord's step with a line saying it did not connect.
 *
 * The last step says the social is connected and that this project's agent posts there, and no
 * other project's, with its name to change (saved as the field is left, or on Enter, or on Done), a
 * test that posts a line to a Discord channel (an account of the other networks takes none), and
 * Done. Pressing a social's row in the panel opens the
 * dialog there too.
 *
 * Each step puts the focus on its main control as it shows: the first network, Discord's button or
 * the webhook's field, and Done, which is also what a social no longer among the project's offers.
 * The dialog is drawn at the end of the page rather than inside the panel, so it shows whatever the
 * right column is doing: folded away, or behind the conversation on a narrow screen.
 * @module
 */
import { useCallback, useEffect, useId, useRef, useState, type ReactNode, type RefObject, type SubmitEvent } from 'react';
import { createPortal } from 'react-dom';
import { ArrowLeft, Check, ChevronDown, Plus, Send } from 'lucide-react';
import { Dialog } from '../components/Dialog';
import {
  ApiError,
  isAdPlatform,
  isHostedNetwork,
  type AdPlatform,
  SOCIAL_NAME_LIMIT,
  type Health,
  type HostedNetwork,
  type Social,
  type SocialOffer,
  type SocialTest,
  type SocialWay,
} from '../lib/api';
import {
  adPlatforms,
  brand,
  catalog,
  findAdPlatform,
  findSocialNetwork,
  type AdPlatformEntry,
  type SocialNetwork,
} from '../lib/catalog';
import { cx } from '../lib/cx';
import { ErrorNotice, Notice } from './Notice';
import { AdArrivalStep } from './AdArrival';
import { ADS_SERVICE } from './adConnect';
import { SocialMark } from './SocialMarks';
import { copyable, offerLines, withoutAdded } from './socialOffers';
import type { AdConnect } from './useAdConnect';
import { postsAs, type Socials } from './useSocials';

/** The network with a step of its own. */
const DISCORD = 'discord';

/** The way the networks of the hosted sign-in page are connected. */
const HOSTED_WAY = 'upload-post';

/** The way the ads service connects an ad platform, as `Health.ads` names it. */
const ADS_WAY = 'pipeboard';

/** For each ad platform, what the person signs in with on the ads service's page, and who bills the spend. */
const AD_SIGN_IN: Readonly<Record<AdPlatform, { with: string; biller: string }>> = {
  meta: { with: 'Facebook', biller: 'Meta' },
  google: { with: 'Google', biller: 'Google' },
};

/** What stops people connecting a hosted network, said before they leave for it, where something does. */
const HOSTED_REQUIREMENT: Readonly<Partial<Record<HostedNetwork, string>>> = {
  instagram: 'Needs an Instagram Business or Creator account (switching is free in Instagram’s settings).',
};

/** Where the dialog opens, and the step it shows. */
export type ConnectStart =
  /** The networks to choose from. */
  | { step: 'networks' }
  /** Discord's way in, saying where it was left that the last attempt did not connect. */
  | { step: 'discord'; failed: boolean }
  /** A hosted network's way in, to connect an account or to sign in to one again. */
  | { step: 'hosted'; network: HostedNetwork; reconnect: boolean }
  /** An ad platform's way in, to connect its accounts or to sign in to them again. */
  | { step: 'ad'; platform: AdPlatform; reconnect: boolean }
  /** A social connected, by its identifier. */
  | { step: 'connected'; id: string };

/** Props of {@link ConnectSocialDialog}. */
interface ConnectSocialDialogProps {
  /** Where the dialog opens, or `null` while it is closed. */
  start: ConnectStart | null;
  /** Closes it. */
  onClose: () => void;
  /** The project's socials, which a step connects to and reads. */
  socials: Socials;
  /** The connecting of an ad platform, which a platform's step begins and waits on. */
  adConnect: AdConnect;
  /** What the control plane can do, or `null` until it answers, when only the manual steps are offered. */
  health: Health | null;
  /** The ways the person can connect each ad platform (`adWaysFor`). */
  adWays: Health['ads'];
}

/**
 * Renders the dialog at the end of the page.
 *
 * @param props The component's props.
 * @returns The dialog, in a portal.
 */
export function ConnectSocialDialog({ start, onClose, socials, adConnect, health, adWays }: ConnectSocialDialogProps) {
  const titleId = useId();
  return createPortal(
    <Dialog open={start !== null} onClose={onClose} labelledBy={titleId}>
      {start === null ? null : (
        <Steps
          titleId={titleId}
          start={start}
          socials={socials}
          adConnect={adConnect}
          health={health}
          adWays={adWays}
          onDone={onClose}
        />
      )}
    </Dialog>,
    document.body,
  );
}

/**
 * Puts the focus on a control once the dialog has settled: the dialog focuses its own first control
 * as it opens, after the step's content has mounted.
 *
 * @param target The control.
 * @param when Whether to, for a step that takes the focus only in some of its forms.
 */
function useFirstFocus(target: RefObject<HTMLElement | null>, when = true): void {
  useEffect(() => {
    if (!when) {
      return;
    }
    const frame = window.requestAnimationFrame(() => {
      target.current?.focus();
    });
    return () => {
      window.cancelAnimationFrame(frame);
    };
  }, [target, when]);
}

/**
 * The ways this server connects a network.
 *
 * @param health What the control plane can do, or `null` until it answers.
 * @param network The network's identifier.
 * @returns The ways, none where the server reports none, or `null` while that is unknown.
 */
function waysOf(health: Health | null, network: string): readonly SocialWay[] | null {
  if (health === null) {
    return null;
  }
  const ways = Object.hasOwn(health.socials, network) ? health.socials[network] : undefined;
  return ways ?? [];
}

/** Props of {@link Steps}. */
interface StepsProps {
  /** The `id` the dialog is titled by, which each step's heading takes. */
  titleId: string;
  /** The step the dialog opened on. */
  start: ConnectStart;
  /** The project's socials. */
  socials: Socials;
  /** The connecting of an ad platform. */
  adConnect: AdConnect;
  /** What the control plane can do. */
  health: Health | null;
  /** The ways the person can connect each ad platform. */
  adWays: Health['ads'];
  /** Closes the dialog. */
  onDone: () => void;
}

/**
 * Renders the step the dialog is on, from the one it opened on.
 *
 * @param props The component's props.
 * @returns The step.
 */
function Steps({ titleId, start, socials, adConnect, health, adWays, onDone }: StepsProps) {
  const [step, setStep] = useState<ConnectStart>(start);
  if (step.step === 'networks') {
    return (
      <Networks
        titleId={titleId}
        health={health}
        adWays={adWays}
        socials={socials}
        onPick={(network) => {
          setStep(isHostedNetwork(network) ? { step: 'hosted', network, reconnect: false } : { step: 'discord', failed: false });
        }}
        onPickAd={(platform) => {
          setStep({ step: 'ad', platform, reconnect: false });
        }}
      />
    );
  }
  if (step.step === 'ad') {
    return (
      <AdStep
        titleId={titleId}
        platform={step.platform}
        reconnect={step.reconnect}
        connect={adConnect}
        onDone={onDone}
        onBack={
          step.reconnect
            ? undefined
            : () => {
                setStep({ step: 'networks' });
              }
        }
      />
    );
  }
  if (step.step === 'hosted') {
    return (
      <HostedStep
        titleId={titleId}
        network={step.network}
        reconnect={step.reconnect}
        socials={socials}
        onBack={
          step.reconnect
            ? undefined
            : () => {
                setStep({ step: 'networks' });
              }
        }
      />
    );
  }
  if (step.step === 'discord') {
    return (
      <DiscordStep
        titleId={titleId}
        ways={waysOf(health, DISCORD)}
        failed={step.failed}
        socials={socials}
        onBack={() => {
          setStep({ step: 'networks' });
        }}
        onConnected={(social) => {
          setStep({ step: 'connected', id: social.id });
        }}
      />
    );
  }
  const social = socials.list.find((one) => one.id === step.id);
  if (social === undefined) {
    return <Missing titleId={titleId} loading={socials.availability === 'loading'} onDone={onDone} />;
  }
  return <Connected titleId={titleId} social={social} socials={socials} onDone={onDone} />;
}

/**
 * Whether a network can be chosen here: one this dialog has a step for, that the server connects
 * a way that step takes, or, while its health is unknown, that the catalog offers.
 *
 * The server's word comes first, so a network it offers is open even where the catalog served with
 * this page still announces it as coming.
 *
 * @param network The network.
 * @param health What the control plane can do.
 * @returns Whether its tile can be chosen.
 */
function connectable(network: SocialNetwork, health: Health | null): boolean {
  const hosted = isHostedNetwork(network.id);
  if (!hosted && network.id !== DISCORD) {
    return false;
  }
  const ways = waysOf(health, network.id);
  if (ways === null) {
    return network.status === 'available';
  }
  return hosted ? ways.includes(HOSTED_WAY) : ways.length > 0;
}

/** Props of {@link Networks}. */
interface NetworksProps {
  /** The `id` the heading takes. */
  titleId: string;
  /** What the control plane can do. */
  health: Health | null;
  /** The ways the person can connect each ad platform. */
  adWays: Health['ads'];
  /** The project's socials, which the channels and accounts of the person's other projects are added to. */
  socials: Socials;
  /** Goes on to the step of the network chosen, by its identifier. */
  onPick: (network: string) => void;
  /** Goes on to the step of the ad platform chosen. */
  onPickAd: (platform: AdPlatform) => void;
}

/**
 * Whether an ad platform can be chosen here: one this page connects, that the person can connect
 * through the ads service.
 *
 * @param platform The catalog's platform.
 * @param adWays The ways the person can connect each ad platform.
 * @returns The platform, where its tile can be chosen, else `null`.
 */
function adConnectable(platform: AdPlatformEntry, adWays: Health['ads']): AdPlatform | null {
  const id = platform.id;
  if (!isAdPlatform(id)) {
    return null;
  }
  const ways = Object.hasOwn(adWays, id) ? adWays[id] : undefined;
  return ways?.includes(ADS_WAY) === true ? id : null;
}

/**
 * Renders the networks as a grid of tiles, and the ad platforms under them.
 *
 * @param props The component's props.
 * @returns The step.
 */
function Networks({ titleId, health, adWays, socials, onPick, onPickAd }: NetworksProps) {
  const first = useRef<HTMLButtonElement>(null);
  const adsTitleId = useId();
  const othersTitleId = useId();
  useFirstFocus(first);
  const [offers, setOffers] = useState<SocialOffer[]>([]);
  const { elsewhere } = socials;
  useEffect(() => {
    let current = true;
    // A list that cannot be read leaves the step as it was without one.
    elsewhere().then(
      (found) => {
        if (current) {
          setOffers(found);
        }
      },
      () => undefined,
    );
    return () => {
      current = false;
    };
  }, [elsewhere]);
  const firstHere =
    catalog.socials.find((network) => connectable(network, health))?.id ??
    adPlatforms.find((platform) => adConnectable(platform, adWays) !== null)?.id;
  return (
    <div>
      <h2 id={titleId} className="display pr-10 text-[1.6rem]">
        Connect a social
      </h2>
      <p className="lede mt-1.5 text-sm">Where this project&rsquo;s agent and routines post what they make.</p>
      <Elsewhere offers={offers} socials={socials} onAdded={(ids) => {
        setOffers((previous) => withoutAdded(previous, ids));
      }} />
      {offers.length === 0 ? null : (
        <h3 id={othersTitleId} className="mt-6 text-sm font-semibold">
          Or connect another
        </h3>
      )}
      <ul
        className={cx('grid auto-rows-fr grid-cols-3 gap-2', offers.length === 0 ? 'mt-5' : 'mt-3')}
        aria-labelledby={offers.length === 0 ? undefined : othersTitleId}
      >
        {catalog.socials.map((network) => {
          const here = connectable(network, health);
          return (
            <li key={network.id}>
              <button
                ref={network.id === firstHere ? first : undefined}
                type="button"
                className="discipline-card h-full w-full items-center justify-center px-2 py-3 text-center"
                data-featured={here}
                disabled={!here}
                onClick={() => {
                  onPick(network.id);
                }}
              >
                <SocialMark
                  network={network.id}
                  name={network.name}
                  className={cx('size-6', here ? 'text-fg' : 'text-muted')}
                />
                <span className="text-[0.8125rem] font-semibold tracking-tight">{network.name}</span>
                {here ? null : (
                  <span className="text-[0.6875rem] text-faint">
                    {network.status === 'available' ? 'Not here yet' : 'Soon'}
                  </span>
                )}
              </button>
            </li>
          );
        })}
      </ul>
      {adPlatforms.length === 0 ? null : (
        <section aria-labelledby={adsTitleId} className="mt-6">
          <h3 id={adsTitleId} className="text-sm font-semibold">
            Ads
          </h3>
          <p className="mt-0.5 text-xs text-faint">Where this project&rsquo;s agent reads and runs your campaigns.</p>
          <ul className="mt-3 grid auto-rows-fr grid-cols-3 gap-2">
            {adPlatforms.map((platform) => {
              const here = adConnectable(platform, adWays);
              return (
                <li key={platform.id}>
                  <button
                    ref={platform.id === firstHere ? first : undefined}
                    type="button"
                    className="discipline-card h-full w-full items-center justify-center px-2 py-3 text-center"
                    data-featured={here !== null}
                    disabled={here === null}
                    onClick={() => {
                      if (here !== null) {
                        onPickAd(here);
                      }
                    }}
                  >
                    <SocialMark
                      network={platform.id}
                      name={platform.name}
                      className={cx('size-6', here === null ? 'text-muted' : 'text-fg')}
                    />
                    <span className="text-[0.8125rem] font-semibold tracking-tight">{platform.name}</span>
                    {here === null ? <span className="text-[0.6875rem] text-faint">Soon</span> : null}
                  </button>
                </li>
              );
            })}
          </ul>
        </section>
      )}
    </div>
  );
}

/** Props of {@link Elsewhere}. */
interface ElsewhereProps {
  /** The channels and accounts of the person's other projects that this one has none like. */
  offers: readonly SocialOffer[];
  /** The project's socials, which they are added to. */
  socials: Socials;
  /** Takes out of the offers those added, by their identifiers. */
  onAdded: (ids: readonly string[]) => void;
}

/**
 * Renders the channels and accounts the person connected in their other projects, each with its
 * Add (or Sign in, for an account of a hosted network), and Add all where two or more are added in
 * one press; nothing where there are none, and nothing while they are read.
 *
 * @param props The component's props.
 * @returns The block, or nothing.
 */
function Elsewhere({ offers, socials, onAdded }: ElsewhereProps) {
  const titleId = useId();
  const [busy, setBusy] = useState<string | null>(null);
  const [added, setAdded] = useState<string | null>(null);
  const [error, setError] = useState<unknown>(null);
  const channels = copyable(offers);

  /**
   * Adds channels to this project, and says which.
   *
   * @param chosen The offers added.
   * @param key What is busy meanwhile: an offer's identifier, or `all`.
   */
  async function add(chosen: readonly SocialOffer[], key: string): Promise<void> {
    setBusy(key);
    setError(null);
    setAdded(null);
    try {
      const ids = chosen.map((offer) => offer.id);
      await socials.addFromElsewhere(ids);
      onAdded(ids);
      const [only] = chosen;
      setAdded(`Added ${chosen.length === 1 && only !== undefined ? offerLines(only).title : String(chosen.length)} to this project.`);
    } catch (failure) {
      setError(failure);
    } finally {
      setBusy(null);
    }
  }

  /**
   * Leaves for a hosted network's sign-in page, for this project.
   *
   * @param offer The account to sign in to again.
   */
  async function signIn(offer: SocialOffer): Promise<void> {
    if (!isHostedNetwork(offer.network)) {
      return;
    }
    setBusy(offer.id);
    setError(null);
    try {
      await socials.connectHosted(offer.network);
    } catch (failure) {
      setError(failure);
      setBusy(null);
    }
  }

  return (
    <>
      {offers.length === 0 ? null : (
        <section aria-labelledby={titleId} className="mt-5">
          <div className="flex items-center justify-between gap-3">
            <h3 id={titleId} className="text-sm font-semibold">
              Already connected
            </h3>
            {channels.length < 2 ? null : (
              <button
                type="button"
                className="btn btn-ghost btn-sm h-7 px-2.5 text-xs"
                disabled={busy !== null}
                onClick={() => {
                  void add(channels, 'all');
                }}
              >
                {busy === 'all' ? <span className="spinner size-3" aria-hidden="true" /> : null}
                Add all
              </button>
            )}
          </div>
          <p className="mt-0.5 text-xs text-faint">From your other projects.</p>
          <ul className="mt-2 space-y-1">
            {offers.map((offer) => {
              const network = findSocialNetwork(offer.network)?.name ?? offer.network;
              const { title, detail } = offerLines(offer);
              const copies = offer.way === 'copy';
              return (
                <li key={offer.id} className="flex items-center gap-3 rounded-xl border border-line px-3 py-2">
                  <SocialMark network={offer.network} name={network} className="size-5 flex-none" />
                  <span className="min-w-0 flex-1">
                    <span className="block truncate text-sm font-semibold">{title}</span>
                    <span className="block truncate text-xs text-faint">{detail ?? network}</span>
                  </span>
                  <button
                    type="button"
                    className="btn btn-ghost btn-sm h-8 flex-none px-3 text-xs"
                    aria-label={copies ? `Add ${title}` : `Sign in to ${title} on ${network}`}
                    disabled={busy !== null}
                    onClick={() => {
                      void (copies ? add([offer], offer.id) : signIn(offer));
                    }}
                  >
                    {busy === offer.id ? (
                      <span className="spinner size-3" aria-hidden="true" />
                    ) : copies ? (
                      <Plus className="size-3.5" aria-hidden="true" />
                    ) : null}
                    {copies ? 'Add' : 'Sign in'}
                  </button>
                </li>
              );
            })}
          </ul>
        </section>
      )}
      <div role="status">
        {added === null ? null : (
          <p className="mt-2 flex items-center gap-1.5 text-xs text-faint">
            <Check className="size-3.5 text-ok" aria-hidden="true" />
            {added}
          </p>
        )}
      </div>
      {error === null ? null : (
        <div className="mt-3">
          <ErrorNotice error={error} />
        </div>
      )}
    </>
  );
}

/** Props of {@link HostedHeading}. */
interface HostedHeadingProps {
  /** The `id` the heading takes. */
  titleId: string;
  /** The mark's identifier: a network's, or an ad platform's. */
  mark: string;
  /** What is connected, by name, such as "Instagram" or "Meta Ads". */
  name: string;
  /** Whether it signs in again to an account that stopped being reachable. */
  reconnect: boolean;
  /** Where the back button goes, as it names it, and the step it goes back to; none where the dialog opened here. */
  back?: { label: string; onBack: () => void };
}

/**
 * Renders the top of a hosted way in: the way back, and what is being connected.
 *
 * @param props The component's props.
 * @returns The back button, where there is one, and the heading.
 */
function HostedHeading({ titleId, mark, name, reconnect, back }: HostedHeadingProps) {
  return (
    <>
      {back === undefined ? null : (
        <button type="button" className="btn btn-quiet btn-sm -ml-3 h-8 px-3 text-muted" onClick={back.onBack}>
          <ArrowLeft className="size-4" aria-hidden="true" />
          {back.label}
        </button>
      )}
      <h2 id={titleId} className={cx('display flex items-center gap-2.5 pr-10 text-[1.6rem]', back !== undefined && 'mt-2')}>
        <span className="icon-tile size-9 rounded-xl">
          <SocialMark network={mark} name={name} className="size-5" />
        </span>
        {reconnect ? `Reconnect ${name}` : `Connect ${name}`}
      </h2>
    </>
  );
}

/** Props of {@link HostedWay}. */
interface HostedWayProps extends HostedHeadingProps {
  /** What happens, in a sentence under the heading. */
  lede: ReactNode;
  /** The lines under it that the person should know before leaving, none where nothing needs saying. */
  notes: readonly string[];
  /** Where the button goes, such as "Continue to Instagram". */
  onward: string;
  /** Leaves for the hosted page, or opens it in another tab. Rejects with an `ApiError` where the page cannot be had. */
  onGo: () => Promise<void>;
}

/**
 * Renders a way in through a hosted page, a social network's or an ad platform's: the mark, what
 * happens, what to know before leaving, and one button that goes to the page; it stays here with the
 * refusal where the page cannot be had.
 *
 * @param props The component's props.
 * @returns The step.
 */
function HostedWay({ titleId, mark, name, reconnect, lede, notes, onward, onGo, back }: HostedWayProps) {
  const [going, setGoing] = useState(false);
  const [error, setError] = useState<unknown>(null);
  const onwardButton = useRef<HTMLButtonElement>(null);
  useFirstFocus(onwardButton);

  /** Leaves for the hosted page; stays here with the refusal where it cannot. */
  async function go(): Promise<void> {
    setGoing(true);
    setError(null);
    try {
      await onGo();
    } catch (failure) {
      setError(failure);
      setGoing(false);
    }
  }

  return (
    <div>
      <HostedHeading titleId={titleId} mark={mark} name={name} reconnect={reconnect} back={back} />
      <p className="lede mt-2 text-sm">{lede}</p>
      {notes.length === 0 ? null : (
        <ul className="mt-3 space-y-1.5 text-xs leading-relaxed text-faint">
          {notes.map((note) => (
            <li key={note} className="flex gap-2">
              <Check className="mt-0.5 size-3.5 flex-none text-muted" aria-hidden="true" />
              <span>{note}</span>
            </li>
          ))}
        </ul>
      )}
      <button
        ref={onwardButton}
        type="button"
        className="btn btn-primary mt-5 w-full"
        disabled={going}
        onClick={() => {
          void go();
        }}
      >
        {going ? <span className="spinner" aria-hidden="true" /> : <SocialMark network={mark} name={name} className="size-5" />}
        {onward}
      </button>
      {error === null ? null : (
        <div className="mt-3">
          <ErrorNotice error={error} />
        </div>
      )}
    </div>
  );
}

/** Props of {@link HostedStep}. */
interface HostedStepProps {
  /** The `id` the heading takes. */
  titleId: string;
  /** The network. */
  network: HostedNetwork;
  /** Whether it signs in again to an account the network stopped taking posts from. */
  reconnect: boolean;
  /** The project's socials. */
  socials: Socials;
  /** Goes back to the networks, where the dialog came from there. */
  onBack?: () => void;
}

/**
 * Renders a hosted network's way in: its mark, what happens, what it needs where that stops
 * people, and one button that leaves for its sign-in page.
 *
 * @param props The component's props.
 * @returns The step.
 */
function HostedStep({ titleId, network, reconnect, socials, onBack }: HostedStepProps) {
  const name = findSocialNetwork(network)?.name ?? network;
  const requirement = HOSTED_REQUIREMENT[network];
  return (
    <HostedWay
      titleId={titleId}
      mark={network}
      name={name}
      reconnect={reconnect}
      lede={<>You&rsquo;ll sign in to {name} on a secure page, then come right back.</>}
      notes={requirement === undefined ? [] : [requirement]}
      onward={`Continue to ${name}`}
      onGo={() => socials.connectHosted(network)}
      back={onBack === undefined ? undefined : { label: 'All networks', onBack }}
    />
  );
}

/** Props of {@link AdStep}. */
interface AdStepProps {
  /** The `id` the heading takes. */
  titleId: string;
  /** The platform. */
  platform: AdPlatform;
  /** Whether it signs in again to accounts the ads service can no longer reach. */
  reconnect: boolean;
  /** The connecting of an ad platform. */
  connect: AdConnect;
  /** Closes the dialog. */
  onDone: () => void;
  /** Goes back to the networks, where the dialog came from there. */
  onBack?: () => void;
}

/**
 * Renders an ad platform's way in: what happens on the ads service's page, what the person keeps
 * (their password, the say over each change and each spend, the bill on their own account), and one
 * button that opens that page in another tab; then the wait for them, and what it came to.
 *
 * A wait on the same platform the dialog was closed on is taken up where it was.
 *
 * @param props The component's props.
 * @returns The step.
 */
function AdStep({ titleId, platform, reconnect, connect, onDone, onBack }: AdStepProps) {
  const name = findAdPlatform(platform)?.name ?? platform;
  const { with: signInWith, biller } = AD_SIGN_IN[platform];
  const back = onBack === undefined ? undefined : { label: 'All networks', onBack };
  const arrival = connect.arrival?.platform === platform ? connect.arrival : null;
  const [begun, setBegun] = useState(arrival !== null && arrival.phase !== 'connected');
  const primary = useRef<HTMLElement | null>(null);
  const holdPrimary = useCallback((control: HTMLElement | null): void => {
    primary.current = control;
  }, []);
  const phase = begun ? arrival?.phase : undefined;
  useFirstFocus(primary, phase !== undefined && phase !== 'checking');
  if (begun && arrival !== null) {
    return (
      <div>
        <HostedHeading titleId={titleId} mark={platform} name={name} reconnect={reconnect} back={back} />
        <AdArrivalStep connect={connect} arrival={arrival} name={name} primary={holdPrimary} onDone={onDone} />
      </div>
    );
  }
  return (
    <HostedWay
      titleId={titleId}
      mark={platform}
      name={name}
      reconnect={reconnect}
      lede={
        <>
          You&rsquo;ll sign in with {signInWith} on a secure page run by {ADS_SERVICE}, in a new tab, pick the ad
          accounts to share, then come back here.
        </>
      }
      notes={[
        `${brand} never sees your ${signInWith} password.`,
        `This project’s agent reads how your campaigns do, and asks you before it changes a campaign or spends money.`,
        `Ad spend is billed by ${biller} to your own ad account, not by ${brand}.`,
      ]}
      onward={`Continue to ${ADS_SERVICE}`}
      onGo={async () => {
        await connect.open(platform);
        setBegun(true);
      }}
      back={back}
    />
  );
}

/** Props of {@link DiscordStep}. */
interface DiscordStepProps {
  /** The `id` the heading takes. */
  titleId: string;
  /** The ways this server connects Discord, or `null` while unknown. */
  ways: readonly SocialWay[] | null;
  /** Whether the last attempt through Discord's page did not connect. */
  failed: boolean;
  /** The project's socials. */
  socials: Socials;
  /** Goes back to the networks. */
  onBack: () => void;
  /** Goes on to the social connected. */
  onConnected: (social: Social) => void;
}

/**
 * Renders Discord's way in: its own page where the server has a Discord application, with the
 * manual steps a press away, else the manual steps.
 *
 * @param props The component's props.
 * @returns The step.
 */
function DiscordStep({ titleId, ways, failed, socials, onBack, onConnected }: DiscordStepProps) {
  const oauth = ways?.includes('oauth') === true;
  const [manual, setManual] = useState(!oauth);
  const [going, setGoing] = useState(false);
  const [error, setError] = useState<unknown>(null);
  const manualId = useId();
  const onward = useRef<HTMLButtonElement>(null);
  useFirstFocus(onward, oauth);

  /** Leaves for Discord's page, which comes back to the studio; stays here with the refusal where it cannot. */
  async function go(): Promise<void> {
    setGoing(true);
    setError(null);
    try {
      await socials.connectDiscord();
    } catch (failure) {
      setError(failure);
      setGoing(false);
    }
  }

  return (
    <div>
      <button type="button" className="btn btn-quiet btn-sm -ml-3 h-8 px-3 text-muted" onClick={onBack}>
        <ArrowLeft className="size-4" aria-hidden="true" />
        All networks
      </button>
      <h2 id={titleId} className="display mt-2 flex items-center gap-2.5 pr-10 text-[1.6rem]">
        <span className="icon-tile size-9 rounded-xl">
          <SocialMark network={DISCORD} name="Discord" className="size-5" />
        </span>
        Connect Discord
      </h2>
      {failed ? (
        <div className="mt-4">
          <Notice tone="warn">Discord did not connect a channel. Try again, or paste a webhook instead.</Notice>
        </div>
      ) : null}
      {oauth ? (
        <>
          <button
            ref={onward}
            type="button"
            className="btn btn-primary mt-5 w-full"
            disabled={going}
            onClick={() => {
              void go();
            }}
          >
            {going ? (
              <span className="spinner" aria-hidden="true" />
            ) : (
              <SocialMark network={DISCORD} name="Discord" className="size-5" />
            )}
            Continue on Discord
          </button>
          <p className="mt-2.5 text-xs leading-relaxed text-faint">
            Discord lets you pick a server and a channel. {brand} only gets to post there.
          </p>
          {error === null ? null : (
            <div className="mt-3">
              <ErrorNotice error={error} />
            </div>
          )}
          <button
            type="button"
            className="btn btn-quiet btn-sm mt-4 -ml-3 h-8 px-3 text-muted"
            aria-expanded={manual}
            aria-controls={manual ? manualId : undefined}
            onClick={() => {
              setManual(!manual);
            }}
          >
            Paste a webhook instead
            <ChevronDown className={cx('size-4 transition-transform', !manual && '-rotate-90')} aria-hidden="true" />
          </button>
        </>
      ) : null}
      {manual ? <WebhookForm id={manualId} takesFocus={!oauth} socials={socials} onConnected={onConnected} /> : null}
    </div>
  );
}

/** Props of {@link Quoted}. */
interface QuotedProps {
  /** The control's name, as Discord shows it. */
  children: string;
}

/**
 * Renders the name of a control in Discord's own interface, as the steps quote it.
 *
 * @param props The component's props.
 * @returns The name, in the ink of the text a person looks for.
 */
function Quoted({ children }: QuotedProps) {
  return <span className="text-fg">{children}</span>;
}

/** Props of {@link WebhookForm}. */
interface WebhookFormProps {
  /** The form's `id`, which the button that unfolds it controls. */
  id: string;
  /** Whether its address field takes the focus as it shows, where it is the step. */
  takesFocus: boolean;
  /** The project's socials. */
  socials: Socials;
  /** Goes on to the social connected. */
  onConnected: (social: Social) => void;
}

/**
 * Renders the manual steps that connect a Discord channel: where its webhook is made, the field its
 * address goes in, and an optional name.
 *
 * The address is the control plane's to check: it takes only a Discord webhook's, and asks Discord
 * for it before keeping it, so the field is sent as typed and a refusal says what was wrong.
 *
 * @param props The component's props.
 * @returns The form.
 */
function WebhookForm({ id, takesFocus, socials, onConnected }: WebhookFormProps) {
  const urlId = useId();
  const nameId = useId();
  const [url, setUrl] = useState('');
  const [name, setName] = useState('');
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<unknown>(null);
  const urlField = useRef<HTMLInputElement>(null);
  useFirstFocus(urlField, takesFocus);
  // A refusal of the address itself (not a Discord webhook's, unknown to Discord, connected already)
  const refused = error instanceof ApiError && error.status >= 400 && error.status < 500;

  /**
   * Connects the channel of the webhook pasted.
   *
   * @param event The form's submission.
   */
  async function submit(event: SubmitEvent<HTMLFormElement>): Promise<void> {
    event.preventDefault();
    if (busy || url.trim() === '') {
      return;
    }
    setBusy(true);
    setError(null);
    const given = name.trim();
    try {
      onConnected(await socials.connectWebhook(url.trim(), given === '' ? undefined : given));
    } catch (failure) {
      setError(failure);
      setBusy(false);
    }
  }

  return (
    <form
      id={id}
      noValidate
      onSubmit={(event) => {
        void submit(event);
      }}
    >
      <ol className="mt-4 list-decimal space-y-1.5 pl-5 text-sm leading-relaxed text-muted marker:text-faint">
        <li>
          In Discord, open the channel&rsquo;s settings (the gear beside its name), then <Quoted>Integrations</Quoted>,
          then <Quoted>Webhooks</Quoted>.
        </li>
        <li>
          <Quoted>New Webhook</Quoted>, then <Quoted>Copy Webhook URL</Quoted> (it takes the Manage Webhooks
          permission).
        </li>
        <li>Paste it here.</li>
      </ol>
      <label htmlFor={urlId} className="mt-5 block text-sm font-semibold text-muted">
        Webhook URL
      </label>
      <input
        ref={urlField}
        id={urlId}
        type="url"
        inputMode="url"
        className="field mt-2 font-mono text-sm"
        placeholder="https://discord.com/api/webhooks/…"
        autoComplete="off"
        spellCheck={false}
        data-1p-ignore
        data-lpignore="true"
        aria-invalid={refused}
        disabled={busy}
        value={url}
        onChange={(event) => {
          setUrl(event.target.value);
          setError(null);
        }}
      />
      <label htmlFor={nameId} className="mt-4 block text-sm font-semibold text-muted">
        Name <span className="font-normal text-faint">(optional)</span>
      </label>
      <input
        id={nameId}
        className="field mt-2"
        placeholder="#daily-renders"
        maxLength={SOCIAL_NAME_LIMIT}
        autoComplete="off"
        disabled={busy}
        value={name}
        onChange={(event) => {
          setName(event.target.value);
        }}
      />
      {error === null ? null : (
        <div className="mt-4">
          <ErrorNotice error={error} />
        </div>
      )}
      <div className="mt-6 flex justify-end">
        <button type="submit" className="btn btn-primary" disabled={busy || url.trim() === ''}>
          {busy ? <span className="spinner" aria-hidden="true" /> : null}
          Connect
        </button>
      </div>
    </form>
  );
}

/** Props of {@link Connected}. */
interface ConnectedProps {
  /** The `id` the heading takes. */
  titleId: string;
  /** The social. */
  social: Social;
  /** The project's socials, which rename and test it. */
  socials: Socials;
  /** Closes the dialog. */
  onDone: () => void;
}

/**
 * Renders a social connected: that this project's agent posts there, its name to change, its test, and Done.
 *
 * A name is saved once, however it is left: a press on Done while the field's own save is on its
 * way waits for that save rather than sending a second. An empty name is not one, and puts the
 * name back.
 *
 * @param props The component's props.
 * @returns The step.
 */
function Connected({ titleId, social, socials, onDone }: ConnectedProps) {
  const nameId = useId();
  const helpId = useId();
  const [name, setName] = useState(social.name);
  const [saving, setSaving] = useState(false);
  const [saved, setSaved] = useState(false);
  const [testing, setTesting] = useState(false);
  const [sent, setSent] = useState<SocialTest | null>(null);
  const [error, setError] = useState<unknown>(null);
  const inFlight = useRef<Promise<boolean> | null>(null);
  const done = useRef<HTMLButtonElement>(null);
  useFirstFocus(done);
  const network = findSocialNetwork(social.network)?.name ?? social.network;
  // Only a Discord channel takes a test post: an account elsewhere would show it to its followers.
  const testable = social.network === DISCORD;

  /**
   * Saves the name where it changed.
   *
   * @returns Whether the name stands saved, which a refusal leaves it not.
   */
  function save(): Promise<boolean> {
    if (inFlight.current !== null) {
      return inFlight.current;
    }
    const next = name.trim();
    if (next === '') {
      setName(social.name);
      return Promise.resolve(true);
    }
    if (next === social.name) {
      return Promise.resolve(true);
    }
    const run = (async (): Promise<boolean> => {
      setSaving(true);
      setError(null);
      try {
        setName((await socials.rename(social.id, next)).name);
        setSaved(true);
        return true;
      } catch (failure) {
        setError(failure);
        return false;
      } finally {
        setSaving(false);
        inFlight.current = null;
      }
    })();
    inFlight.current = run;
    return run;
  }

  /** Posts the test line. */
  async function test(): Promise<void> {
    setTesting(true);
    setError(null);
    setSent(null);
    try {
      setSent(await socials.test(social.id));
    } catch (failure) {
      setError(failure);
    } finally {
      setTesting(false);
    }
  }

  /** Closes the dialog once the name is saved. */
  async function finish(): Promise<void> {
    if (await save()) {
      onDone();
    }
  }

  return (
    <div>
      <h2 id={titleId} className="display flex items-center gap-2.5 pr-10 text-[1.6rem]">
        <span className="icon-tile size-9 rounded-xl">
          <Check className="size-5 text-ok" aria-hidden="true" />
        </span>
        <span className="min-w-0 break-words">Posting to {social.name}</span>
      </h2>
      <p className="lede mt-2 text-sm">
        This project&rsquo;s agent can post to {testable ? `this ${network} channel` : `${postsAs(social)} on ${network}`}{' '}
        now, and no other project&rsquo;s. It asks before each post, unless you always allow it here.
      </p>
      <form
        className="mt-5"
        onSubmit={(event) => {
          event.preventDefault();
          void save();
        }}
      >
        <label htmlFor={nameId} className="text-sm font-semibold text-muted">
          Name
        </label>
        <input
          id={nameId}
          className="field mt-2"
          maxLength={SOCIAL_NAME_LIMIT}
          autoComplete="off"
          aria-describedby={helpId}
          value={name}
          onChange={(event) => {
            setName(event.target.value);
            setSaved(false);
          }}
          onBlur={() => {
            void save();
          }}
        />
        <p id={helpId} role="status" className="mt-1.5 flex items-center gap-1.5 text-xs text-faint">
          {saved ? (
            <>
              <Check className="size-3.5 text-ok" aria-hidden="true" />
              Saved.
            </>
          ) : (
            'What your agents call it.'
          )}
        </p>
      </form>
      {error === null ? null : (
        <div className="mt-4">
          <ErrorNotice error={error} />
        </div>
      )}
      <div className={cx('mt-6 flex items-center gap-3', testable ? 'justify-between' : 'justify-end')}>
        {testable ? (
          <button
            type="button"
            className="btn btn-ghost btn-sm"
            disabled={testing}
            onClick={() => {
              void test();
            }}
          >
            {testing ? <span className="spinner size-3.5" aria-hidden="true" /> : <Send className="size-4" aria-hidden="true" />}
            Send a test
          </button>
        ) : null}
        <button
          ref={done}
          type="button"
          className="btn btn-primary"
          disabled={saving}
          onClick={() => {
            void finish();
          }}
        >
          Done
        </button>
      </div>
      <div role="status">
        {sent === null ? null : (
          <p className="mt-3 flex flex-wrap items-center gap-x-1.5 text-xs text-faint">
            <Check className="size-3.5 text-ok" aria-hidden="true" />
            A line went to {social.name}.
            {sent.url === null ? null : (
              <a className="text-muted underline hover:text-fg" href={sent.url} target="_blank" rel="noopener noreferrer">
                See it in {network}
              </a>
            )}
          </p>
        )}
      </div>
    </div>
  );
}

/** Props of {@link Missing}. */
interface MissingProps {
  /** The `id` the heading takes. */
  titleId: string;
  /** Whether the socials are still being read, when the one asked for may yet be among them. */
  loading: boolean;
  /** Closes the dialog. */
  onDone: () => void;
}

/**
 * Renders the last step for a social that is not among the person's: one still being read, or one
 * gone since, as one disconnected in another tab.
 *
 * @param props The component's props.
 * @returns The step.
 */
function Missing({ titleId, loading, onDone }: MissingProps) {
  const done = useRef<HTMLButtonElement>(null);
  useFirstFocus(done, !loading);
  return (
    <div aria-busy={loading}>
      <h2 id={titleId} className="display flex items-center gap-2.5 pr-10 text-[1.6rem]">
        {loading ? <span className="spinner" aria-hidden="true" /> : null}
        {loading ? 'Connecting' : 'Not connected'}
      </h2>
      {loading ? null : (
        <>
          <p className="lede mt-2 text-sm">That social is not among this project&rsquo;s any more.</p>
          <div className="mt-6 flex justify-end">
            <button ref={done} type="button" className="btn btn-primary" onClick={onDone}>
              Done
            </button>
          </div>
        </>
      )}
    </div>
  );
}
