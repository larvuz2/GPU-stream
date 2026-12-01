/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * Draws a diagram written in Mermaid's syntax as SVG, from the scene `diagram-layout.ts` lays out.
 *
 * Every shape becomes an SVG element and every label a `<text>` whose characters React escapes:
 * nothing in the source becomes markup, and no `foreignObject` carries HTML. The figure keeps
 * its natural size and shrinks to the width it is given (`max-width: 100%`), and its colors are
 * classes on the site's tokens (`diagram.css`), so a theme reaches it.
 *
 * Text is measured with a canvas in the page's own font, so the boxes fit the words as drawn; a
 * width is cached by font and text, and the cache is dropped once the page's fonts have loaded,
 * since a width measured in the fallback font would leave a label too wide or too narrow.
 * @module
 */
import { useEffect, useId, useMemo, useState, type ReactNode } from 'react';
import { layoutDiagram } from './diagram-layout';
import { LINE_HEIGHT, pathData, type Marker, type Measure, type Shape } from './diagram-scene';
import './diagram.css';

/** Props of {@link Diagram}. */
interface DiagramProps {
  /** The diagram's source, in Mermaid's syntax. */
  source: string;
  /** Opens the diagram larger; given, the figure is a button that does so. */
  onEnlarge?: () => void;
}

/** Widths measured so far, by the fonts' state, font, and text. */
const widths = new Map<string, number>();

/** The canvas text is measured with: `undefined` before it is made, `null` where none can be. */
let context: CanvasRenderingContext2D | null | undefined;

/** The page's font family, read once from its token. */
let family: string | undefined;

/**
 * Measures a run of text in the page's font.
 *
 * @param text The text.
 * @param size The font size, in pixels.
 * @param weight The font weight.
 * @param fonts Which state of the page's fonts the width is for.
 * @returns Its width, in pixels.
 */
function measureText(text: string, size: number, weight: number, fonts: number): number {
  const key = `${fonts}|${weight}|${size}|${text}`;
  const known = widths.get(key);
  if (known !== undefined) {
    return known;
  }
  context ??= document.createElement('canvas').getContext('2d');
  family ??= getComputedStyle(document.documentElement).getPropertyValue('--font-sans').trim() || 'sans-serif';
  let width = text.length * size * 0.56;
  if (context !== null) {
    context.font = `${weight} ${size}px ${family}`;
    width = context.measureText(text).width;
  }
  widths.set(key, width);
  return width;
}

/**
 * Counts the times the page's fonts finished loading, to lay a diagram out again after they did.
 *
 * @returns A number that changes once the fonts have loaded.
 */
function useFontsLoaded(): number {
  const [loaded, setLoaded] = useState(() => (document.fonts.status === 'loaded' ? 1 : 0));
  useEffect(() => {
    if (loaded > 0) {
      return;
    }
    let current = true;
    void document.fonts.ready.then(() => {
      if (current) {
        widths.clear();
        setLoaded(1);
      }
    });
    return () => {
      current = false;
    };
  }, [loaded]);
  return loaded;
}

/** The markers a path may end on, each drawn in the edge's color. */
const MARKERS: readonly Marker[] = ['arrow', 'open', 'circle', 'cross'];

/**
 * Draws a marker's shape, pointing right, with its tip at the origin's right edge.
 *
 * @param marker The marker.
 * @returns Its shape.
 */
function markerShape(marker: Marker): ReactNode {
  switch (marker) {
    case 'arrow':
      return <path className="dg-marker" d="M0 0 L10 5 L0 10 Z" />;
    case 'open':
      return <path className="dg-marker-line" d="M1 1 L9 5 L1 9" />;
    case 'circle':
      return <circle className="dg-marker-ring" cx="5" cy="5" r="4" />;
    case 'cross':
      return <path className="dg-marker-line" d="M1 1 L9 9 M9 1 L1 9" />;
  }
}

/**
 * Draws one shape of a scene.
 *
 * @param shape The shape.
 * @param key Its key among its siblings.
 * @param marker Writes the reference to one of the scene's markers.
 * @returns The element.
 */
function drawShape(shape: Shape, key: number, marker: (name: Marker | null) => string | undefined): ReactNode {
  switch (shape.type) {
    case 'rect':
      return <rect key={key} className={shape.className} x={shape.x} y={shape.y} width={shape.width} height={shape.height} rx={shape.rx} />;
    case 'circle':
      return <circle key={key} className={shape.className} cx={shape.cx} cy={shape.cy} r={shape.r} />;
    case 'polygon':
      return <polygon key={key} className={shape.className} points={shape.points.map(([x, y]) => `${x.toFixed(1)},${y.toFixed(1)}`).join(' ')} />;
    case 'line':
      return <line key={key} className={shape.className} x1={shape.x1} y1={shape.y1} x2={shape.x2} y2={shape.y2} />;
    case 'path':
      return (
        <path
          key={key}
          className={shape.className}
          d={pathData(shape.commands)}
          markerStart={marker(shape.start)}
          markerEnd={marker(shape.end)}
        />
      );
    case 'text': {
      const step = shape.size * LINE_HEIGHT;
      const first = shape.y - ((shape.lines.length - 1) * step) / 2;
      return (
        <text
          key={key}
          className={shape.className}
          x={shape.x}
          textAnchor={shape.anchor}
          dominantBaseline="central"
          fontSize={shape.size}
          fontWeight={shape.weight}
        >
          {shape.lines.map((line, at) => (
            // A label's lines never reorder, and two of them may read the same.
            <tspan key={at} x={shape.x} y={first + at * step}>
              {line}
            </tspan>
          ))}
        </text>
      );
    }
  }
}

/**
 * Draws a diagram, or says quietly why it cannot.
 *
 * @param props The component's props.
 * @returns The figure, or the reason it is not drawn.
 */
export function Diagram({ source, onEnlarge }: DiagramProps) {
  const fonts = useFontsLoaded();
  const scene = useMemo(() => {
    const measure: Measure = (text, size, weight) => measureText(text, size, weight, fonts);
    return layoutDiagram(source, measure);
  }, [source, fonts]);
  const id = `dg${useId().replace(/[^\w-]/g, '')}`;
  if ('failure' in scene) {
    return (
      <p className="dg-unavailable" role="note">
        {scene.failure}
      </p>
    );
  }
  const used = new Set(scene.shapes.flatMap((shape) => (shape.type === 'path' ? [shape.start, shape.end] : [])));
  const marker = (name: Marker | null): string | undefined => (name === null ? undefined : `url(#${id}-${name})`);
  const figure = (
    <svg
      className="dg"
      viewBox={`0 0 ${scene.width} ${scene.height}`}
      width={scene.width}
      height={scene.height}
      role="img"
      aria-label={scene.summary}
    >
      <title>{scene.summary}</title>
      <defs>
        {MARKERS.filter((name) => used.has(name)).map((name) => (
          <marker
            key={name}
            id={`${id}-${name}`}
            viewBox="0 0 10 10"
            refX={name === 'cross' ? 5 : 9}
            refY="5"
            markerWidth="9"
            markerHeight="9"
            markerUnits="userSpaceOnUse"
            orient="auto-start-reverse"
          >
            {markerShape(name)}
          </marker>
        ))}
      </defs>
      {scene.shapes.map((shape, at) => drawShape(shape, at, marker))}
    </svg>
  );
  if (onEnlarge === undefined) {
    return figure;
  }
  return (
    <button type="button" className="dg-enlarge" aria-label={`Enlarge: ${scene.summary}`} onClick={onEnlarge}>
      {figure}
    </button>
  );
}
