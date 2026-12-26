/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * The AI video maker page (`/ai-video-maker/`), where ads about making short videos land: what the
 * visitor gets and the one action that gets it, above the fold, then the seven examples, the
 * styles, the style library (`StyleExplorer.tsx`), the steps, the uses, who powers it, the
 * questions, and the action again.
 *
 * The page holds one idea and one style for its two prompt boxes (`Composer.tsx`). A chip in the
 * hero, a look under the styles, or a card's "Make one like this" changes them, then brings the
 * hero's box into view and gives it the focus, and a polite live region says what changed. A link
 * to `#create`, which the navigation's "Start creating" is, does the same. On a phone a small bar
 * offers the box again once it has scrolled away, and steps aside while the closing box is in view.
 *
 * It is prerendered and hydrated like every page (`site/entry-server.tsx`, `main.tsx`), inside the
 * frame every page beside the landing page shares (`site/SiteShell.tsx`), so it renders from its
 * data alone and reads the browser only once its markup is matched.
 * @module
 */
import { useEffect, useRef, useState } from 'react';
import { ArrowRight, Check, Clapperboard, MessagesSquare, PenLine, Sparkles } from 'lucide-react';
import { brand, catalog } from '../lib/catalog';
import { creditCount } from '../lib/format';
import { replaceHash, useHash } from '../lib/hash';
import { PROOF } from '../landing/proof';
import { artSrcSet } from '../landing/media';
import { FREE_START } from '../site/content/free';
import type { SiteData } from '../site/data';
import { CREATE_HASH, siteLinks } from '../site/links';
import { SiteShell } from '../site/SiteShell';
import { Composer } from './Composer';
import {
  CUSTOM_LOOKS,
  EXAMPLES,
  findStyle,
  HERO_EXAMPLE,
  IDEAS,
  QUESTIONS,
  STEPS,
  STYLES,
  USES,
  type CustomLook,
} from './page';
import { ExampleCard, HeroPhone } from './Reel';
import { StyleExplorer } from './StyleExplorer';

/** The id of the hero's prompt box, which every "Start creating" link points at. */
const HERO_FORM = CREATE_HASH.slice(1);

/** The marks of the models the agent runs on, under `public/logos/`, each named as its maker writes it. */
const POWERED_BY: readonly { file: string; name: string }[] = [
  { file: 'claude', name: 'Claude' },
  { file: 'gemini', name: 'Gemini' },
  { file: 'chatgpt', name: 'ChatGPT' },
];

/** What the agent does with an idea, beside the hero's phone. */
const BADGES = ['Writes it', 'Voices it', 'Animates it'] as const;

/** An icon for each step of how it works, in order. */
const STEP_ICONS = [PenLine, Clapperboard, MessagesSquare] as const;

/**
 * Brings the hero's box into view and gives its field the focus, the caret after its text.
 *
 * @param element The hero's field, or `null` before it is mounted.
 * @param scroll Whether to scroll to it; a followed link already has.
 */
function focusField(element: HTMLTextAreaElement | null, scroll: boolean): void {
  if (element === null) {
    return;
  }
  if (scroll) {
    const reduce = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
    document.getElementById(HERO_FORM)?.scrollIntoView({ behavior: reduce ? 'auto' : 'smooth', block: 'center' });
  }
  element.focus({ preventScroll: true });
  const end = element.value.length;
  element.setSelectionRange(end, end);
}

/** Props of {@link VideoLanding}. */
interface VideoLandingProps {
  /** The page's data: the directory the footer lists and the build's year. */
  site: SiteData;
}

/**
 * Renders the AI video maker page.
 *
 * @param props The component's props.
 * @returns The page.
 */
export function VideoLanding({ site }: VideoLandingProps) {
  const links = siteLinks({ landing: false, promptBox: true, slugs: new Set(site.directory.map((link) => link.slug)) });
  const [idea, setIdea] = useState('');
  const [styleId, setStyleId] = useState('');
  const [status, setStatus] = useState('');
  const field = useRef<HTMLTextAreaElement>(null);
  const hash = useHash();

  useEffect(() => {
    if (hash === CREATE_HASH) {
      focusField(field.current, false);
      replaceHash('');
    }
  }, [hash]);

  const pickIdea = (text: string): void => {
    setIdea(text);
    setStatus(`Idea filled in: ${text}`);
    // The field takes the new text on the next render, so the caret is placed after it then.
    requestAnimationFrame(() => {
      focusField(field.current, true);
    });
  };

  const pickStyle = (id: string): void => {
    setStyleId(id);
    const style = findStyle(id);
    setStatus(style === undefined ? '' : `Style set to ${style.name}. Type your idea.`);
    requestAnimationFrame(() => {
      focusField(field.current, true);
    });
  };

  const pickLook = (look: CustomLook): void => {
    setStyleId('');
    pickIdea(look.prompt);
  };

  return (
    <SiteShell site={site} links={links}>
      <div className="vl" data-video-landing="">
        <section className="vl-hero" aria-labelledby="vl-title">
          <div className="vl-glow" aria-hidden="true" />
          <div className="shell vl-hero-grid">
            <div className="vl-hero-copy">
              <p className="eyebrow">
                <Sparkles className="size-3.5 text-lime" aria-hidden="true" />
                AI video maker
              </p>
              <h1 id="vl-title" className="display vl-h1">
                Type an idea. <span className="vl-h1-accent">Get a finished video.</span>
              </h1>
              <p className="lede vl-sub">
                {brand} writes the script, adds a voice, and animates every scene. You get a short vertical video, ready
                to post.
              </p>
              <div className="vl-hero-form">
                <Composer
                  id={HERO_FORM}
                  idea={idea}
                  styleId={styleId}
                  onIdea={setIdea}
                  onStyle={setStyleId}
                  fieldRef={field}
                  action="Make my video"
                />
                <div className="mt-3 min-w-0">
                  <p id="vl-ideas" className="text-sm text-muted">
                    Try one:
                  </p>
                  <ul aria-labelledby="vl-ideas" className="vl-chips">
                    {IDEAS.map((text) => (
                      <li key={text} className="flex-none">
                        <button
                          type="button"
                          className="chip"
                          onClick={() => {
                            pickIdea(text);
                          }}
                        >
                          {text}
                        </button>
                      </li>
                    ))}
                  </ul>
                </div>
                <p className="mt-3 text-sm text-faint">
                  Start with {creditCount(catalog.signup_credits)} free credits, no card needed. {FREE_START}
                </p>
                <p className="sr-only" aria-live="polite">
                  {status}
                </p>
              </div>
            </div>
            <div className="vl-hero-media">
              <div className="relative">
                <HeroPhone example={HERO_EXAMPLE} />
                <ul className="vl-badges" aria-label={`What ${brand} does`}>
                  {BADGES.map((badge) => (
                    <li key={badge} className="vl-badge">
                      <Check className="size-3.5" aria-hidden="true" />
                      {badge}
                    </li>
                  ))}
                </ul>
              </div>
            </div>
          </div>
        </section>

        <section className="vl-section" id="examples" aria-labelledby="vl-examples-title">
          <div className="shell">
            <div className="vl-heading">
              <p className="eyebrow">
                <span className="size-2 bg-fg" aria-hidden="true" />
                Made with {brand}
              </p>
              <h2 id="vl-examples-title" className="display vl-h2">
                Seven videos. Seven styles.
              </h2>
              <p className="lede vl-lede">
                Each one started as one line of text. Tap to watch with sound.
              </p>
            </div>
          </div>
          <ul className="vl-reel" aria-label="Example videos">
            {EXAMPLES.map((example) => (
              <ExampleCard key={example.file} example={example} onMake={pickStyle} />
            ))}
          </ul>
        </section>

        <section className="vl-section" aria-labelledby="vl-styles-title">
          <div className="shell vl-styles">
            <div>
              <p className="eyebrow">
                <span className="size-2 bg-fg" aria-hidden="true" />
                Your look
              </p>
              <h2 id="vl-styles-title" className="display vl-h2">
                Any style you can describe.
              </h2>
              <p className="lede vl-lede">
                The seven styles are just a start. Tell {brand} the look you want in your own words, and it makes the
                video that way.
              </p>
              <ul className="vl-style-list" aria-label="The seven starting styles">
                {STYLES.map((style) => (
                  <li key={style.id}>
                    <span className="font-semibold text-fg">{style.name}</span>
                    <span className="text-muted">: {style.look}</span>
                  </li>
                ))}
              </ul>
            </div>
            <div>
              <p id="vl-looks" className="text-sm font-semibold text-fg">
                Or describe your own:
              </p>
              <ul aria-labelledby="vl-looks" className="vl-looks">
                {CUSTOM_LOOKS.map((look) => (
                  <li key={look.label}>
                    <button
                      type="button"
                      className="vl-look"
                      onClick={() => {
                        pickLook(look);
                      }}
                    >
                      <img
                        src={`/media/landing/${look.image}.webp`}
                        srcSet={artSrcSet(look.image)}
                        sizes="(min-width: 1024px) 12rem, 31vw"
                        alt=""
                        width={1200}
                        height={1500}
                        loading="lazy"
                        decoding="async"
                        className="vl-look-image"
                      />
                      <span className="vl-look-text">
                        <span className="vl-look-label">{look.label}</span>
                        <span className="vl-look-prompt">“{look.prompt}”</span>
                      </span>
                    </button>
                  </li>
                ))}
              </ul>
            </div>
          </div>
        </section>

        <StyleExplorer />

        <section className="vl-section" aria-labelledby="vl-steps-title">
          <div className="shell">
            <div className="vl-heading">
              <p className="eyebrow">
                <span className="size-2 bg-fg" aria-hidden="true" />
                How it works
              </p>
              <h2 id="vl-steps-title" className="display vl-h2">
                Three steps. No{'\u00a0'}editing skills.
              </h2>
            </div>
            <ol className="vl-steps">
              {STEPS.map((step, index) => {
                const Icon = STEP_ICONS[index] ?? Sparkles;
                return (
                  <li key={step.title} className="vl-step">
                    <span className="vl-step-mark" aria-hidden="true">
                      <Icon className="size-5" />
                    </span>
                    <span className="numeral">0{index + 1}</span>
                    <h3 className="mt-2 text-lg font-semibold text-fg">{step.title}</h3>
                    <p className="mt-1.5 text-muted">{step.body}</p>
                  </li>
                );
              })}
            </ol>
          </div>
        </section>

        <section className="vl-section" aria-labelledby="vl-uses-title">
          <div className="shell">
            <div className="vl-heading">
              <p className="eyebrow">
                <span className="size-2 bg-fg" aria-hidden="true" />
                Ideas
              </p>
              <h2 id="vl-uses-title" className="display vl-h2">
                What you can make.
              </h2>
            </div>
            <ul className="vl-uses">
              {USES.map((use) => (
                <li key={use.title} className="vl-use">
                  <h3 className="font-semibold text-fg">{use.title}</h3>
                  <p className="mt-1 text-sm text-muted">{use.body}</p>
                </li>
              ))}
            </ul>
          </div>
        </section>

        {PROOF.length === 0 ? null : (
          <section className="vl-proof" aria-label={`${brand} in numbers`}>
            <div className="shell">
              <dl className="vl-proof-grid">
                {PROOF.map((figure) => (
                  <div key={figure.label} className="vl-proof-figure">
                    <dt className="mt-1.5 text-sm text-muted">{figure.label}</dt>
                    <dd className="vl-proof-value">{figure.value}</dd>
                  </div>
                ))}
              </dl>
            </div>
          </section>
        )}

        <section className="vl-powered" aria-labelledby="vl-powered-title">
          <div className="shell vl-powered-row">
            <h2 id="vl-powered-title" className="eyebrow">
              Powered by
            </h2>
            <ul className="vl-logos">
              {POWERED_BY.map((mark) => (
                <li key={mark.file} className="vl-logo">
                  <img src={`/logos/${mark.file}.svg`} alt="" width={24} height={24} loading="lazy" decoding="async" className="size-6" />
                  <span>{mark.name}</span>
                </li>
              ))}
            </ul>
          </div>
        </section>

        <section className="vl-section" aria-labelledby="vl-faq-title">
          <div className="shell vl-faq-grid">
            <div className="vl-heading">
              <p className="eyebrow">
                <span className="size-2 bg-fg" aria-hidden="true" />
                Questions
              </p>
              <h2 id="vl-faq-title" className="display vl-h2">
                Good to know.
              </h2>
            </div>
            <div className="vl-faq">
              {QUESTIONS.map((entry) => (
                <details key={entry.question} className="vl-question">
                  <summary>{entry.question}</summary>
                  <p>{entry.answer}</p>
                </details>
              ))}
            </div>
          </div>
        </section>

        <section className="vl-section vl-final" id="make" aria-labelledby="vl-final-title">
          <div className="shell">
            <div className="vl-final-card">
              <div className="vl-glow vl-glow-final" aria-hidden="true" />
              <h2 id="vl-final-title" className="display vl-h2 relative">
                What is your video about?
              </h2>
              <p className="lede vl-lede relative mx-auto">
                Type it in one line. {brand} does the rest, and checks with you along the way.
              </p>
              <div className="relative mx-auto mt-8 max-w-2xl text-left">
                <Composer
                  id="create-again"
                  idea={idea}
                  styleId={styleId}
                  onIdea={setIdea}
                  onStyle={setStyleId}
                  action="Make my video"
                />
              </div>
            </div>
          </div>
        </section>

        <StickyBar />
      </div>
    </SiteShell>
  );
}

/**
 * Renders the bar a phone shows once the hero's box has scrolled away: one button back to it.
 *
 * It watches the hero's box and the closing one, and shows while neither is in view. It is hidden
 * in the server's markup and the first render, so nothing moves while the page loads, and the
 * stylesheet keeps it off wider screens.
 *
 * @returns The bar.
 */
function StickyBar() {
  const [shown, setShown] = useState(false);

  useEffect(() => {
    const targets = [document.getElementById(HERO_FORM), document.getElementById('create-again')].filter(
      (element) => element !== null,
    );
    const visible = new Set<Element>();
    const observer = new IntersectionObserver((entries) => {
      for (const entry of entries) {
        if (entry.isIntersecting) {
          visible.add(entry.target);
        } else {
          visible.delete(entry.target);
        }
      }
      const pastHero = targets[0] !== undefined && targets[0].getBoundingClientRect().bottom < 0;
      setShown(visible.size === 0 && pastHero);
    });
    for (const target of targets) {
      observer.observe(target);
    }
    return () => {
      observer.disconnect();
    };
  }, []);

  return (
    <div className="vl-sticky" data-shown={shown} aria-hidden={!shown}>
      <a href={CREATE_HASH} className="btn btn-primary w-full" tabIndex={shown ? undefined : -1}>
        Make a video from your idea
        <ArrowRight className="size-4" aria-hidden="true" />
      </a>
    </div>
  );
}
