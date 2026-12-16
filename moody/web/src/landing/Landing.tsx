/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * The landing page: its sections in the order a visitor is convinced in, and the sign-in dialog.
 *
 * The order answers a visitor's questions in turn: what it is and where to type (the hero), what
 * it runs on (the models' row), whether people use it (the numbers), what it looks like (the
 * product), what makes it different (many agents on one project), what it makes (video, then the
 * studios, then the art styles), the Moody mascots, and what it costs (pricing), then the guides, the questions, and
 * a last call to action. The sections' own look is in `landing.css`, which only this page loads.
 *
 * The build prerenders it into `index.html` and the browser hydrates that markup (`main.tsx`), so
 * it renders from its data (`site/data.ts`) and nothing about the browser: the directory its guides
 * section and footer list, and the build's year. What only the browser knows, the fragment and the
 * visitor's sign-in, is read once the markup is matched (`lib/hash.ts`, `lib/useAuth.ts`).
 *
 * Every way into the product leads to the hero's prompt box (`#create`) or straight to a new
 * project in the app (`studio.ts`, `newProjectUrl`), which has a signed-out visitor sign up there.
 * The dialog is for those who come back: it is opened by the URL fragment (`lib/hash.ts`), so the
 * navigation's sign-in is a link to `#signin` and the app sends a signed-out visitor to `/#signin`;
 * `#signup` opens its other form. A visitor who is already signed in is taken to the app instead of
 * being shown a form.
 * @module
 */
import { useEffect } from 'react';
import { AuthDialog, type AuthMode } from '../components/AuthDialog';
import { replaceHash, useHash } from '../lib/hash';
import { planChoiceIn, withPlanChoice } from '../lib/offers';
import { DASHBOARD_PATH } from '../lib/supabase';
import { useAuth } from '../lib/useAuth';
import type { SiteData } from '../site/data';
import { siteLinks } from '../site/links';
import { Agents } from './Agents';
import { MascotCrew } from './MascotCrew';
import { Explore } from './Explore';
import { Faq } from './Faq';
import { FinalCta, Footer } from './Footer';
import { Hero } from './Hero';
import { Nav } from './Nav';
import { PoweredBy } from './PoweredBy';
import { Pricing } from './Pricing';
import { Product } from './Product';
import { Proof } from './Proof';
import { Studios } from './Studios';
import { Styles } from './Styles';
import { Video } from './Video';
import './landing.css';

/** The fragment that opens the dialog on each of its forms. */
const AUTH_HASHES: Readonly<Record<AuthMode, string>> = { 'sign-up': '#signup', 'sign-in': '#signin' };

/**
 * Reads which form of the dialog a fragment asks for.
 *
 * @param hash The URL fragment, with its leading `#`.
 * @returns The form, or `null` for any other fragment.
 */
function authModeOf(hash: string): AuthMode | null {
  if (hash === AUTH_HASHES['sign-up']) {
    return 'sign-up';
  }
  return hash === AUTH_HASHES['sign-in'] ? 'sign-in' : null;
}

/** Props of {@link Landing}. */
interface LandingProps {
  /** The page's data: the directory and the build's year. */
  site: SiteData;
}

/**
 * Renders the landing page.
 *
 * @param props The component's props.
 * @returns The page.
 */
export function Landing({ site }: LandingProps) {
  const requested = authModeOf(useHash());
  const auth = useAuth();
  const signedIn = auth.status === 'signed-in';
  const links = siteLinks({ landing: true, promptBox: true, slugs: new Set(site.directory.map((link) => link.slug)) });

  useEffect(() => {
    if (requested !== null && signedIn) {
      window.location.assign(withPlanChoice(DASHBOARD_PATH, planChoiceIn(window.location.search)));
    }
  }, [requested, signedIn]);

  return (
    <div id="top" className="page landing">
      <div className="backdrop" aria-hidden="true" />
      <a
        href="#main"
        className="btn btn-primary fixed top-3 left-3 z-[60] -translate-y-20 focus-visible:translate-y-0"
      >
        Skip to content
      </a>
      <Nav signedIn={signedIn} links={links} />
      <main id="main">
        <Hero />
        <PoweredBy />
        <Proof />
        <Product />
        <Agents />
        <Video />
        <Studios />
        <Styles />
        <MascotCrew />
        <Pricing auth={auth.status} />
        <Explore directory={site.directory} />
        <Faq />
        <FinalCta links={links} />
      </main>
      <Footer links={links} directory={site.directory} year={site.year} />
      <AuthDialog
        mode={signedIn ? null : requested}
        onClose={() => {
          // Only the dialog's own fragment is dropped: a link inside it may already have moved on.
          if (authModeOf(window.location.hash) !== null) {
            replaceHash('');
          }
        }}
        onModeChange={(mode) => {
          replaceHash(AUTH_HASHES[mode]);
        }}
      />
    </div>
  );
}
