/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * The site's navigation: a sticky bar with the wordmark, the section links, the sign-in, and the
 * call to action, which takes the visitor to a prompt box.
 *
 * Every page carries it. On the landing page its links are the page's own sections by fragment; on
 * every other page they lead back to those sections on `/`, or to the page of their own a section
 * has (`site/links.ts`): Video leads to the AI video maker page, as the landing's video section does. The sign-in is the landing page's dialog wherever the bar is.
 *
 * The wordmark is the page's character: it blinks and looks around by itself, plays its next
 * expression on a click, and reacts to what the visitor does in the prompt box (`lib/mood.ts`).
 * @module
 */
import { useState } from 'react';
import { ArrowRight, Menu, X } from 'lucide-react';
import { Brand } from '../components/Brand';
import { DASHBOARD_PATH } from '../lib/supabase';
import { sectionHref, type SiteLinks } from '../site/links';
import { VIDEO_PAGE } from './Video';

/** Props of {@link Nav}. */
interface NavProps {
  /** Whether the visitor is signed in, which swaps the sign-in link for a link to the app. */
  signedIn: boolean;
  /** Where the page's links point. */
  links: SiteLinks;
}

/**
 * Renders the navigation bar, with the section links folded into a menu on a narrow screen.
 *
 * @param props The component's props.
 * @returns The bar.
 */
export function Nav({ signedIn, links }: NavProps) {
  const [menuOpen, setMenuOpen] = useState(false);
  const closeMenu = (): void => {
    setMenuOpen(false);
  };
  const sections = [
    { href: sectionHref(links, '#product'), label: 'Product' },
    { href: links.landing ? '#video' : VIDEO_PAGE, label: 'Video' },
    { href: sectionHref(links, '#studios'), label: 'Studios' },
    { href: links.pricing, label: 'Pricing' },
  ];
  const signIn = sectionHref(links, '#signin');

  return (
    <header
      className="sticky top-0 z-40 border-b border-line bg-ink-950"
      onKeyDown={(event) => {
        if (event.key === 'Escape') {
          closeMenu();
        }
      }}
    >
      <nav aria-label="Main" className="shell flex h-16 items-center gap-3">
        <Brand href={links.home} reactive />
        <ul className="ml-6 hidden items-center gap-1 md:flex">
          {sections.map((link) => (
            <li key={link.label}>
              <a href={link.href} className="btn btn-quiet btn-sm font-medium">
                {link.label}
              </a>
            </li>
          ))}
        </ul>
        <div className="ml-auto flex items-center gap-2">
          {signedIn ? (
            <a href={DASHBOARD_PATH} className="btn btn-quiet btn-sm hidden sm:inline-flex">
              Open the studio
            </a>
          ) : (
            <a href={signIn} className="btn btn-quiet btn-sm hidden sm:inline-flex">
              Sign in
            </a>
          )}
          <a href={links.create} className="btn btn-ghost btn-sm" onClick={closeMenu}>
            Start creating
            <ArrowRight className="hidden size-3.5 sm:block" aria-hidden="true" />
          </a>
          <button
            type="button"
            className="btn btn-ghost btn-sm size-9 px-0 md:hidden"
            aria-expanded={menuOpen}
            aria-controls="nav-menu"
            aria-label={menuOpen ? 'Close menu' : 'Open menu'}
            onClick={() => {
              setMenuOpen((open) => !open);
            }}
          >
            {menuOpen ? <X className="size-4" aria-hidden="true" /> : <Menu className="size-4" aria-hidden="true" />}
          </button>
        </div>
      </nav>
      <div id="nav-menu" hidden={!menuOpen} className="border-t border-line md:hidden">
        <ul className="shell grid gap-1 py-3">
          {sections.map((link) => (
            <li key={link.label}>
              <a href={link.href} className="btn btn-quiet w-full justify-start font-medium" onClick={closeMenu}>
                {link.label}
              </a>
            </li>
          ))}
          <li className="sm:hidden">
            {signedIn ? (
              <a href={DASHBOARD_PATH} className="btn btn-ghost mt-1 w-full" onClick={closeMenu}>
                Open the studio
              </a>
            ) : (
              <a href={signIn} className="btn btn-ghost mt-1 w-full" onClick={closeMenu}>
                Sign in
              </a>
            )}
          </li>
        </ul>
      </div>
    </header>
  );
}
