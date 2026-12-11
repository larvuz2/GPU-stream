/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * The card that starts an Unreal game from one of its templates (`kind: "unreal_templates"` in
 * `moody/STUDIO.md`), read as the `pick` the page already draws.
 *
 * The control plane sends the templates as entries of the registry (`id`, `name`, `line`), not as
 * a tree of components, so the page owns how a template looks: {@link templatesCard} turns the
 * card into a `components` card of one instant `pick`, a tile per template in the registry's
 * order, each over a pixel icon drawn here, its name, and its line. Everything after that is the
 * pick's: one press locks the card with `{template: <id>}` (the input's id is the card's `sets`),
 * the tile pressed stays marked and the others step back, the tiles are buttons named by their
 * words, and the grid is three to a row, two on a narrow card. The rest of the page reads the
 * card through this one function too ({@link cardOf}), so its answer is described as any pick's
 * is: the template's name.
 *
 * The tiles carry no recommendation and no countdown: an instant card never counts down, and the
 * registry's own order already puts its default first.
 *
 * The icons are drawn for Moody, cell by cell, in the grid language of the studio's other pixel
 * icons (twelve cells a side, outlines over fills): each shows how its kind of game is seen, not
 * any engine's artwork. A template this build has no drawing for gets the catalog's gamepad, so
 * every tile is the same shape.
 * @module
 */
import type { UnrealTemplate } from '../../lib/api';
import { catalog } from '../../lib/catalog';
import type { UiData } from './tree';

/** What the card's answer is keyed by where the event names nothing (`sets`). */
const TEMPLATE_FIELD = 'template';

/** A figure seen from behind, walking up a path into the level: third person. */
const BEHIND = [
  '000001100000',
  '000011110000',
  '000011110000',
  '000001100000',
  '000111111000',
  '001011110100',
  '001011110100',
  '000010010000',
  '000010010000',
  '000110011000',
  '001000000100',
  '010000000010',
];

/** A figure seen from above in a room, beside the mark a click leaves: top down. */
const ABOVE = [
  '111111111111',
  '100000000001',
  '100000000001',
  '100011110001',
  '101110011101',
  '101110011101',
  '100011110001',
  '100000000001',
  '100000000101',
  '100000001111',
  '100000000101',
  '111111111111',
];

/** A car from the side: racing. */
const CAR = [
  '000000000000',
  '000000000000',
  '000011111000',
  '000110101100',
  '011111111111',
  '111111111111',
  '110001110001',
  '001110001110',
  '001010001010',
  '001110001110',
  '000000000000',
  '000000000000',
];

/** A crosshair, as seen down the sights: shooter. */
const CROSSHAIR = [
  '000011110000',
  '001100001100',
  '010001100010',
  '010000000010',
  '100000000001',
  '111001100111',
  '111001100111',
  '100000000001',
  '010000000010',
  '010001100010',
  '001100001100',
  '000011110000',
];

/** A figure in the air between a low ledge and a high one: platformer. */
const LEDGES = [
  '000000000000',
  '000000110000',
  '000001111000',
  '000000110000',
  '000001101100',
  '000010010000',
  '000000001000',
  '000000000000',
  '000000011111',
  '000000010001',
  '111110010001',
  '100010010001',
];

/** A figure in profile, running along the ground: side scroller. */
const PROFILE = [
  '000000000000',
  '000011000000',
  '000011100000',
  '000011000000',
  '000111100000',
  '001011010000',
  '000011000000',
  '000110100000',
  '001100010000',
  '001000010000',
  '111111111111',
  '000000000000',
];

/** Each template's icon, by the registry's id. */
const ICONS: Readonly<Record<string, readonly string[]>> = {
  'third-person': BEHIND,
  'top-down': ABOVE,
  racing: CAR,
  shooter: CROSSHAIR,
  platformer: LEDGES,
  'side-scroller': PROFILE,
};

/**
 * Finds a template's icon.
 *
 * @param id The template's id.
 * @returns Its drawing, else the catalog's gamepad, else none (the tile is then its words).
 */
function iconOf(id: string): readonly string[] | undefined {
  return Object.hasOwn(ICONS, id) ? ICONS[id] : catalog.icons.gamepad;
}

/**
 * Builds the `pick` a template card is drawn as.
 *
 * @param templates The templates, in the order the card gives them.
 * @param field The id the answer is keyed by.
 * @returns The component tree.
 */
function pickOf(templates: readonly UnrealTemplate[], field: string): unknown {
  return {
    type: 'pick',
    id: field,
    columns: 3,
    options: templates.map((template) => {
      const icon = iconOf(template.id);
      return {
        value: template.id,
        label: template.name,
        note: template.line,
        ...(icon === undefined ? {} : { icon }),
      };
    }),
  };
}

/**
 * Reads a template card as the `components` card of one instant pick it is drawn as.
 *
 * @param ui A card of kind `unreal_templates`.
 * @returns The same card, its templates as tiles.
 */
export function templatesCard(ui: UiData): UiData {
  return {
    ...ui,
    kind: 'components',
    spec: pickOf(ui.templates ?? [], ui.sets ?? TEMPLATE_FIELD),
    submit: null,
    instant: true,
  };
}

/**
 * Reads any card as the page draws it: a template card as its pick, every other card as it came.
 *
 * @param ui The card.
 * @returns The card to draw and to describe the answer of.
 */
export function cardOf(ui: UiData): UiData {
  return ui.kind === 'unreal_templates' ? templatesCard(ui) : ui;
}
