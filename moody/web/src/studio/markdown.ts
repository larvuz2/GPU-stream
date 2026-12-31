/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * GitHub Flavored Markdown, as the agent writes it, parsed into plain data.
 *
 * The agent's text is model output, so it is never handed to the browser as HTML: it is parsed
 * here into blocks and inline runs, and `Prose.tsx` builds React elements from them, which escape
 * every character of text. Raw HTML is not a construct here: a tag reads as the characters it is,
 * with one exception, `<br>`, which tables lean on for a line break inside a cell.
 *
 * Blocks: paragraphs (a single line break inside one is kept, since the agent writes short lines
 * on purpose), ATX and setext headings of six levels, bulleted, numbered, and task lists that nest
 * by indentation, fenced code (backticks or tildes, any length, with the language of its info
 * string), display math (`$$` or `\[` on lines of their own), quotes that hold any blocks and
 * GitHub's alerts (`> [!NOTE]`), tables with their column alignment, and rules. A paragraph that
 * is nothing but pictures, or one link to a picture, a video, a sound, or a document, becomes an
 * embed, which shows the file itself.
 *
 * Inline: code spans of any number of backticks, **strong**, *emphasis* (or `_emphasis_` between
 * non-word characters), ~~strikethrough~~, backslash escapes, links and pictures whose address is
 * `http` or `https` (a picture also takes a `data:` address of a raster image; any other scheme is
 * left as text), bare and angle-bracketed web addresses, math (`$x$` by Pandoc's rule, so prices do
 * not read as formulas: the opening `$` is followed by a non-space, the closing one follows a
 * non-space and precedes no digit; also `$$x$$` and `\(x\)`), and library tags (`@mara`), which
 * the conversation turns into references to the library.
 *
 * List items are lenient where models are: a line belongs to an item once it is indented past the
 * item's marker by two spaces, even where the item's text starts further in, so a sub-list under
 * `1.` indented by two still nests. Indented code blocks are not a construct: indentation only
 * ever nests.
 *
 * Every scan is bounded: a search for a closing delimiter looks a fixed distance ahead
 * ({@link SEARCH_WINDOW}), blocks nest at most {@link MAX_DEPTH} deep, and nothing backtracks, so a
 * hostile or merely long reply costs time in proportion to its length.
 * @module
 */

/** How a table's column is aligned. */
export type Align = 'left' | 'center' | 'right' | null;

/** The kinds of GitHub's alert quotes. */
export type AlertKind = 'note' | 'tip' | 'important' | 'warning' | 'caution';

/** A run of inline content. */
export type Inline =
  | { kind: 'text'; text: string }
  | { kind: 'code'; text: string }
  | { kind: 'strong'; children: Inline[] }
  | { kind: 'em'; children: Inline[] }
  | { kind: 'strike'; children: Inline[] }
  | { kind: 'link'; href: string; children: Inline[] }
  | { kind: 'image'; src: string; alt: string }
  | { kind: 'math'; tex: string }
  | { kind: 'break' }
  | { kind: 'tag'; tag: string };

/** What an embedded file is, by the extension of its address. */
export type EmbedKind = 'image' | 'video' | 'audio' | 'file';

/** A file a paragraph of its own shows. */
export interface Embed {
  kind: EmbedKind;
  /** Its address. */
  url: string;
  /** What the text called it: a picture's alternative text or a link's words, else the file's name. */
  label: string;
}

/** One item of a list. */
export interface ListItem {
  /** Whether a task item's box is checked; `null` for an item that is not a task. */
  checked: boolean | null;
  /** What the item holds. */
  blocks: Block[];
}

/** A block of the text. */
export type Block =
  | { kind: 'paragraph'; lines: Inline[][] }
  | { kind: 'heading'; level: 1 | 2 | 3 | 4 | 5 | 6; content: Inline[] }
  | { kind: 'list'; ordered: boolean; start: number; items: ListItem[] }
  | { kind: 'code'; language: string; text: string; closed: boolean }
  | { kind: 'math'; tex: string; closed: boolean }
  | { kind: 'quote'; alert: AlertKind | null; blocks: Block[] }
  | { kind: 'table'; align: Align[]; head: Inline[][]; rows: Inline[][][] }
  | { kind: 'embed'; items: Embed[] }
  | { kind: 'rule' };

/** How far ahead a search for a closing delimiter looks, in characters. */
const SEARCH_WINDOW = 4096;

/** How far ahead a search for the bracket that closes a link's words looks. */
const LINK_TEXT_WINDOW = 1024;

/** How deep quotes and lists nest before what is deeper reads as text. */
const MAX_DEPTH = 16;

/** How many columns a table keeps; a wider one keeps its first ones. */
const MAX_COLUMNS = 64;

const FENCE_OPEN = /^( {0,3})(`{3,}|~{3,})(.*)$/;
const ATX_HEADING = /^ {0,3}(#{1,6})(?:[ \t]+(.*?))?[ \t]*$/;
const SETEXT = /^ {0,3}(=+|-+)[ \t]*$/;
const RULE = /^ {0,3}([-*_])(?:[ \t]*\1){2,}[ \t]*$/;
const QUOTE = /^ {0,3}>[ ]?(.*)$/;
const LIST_MARKER = /^( {0,3})([-*+]|\d{1,9}[.)])(?:([ \t]+)(.*))?$/;
const TASK = /^\[([ xX])\][ \t]+(.*)$/;
const ALERT = /^\[!(NOTE|TIP|IMPORTANT|WARNING|CAUTION)\]\s*$/i;
const DELIMITER_CELL = /^:?-+:?$/;
const MATH_BLOCK_OPEN = /^ {0,3}(\$\$|\\\[)(.*)$/;

/** Extensions of the files each embed kind is, read from the address's path. */
const EXTENSIONS: Readonly<Record<Exclude<EmbedKind, 'file'>, readonly string[]>> = {
  image: ['png', 'jpg', 'jpeg', 'gif', 'webp', 'avif', 'bmp', 'svg'],
  video: ['mp4', 'webm', 'mov', 'm4v', 'ogv'],
  audio: ['mp3', 'wav', 'ogg', 'oga', 'm4a', 'aac', 'flac', 'opus'],
};

/** Extensions of documents a link of its own shows as a file to open. */
const DOCUMENTS: readonly string[] = ['pdf', 'csv', 'tsv', 'xlsx', 'xls', 'docx', 'doc', 'pptx', 'ppt', 'key', 'pages', 'numbers', 'txt', 'md', 'zip', 'glb', 'gltf', 'fbx', 'obj', 'usdz'];

/** Pictures a `data:` address may carry: raster ones, which an `img` element shows inertly. */
const DATA_IMAGE = /^data:image\/(?:png|jpeg|gif|webp|avif);base64,[A-Za-z0-9+/=\s]+$/;

/** Characters a backslash escapes. */
const ESCAPABLE = '!"#$%&\'()*+,-./:;<=>?@[\\]^_`{|}~';

/**
 * Parses text into blocks.
 *
 * @param source The text.
 * @returns Its blocks, in order.
 */
export function parseMarkdown(source: string): Block[] {
  const lines = source.replaceAll('\r\n', '\n').replaceAll('\r', '\n').split('\n').map(expandTabs);
  return parseBlocks(lines, 0);
}

/**
 * Widens the tabs that lead a line to four spaces each, so indentation is counted in one unit.
 *
 * @param line The line.
 * @returns The line with its leading tabs widened.
 */
function expandTabs(line: string): string {
  let index = 0;
  let lead = '';
  while (index < line.length && (line[index] === ' ' || line[index] === '\t')) {
    lead += line[index] === '\t' ? '    ' : ' ';
    index += 1;
  }
  return index === 0 ? line : lead + line.slice(index);
}

/**
 * Counts the spaces that lead a line.
 *
 * @param line The line.
 * @returns How many.
 */
function indentOf(line: string): number {
  let count = 0;
  while (count < line.length && line[count] === ' ') {
    count += 1;
  }
  return count;
}

/**
 * Whether a line holds nothing but white space.
 *
 * @param line The line.
 * @returns `true` for a blank line.
 */
function isBlank(line: string): boolean {
  return line.trim() === '';
}

/**
 * Whether a line starts a block other than a paragraph, and so ends one it follows.
 *
 * @param line The line.
 * @returns `true` where the line opens a fence, a heading, a rule, a quote, a list, or display math.
 */
function startsBlock(line: string): boolean {
  return (
    FENCE_OPEN.test(line) ||
    ATX_HEADING.test(line) ||
    RULE.test(line) ||
    QUOTE.test(line) ||
    MATH_BLOCK_OPEN.test(line) ||
    listMarker(line) !== null
  );
}

/** A list item's marker as one line opens it. */
interface Marker {
  /** Whether the list is numbered. */
  ordered: boolean;
  /** The bullet character, or the numbered list's delimiter. */
  symbol: string;
  /** An ordered item's number. */
  number: number;
  /** The spaces before the marker. */
  indent: number;
  /** Where the item's text starts. */
  content: number;
  /** The text on the marker's line. */
  text: string;
}

/**
 * Reads a list item's marker.
 *
 * @param line The line.
 * @returns The marker, or `null` where the line opens no item.
 */
function listMarker(line: string): Marker | null {
  const match = LIST_MARKER.exec(line);
  if (match === null) {
    return null;
  }
  const lead = match[1] ?? '';
  const mark = match[2] ?? '';
  const gap = match[3] ?? '';
  const text = match[4] ?? '';
  // A marker needs a space after it, unless the item is empty.
  if (gap === '' && text !== '') {
    return null;
  }
  const ordered = /\d/.test(mark.charAt(0));
  // Text that starts five or more spaces in is the item's text after one space.
  const spaces = gap.length > 4 ? 1 : Math.max(gap.length, 1);
  return {
    ordered,
    symbol: ordered ? mark.slice(-1) : mark,
    number: ordered ? Number(mark.slice(0, -1)) : 1,
    indent: lead.length,
    content: lead.length + mark.length + spaces,
    text: gap.length > 4 ? ' '.repeat(gap.length - 1) + text : text,
  };
}

/**
 * Splits a table row into its cells: on each `|` that is neither escaped nor inside a code span.
 *
 * @param line The row.
 * @returns The cells, trimmed, without the empty ones the row's outer pipes make.
 */
function splitRow(line: string): string[] {
  const cells: string[] = [];
  let cell = '';
  let index = 0;
  const text = line.trim();
  while (index < text.length) {
    const character = text.charAt(index);
    if (character === '\\' && text.charAt(index + 1) === '|') {
      cell += '|';
      index += 2;
      continue;
    }
    if (character === '`') {
      let run = 0;
      while (text.charAt(index + run) === '`') {
        run += 1;
      }
      const fence = '`'.repeat(run);
      const end = text.indexOf(fence, index + run);
      if (end !== -1 && end - index < SEARCH_WINDOW) {
        cell += text.slice(index, end + run);
        index = end + run;
        continue;
      }
      cell += fence;
      index += run;
      continue;
    }
    if (character === '|') {
      cells.push(cell);
      cell = '';
      index += 1;
      continue;
    }
    cell += character;
    index += 1;
  }
  cells.push(cell);
  if (text.startsWith('|')) {
    cells.shift();
  }
  if (text.endsWith('|') && !text.endsWith('\\|') && cells.length > 0) {
    cells.pop();
  }
  return cells.map((one) => one.trim()).slice(0, MAX_COLUMNS);
}

/**
 * Reads a table's delimiter row.
 *
 * @param line The line.
 * @returns Each column's alignment, or `null` where the line is no delimiter row.
 */
function delimiterRow(line: string): Align[] | null {
  if (!line.includes('-') || !/^[\s|:-]+$/.test(line)) {
    return null;
  }
  const cells = splitRow(line);
  if (cells.length === 0 || !cells.every((cell) => DELIMITER_CELL.test(cell))) {
    return null;
  }
  return cells.map((cell): Align => {
    const left = cell.startsWith(':');
    const right = cell.endsWith(':');
    return left && right ? 'center' : right ? 'right' : left ? 'left' : null;
  });
}

/**
 * Parses lines into blocks.
 *
 * @param lines The lines, their leading tabs widened.
 * @param depth How deep in quotes and lists these lines are.
 * @returns Their blocks, in order.
 */
function parseBlocks(lines: readonly string[], depth: number): Block[] {
  const blocks: Block[] = [];
  let paragraph: string[] = [];

  const flush = (): void => {
    if (paragraph.length > 0) {
      blocks.push(paragraphBlock(paragraph));
      paragraph = [];
    }
  };

  let index = 0;
  while (index < lines.length) {
    const line = lines[index] ?? '';

    if (isBlank(line)) {
      flush();
      index += 1;
      continue;
    }

    const fence = FENCE_OPEN.exec(line);
    if (fence !== null && !(fence[2]?.startsWith('`') === true && fence[3]?.includes('`') === true)) {
      flush();
      const indent = fence[1]?.length ?? 0;
      const marker = fence[2] ?? '```';
      const language = (fence[3] ?? '').trim().split(/\s+/)[0]?.toLowerCase() ?? '';
      const closing = new RegExp(`^ {0,3}${marker.startsWith('`') ? '`' : '~'}{${String(marker.length)},}[ \\t]*$`);
      const body: string[] = [];
      let closed = false;
      index += 1;
      while (index < lines.length) {
        const current = lines[index] ?? '';
        if (closing.test(current)) {
          closed = true;
          index += 1;
          break;
        }
        body.push(current.slice(Math.min(indent, indentOf(current))));
        index += 1;
      }
      blocks.push({ kind: 'code', language, text: body.join('\n'), closed });
      continue;
    }

    const math = MATH_BLOCK_OPEN.exec(line);
    if (math !== null) {
      const opener = math[1] ?? '$$';
      const closer = opener === '$$' ? '$$' : '\\]';
      const rest = (math[2] ?? '').trimEnd();
      // A line that also closes, `$$x$$`, is a block of its own only when nothing follows.
      if (rest.endsWith(closer) && rest.length >= closer.length) {
        flush();
        blocks.push({ kind: 'math', tex: rest.slice(0, -closer.length).trim(), closed: true });
        index += 1;
        continue;
      }
      if (!rest.includes(closer)) {
        flush();
        const body = [rest];
        let closed = false;
        index += 1;
        while (index < lines.length) {
          const current = (lines[index] ?? '').trimEnd();
          index += 1;
          if (current.endsWith(closer)) {
            body.push(current.slice(0, -closer.length));
            closed = true;
            break;
          }
          body.push(current);
        }
        blocks.push({ kind: 'math', tex: body.join('\n').trim(), closed });
        continue;
      }
    }

    if (paragraph.length > 0) {
      const setext = SETEXT.exec(line);
      if (setext !== null) {
        const content = paragraph.map((one) => one.trim()).join(' ');
        paragraph = [];
        blocks.push({ kind: 'heading', level: setext[1]?.startsWith('=') === true ? 1 : 2, content: parseInline(content) });
        index += 1;
        continue;
      }
    }

    if (RULE.test(line)) {
      flush();
      blocks.push({ kind: 'rule' });
      index += 1;
      continue;
    }

    const heading = ATX_HEADING.exec(line);
    if (heading !== null) {
      flush();
      const depthOf = heading[1]?.length ?? 1;
      const text = (heading[2] ?? '').replace(/[ \t]+#+$/, '').replace(/^#+$/, '');
      blocks.push({ kind: 'heading', level: headingLevel(depthOf), content: parseInline(text) });
      index += 1;
      continue;
    }

    if (line.includes('|')) {
      const align = delimiterRow(lines[index + 1] ?? '');
      const head = splitRow(line);
      if (align !== null && head.length === align.length) {
        flush();
        const rows: Inline[][][] = [];
        index += 2;
        while (index < lines.length) {
          const current = lines[index] ?? '';
          if (isBlank(current) || (!current.includes('|') && startsBlock(current))) {
            break;
          }
          const cells = splitRow(current);
          rows.push(align.map((_, column) => parseInline(cells[column] ?? '')));
          index += 1;
        }
        blocks.push({ kind: 'table', align, head: head.map(parseInline), rows });
        continue;
      }
    }

    if (depth < MAX_DEPTH && QUOTE.test(line)) {
      flush();
      const quoted: string[] = [];
      while (index < lines.length) {
        const current = lines[index] ?? '';
        const match = QUOTE.exec(current);
        if (match !== null) {
          quoted.push(match[1] ?? '');
        } else if (!isBlank(current) && quoted.length > 0 && !isBlank(quoted.at(-1) ?? '') && !startsBlock(current)) {
          // A lazy line carries on the quote's paragraph.
          quoted.push(current.trim());
        } else {
          break;
        }
        index += 1;
      }
      const alert = ALERT.exec(quoted[0] ?? '');
      blocks.push({
        kind: 'quote',
        alert: alert === null ? null : alertKind(alert[1] ?? ''),
        blocks: parseBlocks(alert === null ? quoted : quoted.slice(1), depth + 1),
      });
      continue;
    }

    const marker = depth < MAX_DEPTH ? listMarker(line) : null;
    // An empty item, or a numbered one that does not start at 1, interrupts no paragraph.
    const interrupts = marker !== null && marker.text.trim() !== '' && (!marker.ordered || marker.number === 1);
    if (marker !== null && (paragraph.length === 0 || interrupts)) {
      flush();
      const parsed = parseList(lines, index, depth);
      blocks.push(parsed.block);
      index = parsed.next;
      continue;
    }

    paragraph.push(line.trim());
    index += 1;
  }
  flush();
  return blocks;
}

/**
 * Narrows a count of `#` to a heading level.
 *
 * @param count How many `#` the heading has, 1 to 6.
 * @returns The level.
 */
function headingLevel(count: number): 1 | 2 | 3 | 4 | 5 | 6 {
  switch (count) {
    case 1:
      return 1;
    case 2:
      return 2;
    case 3:
      return 3;
    case 4:
      return 4;
    case 5:
      return 5;
    default:
      return 6;
  }
}

/**
 * Names an alert's kind.
 *
 * @param word The word in its brackets.
 * @returns The kind.
 */
function alertKind(word: string): AlertKind {
  switch (word.toLowerCase()) {
    case 'tip':
      return 'tip';
    case 'important':
      return 'important';
    case 'warning':
      return 'warning';
    case 'caution':
      return 'caution';
    default:
      return 'note';
  }
}

/**
 * Parses a list that starts at a line.
 *
 * @param lines The lines.
 * @param first The index of the line with the list's first marker.
 * @param depth How deep the list is.
 * @returns The list, and the index of the first line after it.
 */
function parseList(lines: readonly string[], first: number, depth: number): { block: Block; next: number } {
  const opening = listMarker(lines[first] ?? '');
  const items: ListItem[] = [];
  let index = first;
  while (index < lines.length && opening !== null) {
    const marker = listMarker(lines[index] ?? '');
    if (marker?.ordered !== opening.ordered || (marker.ordered && marker.symbol !== opening.symbol)) {
      break;
    }
    // A line belongs to the item once it is two spaces past the marker, or at the item's text.
    const child = Math.min(marker.content, marker.indent + 2);
    const body: string[] = [marker.text];
    index += 1;
    while (index < lines.length) {
      const current = lines[index] ?? '';
      if (isBlank(current)) {
        let ahead = index + 1;
        while (ahead < lines.length && isBlank(lines[ahead] ?? '')) {
          ahead += 1;
        }
        if (ahead < lines.length && indentOf(lines[ahead] ?? '') >= child) {
          while (index < ahead) {
            body.push('');
            index += 1;
          }
          continue;
        }
        break;
      }
      const indent = indentOf(current);
      if (indent >= child) {
        body.push(current.slice(Math.min(indent, marker.content)));
        index += 1;
        continue;
      }
      const last = body.at(-1) ?? '';
      if (!isBlank(last) && !startsBlock(current) && !current.includes('|')) {
        // A lazy line carries on the item's paragraph.
        body.push(current.trim());
        index += 1;
        continue;
      }
      break;
    }
    const task = TASK.exec(body[0] ?? '');
    if (task !== null) {
      body[0] = task[2] ?? '';
    }
    items.push({
      checked: task === null ? null : task[1] !== ' ',
      blocks: parseBlocks(body, depth + 1),
    });
    // The list goes on past blank lines to its next item.
    let ahead = index;
    while (ahead < lines.length && isBlank(lines[ahead] ?? '')) {
      ahead += 1;
    }
    const next = listMarker(lines[ahead] ?? '');
    if (next === null || next.indent >= child || next.ordered !== opening.ordered) {
      break;
    }
    index = ahead;
  }
  return {
    block: { kind: 'list', ordered: opening?.ordered ?? false, start: opening?.number ?? 1, items },
    next: index,
  };
}

/**
 * Builds a paragraph's block: an embed where it is nothing but files to show.
 *
 * @param lines The paragraph's lines, trimmed.
 * @returns The block.
 */
function paragraphBlock(lines: readonly string[]): Block {
  const parsed = lines.map(parseInline);
  const embeds = embedsOf(parsed);
  return embeds === null ? { kind: 'paragraph', lines: parsed } : { kind: 'embed', items: embeds };
}

/**
 * Reads the files a paragraph shows, where showing them is all it does.
 *
 * @param lines The paragraph's runs, line by line.
 * @returns The files, or `null` where the paragraph has text besides: any number of pictures, or one link to a file.
 */
function embedsOf(lines: readonly Inline[][]): Embed[] | null {
  const runs = lines.flat().filter((run) => !(run.kind === 'text' && run.text.trim() === '') && run.kind !== 'break');
  if (runs.length === 0) {
    return null;
  }
  if (runs.every((run) => run.kind === 'image')) {
    return runs.map((run): Embed => {
      const kind = embedKind(run.src);
      return { kind: kind === 'file' ? 'image' : kind, url: run.src, label: run.alt || fileName(run.src) };
    });
  }
  const only = runs.length === 1 ? runs[0] : undefined;
  if (only?.kind === 'link') {
    const kind = embedKind(only.href);
    if (kind !== 'file' || DOCUMENTS.includes(extensionOf(only.href))) {
      const words = plainText(only.children);
      return [{ kind, url: only.href, label: words === only.href ? fileName(only.href) : words }];
    }
  }
  return null;
}

/**
 * Reads the extension of an address's path.
 *
 * @param url The address.
 * @returns The extension, lowercase, or `''`.
 */
function extensionOf(url: string): string {
  if (url.startsWith('data:')) {
    return '';
  }
  try {
    const path = new URL(url).pathname;
    const dot = path.lastIndexOf('.');
    return dot === -1 || dot < path.lastIndexOf('/') ? '' : path.slice(dot + 1).toLowerCase();
  } catch {
    return '';
  }
}

/**
 * Says what kind of file an address is, by its extension.
 *
 * @param url The address.
 * @returns The kind; `file` for anything that is not a picture, a video, or a sound.
 */
export function embedKind(url: string): EmbedKind {
  if (url.startsWith('data:image/')) {
    return 'image';
  }
  const extension = extensionOf(url);
  for (const kind of ['image', 'video', 'audio'] as const) {
    if (EXTENSIONS[kind].includes(extension)) {
      return kind;
    }
  }
  return 'file';
}

/**
 * Reads the name of the file an address points at.
 *
 * @param url The address.
 * @returns The last segment of its path, decoded, or the address itself.
 */
export function fileName(url: string): string {
  if (url.startsWith('data:')) {
    return 'Picture';
  }
  try {
    const segment = new URL(url).pathname.split('/').filter(Boolean).at(-1);
    return segment === undefined ? url : decodeURIComponent(segment);
  } catch {
    return url;
  }
}

/**
 * Reads the plain words of inline runs.
 *
 * @param runs The runs.
 * @returns Their text, without formatting.
 */
export function plainText(runs: readonly Inline[]): string {
  return runs
    .map((run) => {
      switch (run.kind) {
        case 'text':
        case 'code':
          return run.text;
        case 'math':
          return run.tex;
        case 'image':
          return run.alt;
        case 'tag':
          return `@${run.tag}`;
        case 'break':
          return ' ';
        case 'strong':
        case 'em':
        case 'strike':
        case 'link':
          return plainText(run.children);
      }
    })
    .join('');
}

/**
 * Whether a character is a letter, a digit, or an underscore.
 *
 * @param character One character, or `undefined` past either end of the text.
 * @returns `true` for a word character.
 */
function isWordCharacter(character: string | undefined): boolean {
  return character !== undefined && /[\p{L}\p{N}_]/u.test(character);
}

/**
 * Whether a character is white space or past either end of the text.
 *
 * @param character One character, or `''` past either end.
 * @returns `true` for space.
 */
function isSpace(character: string): boolean {
  return character.trim() === '';
}

/**
 * Whether an address may be linked to: only the web's own schemes are.
 *
 * @param href The address.
 * @returns `true` for an absolute `http` or `https` address.
 */
function isSafeHref(href: string): boolean {
  if (!URL.canParse(href)) {
    return false;
  }
  const { protocol } = new URL(href);
  return protocol === 'https:' || protocol === 'http:';
}

/**
 * Whether a picture's address may be shown: a web address, or a raster picture carried inline.
 *
 * @param src The address.
 * @returns `true` where an `img` element may load it.
 */
function isSafeImage(src: string): boolean {
  return isSafeHref(src) || DATA_IMAGE.test(src);
}

/**
 * Finds a string ahead, within {@link SEARCH_WINDOW}.
 *
 * @param text The text.
 * @param needle What to find.
 * @param from Where to start.
 * @returns Its index, or -1.
 */
function findAhead(text: string, needle: string, from: number): number {
  const window = text.slice(from, from + SEARCH_WINDOW + needle.length);
  const found = window.indexOf(needle);
  return found === -1 ? -1 : from + found;
}

/**
 * Reads a link's destination and title: `(address "title")`, with parentheses balanced.
 *
 * @param text The text.
 * @param open The index of the opening parenthesis.
 * @returns The address and the index past the closing parenthesis, or `null`.
 */
function destination(text: string, open: number): { href: string; end: number } | null {
  let index = open + 1;
  while (text.charAt(index) === ' ') {
    index += 1;
  }
  let href = '';
  if (text.charAt(index) === '<') {
    const close = findAhead(text, '>', index + 1);
    if (close === -1) {
      return null;
    }
    href = text.slice(index + 1, close);
    index = close + 1;
  } else {
    let depth = 0;
    const limit = Math.min(text.length, open + SEARCH_WINDOW);
    while (index < limit) {
      const character = text.charAt(index);
      if (character === '\\' && index + 1 < limit) {
        href += text.charAt(index + 1);
        index += 2;
        continue;
      }
      if (character === '(') {
        depth += 1;
      } else if (character === ')') {
        if (depth === 0) {
          break;
        }
        depth -= 1;
      } else if (character === ' ') {
        break;
      }
      href += character;
      index += 1;
    }
  }
  while (text.charAt(index) === ' ') {
    index += 1;
  }
  const quote = text.charAt(index);
  if (quote === '"' || quote === "'") {
    const close = findAhead(text, quote, index + 1);
    if (close === -1) {
      return null;
    }
    index = close + 1;
    while (text.charAt(index) === ' ') {
      index += 1;
    }
  }
  return text.charAt(index) === ')' ? { href: href.trim(), end: index + 1 } : null;
}

/**
 * Finds the bracket that closes a link's text, with brackets balanced.
 *
 * @param text The text.
 * @param open The index of the opening bracket.
 * @returns The index of the closing bracket, or -1.
 */
function closingBracket(text: string, open: number): number {
  let depth = 0;
  const limit = Math.min(text.length, open + LINK_TEXT_WINDOW);
  for (let index = open + 1; index < limit; index += 1) {
    const character = text.charAt(index);
    if (character === '\\') {
      index += 1;
    } else if (character === '[') {
      depth += 1;
    } else if (character === ']') {
      if (depth === 0) {
        return index;
      }
      depth -= 1;
    }
  }
  return -1;
}

/**
 * Finds the `$` that closes inline math by Pandoc's rule: after a non-space, before no digit.
 *
 * @param text The text.
 * @param open The index of the opening `$`.
 * @returns The index of the closing `$`, or -1.
 */
function closingDollar(text: string, open: number): number {
  const limit = Math.min(text.length, open + SEARCH_WINDOW);
  for (let index = open + 2; index < limit; index += 1) {
    const character = text.charAt(index);
    if (character === '\\') {
      index += 1;
    } else if (character === '$') {
      return !isSpace(text.charAt(index - 1)) && !/\d/.test(text.charAt(index + 1)) ? index : -1;
    }
  }
  return -1;
}

/** Characters a bare address does not end on, since prose puts them after one. */
const TRAILING_PUNCTUATION = /[.,;:!?)}'"\]*_»”’]+$/;

/** Where a bare address stops: space, an angle bracket, or the punctuation of a script that writes no spaces. */
const ADDRESS_END = /[\s<>。，、！？；：（）【】「」『』《》]/;

/** A bare address without its scheme: `www.`, a domain, and a dot more. */
const WWW_ADDRESS = /^www\.[^./\s]+\.[^./\s]/i;

/** A web address found in text: where it goes, and how it was written. */
export interface Address {
  /** The address to open, with its scheme. */
  href: string;
  /** The characters of the text that are the address. */
  text: string;
}

/**
 * Reads the bare web address that begins at a place in a text, if one does: `http://`, `https://`,
 * or `www.`, not in the middle of a word, without the punctuation, closing bracket, or quote prose
 * puts after it. A closing parenthesis stays where the address opened one.
 *
 * @param text The text.
 * @param index Where the address would begin.
 * @returns The address, or `null` where none begins there.
 */
function addressAt(text: string, index: number): Address | null {
  const before = text.charAt(index - 1);
  const schemed = text.startsWith('https://', index) || text.startsWith('http://', index);
  if (!schemed && !(text.startsWith('www.', index) && !/[./@]/.test(before))) {
    return null;
  }
  // A script that writes no spaces runs straight into an address, so only a Latin word holds one.
  if (/\w/.test(before)) {
    return null;
  }
  let end = index;
  while (end < text.length && !ADDRESS_END.test(text.charAt(end))) {
    end += 1;
  }
  let shown = text.slice(index, end).replace(TRAILING_PUNCTUATION, '');
  while (text.charAt(index + shown.length) === ')' && shown.split('(').length > shown.split(')').length) {
    shown += ')';
  }
  if (!schemed && !WWW_ADDRESS.test(shown)) {
    return null;
  }
  const href = schemed ? shown : `https://${shown}`;
  return isSafeHref(href) ? { href, text: shown } : null;
}

/**
 * Splits words that are not Markdown, such as what a person typed, at their web addresses, found as
 * the answers' are ({@link parseInline}); every other character stays as it is.
 *
 * @param text The words.
 * @returns The pieces in order, an {@link Address} for each address and a string for the rest.
 */
export function splitAddresses(text: string): (string | Address)[] {
  const pieces: (string | Address)[] = [];
  let taken = 0;
  for (let index = 0; index < text.length; index += 1) {
    const address = addressAt(text, index);
    if (address !== null) {
      if (index > taken) {
        pieces.push(text.slice(taken, index));
      }
      pieces.push(address);
      taken = index + address.text.length;
      index = taken - 1;
    }
  }
  if (taken < text.length) {
    pieces.push(text.slice(taken));
  }
  return pieces;
}

/** The line breaks HTML writes, which a table cell may hold. */
const LINE_BREAK = /^<br\s*\/?>/i;

/**
 * Parses one line or cell into inline runs.
 *
 * @param text The text.
 * @returns Its runs, in order.
 */
export function parseInline(text: string): Inline[] {
  return parseRuns(text, 0);
}

/**
 * Parses inline runs, nested at most {@link MAX_DEPTH} deep.
 *
 * @param text The text.
 * @param depth How deep in emphasis and links the text is.
 * @returns Its runs, in order.
 */
function parseRuns(text: string, depth: number): Inline[] {
  const runs: Inline[] = [];
  let plain = '';
  const pushPlain = (): void => {
    if (plain !== '') {
      runs.push({ kind: 'text', text: plain });
      plain = '';
    }
  };
  const push = (run: Inline): void => {
    pushPlain();
    runs.push(run);
  };
  const inner = (part: string): Inline[] => (depth < MAX_DEPTH ? parseRuns(part, depth + 1) : [{ kind: 'text', text: part }]);
  // A link or a picture needs a closing bracket after its opening one; past the last there is none.
  const lastBracket = text.lastIndexOf(']');

  let index = 0;
  while (index < text.length) {
    const character = text.charAt(index);
    const before = index > 0 ? text.charAt(index - 1) : undefined;

    if (character === '\\') {
      const next = text.charAt(index + 1);
      if (next === '(') {
        const end = findAhead(text, '\\)', index + 2);
        if (end > index + 2) {
          push({ kind: 'math', tex: text.slice(index + 2, end).trim() });
          index = end + 2;
          continue;
        }
      }
      if (next !== '' && ESCAPABLE.includes(next)) {
        plain += next;
        index += 2;
        continue;
      }
    }

    if (character === '`') {
      let run = 0;
      while (text.charAt(index + run) === '`') {
        run += 1;
      }
      const fence = '`'.repeat(run);
      let end = findAhead(text, fence, index + run);
      // The closing run is exactly as long as the opening one.
      while (end !== -1 && text.charAt(end + run) === '`') {
        let past = end;
        while (text.charAt(past) === '`') {
          past += 1;
        }
        end = findAhead(text, fence, past);
      }
      if (end !== -1) {
        const body = text.slice(index + run, end);
        const trimmed = body.length > 2 && body.startsWith(' ') && body.endsWith(' ') && body.trim() !== '' ? body.slice(1, -1) : body;
        push({ kind: 'code', text: trimmed });
        index = end + run;
        continue;
      }
      plain += fence;
      index += run;
      continue;
    }

    if (character === '$') {
      if (text.startsWith('$$', index)) {
        const end = findAhead(text, '$$', index + 2);
        if (end > index + 2) {
          push({ kind: 'math', tex: text.slice(index + 2, end).trim() });
          index = end + 2;
          continue;
        }
      } else if (!isSpace(text.charAt(index + 1)) && !isWordCharacter(before)) {
        const end = closingDollar(text, index);
        if (end !== -1) {
          push({ kind: 'math', tex: text.slice(index + 1, end) });
          index = end + 1;
          continue;
        }
      }
    }

    if (character === '<') {
      const lineBreak = LINE_BREAK.exec(text.slice(index, index + 8));
      if (lineBreak !== null) {
        push({ kind: 'break' });
        index += lineBreak[0].length;
        continue;
      }
      const close = findAhead(text, '>', index + 1);
      const href = close === -1 ? '' : text.slice(index + 1, close);
      if (close !== -1 && !/\s/.test(href) && isSafeHref(href)) {
        push({ kind: 'link', href, children: [{ kind: 'text', text: href }] });
        index = close + 1;
        continue;
      }
    }

    if (text.startsWith('***', index) && !isSpace(text.charAt(index + 3))) {
      const end = findAhead(text, '***', index + 3);
      if (end > index + 3 && !isSpace(text.charAt(end - 1))) {
        push({ kind: 'strong', children: [{ kind: 'em', children: inner(text.slice(index + 3, end)) }] });
        index = end + 3;
        continue;
      }
    }

    if ((text.startsWith('**', index) || (text.startsWith('__', index) && !isWordCharacter(before))) && !isSpace(text.charAt(index + 2))) {
      const marker = text.slice(index, index + 2);
      const end = findAhead(text, marker, index + 2);
      if (end > index + 2 && !isSpace(text.charAt(end - 1))) {
        push({ kind: 'strong', children: inner(text.slice(index + 2, end)) });
        index = end + 2;
        continue;
      }
    }

    if (text.startsWith('~~', index) && !isSpace(text.charAt(index + 2))) {
      const end = findAhead(text, '~~', index + 2);
      if (end > index + 2 && !isSpace(text.charAt(end - 1))) {
        push({ kind: 'strike', children: inner(text.slice(index + 2, end)) });
        index = end + 2;
        continue;
      }
    }

    if ((character === '*' || (character === '_' && !isWordCharacter(before))) && !isSpace(text.charAt(index + 1))) {
      const end = findAhead(text, character, index + 1);
      const closes =
        end > index + 1 &&
        !isSpace(text.charAt(end - 1)) &&
        (character === '*' || !isWordCharacter(text.charAt(end + 1)));
      if (closes) {
        push({ kind: 'em', children: inner(text.slice(index + 1, end)) });
        index = end + 1;
        continue;
      }
    }

    if (character === '!' && text.charAt(index + 1) === '[' && index < lastBracket) {
      const close = closingBracket(text, index + 1);
      const target = close !== -1 && text.charAt(close + 1) === '(' ? destination(text, close + 1) : null;
      if (target !== null && isSafeImage(target.href)) {
        push({ kind: 'image', src: target.href, alt: text.slice(index + 2, close) });
        index = target.end;
        continue;
      }
    }

    if (character === '[' && index < lastBracket) {
      const close = closingBracket(text, index);
      const target = close > index + 1 && text.charAt(close + 1) === '(' ? destination(text, close + 1) : null;
      if (target !== null && isSafeHref(target.href)) {
        push({ kind: 'link', href: target.href, children: inner(text.slice(index + 1, close)) });
        index = target.end;
        continue;
      }
    }

    const address = addressAt(text, index);
    if (address !== null) {
      push({ kind: 'link', href: address.href, children: [{ kind: 'text', text: address.text }] });
      index += address.text.length;
      continue;
    }

    if (character === '@' && !isWordCharacter(before) && before !== '@') {
      const match = /^[\p{L}\p{N}][\p{L}\p{N}_-]*/u.exec(text.slice(index + 1, index + 65));
      if (match !== null) {
        const tag = match[0].replace(/-+$/, '');
        push({ kind: 'tag', tag });
        index += 1 + tag.length;
        continue;
      }
    }

    plain += character;
    index += 1;
  }
  pushPlain();
  return runs;
}
