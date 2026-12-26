/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * One post in the dashboard: its video, how it did, the retention curve with the frame at the second
 * the most viewers left, the theory it tests, and every figure its network gave, or did not.
 *
 * Its buttons send requests to the chat (`requests.ts`). Escape goes back to the wall, and the left and
 * right arrows go through the posts in the wall's order, except from a field or the video, whose own
 * keys they are.
 * @module
 */
import { useEffect, useRef, type KeyboardEvent } from 'react';
import { ArrowLeft, ChevronLeft, ChevronRight, ExternalLink, Play } from 'lucide-react';
import type { GrowthMetric, GrowthPost, GrowthTheory } from '../../lib/growth';
import { POST_METRICS } from '../../lib/growth';
import { brand } from '../../lib/catalog';
import { momentText } from '../ads/figures';
import { dropText, METRIC_NAMES, networkName, partText, POST_METRIC_NAMES, postFigure, postName, ratioText, secondText, type PostPicture } from './figures';
import { boostRequest, fixOpeningRequest, moreLikeRequest } from './requests';
import { RetentionCurve } from './RetentionCurve';
import { TheoryRow } from './TheoryRow';
import { useWidth } from './useWidth';

/** Props of {@link PostView}. */
interface PostViewProps {
  /** The post. */
  post: GrowthPost;
  /** Its still and video. */
  picture: PostPicture;
  /** The plan's metric, or `views` without a plan. */
  metric: GrowthMetric;
  /** The theory it tests, if any. */
  theory: GrowthTheory | undefined;
  /** The posts before and after it on the wall. */
  before: string | undefined;
  after: string | undefined;
  /** Goes back to the wall. */
  onBack: () => void;
  /** Shows another post. */
  onShow: (id: string) => void;
  /** Asks Moody for something in the chat. */
  onAsk: (text: string) => void;
}

/**
 * Writes what the post's judging says of it.
 *
 * @param post The post.
 * @param metric The plan's metric.
 * @returns The words.
 */
function judgedText(post: GrowthPost, metric: GrowthMetric): string {
  if (post.status === 'failed') {
    return 'This post did not go out.';
  }
  if (post.status === 'publishing') {
    return 'Still publishing.';
  }
  if (post.ratio !== null) {
    return `its typical post’s ${METRIC_NAMES[metric].toLowerCase()} on ${networkName(post.network)}`;
  }
  return post.judged ? 'Too few judged posts on this network to compare yet.' : 'Too early to judge: it is judged about three days after posting.';
}

/**
 * Renders why there is no curve.
 *
 * @param post The post.
 * @returns The words.
 */
function noCurveText(post: GrowthPost): string {
  return post.read_at === null
    ? 'Its numbers have not been read yet.'
    : `${networkName(post.network)} gives no second-by-second curve.`;
}

/**
 * Renders the post.
 *
 * @param props The component's props.
 * @returns The view.
 */
export function PostView({ post, picture, metric, theory, before, after, onBack, onShow, onAsk }: PostViewProps) {
  const video = useRef<HTMLVideoElement>(null);
  const heading = useRef<HTMLHeadingElement>(null);
  const [curveRef, curveWidth] = useWidth();
  useEffect(() => {
    heading.current?.focus({ preventScroll: true });
    heading.current?.closest('.board-scroll')?.scrollTo({ top: 0 });
  }, [post.id]);
  const name = postName(post);
  const { drop } = post;

  /**
   * Takes the view's own keys.
   *
   * @param event The key.
   */
  function onKeyDown(event: KeyboardEvent): void {
    if (event.key === 'Escape') {
      event.preventDefault();
      onBack();
      return;
    }
    if (event.target instanceof HTMLVideoElement || event.target instanceof HTMLInputElement) {
      return;
    }
    const next = event.key === 'ArrowLeft' ? before : event.key === 'ArrowRight' ? after : undefined;
    if (next !== undefined) {
      event.preventDefault();
      onShow(next);
    }
  }

  /** Plays the video from the second the most viewers left. */
  function playFromDrop(): void {
    const player = video.current;
    if (player === null || drop === null) {
      return;
    }
    player.currentTime = Math.max(0, drop.second - 1);
    // A browser that refuses to start it leaves the video at that second.
    player.play().catch(() => undefined);
  }

  return (
    <article className="post" aria-label={name} onKeyDown={onKeyDown}>
      <div className="post-nav">
        <button type="button" className="btn btn-ghost btn-sm" onClick={onBack}>
          <ArrowLeft className="size-3.5" aria-hidden="true" />
          All posts
        </button>
        <div className="flex gap-1">
          <button
            type="button"
            className="icon-btn"
            aria-label="The post before"
            title="The post before"
            disabled={before === undefined}
            onClick={() => {
              if (before !== undefined) {
                onShow(before);
              }
            }}
          >
            <ChevronLeft aria-hidden="true" />
          </button>
          <button
            type="button"
            className="icon-btn"
            aria-label="The post after"
            title="The post after"
            disabled={after === undefined}
            onClick={() => {
              if (after !== undefined) {
                onShow(after);
              }
            }}
          >
            <ChevronRight aria-hidden="true" />
          </button>
        </div>
      </div>
      <div className="post-media">
        {picture.video === null ? (
          picture.poster === null ? (
            <div className="post-player wall-blank">No picture of this post is in the library.</div>
          ) : (
            <img className="post-player" src={picture.poster} alt={`The picture of ${name}`} />
          )
        ) : (
          <video
            key={post.id}
            ref={video}
            className="post-player"
            src={picture.video}
            poster={picture.poster ?? undefined}
            controls
            playsInline
            preload="metadata"
            aria-label={name}
          />
        )}
      </div>
      <div className="post-about">
        <header>
          <p className="text-xs text-muted">
            {[post.lane, networkName(post.network), momentText(post.posted_at)].filter((part) => part !== '').join(' · ')}
          </p>
          <h3 ref={heading} tabIndex={-1} className="mt-1 text-xl leading-7 font-semibold tracking-tight text-pretty break-words outline-none">
            {name}
          </h3>
          {post.hook === '' || post.hook === name ? null : <p className="mt-1 text-sm text-soft">Opens: “{post.hook}”</p>}
          <p className="mt-3 flex flex-wrap items-baseline gap-x-2 text-sm text-muted">
            {post.ratio === null || post.status !== 'live' ? null : (
              <span className="text-2xl font-semibold tracking-tight text-fg tabular-nums">{ratioText(post.ratio)}</span>
            )}
            <span>{judgedText(post, metric)}</span>
          </p>
          <div className="mt-4 flex flex-wrap gap-2">
            <button
              type="button"
              className="btn btn-primary btn-sm"
              onClick={() => {
                onAsk(fixOpeningRequest(post));
              }}
            >
              Fix this opening
            </button>
            <button
              type="button"
              className="btn btn-ghost btn-sm"
              onClick={() => {
                onAsk(moreLikeRequest(post));
              }}
            >
              Make more like this
            </button>
            <button
              type="button"
              className="btn btn-ghost btn-sm"
              disabled={post.status !== 'live'}
              onClick={() => {
                onAsk(boostRequest(post));
              }}
            >
              Put money behind this
            </button>
            {post.url === null ? null : (
              <a className="btn btn-quiet btn-sm" href={post.url} target="_blank" rel="noreferrer">
                Open on {networkName(post.network)}
                <ExternalLink className="size-3.5" aria-hidden="true" />
              </a>
            )}
          </div>
        </header>

        <section aria-label="Who kept watching">
          <h4 className="board-title">
            Who kept watching
            {post.opening === null ? null : <span className="board-count">{partText(post.opening)} stayed past the opening</span>}
          </h4>
          {post.curve.length === 0 ? (
            <p className="text-sm text-muted">{noCurveText(post)}</p>
          ) : (
            <div className="post-retention">
              <div ref={curveRef} className="min-w-0">
                {curveWidth === 0 ? null : (
                  <RetentionCurve
                    curve={post.curve}
                    seconds={post.seconds}
                    opening={post.opening}
                    drop={post.drop}
                    width={curveWidth}
                    height={curveWidth < 480 ? 200 : 250}
                  />
                )}
              </div>
              {drop === null ? null : (
                <figure className="post-drop">
                  <Frame picture={picture} second={drop.second} />
                  <figcaption>
                    <span className="text-sm text-soft">{dropText(drop)}.</span>
                    <span className="text-xs text-faint">
                      The numbers do not say why. {theory === undefined ? `${brand} looks at this second and says.` : 'Below is the theory it tests.'}
                    </span>
                    {picture.video === null ? null : (
                      <button type="button" className="btn btn-quiet btn-sm" onClick={playFromDrop}>
                        <Play className="size-3.5" aria-hidden="true" />
                        Play from {secondText(Math.max(0, drop.second - 1))}
                      </button>
                    )}
                  </figcaption>
                </figure>
              )}
            </div>
          )}
        </section>

        {theory === undefined ? null : (
          <section aria-label="The theory it tests">
            <h4 className="board-title">The theory it tests</h4>
            <TheoryRow theory={theory} />
          </section>
        )}

        <section aria-label="Figures">
          <h4 className="board-title">
            Figures
            {post.read_at === null ? null : <span className="board-count">read {momentText(post.read_at)}</span>}
          </h4>
          <dl className="post-figures">
            {POST_METRICS.map((one) => {
              const figure = postFigure(post, one);
              return (
                <div key={one} className="figure-tile">
                  <dt className="text-xs text-muted">{POST_METRIC_NAMES[one]}</dt>
                  <dd
                    className={figure.given ? 'mt-1 text-lg leading-6 font-semibold tracking-tight tabular-nums' : 'mt-1 text-xs leading-6 text-faint'}
                  >
                    {figure.text}
                  </dd>
                </div>
              );
            })}
          </dl>
          {post.sources.length === 0 ? null : (
            <ul className="post-sources" aria-label="Where viewers came from">
              {post.sources.map((source) => (
                <li key={source.name}>
                  <span>{source.name}</span>
                  <span className="meter" aria-hidden="true">
                    <div style={{ width: partText(source.share) }} />
                  </span>
                  <span className="tabular-nums">{partText(source.share)}</span>
                </li>
              ))}
            </ul>
          )}
        </section>
        {post.caption === '' ? null : <p className="text-sm break-words whitespace-pre-line text-muted">{post.caption}</p>}
      </div>
    </article>
  );
}

/** Props of {@link Frame}. */
interface FrameProps {
  /** The post's still and video. */
  picture: PostPicture;
  /** The second to show. */
  second: number;
}

/**
 * Renders the video's frame at a second, or its still where it has no video.
 *
 * @param props The component's props.
 * @returns The frame.
 */
function Frame({ picture, second }: FrameProps) {
  const label = `The frame at ${secondText(second)}`;
  if (picture.video === null) {
    return picture.poster === null ? null : <img className="post-frame" src={picture.poster} alt="The post’s picture" />;
  }
  return (
    <video
      key={`${picture.video}-${second}`}
      className="post-frame"
      src={`${picture.video}#t=${second}`}
      muted
      playsInline
      preload="auto"
      tabIndex={-1}
      aria-label={label}
      onLoadedMetadata={(event) => {
        event.currentTarget.currentTime = second;
      }}
    />
  );
}
