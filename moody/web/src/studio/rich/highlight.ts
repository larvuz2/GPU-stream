/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * Syntax highlighting for the conversation's code blocks: a hand-written scanner per family of
 * languages, with no library behind it.
 *
 * A block's text is cut into tokens, each a run of the text and the kind of thing it is
 * (`keyword`, `string`, `comment`, ...), and the conversation colors a kind with a class
 * (`hl-<kind>`, `highlight.css`). The tokens always add back up to the text exactly, so a
 * highlighted block copies as what the agent wrote. Neighboring runs of one kind are merged as
 * they are made, so a block is a few spans per line rather than one per character.
 *
 * Most languages share one scanner over a {@link Grammar}: comments, strings, numbers, words, and
 * operators, with what each language adds switched on by a flag (template literals with their
 * interpolations, regular expressions, JSX tags, Python's string prefixes and f-strings, Rust's
 * lifetimes and raw strings, C's preprocessor lines, Lua's long brackets, and so on). A word is a
 * keyword, a literal, a type, or a builtin by the grammar's sets; any other word directly before a
 * `(` is a function, and one after a `.` a property. Markup, CSS, JSON, the shell, YAML, the
 * config formats, Markdown, diffs, Dockerfiles, and Makefiles are shaped differently enough to have
 * scanners of their own; markup hands an inline `<script>` or `<style>` to the JavaScript or CSS
 * scanner, and a Dockerfile hands its shell lines to the shell's.
 *
 * The text is the agent's, so it may be long or hostile. Every scanner moves forward through it
 * once: a scan for the end of a string, a comment, or a tag consumes what it read, and the few
 * guesses that look ahead without consuming (whether a `/` opens a regular expression, whether a
 * word is followed by a `(`) are bounded so that each character is looked at a fixed number of
 * times. A regular expression that does not close on its line turns the guess off until the line
 * ends, and nesting (template literals, JSX, braces) is kept on a stack rather than by recursion.
 * The only regular expressions are sticky or anchored ones with no nested repetition. Past
 * {@link MAX_LENGTH} the text is left plain; a fault in a scanner, or tokens that would not add
 * back up to the text, leave it plain too, so a block is never shown wrong.
 * @module
 */

/** What a run of code is, which the conversation colors (`hl-<kind>`). */
export type TokenKind =
  | 'keyword'
  | 'string'
  | 'number'
  | 'comment'
  | 'function'
  | 'type'
  | 'tag'
  | 'attribute'
  | 'property'
  | 'operator'
  | 'punctuation'
  | 'builtin'
  | 'literal'
  | 'regex'
  | 'meta'
  | 'variable'
  | 'inserted'
  | 'deleted'
  | 'heading'
  | 'emphasis';

/** A run of code and what it is: `null` for plain text. */
export interface Token {
  text: string;
  kind: TokenKind | null;
}

/** How long a block may be, in UTF-16 units, before it is shown plain rather than scanned. */
const MAX_LENGTH = 200_000;

/** The scanner a language is read by. */
type Family =
  | 'javascript'
  | 'typescript'
  | 'python'
  | 'markup'
  | 'css'
  | 'json'
  | 'bash'
  | 'console'
  | 'rust'
  | 'go'
  | 'c'
  | 'cpp'
  | 'csharp'
  | 'java'
  | 'kotlin'
  | 'swift'
  | 'sql'
  | 'yaml'
  | 'toml'
  | 'ini'
  | 'lua'
  | 'ruby'
  | 'php'
  | 'diff'
  | 'shader'
  | 'wgsl'
  | 'dockerfile'
  | 'makefile'
  | 'markdown'
  | 'text';

/** A language a fence may name: its scanner, its name, and the variant of that scanner. */
interface Language {
  family: Family;
  label: string;
  /** JSX tags in JavaScript or TypeScript. */
  jsx?: boolean;
  /** `//` comments and `$` variables in CSS. */
  sass?: boolean;
}

/**
 * Names one language under each of its aliases.
 *
 * @param aliases What a fence may call it, lowercase.
 * @param language The language.
 * @returns The table's entries for it.
 */
function named(aliases: readonly string[], language: Language): [string, Language][] {
  return aliases.map((alias): [string, Language] => [alias, language]);
}

/** Every language by every name a fence may give it. */
const LANGUAGES: ReadonlyMap<string, Language> = new Map([
  ...named(['js', 'javascript', 'mjs', 'cjs', 'node'], { family: 'javascript', label: 'JavaScript' }),
  ...named(['jsx'], { family: 'javascript', label: 'JSX', jsx: true }),
  ...named(['ts', 'typescript', 'mts', 'cts'], { family: 'typescript', label: 'TypeScript' }),
  ...named(['tsx'], { family: 'typescript', label: 'TSX', jsx: true }),
  ...named(['python', 'py', 'python3', 'py3', 'gyp'], { family: 'python', label: 'Python' }),
  ...named(['html', 'htm', 'xhtml'], { family: 'markup', label: 'HTML' }),
  ...named(['xml', 'xsl', 'xslt', 'plist', 'rss', 'atom'], { family: 'markup', label: 'XML' }),
  ...named(['svg'], { family: 'markup', label: 'SVG' }),
  ...named(['vue'], { family: 'markup', label: 'Vue' }),
  ...named(['css'], { family: 'css', label: 'CSS' }),
  ...named(['scss', 'sass'], { family: 'css', label: 'SCSS', sass: true }),
  ...named(['less'], { family: 'css', label: 'Less', sass: true }),
  ...named(['json', 'jsonl', 'geojson', 'webmanifest'], { family: 'json', label: 'JSON' }),
  ...named(['jsonc'], { family: 'json', label: 'JSONC' }),
  ...named(['json5'], { family: 'json', label: 'JSON5' }),
  ...named(['bash', 'sh', 'shellscript', 'ksh'], { family: 'bash', label: 'Bash' }),
  ...named(['shell'], { family: 'bash', label: 'Shell' }),
  ...named(['zsh'], { family: 'bash', label: 'Zsh' }),
  ...named(['console', 'shell-session', 'terminal'], { family: 'console', label: 'Console' }),
  ...named(['rust', 'rs'], { family: 'rust', label: 'Rust' }),
  ...named(['go', 'golang'], { family: 'go', label: 'Go' }),
  ...named(['c', 'h'], { family: 'c', label: 'C' }),
  ...named(['cpp', 'c++', 'hpp', 'cc', 'cxx', 'hh', 'hxx', 'ino'], { family: 'cpp', label: 'C++' }),
  ...named(['cs', 'csharp', 'c#'], { family: 'csharp', label: 'C#' }),
  ...named(['java'], { family: 'java', label: 'Java' }),
  ...named(['kotlin', 'kt', 'kts'], { family: 'kotlin', label: 'Kotlin' }),
  ...named(['swift'], { family: 'swift', label: 'Swift' }),
  ...named(['sql', 'mysql', 'postgres', 'postgresql', 'psql', 'pgsql', 'sqlite', 'plsql', 'tsql'], {
    family: 'sql',
    label: 'SQL',
  }),
  ...named(['yaml', 'yml'], { family: 'yaml', label: 'YAML' }),
  ...named(['toml'], { family: 'toml', label: 'TOML' }),
  ...named(['ini', 'cfg', 'conf', 'properties', 'editorconfig', 'desktop'], { family: 'ini', label: 'INI' }),
  ...named(['lua', 'luau'], { family: 'lua', label: 'Lua' }),
  ...named(['ruby', 'rb', 'gemfile', 'rake'], { family: 'ruby', label: 'Ruby' }),
  ...named(['php'], { family: 'php', label: 'PHP' }),
  ...named(['diff', 'patch'], { family: 'diff', label: 'Diff' }),
  ...named(['glsl', 'vert', 'frag', 'comp', 'geom'], { family: 'shader', label: 'GLSL' }),
  ...named(['hlsl', 'fx', 'shader'], { family: 'shader', label: 'HLSL' }),
  ...named(['usf', 'ush'], { family: 'shader', label: 'Unreal shader' }),
  ...named(['wgsl'], { family: 'wgsl', label: 'WGSL' }),
  ...named(['dockerfile', 'docker', 'containerfile'], { family: 'dockerfile', label: 'Dockerfile' }),
  ...named(['makefile', 'make', 'mk', 'mak'], { family: 'makefile', label: 'Makefile' }),
  ...named(['markdown', 'md', 'mdx', 'mkd'], { family: 'markdown', label: 'Markdown' }),
  ...named(['text', 'plaintext', 'txt', 'plain', 'output', 'log'], { family: 'text', label: 'Text' }),
  ...named(['mermaid', 'mmd'], { family: 'text', label: 'Mermaid' }),
  ...named(['csv'], { family: 'text', label: 'CSV' }),
  ...named(['tsv'], { family: 'text', label: 'TSV' }),
  ...named(['math', 'latex', 'tex', 'katex'], { family: 'text', label: 'LaTeX' }),
  ...named(['chart'], { family: 'json', label: 'Chart' }),
  ...named(['slides', 'deck'], { family: 'markdown', label: 'Slides' }),
]);

/**
 * Reads a fence's info string down to the language it names.
 *
 * @param language The info string, such as `ts`, `TypeScript title="a.ts"`, `{.python}`, or `language-js`.
 * @returns Its first word, lowercase, without the decoration around it.
 */
function normalize(language: string): string {
  let word = language.trim().toLowerCase();
  for (const separator of [' ', '\t', ',', '{', '}', ':', '=']) {
    const cut = word.indexOf(separator, separator === '{' ? 1 : 0);
    if (cut > 0) {
      word = word.slice(0, cut);
    }
  }
  word = word.replace(/^[{.]+/, '');
  return word.startsWith('language-') ? word.slice('language-'.length) : word;
}

/**
 * Finds the language a fence names.
 *
 * @param language The fence's info string.
 * @returns The language, or `undefined` for one this module does not know.
 */
function lookUp(language: string): Language | undefined {
  return LANGUAGES.get(normalize(language));
}

/**
 * Names a fence's language for the block's header.
 *
 * @param language The fence's info string.
 * @returns The language's name (`ts` is TypeScript), "Text" for none, and the first word as written for a language this module does not know.
 */
export function languageLabel(language: string): string {
  const trimmed = language.trim();
  if (trimmed === '') {
    return 'Text';
  }
  const found = lookUp(trimmed);
  if (found !== undefined) {
    return found.label;
  }
  const space = trimmed.search(/\s/);
  return space > 0 ? trimmed.slice(0, space) : trimmed;
}

/**
 * Says whether a fence names a language {@link highlight} knows, after its aliases.
 *
 * @param language The fence's info string.
 * @returns `true` for a known language, plain text (`text`, `txt`) included.
 */
export function knowsLanguage(language: string): boolean {
  return lookUp(language) !== undefined;
}

/**
 * Cuts code into tokens by its language.
 *
 * @param code The code.
 * @param language The fence's info string.
 * @returns Tokens whose text adds back up to `code` exactly: one plain token for a language this
 * module does not know, for plain text, and for code past {@link MAX_LENGTH}; none for no code.
 */
export function highlight(code: string, language: string): Token[] {
  if (code === '') {
    return [];
  }
  const found = lookUp(language);
  if (found === undefined || found.family === 'text' || code.length > MAX_LENGTH) {
    return [{ text: code, kind: null }];
  }
  try {
    const out = new Tokens();
    scan(code, found, out);
    const tokens = out.list;
    return tokens.map((token) => token.text).join('') === code ? tokens : [{ text: code, kind: null }];
  } catch {
    return [{ text: code, kind: null }];
  }
}

/** The tokens of a block as they are made, each merged into the last where it is of the same kind. */
class Tokens {
  readonly list: Token[] = [];

  /**
   * Adds a run.
   *
   * @param text The run; an empty one adds nothing.
   * @param kind What it is.
   */
  add(text: string, kind: TokenKind | null): void {
    if (text === '') {
      return;
    }
    const last = this.list.at(-1);
    if (last?.kind === kind) {
      last.text += text;
    } else {
      this.list.push({ text, kind });
    }
  }
}

/**
 * Hands code to the scanner of its language's family.
 *
 * @param code The code.
 * @param language Its language.
 * @param out Where the tokens go.
 */
function scan(code: string, language: Language, out: Tokens): void {
  switch (language.family) {
    case 'markup':
      scanMarkup(code, out);
      return;
    case 'css':
      scanCss(code, out, language.sass === true);
      return;
    case 'json':
      scanJson(code, out);
      return;
    case 'bash':
      scanBash(code, out, true);
      return;
    case 'console':
      scanConsole(code, out);
      return;
    case 'yaml':
      scanYaml(code, out);
      return;
    case 'toml':
      scanConfig(code, out, false);
      return;
    case 'ini':
      scanConfig(code, out, true);
      return;
    case 'diff':
      scanDiff(code, out);
      return;
    case 'markdown':
      scanMarkdown(code, out);
      return;
    case 'dockerfile':
      scanDockerfile(code, out);
      return;
    case 'makefile':
      scanMakefile(code, out);
      return;
    case 'text':
      out.add(code, null);
      return;
    default: {
      const grammar = GRAMMARS[language.family];
      scanCode(code, language.jsx === true ? { ...grammar, jsx: true } : grammar, out);
    }
  }
}

// ---------------------------------------------------------------------------------------------
// Characters

const BACKSLASH = 92;
const NEWLINE = 10;

/** A letter of any script, for the words of code written outside ASCII. */
const LETTER = /\p{L}/u;

/**
 * Says whether a UTF-16 unit is a decimal digit.
 *
 * @param unit The unit, or `NaN` past the end of the text.
 * @returns `true` for `0` to `9`.
 */
function isDigit(unit: number): boolean {
  return unit >= 48 && unit <= 57;
}

/**
 * Says whether a word may start at a position.
 *
 * @param code The text.
 * @param at The position.
 * @param dollar Whether `$` is a letter, as in JavaScript.
 * @returns `true` for a letter, `_`, or (with `dollar`) `$`.
 */
function isWordStart(code: string, at: number, dollar = false): boolean {
  const unit = code.charCodeAt(at);
  if ((unit >= 65 && unit <= 90) || (unit >= 97 && unit <= 122) || unit === 95) {
    return true;
  }
  if (dollar && unit === 36) {
    return true;
  }
  return unit > 127 && LETTER.test(code.charAt(at));
}

/**
 * Says whether a word goes on at a position.
 *
 * @param code The text.
 * @param at The position.
 * @param dollar Whether `$` is a letter.
 * @returns `true` for a letter, a digit, `_`, or (with `dollar`) `$`.
 */
function isWordPart(code: string, at: number, dollar = false): boolean {
  return isDigit(code.charCodeAt(at)) || isWordStart(code, at, dollar);
}

/**
 * Says whether a UTF-16 unit is white space.
 *
 * @param unit The unit.
 * @returns `true` for a space, a tab, a line break, a form feed, or a vertical tab.
 */
function isSpace(unit: number): boolean {
  return unit === 32 || unit === 9 || unit === 10 || unit === 13 || unit === 12 || unit === 11;
}

/**
 * Finds the end of the word that starts at a position.
 *
 * @param code The text.
 * @param from Where the word starts.
 * @param dollar Whether `$` is a letter.
 * @param dash Whether `-` goes on a word, as in CSS.
 * @returns The position past its last character.
 */
function wordEnd(code: string, from: number, dollar = false, dash = false): number {
  let at = from;
  while (at < code.length && (isWordPart(code, at, dollar) || (dash && code.charCodeAt(at) === 45))) {
    at += 1;
  }
  return at;
}

/**
 * Finds the end of a run of white space.
 *
 * @param code The text.
 * @param from Where it starts.
 * @param lines Whether line breaks are part of it.
 * @returns The position past its last character.
 */
function spaceEnd(code: string, from: number, lines = true): number {
  let at = from;
  while (at < code.length) {
    const unit = code.charCodeAt(at);
    if (!isSpace(unit) || (!lines && (unit === NEWLINE || unit === 13))) {
      break;
    }
    at += 1;
  }
  return at;
}

/**
 * Finds the end of a line.
 *
 * @param code The text.
 * @param from A position on the line.
 * @returns The position of its line break, or the end of the text.
 */
function lineEnd(code: string, from: number): number {
  const at = code.indexOf('\n', from);
  return at === -1 ? code.length : at;
}

/**
 * Finds the end of a quoted string.
 *
 * @param code The text.
 * @param from The position just past the opening quote.
 * @param quote The quote that closes it.
 * @param escapes Whether a backslash escapes the next character.
 * @param multiline Whether the string goes on past a line break; one that does not ends unclosed at it.
 * @param doubling Whether a doubled quote stands for one, as in SQL.
 * @returns The position past the closing quote, or where the unclosed string stops.
 */
function stringEnd(code: string, from: number, quote: string, escapes: boolean, multiline: boolean, doubling = false): number {
  const closing = quote.charCodeAt(0);
  let at = from;
  while (at < code.length) {
    const unit = code.charCodeAt(at);
    if (escapes && unit === BACKSLASH) {
      at += 2;
      continue;
    }
    if (unit === closing) {
      if (doubling && code.charCodeAt(at + 1) === closing) {
        at += 2;
        continue;
      }
      return at + 1;
    }
    if (unit === NEWLINE && !multiline) {
      return at;
    }
    at += 1;
  }
  return code.length;
}

/**
 * Finds the end of a string closed by a sequence of characters, such as `"""`.
 *
 * @param code The text.
 * @param from The position just past the opening sequence.
 * @param closing The sequence that closes it.
 * @param escapes Whether a backslash escapes the next character.
 * @returns The position past the closing sequence, or the end of the text for an unclosed one.
 */
function sequenceEnd(code: string, from: number, closing: string, escapes: boolean): number {
  if (!escapes) {
    const at = code.indexOf(closing, from);
    return at === -1 ? code.length : at + closing.length;
  }
  let at = from;
  while (at < code.length) {
    if (code.charCodeAt(at) === BACKSLASH) {
      at += 2;
    } else if (code.startsWith(closing, at)) {
      return at + closing.length;
    } else {
      at += 1;
    }
  }
  return code.length;
}

/**
 * Finds the end of a number: decimal, hexadecimal, binary, or octal, with separators, a
 * fraction, an exponent, and a suffix (`10px`, `1.5f`, `42u64`, `7n`).
 *
 * @param code The text.
 * @param from Where the number starts: at a digit, or at a `.` before one.
 * @returns The position past its last character.
 */
function numberEnd(code: string, from: number): number {
  let at = from;
  const radix = code.charAt(at + 1);
  if (code.charAt(at) === '0' && 'xXbBoO'.includes(radix) && radix !== '') {
    at += 2;
  } else {
    while (isDigit(code.charCodeAt(at)) || code.charAt(at) === '_') {
      at += 1;
    }
    if (code.charAt(at) === '.' && isDigit(code.charCodeAt(at + 1))) {
      at += 1;
      while (isDigit(code.charCodeAt(at)) || code.charAt(at) === '_') {
        at += 1;
      }
    }
    if (code.charAt(at) === 'e' || code.charAt(at) === 'E') {
      const sign = code.charAt(at + 1) === '+' || code.charAt(at + 1) === '-' ? 1 : 0;
      if (isDigit(code.charCodeAt(at + 1 + sign))) {
        at += 1 + sign;
        while (isDigit(code.charCodeAt(at))) {
          at += 1;
        }
      }
    }
  }
  while (at < code.length && isWordPart(code, at)) {
    at += 1;
  }
  return at;
}

/**
 * Builds a set of words.
 *
 * @param list The words, separated by spaces.
 * @returns The set.
 */
function words(list: string): ReadonlySet<string> {
  return new Set(list.split(' ').filter((word) => word !== ''));
}

// ---------------------------------------------------------------------------------------------
// The shared scanner

/** What a language is made of, for the shared scanner. */
interface Grammar {
  /** Words that are keywords. */
  keywords: ReadonlySet<string>;
  /** Words that are types. */
  types?: ReadonlySet<string>;
  /** Words that name what the language or its library provides. */
  builtins?: ReadonlySet<string>;
  /** Words that are values: `true`, `null`, `None`. */
  literals?: ReadonlySet<string>;
  /** What starts a comment that runs to the end of the line. */
  lineComments?: readonly string[];
  /** What opens and closes a comment that may span lines. */
  blockComments?: readonly (readonly [string, string])[];
  /** Whether a `/*` comment nests, as in Rust and Swift. */
  nestedComments?: boolean;
  /** The quotes that open a string with escapes, ended by a line break. */
  quotes: string;
  /** Of those, the ones whose strings go on past a line break. */
  multilineQuotes?: string;
  /** Quotes whose strings have no escapes and go on past line breaks (Go's backtick). */
  rawQuotes?: string;
  /** Whether a tripled quote opens a string that runs to the same three again. */
  tripleQuotes?: boolean;
  /** Whether a backtick opens a template literal with `${...}` in it. */
  template?: boolean;
  /** Whether a `/` where a value may start opens a regular expression. */
  regex?: boolean;
  /** Whether a `<` where a value may start opens a JSX tag. */
  jsx?: boolean;
  /** Whether keywords are matched in any case, as in SQL. */
  caseInsensitive?: boolean;
  /** Whether a capitalized word is a type. */
  capitalTypes?: boolean;
  /** Whether `@name` is an annotation or a decorator. */
  annotations?: boolean;
  /** Whether a `#` that starts a line is a preprocessor line. */
  preprocessor?: boolean;
  /** Whether `$` is a letter. */
  dollarWords?: boolean;
  /** Whether `$name` is a variable, as in PHP. */
  dollarVariables?: boolean;
  /** The prefixes a word may put directly before a string (`r`, `b`, `f`), lowercase. */
  stringPrefixes?: ReadonlySet<string>;
  /** Whether a doubled quote stands for one inside a string. */
  quoteDoubling?: boolean;
  /** Quotes that open a quoted name rather than a string, as in SQL. */
  nameQuotes?: string;
  /** Python: f-strings show their `{...}` as code. */
  python?: boolean;
  /** Rust: lifetimes, raw strings, macros, and attributes. */
  rust?: boolean;
  /** C++: raw strings. */
  cpp?: boolean;
  /** C#: verbatim and interpolated strings. */
  csharp?: boolean;
  /** Lua: long brackets. */
  lua?: boolean;
  /** Ruby: symbols, instance and global variables, and `=begin` comments. */
  ruby?: boolean;
  /** PHP: `<?php` and `?>`. */
  php?: boolean;
}

const C_COMMENTS = { lineComments: ['//'], blockComments: [['/*', '*/']] } satisfies Partial<Grammar>;

const JS_KEYWORDS =
  'break case catch class const continue debugger default delete do else export extends finally for function if import in instanceof let new return super switch this throw try typeof var void while with yield async await of static get set from as';
const JS_LITERALS = words('true false null undefined NaN Infinity');
const JS_BUILTINS = words(
  'console window document globalThis Math JSON Object Array String Number Boolean Promise Map Set WeakMap WeakSet Symbol BigInt Date RegExp Error TypeError Reflect Proxy Intl require module exports process fetch setTimeout clearTimeout setInterval clearInterval structuredClone queueMicrotask',
);

const C_TYPES =
  'void char short int long float double signed unsigned bool _Bool size_t ssize_t ptrdiff_t intptr_t uintptr_t int8_t int16_t int32_t int64_t uint8_t uint16_t uint32_t uint64_t wchar_t char8_t char16_t char32_t FILE';
const C_KEYWORDS =
  'auto break case const continue default do else enum extern for goto if inline register restrict return sizeof static struct switch typedef union volatile while';

const SHADER_TYPES = `${C_TYPES} half half2 half3 half4 float2 float3 float4 float2x2 float3x3 float4x4 float3x4 float4x3 half3x3 half4x4 int2 int3 int4 uint uint2 uint3 uint4 bool2 bool3 bool4 double2 double3 double4 min16float min16float2 min16float3 min16float4 vec2 vec3 vec4 ivec2 ivec3 ivec4 uvec2 uvec3 uvec4 bvec2 bvec3 bvec4 dvec2 dvec3 dvec4 mat2 mat3 mat4 mat2x2 mat3x3 mat4x4 mat2x3 mat3x2 mat3x4 mat4x3 sampler1D sampler2D sampler3D samplerCube sampler2DShadow sampler2DArray isampler2D usampler2D image2D Texture1D Texture2D Texture3D TextureCube Texture2DArray TextureCubeArray Texture2DMS RWTexture2D RWTexture3D Buffer RWBuffer ByteAddressBuffer RWByteAddressBuffer StructuredBuffer RWStructuredBuffer AppendStructuredBuffer ConsumeStructuredBuffer SamplerState SamplerComparisonState MaterialFloat MaterialFloat2 MaterialFloat3 MaterialFloat4 FMaterialPixelParameters FMaterialVertexParameters FPixelMaterialInputs`;

/** The shared scanner's grammars, by family. */
const GRAMMARS: Readonly<
  Record<Exclude<Family, 'markup' | 'css' | 'json' | 'bash' | 'console' | 'yaml' | 'toml' | 'ini' | 'diff' | 'markdown' | 'dockerfile' | 'makefile' | 'text'>, Grammar>
> = {
  javascript: {
    ...C_COMMENTS,
    keywords: words(JS_KEYWORDS),
    literals: JS_LITERALS,
    builtins: JS_BUILTINS,
    quotes: `"'`,
    template: true,
    regex: true,
    annotations: true,
    dollarWords: true,
    capitalTypes: true,
  },
  typescript: {
    ...C_COMMENTS,
    keywords: words(
      `${JS_KEYWORDS} interface type enum implements namespace module declare abstract private protected public readonly keyof infer is satisfies override unique asserts accessor out`,
    ),
    types: words('string number boolean any unknown never void object bigint symbol'),
    literals: JS_LITERALS,
    builtins: words(
      'console window document globalThis Math JSON Object Array String Number Boolean Promise Map Set WeakMap WeakSet Symbol BigInt Date RegExp Error Reflect Proxy Intl Record Partial Required Readonly Pick Omit Exclude Extract NonNullable ReturnType Parameters Awaited InstanceType require module exports process fetch setTimeout clearTimeout setInterval clearInterval structuredClone',
    ),
    quotes: `"'`,
    template: true,
    regex: true,
    annotations: true,
    dollarWords: true,
    capitalTypes: true,
  },
  python: {
    lineComments: ['#'],
    keywords: words(
      'and as assert async await break class continue def del elif else except finally for from global if import in is lambda nonlocal not or pass raise return try while with yield',
    ),
    literals: words('True False None NotImplemented Ellipsis'),
    builtins: words(
      'print len range int str float list dict set tuple bool bytes bytearray open enumerate zip map filter sorted reversed min max sum abs round isinstance issubclass hasattr getattr setattr super object type self cls input repr iter next any all format id hash help dir vars callable property staticmethod classmethod Exception ValueError TypeError KeyError IndexError RuntimeError OSError __name__ __init__',
    ),
    quotes: `"'`,
    tripleQuotes: true,
    annotations: true,
    stringPrefixes: words('r u b f br rb fr rf'),
    python: true,
  },
  rust: {
    ...C_COMMENTS,
    nestedComments: true,
    keywords: words(
      'as async await break const continue crate dyn else enum extern fn for if impl in let loop match mod move mut pub ref return self Self static struct super trait type unsafe use where while yield macro_rules union',
    ),
    types: words('i8 i16 i32 i64 i128 isize u8 u16 u32 u64 u128 usize f32 f64 bool char str String Vec Option Result Box Rc Arc HashMap HashSet BTreeMap'),
    literals: words('true false'),
    builtins: words('Some None Ok Err'),
    quotes: '"',
    multilineQuotes: '"',
    stringPrefixes: words('b r br'),
    rust: true,
    capitalTypes: true,
  },
  go: {
    ...C_COMMENTS,
    keywords: words(
      'break case chan const continue default defer else fallthrough for func go goto if import interface map package range return select struct switch type var',
    ),
    types: words(
      'bool byte complex64 complex128 error float32 float64 int int8 int16 int32 int64 rune string uint uint8 uint16 uint32 uint64 uintptr any comparable',
    ),
    literals: words('true false nil iota'),
    builtins: words('append cap clear close complex copy delete imag len make max min new panic print println real recover'),
    quotes: `"'`,
    rawQuotes: '`',
  },
  c: {
    ...C_COMMENTS,
    keywords: words(C_KEYWORDS),
    types: words(C_TYPES),
    literals: words('true false NULL'),
    builtins: words('printf fprintf sprintf snprintf scanf malloc calloc realloc free memcpy memset strlen strcmp strcpy fopen fclose exit assert'),
    quotes: `"'`,
    preprocessor: true,
  },
  cpp: {
    ...C_COMMENTS,
    keywords: words(
      `${C_KEYWORDS} alignas alignof and asm catch class constexpr consteval constinit const_cast decltype delete dynamic_cast explicit export friend mutable namespace new noexcept not operator or override final private protected public reinterpret_cast static_assert static_cast template this thread_local throw try typeid typename using virtual co_await co_return co_yield concept requires`,
    ),
    types: words(`${C_TYPES} string vector map unordered_map set array unique_ptr shared_ptr optional variant`),
    literals: words('true false nullptr NULL'),
    builtins: words('std cout cin cerr endl printf malloc free move forward make_unique make_shared'),
    quotes: `"'`,
    preprocessor: true,
    cpp: true,
    stringPrefixes: words('l u u8 r lr ur u8r'),
  },
  csharp: {
    ...C_COMMENTS,
    keywords: words(
      'abstract as base break case catch checked class const continue default delegate do else enum event explicit extern finally fixed for foreach goto if implicit in interface internal is lock namespace new operator out override params private protected public readonly ref return sealed sizeof stackalloc static struct switch this throw try typeof unchecked unsafe using virtual volatile while var async await record init get set value where yield nameof when global partial required file scoped',
    ),
    types: words('bool byte sbyte char decimal double float int uint long ulong short ushort object string void dynamic nint nuint'),
    literals: words('true false null'),
    quotes: `"'`,
    tripleQuotes: true,
    preprocessor: true,
    csharp: true,
    capitalTypes: true,
  },
  java: {
    ...C_COMMENTS,
    keywords: words(
      'abstract assert break case catch class const continue default do else enum extends final finally for goto if implements import instanceof interface native new package private protected public return static strictfp super switch synchronized this throw throws transient try volatile while var record sealed permits non-sealed yield',
    ),
    types: words('boolean byte char double float int long short void'),
    literals: words('true false null'),
    builtins: words('System String Object Integer Long Double Math List Map Set ArrayList HashMap Optional'),
    quotes: `"'`,
    tripleQuotes: true,
    annotations: true,
    capitalTypes: true,
  },
  kotlin: {
    ...C_COMMENTS,
    nestedComments: true,
    keywords: words(
      'as break class continue do else for fun if in interface is object package return super this throw try typealias typeof val var when while by catch constructor finally get import init set where actual abstract annotation companion const crossinline data enum expect external final infix inline inner internal lateinit noinline open operator out override private protected public reified sealed suspend tailrec vararg value',
    ),
    types: words('Int Long Short Byte Double Float Boolean Char String Unit Any Nothing List Map Set Array'),
    literals: words('true false null'),
    builtins: words('println print listOf mapOf setOf mutableListOf mutableMapOf arrayOf require check error lazy apply also let run with'),
    quotes: `"'`,
    tripleQuotes: true,
    annotations: true,
    capitalTypes: true,
  },
  swift: {
    ...C_COMMENTS,
    nestedComments: true,
    keywords: words(
      'associatedtype class deinit enum extension fileprivate func import init inout internal let open operator private precedencegroup protocol public rethrows static struct subscript typealias var break case continue default defer do else fallthrough for guard if in repeat return switch where while as catch is super self Self throw throws try async await some any actor nonisolated mutating nonmutating override final lazy weak unowned convenience required indirect',
    ),
    types: words('Int Int8 Int16 Int32 Int64 UInt UInt8 UInt16 UInt32 UInt64 Float Double Bool String Character Void Array Dictionary Set Optional'),
    literals: words('true false nil'),
    builtins: words('print debugPrint fatalError precondition assert min max abs zip stride'),
    quotes: '"',
    tripleQuotes: true,
    annotations: true,
    capitalTypes: true,
  },
  sql: {
    lineComments: ['--'],
    blockComments: [['/*', '*/']],
    keywords: words(
      'SELECT FROM WHERE AND OR NOT INSERT INTO VALUES UPDATE SET DELETE CREATE TABLE DROP ALTER ADD COLUMN RENAME TO INDEX PRIMARY KEY FOREIGN REFERENCES JOIN LEFT RIGHT INNER OUTER FULL CROSS ON AS GROUP BY ORDER HAVING LIMIT OFFSET FETCH UNION ALL DISTINCT CASE WHEN THEN ELSE END IS IN EXISTS BETWEEN LIKE ILIKE ASC DESC NULLS FIRST LAST WITH RETURNING DEFAULT CONSTRAINT UNIQUE CHECK VIEW MATERIALIZED TRIGGER FUNCTION PROCEDURE RETURNS LANGUAGE BEGIN COMMIT ROLLBACK TRANSACTION GRANT REVOKE IF REPLACE CASCADE RESTRICT SCHEMA DATABASE USING NATURAL OVER PARTITION WINDOW RECURSIVE LATERAL EXTENSION POLICY ENABLE DISABLE ROW LEVEL SECURITY FOR EACH EXECUTE DECLARE SECURITY DEFINER INVOKER STABLE IMMUTABLE VOLATILE TEMP TEMPORARY CONFLICT DO NOTHING EXCEPT INTERSECT ANY SOME',
    ),
    types: words(
      'INT INTEGER BIGINT SMALLINT TINYINT SERIAL BIGSERIAL TEXT VARCHAR CHAR CHARACTER VARYING BOOLEAN BOOL DATE TIME TIMESTAMP TIMESTAMPTZ INTERVAL NUMERIC DECIMAL REAL FLOAT DOUBLE PRECISION JSON JSONB UUID BYTEA BLOB CLOB MONEY INET',
    ),
    literals: words('NULL TRUE FALSE'),
    quotes: `'`,
    multilineQuotes: `'`,
    quoteDoubling: true,
    nameQuotes: '"`',
    caseInsensitive: true,
  },
  lua: {
    lineComments: ['--'],
    keywords: words('and break do else elseif end for function goto if in local not or repeat return then until while'),
    literals: words('true false nil'),
    builtins: words(
      'print pairs ipairs next require table string math os io coroutine type tostring tonumber setmetatable getmetatable rawget rawset pcall xpcall error assert select unpack self',
    ),
    quotes: `"'`,
    lua: true,
  },
  ruby: {
    lineComments: ['#'],
    keywords: words(
      'BEGIN END alias and begin break case class def defined? do else elsif end ensure for if in module next not or redo rescue retry return self super then undef unless until when while yield',
    ),
    literals: words('true false nil'),
    builtins: words(
      'puts print p pp require require_relative attr_accessor attr_reader attr_writer include extend prepend raise lambda proc loop private protected public new',
    ),
    quotes: `"'`,
    multilineQuotes: `"'`,
    regex: true,
    ruby: true,
    capitalTypes: true,
  },
  php: {
    lineComments: ['//', '#'],
    blockComments: [['/*', '*/']],
    keywords: words(
      'abstract and array as break callable case catch class clone const continue declare default do echo else elseif empty enddeclare endfor endforeach endif endswitch endwhile enum extends final finally fn for foreach function global goto if implements include include_once instanceof insteadof interface isset list match namespace new or print private protected public readonly require require_once return static switch throw trait try unset use var while xor yield',
    ),
    literals: words('true false null TRUE FALSE NULL'),
    builtins: words('strlen count array_map array_filter array_keys explode implode json_encode json_decode isset var_dump print_r sprintf str_replace'),
    quotes: `"'`,
    multilineQuotes: `"'`,
    dollarVariables: true,
    php: true,
    capitalTypes: true,
  },
  shader: {
    ...C_COMMENTS,
    keywords: words(
      'if else for while do break continue return discard switch case default struct cbuffer tbuffer uniform in out inout const static layout precision highp mediump lowp attribute varying flat smooth noperspective nointerpolation centroid sample shared groupshared register packoffset typedef namespace technique pass compile extern volatile row_major column_major linear buffer coherent readonly writeonly invariant subroutine',
    ),
    types: words(SHADER_TYPES),
    literals: words('true false'),
    builtins: words(
      'abs acos all any asin atan atan2 ceil clamp clip cos cosh cross ddx ddy degrees determinant distance dot exp exp2 faceforward floor fmod frac fract fwidth length lerp lit log log10 log2 max min mix mod modf mul normalize pow radians reflect refract round rsqrt inversesqrt saturate sign sin sincos sinh smoothstep sqrt step tan tanh texture textureLod texelFetch transpose inverse dFdx dFdy Sample SampleLevel SampleGrad SampleBias SampleCmp Load GetDimensions InterlockedAdd',
    ),
    quotes: `"'`,
    preprocessor: true,
  },
  wgsl: {
    ...C_COMMENTS,
    nestedComments: true,
    keywords: words('fn let var const struct return if else loop for while break continue continuing switch case default discard override alias enable requires diagnostic const_assert'),
    types: words(
      'f32 f16 i32 u32 bool vec2 vec3 vec4 vec2f vec3f vec4f vec2i vec3i vec4i vec2u vec3u vec4u vec2h vec3h vec4h mat2x2 mat3x3 mat4x4 mat2x2f mat3x3f mat4x4f array ptr atomic sampler sampler_comparison texture_2d texture_3d texture_cube texture_2d_array texture_storage_2d texture_depth_2d texture_multisampled_2d',
    ),
    literals: words('true false'),
    builtins: words(
      'abs acos all any asin atan atan2 ceil clamp cos cross degrees determinant distance dot exp exp2 floor fract length log log2 max min mix normalize pow radians reflect refract round select sign sin smoothstep sqrt step tan transpose textureSample textureSampleLevel textureLoad textureStore arrayLength dpdx dpdy',
    ),
    quotes: '"',
    annotations: true,
  },
};

/** Keywords after which a `/` opens a regular expression and a `<` a JSX tag, rather than dividing or comparing. */
const VALUE_AFTER = words('return typeof instanceof in of new delete void throw case do else yield await and or not when unless if elsif while until');

/** One level of the shared scanner's brace stack. */
type Brace =
  /** An ordinary `{`. */
  | { kind: 'brace' }
  /** A template literal's `${`, after whose `}` the literal goes on. */
  | { kind: 'template' }
  /** A JSX child expression, after whose `}` the element's children go on. */
  | { kind: 'child'; depth: number }
  /** A JSX attribute's expression, after whose `}` the tag's attributes go on. */
  | { kind: 'attribute'; depth: number; closing: boolean };

/**
 * Cuts code into tokens by a grammar.
 *
 * The scanner is in one of three modes: code, a JSX element's children (`text`), and a JSX tag's
 * attributes (`tag`). It goes from code into a template literal's text and back, and in and out
 * of JSX, by the brace stack ({@link Brace}), so that a `}` returns to whatever its `{` left.
 *
 * @param code The code.
 * @param g Its grammar.
 * @param out Where the tokens go.
 */
function scanCode(code: string, g: Grammar, out: Tokens): void {
  const n = code.length;
  const dollar = g.dollarWords === true;
  const braces: Brace[] = [];
  let at = 0;
  // Whether a value may start here, so that a `/` opens a regular expression and a `<` a JSX tag.
  let valueNext = true;
  // A regular expression that did not close on its line keeps the guess off until the line ends.
  let regexOffUntil = -1;
  let afterDot = false;
  // Whether the next word is the name a declaration (`class`, `struct`, `interface`) gives a type.
  let typeNext = false;
  let lineStart = true;
  let mode: 'code' | 'text' | 'tag' = 'code';
  let jsxDepth = 0;
  let tagClosing = false;

  /**
   * Scans a template literal's text up to its end or its next `${`.
   *
   * @param textStart Where the run of text to add starts (the backtick, or the character past a `}`).
   * @param from Where to look from.
   * @returns Where the code goes on.
   */
  const templateText = (textStart: number, from: number): number => {
    let j = from;
    while (j < n) {
      const unit = code.charCodeAt(j);
      if (unit === BACKSLASH) {
        j += 2;
      } else if (unit === 96) {
        out.add(code.slice(textStart, j + 1), 'string');
        return j + 1;
      } else if (unit === 36 && code.charCodeAt(j + 1) === 123) {
        out.add(code.slice(textStart, j), 'string');
        out.add('${', 'punctuation');
        braces.push({ kind: 'template' });
        return j + 2;
      } else {
        j += 1;
      }
    }
    out.add(code.slice(textStart, n), 'string');
    return n;
  };

  /**
   * Starts a JSX tag at a `<`: its `<` or `</` and its name.
   *
   * @param from The position of the `<`.
   * @returns Where its attributes start.
   */
  const openTag = (from: number): number => {
    tagClosing = code.charCodeAt(from + 1) === 47;
    const nameStart = from + (tagClosing ? 2 : 1);
    out.add(code.slice(from, nameStart), 'punctuation');
    let end = nameStart;
    while (end < n && (isWordPart(code, end, true) || '.:-'.includes(code.charAt(end)))) {
      end += 1;
    }
    out.add(code.slice(nameStart, end), 'tag');
    mode = 'tag';
    return end;
  };

  /**
   * Says whether a JSX tag starts at a `<`.
   *
   * @param from The position of the `<`.
   * @returns `true` before a letter, `>`, or `/` and a letter or `>`.
   */
  const tagStarts = (from: number): boolean => {
    const next = code.charCodeAt(from + 1);
    if (next === 62 || isWordStart(code, from + 1, true)) {
      return true;
    }
    return next === 47 && (code.charCodeAt(from + 2) === 62 || isWordStart(code, from + 2, true));
  };

  while (at < n) {
    if (mode === 'text') {
      let end = at;
      while (end < n && code.charCodeAt(end) !== 60 && code.charCodeAt(end) !== 123) {
        end += 1;
      }
      out.add(code.slice(at, end), null);
      at = end;
      if (at >= n) {
        break;
      }
      if (code.charCodeAt(at) === 123) {
        braces.push({ kind: 'child', depth: jsxDepth });
        out.add('{', 'punctuation');
        mode = 'code';
        valueNext = true;
        at += 1;
      } else if (tagStarts(at)) {
        at = openTag(at);
      } else {
        out.add('<', null);
        at += 1;
      }
      continue;
    }

    if (mode === 'tag') {
      const unit = code.charCodeAt(at);
      if (isSpace(unit)) {
        const end = spaceEnd(code, at);
        out.add(code.slice(at, end), null);
        at = end;
      } else if (unit === 62 || (unit === 47 && code.charCodeAt(at + 1) === 62)) {
        const selfClosing = unit === 47;
        out.add(selfClosing ? '/>' : '>', 'punctuation');
        at += selfClosing ? 2 : 1;
        if (!selfClosing) {
          jsxDepth += tagClosing ? -1 : 1;
        }
        mode = jsxDepth > 0 ? 'text' : 'code';
        valueNext = false;
      } else if (unit === 123) {
        braces.push({ kind: 'attribute', depth: jsxDepth, closing: tagClosing });
        out.add('{', 'punctuation');
        mode = 'code';
        valueNext = true;
        at += 1;
      } else if (unit === 34 || unit === 39) {
        const end = stringEnd(code, at + 1, code.charAt(at), false, true);
        out.add(code.slice(at, end), 'string');
        at = end;
      } else if (unit === 61) {
        out.add('=', 'operator');
        at += 1;
      } else if (isWordStart(code, at, true)) {
        let end = at;
        while (end < n && (isWordPart(code, end, true) || '-:.'.includes(code.charAt(end)))) {
          end += 1;
        }
        out.add(code.slice(at, end), 'attribute');
        at = end;
      } else {
        // Anything else in a tag (a stray character, or TypeScript that only looked like a tag) ends it.
        mode = jsxDepth > 0 ? 'text' : 'code';
        if (mode === 'text') {
          out.add(code.charAt(at), null);
          at += 1;
        }
      }
      continue;
    }

    const unit = code.charCodeAt(at);
    const char = code.charAt(at);

    if (isSpace(unit)) {
      const end = spaceEnd(code, at);
      const run = code.slice(at, end);
      if (run.includes('\n')) {
        lineStart = true;
      }
      out.add(run, null);
      at = end;
      continue;
    }

    const start = at;
    let kind: TokenKind | null = null;
    // Whether a value may follow what this step read; most things are values, so that is the default.
    let thenValue = false;
    let dotNext = false;
    let declares = false;

    if (g.php === true && (code.startsWith('<?php', at) || code.startsWith('<?=', at) || code.startsWith('?>', at))) {
      at += code.startsWith('<?php', at) ? 5 : code.startsWith('<?=', at) ? 3 : 2;
      kind = 'meta';
      thenValue = true;
    } else if (g.preprocessor === true && lineStart && char === '#') {
      // A preprocessor line, with its continuations after a trailing backslash.
      let end = lineEnd(code, at);
      while (end < n && (code.charCodeAt(end - 1) === BACKSLASH || (code.charCodeAt(end - 1) === 13 && code.charCodeAt(end - 2) === BACKSLASH))) {
        end = lineEnd(code, end + 1);
      }
      at = end;
      kind = 'meta';
      thenValue = true;
    } else if (g.rust === true && char === '#' && (code.charAt(at + 1) === '[' || (code.charAt(at + 1) === '!' && code.charAt(at + 2) === '['))) {
      // An attribute, `#[derive(Debug)]` or `#![allow(...)]`, to its matching bracket.
      let j = code.indexOf('[', at);
      let depth = 0;
      while (j < n) {
        const c = code.charAt(j);
        if (c === '[') {
          depth += 1;
        } else if (c === ']') {
          depth -= 1;
          if (depth === 0) {
            j += 1;
            break;
          }
        }
        j += 1;
      }
      at = Math.min(j, n);
      kind = 'meta';
      thenValue = true;
    } else if (g.lua === true && code.startsWith('--[', at) && longBracket(code, at + 2) >= 0) {
      const level = longBracket(code, at + 2);
      at = sequenceEnd(code, at + 4 + level, `]${'='.repeat(level)}]`, false);
      kind = 'comment';
      thenValue = valueNext;
    } else if (g.ruby === true && lineStart && code.startsWith('=begin', at)) {
      const close = code.indexOf('\n=end', at);
      at = close === -1 ? n : lineEnd(code, close + 1);
      kind = 'comment';
      thenValue = valueNext;
    } else if (blockComment(code, at, g) !== null) {
      const [open, close] = blockComment(code, at, g) ?? ['', ''];
      at = g.nestedComments === true && open === '/*' ? nestedCommentEnd(code, at) : sequenceEnd(code, at + open.length, close, false);
      kind = 'comment';
      thenValue = valueNext;
    } else if (g.lineComments?.some((prefix) => code.startsWith(prefix, at)) === true) {
      at = lineEnd(code, at);
      kind = 'comment';
      thenValue = valueNext;
    } else if (g.template === true && unit === 96) {
      at = templateText(at, at + 1);
      valueNext = false;
      afterDot = false;
      lineStart = false;
      continue;
    } else if (g.tripleQuotes === true && (char === '"' || char === "'") && code.startsWith(char.repeat(3), at)) {
      const end = sequenceEnd(code, at + 3, char.repeat(3), true);
      if (g.python === true) {
        out.add(code.slice(at, end), 'string');
        at = end;
        valueNext = false;
        afterDot = false;
        lineStart = false;
        continue;
      }
      at = end;
      kind = 'string';
    } else if (g.rust === true && char === "'") {
      // A lifetime (`'a`, `'static`) or a character (`'a'`, `'\n'`).
      if (code.charCodeAt(at + 1) !== BACKSLASH && isWordStart(code, at + 1)) {
        const end = wordEnd(code, at + 1);
        if (code.charAt(end) === "'" && end === at + 2) {
          at = end + 1;
          kind = 'string';
        } else {
          at = end;
          kind = 'variable';
        }
      } else {
        at = stringEnd(code, at + 1, "'", true, false);
        kind = 'string';
      }
    } else if (g.rawQuotes?.includes(char) === true && char !== '') {
      at = sequenceEnd(code, at + 1, char, false);
      kind = 'string';
    } else if (g.quotes.includes(char) && char !== '') {
      if (g.python === true) {
        at = pythonString(code, at, 0, out);
        valueNext = false;
        afterDot = false;
        lineStart = false;
        continue;
      }
      at = stringEnd(code, at + 1, char, true, g.multilineQuotes?.includes(char) === true, g.quoteDoubling === true);
      kind = 'string';
    } else if (g.nameQuotes?.includes(char) === true && char !== '') {
      at = stringEnd(code, at + 1, char, false, false, true);
      kind = 'variable';
    } else if (g.csharp === true && (char === '@' || char === '$') && csharpString(code, at) > at) {
      at = csharpString(code, at);
      kind = 'string';
    } else if (g.lua === true && char === '[' && longBracket(code, at) >= 0) {
      const level = longBracket(code, at);
      at = sequenceEnd(code, at + 2 + level, `]${'='.repeat(level)}]`, false);
      kind = 'string';
    } else if (g.regex === true && char === '/' && valueNext && at > regexOffUntil) {
      const end = regexEnd(code, at);
      if (end > 0) {
        at = end;
        kind = 'regex';
      } else {
        regexOffUntil = lineEnd(code, at);
        at += 1;
        kind = 'operator';
        thenValue = true;
      }
    } else if (g.jsx === true && char === '<' && valueNext && tagStarts(at)) {
      jsxDepth = 0;
      at = openTag(at);
      afterDot = false;
      lineStart = false;
      continue;
    } else if (isDigit(unit) || (char === '.' && isDigit(code.charCodeAt(at + 1)))) {
      at = numberEnd(code, at);
      kind = 'number';
    } else if (g.annotations === true && char === '@' && isWordStart(code, at + 1)) {
      let end = wordEnd(code, at + 1);
      while (code.charAt(end) === '.' && isWordStart(code, end + 1)) {
        end = wordEnd(code, end + 1);
      }
      at = end;
      kind = 'meta';
      thenValue = true;
    } else if (g.dollarVariables === true && char === '$' && isWordStart(code, at + 1)) {
      at = wordEnd(code, at + 1);
      kind = 'variable';
    } else if (g.ruby === true && (char === '@' || char === '$') && (isWordStart(code, at + 1) || code.charAt(at + 1) === '@')) {
      const sigil = code.charAt(at + 1) === '@' ? 2 : 1;
      at = wordEnd(code, at + sigil);
      kind = 'variable';
    } else if (g.ruby === true && char === ':' && isWordStart(code, at + 1) && code.charAt(at - 1) !== ':' && !isWordPart(code, at - 1)) {
      at = wordEnd(code, at + 1);
      if (code.charAt(at) === '?' || code.charAt(at) === '!') {
        at += 1;
      }
      kind = 'literal';
    } else if (isWordStart(code, at, dollar)) {
      let end = wordEnd(code, at, dollar);
      if (g.ruby === true && (code.charAt(end) === '?' || code.charAt(end) === '!') && code.charAt(end + 1) !== '=') {
        end += 1;
      }
      const word = code.slice(at, end);
      const next = code.charAt(end);
      const prefix = g.stringPrefixes?.has(word.toLowerCase()) === true;
      if (prefix && g.python === true && (next === '"' || next === "'")) {
        at = pythonString(code, at, word.length, out);
        valueNext = false;
        afterDot = false;
        lineStart = false;
        continue;
      }
      if (prefix && g.rust === true && (next === '"' || next === '#')) {
        const stop = rustString(code, end);
        if (stop > end) {
          at = stop;
          kind = 'string';
        }
      } else if (prefix && g.cpp === true && next === '"') {
        at = word.toLowerCase().endsWith('r') ? cppRawString(code, end) : stringEnd(code, end + 1, '"', true, false);
        kind = 'string';
      } else if (prefix && g.cpp === true && next === "'") {
        at = stringEnd(code, end + 1, "'", true, false);
        kind = 'string';
      }
      if (kind === null) {
        at = end;
        const key = g.caseInsensitive === true ? word.toUpperCase() : word;
        if (g.rust === true && next === '!' && code.charAt(end + 1) !== '=') {
          at = end + 1;
          kind = 'function';
        } else if (g.keywords.has(key)) {
          kind = 'keyword';
          thenValue = VALUE_AFTER.has(word);
          declares = DECLARES.has(word);
        } else if (typeNext) {
          kind = 'type';
        } else if (g.literals?.has(key) === true) {
          kind = 'literal';
        } else if (g.types?.has(key) === true) {
          kind = 'type';
        } else if (g.builtins?.has(key) === true) {
          kind = 'builtin';
        } else if (code.charAt(spaceEnd(code, end, false)) === '(') {
          kind = 'function';
        } else if (afterDot) {
          kind = 'property';
        } else if (g.capitalTypes === true && /^[A-Z]/.test(word) && /[a-z]/.test(word)) {
          kind = 'type';
        }
      }
    } else if (char === '{') {
      braces.push({ kind: 'brace' });
      at += 1;
      kind = 'punctuation';
      thenValue = true;
    } else if (char === '}') {
      const brace = braces.pop();
      out.add('}', 'punctuation');
      at += 1;
      afterDot = false;
      lineStart = false;
      if (brace?.kind === 'template') {
        at = templateText(at, at);
        valueNext = false;
      } else if (brace?.kind === 'child') {
        jsxDepth = brace.depth;
        mode = 'text';
      } else if (brace?.kind === 'attribute') {
        jsxDepth = brace.depth;
        tagClosing = brace.closing;
        mode = 'tag';
      } else {
        valueNext = true;
      }
      continue;
    } else if ('()[],;.'.includes(char)) {
      at += 1;
      kind = 'punctuation';
      thenValue = char !== ')' && char !== ']';
      dotNext = char === '.';
    } else if (OPERATORS.includes(char)) {
      // `/` and `<` stand alone, so that the next one is weighed as a regular expression or a tag in its own right.
      let end = at + 1;
      if (char !== '/' && char !== '<') {
        while (end < n && OPERATORS.includes(code.charAt(end)) && code.charAt(end) !== '/' && code.charAt(end) !== '<') {
          end += 1;
        }
      }
      const operator = code.slice(at, end);
      at = end;
      kind = 'operator';
      thenValue = true;
      dotNext = operator === '->' || operator === '?.';
    } else {
      at += 1;
      thenValue = valueNext;
    }

    if (at <= start) {
      // Every step reads at least one character.
      at = start + 1;
    }
    out.add(code.slice(start, at), kind);
    valueNext = thenValue;
    afterDot = dotNext;
    typeNext = declares;
    lineStart = false;
  }
}

/** Keywords whose next word is the name of a type they declare. */
const DECLARES = words('class interface struct enum trait union record protocol extension actor type typealias');

/** The characters an operator is made of. */
const OPERATORS = '+-*/%=&|^!<>?:~@#\\';

/**
 * Finds which block comment opens at a position.
 *
 * @param code The text.
 * @param at The position.
 * @param g The grammar.
 * @returns The comment's opening and closing, or `null` where none opens.
 */
function blockComment(code: string, at: number, g: Grammar): readonly [string, string] | null {
  return g.blockComments?.find(([open]) => code.startsWith(open, at)) ?? null;
}

/**
 * Finds the end of a `/*` comment that nests.
 *
 * @param code The text.
 * @param from The position of its `/*`.
 * @returns The position past its matching close, or the end of the text.
 */
function nestedCommentEnd(code: string, from: number): number {
  let depth = 0;
  let at = from;
  while (at < code.length) {
    if (code.startsWith('/*', at)) {
      depth += 1;
      at += 2;
    } else if (code.startsWith('*/', at)) {
      depth -= 1;
      at += 2;
      if (depth === 0) {
        return at;
      }
    } else {
      at += 1;
    }
  }
  return code.length;
}

/**
 * Reads a Lua long bracket's level at a `[`: `[[` is 0, `[==[` is 2.
 *
 * @param code The text.
 * @param at The position of the first `[`.
 * @returns The level, or -1 where no long bracket opens.
 */
function longBracket(code: string, at: number): number {
  if (code.charAt(at) !== '[') {
    return -1;
  }
  let level = 0;
  while (code.charAt(at + 1 + level) === '=') {
    level += 1;
  }
  return code.charAt(at + 1 + level) === '[' ? level : -1;
}

/**
 * Finds the end of a regular expression literal at a `/`.
 *
 * @param code The text.
 * @param from The position of the `/`.
 * @returns The position past its flags, or -1 where it does not close on its line.
 */
function regexEnd(code: string, from: number): number {
  let at = from + 1;
  let inClass = false;
  while (at < code.length) {
    const char = code.charAt(at);
    if (char === '\n' || char === '\r') {
      return -1;
    }
    if (char === '\\') {
      at += 2;
      continue;
    }
    if (char === '[') {
      inClass = true;
    } else if (char === ']') {
      inClass = false;
    } else if (char === '/' && !inClass) {
      if (at === from + 1) {
        return -1;
      }
      at += 1;
      while (at < code.length && /[a-z]/.test(code.charAt(at))) {
        at += 1;
      }
      return at;
    }
    at += 1;
  }
  return -1;
}

/**
 * Adds a Python string, an f-string's `{...}` as code-colored text.
 *
 * @param code The text.
 * @param from Where its prefix starts.
 * @param prefixLength How long its prefix (`r`, `f`, `rb`) is.
 * @param out Where the tokens go.
 * @returns The position past it.
 */
function pythonString(code: string, from: number, prefixLength: number, out: Tokens): number {
  const prefix = code.slice(from, from + prefixLength).toLowerCase();
  const quoteAt = from + prefixLength;
  const quote = code.charAt(quoteAt);
  const triple = code.startsWith(quote.repeat(3), quoteAt);
  const closing = triple ? quote.repeat(3) : quote;
  const raw = prefix.includes('r');
  if (!prefix.includes('f')) {
    const end = triple ? sequenceEnd(code, quoteAt + 3, closing, !raw) : stringEnd(code, quoteAt + 1, quote, true, false);
    out.add(code.slice(from, end), 'string');
    return end;
  }
  let piece = from;
  let at = quoteAt + closing.length;
  while (at < code.length) {
    const char = code.charAt(at);
    if (char === '\\' && !raw) {
      at += 2;
    } else if (code.startsWith(closing, at)) {
      at += closing.length;
      out.add(code.slice(piece, at), 'string');
      return at;
    } else if (char === '\n' && !triple) {
      break;
    } else if (char === '{' && code.charAt(at + 1) === '{') {
      at += 2;
    } else if (char === '{') {
      out.add(code.slice(piece, at), 'string');
      let depth = 0;
      let end = at;
      while (end < code.length) {
        const inner = code.charAt(end);
        if (inner === '{') {
          depth += 1;
        } else if (inner === '}') {
          depth -= 1;
          if (depth === 0) {
            end += 1;
            break;
          }
        } else if ((inner === '\n' && !triple) || code.startsWith(closing, end)) {
          break;
        }
        end += 1;
      }
      out.add(code.slice(at, end), null);
      piece = end;
      at = end;
    } else {
      at += 1;
    }
  }
  const stop = Math.min(at, code.length);
  out.add(code.slice(piece, stop), 'string');
  return stop;
}

/**
 * Finds the end of a Rust string after its prefix: `b"..."`, `r"..."`, `r#"..."#`, `br"..."`.
 *
 * @param code The text.
 * @param from The position just past the prefix.
 * @returns The position past the string, or `from` where none starts.
 */
function rustString(code: string, from: number): number {
  let hashes = 0;
  while (code.charAt(from + hashes) === '#') {
    hashes += 1;
  }
  if (code.charAt(from + hashes) !== '"') {
    return from;
  }
  if (hashes === 0 && code.charAt(from - 1) !== 'r') {
    return stringEnd(code, from + 1, '"', true, true);
  }
  return sequenceEnd(code, from + hashes + 1, `"${'#'.repeat(hashes)}`, false);
}

/**
 * Finds the end of a C++ raw string, `R"delim(...)delim"`, after its prefix.
 *
 * @param code The text.
 * @param from The position of its `"`.
 * @returns The position past it.
 */
function cppRawString(code: string, from: number): number {
  const open = code.indexOf('(', from);
  if (open === -1 || open - from > 17) {
    return stringEnd(code, from + 1, '"', true, false);
  }
  return sequenceEnd(code, open + 1, `)${code.slice(from + 1, open)}"`, false);
}

/**
 * Finds the end of a C# verbatim or interpolated string: `@"..."`, `$"..."`, `$@"..."`, `@$"..."`.
 *
 * @param code The text.
 * @param from The position of its `@` or `$`.
 * @returns The position past it, or `from` where none starts.
 */
function csharpString(code: string, from: number): number {
  let at = from;
  let verbatim = false;
  while (code.charAt(at) === '@' || code.charAt(at) === '$') {
    verbatim ||= code.charAt(at) === '@';
    at += 1;
  }
  if (code.charAt(at) !== '"' || at - from > 3) {
    return from;
  }
  return verbatim ? stringEnd(code, at + 1, '"', false, true, true) : stringEnd(code, at + 1, '"', true, false);
}

// ---------------------------------------------------------------------------------------------
// Markup

/**
 * Cuts HTML, XML, SVG, or a Vue file into tokens: tags, attributes, comments, entities, and the
 * text between, with an inline `<script>` handed to the JavaScript scanner (TypeScript or JSON by
 * its `lang` or `type`) and a `<style>` to the CSS scanner.
 *
 * @param code The markup.
 * @param out Where the tokens go.
 */
function scanMarkup(code: string, out: Tokens): void {
  const n = code.length;
  let at = 0;
  while (at < n) {
    if (code.startsWith('<!--', at)) {
      const end = sequenceEnd(code, at + 4, '-->', false);
      out.add(code.slice(at, end), 'comment');
      at = end;
    } else if (code.startsWith('<![CDATA[', at)) {
      const end = sequenceEnd(code, at + 9, ']]>', false);
      out.add(code.slice(at, end), 'string');
      at = end;
    } else if (code.startsWith('<?', at) || (code.startsWith('<!', at) && isWordStart(code, at + 2))) {
      const end = sequenceEnd(code, at + 2, code.charAt(at + 1) === '?' ? '?>' : '>', false);
      out.add(code.slice(at, end), 'meta');
      at = end;
    } else if (code.charAt(at) === '<' && (isWordStart(code, at + 1) || (code.charAt(at + 1) === '/' && isWordStart(code, at + 2)))) {
      at = markupTag(code, at, out);
    } else if (code.charAt(at) === '&') {
      let end = at + 1;
      while (end < n && end - at <= 32 && (isWordPart(code, end) || code.charAt(end) === '#')) {
        end += 1;
      }
      if (code.charAt(end) === ';' && end > at + 1) {
        out.add(code.slice(at, end + 1), 'literal');
        at = end + 1;
      } else {
        out.add('&', null);
        at += 1;
      }
    } else {
      let end = at + 1;
      while (end < n && code.charAt(end) !== '<' && code.charAt(end) !== '&') {
        end += 1;
      }
      out.add(code.slice(at, end), null);
      at = end;
    }
  }
}

/**
 * Adds one markup tag, and the script or style an opening `<script>` or `<style>` holds.
 *
 * @param code The markup.
 * @param from The position of the tag's `<`.
 * @param out Where the tokens go.
 * @returns The position past the tag, or past the script or style it opens.
 */
function markupTag(code: string, from: number, out: Tokens): number {
  const n = code.length;
  const closing = code.charAt(from + 1) === '/';
  const nameStart = from + (closing ? 2 : 1);
  out.add(code.slice(from, nameStart), 'punctuation');
  let at = nameStart;
  while (at < n && (isWordPart(code, at) || '-:.'.includes(code.charAt(at)))) {
    at += 1;
  }
  const name = code.slice(nameStart, at).toLowerCase();
  out.add(code.slice(nameStart, at), 'tag');
  let lang = '';
  let lastAttribute = '';
  let selfClosing = false;
  while (at < n) {
    const char = code.charAt(at);
    if (isSpace(code.charCodeAt(at))) {
      const end = spaceEnd(code, at);
      out.add(code.slice(at, end), null);
      at = end;
    } else if (char === '>') {
      out.add('>', 'punctuation');
      at += 1;
      break;
    } else if (char === '/' && code.charAt(at + 1) === '>') {
      out.add('/>', 'punctuation');
      at += 2;
      selfClosing = true;
      break;
    } else if (char === '=') {
      out.add('=', 'operator');
      at += 1;
    } else if (char === '"' || char === "'") {
      const end = sequenceEnd(code, at + 1, char, false);
      const value = code.slice(at, end);
      if (lastAttribute === 'lang' || (lastAttribute === 'type' && lang === '')) {
        lang = value.slice(1, -1).toLowerCase();
      }
      out.add(value, 'string');
      at = end;
    } else if (char === '<') {
      // A tag that never closed: what follows is markup of its own.
      return at;
    } else {
      let end = at + 1;
      while (end < n && !isSpace(code.charCodeAt(end)) && !'=>"\'<'.includes(code.charAt(end)) && !(code.charAt(end) === '/' && code.charAt(end + 1) === '>')) {
        end += 1;
      }
      const piece = code.slice(at, end);
      const afterEquals = out.list.at(-1)?.kind === 'operator' || (out.list.at(-1)?.kind === null && out.list.at(-2)?.kind === 'operator');
      if (afterEquals) {
        out.add(piece, 'string');
        if (lastAttribute === 'lang' || lastAttribute === 'type') {
          lang = piece.toLowerCase();
        }
      } else {
        lastAttribute = piece.toLowerCase();
        out.add(piece, 'attribute');
      }
      at = end;
    }
  }
  if (closing || selfClosing || (name !== 'script' && name !== 'style')) {
    return at;
  }
  const end = new RegExp(`</${name}`, 'giy');
  let close = n;
  for (let look = code.indexOf('</', at); look !== -1; look = code.indexOf('</', look + 2)) {
    end.lastIndex = look;
    if (end.test(code)) {
      close = look;
      break;
    }
  }
  const body = code.slice(at, close);
  if (name === 'style') {
    scanCss(body, out, lang.includes('scss') || lang.includes('less') || lang.includes('sass'));
  } else if (lang.includes('json')) {
    scanJson(body, out);
  } else if (lang === '' || lang.includes('javascript') || lang.includes('module') || lang === 'js' || lang === 'ts' || lang.includes('typescript') || lang === 'jsx' || lang === 'tsx') {
    const typed = lang === 'ts' || lang === 'tsx' || lang.includes('typescript');
    const grammar = typed ? GRAMMARS.typescript : GRAMMARS.javascript;
    scanCode(body, lang.endsWith('x') ? { ...grammar, jsx: true } : grammar, out);
  } else {
    out.add(body, null);
  }
  return close;
}

// ---------------------------------------------------------------------------------------------
// CSS

/** Pseudo-classes and pseudo-elements, which tell a nested selector (`a:hover {`) from a declaration. */
const PSEUDO = words(
  'hover focus active visited link before after first-child last-child nth-child nth-of-type first-of-type last-of-type only-child not is where has root disabled enabled checked focus-visible focus-within placeholder selection empty target marker backdrop host',
);

/**
 * Cuts CSS (or SCSS and Less, with `sass`) into tokens.
 *
 * A word is a selector, a property, or a value by where it stands: inside a block, at the start of
 * a statement and directly before a `:` (and not a pseudo-class), it is a property, and what
 * follows to the `;` is its value; elsewhere it is a selector. An at-rule's prelude reads as values.
 *
 * @param code The style sheet.
 * @param out Where the tokens go.
 * @param sass Whether `//` comments and `$` variables are SCSS's or Less's.
 */
function scanCss(code: string, out: Tokens, sass: boolean): void {
  const n = code.length;
  let at = 0;
  let depth = 0;
  let statementStart = true;
  let inValue = false;
  let inPrelude = false;
  let inAttributeSelector = false;
  while (at < n) {
    const char = code.charAt(at);
    const unit = code.charCodeAt(at);
    const start = at;
    let kind: TokenKind | null = null;
    let keepsStatement = false;
    if (isSpace(unit)) {
      at = spaceEnd(code, at);
      keepsStatement = true;
    } else if (code.startsWith('/*', at)) {
      at = sequenceEnd(code, at + 2, '*/', false);
      kind = 'comment';
      keepsStatement = true;
    } else if (sass && code.startsWith('//', at)) {
      at = lineEnd(code, at);
      kind = 'comment';
      keepsStatement = true;
    } else if (char === '"' || char === "'") {
      at = stringEnd(code, at + 1, char, true, false);
      kind = 'string';
    } else if (char === '@' && isWordStart(code, at + 1)) {
      at = wordEnd(code, at + 1, false, true);
      kind = 'keyword';
      inPrelude = true;
    } else if (char === '{') {
      at += 1;
      kind = 'punctuation';
      depth += 1;
      inValue = false;
      inPrelude = false;
      statementStart = true;
      out.add('{', kind);
      continue;
    } else if (char === '}' || char === ';') {
      at += 1;
      kind = 'punctuation';
      if (char === '}') {
        depth = Math.max(0, depth - 1);
      }
      inValue = false;
      inPrelude = false;
      statementStart = true;
      out.add(char, kind);
      continue;
    } else if (sass && char === '$' && isWordStart(code, at + 1)) {
      at = wordEnd(code, at + 1, false, true);
      kind = 'variable';
    } else if (char === '-' && code.charAt(at + 1) === '-' && (isWordStart(code, at + 2) || code.charAt(at + 2) === '-')) {
      at = wordEnd(code, at + 2, false, true);
      kind = 'variable';
      if (statementStart && depth > 0 && code.charAt(spaceEnd(code, at)) === ':') {
        inValue = true;
      }
    } else if (isDigit(unit) || (char === '.' && isDigit(code.charCodeAt(at + 1))) || ((char === '-' || char === '+') && (inValue || inPrelude) && isDigit(code.charCodeAt(at + 1)))) {
      at = numberEnd(code, char === '-' || char === '+' ? at + 1 : at);
      if (code.charAt(at) === '%') {
        at += 1;
      }
      kind = 'number';
    } else if (char === '#') {
      if (inValue || inPrelude) {
        let end = at + 1;
        while (end < n && /[0-9a-fA-F]/.test(code.charAt(end))) {
          end += 1;
        }
        at = end;
        kind = end > start + 1 ? 'number' : 'punctuation';
      } else if (isWordStart(code, at + 1) || code.charAt(at + 1) === '-') {
        at = wordEnd(code, at + 1, false, true);
        kind = 'attribute';
      } else {
        at += 1;
        kind = 'punctuation';
      }
    } else if (char === '.' && !inValue && (isWordStart(code, at + 1) || code.charAt(at + 1) === '-')) {
      at = wordEnd(code, at + 1, false, true);
      kind = 'attribute';
    } else if (char === ':') {
      const colons = code.charAt(at + 1) === ':' ? 2 : 1;
      if (!inValue && !inPrelude && isWordStart(code, at + colons)) {
        at = wordEnd(code, at + colons, false, true);
        kind = 'builtin';
      } else {
        at += 1;
        kind = 'operator';
      }
    } else if (char === '!' && isWordStart(code, at + 1)) {
      at = wordEnd(code, at + 1);
      kind = 'keyword';
    } else if (char === '[' && !inValue) {
      at += 1;
      kind = 'punctuation';
      inAttributeSelector = true;
    } else if (char === ']') {
      at += 1;
      kind = 'punctuation';
      inAttributeSelector = false;
    } else if (isWordStart(code, at) || (char === '-' && isWordStart(code, at + 1))) {
      const end = wordEnd(code, at, false, true);
      const word = code.slice(at, end);
      const after = spaceEnd(code, end, false);
      at = end;
      if (inAttributeSelector) {
        kind = 'attribute';
      } else if (inValue || inPrelude) {
        if (code.charAt(end) === '(') {
          kind = 'function';
          if (word.toLowerCase() === 'url' && code.charAt(end + 1) !== '"' && code.charAt(end + 1) !== "'") {
            // An unquoted address is one string, whatever slashes it holds.
            out.add(word, 'function');
            out.add('(', 'punctuation');
            let close = end + 1;
            while (close < n && code.charAt(close) !== ')' && code.charAt(close) !== '\n') {
              close += 1;
            }
            out.add(code.slice(end + 1, close), 'string');
            at = close;
            statementStart = false;
            continue;
          }
        }
      } else if (depth > 0 && statementStart && code.charAt(after) === ':' && !PSEUDO.has(code.slice(after + 1, wordEnd(code, after + 1, false, true)))) {
        kind = 'property';
        inValue = true;
      } else {
        kind = code.charAt(end) === '(' ? 'function' : 'tag';
      }
    } else if ('(),'.includes(char)) {
      at += 1;
      kind = 'punctuation';
    } else if ('>+~*&=|^$'.includes(char)) {
      at += 1;
      kind = 'operator';
    } else {
      at += 1;
    }
    if (at <= start) {
      at = start + 1;
    }
    out.add(code.slice(start, at), kind);
    if (!keepsStatement) {
      statementStart = false;
    }
  }
}

// ---------------------------------------------------------------------------------------------
// JSON

/**
 * Cuts JSON (with JSONC's comments and JSON5's single quotes and bare keys) into tokens: a string
 * or a word directly before a `:` is a property.
 *
 * @param code The JSON.
 * @param out Where the tokens go.
 */
function scanJson(code: string, out: Tokens): void {
  const n = code.length;
  let at = 0;
  while (at < n) {
    const char = code.charAt(at);
    const unit = code.charCodeAt(at);
    const start = at;
    let kind: TokenKind | null = null;
    if (isSpace(unit)) {
      at = spaceEnd(code, at);
    } else if (code.startsWith('//', at)) {
      at = lineEnd(code, at);
      kind = 'comment';
    } else if (code.startsWith('/*', at)) {
      at = sequenceEnd(code, at + 2, '*/', false);
      kind = 'comment';
    } else if (char === '"' || char === "'") {
      at = stringEnd(code, at + 1, char, true, false);
      kind = code.charAt(spaceEnd(code, at)) === ':' ? 'property' : 'string';
    } else if (isDigit(unit) || ((char === '-' || char === '+' || char === '.') && (isDigit(code.charCodeAt(at + 1)) || code.charAt(at + 1) === '.'))) {
      at = numberEnd(code, char === '-' || char === '+' ? at + 1 : at);
      kind = 'number';
    } else if (isWordStart(code, at, true)) {
      at = wordEnd(code, at, true);
      const word = code.slice(start, at);
      if (code.charAt(spaceEnd(code, at)) === ':') {
        kind = 'property';
      } else if (word === 'true' || word === 'false' || word === 'null') {
        kind = 'literal';
      } else if (word === 'NaN' || word === 'Infinity') {
        kind = 'number';
      }
    } else if ('{}[],:'.includes(char)) {
      at += 1;
      kind = 'punctuation';
    } else {
      at += 1;
    }
    out.add(code.slice(start, at), kind);
  }
}

// ---------------------------------------------------------------------------------------------
// Shell

/** The shell's reserved words. */
const BASH_KEYWORDS = words('if then else elif fi for while until do done case esac in function select time coproc');
/** Reserved words after which the next word is a command. */
const BASH_COMMAND_AFTER = words('if then else elif while until do time !');
/** The shell's builtin commands. */
const BASH_BUILTINS = words(
  'echo printf cd pwd read set unset export local declare readonly typeset source alias unalias eval exec exit return shift trap wait kill test true false break continue getopts umask ulimit type command builtin hash jobs fg bg disown let mapfile pushd popd dirs',
);

/**
 * Cuts shell code into tokens: commands, options, variables, strings (with the variables inside
 * double quotes), comments, and here-documents.
 *
 * The first word of a command (at the start of a line, or after `|`, `&&`, `;`, `(`, `$(`, or a
 * keyword such as `then`) is a function or a builtin, and a word that starts with `-` an option.
 * A here-document's body is a string from the line after its `<<WORD` to the line that is `WORD`.
 *
 * @param code The shell code.
 * @param out Where the tokens go.
 * @param commands Whether the first word is a command; a Dockerfile's arguments other than `RUN`'s are not.
 */
function scanBash(code: string, out: Tokens, commands: boolean): void {
  const n = code.length;
  let at = 0;
  let commandStart = commands;
  const heredocs: { word: string; tabs: boolean }[] = [];
  while (at < n) {
    const char = code.charAt(at);
    const unit = code.charCodeAt(at);
    const start = at;
    let kind: TokenKind | null = null;
    if (isSpace(unit)) {
      at = spaceEnd(code, at, false);
      if (unit === NEWLINE || unit === 13 || at === start) {
        at = start + 1;
        if (unit === NEWLINE) {
          const continued = code.charCodeAt(start - 1) === BACKSLASH || (code.charCodeAt(start - 1) === 13 && code.charCodeAt(start - 2) === BACKSLASH);
          if (!continued && commands) {
            commandStart = true;
          }
          out.add('\n', null);
          if (heredocs.length > 0) {
            at = heredocBodies(code, at, heredocs, out);
            heredocs.length = 0;
          }
          continue;
        }
      }
    } else if (char === '#' && (start === 0 || isSpace(code.charCodeAt(start - 1)) || ';|&('.includes(code.charAt(start - 1)))) {
      at = lineEnd(code, at);
      kind = 'comment';
    } else if (char === "'") {
      at = sequenceEnd(code, at + 1, "'", false);
      kind = 'string';
      commandStart = false;
    } else if (char === '"') {
      at = doubleQuoted(code, at, out);
      commandStart = false;
      continue;
    } else if (char === '$') {
      const end = shellVariable(code, at);
      if (code.startsWith('$(', at)) {
        at += code.startsWith('$((', at) ? 3 : 2;
        kind = 'operator';
        commandStart = commands && !code.startsWith('$((', start);
      } else if (code.startsWith("$'", at)) {
        at = stringEnd(code, at + 2, "'", true, true);
        kind = 'string';
      } else if (end > at + 1) {
        at = end;
        kind = 'variable';
        commandStart = false;
      } else {
        at += 1;
      }
    } else if (char === '`') {
      at = sequenceEnd(code, at + 1, '`', true);
      kind = 'string';
    } else if (code.startsWith('<<', at) && !code.startsWith('<<<', at)) {
      const heredoc = /<<(-?)[ \t]*(['"]?)([A-Za-z_][A-Za-z0-9_]*)\2/y;
      heredoc.lastIndex = at;
      const found = heredoc.exec(code);
      if (found === null) {
        at += 2;
        kind = 'operator';
      } else {
        const opener = found[1] === '-' ? 3 : 2;
        out.add(code.slice(at, at + opener), 'operator');
        heredocs.push({ word: found[3] ?? '', tabs: found[1] === '-' });
        at += found[0].length;
        out.add(code.slice(start + opener, at), 'string');
        continue;
      }
    } else if (char === '\\') {
      at = Math.min(at + 2, n);
    } else if ('|&;(){}<>!'.includes(char)) {
      let end = at + 1;
      while (end < n && '|&;<>'.includes(code.charAt(end)) && '|&;<>'.includes(char)) {
        end += 1;
      }
      const operator = code.slice(at, end);
      at = end;
      kind = '(){}'.includes(char) ? 'punctuation' : 'operator';
      if (commands && ['|', '||', '&&', ';', '&', '(', '{', '!', '|&', ';;'].includes(operator)) {
        commandStart = true;
      }
    } else if (char === '[' || char === ']') {
      at += code.charAt(at + 1) === char ? 2 : 1;
      kind = 'punctuation';
      commandStart = false;
    } else {
      let end = at;
      while (end < n && !isSpace(code.charCodeAt(end)) && !'|&;(){}<>"\'`$\\'.includes(code.charAt(end))) {
        end += 1;
      }
      if (end === at) {
        end = at + 1;
      }
      const word = code.slice(at, end);
      const assignment = /^[A-Za-z_][A-Za-z0-9_]*\+?=/.exec(word);
      if (commandStart && assignment !== null) {
        const name = assignment[0].replace(/\+?=$/, '');
        out.add(name, 'variable');
        out.add(assignment[0].slice(name.length), 'operator');
        out.add(word.slice(assignment[0].length), null);
        at = end;
        continue;
      }
      at = end;
      if (BASH_KEYWORDS.has(word) && (commandStart || word === 'in' || word === 'do' || word === 'then')) {
        kind = 'keyword';
        commandStart = commands && BASH_COMMAND_AFTER.has(word);
      } else if (commandStart) {
        kind = BASH_BUILTINS.has(word) ? 'builtin' : 'function';
        commandStart = false;
      } else if (word.startsWith('-')) {
        kind = 'attribute';
      } else if (/^\d+$/.test(word)) {
        kind = 'number';
      }
    }
    if (at <= start) {
      at = start + 1;
    }
    out.add(code.slice(start, at), kind);
  }
}

/**
 * Finds the end of a shell variable at a `$`: `$name`, `${...}`, `$1`, `$@`, `$?`.
 *
 * @param code The text.
 * @param from The position of the `$`.
 * @returns The position past it, or `from + 1` where none follows the `$`.
 */
function shellVariable(code: string, from: number): number {
  const next = code.charAt(from + 1);
  if (next === '{') {
    let end = from + 2;
    while (end < code.length && code.charAt(end) !== '}' && code.charAt(end) !== '\n') {
      end += 1;
    }
    return code.charAt(end) === '}' ? end + 1 : end;
  }
  if (isWordStart(code, from + 1)) {
    return wordEnd(code, from + 1);
  }
  if (next !== '' && '0123456789@*#?$!-'.includes(next)) {
    return from + 2;
  }
  return from + 1;
}

/**
 * Adds a double-quoted shell string, its variables and `$(...)` as variables.
 *
 * @param code The text.
 * @param from The position of the opening `"`.
 * @param out Where the tokens go.
 * @returns The position past the closing `"`, or the end of the text.
 */
function doubleQuoted(code: string, from: number, out: Tokens): number {
  let piece = from;
  let at = from + 1;
  while (at < code.length) {
    const char = code.charAt(at);
    if (char === '\\') {
      at += 2;
    } else if (char === '"') {
      at += 1;
      out.add(code.slice(piece, at), 'string');
      return at;
    } else if (char === '$' && code.charAt(at + 1) === '(') {
      out.add(code.slice(piece, at), 'string');
      let depth = 0;
      let end = at + 1;
      while (end < code.length) {
        const inner = code.charAt(end);
        if (inner === '(') {
          depth += 1;
        } else if (inner === ')') {
          depth -= 1;
          if (depth === 0) {
            end += 1;
            break;
          }
        } else if (inner === '"' && depth <= 1) {
          break;
        }
        end += 1;
      }
      out.add(code.slice(at, end), 'variable');
      piece = end;
      at = end;
    } else if (char === '$' && shellVariable(code, at) > at + 1) {
      out.add(code.slice(piece, at), 'string');
      const end = shellVariable(code, at);
      out.add(code.slice(at, end), 'variable');
      piece = end;
      at = end;
    } else {
      at += 1;
    }
  }
  const stop = Math.min(at, code.length);
  out.add(code.slice(piece, stop), 'string');
  return stop;
}

/**
 * Adds the bodies of the here-documents a line opened, each to the line that ends it.
 *
 * @param code The text.
 * @param from The start of the line after the one that opened them.
 * @param heredocs Their end words, in order, and whether leading tabs are stripped (`<<-`).
 * @param out Where the tokens go.
 * @returns The position past the last body's end line.
 */
function heredocBodies(code: string, from: number, heredocs: readonly { word: string; tabs: boolean }[], out: Tokens): number {
  let at = from;
  for (const { word, tabs } of heredocs) {
    const bodyStart = at;
    while (at < code.length) {
      const end = lineEnd(code, at);
      const line = code.slice(at, end).replace(/\r$/, '');
      const next = Math.min(end + 1, code.length);
      if ((tabs ? line.replace(/^\t+/, '') : line) === word) {
        out.add(code.slice(bodyStart, next), 'string');
        at = next;
        break;
      }
      at = next;
      if (at >= code.length) {
        out.add(code.slice(bodyStart, at), 'string');
      }
    }
  }
  return at;
}

/**
 * Cuts a terminal session into tokens: a line that starts with a prompt (`$ `, `% `, `> `) is a
 * command after a dim prompt, and any other line is the command's output, left plain.
 *
 * @param code The session.
 * @param out Where the tokens go.
 */
function scanConsole(code: string, out: Tokens): void {
  let at = 0;
  while (at < code.length) {
    const end = lineEnd(code, at);
    const line = code.slice(at, end);
    const prompt = /^\s*(?:[\w.@~:/-]*[$%#>] )/.exec(line);
    if (prompt !== null && prompt[0].length < 64) {
      out.add(prompt[0], 'meta');
      scanBash(line.slice(prompt[0].length), out, true);
    } else {
      out.add(line, null);
    }
    if (end < code.length) {
      out.add('\n', null);
    }
    at = end + 1;
  }
}

// ---------------------------------------------------------------------------------------------
// YAML

/** The words YAML reads as a boolean or a null. */
const YAML_LITERALS = words('true false null yes no on off True False Null TRUE FALSE NULL Yes No On Off ~');
/** A YAML number: an integer, a decimal with an exponent, a hexadecimal or octal integer, or infinity and NaN. */
const YAML_NUMBER = /^(?:[-+]?(?:\d[\d_]*(?:\.[\d_]*)?|\.\d[\d_]*)(?:[eE][-+]?\d+)?|0x[0-9a-fA-F_]+|0o[0-7_]+|[-+]?\.(?:inf|Inf|INF)|\.(?:nan|NaN|NAN))$/;

/**
 * Cuts YAML into tokens, a line at a time: keys, list markers, comments, anchors and aliases,
 * tags, and values, with a block scalar's (`|`, `>`) lines read as one string while they are
 * indented past the key that opened it.
 *
 * @param code The YAML.
 * @param out Where the tokens go.
 */
function scanYaml(code: string, out: Tokens): void {
  let at = 0;
  let blockIndent = -1;
  while (at < code.length) {
    const end = lineEnd(code, at);
    const line = code.slice(at, end);
    const indent = line.length - line.trimStart().length;
    if (blockIndent >= 0 && (line.trim() === '' || indent > blockIndent)) {
      out.add(line, 'string');
    } else {
      blockIndent = yamlLine(line, indent, out);
    }
    if (end < code.length) {
      out.add('\n', null);
    }
    at = end + 1;
  }
}

/**
 * Adds one line of YAML that is not inside a block scalar.
 *
 * @param line The line.
 * @param indent How far it is indented.
 * @param out Where the tokens go.
 * @returns The indentation a block scalar this line opens leaves behind, or -1.
 */
function yamlLine(line: string, indent: number, out: Tokens): number {
  out.add(line.slice(0, indent), null);
  let at = indent;
  const rest = line.slice(indent);
  if (rest.startsWith('#')) {
    out.add(rest, 'comment');
    return -1;
  }
  if (/^(?:---|\.\.\.)(?:\s|$)/.test(rest)) {
    out.add(rest, 'meta');
    return -1;
  }
  let keyIndent = indent;
  while (line.startsWith('- ', at) || (line.charAt(at) === '-' && at === line.length - 1)) {
    out.add('-', 'punctuation');
    const after = spaceEnd(line, at + 1);
    out.add(line.slice(at + 1, after), null);
    keyIndent = at;
    at = after;
  }
  const key = yamlKey(line, at);
  if (key > at) {
    out.add(line.slice(at, key), 'property');
    out.add(':', 'punctuation');
    at = key + 1;
  }
  return yamlValue(line, at, out) ? keyIndent : -1;
}

/**
 * Finds a YAML key at a position: a plain or quoted word before a `:` that ends the line or has a space after it.
 *
 * @param line The line.
 * @param from Where the key would start.
 * @returns The position of the key's `:`, or `from` where there is no key.
 */
function yamlKey(line: string, from: number): number {
  const first = line.charAt(from);
  if (first === '"' || first === "'") {
    const close = line.indexOf(first, from + 1);
    return close !== -1 && line.charAt(close + 1) === ':' && (close + 2 >= line.length || line.charAt(close + 2) === ' ') ? close + 1 : from;
  }
  if (first === '' || '-?:,[]{}#&*!|>%@`'.includes(first)) {
    return from;
  }
  const spaced = line.indexOf(': ', from);
  const colon = spaced !== -1 ? spaced : line.endsWith(':') ? line.length - 1 : -1;
  if (colon <= from) {
    return from;
  }
  const comment = line.indexOf(' #', from);
  return comment !== -1 && comment < colon ? from : colon;
}

/**
 * Adds a YAML value: a comment, a block scalar's indicator, a quoted string, an anchor, an alias,
 * a tag, a flow collection's pieces, or a plain scalar read as a literal, a number, or a string.
 *
 * @param line The line.
 * @param from Where the value starts.
 * @param out Where the tokens go.
 * @returns Whether the value opens a block scalar.
 */
function yamlValue(line: string, from: number, out: Tokens): boolean {
  let at = from;
  let block = false;
  // How deep in a flow collection (`[a, b]`, `{a: 1}`) the value is, where `,` ends a scalar.
  let flow = 0;
  while (at < line.length) {
    const char = line.charAt(at);
    const start = at;
    let kind: TokenKind | null = null;
    if (char === ' ' || char === '\t') {
      at = spaceEnd(line, at);
    } else if (char === '#' && (at === 0 || line.charAt(at - 1) === ' ' || line.charAt(at - 1) === '\t')) {
      at = line.length;
      kind = 'comment';
    } else if ((char === '|' || char === '>') && /^[|>][-+0-9]*\s*(?:#.*)?$/.test(line.slice(at))) {
      at += 1;
      while (at < line.length && '-+0123456789'.includes(line.charAt(at))) {
        at += 1;
      }
      kind = 'operator';
      block = true;
    } else if (char === '"' || char === "'") {
      at = stringEnd(line, at + 1, char, char === '"', false, char === "'");
      kind = 'string';
    } else if (char === '&' || char === '*' || char === '!') {
      at += 1;
      while (at < line.length && !' \t,[]{}'.includes(line.charAt(at))) {
        at += 1;
      }
      kind = char === '!' ? 'meta' : 'variable';
    } else if ('[]{},'.includes(char)) {
      at += 1;
      kind = 'punctuation';
      flow += char === '[' || char === '{' ? 1 : char === ']' || char === '}' ? -1 : 0;
    } else {
      // A plain scalar runs to a comment, or inside a flow collection to its next piece.
      let end = at;
      while (end < line.length && !(line.charAt(end) === '#' && (line.charAt(end - 1) === ' ' || line.charAt(end - 1) === '\t'))) {
        if (flow > 0 && ',[]{}'.includes(line.charAt(end))) {
          break;
        }
        end += 1;
      }
      let scalarEnd = end;
      while (scalarEnd > at && (line.charAt(scalarEnd - 1) === ' ' || line.charAt(scalarEnd - 1) === '\t')) {
        scalarEnd -= 1;
      }
      const scalar = line.slice(at, scalarEnd);
      kind = YAML_LITERALS.has(scalar) ? 'literal' : YAML_NUMBER.test(scalar) ? 'number' : 'string';
      at = scalarEnd;
      if (at === start) {
        at = start + 1;
      }
    }
    out.add(line.slice(start, at), kind);
  }
  return block;
}

// ---------------------------------------------------------------------------------------------
// TOML and INI

/**
 * Cuts TOML, or INI with `ini`, into tokens: section headers, keys, comments, and values (strings,
 * TOML's multi-line strings, numbers and dates, booleans, and arrays and inline tables, which may
 * span lines).
 *
 * @param code The file.
 * @param out Where the tokens go.
 * @param ini Whether it is INI, where `;` also starts a comment, `:` may set a key, and an unquoted value is a string.
 */
function scanConfig(code: string, out: Tokens, ini: boolean): void {
  const n = code.length;
  let at = 0;
  let depth = 0;
  let expectKey = true;
  while (at < n) {
    const char = code.charAt(at);
    const unit = code.charCodeAt(at);
    const start = at;
    let kind: TokenKind | null = null;
    if (isSpace(unit)) {
      at = spaceEnd(code, at);
      if (depth === 0 && code.slice(start, at).includes('\n')) {
        expectKey = true;
      }
    } else if (char === '#' || (ini && char === ';' && (expectKey || isSpace(code.charCodeAt(at - 1))))) {
      at = lineEnd(code, at);
      kind = 'comment';
    } else if (expectKey && depth === 0 && char === '[') {
      const close = code.indexOf(']', at);
      const end = lineEnd(code, at);
      at = close === -1 || close > end ? end : close + (code.charAt(close + 1) === ']' ? 2 : 1);
      kind = 'type';
      expectKey = false;
    } else if (expectKey && depth === 0) {
      // A key runs to its `=` (or INI's `:`) on the line; a line without one is left as it is.
      const end = lineEnd(code, at);
      let equals = at;
      while (equals < end && code.charAt(equals) !== '=' && !(ini && code.charAt(equals) === ':') && code.charAt(equals) !== '#') {
        if (code.charAt(equals) === '"' || code.charAt(equals) === "'") {
          equals = stringEnd(code, equals + 1, code.charAt(equals), true, false) - 1;
        }
        equals += 1;
      }
      if (equals < end && code.charAt(equals) !== '#') {
        let keyEnd = equals;
        while (keyEnd > at && isSpace(code.charCodeAt(keyEnd - 1))) {
          keyEnd -= 1;
        }
        out.add(code.slice(at, keyEnd), 'property');
        out.add(code.slice(keyEnd, equals), null);
        out.add(code.charAt(equals), 'operator');
        at = equals + 1;
        expectKey = false;
        if (ini) {
          at = iniValue(code, at, end, out);
        }
        continue;
      }
      at = equals > at ? equals : at + 1;
    } else if (code.startsWith('"""', at) || code.startsWith("'''", at)) {
      at = sequenceEnd(code, at + 3, code.slice(at, at + 3), char === '"');
      kind = 'string';
    } else if (char === '"' || char === "'") {
      at = stringEnd(code, at + 1, char, char === '"', false);
      kind = 'string';
    } else if (char === '[' || char === '{') {
      depth += 1;
      at += 1;
      kind = 'punctuation';
    } else if (char === ']' || char === '}') {
      depth = Math.max(0, depth - 1);
      at += 1;
      kind = 'punctuation';
    } else if (char === ',' || char === '.') {
      at += 1;
      kind = 'punctuation';
    } else if (char === '=') {
      at += 1;
      kind = 'operator';
    } else if (isDigit(unit) || ((char === '-' || char === '+') && isDigit(code.charCodeAt(at + 1)))) {
      at += 1;
      while (at < n && /[0-9A-Za-z_:.+-]/.test(code.charAt(at))) {
        at += 1;
      }
      kind = 'number';
    } else if (isWordStart(code, at)) {
      at = wordEnd(code, at, false, true);
      const word = code.slice(start, at);
      if (code.charAt(spaceEnd(code, at)) === '=') {
        kind = 'property';
      } else if (word === 'true' || word === 'false') {
        kind = 'literal';
      } else if (word === 'inf' || word === 'nan') {
        kind = 'number';
      }
    } else {
      at += 1;
    }
    out.add(code.slice(start, at), kind);
  }
}

/**
 * Adds an INI value: the rest of the line, up to a comment, as a literal, a number, or a string.
 *
 * @param code The file.
 * @param from Where the value starts, past the `=`.
 * @param end The end of its line.
 * @param out Where the tokens go.
 * @returns The position past the value, before any comment.
 */
function iniValue(code: string, from: number, end: number, out: Tokens): number {
  const lead = spaceEnd(code, from, false);
  out.add(code.slice(from, lead), null);
  let stop = lead;
  while (stop < end && !((code.charAt(stop) === ';' || code.charAt(stop) === '#') && isSpace(code.charCodeAt(stop - 1)))) {
    stop += 1;
  }
  let valueEnd = stop;
  while (valueEnd > lead && isSpace(code.charCodeAt(valueEnd - 1))) {
    valueEnd -= 1;
  }
  const value = code.slice(lead, valueEnd);
  const kind: TokenKind = /^(?:true|false|yes|no|on|off)$/i.test(value) ? 'literal' : /^[-+]?\d[\d.]*$/.test(value) ? 'number' : 'string';
  out.add(value, kind);
  out.add(code.slice(valueEnd, stop), null);
  return stop;
}

// ---------------------------------------------------------------------------------------------
// Diffs, Markdown, Dockerfiles, and Makefiles

/**
 * Cuts a diff into tokens a line at a time: file headers and hunk headers are meta, an added line
 * is inserted, a removed one deleted, and context is left plain.
 *
 * @param code The diff.
 * @param out Where the tokens go.
 */
function scanDiff(code: string, out: Tokens): void {
  let at = 0;
  while (at < code.length) {
    const end = lineEnd(code, at);
    const line = code.slice(at, end);
    let kind: TokenKind | null = null;
    if (/^(?:\+\+\+ |--- |@@|diff |index |new file|deleted file|similarity |rename |old mode|new mode|Binary files)/.test(line)) {
      kind = 'meta';
    } else if (line.startsWith('+') || line.startsWith('>')) {
      kind = 'inserted';
    } else if (line.startsWith('-') || line.startsWith('<')) {
      kind = 'deleted';
    } else if (line.startsWith('!')) {
      kind = 'keyword';
    }
    out.add(line, kind);
    if (end < code.length) {
      out.add('\n', null);
    }
    at = end + 1;
  }
}

/**
 * Cuts Markdown into tokens a line at a time: headings, fences and the code between them,
 * quote and list markers, rules, and inside a line code spans, emphasis, and link addresses.
 *
 * @param code The Markdown.
 * @param out Where the tokens go.
 */
function scanMarkdown(code: string, out: Tokens): void {
  let at = 0;
  let fence = '';
  while (at < code.length) {
    const end = lineEnd(code, at);
    const line = code.slice(at, end);
    const fenceMatch = /^\s{0,3}(`{3,}|~{3,})/.exec(line);
    if (fence !== '') {
      if (fenceMatch?.[1]?.startsWith(fence) === true && line.trim().length === fenceMatch[1].length) {
        out.add(line, 'meta');
        fence = '';
      } else {
        out.add(line, 'string');
      }
    } else if (fenceMatch !== null) {
      out.add(line, 'meta');
      fence = fenceMatch[1] ?? '```';
    } else if (/^\s{0,3}#{1,6}(?:\s|$)/.test(line)) {
      out.add(line, 'heading');
    } else if (/^\s{0,3}(?:[-*_]\s*){3,}$/.test(line)) {
      out.add(line, 'meta');
    } else {
      const marker = /^\s*(?:>\s?)*(?:[-*+]\s+|\d{1,9}[.)]\s+)?/.exec(line);
      const markerLength = marker?.[0].length ?? 0;
      out.add(line.slice(0, markerLength), markerLength > 0 && line.trim() !== '' ? 'punctuation' : null);
      markdownInline(line.slice(markerLength), out);
    }
    if (end < code.length) {
      out.add('\n', null);
    }
    at = end + 1;
  }
}

/**
 * Adds one line of Markdown's inline text: code spans, emphasis, and the address of a link.
 *
 * A marker whose closing is not found is remembered as having none further on the line, so a
 * line of a thousand unclosed `*` costs one search, not a thousand.
 *
 * @param line The line's text, past its markers.
 * @param out Where the tokens go.
 */
function markdownInline(line: string, out: Tokens): void {
  const unclosed = new Set<string>();
  let piece = 0;
  let at = 0;
  const find = (marker: string, from: number): number => {
    if (unclosed.has(marker)) {
      return -1;
    }
    const found = line.indexOf(marker, from);
    if (found === -1) {
      unclosed.add(marker);
    }
    return found;
  };
  const emit = (end: number, kind: TokenKind): void => {
    out.add(line.slice(piece, at), null);
    out.add(line.slice(at, end), kind);
    at = end;
    piece = end;
  };
  while (at < line.length) {
    const char = line.charAt(at);
    if (char === '`') {
      const close = find('`', at + 1);
      if (close !== -1) {
        emit(close + 1, 'string');
        continue;
      }
    } else if ((char === '*' || char === '_') && line.charAt(at + 1) === char) {
      const close = find(char.repeat(2), at + 2);
      if (close > at + 2) {
        emit(close + 2, 'emphasis');
        continue;
      }
    } else if ((char === '*' || char === '_') && line.charAt(at + 1).trim() !== '') {
      const close = find(char, at + 1);
      if (close > at + 1) {
        emit(close + 1, 'emphasis');
        continue;
      }
    } else if (char === ']' && line.charAt(at + 1) === '(') {
      const close = find(')', at + 2);
      if (close !== -1) {
        out.add(line.slice(piece, at + 1), null);
        at += 1;
        piece = at;
        emit(close + 1, 'string');
        continue;
      }
    }
    at += 1;
  }
  out.add(line.slice(piece), null);
}

/** A Dockerfile's instructions. */
const DOCKER_INSTRUCTIONS = words('FROM RUN CMD LABEL MAINTAINER EXPOSE ENV ADD COPY ENTRYPOINT VOLUME USER WORKDIR ARG ONBUILD STOPSIGNAL HEALTHCHECK SHELL');
/** The instructions whose arguments are a shell command. */
const DOCKER_SHELL = words('RUN CMD ENTRYPOINT SHELL HEALTHCHECK');

/**
 * Cuts a Dockerfile into tokens: comments, instructions, and their arguments (to the end of the
 * line, or past a trailing backslash), which are shell commands for `RUN` and its kind and shell
 * words without commands for the rest.
 *
 * @param code The Dockerfile.
 * @param out Where the tokens go.
 */
function scanDockerfile(code: string, out: Tokens): void {
  let at = 0;
  while (at < code.length) {
    const lead = spaceEnd(code, at);
    out.add(code.slice(at, lead), null);
    at = lead;
    if (at >= code.length) {
      break;
    }
    if (code.charAt(at) === '#') {
      const end = lineEnd(code, at);
      out.add(code.slice(at, end), 'comment');
      at = end;
      continue;
    }
    const wordStop = wordEnd(code, at);
    const instruction = code.slice(at, wordStop).toUpperCase();
    let end = lineEnd(code, at);
    while (end < code.length && /\\\s*$/.test(code.slice(Math.max(at, end - 8), end))) {
      end = lineEnd(code, end + 1);
    }
    if (DOCKER_INSTRUCTIONS.has(instruction)) {
      out.add(code.slice(at, wordStop), 'keyword');
      const rest = code.slice(wordStop, end);
      if (instruction === 'FROM') {
        // A stage's name after `AS`; the line is short, and a long one is not searched for it.
        const as = rest.length < 512 ? /^(.*?\s)(as)(\s+\S+\s*)$/i.exec(rest) : null;
        if (as !== null) {
          scanBash(as[1] ?? '', out, false);
          out.add(as[2] ?? '', 'keyword');
          scanBash(as[3] ?? '', out, false);
        } else {
          scanBash(rest, out, false);
        }
      } else {
        scanBash(rest, out, DOCKER_SHELL.has(instruction));
      }
    } else {
      out.add(code.slice(at, end), null);
    }
    at = end;
  }
}

/** A Makefile's directives. */
const MAKE_DIRECTIVES = words('include -include sinclude ifeq ifneq ifdef ifndef else endif define endef export unexport override vpath');

/**
 * Cuts a Makefile into tokens: comments, directives, variable assignments, rule targets, recipe
 * lines (after a tab), and the variables (`$(NAME)`, `${NAME}`, `$@`) anywhere in them.
 *
 * @param code The Makefile.
 * @param out Where the tokens go.
 */
function scanMakefile(code: string, out: Tokens): void {
  let at = 0;
  while (at < code.length) {
    const end = lineEnd(code, at);
    const line = code.slice(at, end);
    const lead = line.length - line.trimStart().length;
    const trimmed = line.slice(lead);
    const firstWord = /^\S+/.exec(trimmed)?.[0] ?? '';
    if (line.startsWith('\t')) {
      out.add('\t', null);
      const prefix = /^[@+-]+/.exec(line.slice(1))?.[0] ?? '';
      out.add(prefix, 'operator');
      makeWords(line.slice(1 + prefix.length), out, true);
    } else if (trimmed.startsWith('#')) {
      out.add(line, 'comment');
    } else if (MAKE_DIRECTIVES.has(firstWord) || firstWord.startsWith('.')) {
      out.add(line.slice(0, lead), null);
      out.add(firstWord, 'keyword');
      makeWords(trimmed.slice(firstWord.length), out, false);
    } else {
      const assignment = /^([A-Za-z0-9_.-]+)(\s*)(\?=|:=|::=|\+=|!=|=)/.exec(trimmed);
      const rule = /^([^:=#]+)(:{1,2})(?!=)/.exec(trimmed);
      out.add(line.slice(0, lead), null);
      if (assignment !== null) {
        out.add(assignment[1] ?? '', 'variable');
        out.add(assignment[2] ?? '', null);
        out.add(assignment[3] ?? '', 'operator');
        makeWords(trimmed.slice(assignment[0].length), out, false);
      } else if (rule !== null) {
        makeWords(rule[1] ?? '', out, false, 'function');
        out.add(rule[2] ?? '', 'operator');
        makeWords(trimmed.slice(rule[0].length), out, false);
      } else {
        makeWords(trimmed, out, false);
      }
    }
    if (end < code.length) {
      out.add('\n', null);
    }
    at = end + 1;
  }
}

/**
 * Adds a stretch of a Makefile line: variables, strings, and comments in it, the rest as `kind`.
 *
 * @param text The stretch.
 * @param out Where the tokens go.
 * @param recipe Whether it is a recipe, where a `#` is the shell's.
 * @param kind What the plain words are.
 */
function makeWords(text: string, out: Tokens, recipe: boolean, kind: TokenKind | null = null): void {
  let at = 0;
  let piece = 0;
  while (at < text.length) {
    const char = text.charAt(at);
    let end = -1;
    let found: TokenKind | null = null;
    if (char === '$' && (text.charAt(at + 1) === '(' || text.charAt(at + 1) === '{')) {
      const close = text.charAt(at + 1) === '(' ? ')' : '}';
      let depth = 0;
      end = at + 1;
      while (end < text.length) {
        if (text.charAt(end) === text.charAt(at + 1)) {
          depth += 1;
        } else if (text.charAt(end) === close) {
          depth -= 1;
          if (depth === 0) {
            end += 1;
            break;
          }
        }
        end += 1;
      }
      found = 'variable';
    } else if (char === '$' && at + 1 < text.length) {
      end = at + 2;
      found = 'variable';
    } else if (char === '"' || char === "'") {
      end = stringEnd(text, at + 1, char, true, false);
      found = 'string';
    } else if (char === '#' && !recipe) {
      end = text.length;
      found = 'comment';
    }
    if (end > at) {
      out.add(text.slice(piece, at), kind);
      out.add(text.slice(at, end), found);
      at = end;
      piece = end;
    } else {
      at += 1;
    }
  }
  out.add(text.slice(piece), kind);
}
