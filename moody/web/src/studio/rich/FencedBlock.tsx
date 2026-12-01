/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * A fenced block of a reply, shown as what its language says it is.
 *
 * The language of the fence's info string decides the view:
 *
 * - `html`: the page running live in its sandbox (`HtmlPreview.tsx`), with its source a tab away
 *   and a larger view in a dialog. A code block shows `<button>` as text; this shows the button.
 * - `svg` (or `xml` that is an SVG): the picture, drawn by an `img` element from a `data:` address,
 *   where a script in it never runs.
 * - `mermaid`: the diagram (`Diagram.tsx`), with its text a tab away.
 * - `math`, `latex`, `tex`: display math (`MathView.tsx`).
 * - `markdown`, `md`: a document, drawn by the reply's own renderer, with its source a tab away.
 * - `csv`, `tsv`: a spreadsheet (`Tables.tsx`).
 * - `chart`: a chart (`ChartBlock.tsx`).
 * - `slides`: a deck (`SlidesBlock.tsx`).
 * - anything else: highlighted code (`CodeBlock.tsx`).
 *
 * A block that is still being written, its closing fence not yet arrived, shows as code whatever
 * its language: a half-written page, diagram, or table would only flicker through broken states.
 * Every view keeps a copy button, which copies the source.
 * @module
 */
import { useId, useMemo, useState, type ReactNode } from 'react';
import { Maximize2 } from 'lucide-react';
import { Dialog } from '../../components/Dialog';
import { BlockFrame, IconButton } from './BlockFrame';
import { ChartBlock } from './ChartBlock';
import { CodeBlock, CodeBody } from './CodeBlock';
import { Diagram } from './Diagram';
import { diagramKind } from './diagram-layout';
import { HtmlPreview } from './HtmlPreview';
import { MathView } from './MathView';
import { SlidesBlock } from './SlidesBlock';
import { SheetBlock } from './Tables';

/** What a fenced block is shown as. */
type FenceView = 'html' | 'svg' | 'mermaid' | 'math' | 'markdown' | 'csv' | 'tsv' | 'chart' | 'slides' | 'code';

/**
 * Says what a fenced block is shown as.
 *
 * @param language The language of its info string, lowercase.
 * @param text The block's text, which tells an SVG written as `xml`.
 * @returns The view.
 */
function fenceView(language: string, text: string): FenceView {
  switch (language) {
    case 'html':
    case 'htm':
    case 'xhtml':
      return 'html';
    case 'svg':
      return 'svg';
    case 'xml':
      return /^\s*(?:<\?xml[^>]*>\s*)?<svg[\s>]/i.test(text) ? 'svg' : 'code';
    case 'mermaid':
    case 'mmd':
      return 'mermaid';
    case 'math':
    case 'latex':
    case 'tex':
    case 'katex':
      return 'math';
    case 'markdown':
    case 'md':
      return 'markdown';
    case 'csv':
      return 'csv';
    case 'tsv':
      return 'tsv';
    case 'chart':
      return 'chart';
    case 'slides':
    case 'deck':
      return 'slides';
    default:
      return 'code';
  }
}

/** Props of {@link FencedBlock}. */
interface FencedBlockProps {
  /** The language of the info string, lowercase, or `''`. */
  language: string;
  /** The block's text. */
  text: string;
  /** Whether its closing fence has arrived. */
  closed: boolean;
  /** Renders Markdown, for a document or a deck. */
  prose: (text: string) => ReactNode;
}

/**
 * Renders a fenced block.
 *
 * @param props The component's props.
 * @returns The block's view.
 */
export function FencedBlock({ language, text, closed, prose }: FencedBlockProps) {
  const view = fenceView(language, text);
  if (!closed || view === 'code') {
    return <CodeBlock language={language} text={text} />;
  }
  switch (view) {
    case 'html':
      return <HtmlBlock text={text} />;
    case 'svg':
      return <SvgBlock text={text} />;
    case 'mermaid':
      return <DiagramBlock text={text} />;
    case 'math':
      return <MathBlock tex={text} />;
    case 'markdown':
      return <DocumentBlock text={text} prose={prose} />;
    case 'csv':
      return <SheetBlock text={text} separator="," />;
    case 'tsv':
      return <SheetBlock text={text} separator={'\t'} />;
    case 'chart':
      return <ChartBlock text={text} />;
    case 'slides':
      return <SlidesBlock text={text} prose={prose} />;
  }
}

/** A block seen rendered or as its source. */
const PREVIEW_VIEWS = [
  { id: 'preview', label: 'Preview' },
  { id: 'code', label: 'Code' },
] as const;

/** Props of a block of source. */
interface SourceProps {
  /** The source. */
  text: string;
}

/**
 * Renders a page with its preview, its source, and a larger view.
 *
 * @param props The component's props.
 * @returns The block.
 */
function HtmlBlock({ text }: SourceProps) {
  const [view, setView] = useState<string>('preview');
  const [large, setLarge] = useState(false);
  const title = useId();
  return (
    <BlockFrame
      label="HTML"
      views={PREVIEW_VIEWS}
      view={view}
      onView={setView}
      copy={text}
      flush
      actions={
        <IconButton
          label="Open larger"
          onClick={() => {
            setLarge(true);
          }}
        >
          <Maximize2 className="size-3.5" aria-hidden="true" />
        </IconButton>
      }
    >
      {view === 'preview' ? <HtmlPreview html={text} title="Page preview" /> : <CodeBody language="html" text={text} />}
      <Dialog
        open={large}
        onClose={() => {
          setLarge(false);
        }}
        labelledBy={title}
        wide
      >
        <p id={title} className="mono pr-10 text-xs text-muted">
          Page preview
        </p>
        <div className="rich-html-large">
          <HtmlPreview html={text} title="Page preview, larger" large />
        </div>
      </Dialog>
    </BlockFrame>
  );
}

/**
 * Renders an SVG picture, inert, with its source a tab away.
 *
 * @param props The component's props.
 * @returns The block.
 */
function SvgBlock({ text }: SourceProps) {
  const [view, setView] = useState<string>('preview');
  const address = useMemo(() => `data:image/svg+xml;charset=utf-8,${encodeURIComponent(text)}`, [text]);
  return (
    <BlockFrame label="SVG" views={PREVIEW_VIEWS} view={view} onView={setView} copy={text} flush>
      {view === 'preview' ? (
        <div className="rich-svg">
          <img src={address} alt="The SVG picture" />
        </div>
      ) : (
        <CodeBody language="svg" text={text} />
      )}
    </BlockFrame>
  );
}

/** A diagram seen drawn or as its text. */
const DIAGRAM_VIEWS = [
  { id: 'preview', label: 'Diagram' },
  { id: 'code', label: 'Code' },
] as const;

/**
 * Renders a diagram with its text a tab away and a larger view.
 *
 * @param props The component's props.
 * @returns The block.
 */
function DiagramBlock({ text }: SourceProps) {
  const drawn = diagramKind(text) !== null;
  const [view, setView] = useState<string>(drawn ? 'preview' : 'code');
  const [large, setLarge] = useState(false);
  const title = useId();
  const enlarge = (): void => {
    setLarge(true);
  };
  return (
    <BlockFrame
      label="Diagram"
      views={DIAGRAM_VIEWS}
      view={view}
      onView={setView}
      copy={text}
      flush={view === 'code'}
      actions={
        drawn ? (
          <IconButton label="Open larger" onClick={enlarge}>
            <Maximize2 className="size-3.5" aria-hidden="true" />
          </IconButton>
        ) : null
      }
    >
      {view === 'preview' ? <Diagram source={text} onEnlarge={enlarge} /> : <CodeBody language="mermaid" text={text} />}
      <Dialog
        open={large}
        onClose={() => {
          setLarge(false);
        }}
        labelledBy={title}
        wide
      >
        <p id={title} className="mono pr-10 text-xs text-muted">
          Diagram
        </p>
        <div className="rich-diagram-large">
          <Diagram source={text} />
        </div>
      </Dialog>
    </BlockFrame>
  );
}

/** Props of {@link MathBlock}. */
interface MathBlockProps {
  /** The formula, in TeX. */
  tex: string;
}

/**
 * Renders display math.
 *
 * @param props The component's props.
 * @returns The formula.
 */
export function MathBlock({ tex }: MathBlockProps) {
  return (
    <div className="rich-math-block">
      <MathView tex={tex} display />
    </div>
  );
}

/** A document seen rendered or as its Markdown. */
const DOCUMENT_VIEWS = [
  { id: 'preview', label: 'Preview' },
  { id: 'code', label: 'Markdown' },
] as const;

/** Props of {@link DocumentBlock}. */
interface DocumentBlockProps {
  /** The document's Markdown. */
  text: string;
  /** Renders Markdown. */
  prose: (text: string) => ReactNode;
}

/**
 * Renders a document the agent wrote out, with its Markdown a tab away.
 *
 * @param props The component's props.
 * @returns The block.
 */
function DocumentBlock({ text, prose }: DocumentBlockProps) {
  const [view, setView] = useState<string>('preview');
  return (
    <BlockFrame label="Document" views={DOCUMENT_VIEWS} view={view} onView={setView} copy={text} flush={view === 'code'}>
      {view === 'preview' ? <div className="rich-document">{prose(text)}</div> : <CodeBody language="markdown" text={text} />}
    </BlockFrame>
  );
}
