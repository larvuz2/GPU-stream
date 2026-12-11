/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * Posts on X that a reply links to, read from its parsed Markdown, and the messages X's embed of
 * one sends its page.
 *
 * An address is a post only where its scheme is `http` or `https`, its host is `x.com` or
 * `twitter.com` (bare, `www.`, or `mobile.`), with no port or credentials, and its path is
 * `/<account>/status/<id>` (or `/i/status/<id>`, `/i/web/status/<id>`), optionally followed by the
 * `/photo/<n>` or `/video/<n>` X appends; its query and fragment are ignored. The id is digits
 * alone, and the embed's address is built from it ({@link embedAddress}), never from the address
 * the reply wrote.
 *
 * {@link placePosts} decides where each post shows in a reply: in place of a paragraph that is
 * nothing but a link to it, else after the top-level block whose text first links to it. A post
 * shows once however often the reply links to it.
 *
 * X's embed page (`platform.twitter.com/embed/Tweet.html`) posts its parent a message for each
 * thing that happens to it, `{"twttr.embed": {"method": "twttr.private.<what>", "params": [{...}]}}`:
 * `resize` with the height its content needs at the frame's width, `rendered` once the post is
 * drawn, and `no_results` where it has no post to draw (deleted, private, or never there).
 * {@link embedMessage} checks one into what the card reads.
 * @module
 */
import { isNumber, isRecord, isString } from '../../lib/narrow';
import type { Block, Inline } from '../markdown';

/** The origin of X's embed page, the only one whose messages a card reads. */
export const EMBED_ORIGIN = 'https://platform.twitter.com';

/** Hosts a post's address may name. */
const HOSTS: ReadonlySet<string> = new Set(['x.com', 'www.x.com', 'mobile.x.com', 'twitter.com', 'www.twitter.com', 'mobile.twitter.com']);

/** A post's path: an account (or `i`, `i/web`), `status`, the id, and the media suffix X appends. */
const POST_PATH = /^\/(?:[A-Za-z0-9_]{1,15}|i|i\/web)\/status\/(\d{1,20})(?:\/(?:photo|video)\/\d)?\/?$/;

/** The tallest a card's frame grows, in pixels, whatever height the embed asks for. */
export const MAX_EMBED_HEIGHT = 2000;

/** A post a reply links to. */
export interface PostLink {
  /** The post's id: digits alone. */
  id: string;
  /** The address the reply wrote, which passed {@link postId}. */
  href: string;
}

/** Where a top-level block's posts show. */
export interface PostPlace {
  /** The post the block is nothing but a link to, shown in its place; `null` where it is not one. */
  own: PostLink | null;
  /** Posts the block links to first, shown after it. */
  after: PostLink[];
}

/** What a message of X's embed says. */
export interface EmbedMessage {
  /** What happened: `resize`, `rendered`, `no_results`, and others the card ignores. */
  method: string;
  /** The height its content needs, in pixels, for a `resize`; else `null`. */
  height: number | null;
}

/**
 * Reads the id of the post on X an address links to.
 *
 * @param href The address.
 * @returns The post's id, digits alone, or `null` where the address is not a post on X.
 */
export function postId(href: string): string | null {
  if (!URL.canParse(href)) {
    return null;
  }
  const url = new URL(href);
  if ((url.protocol !== 'https:' && url.protocol !== 'http:') || url.port !== '' || url.username !== '' || url.password !== '') {
    return null;
  }
  if (!HOSTS.has(url.hostname)) {
    return null;
  }
  return POST_PATH.exec(url.pathname)?.[1] ?? null;
}

/**
 * The address of X's embed of a post, dark and without tracking.
 *
 * @param id The post's id, as {@link postId} read it.
 * @returns The embed page's address.
 */
export function embedAddress(id: string): string {
  const url = new URL('/embed/Tweet.html', EMBED_ORIGIN);
  url.searchParams.set('id', id);
  url.searchParams.set('theme', 'dark');
  url.searchParams.set('dnt', 'true');
  return url.href;
}

/**
 * Reads a link run as a post.
 *
 * @param href The run's address.
 * @returns The post, or `null` where the address is not one.
 */
function postLink(href: string): PostLink | null {
  const id = postId(href);
  return id === null ? null : { id, href };
}

/**
 * Collects the posts inline runs link to, in order.
 *
 * @param runs The runs.
 * @param into Where the posts go.
 */
function postsInRuns(runs: readonly Inline[], into: PostLink[]): void {
  for (const run of runs) {
    switch (run.kind) {
      case 'link': {
        const post = postLink(run.href);
        if (post !== null) {
          into.push(post);
        }
        break;
      }
      case 'strong':
      case 'em':
      case 'strike':
        postsInRuns(run.children, into);
        break;
      default:
        break;
    }
  }
}

/**
 * Collects the posts a block's text links to, in order, through lists, quotes, and tables.
 *
 * @param block The block.
 * @param into Where the posts go.
 */
function postsInBlock(block: Block, into: PostLink[]): void {
  switch (block.kind) {
    case 'paragraph':
      postsInRuns(block.lines.flat(), into);
      break;
    case 'heading':
      postsInRuns(block.content, into);
      break;
    case 'list':
      for (const item of block.items) {
        for (const inner of item.blocks) {
          postsInBlock(inner, into);
        }
      }
      break;
    case 'quote':
      for (const inner of block.blocks) {
        postsInBlock(inner, into);
      }
      break;
    case 'table':
      for (const cell of [...block.head, ...block.rows.flat()]) {
        postsInRuns(cell, into);
      }
      break;
    default:
      break;
  }
}

/**
 * Reads the post a paragraph is nothing but a link to.
 *
 * @param block The block.
 * @returns The post, or `null` where the block is not such a paragraph.
 */
function ownPost(block: Block): PostLink | null {
  if (block.kind !== 'paragraph') {
    return null;
  }
  const runs = block.lines.flat().filter((run) => !(run.kind === 'text' && run.text.trim() === '') && run.kind !== 'break');
  const only = runs.length === 1 ? runs[0] : undefined;
  return only?.kind === 'link' ? postLink(only.href) : null;
}

/**
 * Decides where each post a reply links to shows: in place of a paragraph that is nothing but a
 * link to it, else after the block that first links to it, and once.
 *
 * @param blocks The reply's top-level blocks.
 * @returns Where each block's posts show, block by block.
 */
export function placePosts(blocks: readonly Block[]): PostPlace[] {
  const seen = new Set<string>();
  return blocks.map((block): PostPlace => {
    const own = ownPost(block);
    if (own !== null && !seen.has(own.id)) {
      seen.add(own.id);
      return { own, after: [] };
    }
    const linked: PostLink[] = [];
    postsInBlock(block, linked);
    const after: PostLink[] = [];
    for (const post of linked) {
      if (!seen.has(post.id)) {
        seen.add(post.id);
        after.push(post);
      }
    }
    return { own: null, after };
  });
}

/**
 * Checks a message from X's embed page into what it says.
 *
 * @param data The message's data, as the page posted it.
 * @returns What it says, or `null` where it is not a message of the embed.
 */
export function embedMessage(data: unknown): EmbedMessage | null {
  if (!isRecord(data)) {
    return null;
  }
  const call = data['twttr.embed'];
  if (!isRecord(call) || !isString(call.method) || !call.method.startsWith('twttr.private.')) {
    return null;
  }
  const method = call.method.slice('twttr.private.'.length);
  const first: unknown = Array.isArray(call.params) ? call.params[0] : undefined;
  const height = isRecord(first) && isNumber(first.height) && first.height > 0 ? Math.min(Math.ceil(first.height), MAX_EMBED_HEIGHT) : null;
  return { method, height };
}
