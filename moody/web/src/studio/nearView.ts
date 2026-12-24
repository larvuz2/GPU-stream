/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * Holding a file back until its card is near the view, so a long conversation fetches only the
 * sound and video a person scrolls to.
 * @module
 */
import { useEffect, useRef, useState, type RefObject } from 'react';

/** How far outside the view, in CSS pixels, a card's sound and video are given their address. */
const NEAR_VIEW_MARGIN = '600px';

/**
 * Says whether an element has come near the view, and stays true once it has.
 *
 * @returns The ref to put on the element, and whether it has been near the view.
 */
export function useNearView<T extends Element>(): [RefObject<T | null>, boolean] {
  const ref = useRef<T>(null);
  const [near, setNear] = useState(false);
  useEffect(() => {
    const element = ref.current;
    if (element === null || near) {
      return;
    }
    const observer = new IntersectionObserver(
      (entries) => {
        if (entries.some((entry) => entry.isIntersecting)) {
          setNear(true);
        }
      },
      { rootMargin: NEAR_VIEW_MARGIN },
    );
    observer.observe(element);
    return () => {
      observer.disconnect();
    };
  }, [near]);
  return [ref, near];
}
