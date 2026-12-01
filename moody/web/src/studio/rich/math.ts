/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * TeX math, as the agent writes it, converted into a MathML tree the browser typesets itself.
 *
 * Current Chrome, Firefox, and Safari all typeset MathML Core natively, so a formula needs no
 * library, no font of the site's own, and no markup: this module turns the TeX into plain data
 * ({@link MathNode}), and `MathView.tsx` builds the elements from it with the DOM's own calls,
 * setting text as text. Only the elements of {@link MATH_TAGS} and the attributes of
 * {@link MATH_ATTRIBUTES} are ever produced, and a `class` only from {@link MATH_CLASSES}, so a
 * formula cannot carry a link, a handler, or a style of its own.
 *
 * The parser is a hand-written scanner with recursive descent over the source, one pass, so a
 * long or hostile formula costs time in proportion to its length. It stops at {@link MAX_DEPTH}
 * levels of nesting and refuses a source longer than {@link MAX_TEX_LENGTH}.
 *
 * What it reads is the TeX models write, close to KaTeX's: scripts and primes; fractions,
 * binomials, and roots; big operators, whose limits go under and over in display math and to the
 * side inline (`\limits` and `\nolimits` decide otherwise); the Greek letters, relations,
 * arrows, dots, and named functions; the font commands, which map letters to Unicode's
 * mathematical alphanumerics since MathML Core keeps `mathvariant` for `normal` alone; `\left`,
 * `\middle`, `\right`, and the `\big` sizes; accents and braces; spaces; the matrix, cases, and
 * alignment environments and `array`; and `\boxed`, `\cancel`, `\color`, `\overset`,
 * `\substack`, `\phantom`, `\tag`, and the like. Rules on a table, a box, and a strike-through
 * are classes the stylesheet draws, since MathML Core has no attribute for them.
 *
 * A command it does not know is shown as its name in the error color, the rest of the formula
 * typeset around it, as KaTeX does without throwing. Only a source that is broken in structure
 * (an unbalanced brace, a missing argument, an environment never ended) fails as a whole. Display
 * math written as rows (`&` and `\\` with no environment around them, which models often do) is
 * typeset as an `aligned` block rather than refused.
 * @module
 */

/** One element of the tree a formula becomes. */
export interface MathNode {
  /** The MathML element's name, one of {@link MATH_TAGS}. */
  tag: string;
  /** Its attributes, each one of {@link MATH_ATTRIBUTES}. */
  attrs?: Readonly<Record<string, string>>;
  /** Its text, for a token element (`mi`, `mn`, `mo`, `mtext`). */
  text?: string;
  /** Its children, for any other element. */
  children?: readonly MathNode[];
}

/** A formula's tree, or why it could not be read. */
export type MathResult = { ok: true; node: MathNode } | { ok: false; error: string };

/** The longest source read, in UTF-16 units. */
export const MAX_TEX_LENGTH = 20_000;

/** How deeply groups, arguments, and environments may nest. */
export const MAX_DEPTH = 64;

/** The elements a tree may hold. */
export const MATH_TAGS: ReadonlySet<string> = new Set([
  'math',
  'mrow',
  'mi',
  'mn',
  'mo',
  'mtext',
  'mspace',
  'msup',
  'msub',
  'msubsup',
  'munder',
  'mover',
  'munderover',
  'mfrac',
  'msqrt',
  'mroot',
  'mtable',
  'mtr',
  'mtd',
  'mstyle',
  'mpadded',
  'mphantom',
]);

/** The attributes an element may carry. */
export const MATH_ATTRIBUTES: ReadonlySet<string> = new Set([
  'alttext',
  'display',
  'displaystyle',
  'scriptlevel',
  'mathvariant',
  'mathcolor',
  'mathbackground',
  'mathsize',
  'stretchy',
  'fence',
  'separator',
  'form',
  'lspace',
  'rspace',
  'accent',
  'accentunder',
  'linethickness',
  'movablelimits',
  'largeop',
  'symmetric',
  'minsize',
  'maxsize',
  'width',
  'height',
  'depth',
  'voffset',
  'class',
]);

/** The classes an element may carry, each drawn by `math.css`. */
export const MATH_CLASSES: ReadonlySet<string> = new Set([
  'math-error',
  'math-boxed',
  'math-cancel',
  'math-bcancel',
  'math-xcancel',
  'math-left',
  'math-right',
  'math-center',
  'math-align-r',
  'math-align-l',
  'math-gap',
  'math-line-l',
  'math-line-r',
  'math-line-t',
  'math-line-b',
  'math-compact',
  'math-highlight',
  'math-red',
  'math-green',
  'math-blue',
  'math-amber',
  'math-purple',
  'math-lime',
  'math-gray',
  'math-white',
  'math-neg-thin',
  'math-neg-med',
  'math-neg-thick',
  'math-neg-third',
  'math-neg-half',
  'math-neg-quad',
]);

/** A font a run of letters and digits is set in, as Unicode's mathematical alphanumerics have them. */
type Variant =
  | 'normal'
  | 'bold'
  | 'italic'
  | 'bold-italic'
  | 'double-struck'
  | 'script'
  | 'bold-script'
  | 'fraktur'
  | 'bold-fraktur'
  | 'sans-serif'
  | 'bold-sans-serif'
  | 'sans-serif-italic'
  | 'sans-serif-bold-italic'
  | 'monospace';

/** Where each font's capital A and small a are, in the Mathematical Alphanumeric Symbols block. */
const LATIN: Readonly<Partial<Record<Variant, readonly [number, number]>>> = {
  bold: [0x1d400, 0x1d41a],
  italic: [0x1d434, 0x1d44e],
  'bold-italic': [0x1d468, 0x1d482],
  script: [0x1d49c, 0x1d4b6],
  'bold-script': [0x1d4d0, 0x1d4ea],
  fraktur: [0x1d504, 0x1d51e],
  'double-struck': [0x1d538, 0x1d552],
  'bold-fraktur': [0x1d56c, 0x1d586],
  'sans-serif': [0x1d5a0, 0x1d5ba],
  'bold-sans-serif': [0x1d5d4, 0x1d5ee],
  'sans-serif-italic': [0x1d608, 0x1d622],
  'sans-serif-bold-italic': [0x1d63c, 0x1d656],
  monospace: [0x1d670, 0x1d68a],
};

/** The letters a font has in the Letterlike Symbols block instead, where its own block leaves a hole. */
const LATIN_HOLES: Readonly<Partial<Record<Variant, Readonly<Record<string, string>>>>> = {
  italic: { h: 'ℎ' },
  script: { B: 'ℬ', E: 'ℰ', F: 'ℱ', H: 'ℋ', I: 'ℐ', L: 'ℒ', M: 'ℳ', R: 'ℛ', e: 'ℯ', g: 'ℊ', o: 'ℴ' },
  fraktur: { C: 'ℭ', H: 'ℌ', I: 'ℑ', R: 'ℜ', Z: 'ℨ' },
  'double-struck': { C: 'ℂ', H: 'ℍ', N: 'ℕ', P: 'ℙ', Q: 'ℚ', R: 'ℝ', Z: 'ℤ' },
};

/** Where each font's digit zero is. */
const DIGITS: Readonly<Partial<Record<Variant, number>>> = {
  bold: 0x1d7ce,
  'double-struck': 0x1d7d8,
  'sans-serif': 0x1d7e2,
  'bold-sans-serif': 0x1d7ec,
  monospace: 0x1d7f6,
};

/** Where each font's capital alpha is; its 58 Greek letters and symbols follow in {@link GREEK_ORDER}. */
const GREEK: Readonly<Partial<Record<Variant, number>>> = {
  bold: 0x1d6a8,
  italic: 0x1d6e2,
  'bold-italic': 0x1d71c,
  'bold-sans-serif': 0x1d756,
  'sans-serif-bold-italic': 0x1d790,
};

/** The order of the Greek letters and symbols in each font of the alphanumerics block. */
const GREEK_ORDER = 'ΑΒΓΔΕΖΗΘΙΚΛΜΝΞΟΠΡϴΣΤΥΦΧΨΩ∇αβγδεζηθικλμνξοπρςστυφχψω∂ϵϑϰϕϱϖ';

/**
 * Sets one character in a font, where Unicode has it in that font.
 *
 * @param character One character.
 * @param variant The font.
 * @returns The character in the font, or the character itself.
 */
function inVariant(character: string, variant: Variant): string {
  const code = character.codePointAt(0) ?? 0;
  if (/^[A-Za-z]$/.test(character)) {
    const hole = LATIN_HOLES[variant]?.[character];
    if (hole !== undefined) {
      return hole;
    }
    const starts = LATIN[variant];
    if (starts !== undefined) {
      const capital = character <= 'Z';
      return String.fromCodePoint((capital ? starts[0] : starts[1]) + code - (capital ? 0x41 : 0x61));
    }
    return character;
  }
  if (/^[0-9]$/.test(character)) {
    const zero = DIGITS[variant];
    return zero === undefined ? character : String.fromCodePoint(zero + code - 0x30);
  }
  const greek = GREEK[variant];
  const index = GREEK_ORDER.indexOf(character);
  return greek === undefined || index < 0 ? character : String.fromCodePoint(greek + index);
}

/** The lowercase Greek letters and their variants, which are italic as identifiers. */
const GREEK_LOWER: Readonly<Record<string, string>> = {
  alpha: 'α',
  beta: 'β',
  gamma: 'γ',
  delta: 'δ',
  epsilon: 'ϵ',
  varepsilon: 'ε',
  zeta: 'ζ',
  eta: 'η',
  theta: 'θ',
  vartheta: 'ϑ',
  iota: 'ι',
  kappa: 'κ',
  varkappa: 'ϰ',
  lambda: 'λ',
  mu: 'μ',
  nu: 'ν',
  xi: 'ξ',
  omicron: 'ο',
  pi: 'π',
  varpi: 'ϖ',
  rho: 'ρ',
  varrho: 'ϱ',
  sigma: 'σ',
  varsigma: 'ς',
  tau: 'τ',
  upsilon: 'υ',
  phi: 'ϕ',
  varphi: 'φ',
  chi: 'χ',
  psi: 'ψ',
  omega: 'ω',
  digamma: 'ϝ',
  ell: 'ℓ',
  imath: 'ı',
  jmath: 'ȷ',
};

/** The capital Greek letters and the other symbols that are upright as identifiers. */
const UPRIGHT: Readonly<Record<string, string>> = {
  Alpha: 'Α',
  Beta: 'Β',
  Gamma: 'Γ',
  Delta: 'Δ',
  Epsilon: 'Ε',
  Zeta: 'Ζ',
  Eta: 'Η',
  Theta: 'Θ',
  Iota: 'Ι',
  Kappa: 'Κ',
  Lambda: 'Λ',
  Mu: 'Μ',
  Nu: 'Ν',
  Xi: 'Ξ',
  Omicron: 'Ο',
  Pi: 'Π',
  Rho: 'Ρ',
  Sigma: 'Σ',
  Tau: 'Τ',
  Upsilon: 'Υ',
  Phi: 'Φ',
  Chi: 'Χ',
  Psi: 'Ψ',
  Omega: 'Ω',
  infty: '∞',
  partial: '∂',
  nabla: '∇',
  hbar: 'ℏ',
  hslash: 'ℏ',
  Re: 'ℜ',
  Im: 'ℑ',
  aleph: 'ℵ',
  beth: 'ℶ',
  gimel: 'ℷ',
  wp: '℘',
  emptyset: '∅',
  varnothing: '∅',
  top: '⊤',
  bot: '⊥',
  angle: '∠',
  measuredangle: '∡',
  triangle: '△',
  square: '□',
  Box: '□',
  blacksquare: '■',
  lozenge: '◊',
  checkmark: '✓',
  degree: '°',
  prime: '′',
  backprime: '‵',
  dagger: '†',
  ddagger: '‡',
  S: '§',
  P: '¶',
  copyright: '©',
  pounds: '£',
  yen: '¥',
  euro: '€',
  clubsuit: '♣',
  diamondsuit: '♢',
  heartsuit: '♡',
  spadesuit: '♠',
  flat: '♭',
  natural: '♮',
  sharp: '♯',
  complement: '∁',
  Finv: 'Ⅎ',
  mho: '℧',
  eth: 'ð',
  star: '⋆',
};

/** The italic capital Greek letters (`\varGamma`). */
const GREEK_ITALIC_CAPITALS: Readonly<Record<string, string>> = {
  varGamma: 'Γ',
  varDelta: 'Δ',
  varTheta: 'Θ',
  varLambda: 'Λ',
  varXi: 'Ξ',
  varPi: 'Π',
  varSigma: 'Σ',
  varUpsilon: 'Υ',
  varPhi: 'Φ',
  varPsi: 'Ψ',
  varOmega: 'Ω',
};

/** Binary operators, relations, arrows, and punctuation, written as operators. */
const OPERATORS: Readonly<Record<string, string>> = {
  pm: '±',
  mp: '∓',
  times: '×',
  div: '÷',
  cdot: '⋅',
  cdotp: '⋅',
  centerdot: '⋅',
  circ: '∘',
  ast: '∗',
  bullet: '∙',
  oplus: '⊕',
  ominus: '⊖',
  otimes: '⊗',
  oslash: '⊘',
  odot: '⊙',
  cup: '∪',
  cap: '∩',
  sqcup: '⊔',
  sqcap: '⊓',
  uplus: '⊎',
  setminus: '∖',
  smallsetminus: '∖',
  wedge: '∧',
  land: '∧',
  vee: '∨',
  lor: '∨',
  neg: '¬',
  lnot: '¬',
  diamond: '⋄',
  bigtriangleup: '△',
  bigtriangledown: '▽',
  triangleleft: '◃',
  triangleright: '▹',
  wr: '≀',
  amalg: '⨿',
  dotplus: '∔',
  ltimes: '⋉',
  rtimes: '⋊',
  le: '≤',
  leq: '≤',
  leqslant: '⩽',
  ge: '≥',
  geq: '≥',
  geqslant: '⩾',
  ne: '≠',
  neq: '≠',
  ll: '≪',
  gg: '≫',
  lll: '⋘',
  ggg: '⋙',
  approx: '≈',
  approxeq: '≊',
  equiv: '≡',
  sim: '∼',
  simeq: '≃',
  cong: '≅',
  asymp: '≍',
  propto: '∝',
  doteq: '≐',
  triangleq: '≜',
  coloneqq: '≔',
  coloneq: '≔',
  eqqcolon: '≕',
  prec: '≺',
  succ: '≻',
  preceq: '⪯',
  succeq: '⪰',
  lesssim: '≲',
  gtrsim: '≳',
  in: '∈',
  notin: '∉',
  ni: '∋',
  owns: '∋',
  subset: '⊂',
  subseteq: '⊆',
  subsetneq: '⊊',
  supset: '⊃',
  supseteq: '⊇',
  supsetneq: '⊋',
  sqsubseteq: '⊑',
  sqsupseteq: '⊒',
  forall: '∀',
  exists: '∃',
  nexists: '∄',
  mid: '∣',
  nmid: '∤',
  parallel: '∥',
  nparallel: '∦',
  perp: '⊥',
  vdash: '⊢',
  dashv: '⊣',
  models: '⊨',
  vDash: '⊨',
  therefore: '∴',
  because: '∵',
  nleq: '≰',
  ngeq: '≱',
  nless: '≮',
  ngtr: '≯',
  nsim: '≁',
  ncong: '≇',
  nsubseteq: '⊈',
  nsupseteq: '⊉',
  to: '→',
  gets: '←',
  rightarrow: '→',
  leftarrow: '←',
  Rightarrow: '⇒',
  Leftarrow: '⇐',
  leftrightarrow: '↔',
  Leftrightarrow: '⇔',
  iff: '⟺',
  implies: '⟹',
  impliedby: '⟸',
  mapsto: '↦',
  longmapsto: '⟼',
  longrightarrow: '⟶',
  longleftarrow: '⟵',
  Longrightarrow: '⟹',
  Longleftarrow: '⟸',
  longleftrightarrow: '⟷',
  Longleftrightarrow: '⟺',
  hookrightarrow: '↪',
  hookleftarrow: '↩',
  rightharpoonup: '⇀',
  leftharpoonup: '↼',
  rightleftharpoons: '⇌',
  leftrightharpoons: '⇋',
  uparrow: '↑',
  downarrow: '↓',
  updownarrow: '↕',
  Uparrow: '⇑',
  Downarrow: '⇓',
  Updownarrow: '⇕',
  nearrow: '↗',
  searrow: '↘',
  nwarrow: '↖',
  swarrow: '↙',
  rightsquigarrow: '⇝',
  leadsto: '⇝',
  circlearrowleft: '↺',
  circlearrowright: '↻',
  ldots: '…',
  dots: '…',
  dotsc: '…',
  dotso: '…',
  cdots: '⋯',
  dotsb: '⋯',
  dotsm: '⋯',
  dotsi: '⋯',
  vdots: '⋮',
  ddots: '⋱',
  colon: ':',
  ldotp: '.',
  lbrace: '{',
  rbrace: '}',
  lbrack: '[',
  rbrack: ']',
  langle: '⟨',
  rangle: '⟩',
  lfloor: '⌊',
  rfloor: '⌋',
  lceil: '⌈',
  rceil: '⌉',
  lvert: '|',
  rvert: '|',
  vert: '|',
  lVert: '‖',
  rVert: '‖',
  Vert: '‖',
  backslash: '\\',
  ulcorner: '⌜',
  urcorner: '⌝',
  llcorner: '⌞',
  lrcorner: '⌟',
};

/** The negated forms `\not` makes of a relation, where Unicode has one. */
const NEGATED: Readonly<Record<string, string>> = {
  '=': '≠',
  '<': '≮',
  '>': '≯',
  '≤': '≰',
  '≥': '≱',
  '∈': '∉',
  '∋': '∌',
  '≡': '≢',
  '∼': '≁',
  '≃': '≄',
  '≈': '≉',
  '≅': '≇',
  '⊂': '⊄',
  '⊃': '⊅',
  '⊆': '⊈',
  '⊇': '⊉',
  '∣': '∤',
  '∥': '∦',
  '∃': '∄',
  '≺': '⊀',
  '≻': '⊁',
};

/** Big operators whose limits go under and over in display math. */
const BIG_OPERATORS: Readonly<Record<string, string>> = {
  sum: '∑',
  prod: '∏',
  coprod: '∐',
  bigcup: '⋃',
  bigcap: '⋂',
  bigsqcup: '⨆',
  bigvee: '⋁',
  bigwedge: '⋀',
  bigoplus: '⨁',
  bigotimes: '⨂',
  bigodot: '⨀',
  biguplus: '⨄',
};

/** Integrals, whose limits stay at the side unless `\limits` says otherwise. */
const INTEGRALS: Readonly<Record<string, string>> = {
  int: '∫',
  iint: '∬',
  iiint: '∭',
  oint: '∮',
  oiint: '∯',
  oiiint: '∰',
  intop: '∫',
  smallint: '∫',
};

/** Named functions that take their limits under them in display math. */
const LIMIT_FUNCTIONS: Readonly<Record<string, string>> = {
  lim: 'lim',
  limsup: 'lim\u2009sup',
  liminf: 'lim\u2009inf',
  max: 'max',
  min: 'min',
  sup: 'sup',
  inf: 'inf',
  det: 'det',
  gcd: 'gcd',
  Pr: 'Pr',
  argmax: 'arg\u2009max',
  argmin: 'arg\u2009min',
  injlim: 'inj\u2009lim',
  projlim: 'proj\u2009lim',
};

/** Named functions whose scripts stay at the side. */
const FUNCTIONS: ReadonlySet<string> = new Set([
  'sin',
  'cos',
  'tan',
  'cot',
  'sec',
  'csc',
  'arcsin',
  'arccos',
  'arctan',
  'arccot',
  'sinh',
  'cosh',
  'tanh',
  'coth',
  'sech',
  'csch',
  'log',
  'ln',
  'lg',
  'exp',
  'deg',
  'dim',
  'ker',
  'hom',
  'arg',
  'sgn',
  'tr',
  'Tr',
  'rank',
  'span',
  'diag',
  'Var',
  'Cov',
  'erf',
]);

/** Spaces, as widths in ems. */
const SPACES: Readonly<Record<string, number>> = {
  ',': 0.1667,
  thinspace: 0.1667,
  ':': 0.2222,
  '>': 0.2222,
  medspace: 0.2222,
  ';': 0.2778,
  thickspace: 0.2778,
  '!': -0.1667,
  negthinspace: -0.1667,
  negmedspace: -0.2222,
  negthickspace: -0.2778,
  enspace: 0.5,
  quad: 1,
  qquad: 2,
};

/** An accent: the mark, whether it stretches over its base, and whether it goes under. */
interface Accent {
  mark: string;
  stretchy: boolean;
  under?: boolean;
  /** The mark's size, where the font's own is too large over a letter. */
  size?: string;
}

/** The accents, by command. */
const ACCENTS: Readonly<Record<string, Accent>> = {
  hat: { mark: 'ˆ', stretchy: false },
  widehat: { mark: 'ˆ', stretchy: true },
  check: { mark: 'ˇ', stretchy: false },
  widecheck: { mark: 'ˇ', stretchy: true },
  tilde: { mark: '˜', stretchy: false },
  widetilde: { mark: '˜', stretchy: true },
  bar: { mark: 'ˉ', stretchy: false },
  overline: { mark: '‾', stretchy: true },
  underline: { mark: '_', stretchy: true, under: true },
  vec: { mark: '→', stretchy: false, size: '0.7em' },
  overrightarrow: { mark: '→', stretchy: true },
  overleftarrow: { mark: '←', stretchy: true },
  overleftrightarrow: { mark: '↔', stretchy: true },
  underrightarrow: { mark: '→', stretchy: true, under: true },
  underleftarrow: { mark: '←', stretchy: true, under: true },
  dot: { mark: '˙', stretchy: false },
  ddot: { mark: '¨', stretchy: false },
  dddot: { mark: '⃛', stretchy: false },
  breve: { mark: '˘', stretchy: false },
  acute: { mark: 'ˊ', stretchy: false },
  grave: { mark: 'ˋ', stretchy: false },
  mathring: { mark: '˚', stretchy: false },
};

/** The font commands and the font each sets. */
const FONTS: Readonly<Record<string, Variant>> = {
  mathrm: 'normal',
  mathup: 'normal',
  mathnormal: 'italic',
  mathit: 'italic',
  mathbf: 'bold',
  mathbfit: 'bold-italic',
  boldsymbol: 'bold-italic',
  bm: 'bold-italic',
  mathbb: 'double-struck',
  Bbb: 'double-struck',
  mathcal: 'script',
  mathscr: 'script',
  mathfrak: 'fraktur',
  frak: 'fraktur',
  mathsf: 'sans-serif',
  mathsfit: 'sans-serif-italic',
  mathtt: 'monospace',
};

/** The old font switches (`{\bf x}`), which set a font for the rest of their group. */
const FONT_SWITCHES: Readonly<Record<string, Variant>> = {
  rm: 'normal',
  bf: 'bold',
  it: 'italic',
  sf: 'sans-serif',
  tt: 'monospace',
  cal: 'script',
};

/** Commands that set text, and the font each sets it in. */
const TEXTS: Readonly<Record<string, Variant | null>> = {
  text: null,
  textrm: null,
  textnormal: null,
  textup: null,
  mbox: null,
  hbox: null,
  textbf: 'bold',
  textit: 'italic',
  textsf: 'sans-serif',
  texttt: 'monospace',
};

/** Characters that may stand after `\left`, `\right`, `\middle`, or a `\big` size, as the operator each is. */
const DELIMITER_CHARACTERS: Readonly<Record<string, string>> = {
  '(': '(',
  ')': ')',
  '[': '[',
  ']': ']',
  '|': '|',
  '/': '/',
  '<': '⟨',
  '>': '⟩',
  '.': '',
};

/** Commands that may stand after `\left` and the like, beyond the brackets of {@link OPERATORS}. */
const DELIMITER_COMMANDS: Readonly<Record<string, string>> = {
  '{': '{',
  '}': '}',
  '|': '‖',
  lbrace: '{',
  rbrace: '}',
  lbrack: '[',
  rbrack: ']',
  langle: '⟨',
  rangle: '⟩',
  lfloor: '⌊',
  rfloor: '⌋',
  lceil: '⌈',
  rceil: '⌉',
  vert: '|',
  lvert: '|',
  rvert: '|',
  Vert: '‖',
  lVert: '‖',
  rVert: '‖',
  backslash: '\\',
  uparrow: '↑',
  downarrow: '↓',
  updownarrow: '↕',
  Uparrow: '⇑',
  Downarrow: '⇓',
  Updownarrow: '⇕',
  ulcorner: '⌜',
  urcorner: '⌝',
  llcorner: '⌞',
  lrcorner: '⌟',
};

/** The `\big` sizes, as the height each delimiter is set at. */
const BIG_SIZES: Readonly<Record<string, string>> = {
  big: '1.2em',
  bigl: '1.2em',
  bigr: '1.2em',
  bigm: '1.2em',
  Big: '1.623em',
  Bigl: '1.623em',
  Bigr: '1.623em',
  Bigm: '1.623em',
  bigg: '2.047em',
  biggl: '2.047em',
  biggr: '2.047em',
  biggm: '2.047em',
  Bigg: '2.470em',
  Biggl: '2.470em',
  Biggr: '2.470em',
  Biggm: '2.470em',
};

/** Characters that are written as an operator but do not stretch where TeX's would not. */
const UNSTRETCHED = new Set(['(', ')', '[', ']', '{', '}', '|', '‖', '/', '\\', '⟨', '⟩', '⌊', '⌋', '⌈', '⌉']);

/** Characters typed as themselves that are written as a different operator. */
const CHARACTER_OPERATORS: Readonly<Record<string, string>> = {
  '-': '−',
  '*': '∗',
};

/**
 * The colors `\color` may name, each drawn from the site's palette by a class of `math.css`, so a
 * formula's red or blue reads on the dark page as the site's own do. Any other name is ignored,
 * and the formula keeps the prose color.
 */
const COLORS: Readonly<Record<string, string>> = {
  red: 'math-red',
  crimson: 'math-red',
  tomato: 'math-red',
  salmon: 'math-red',
  coral: 'math-red',
  darkred: 'math-red',
  maroon: 'math-red',
  pink: 'math-red',
  green: 'math-green',
  darkgreen: 'math-green',
  lightgreen: 'math-green',
  olive: 'math-green',
  blue: 'math-blue',
  darkblue: 'math-blue',
  navy: 'math-blue',
  royalblue: 'math-blue',
  skyblue: 'math-blue',
  lightblue: 'math-blue',
  cyan: 'math-blue',
  teal: 'math-blue',
  turquoise: 'math-blue',
  orange: 'math-amber',
  darkorange: 'math-amber',
  yellow: 'math-amber',
  gold: 'math-amber',
  brown: 'math-amber',
  purple: 'math-purple',
  violet: 'math-purple',
  magenta: 'math-purple',
  indigo: 'math-purple',
  lime: 'math-lime',
  gray: 'math-gray',
  grey: 'math-gray',
  silver: 'math-gray',
  lightgray: 'math-gray',
  white: 'math-white',
};

/** What an environment's columns and cells are. */
interface EnvironmentShape {
  /** The delimiters around it. */
  open: string;
  close: string;
  /** Whether its cells are set in display style. */
  display: boolean;
  /** How its columns align: alternating right and left (`aligned`), or one alignment for all. */
  align: 'pairs' | 'left' | 'center' | 'right';
  /** Whether it is set a size smaller. */
  small?: boolean;
}

/** The environments, by name. */
const ENVIRONMENTS: Readonly<Record<string, EnvironmentShape>> = {
  matrix: { open: '', close: '', display: false, align: 'center' },
  'matrix*': { open: '', close: '', display: false, align: 'center' },
  pmatrix: { open: '(', close: ')', display: false, align: 'center' },
  'pmatrix*': { open: '(', close: ')', display: false, align: 'center' },
  bmatrix: { open: '[', close: ']', display: false, align: 'center' },
  'bmatrix*': { open: '[', close: ']', display: false, align: 'center' },
  Bmatrix: { open: '{', close: '}', display: false, align: 'center' },
  vmatrix: { open: '|', close: '|', display: false, align: 'center' },
  Vmatrix: { open: '‖', close: '‖', display: false, align: 'center' },
  smallmatrix: { open: '', close: '', display: false, align: 'center', small: true },
  cases: { open: '{', close: '', display: false, align: 'left' },
  dcases: { open: '{', close: '', display: true, align: 'left' },
  rcases: { open: '', close: '}', display: false, align: 'left' },
  aligned: { open: '', close: '', display: true, align: 'pairs' },
  align: { open: '', close: '', display: true, align: 'pairs' },
  'align*': { open: '', close: '', display: true, align: 'pairs' },
  alignat: { open: '', close: '', display: true, align: 'pairs' },
  'alignat*': { open: '', close: '', display: true, align: 'pairs' },
  alignedat: { open: '', close: '', display: true, align: 'pairs' },
  split: { open: '', close: '', display: true, align: 'pairs' },
  eqnarray: { open: '', close: '', display: true, align: 'pairs' },
  'eqnarray*': { open: '', close: '', display: true, align: 'pairs' },
  gathered: { open: '', close: '', display: true, align: 'center' },
  gather: { open: '', close: '', display: true, align: 'center' },
  'gather*': { open: '', close: '', display: true, align: 'center' },
  equation: { open: '', close: '', display: true, align: 'center' },
  'equation*': { open: '', close: '', display: true, align: 'center' },
  multline: { open: '', close: '', display: true, align: 'center' },
  'multline*': { open: '', close: '', display: true, align: 'center' },
  array: { open: '', close: '', display: false, align: 'center' },
  darray: { open: '', close: '', display: true, align: 'center' },
  subarray: { open: '', close: '', display: false, align: 'center', small: true },
};

/** Where an atom's scripts go: to its side, under and over it in display style, or under and over always. */
type Limits = 'side' | 'display' | 'always';

/** One piece of a row, before its scripts are attached. */
interface Atom {
  node: MathNode;
  limits: Limits;
  /** Whether it is a named function, followed by an invisible function application. */
  fn: boolean;
}

/** One row of an environment: its cells, and the rules above and below it. */
interface TableRow {
  cells: MathNode[][];
  lineAbove: boolean;
  lineBelow: boolean;
}

/** What ended a list: the end of the source, or the token that stopped it. */
type Stop = 'end' | '}' | ']' | '&' | '\\\\' | 'end-env' | 'right';

/** A run of letters, read from where the reader is (`lastIndex`) and nowhere else. */
const UPRIGHT_WORD = /[A-Za-z]+/y;

/** A source that cannot be typeset as a whole. */
class TexError extends Error {}

/**
 * Builds a layout element.
 *
 * @param tag The element.
 * @param children Its children.
 * @param attrs Its attributes.
 * @returns The node.
 */
function element(tag: string, children: readonly MathNode[], attrs?: Record<string, string>): MathNode {
  return attrs === undefined ? { tag, children } : { tag, children, attrs };
}

/**
 * Builds a token element.
 *
 * @param tag The element.
 * @param text Its text.
 * @param attrs Its attributes.
 * @returns The node.
 */
function token(tag: 'mi' | 'mn' | 'mo' | 'mtext', text: string, attrs?: Record<string, string>): MathNode {
  return attrs === undefined ? { tag, text } : { tag, text, attrs };
}

/**
 * Makes one node of a list: the node itself when there is one, else a row of them.
 *
 * @param nodes The nodes.
 * @returns One node.
 */
function row(nodes: readonly MathNode[]): MathNode {
  return nodes.length === 1 && nodes[0] !== undefined ? nodes[0] : element('mrow', nodes);
}

/** The negative spaces a class of `math.css` sets, by width in ems. */
const NEGATIVE_SPACES: readonly (readonly [number, string])[] = [
  [-0.1667, 'math-neg-thin'],
  [-0.2222, 'math-neg-med'],
  [-0.2778, 'math-neg-thick'],
  [-0.3333, 'math-neg-third'],
  [-0.5, 'math-neg-half'],
  [-1, 'math-neg-quad'],
];

/**
 * Builds a space.
 *
 * Browsers ignore an `mspace` of negative width, so a negative space is an empty one whose class
 * pulls its neighbors together by a margin, at the nearest width `math.css` has.
 *
 * @param ems Its width in ems; a negative one pulls its neighbors together.
 * @returns The node.
 */
function space(ems: number): MathNode {
  if (ems >= 0) {
    return element('mspace', [], { width: `${Number(ems.toFixed(4))}em` });
  }
  const nearest = NEGATIVE_SPACES.reduce((best, one) => (Math.abs(one[0] - ems) < Math.abs(best[0] - ems) ? one : best));
  return element('mspace', [], { class: nearest[1] });
}

/**
 * Builds an operator that does not stretch where TeX's would not.
 *
 * @param text The operator.
 * @returns The node.
 */
function operator(text: string): MathNode {
  if (text === '|' || text === '‖') {
    // A bar is an ordinary character to TeX; MathML would space one in mid-row as a relation.
    return token('mo', text, { stretchy: 'false', lspace: '0', rspace: '0' });
  }
  return UNSTRETCHED.has(text) ? token('mo', text, { stretchy: 'false' }) : token('mo', text);
}

/**
 * Builds a delimiter that stretches over what it encloses.
 *
 * @param text The delimiter, or nothing for `.`.
 * @returns The node, or `null` for nothing.
 */
function fence(text: string): MathNode | null {
  return text === '' ? null : token('mo', text, { fence: 'true', stretchy: 'true', symmetric: 'true' });
}

/**
 * Encloses a node in delimiters.
 *
 * @param open The delimiter before it, or nothing.
 * @param inner The node.
 * @param close The delimiter after it, or nothing.
 * @returns The enclosed node.
 */
function fenced(open: string, inner: MathNode, close: string): MathNode {
  if (open === '' && close === '') {
    return inner;
  }
  const before = fence(open);
  const after = fence(close);
  return element('mrow', [...(before === null ? [] : [before]), inner, ...(after === null ? [] : [after])]);
}

/**
 * Reads a TeX length (`2em`, `-3mu`, `10pt`) as ems.
 *
 * @param text The length.
 * @returns Its width in ems, within -10 and 20, or `null` for text that is not a length.
 */
function ems(text: string): number | null {
  const match = /^\s*(-?\d*\.?\d+)\s*(em|ex|pt|px|mu|cm|mm|in|pc|bp)\s*$/.exec(text);
  if (match === null) {
    return null;
  }
  const scale: Readonly<Record<string, number>> = {
    em: 1,
    ex: 0.43,
    pt: 0.1,
    bp: 0.1,
    px: 0.0625,
    mu: 1 / 18,
    cm: 2.845,
    mm: 0.2845,
    in: 7.227,
    pc: 1.2,
  };
  const value = Number(match[1]) * (scale[match[2] ?? 'em'] ?? 1);
  return Math.min(20, Math.max(-10, value));
}

/**
 * Reads a color `\color` may name, as the attributes that set it.
 *
 * @param name The name, or `#` and three or six hex digits; an `xcolor` mix (`red!50`) keeps its first color.
 * @param background Whether the color is a background (`\colorbox`), which a named color sets as one quiet highlight.
 * @returns The attributes, or `null` for a color that is not allowed (black among them, which the dark page would hide).
 */
function color(name: string, background = false): Record<string, string> | null {
  const trimmed = name.trim();
  if (/^#(?:[0-9a-fA-F]{3}|[0-9a-fA-F]{6})$/.test(trimmed)) {
    return background ? { mathbackground: trimmed } : { mathcolor: trimmed };
  }
  const named = COLORS[trimmed.split('!')[0]?.toLowerCase() ?? ''];
  if (named === undefined) {
    return null;
  }
  return { class: background ? 'math-highlight' : named };
}

/** The recursive-descent reader of one formula. */
class TexParser {
  /** The source. */
  private readonly source: string;
  /** Where the reader is in the source. */
  private position = 0;
  /** How deeply the reader is nested now. */
  private depth = 0;
  /** Whether what is being read is set in display style. */
  private display: boolean;
  /** The font letters and digits are set in now, if any. */
  private variant: Variant | null = null;
  /** The equation's tag (`\tag{1}`), if it has one. */
  tag: string | null = null;

  /**
   * Starts a reader.
   *
   * @param source The formula.
   * @param display Whether it is display math.
   */
  constructor(source: string, display: boolean) {
    this.source = source;
    this.display = display;
  }

  /**
   * Reads the whole formula.
   *
   * @returns Its nodes: rows of `&` and `\\` with no environment around them become an aligned table.
   */
  parseFormula(): MathNode[] {
    const rows = this.parseRows('end', false);
    const first = rows[0];
    if (rows.length === 1 && first?.cells.length === 1 && !first.lineAbove && !first.lineBelow) {
      return first.cells[0] ?? [];
    }
    const pairs = rows.some((one) => one.cells.length > 1);
    // An `&` with no environment around it is an alignment, its right cells starting as TeX's do.
    const aligned = rows.map((one) => ({ ...one, cells: one.cells.map((cell, column) => (pairs && column % 2 === 1 ? [token('mi', ''), ...cell] : cell)) }));
    return [this.table(aligned, { open: '', close: '', display: true, align: pairs ? 'pairs' : 'center' }, [])];
  }

  /**
   * Runs a reading one level deeper, refusing to go past {@link MAX_DEPTH}.
   *
   * @param read The reading.
   * @returns What it read.
   */
  private nested<T>(read: () => T): T {
    this.depth += 1;
    if (this.depth > MAX_DEPTH) {
      throw new TexError(`The formula nests more than ${MAX_DEPTH} levels deep.`);
    }
    const result = read();
    this.depth -= 1;
    return result;
  }

  /**
   * Reads with display style and font set for the reading's length.
   *
   * @param display The style.
   * @param variant The font.
   * @param read The reading.
   * @returns What it read.
   */
  private styled<T>(display: boolean, variant: Variant | null, read: () => T): T {
    const before = { display: this.display, variant: this.variant };
    this.display = display;
    this.variant = variant;
    const result = read();
    this.display = before.display;
    this.variant = before.variant;
    return result;
  }

  /** @returns The character at the reader, a whole code point, or `''` at the end. */
  private peek(): string {
    const code = this.source.codePointAt(this.position);
    return code === undefined ? '' : String.fromCodePoint(code);
  }

  /** @returns The character at the reader, which the reader moves past. */
  private next(): string {
    const character = this.peek();
    this.position += character.length;
    return character;
  }

  /** Moves the reader past white space, which math ignores. */
  private skipSpace(): void {
    while (this.position < this.source.length && /\s/.test(this.source.charAt(this.position))) {
      this.position += 1;
    }
  }

  /**
   * Reads the name of the command at the reader, without moving it.
   *
   * @returns The name (letters, or one other character), and how long the command is with its backslash.
   */
  private peekCommand(): { name: string; length: number } | null {
    if (this.source.charAt(this.position) !== '\\') {
      return null;
    }
    let end = this.position + 1;
    while (end < this.source.length && /[A-Za-z]/.test(this.source.charAt(end))) {
      end += 1;
    }
    if (end > this.position + 1) {
      return { name: this.source.slice(this.position + 1, end), length: end - this.position };
    }
    const code = this.source.codePointAt(this.position + 1);
    if (code === undefined) {
      throw new TexError('The formula ends in a lone backslash.');
    }
    const name = String.fromCodePoint(code);
    return { name, length: 1 + name.length };
  }

  /**
   * Moves the reader past a command of one of the given names, if one is at the reader.
   *
   * @param names The names.
   * @returns The name moved past, or `null`.
   */
  private takeCommand(...names: string[]): string | null {
    const command = this.peekCommand();
    if (command === null || !names.includes(command.name)) {
      return null;
    }
    this.position += command.length;
    return command.name;
  }

  /** @returns What stops a list at the reader, or `null` where the list goes on. */
  private stopAt(bracket: boolean): Stop | null {
    const character = this.peek();
    if (character === '') {
      return 'end';
    }
    if (character === '}' || character === '&') {
      return character;
    }
    if (character === ']' && bracket) {
      return ']';
    }
    if (character === '\\') {
      const command = this.peekCommand();
      if (command?.name === '\\' || command?.name === 'cr' || command?.name === 'newline') {
        return '\\\\';
      }
      if (command?.name === 'end') {
        return 'end-env';
      }
      if (command?.name === 'right') {
        return 'right';
      }
    }
    return null;
  }

  /**
   * Reads a list of atoms with their scripts, up to whatever stops it.
   *
   * @param bracket Whether a `]` stops it, as in an optional argument.
   * @returns The list's nodes; what stopped it is left at the reader.
   */
  private parseList(bracket = false): MathNode[] {
    return this.nested(() => {
      const nodes: MathNode[] = [];
      let numerator: { nodes: MathNode[]; kind: string } | null = null;
      for (;;) {
        this.skipSpace();
        if (this.stopAt(bracket) !== null) {
          break;
        }
        const infix = this.takeCommand('over', 'choose', 'atop', 'brace', 'brack');
        if (infix !== null) {
          numerator = { nodes: nodes.splice(0), kind: infix };
          continue;
        }
        const switched = this.parseSwitch(bracket);
        if (switched !== null) {
          nodes.push(switched);
          break;
        }
        const scripted = this.parseScripted();
        if (scripted !== null) {
          const last = nodes.at(-1);
          if (scripted.fn && last !== undefined && last.tag !== 'mo' && last.tag !== 'mspace') {
            // TeX sets a thin space between an ordinary atom and a named function (`n \log n`).
            nodes.push(space(0.1667));
          }
          nodes.push(...scripted.nodes);
        }
      }
      if (numerator === null) {
        return nodes;
      }
      const fraction = element('mfrac', [row(numerator.nodes), row(nodes)], numerator.kind === 'over' ? undefined : { linethickness: '0' });
      const delimiters: Readonly<Record<string, readonly [string, string]>> = {
        choose: ['(', ')'],
        brace: ['{', '}'],
        brack: ['[', ']'],
      };
      const around = delimiters[numerator.kind];
      return [around === undefined ? fraction : fenced(around[0], fraction, around[1])];
    });
  }

  /**
   * Reads a switch that sets a style, a font, or a color for the rest of its group.
   *
   * @param bracket Whether a `]` stops the group.
   * @returns The rest of the group, set as the switch says, or `null` where no switch is at the reader.
   */
  private parseSwitch(bracket: boolean): MathNode | null {
    const styles: Readonly<Record<string, readonly [boolean, string | null]>> = {
      displaystyle: [true, null],
      textstyle: [false, null],
      scriptstyle: [false, '1'],
      scriptscriptstyle: [false, '2'],
    };
    const name = this.takeCommand('displaystyle', 'textstyle', 'scriptstyle', 'scriptscriptstyle', 'color', ...Object.keys(FONT_SWITCHES));
    if (name === null) {
      return null;
    }
    const style = styles[name];
    if (style !== undefined) {
      const [display, level] = style;
      const rest = this.styled(display, this.variant, () => this.parseList(bracket));
      return element('mstyle', rest, level === null ? { displaystyle: String(display) } : { displaystyle: 'false', scriptlevel: level });
    }
    if (name === 'color') {
      const chosen = color(this.readText('\\color'));
      const rest = this.parseList(bracket);
      return chosen === null ? row(rest) : element('mstyle', rest, chosen);
    }
    const variant = FONT_SWITCHES[name] ?? null;
    return row(this.styled(this.display, variant, () => this.parseList(bracket)));
  }

  /**
   * Reads one atom with its scripts and primes.
   *
   * @returns The atom's nodes (a named function brings its function application) and whether it is a named function, or `null` for a command that sets nothing.
   */
  private parseScripted(): { nodes: MathNode[]; fn: boolean } | null {
    this.skipSpace();
    const opensWithScript = this.peek() === '^' || this.peek() === '_';
    const atom: Atom | null = opensWithScript ? { node: element('mrow', []), limits: 'side', fn: false } : this.parseAtom();
    if (atom === null) {
      return null;
    }
    let sub: MathNode | null = null;
    let sup: MathNode | null = null;
    let primes = '';
    for (;;) {
      this.skipSpace();
      const character = this.peek();
      if (character === '^' || character === '_') {
        this.next();
        // A script is set in text style, whatever the style of its base.
        const script = this.styled(false, this.variant, () => this.parseArgument(character));
        if (character === '^') {
          if (sup !== null) {
            throw new TexError('A double superscript: group them, as x^{ab}.');
          }
          sup = script;
        } else {
          if (sub !== null) {
            throw new TexError('A double subscript: group them, as x_{ab}.');
          }
          sub = script;
        }
        continue;
      }
      if (character === "'") {
        this.next();
        primes += '′';
        continue;
      }
      const modifier = this.takeCommand('limits', 'nolimits');
      if (modifier !== null) {
        atom.limits = modifier === 'limits' ? 'always' : 'side';
        continue;
      }
      break;
    }
    if (primes !== '') {
      // A math font's prime is drawn raised already, so it follows its base on the baseline, under any script.
      const mark = token('mo', primes.replace('′′′′', '⁗').replace('′′′', '‴').replace('′′', '″'), { lspace: '0', rspace: '0' });
      atom.node = element('mrow', [atom.node, mark]);
    }
    const nodes = [this.attach(atom, sub, sup)];
    if (atom.fn) {
      nodes.push(token('mo', '\u2061'));
      if (this.ordinaryFollows()) {
        nodes.push(space(0.1667));
      }
    }
    return { nodes, fn: atom.fn };
  }

  /**
   * Says whether an ordinary atom follows, which TeX sets a thin space from a named function (`\sin x`, not `\sin(x)`).
   *
   * @returns `true` before a letter, a digit, a group, or a command that is not a delimiter, a space, or an operator.
   */
  private ordinaryFollows(): boolean {
    this.skipSpace();
    const character = this.peek();
    if (/^[\p{L}\p{Decimal_Number}{]$/u.test(character)) {
      return true;
    }
    const command = character === '\\' && this.stopAt(false) === null ? this.peekCommand() : null;
    if (command === null) {
      return false;
    }
    const name = command.name;
    return !(name === 'left' || name in BIG_SIZES || name in DELIMITER_COMMANDS || name in SPACES || name in OPERATORS);
  }

  /**
   * Attaches scripts to an atom, under and over it or to its side as its limits say.
   *
   * @param atom The atom.
   * @param sub Its subscript.
   * @param sup Its superscript.
   * @returns The scripted node.
   */
  private attach(atom: Atom, sub: MathNode | null, sup: MathNode | null): MathNode {
    if (sub === null && sup === null) {
      return atom.node;
    }
    const under = atom.limits === 'always' || (atom.limits === 'display' && this.display);
    if (sub !== null && sup !== null) {
      return element(under ? 'munderover' : 'msubsup', [atom.node, sub, sup]);
    }
    if (sub !== null) {
      return element(under ? 'munder' : 'msub', [atom.node, sub]);
    }
    return element(under ? 'mover' : 'msup', [atom.node, sup ?? element('mrow', [])]);
  }

  /**
   * Reads one argument: a group, one character, or one command.
   *
   * @param name What takes the argument, for the message when it is missing.
   * @returns The argument's node.
   */
  private parseArgument(name: string): MathNode {
    this.skipSpace();
    const stop = this.stopAt(false);
    if (stop !== null || this.peek() === '^' || this.peek() === '_') {
      throw new TexError(`${name} is missing its argument.`);
    }
    if (this.peek() === '{') {
      return row(this.parseGroup());
    }
    if (/^[0-9]$/.test(this.peek())) {
      return token('mn', inVariantOrSelf(this.next(), this.variant));
    }
    return this.nested(() => {
      const atom = this.parseAtom();
      return atom === null ? element('mrow', []) : atom.node;
    });
  }

  /**
   * Reads a group in braces, the reader at its `{`.
   *
   * @returns The group's nodes.
   */
  private parseGroup(): MathNode[] {
    this.next();
    const nodes = this.parseList();
    if (this.peek() !== '}') {
      throw new TexError(this.peek() === '' ? 'A { is never closed.' : `A ${this.describeStop()} stands inside a group, where it cannot.`);
    }
    this.next();
    return nodes;
  }

  /** @returns The stop at the reader, as the person wrote it. */
  private describeStop(): string {
    const stop = this.stopAt(true);
    return stop === 'end-env' ? '\\end' : stop === 'right' ? '\\right' : (stop ?? this.peek());
  }

  /**
   * Reads an optional argument in brackets, if one is at the reader.
   *
   * @returns Its nodes, or `null` where there is none.
   */
  private parseOptional(): MathNode[] | null {
    this.skipSpace();
    if (this.peek() !== '[') {
      return null;
    }
    this.next();
    const nodes = this.parseList(true);
    if (this.peek() !== ']') {
      throw new TexError('A [ is never closed.');
    }
    this.next();
    return nodes;
  }

  /**
   * Reads the text of a braced argument as it stands, with TeX's escapes, its braces dropped.
   *
   * @param name What takes the argument, for the message when it is missing.
   * @returns The text, white space collapsed.
   */
  private readText(name: string): string {
    this.skipSpace();
    if (this.peek() === '') {
      throw new TexError(`${name} is missing its argument.`);
    }
    if (this.peek() !== '{') {
      return this.peek() === '\\' ? (this.takeAnyCommand() ?? '') : this.next();
    }
    this.next();
    let depth = 1;
    let text = '';
    while (this.position < this.source.length) {
      const character = this.next();
      if (character === '{') {
        depth += 1;
      } else if (character === '}') {
        depth -= 1;
        if (depth === 0) {
          return text.replace(/\s+/g, ' ');
        }
      } else if (character === '\\') {
        this.position -= 1;
        const command = this.peekCommand();
        this.position += command?.length ?? 1;
        const escapes: Readonly<Record<string, string>> = {
          $: '$',
          '%': '%',
          '&': '&',
          '#': '#',
          _: '_',
          '{': '{',
          '}': '}',
          ' ': ' ',
          '\\': ' ',
          ',': '\u2009',
          quad: '\u2003',
          qquad: '\u2003\u2003',
          ldots: '…',
          dots: '…',
          textbackslash: '\\',
        };
        text += escapes[command?.name ?? ''] ?? '';
      } else if (character === '~') {
        text += '\u00a0';
      } else {
        text += character;
      }
    }
    throw new TexError(`The argument of ${name} is never closed.`);
  }

  /** @returns The name of the command at the reader, which the reader moves past. */
  private takeAnyCommand(): string | null {
    const command = this.peekCommand();
    if (command === null) {
      return null;
    }
    this.position += command.length;
    return command.name;
  }

  /**
   * Reads the raw text of a braced argument, its inner braces kept, as an `array`'s columns are written.
   *
   * @param name What takes the argument.
   * @returns The text.
   */
  private readRaw(name: string): string {
    this.skipSpace();
    if (this.peek() !== '{') {
      throw new TexError(`${name} is missing its argument.`);
    }
    const start = this.position + 1;
    let depth = 0;
    while (this.position < this.source.length) {
      const character = this.next();
      if (character === '\\') {
        this.next();
      } else if (character === '{') {
        depth += 1;
      } else if (character === '}') {
        depth -= 1;
        if (depth === 0) {
          return this.source.slice(start, this.position - 1);
        }
      }
    }
    throw new TexError(`The argument of ${name} is never closed.`);
  }

  /**
   * Reads one atom: a character, a group, or a command and its arguments.
   *
   * @returns The atom, or `null` for a command that sets nothing.
   */
  private parseAtom(): Atom | null {
    const character = this.peek();
    if (character === '{') {
      return { node: row(this.parseGroup()), limits: 'side', fn: false };
    }
    if (character === '\\') {
      return this.nested(() => this.parseCommand());
    }
    if (/^[0-9.]$/.test(character) && /[0-9]/.test(this.source.charAt(this.position + (character === '.' ? 1 : 0)))) {
      return { node: this.parseNumber(), limits: 'side', fn: false };
    }
    if (this.variant === 'normal' && /^[A-Za-z]$/.test(character)) {
      // Upright letters together are one word (`\mathrm{softmax}`), kerned and read as one.
      UPRIGHT_WORD.lastIndex = this.position;
      const word = UPRIGHT_WORD.exec(this.source)?.[0] ?? character;
      this.position += word.length;
      return { node: token('mi', word, { mathvariant: 'normal' }), limits: 'side', fn: false };
    }
    this.next();
    return { node: this.characterNode(character), limits: 'side', fn: false };
  }

  /**
   * Reads a number, its digits and one decimal point.
   *
   * @returns The number.
   */
  private parseNumber(): MathNode {
    const start = this.position;
    let point = false;
    while (this.position < this.source.length) {
      const character = this.source.charAt(this.position);
      if (character === '.' && !point && /[0-9]/.test(this.source.charAt(this.position + 1))) {
        point = true;
      } else if (!/[0-9]/.test(character)) {
        break;
      }
      this.position += 1;
    }
    const digits = this.source.slice(start, this.position);
    const variant = this.variant;
    return token('mn', digits.replace(/[0-9]/g, (digit) => inVariantOrSelf(digit, variant)));
  }

  /**
   * Writes one typed character as the token it is.
   *
   * @param character The character.
   * @returns A letter's identifier, a digit's number, or an operator.
   */
  private characterNode(character: string): MathNode {
    if (/^\p{L}$/u.test(character)) {
      return this.letter(character);
    }
    if (/^\p{Decimal_Number}$/u.test(character)) {
      return token('mn', inVariantOrSelf(character, this.variant));
    }
    if (character === '~') {
      return token('mtext', '\u00a0');
    }
    return operator(CHARACTER_OPERATORS[character] ?? character);
  }

  /**
   * Writes a letter as an identifier in the font set now.
   *
   * @param letter The letter.
   * @param upright Whether it is upright where no font is set, as a capital Greek letter is.
   * @returns The identifier.
   */
  private letter(letter: string, upright = false): MathNode {
    const variant = this.variant;
    if (variant === null) {
      return upright ? token('mi', letter, { mathvariant: 'normal' }) : token('mi', letter);
    }
    if (variant === 'normal') {
      return token('mi', letter, { mathvariant: 'normal' });
    }
    if (variant === 'italic' && !upright) {
      return token('mi', letter);
    }
    const set = inVariant(letter, variant);
    return token('mi', set, { mathvariant: 'normal' });
  }

  /**
   * Reads a command and its arguments, the reader at its backslash.
   *
   * @returns The atom it makes, or `null` for one that sets nothing.
   */
  private parseCommand(): Atom | null {
    const name = this.takeAnyCommand() ?? '';
    const plain = (node: MathNode): Atom => ({ node, limits: 'side', fn: false });

    const lower = GREEK_LOWER[name];
    if (lower !== undefined) {
      return plain(this.letter(lower));
    }
    const capital = GREEK_ITALIC_CAPITALS[name];
    if (capital !== undefined) {
      return plain(this.styled(this.display, this.variant ?? 'italic', () => this.letter(capital)));
    }
    const upright = UPRIGHT[name];
    if (upright !== undefined) {
      return plain(this.letter(upright, true));
    }
    const operatorText = OPERATORS[name];
    if (operatorText !== undefined) {
      return plain(operator(operatorText));
    }
    const big = BIG_OPERATORS[name];
    if (big !== undefined) {
      return { node: token('mo', big, { largeop: String(this.display), movablelimits: 'false' }), limits: 'display', fn: false };
    }
    const integral = INTEGRALS[name];
    if (integral !== undefined) {
      return { node: token('mo', integral, { largeop: String(this.display) }), limits: 'side', fn: false };
    }
    const limit = LIMIT_FUNCTIONS[name];
    if (limit !== undefined) {
      return { node: token('mi', limit, limit.length === 1 ? { mathvariant: 'normal' } : undefined), limits: 'display', fn: true };
    }
    if (FUNCTIONS.has(name)) {
      return { node: token('mi', name), limits: 'side', fn: true };
    }
    const width = SPACES[name];
    if (width !== undefined) {
      return plain(space(width));
    }
    const accent = ACCENTS[name];
    if (accent !== undefined) {
      const base = this.parseArgument(`\\${name}`);
      const stretchy = String(accent.stretchy);
      const mark = token('mo', accent.mark, accent.size === undefined ? { stretchy } : { stretchy, mathsize: accent.size });
      return plain(accent.under === true ? element('munder', [base, mark], { accentunder: 'true' }) : element('mover', [base, mark], { accent: 'true' }));
    }
    const font = FONTS[name];
    if (font !== undefined) {
      return plain(this.styled(this.display, font, () => this.parseArgument(`\\${name}`)));
    }
    if (name in TEXTS) {
      return plain(this.textNode(this.readText(`\\${name}`), TEXTS[name] ?? null));
    }
    const size = BIG_SIZES[name];
    if (size !== undefined) {
      const delimiter = this.readDelimiter(`\\${name}`);
      const attrs: Record<string, string> = { stretchy: 'true', symmetric: 'true', minsize: size, maxsize: size };
      if (name.endsWith('l')) {
        attrs.form = 'prefix';
      } else if (name.endsWith('r')) {
        attrs.form = 'postfix';
      } else if (name.endsWith('m')) {
        attrs.lspace = '0.2778em';
        attrs.rspace = '0.2778em';
      }
      return plain(delimiter === '' ? element('mrow', []) : token('mo', delimiter, attrs));
    }
    return this.parseStructure(name);
  }

  /**
   * Reads the commands that build structure: fractions, roots, delimiters, environments, and the like.
   *
   * @param name The command's name.
   * @returns The atom it makes, or `null` for one that sets nothing.
   */
  private parseStructure(name: string): Atom | null {
    const plain = (node: MathNode): Atom => ({ node, limits: 'side', fn: false });
    const command = `\\${name}`;
    switch (name) {
      case 'frac':
      case 'dfrac':
      case 'tfrac':
      case 'cfrac':
      case 'binom':
      case 'dbinom':
      case 'tbinom': {
        const display = name.startsWith('d') || name === 'cfrac' ? true : name.startsWith('t') ? false : this.display;
        const [numerator, denominator] = this.styled(display && name !== 'frac' && name !== 'binom', this.variant, () => [
          this.parseArgument(command),
          this.parseArgument(command),
        ]);
        const binomial = name.endsWith('binom');
        const fraction = element('mfrac', [numerator, denominator], binomial ? { linethickness: '0' } : undefined);
        const set = binomial ? fenced('(', fraction, ')') : fraction;
        const chosen = name === 'frac' || name === 'binom' ? null : display;
        return plain(chosen === null ? set : element('mstyle', [set], { displaystyle: String(chosen) }));
      }
      case 'sqrt': {
        const index = this.parseOptional();
        const radicand = this.parseArgument(command);
        return plain(index === null ? element('msqrt', [radicand]) : element('mroot', [radicand, row(index)]));
      }
      case 'left': {
        const open = this.readDelimiter(command);
        const inner = this.parseList();
        if (this.takeCommand('right') === null) {
          throw new TexError(this.peek() === '' ? '\\left is never closed by a \\right.' : `A ${this.describeStop()} stands inside \\left and \\right.`);
        }
        const close = this.readDelimiter('\\right');
        const before = fence(open);
        const after = fence(close);
        return plain(element('mrow', [...(before === null ? [] : [before]), ...inner, ...(after === null ? [] : [after])]));
      }
      case 'middle': {
        const delimiter = this.readDelimiter(command);
        return plain(delimiter === '' ? element('mrow', []) : token('mo', delimiter, { stretchy: 'true', lspace: '0.1667em', rspace: '0.1667em' }));
      }
      case 'begin':
        return plain(this.parseEnvironment());
      case 'operatorname':
      case 'operatornamewithlimits': {
        const starred = this.takeStar() || name === 'operatornamewithlimits';
        const text = this.readText(command);
        return { node: token('mi', text, text.length === 1 ? { mathvariant: 'normal' } : undefined), limits: starred ? 'display' : 'side', fn: true };
      }
      case 'mathop':
        return { node: this.parseArgument(command), limits: 'display', fn: false };
      case 'mathbin':
      case 'mathrel': {
        const argument = this.parseArgument(command);
        const spacing = name === 'mathrel' ? '0.2778em' : '0.2222em';
        return plain(argument.text === undefined ? argument : token('mo', argument.text, { lspace: spacing, rspace: spacing }));
      }
      case 'mathord':
      case 'mathopen':
      case 'mathclose':
      case 'mathpunct':
      case 'mathinner':
        return plain(this.parseArgument(command));
      case 'not':
        return plain(this.negate());
      case 'neq':
        return plain(token('mo', '≠'));
      case 'stackrel':
      case 'overset': {
        const over = this.parseArgument(command);
        return plain(element('mover', [this.parseArgument(command), over]));
      }
      case 'underset': {
        const under = this.parseArgument(command);
        return plain(element('munder', [this.parseArgument(command), under]));
      }
      case 'xrightarrow':
      case 'xleftarrow':
      case 'xRightarrow':
      case 'xLeftarrow':
      case 'xleftrightarrow':
      case 'xmapsto': {
        const arrows: Readonly<Record<string, string>> = {
          xrightarrow: '⟶',
          xleftarrow: '⟵',
          xRightarrow: '⟹',
          xLeftarrow: '⟸',
          xleftrightarrow: '⟷',
          xmapsto: '⟼',
        };
        const below = this.parseOptional();
        const above = this.parseArgument(command);
        // A long arrow, so that a browser that cannot stretch one sideways still draws it at length.
        const arrow = token('mo', arrows[name] ?? '⟶', { stretchy: 'true' });
        const padded = (node: MathNode): MathNode => element('mrow', [space(0.3), node, space(0.3)]);
        return plain(below === null ? element('mover', [arrow, padded(above)]) : element('munderover', [arrow, padded(row(below)), padded(above)]));
      }
      case 'overbrace':
      case 'underbrace': {
        const base = this.parseArgument(command);
        const over = name === 'overbrace';
        const brace = token('mo', over ? '⏞' : '⏟', { stretchy: 'true' });
        return { node: element(over ? 'mover' : 'munder', [base, brace]), limits: 'always', fn: false };
      }
      case 'boxed':
      case 'fbox':
        return plain(element('mrow', [name === 'fbox' ? this.textNode(this.readText(command), null) : this.parseArgument(command)], { class: 'math-boxed' }));
      case 'cancel':
      case 'bcancel':
      case 'xcancel':
      case 'sout':
        return plain(element('mrow', [this.parseArgument(command)], { class: name === 'sout' ? 'math-xcancel' : `math-${name}` }));
      case 'phantom':
        return plain(element('mphantom', [this.parseArgument(command)]));
      case 'hphantom':
        return plain(element('mpadded', [element('mphantom', [this.parseArgument(command)])], { height: '0', depth: '0' }));
      case 'vphantom':
        return plain(element('mpadded', [element('mphantom', [this.parseArgument(command)])], { width: '0' }));
      case 'textcolor':
      case 'colorbox': {
        const chosen = color(this.readText(command), name === 'colorbox');
        const content = name === 'colorbox' ? this.textNode(this.readText(command), null) : this.parseArgument(command);
        return plain(chosen === null ? content : element('mstyle', [content], chosen));
      }
      case 'substack':
        return plain(this.substack());
      case 'pmod':
      case 'pod': {
        const argument = this.parseArgument(command);
        const word = name === 'pmod' ? [token('mi', 'mod'), space(0.3333)] : [];
        return plain(element('mrow', [space(this.display ? 1 : 0.6667), operator('('), ...word, argument, operator(')')]));
      }
      case 'bmod':
        return plain(token('mo', 'mod', { lspace: '0.2222em', rspace: '0.2222em' }));
      case 'mod': {
        const argument = this.parseArgument(command);
        return plain(element('mrow', [space(this.display ? 1 : 0.6667), token('mi', 'mod'), space(0.3333), argument]));
      }
      case 'hspace':
      case 'hskip':
      case 'kern':
      case 'mkern':
      case 'mskip': {
        this.takeStar();
        const length = this.readLength(command);
        return plain(space(length));
      }
      case ' ':
      case 'space':
      case 'nobreakspace':
        return plain(token('mtext', '\u00a0'));
      case 'tag': {
        const starred = this.takeStar();
        const text = this.readText(command);
        this.tag = starred ? text : `(${text})`;
        return null;
      }
      case 'label':
        this.readText(command);
        return null;
      case 'nonumber':
      case 'notag':
      case 'allowbreak':
      case 'nobreak':
      case 'relax':
      case 'displaylimits':
        return null;
      case '$':
      case '%':
      case '&':
      case '#':
      case '_':
        return plain(token('mi', name, { mathvariant: 'normal' }));
      case '{':
      case '}':
        return plain(operator(name));
      default:
        return plain(token('mtext', command, { class: 'math-error' }));
    }
  }

  /**
   * Moves past a `*` after a command, if one is there.
   *
   * @returns Whether there was one.
   */
  private takeStar(): boolean {
    if (this.peek() === '*') {
      this.next();
      return true;
    }
    return false;
  }

  /**
   * Reads a length after a spacing command, braced (`\hspace{1em}`) or not (`\kern2pt`).
   *
   * @param name The command.
   * @returns The length in ems, or nothing for one that cannot be read.
   */
  private readLength(name: string): number {
    this.skipSpace();
    if (this.peek() === '{') {
      return ems(this.readText(name)) ?? 0;
    }
    const match = /^-?\d*\.?\d+\s*(em|ex|pt|px|mu|cm|mm|in|pc|bp)/.exec(this.source.slice(this.position, this.position + 24));
    if (match === null) {
      return 0;
    }
    this.position += match[0].length;
    return ems(match[0]) ?? 0;
  }

  /**
   * Writes text, white space kept, in a font.
   *
   * @param text The text.
   * @param variant The font, or `null` for upright text.
   * @returns The text node.
   */
  private textNode(text: string, variant: Variant | null): MathNode {
    const set = variant === null ? text : text.replace(/./gsu, (character) => inVariant(character, variant));
    return token('mtext', set.replaceAll(' ', '\u00a0'));
  }

  /**
   * Reads the delimiter after `\left`, `\right`, `\middle`, or a `\big` size.
   *
   * @param name The command, for the message when there is none.
   * @returns The delimiter, or `''` for `.`.
   */
  private readDelimiter(name: string): string {
    this.skipSpace();
    const character = this.peek();
    const typed = DELIMITER_CHARACTERS[character];
    if (typed !== undefined) {
      this.next();
      return typed;
    }
    const command = this.peekCommand();
    const named = command === null ? undefined : (DELIMITER_COMMANDS[command.name] ?? OPERATORS[command.name]);
    if (command === null || named === undefined) {
      throw new TexError(`${name} needs a delimiter after it, such as ( or \\{.`);
    }
    this.position += command.length;
    return named;
  }

  /**
   * Reads what `\not` crosses out.
   *
   * @returns The negated relation, or the next atom struck through where Unicode has no negation of it.
   */
  private negate(): MathNode {
    this.skipSpace();
    const atom = this.parseAtom();
    if (atom === null) {
      throw new TexError('\\not is missing what it negates.');
    }
    const text = atom.node.text;
    if (text === undefined) {
      return atom.node;
    }
    const negated = NEGATED[text];
    return token('mo', negated ?? `${text}\u0338`);
  }

  /**
   * Reads `\substack`'s lines.
   *
   * @returns The lines, stacked.
   */
  private substack(): MathNode {
    this.skipSpace();
    if (this.peek() !== '{') {
      throw new TexError('\\substack is missing its argument.');
    }
    this.next();
    const rows = this.parseRows('brace', false);
    return this.table(rows, { open: '', close: '', display: false, align: 'center', small: true }, []);
  }

  /**
   * Reads an environment, the reader past its `\begin`.
   *
   * @returns The environment's table.
   */
  private parseEnvironment(): MathNode {
    const name = this.readText('\\begin').trim();
    const shape = ENVIRONMENTS[name] ?? ENVIRONMENTS.matrix;
    if (shape === undefined) {
      throw new TexError(`\\begin{${name}} is not an environment.`);
    }
    let columns: string[] = [];
    if (name === 'array' || name === 'darray' || name === 'subarray') {
      columns = columnSpec(this.readRaw(`\\begin{${name}}`));
    } else if (name.startsWith('alignat') || name === 'alignedat') {
      this.readText(`\\begin{${name}}`);
    }
    const rows = this.styled(shape.display, this.variant, () => this.parseRows('env', shape.align === 'pairs'));
    const closing = this.readText('\\end').trim();
    if (closing !== name) {
      throw new TexError(`\\begin{${name}} is ended by \\end{${closing}}.`);
    }
    return this.table(rows, shape, columns);
  }

  /**
   * Reads rows of cells separated by `&` and `\\`.
   *
   * @param until What ends the rows: the end of the source, a `}`, or an `\end`, past which the reader is left (before `\end`'s name).
   * @param pairs Whether a cell after an `&` starts as TeX's alignment does, its relation spaced as between two things.
   * @returns The rows.
   */
  private parseRows(until: 'end' | 'brace' | 'env', pairs: boolean): TableRow[] {
    return this.nested(() => {
      const rows: TableRow[] = [];
      let current: TableRow = { cells: [], lineAbove: false, lineBelow: false };
      for (;;) {
        if (current.cells.length === 0) {
          this.skipSpace();
          while (this.takeCommand('hline', 'hdashline') !== null) {
            current.lineAbove = true;
            this.skipSpace();
          }
        }
        const cell = this.parseList();
        const column = current.cells.length;
        current.cells.push(pairs && column % 2 === 1 ? [token('mi', ''), ...cell] : cell);
        const stop = this.stopAt(false);
        if (stop === '&') {
          this.next();
          continue;
        }
        if (stop === '\\\\') {
          this.takeAnyCommand();
          this.skipLineSpacing();
          rows.push(current);
          current = { cells: [], lineAbove: false, lineBelow: false };
          continue;
        }
        const ended =
          (until === 'end' && stop === 'end') ||
          (until === 'brace' && stop === '}') ||
          (until === 'env' && stop === 'end-env');
        if (!ended) {
          throw new TexError(this.unexpected(stop, until));
        }
        if (stop === '}') {
          this.next();
        } else if (stop === 'end-env') {
          this.takeAnyCommand();
        }
        break;
      }
      const empty = current.cells.length === 1 && (current.cells[0]?.length ?? 0) === 0;
      if (!empty || rows.length === 0) {
        rows.push(current);
      } else if (current.lineAbove) {
        const last = rows.at(-1);
        if (last !== undefined) {
          last.lineBelow = true;
        }
      }
      return rows;
    });
  }

  /**
   * Says what is wrong where rows stopped at the wrong place.
   *
   * @param stop What stopped them.
   * @param until What should have.
   * @returns The message.
   */
  private unexpected(stop: Stop | null, until: 'end' | 'brace' | 'env'): string {
    if (stop === 'end') {
      return until === 'env' ? 'An environment is never ended with \\end.' : 'A { is never closed.';
    }
    if (stop === '}') {
      return 'A } closes nothing.';
    }
    if (stop === 'right') {
      return '\\right has no \\left before it.';
    }
    if (stop === 'end-env') {
      return '\\end has no \\begin before it.';
    }
    return 'The formula stops where it cannot.';
  }

  /** Moves past the spacing a row break may carry (`\\[2pt]`). */
  private skipLineSpacing(): void {
    const rest = /^\s*\[[^\]]{0,24}\]/.exec(this.source.slice(this.position, this.position + 40));
    if (rest !== null) {
      this.position += rest[0].length;
    }
  }

  /**
   * Builds an environment's table.
   *
   * @param rows Its rows.
   * @param shape What its delimiters, style, and alignment are.
   * @param columns An `array`'s columns: `l`, `c`, or `r`, with `|` for a rule between them.
   * @returns The table, within its delimiters.
   */
  private table(rows: readonly TableRow[], shape: EnvironmentShape, columns: readonly string[]): MathNode {
    const aligns = columns.filter((column) => column !== '|');
    const ruled = new Set<number>();
    let ruledBefore = false;
    let index = -1;
    for (const column of columns) {
      if (column === '|') {
        if (index < 0) {
          ruledBefore = true;
        } else {
          ruled.add(index);
        }
      } else {
        index += 1;
      }
    }
    const fixed: Readonly<Record<string, string>> = { left: 'math-left', center: 'math-center', right: 'math-right' };
    const named: Readonly<Record<string, string>> = { l: 'math-left', c: 'math-center', r: 'math-right' };
    const built = rows.map((one) =>
      element(
        'mtr',
        one.cells.map((cell, column) => {
          const classes: string[] = [];
          if (shape.align === 'pairs') {
            classes.push(column % 2 === 0 ? 'math-align-r' : 'math-align-l');
            if (column % 2 === 1 && column < one.cells.length - 1) {
              classes.push('math-gap');
            }
          } else {
            classes.push(named[aligns[column] ?? ''] ?? fixed[shape.align] ?? 'math-center');
          }
          if (ruled.has(column)) {
            classes.push('math-line-r');
          }
          if (column === 0 && ruledBefore) {
            classes.push('math-line-l');
          }
          if (one.lineAbove) {
            classes.push('math-line-t');
          }
          if (one.lineBelow) {
            classes.push('math-line-b');
          }
          if (shape.small === true) {
            classes.push('math-compact');
          }
          const content = row(cell);
          const styled = shape.display ? element('mstyle', [content], { displaystyle: 'true' }) : content;
          return element('mtd', [styled], { class: classes.join(' ') });
        }),
      ),
    );
    const table = element('mtable', built, shape.small === true ? { scriptlevel: '1' } : undefined);
    return fenced(shape.open, table, shape.close);
  }
}

/**
 * Sets a digit in a font, where one is set.
 *
 * @param digit The digit.
 * @param variant The font, or `null`.
 * @returns The digit as it is set.
 */
function inVariantOrSelf(digit: string, variant: Variant | null): string {
  return variant === null ? digit : inVariant(digit, variant);
}

/**
 * Reads an `array`'s column specification.
 *
 * @param spec The specification (`cc|c`, `l@{}r`, `p{3cm}`).
 * @returns Each column's alignment (`l`, `c`, `r`) and each rule (`|`), in order; a paragraph column reads as `l`.
 */
function columnSpec(spec: string): string[] {
  const columns: string[] = [];
  let index = 0;
  while (index < spec.length) {
    const character = spec.charAt(index);
    if (character === 'l' || character === 'c' || character === 'r' || character === '|') {
      columns.push(character);
    } else if (character === 'p' || character === 'm' || character === 'b') {
      columns.push('l');
    }
    if (character === '@' || character === 'p' || character === 'm' || character === 'b' || character === '!') {
      const open = spec.indexOf('{', index);
      if (open === index + 1) {
        let depth = 0;
        let end = open;
        for (; end < spec.length; end += 1) {
          if (spec.charAt(end) === '{') {
            depth += 1;
          } else if (spec.charAt(end) === '}') {
            depth -= 1;
            if (depth === 0) {
              break;
            }
          }
        }
        index = end;
      }
    }
    index += 1;
  }
  return columns;
}

/**
 * Converts TeX to a MathML tree.
 *
 * @param tex The formula, without its `$` delimiters.
 * @param display Whether it is display math, set as a block in display style.
 * @returns The tree, whose root is a `math` element carrying the source as its `alttext`, or why the formula could not be read.
 */
export function texToMathml(tex: string, display: boolean): MathResult {
  if (tex.length > MAX_TEX_LENGTH) {
    return { ok: false, error: `The formula is longer than ${MAX_TEX_LENGTH} characters.` };
  }
  try {
    const parser = new TexParser(tex, display);
    const nodes = parser.parseFormula();
    const content: MathNode[] = [row(nodes)];
    if (parser.tag !== null) {
      content.push(space(2), token('mtext', parser.tag));
    }
    const attrs: Record<string, string> = { alttext: tex.trim() };
    if (display) {
      attrs.display = 'block';
    }
    return { ok: true, node: element('math', content, attrs) };
  } catch (failure) {
    if (failure instanceof TexError) {
      return { ok: false, error: failure.message };
    }
    throw failure;
  }
}
