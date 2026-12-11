/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * Renders the agent's text: GitHub Flavored Markdown as `markdown.ts` parses it, and the rich
 * blocks it carries (`rich/`).
 *
 * Every piece becomes a React element whose text React escapes, so nothing the agent writes is
 * ever markup in the page: code is highlighted as spans, math is MathML built node by node,
 * diagrams are SVG elements, an SVG picture is an inert `img`, and a page the agent wrote runs
 * only in the sandboxed frame an `html` card runs in. A library tag the project has (`@mara`) is
 * a button that opens its asset; one it does not have yet reads as the tag, styled the same but
 * inert. Text that is still being written ends in a caret (`.prose-studio[data-streaming]`),
 * which goes once the text is whole, and a fenced block still being written shows as code until
 * its closing fence arrives.
 *
 * Where it is asked to (`posts`), a post on X the text links to is shown as the post
 * (`rich/XPost.tsx`): in place of a paragraph that is nothing but the link, else after the block
 * whose text first links to it, and once however often it is linked (`rich/xpost.ts`). A text still
 * being written shows its links as links alone, so a post's frame is made once, when the text is
 * whole, keyed by the post's id, rather than for every snapshot of an address still growing.
 * @module
 */
import { Fragment, useMemo, type ReactNode } from 'react';
import { Info, Lightbulb, MessageSquareWarning, OctagonX, TriangleAlert } from 'lucide-react';
import { tagText } from '../lib/format';
import { parseMarkdown, type AlertKind, type Block, type Inline } from './markdown';
import { normalizeTag } from './present';
import { Embeds } from './rich/Embeds';
import { FencedBlock, MathBlock } from './rich/FencedBlock';
import { MathView } from './rich/MathView';
import { MarkdownTable } from './rich/Tables';
import { XPost } from './rich/XPost';
import { placePosts, type PostPlace } from './rich/xpost';
import './rich/rich.css';

/** Props of {@link Prose}. */
interface ProseProps {
  /** The text, in Markdown. */
  text: string;
  /** The library's tags, lowercase and without the `@` (`normalizeTag`), which become references. */
  tags?: ReadonlySet<string>;
  /** Opens the asset a tag names. */
  onTag?: (tag: string) => void;
  /** Whether the text is still being written. */
  streaming?: boolean;
  /** Whether posts on X the text links to show as the posts, once the text is whole. */
  posts?: boolean;
}

/** What every block of a text renders with. */
interface Context {
  /** Renders inline runs. */
  inline: (runs: Inline[]) => ReactNode;
  /** Renders Markdown of a block's own, such as a document or a slide. */
  prose: (text: string) => ReactNode;
}

/**
 * Renders the text.
 *
 * @param props The component's props.
 * @returns The text's blocks.
 */
export function Prose({ text, tags, onTag, streaming = false, posts = false }: ProseProps) {
  const blocks = useMemo(() => parseMarkdown(text), [text]);
  const places = useMemo(() => (posts && !streaming ? placePosts(blocks) : null), [blocks, posts, streaming]);
  const context: Context = {
    inline: (runs) => <InlineRuns runs={runs} tags={tags} onTag={onTag} />,
    prose: (inner) => <Prose text={inner} tags={tags} onTag={onTag} />,
  };
  return (
    <div className="prose-studio" data-streaming={streaming ? true : undefined}>
      {places === null ? <Blocks blocks={blocks} context={context} /> : <BlocksWithPosts blocks={blocks} places={places} context={context} />}
    </div>
  );
}

/** Props of {@link Blocks}. */
interface BlocksProps {
  /** The blocks. */
  blocks: readonly Block[];
  /** What they render with. */
  context: Context;
}

/**
 * Renders blocks.
 *
 * @param props The component's props.
 * @returns The blocks.
 */
function Blocks({ blocks, context }: BlocksProps) {
  // A block's position is its identity: the text only grows at its end as pieces arrive.
  return blocks.map((block, index) => <BlockView key={index} block={block} context={context} />);
}

/** Props of {@link BlocksWithPosts}. */
interface BlocksWithPostsProps extends BlocksProps {
  /** Where each block's posts on X show, block by block (`placePosts`). */
  places: readonly PostPlace[];
}

/**
 * Renders top-level blocks with the posts on X they link to.
 *
 * @param props The component's props.
 * @returns The blocks and the posts, each post keyed by its id so it keeps its frame.
 */
function BlocksWithPosts({ blocks, places, context }: BlocksWithPostsProps) {
  return blocks.flatMap((block, index) => {
    const own = places[index]?.own ?? null;
    if (own !== null && block.kind === 'paragraph') {
      return [<XPost key={`post-${own.id}`} post={own} link={context.inline(block.lines.flat())} />];
    }
    return [
      <BlockView key={index} block={block} context={context} />,
      ...(places[index]?.after ?? []).map((post) => <XPost key={`post-${post.id}`} post={post} link={null} />),
    ];
  });
}

/** Props of {@link BlockView}. */
interface BlockViewProps {
  /** The block. */
  block: Block;
  /** What it renders with. */
  context: Context;
}

/** Each heading level of the text, as an element: the reply sits under the page's own headings. */
const HEADINGS = { 1: 'h3', 2: 'h4', 3: 'h5', 4: 'h6', 5: 'h6', 6: 'h6' } as const;

/** What each alert kind says, and its icon. */
const ALERTS: Readonly<Record<AlertKind, { label: string; icon: ReactNode }>> = {
  note: { label: 'Note', icon: <Info className="size-4" aria-hidden="true" /> },
  tip: { label: 'Tip', icon: <Lightbulb className="size-4" aria-hidden="true" /> },
  important: { label: 'Important', icon: <MessageSquareWarning className="size-4" aria-hidden="true" /> },
  warning: { label: 'Warning', icon: <TriangleAlert className="size-4" aria-hidden="true" /> },
  caution: { label: 'Caution', icon: <OctagonX className="size-4" aria-hidden="true" /> },
};

/**
 * Renders one block.
 *
 * @param props The component's props.
 * @returns The block.
 */
function BlockView({ block, context }: BlockViewProps) {
  const { inline, prose } = context;
  switch (block.kind) {
    case 'paragraph':
      return (
        <p>
          {block.lines.map((line, number) => (
            <Fragment key={number}>
              {number > 0 ? <br /> : null}
              {inline(line)}
            </Fragment>
          ))}
        </p>
      );
    case 'heading': {
      const Heading = HEADINGS[block.level];
      return <Heading data-level={block.level}>{inline(block.content)}</Heading>;
    }
    case 'list': {
      const List = block.ordered ? 'ol' : 'ul';
      const tasks = block.items.some((item) => item.checked !== null);
      return (
        <List start={block.ordered && block.start !== 1 ? block.start : undefined} className={tasks ? 'rich-tasks' : undefined}>
          {block.items.map((item, number) => (
            <li key={number} className={item.checked === null ? undefined : 'rich-task'}>
              {item.checked === null ? null : (
                <span className="rich-check" data-checked={item.checked ? true : undefined} role="img" aria-label={item.checked ? 'Done' : 'To do'} />
              )}
              <Blocks blocks={item.blocks} context={context} />
            </li>
          ))}
        </List>
      );
    }
    case 'code':
      return <FencedBlock language={block.language} text={block.text} closed={block.closed} prose={prose} />;
    case 'math':
      return block.closed ? (
        <MathBlock tex={block.tex} />
      ) : (
        <pre className="rich-code">
          <code>{block.tex}</code>
        </pre>
      );
    case 'quote':
      if (block.alert !== null) {
        const alert = ALERTS[block.alert];
        return (
          <div className="rich-alert" data-kind={block.alert} role="note">
            <p className="rich-alert-title">
              {alert.icon}
              {alert.label}
            </p>
            <div className="rich-alert-body">
              <Blocks blocks={block.blocks} context={context} />
            </div>
          </div>
        );
      }
      return (
        <blockquote>
          <Blocks blocks={block.blocks} context={context} />
        </blockquote>
      );
    case 'table':
      return <MarkdownTable align={block.align} head={block.head} rows={block.rows} inline={inline} />;
    case 'embed':
      return <Embeds items={block.items} />;
    case 'rule':
      return <hr />;
  }
}

/** Props of {@link InlineRuns}. */
interface InlineRunsProps {
  /** The runs to render. */
  runs: Inline[];
  /** The library's tags. */
  tags: ReadonlySet<string> | undefined;
  /** Opens the asset a tag names. */
  onTag: ((tag: string) => void) | undefined;
}

/**
 * Renders inline runs.
 *
 * @param props The component's props.
 * @returns The runs.
 */
function InlineRuns({ runs, tags, onTag }: InlineRunsProps) {
  const inner = (children: Inline[]): ReactNode => <InlineRuns runs={children} tags={tags} onTag={onTag} />;
  return runs.map((run, index) => {
    switch (run.kind) {
      case 'text':
        return <Fragment key={index}>{run.text}</Fragment>;
      case 'code':
        return <code key={index}>{run.text}</code>;
      case 'strong':
        return <strong key={index}>{inner(run.children)}</strong>;
      case 'em':
        return <em key={index}>{inner(run.children)}</em>;
      case 'strike':
        return <del key={index}>{inner(run.children)}</del>;
      case 'link':
        return (
          <a key={index} href={run.href} target="_blank" rel="noopener noreferrer" className="link">
            {inner(run.children)}
          </a>
        );
      case 'image':
        return <img key={index} src={run.src} alt={run.alt} className="rich-inline-image" loading="lazy" referrerPolicy="no-referrer" />;
      case 'math':
        return <MathView key={index} tex={run.tex} display={false} />;
      case 'break':
        return <br key={index} />;
      case 'tag': {
        const known = tags?.has(normalizeTag(run.tag)) === true && onTag !== undefined;
        return known ? (
          <button
            key={index}
            type="button"
            className="tag-chip tag-chip-live"
            title={`Open ${tagText(run.tag)} in the library`}
            onClick={() => {
              onTag(run.tag);
            }}
          >
            {tagText(run.tag)}
          </button>
        ) : (
          <span key={index} className="tag-chip">
            {tagText(run.tag)}
          </span>
        );
      }
    }
  });
}
