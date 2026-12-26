/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * The demo's Growth: a small channel of vertical videos on the film's project, with three lanes, twenty
 * posts and their curves, a theory in each status, and a few runs, and what its agent answers to the
 * requests the panel and the dashboard send.
 *
 * Every derived figure is worked out here by the contract's rules (`### Growth` in `moody/STUDIO.md`):
 * a post is judged once it is two days old, its ratio is its metric over the median of the judged
 * posts of its network (at least 4), a lane's ratio is the median of its posts', its share comes of the
 * logarithms of their ratios, and a theory's verdict of the median with it over that without.
 *
 * `growth` is the channel in `ask`, `growth-auto` the same posting on its own, `growth-closed` the same
 * where `auto` is not open to the account, `growth-new` connected socials and no plan, `growth-empty` a
 * plan with no posts, and `growth-unread` posts whose numbers are not read yet. Any other scene has no
 * plan, and its connected networks are the project's socials'.
 * @module
 */
import { ApiError, type Asset } from '../../lib/api';
import type {
  CurvePoint,
  Drop,
  GrowthLane,
  GrowthMetric,
  GrowthOverview,
  GrowthPlan,
  GrowthPlanFields,
  GrowthPost,
  GrowthProgress,
  GrowthRun,
  GrowthTheory,
  PostMetrics,
  TheoryStatus,
} from '../../lib/growth';
import { asset, DAY, HOUR, SECOND, type EventBody, type Scheduled, type Script } from '../demoKit';

/** The project the channel is run for. */
export const GROWTH_PROJECT = 'demo-film';

/**
 * Whether a scene is about Growth, so the film's socials include the networks it posts to.
 *
 * @param scene The scene.
 * @returns Whether it is.
 */
export function isGrowthScene(scene: string | null): boolean {
  return scene?.startsWith('growth') ?? false;
}

/** A video of the site's own the demo's posts carry. */
const VIDEOS: Readonly<Record<string, { url: string; seconds: number }>> = {
  celeste: { url: '/media/motion/board-mary-celeste.mp4', seconds: 17 },
  animal: { url: '/media/motion/chart-deadliest-animal.mp4', seconds: 15 },
  world: { url: '/media/motion/map-around-the-world.mp4', seconds: 17 },
  hachiko: { url: '/media/motion/shadow-hachiko.mp4', seconds: 18 },
  sky: { url: '/media/motion/sketch-blue-sky.mp4', seconds: 17 },
  mayor: { url: '/media/motion/theater-cat-mayor.mp4', seconds: 16 },
  half: { url: '/media/motion/words-half-of-you.mp4', seconds: 15 },
  token: { url: '/media/minifilm/the-brass-token.mp4', seconds: 42 },
  shark: { url: '/media/animated-short/xray-shark.mp4', seconds: 6 },
};

/** A post as the demo writes it: what it is, and the few numbers the rest follows from. */
interface Seed {
  /** Its number, which names its picture. */
  n: number;
  video: keyof typeof VIDEOS;
  lane: 'Micro suspense' | 'One fact, one picture' | 'Micro drama';
  network: 'tiktok' | 'instagram';
  title: string;
  hook: string;
  /** Days before the demo opened. */
  ago: number;
  views: number;
  /** The share still watching at 3 seconds. */
  opening: number;
  /** Where the most left: the second and the part of those still watching. */
  drop: readonly [number, number];
  /** The theory it tests, by its number. */
  theory?: number;
}

/** The twenty posts, newest first, the last four from the month before. */
const SEEDS: readonly Seed[] = [
  { n: 17, video: 'celeste', lane: 'Micro suspense', network: 'tiktok', title: 'The cargo was untouched', hook: '1,701 barrels, and nobody aboard.', ago: 0.2, views: 640, opening: 0.66, drop: [9, 0.12], theory: 4 },
  { n: 20, video: 'world', lane: 'One fact, one picture', network: 'instagram', title: 'Three years, one ship', hook: 'Five left. One came back.', ago: 0.9, views: 910, opening: 0.58, drop: [6, 0.14] },
  { n: 6, video: 'token', lane: 'Micro drama', network: 'tiktok', title: 'Last train in ten minutes', hook: 'Last train in ten minutes.', ago: 1.4, views: 1380, opening: 0.69, drop: [11, 0.11], theory: 4 },
  { n: 1, video: 'celeste', lane: 'Micro suspense', network: 'tiktok', title: 'The lifeboat was missing', hook: 'The lifeboat was gone.', ago: 3, views: 8400, opening: 0.81, drop: [11, 0.09], theory: 1 },
  { n: 4, video: 'half', lane: 'One fact, one picture', network: 'instagram', title: '38 trillion passengers', hook: 'By cell count, half of you is not you.', ago: 4, views: 3900, opening: 0.72, drop: [8, 0.13], theory: 1 },
  { n: 7, video: 'sky', lane: 'One fact, one picture', network: 'tiktok', title: 'Why is the sky blue?', hook: 'Why is the sky blue?', ago: 5, views: 950, opening: 0.49, drop: [9, 0.21], theory: 2 },
  { n: 5, video: 'mayor', lane: 'Micro drama', network: 'tiktok', title: 'His name was Stubbs', hook: 'The town elected a cat.', ago: 6, views: 2600, opening: 0.67, drop: [8, 0.14] },
  { n: 9, video: 'animal', lane: 'One fact, one picture', network: 'tiktok', title: '610,000, one animal', hook: '610,000 people. One animal.', ago: 7, views: 5600, opening: 0.77, drop: [10, 0.1], theory: 1 },
  { n: 3, video: 'celeste', lane: 'Micro suspense', network: 'tiktok', title: 'Mary Celeste: still unsolved', hook: 'Unsolved for 150 years.', ago: 8, views: 6100, opening: 0.75, drop: [12, 0.11], theory: 1 },
  { n: 8, video: 'hachiko', lane: 'Micro suspense', network: 'instagram', title: 'Every evening he waited', hook: 'Every evening, until 1935.', ago: 9, views: 2700, opening: 0.7, drop: [9, 0.12] },
  { n: 2, video: 'animal', lane: 'One fact, one picture', network: 'tiktok', title: 'Which animal kills the most?', hook: 'Which animal kills the most people?', ago: 10, views: 1150, opening: 0.52, drop: [6, 0.2], theory: 2 },
  { n: 12, video: 'token', lane: 'Micro drama', network: 'tiktok', title: 'She kept the window open', hook: 'She never closed the window.', ago: 12, views: 1750, opening: 0.64, drop: [14, 0.16], theory: 3 },
  { n: 10, video: 'celeste', lane: 'Micro suspense', network: 'tiktok', title: 'Ship found adrift', hook: 'Ship found adrift, 1872.', ago: 13, views: 3300, opening: 0.68, drop: [9, 0.21], theory: 3 },
  { n: 11, video: 'shark', lane: 'One fact, one picture', network: 'instagram', title: 'Why sharks never sink', hook: 'A skeleton made of cartilage.', ago: 14, views: 1700, opening: 0.6, drop: [4, 0.17], theory: 4 },
  { n: 13, video: 'half', lane: 'One fact, one picture', network: 'tiktok', title: 'Who exactly is talking?', hook: 'So who exactly is talking?', ago: 16, views: 800, opening: 0.45, drop: [6, 0.19], theory: 2 },
  { n: 14, video: 'world', lane: 'One fact, one picture', network: 'instagram', title: 'First ship around the world', hook: 'The first ship around the world.', ago: 29, views: 1500, opening: 0.55, drop: [7, 0.16], theory: 3 },
  { n: 15, video: 'mayor', lane: 'Micro drama', network: 'instagram', title: 'He never raised taxes once', hook: 'He never raised taxes once.', ago: 19, views: 2100, opening: 0.62, drop: [9, 0.14], theory: 3 },
  { n: 19, video: 'hachiko', lane: 'Micro suspense', network: 'tiktok', title: 'Tokyo, 1924', hook: 'Tokyo, 1924.', ago: 33, views: 1100, opening: 0.5, drop: [5, 0.18], theory: 2 },
  { n: 18, video: 'token', lane: 'Micro drama', network: 'tiktok', title: 'The lamp nobody lit', hook: 'Somebody left a lamp on.', ago: 36, views: 1250, opening: 0.57, drop: [16, 0.13], theory: 5 },
  { n: 16, video: 'sky', lane: 'One fact, one picture', network: 'tiktok', title: 'Every color hits the air', hook: 'Every color arrives at once.', ago: 40, views: 1600, opening: 0.59, drop: [8, 0.15], theory: 5 },
];

/** The theories as the agent wrote them; their verdicts are worked out. */
const THEORIES: readonly { n: number; claim: string; because: string; test: string; second: number | null; dropped?: string }[] = [
  {
    n: 1,
    claim: 'A thing on screen in the first second holds them; a title card does not.',
    because: 'On the posts that opened on a title, a fifth of those still watching left while it was up.',
    test: 'Open on the object, and bring the words in after 0:03.',
    second: 3,
  },
  {
    n: 2,
    claim: 'A question as the first frame loses them: they answer it themselves and leave.',
    because: 'The question posts fall hardest between 0:05 and 0:09, before the answer arrives.',
    test: 'State the answer first, then show why.',
    second: 9,
  },
  {
    n: 3,
    claim: 'Small text over the art splits their attention from the picture.',
    because: 'On two posts the fall lands where a line of small text comes in.',
    test: 'Say the line in the voice and leave the frame to the picture.',
    second: 9,
  },
  {
    n: 4,
    claim: 'The music starting late reads as the video having stalled.',
    because: 'Both openings without music fall in the first three seconds.',
    test: 'Start the score on the first frame.',
    second: 2,
  },
  {
    n: 5,
    claim: 'Posting before 9 in the morning costs the first hour of views.',
    because: 'Two early posts were slow to start.',
    test: 'Post in the early evening.',
    second: null,
    dropped: 'Retired: the slow two were also the weakest openings, so the hour said nothing.',
  },
];

/** How long a post must be out to be judged. */
const JUDGED_AFTER = 2 * DAY;

/** The median of some numbers, or `null` of none. */
function median(values: readonly number[]): number | null {
  const sorted = [...values].sort((a, b) => a - b);
  const middle = sorted.length >> 1;
  const [low, high] = [sorted[(sorted.length - 1) >> 1], sorted[middle]];
  return low === undefined || high === undefined ? null : (low + high) / 2;
}

/**
 * Draws a post's curve from its opening and drop.
 *
 * @param seed The post.
 * @param seconds The video's length.
 * @returns The share still watching at each whole second.
 */
function curveOf(seed: Seed, seconds: number): CurvePoint[] {
  const [at, lost] = seed.drop;
  const start = Math.min(0.98, seed.opening + 0.2);
  const points: CurvePoint[] = [];
  let share = start;
  for (let second = 1; second <= seconds; second += 1) {
    if (second <= 3) {
      share = start - ((start - seed.opening) * (second - 1)) / 2;
    } else {
      share *= 1 - (second === at ? lost : 0.022 + 0.012 * ((second * 7 + seed.n) % 3));
    }
    points.push([second, Math.round(share * 1000) / 1000]);
  }
  return points;
}

/**
 * Works out the share at 3 seconds and the second from there on where the largest part of those
 * still watching left, leaving out the last.
 *
 * @param curve The curve.
 * @returns The opening and the drop.
 */
export function dropOf(curve: readonly CurvePoint[]): { opening: number | null; drop: Drop | null } {
  const opening = curve.find(([second]) => second === 3)?.[1] ?? null;
  let drop: Drop | null = null;
  for (let index = 1; index < curve.length - 1; index += 1) {
    const before = curve[index - 1];
    const point = curve[index];
    if (before === undefined || point === undefined || point[0] < 3 || before[1] <= 0) {
      continue;
    }
    const lost = (before[1] - point[1]) / before[1];
    if (drop === null || lost > drop.lost) {
      drop = { second: point[0], lost: Math.round(lost * 1000) / 1000 };
    }
  }
  return { opening, drop };
}

/**
 * A lane's part of the next batch, by the contract's rule.
 *
 * @param ratios The ratios of each lane's judged posts.
 * @returns The shares, which sum to 1.
 */
export function laneShares(ratios: readonly (readonly number[])[]): number[] {
  const count = ratios.length;
  if (count === 0) {
    return [];
  }
  const weights = ratios.map((lane) => {
    const sum = lane.reduce((whole, ratio) => whole + Math.log(Math.min(8, Math.max(1 / 8, ratio))), 0);
    return Math.exp((2 * sum) / (lane.length + 3));
  });
  const floor = Math.min(0.1, 0.5 / count);
  // The lanes under the floor are held at it, and the rest share what is left by their weights.
  const held = new Set<number>();
  for (;;) {
    const left = 1 - floor * held.size;
    const whole = weights.reduce((sum, weight, index) => (held.has(index) ? sum : sum + weight), 0);
    const shares = weights.map((weight, index) => (held.has(index) ? floor : (weight / whole) * left));
    const under = shares.findIndex((share, index) => !held.has(index) && share < floor);
    if (under < 0) {
      return shares;
    }
    held.add(under);
  }
}

/**
 * Judges a theory, by the contract's rule.
 *
 * @param carried The ratios of the judged posts that carry it.
 * @param others Those of the other judged posts.
 * @returns The status and the median with it over that without.
 */
export function verdictOf(carried: readonly number[], others: readonly number[]): { status: TheoryStatus; ratio: number | null } {
  const [inside, outside] = [median(carried), median(others)];
  const ratio = inside === null || outside === null || outside === 0 ? null : inside / outside;
  if (carried.length < 3 || others.length < 3 || ratio === null) {
    return { status: 'testing', ratio };
  }
  const status = ratio >= 1.15 ? 'held' : ratio <= 1 / 1.15 ? 'failed' : 'unclear';
  return { status, ratio };
}

/** The metrics a post of a network is given, from its views. */
function metricsOf(seed: Seed, curve: readonly CurvePoint[], seconds: number): PostMetrics {
  const tiktok = seed.network === 'tiktok';
  const part = (rate: number): number => Math.round(seed.views * rate);
  const watched = curve.reduce((sum, [, share]) => sum + share, 0);
  return {
    views: seed.views,
    likes: part(0.071),
    comments: part(0.0062),
    shares: part(0.013 + (seed.opening - 0.6) * 0.02),
    saves: part(0.019),
    profile_visits: tiktok ? part(0.022) : null,
    followers: tiktok ? part(0.0041) : null,
    watched_seconds: Math.round(Math.min(seconds, watched) * 10) / 10,
    finished: tiktok ? (curve.at(-1)?.[1] ?? null) : null,
    skipped: tiktok ? null : Math.round((1 - seed.opening) * 100) / 100,
  };
}

/** A post's picture in the library. */
const assetId = (seed: Seed): string => `demo-growth-${seed.n}`;

/**
 * The posts' entries in the library, each with its video and its still.
 *
 * @param opened When the demo opened.
 * @returns The entries.
 */
export function growthAssets(opened: number): Asset[] {
  return SEEDS.map((seed) => {
    const still = `/media/growth/p${String(seed.n).padStart(2, '0')}.webp`;
    return asset(
      {
        id: assetId(seed),
        section: 'Posts',
        name: seed.title,
        tag: `@post-${seed.n}`,
        description: seed.hook,
        media: [
          { kind: 'video', url: VIDEOS[seed.video]?.url ?? '', name: `${seed.title}.mp4` },
          { kind: 'image', url: still, thumb_url: still, name: `${seed.title}.webp` },
        ],
      },
      opened - seed.ago * DAY,
    );
  });
}

/**
 * The posts with their figures, judged and compared, newest first.
 *
 * @param opened When the demo opened.
 * @param metric The plan's metric.
 * @param read Whether their numbers were read.
 * @returns The posts.
 */
export function growthPosts(opened: number, metric: GrowthMetric, read = true): GrowthPost[] {
  const posts = SEEDS.map((seed): GrowthPost => {
    const seconds = VIDEOS[seed.video]?.seconds ?? 15;
    const tiktok = seed.network === 'tiktok';
    const full = curveOf(seed, seconds);
    const metrics = metricsOf(seed, full, seconds);
    const curve = read && tiktok ? full : [];
    const { opening, drop } = dropOf(curve);
    const empty: PostMetrics = {
      views: null,
      likes: null,
      comments: null,
      shares: null,
      saves: null,
      profile_visits: null,
      followers: null,
      watched_seconds: null,
      finished: null,
      skipped: null,
    };
    return {
      id: `demo-post-${seed.n}`,
      network: seed.network,
      url: tiktok
        ? `https://www.tiktok.com/@shortfilmclub/video/73${String(seed.n).padStart(3, '0')}`
        : `https://www.instagram.com/reel/demo${seed.n}/`,
      posted_at: new Date(opened - seed.ago * DAY).toISOString(),
      title: seed.title,
      caption: `${seed.hook} #shorts`,
      asset_id: assetId(seed),
      tag: `@post-${seed.n}`,
      seconds,
      lane: seed.lane,
      hook: seed.hook,
      theory_id: seed.theory === undefined ? null : `demo-theory-${seed.theory}`,
      status: 'live',
      read_at: read ? new Date(opened - Math.min(2 * HOUR, seed.ago * DAY)).toISOString() : null,
      judged: read && seed.ago * DAY >= JUDGED_AFTER,
      ratio: null,
      metrics: read ? metrics : empty,
      curve,
      opening,
      drop,
      sources:
        read && tiktok
          ? [
              { name: 'For You', share: 0.84 + (seed.n % 5) / 50 },
              { name: 'Following', share: 0.05 },
              { name: 'Profile', share: 0.04 },
            ]
          : [],
    };
  });
  const value = (post: GrowthPost): number => post.metrics[metric] ?? 0;
  for (const post of posts) {
    const peers = posts.filter((one) => one.network === post.network && one.judged && one.metrics[metric] !== null);
    const typical = median(peers.map(value));
    if (post.judged && post.metrics[metric] !== null && peers.length >= 4 && typical !== null && typical > 0) {
      post.ratio = Math.round((value(post) / typical) * 100) / 100;
    }
  }
  return posts;
}

/** The judged ratios of some posts. */
function ratiosOf(posts: readonly GrowthPost[]): number[] {
  return posts.flatMap((post) => (post.judged && post.ratio !== null ? [post.ratio] : []));
}

/**
 * The lanes of a plan as the posts stand, with what each was given a week before.
 *
 * @param plan The plan.
 * @param posts The posts.
 * @param opened When the demo opened.
 * @returns The lanes.
 */
export function growthLanes(plan: GrowthPlan, posts: readonly GrowthPost[], opened: number): GrowthLane[] {
  const of = (name: string): GrowthPost[] => posts.filter((post) => post.lane === name);
  const shares = laneShares(plan.lanes.map((lane) => ratiosOf(of(lane.name))));
  const older = plan.lanes.map((lane) =>
    ratiosOf(of(lane.name).filter((post) => Date.parse(post.posted_at) < opened - 9 * DAY)),
  );
  const before = older.some((ratios) => ratios.length > 0) ? laneShares(older) : null;
  return plan.lanes.map((lane, index) => {
    const own = of(lane.name);
    const ratios = ratiosOf(own);
    return {
      ...lane,
      posts: own.length,
      judged: own.filter((post) => post.judged).length,
      ratio: median(ratios),
      share: shares[index] ?? 0,
      share_before: before?.[index] ?? null,
      enough: own.filter((post) => post.judged).length >= 3,
    };
  });
}

/**
 * The theories with their verdicts, open ones first.
 *
 * @param posts The posts.
 * @param opened When the demo opened.
 * @returns The theories.
 */
export function growthTheories(posts: readonly GrowthPost[], opened: number): GrowthTheory[] {
  const judged = posts.filter((post) => post.judged && post.ratio !== null);
  return THEORIES.map((theory) => {
    const id = `demo-theory-${theory.n}`;
    const carried = judged.filter((post) => post.theory_id === id);
    const others = judged.filter((post) => post.theory_id !== id);
    const verdict = verdictOf(ratiosOf(carried), ratiosOf(others));
    const status = theory.dropped === undefined ? verdict.status : 'dropped';
    return {
      id,
      claim: theory.claim,
      because: theory.because,
      post_ids: posts.filter((post) => post.theory_id === id).map((post) => post.id),
      second: theory.second,
      test: theory.test,
      status,
      with: carried.length,
      without: others.length,
      ratio: theory.dropped === undefined && verdict.ratio !== null ? Math.round(verdict.ratio * 100) / 100 : null,
      made_at: new Date(opened - (18 - theory.n * 2) * DAY).toISOString(),
      closed_at: status === 'testing' ? null : new Date(opened - DAY).toISOString(),
      note: theory.dropped ?? '',
    };
  });
}

/**
 * The plan of the demo's channel.
 *
 * @param opened When the demo opened.
 * @param mode Who posts.
 * @returns The plan.
 */
function planOf(opened: number, mode: 'ask' | 'auto'): GrowthPlan {
  return {
    objective: 'Get people who have never heard of us watching to the end, and have 120,000 views a month by spring.',
    metric: 'views',
    target: 120000,
    networks: ['tiktok', 'instagram'],
    lanes: [
      { name: 'Micro suspense', note: 'One unanswered thing, fifteen seconds.' },
      { name: 'One fact, one picture', note: 'A number you can see.' },
      { name: 'Micro drama', note: 'Two people, one decision.' },
    ],
    posts_per_week: 7,
    credits_per_week: 2000,
    mode,
    paused: false,
    notes: 'No gore. Keep our own voice.',
    created_at: new Date(opened - 27 * DAY).toISOString(),
    updated_at: new Date(opened - 3 * DAY).toISOString(),
  };
}

/** The day of a moment, as `YYYY-MM-DD` in UTC. */
const dayOf = (at: number): string => new Date(at).toISOString().slice(0, 10);

/**
 * The turns Moody began by itself.
 *
 * @param opened When the demo opened.
 * @returns The runs, newest first.
 */
function runsOf(opened: number): GrowthRun[] {
  const run = (n: number, ago: number, credits: number, status: GrowthRun['status'], summary: string): GrowthRun => ({
    id: `demo-run-${n}`,
    at: new Date(opened - ago).toISOString(),
    turn_id: `demo-run-turn-${n}`,
    status,
    credits,
    summary,
  });
  return [
    run(3, 20 * HOUR, 182.5, 'done', 'Settled “the thing on screen” as held so far. Made two suspense videos and one fact, and posted all three.'),
    run(2, 2 * DAY, 96, 'failed', 'TikTok refused one upload: the clip was under 3 seconds after the cut.'),
    run(1, 5 * DAY, 134, 'done', 'Read eleven posts. Wrote the theory that a question as the first frame loses viewers, and tested it on the next two.'),
  ];
}

/** The demo's Growth. */
export interface DemoGrowth {
  /** Reads a project's overview, given the networks its connected socials are on and whether `auto` is open. */
  overview: (projectId: string, connected: readonly string[]) => GrowthOverview;
  /** Keeps a project's plan, or refuses it as the control plane would. */
  save: (projectId: string, plan: GrowthPlanFields) => void;
  /** Forgets a project's plan. */
  remove: (projectId: string) => void;
  /** Holds or releases it. */
  pause: (projectId: string, paused: boolean) => void;
  /** Reads the numbers. */
  refresh: (projectId: string) => void;
  /** Answers a request of the panel's or the dashboard's, or `null` for any other message. */
  reply: (projectId: string, text: string, turn: string, start: number) => Script | null;
}

/**
 * Starts the demo's Growth for a scene.
 *
 * @param scene The scene, or `null` for the film.
 * @param opened When the demo opened, in milliseconds.
 * @returns The Growth.
 */
export function demoGrowth(scene: string | null, opened: number): DemoGrowth {
  const autoOpen = scene !== 'growth-closed';
  const planned = isGrowthScene(scene) && scene !== 'growth-new';
  const posted = isGrowthScene(scene) && scene !== 'growth-new' && scene !== 'growth-empty';
  let read = scene !== 'growth-unread';
  const plans = new Map<string, GrowthPlan>(planned ? [[GROWTH_PROJECT, planOf(opened, scene === 'growth-auto' ? 'auto' : 'ask')]] : []);

  return {
    overview: (projectId, connected) => {
      const plan = plans.get(projectId) ?? null;
      const metric = plan?.metric ?? 'views';
      const posts = posted && projectId === GROWTH_PROJECT ? growthPosts(opened, metric, read) : [];
      const month = posts.filter((post) => Date.parse(post.posted_at) >= opened - 28 * DAY);
      const earlier = posts.filter(
        (post) => Date.parse(post.posted_at) < opened - 28 * DAY && Date.parse(post.posted_at) >= opened - 56 * DAY,
      );
      const values = (list: readonly GrowthPost[]): number[] =>
        list.flatMap((post) => (post.judged ? [post.metrics[metric]].filter((value) => value !== null) : []));
      const given = month.flatMap((post) => (post.metrics[metric] === null ? [] : [post.metrics[metric]]));
      const progress: GrowthProgress = {
        since: dayOf(opened - 27 * DAY),
        until: dayOf(opened),
        posts: month.length,
        read: month.filter((post) => post.read_at !== null).length,
        value: given.length === 0 ? null : given.reduce((sum, value) => sum + value, 0),
        typical: median(values(month)),
        typical_before: median(values(earlier)),
      };
      const monday = Date.parse(dayOf(opened - ((new Date(opened).getUTCDay() + 6) % 7) * DAY));
      const week = posts.filter((post) => Date.parse(post.posted_at) >= monday);
      return {
        auto_open: autoOpen,
        connected: [...connected],
        plan,
        week: {
          since: dayOf(monday),
          until: dayOf(monday + 6 * DAY),
          posts: week.length,
          credits: week.length === 0 ? 0 : 412.5,
        },
        progress,
        posts: posts.slice(0, 60),
        lanes: plan === null ? [] : growthLanes(plan, posts, opened),
        theories: posts.length === 0 || !read ? [] : growthTheories(posts, opened),
        runs: posted && read && projectId === GROWTH_PROJECT ? runsOf(opened) : [],
      };
    },
    save: (projectId, fields) => {
      const wrong =
        fields.objective === ''
          ? 'Say the goal in a sentence.'
          : fields.lanes.length === 0
            ? 'Name at least one lane.'
            : fields.networks.length === 0
              ? 'Pick at least one network to post to.'
              : fields.posts_per_week < 1 || fields.posts_per_week > 50
                ? 'Posts a week is from 1 to 50.'
                : null;
      if (wrong !== null) {
        throw new ApiError(400, wrong);
      }
      if (fields.mode === 'auto' && !autoOpen) {
        throw new ApiError(403, 'Posting on its own is not open to your account yet.');
      }
      const now = new Date().toISOString();
      const kept = plans.get(projectId);
      plans.set(projectId, {
        ...fields,
        mode: fields.mode ?? kept?.mode ?? 'ask',
        paused: kept?.paused ?? false,
        created_at: kept?.created_at ?? now,
        updated_at: now,
      });
    },
    remove: (projectId) => {
      plans.delete(projectId);
    },
    pause: (projectId, paused) => {
      const plan = plans.get(projectId);
      if (plan !== undefined) {
        plans.set(projectId, { ...plan, paused });
      }
    },
    refresh: () => {
      read = true;
    },
    reply: (projectId, text, turn, start) => {
      const words = text.startsWith('Review my channel')
        ? 'Read. The posts that open on a thing, not a title, keep about 8 in 10 past the first three seconds; the question openings keep half. I would give suspense most of the next batch and open each on the object. Want me to draft them?'
        : text.startsWith('Make the next batch')
          ? 'Here is the batch as I would split it: three suspense, two facts, one drama. I will show you each take before it goes out. Shall I start with the suspense?'
          : text.startsWith('Fix the opening')
            ? 'At that second the line of small text lands over the picture. My theory is that it splits attention. I would open on the object with the words in the voice. Shall I make that take?'
            : text.startsWith('Make more videos like')
              ? 'What it did right: one concrete object, one missing thing, no title. I will keep that and change the story. Two takes first?'
              : text.startsWith('Put money behind')
                ? 'I am handing this to the ads specialist. You will get the campaign to approve before anything is created or spent.'
                : text.startsWith('Set a growth goal')
                  ? 'First, what do you want of the channel: more views, more profile visits, or more followers?'
                  : null;
      if (words === null || projectId !== GROWTH_PROJECT) {
        return null;
      }
      const line = (seconds: number, event: EventBody): Scheduled => ({ at: start + seconds * SECOND, event });
      return {
        events: [
          line(1.2, { turn_id: turn, kind: 'text', data: { text: words } }),
          line(1.4, {
            turn_id: turn,
            kind: 'usage',
            data: { input_tokens: 7400, output_tokens: 190, cost_usd: 0.04, seconds: 1.4, agents: 0 },
          }),
          line(1.5, { turn_id: turn, kind: 'turn_end', data: {} }),
        ],
      };
    },
  };
}
