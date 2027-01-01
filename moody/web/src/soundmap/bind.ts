/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * Writes a number into anything a picture is made of, by a path, knowing no library.
 *
 * | Target | Path | What is written |
 * |---|---|---|
 * | a Three.js material or a plain shader's uniforms | `uniforms.uGlow.value` | the field |
 * | a Three.js object, a Babylon mesh, a PixiJS sprite | `position.y`, `rotation.z`, `alpha` | the field |
 * | the same | `scale` | all its parts at once (`setScalar`, `setAll`, or `set`) |
 * | a page's element | `style.--glow`, `style.opacity`, `style.transform` | the style, with the unit or the text asked for |
 * | an SVG element | `attr.r`, `attr.stroke-width` | the attribute |
 * | anything | a function in place of the target | it is called with the value |
 * @module
 */

/** Reads and writes one number of a target. */
export interface Slot {
  /** The number there now, or `null` where there is none to start from. */
  read(): number | null;
  /** Writes a number, or the text it was made into. */
  write(value: number | string): void;
}

/** Whether a value can hold fields. */
function holds(value: unknown): value is object {
  return (typeof value === 'object' && value !== null) || typeof value === 'function';
}

/** A function that takes one number. */
type Setter = (value: number) => unknown;

/** Whether a value is a function, which the caller then uses as one of a single number. */
function isSetter(value: unknown): value is Setter {
  return typeof value === 'function';
}

/** The ways the libraries set every part of a vector to one number, the surest first. */
const WHOLE_SETTERS = ['setScalar', 'setAll', 'set'] as const;

/**
 * Finds the number a path names.
 *
 * @param target The object the path starts at.
 * @param path Its fields, with dots between.
 * @returns The slot.
 * @throws {Error} Naming the part of the path that is not there.
 */
export function slotOf(target: object, path: string): Slot {
  const [first = '', ...rest] = path.split('.');
  const style: unknown = first === 'style' ? Reflect.get(target, 'style') : undefined;
  if (holds(style) && rest.length > 0) {
    const name = rest.join('.');
    if (name.startsWith('--') && style instanceof CSSStyleDeclaration) {
      const number = (): number => parseFloat(style.getPropertyValue(name));
      return {
        read: () => (Number.isFinite(number()) ? number() : null),
        write: (value) => {
          style.setProperty(name, String(value));
        },
      };
    }
  }
  if (first === 'attr' && target instanceof Element) {
    const name = rest.join('.');
    const number = (): number => parseFloat(target.getAttribute(name) ?? '');
    return {
      read: () => (Number.isFinite(number()) ? number() : null),
      write: (value) => {
        target.setAttribute(name, String(value));
      },
    };
  }
  const keys = [first, ...rest];
  const last = keys.pop() ?? '';
  let owner = target;
  for (const key of keys) {
    const next: unknown = Reflect.get(owner, key);
    if (!holds(next)) {
      throw new Error(`There is no ${key} to bind ${path} to.`);
    }
    owner = next;
  }
  const held: unknown = Reflect.get(owner, last);
  if (holds(held)) {
    const name = WHOLE_SETTERS.find((one) => isSetter(Reflect.get(held, one)));
    const set: unknown = name === undefined ? undefined : Reflect.get(held, name);
    if (!isSetter(set)) {
      throw new Error(`${path} is not a number: name one of its parts.`);
    }
    return {
      read: () => {
        const part: unknown = Reflect.get(held, 'x');
        return typeof part === 'number' ? part : null;
      },
      write: (value) => {
        set.call(held, Number(value));
      },
    };
  }
  return {
    read: () => {
      const value: unknown = Reflect.get(owner, last);
      const number = typeof value === 'string' ? parseFloat(value) : value;
      return typeof number === 'number' && Number.isFinite(number) ? number : null;
    },
    write: (value) => {
      Reflect.set(owner, last, value);
    },
  };
}
