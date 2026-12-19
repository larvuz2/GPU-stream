/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * Ambient types of the build: the environment variables Vite inlines, each optional because the
 * site builds and renders with none of them set, and the CSS custom properties the components set
 * through `style`.
 * @module
 */
import 'react';

declare global {
  /** The variables `lib/env.ts` reads; nothing else in the site touches `import.meta.env`. */
  interface ImportMetaEnv {
    /** The Supabase project's URL. */
    readonly VITE_SUPABASE_URL?: string;
    /** The Supabase project's anonymous (publishable) key. */
    readonly VITE_SUPABASE_PUBLISHABLE_KEY?: string;
    /** The control plane's base URL, with no trailing slash. */
    readonly VITE_MOODY_API_URL?: string;
    /** The Cloudflare Turnstile site key a signed-out visitor's first prompt is checked with. */
    readonly VITE_TURNSTILE_SITE_KEY?: string;
    /** `on` to offer the ready-made shelf in the studio's library; anything else hides it. */
    readonly VITE_READY_MADE_SHELF?: string;
  }

  interface Window {
    /** Cloudflare Turnstile, once its script has loaded on the guest path (`lib/turnstile.ts`). */
    turnstile?: TurnstileApi;
  }

  /** The part of Cloudflare Turnstile's script the page uses. */
  interface TurnstileApi {
    /**
     * Renders a widget into a container and runs its check.
     *
     * @param container The element the widget is drawn in.
     * @param options The site key and the callbacks the outcome arrives through.
     * @returns The widget's identifier.
     */
    render: (container: HTMLElement, options: TurnstileOptions) => string | undefined;
    /**
     * Removes a widget.
     *
     * @param widget The widget's identifier.
     */
    remove: (widget: string) => void;
  }

  /** The options a Turnstile widget is rendered with. */
  interface TurnstileOptions {
    /** The site key. */
    sitekey: string;
    /** Shows the widget only where the visitor has to act, which an invisible site never asks. */
    appearance?: 'always' | 'execute' | 'interaction-only';
    /** Called with the token once the check passes. */
    callback?: (token: string) => void;
    /** Called when the check fails. */
    'error-callback'?: () => void;
    /** Called when a token expires unused. */
    'expired-callback'?: () => void;
    /** Called when the check runs out of time waiting for the visitor. */
    'timeout-callback'?: () => void;
  }

  interface ImportMeta {
    readonly env: ImportMetaEnv;
  }
}

declare module 'react' {
  interface CSSProperties {
    /** The tint a card and everything inside it takes, an app's catalog color. */
    '--accent'?: string;
  }
}
