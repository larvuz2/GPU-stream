/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * How the connect dialog draws each service it lists (`BrandTile.tsx`, `Connections.tsx`): its mark in
 * its own colors on a small tile, as its app's icon is, and the colors of the button that connects
 * it.
 *
 * The colors are the brands' public ones, so the person recognizes what they are about to sign in
 * to. A button's words read at 4.5:1 or better on every color under them
 * (`connectionRows.test.ts`), which decides between two of a brand's own colors where one is too light
 * for white words: YouTube's button is its deeper red, and Instagram's starts at the pink of its
 * gradient rather than the yellow, and both tiles keep the brighter ones. Only what this dialog can
 * connect has a button, and the table's type holds it to all of those.
 *
 * A mark in one color is a path of `markPaths.ts`. The others are layers, back to front: TikTok's note
 * printed three times a little apart, Snapchat's ghost with its outline, Amazon's letter and its smile
 * (Simple Icons 11.0.0, CC0-1.0, taken apart), Google Analytics' bars (16.40.0, taken apart), and
 * plain shapes for Google's G, Google Drive, and Microsoft. Google Merchant Center goes by Google's
 * G, as Google Ads does: the G is what the person signs in with.
 * @module
 */
import type { AdPlatform, HostedNetwork } from '../lib/api';
import { MARK_PATHS } from './markPaths';

/** One shape of a mark. */
export interface MarkLayer {
  /** Its path, on the mark's square. */
  d: string;
  /** The color it is filled with. */
  fill: string;
  /** The color it is outlined with, for a mark whose outline is part of it. */
  stroke?: string;
  /** How far it is moved right and down, in units of the square, for a mark printed out of register. */
  offset?: number;
}

/** A service's tile: its mark, and what it stands on. */
export interface BrandTile {
  /** The tile's CSS background. */
  background: string;
  /** The mark's shapes, back to front. */
  layers: readonly MarkLayer[];
  /** The side of the square the shapes are drawn on, where it is not 24. */
  box?: number;
}

/** The colors of the button that connects a service. */
export interface BrandButton {
  /** The color of its words. */
  ink: string;
  /** Its color, or its colors from left to right. */
  colors: readonly [string, ...string[]];
  /** The color of its edge, for a button near the color of the dialog under it. */
  edge?: string;
}

/** What this dialog can connect: Discord, the hosted networks, and the ad platforms. */
export type Connectable = 'discord' | HostedNetwork | AdPlatform;

/** The white the marks that have a color of their own stand on. */
const WHITE = '#ffffff';

/** Google's G, in its four colors, on a square of 48. */
const GOOGLE_G: BrandTile = {
  background: WHITE,
  box: 48,
  layers: [
    {
      d: 'M24 9.5c3.54 0 6.71 1.22 9.21 3.6l6.85-6.85C35.9 2.38 30.47 0 24 0 14.62 0 6.51 5.38 2.56 13.22l7.98 6.19C12.43 13.72 17.74 9.5 24 9.5z',
      fill: '#ea4335',
    },
    {
      d: 'M46.98 24.55c0-1.57-.15-3.09-.38-4.55H24v9.02h12.94c-.58 2.96-2.26 5.48-4.78 7.18l7.73 6c4.51-4.18 7.09-10.36 7.09-17.65z',
      fill: '#4285f4',
    },
    {
      d: 'M10.53 28.59c-.48-1.45-.76-2.99-.76-4.59s.27-3.14.76-4.59l-7.98-6.19C.92 16.46 0 20.12 0 24c0 3.88.92 7.54 2.56 10.78l7.97-6.19z',
      fill: '#fbbc05',
    },
    {
      d: 'M24 48c6.48 0 11.93-2.13 15.89-5.81l-7.73-6c-2.15 1.45-4.92 2.3-8.16 2.3-6.26 0-11.57-4.22-13.47-9.91l-7.98 6.19C6.51 42.62 14.62 48 24 48z',
      fill: '#34a853',
    },
  ],
};

/** The tile of each service, by the identifier of its mark. */
const TILES: Readonly<Record<string, BrandTile>> = {
  discord: { background: '#5865f2', layers: [{ d: MARK_PATHS.discord, fill: WHITE }] },
  youtube: { background: WHITE, layers: [{ d: MARK_PATHS.youtube, fill: '#ff0033' }] },
  tiktok: {
    background: '#000000',
    layers: [
      { d: MARK_PATHS.tiktok, fill: '#25f4ee', offset: -0.7 },
      { d: MARK_PATHS.tiktok, fill: '#fe2c55', offset: 0.7 },
      { d: MARK_PATHS.tiktok, fill: WHITE },
    ],
  },
  instagram: {
    background: 'radial-gradient(circle at 28% 105%, #feda75 0%, #fa7e1e 26%, #d62976 54%, #962fbf 78%, #4f5bd5 100%) border-box',
    layers: [{ d: MARK_PATHS.instagram, fill: WHITE }],
  },
  x: { background: '#000000', layers: [{ d: MARK_PATHS.x, fill: WHITE }] },
  linkedin: { background: WHITE, layers: [{ d: MARK_PATHS.linkedinSquare, fill: '#0a66c2' }] },
  facebook: { background: WHITE, layers: [{ d: MARK_PATHS.facebook, fill: '#0866ff' }] },
  threads: { background: '#000000', layers: [{ d: MARK_PATHS.threads, fill: WHITE }] },
  bluesky: { background: WHITE, layers: [{ d: MARK_PATHS.bluesky, fill: '#1185fe' }] },
  meta: { background: WHITE, layers: [{ d: MARK_PATHS.meta, fill: '#0467df' }] },
  google: GOOGLE_G,
  pinterest: { background: WHITE, layers: [{ d: MARK_PATHS.pinterest, fill: '#bd081c' }] },
  snapchat: { background: '#fffc00', layers: [{ d: MARK_PATHS.snapchat, fill: WHITE, stroke: '#000000' }] },
  reddit: { background: WHITE, layers: [{ d: MARK_PATHS.reddit, fill: '#ff4500' }] },
  microsoft: {
    background: WHITE,
    layers: [
      { d: 'M1 1h10.4v10.4H1z', fill: '#f25022' },
      { d: 'M12.6 1H23v10.4H12.6z', fill: '#7fba00' },
      { d: 'M1 12.6h10.4V23H1z', fill: '#00a4ef' },
      { d: 'M12.6 12.6H23V23H12.6z', fill: '#ffb900' },
    ],
  },
  amazon: {
    background: WHITE,
    layers: [
      {
        d: 'M6.61 11.802c0-1.005.247-1.863.743-2.577.495-.71 1.17-1.25 2.04-1.615.796-.335 1.756-.575 2.912-.72.39-.046 1.033-.103 1.92-.174v-.37c0-.93-.105-1.558-.3-1.875-.302-.43-.78-.65-1.44-.65h-.182c-.48.046-.896.196-1.246.46-.35.27-.575.63-.675 1.096-.06.3-.206.465-.435.51l-2.52-.315c-.248-.06-.372-.18-.372-.39 0-.046.007-.09.022-.15.247-1.29.855-2.25 1.82-2.88.976-.616 2.1-.975 3.39-1.05h.54c1.65 0 2.957.434 3.888 1.29.135.15.27.3.405.48.12.165.224.314.283.45.075.134.15.33.195.57.06.254.105.42.135.51.03.104.062.3.076.615.01.313.02.493.02.553v5.28c0 .376.06.72.165 1.036.105.313.21.54.315.674l.51.674c.09.136.136.256.136.36 0 .12-.06.226-.18.314-1.2 1.05-1.86 1.62-1.963 1.71-.165.135-.375.15-.63.045a6.062 6.062 0 01-.526-.496l-.31-.347a9.391 9.391 0 01-.317-.42l-.3-.435c-.81.886-1.603 1.44-2.4 1.665-.494.15-1.093.227-1.83.227-1.11 0-2.04-.343-2.76-1.034-.72-.69-1.08-1.665-1.08-2.94l-.05-.076zm3.753-.438c0 .566.14 1.02.425 1.364.285.34.675.512 1.155.512.045 0 .106-.007.195-.02.09-.016.134-.023.166-.023.614-.16 1.08-.553 1.424-1.178.165-.28.285-.58.36-.91.09-.32.12-.59.135-.8.015-.195.015-.54.015-1.005v-.54c-.84 0-1.484.06-1.92.18-1.275.36-1.92 1.17-1.92 2.43l-.035-.02z',
        fill: '#232f3e',
      },
      {
        d: 'M.045 18.02c.072-.116.187-.124.348-.022 3.636 2.11 7.594 3.166 11.87 3.166 2.852 0 5.668-.533 8.447-1.595l.315-.14c.138-.06.234-.1.293-.13.226-.088.39-.046.525.13.12.174.09.336-.12.48-.256.19-.6.41-1.006.654-1.244.743-2.64 1.316-4.185 1.726a17.617 17.617 0 01-10.951-.577 17.88 17.88 0 01-5.43-3.35c-.1-.074-.151-.15-.151-.22 0-.047.021-.09.051-.13z',
        fill: '#ff9900',
      },
      {
        d: 'M19.525 18.391c.03-.06.075-.11.132-.17.362-.243.714-.41 1.05-.5a8.094 8.094 0 011.612-.24c.14-.012.28 0 .41.03.65.06 1.05.168 1.172.33.063.09.099.228.099.39v.15c0 .51-.149 1.11-.424 1.8-.278.69-.664 1.248-1.156 1.68-.073.06-.14.09-.197.09-.03 0-.06 0-.09-.012-.09-.044-.107-.12-.064-.24.54-1.26.806-2.143.806-2.64 0-.15-.03-.27-.087-.344-.145-.166-.55-.257-1.224-.257-.243 0-.533.016-.87.046-.363.045-.7.09-1 .135-.09 0-.148-.014-.18-.044-.03-.03-.036-.047-.02-.077 0-.017.006-.03.02-.063v-.06z',
        fill: '#ff9900',
      },
    ],
  },
  'google-analytics': {
    background: WHITE,
    layers: [
      {
        d: 'M22.84 2.9982v17.9987c.0086 1.6473-1.3197 2.9897-2.967 2.9984a2.9808 2.9808 0 01-.3677-.0208c-1.528-.226-2.6477-1.5558-2.6105-3.1V3.1204c-.0369-1.5458 1.0856-2.8762 2.6157-3.1 1.6361-.1915 3.1178.9796 3.3093 2.6158.014.1201.0208.241.0202.3619z',
        fill: '#f9ab00',
      },
      { d: 'M4.1326 18.0548c-1.6417 0-2.9726 1.331-2.9726 2.9726C1.16 22.6691 2.4909 24 4.1326 24s2.9726-1.3309 2.9726-2.9726-1.331-2.9726-2.9726-2.9726z', fill: '#e37400' },
      {
        d: 'M12.0054 9.045c-.0171 0-.0342 0-.0513.0003-1.6495.0904-2.9293 1.474-2.891 3.1256v7.9846c0 2.167.9535 3.4825 2.3505 3.763 1.6118.3266 3.1832-.7152 3.5098-2.327.04-.1974.06-.3983.0593-.5998v-8.9585c.003-1.6474-1.33-2.9852-2.9773-2.9882z',
        fill: '#e37400',
      },
    ],
  },
  'google-search-console': { background: WHITE, layers: [{ d: MARK_PATHS.searchConsole, fill: '#458cf5' }] },
  'google-drive': {
    background: WHITE,
    layers: [
      { d: 'M8 1.6h8l8 13.8h-8z', fill: '#ffcf48' },
      { d: 'M8 1.6l4 6.9-8 13.8-4-6.9z', fill: '#11a861' },
      { d: 'M4 22.3l4-6.9h16l-4 6.9z', fill: '#3777e3' },
    ],
  },
  dropbox: { background: WHITE, layers: [{ d: MARK_PATHS.dropbox, fill: '#0061ff' }] },
};

/** The colors of the button of each service this dialog can connect. */
export const CONNECT_BUTTONS: Readonly<Record<Connectable, BrandButton>> = {
  discord: { ink: WHITE, colors: ['#5865f2'] },
  youtube: { ink: WHITE, colors: ['#cc0000'] },
  tiktok: { ink: '#000000', colors: ['#25f4ee', '#fe2c55'] },
  instagram: { ink: WHITE, colors: ['#d62976', '#962fbf', '#4f5bd5'] },
  x: { ink: WHITE, colors: ['#000000'], edge: 'var(--color-line-strong)' },
  meta: { ink: WHITE, colors: ['#0866ff'] },
  google: { ink: '#1f1f1f', colors: [WHITE] },
};

/**
 * The tile of a service.
 *
 * @param mark The identifier of its mark.
 * @returns The tile, or `undefined` for a mark that has no colors here.
 */
export function brandTile(mark: string): BrandTile | undefined {
  return Object.hasOwn(TILES, mark) ? TILES[mark] : undefined;
}

/**
 * What a connect button is painted with.
 *
 * @param button The button's colors.
 * @returns Its CSS background: the color, or a gradient from the first to the last, laid out from the
 *   button's outer edge, since one laid out inside its border starts over under it.
 */
export function buttonBackground({ colors }: BrandButton): string {
  return colors.length === 1 ? colors[0] : `linear-gradient(90deg, ${colors.join(', ')}) border-box`;
}
