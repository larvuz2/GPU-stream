/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * The wire shapes of a project's Growth (the `### Growth` section of `moody/STUDIO.md`): the plan a
 * channel is run by, the posts with the numbers their networks gave, the lanes, the theories, and
 * the runs, with the guards that check a response body into them.
 *
 * A figure a network did not give is `null`, never 0, and every share, curve point, `opening`, and
 * `lost` is a part of 1.
 * @module
 */
import { arrayOf, isBoolean, isNumber, isRecord, isString, nullable, type Guard } from './narrow';

/** The figures a plan can be decided by. */
export const GROWTH_METRICS = ['views', 'profile_visits', 'followers', 'shares', 'saves', 'comments'] as const;

/** One figure a plan is decided by. */
export type GrowthMetric = (typeof GROWTH_METRICS)[number];

/** Who makes and posts: `ask` approves each video and post, `auto` runs within the week's limits. */
const GROWTH_MODES = ['ask', 'auto'] as const;

/** One mode of a plan. */
export type GrowthMode = (typeof GROWTH_MODES)[number];

/** The most lanes a plan holds. */
export const MAX_LANES = 6;

/** The most posts a week a plan asks for. */
export const MAX_POSTS_PER_WEEK = 50;

/** Where a kept post stands. */
const POST_STATUSES = ['publishing', 'live', 'failed'] as const;

/** One state of a post. */
export type PostStatus = (typeof POST_STATUSES)[number];

/** Where a theory stands. */
const THEORY_STATUSES = ['testing', 'held', 'failed', 'unclear', 'dropped'] as const;

/** One state of a theory. */
export type TheoryStatus = (typeof THEORY_STATUSES)[number];

/** Where a run stands. */
const RUN_STATUSES = ['running', 'done', 'failed'] as const;

/** One state of a run. */
export type RunStatus = (typeof RUN_STATUSES)[number];

/** One kind of video the channel makes. */
export interface LaneFields {
  /** Its name, such as "Micro suspense". */
  name: string;
  /** What it is, or the empty string. */
  note: string;
}

/** What the person asks of a channel, as the plan's form sends it. */
export interface GrowthPlanFields {
  /** The goal in the person's own words. */
  objective: string;
  /** The figure that decides. */
  metric: GrowthMetric;
  /** What to reach over the last 28 days, or `null` for no target. */
  target: number | null;
  /** The networks it posts to. */
  networks: string[];
  /** 1 to {@link MAX_LANES} kinds of video. */
  lanes: LaneFields[];
  /** 1 to {@link MAX_POSTS_PER_WEEK}. */
  posts_per_week: number;
  /** What a week may spend in credits. */
  credits_per_week: number;
  /** Who makes and posts, sent only where the person changed it: left out, it stays as it is. */
  mode?: GrowthMode;
  /** What the person said to avoid or prefer, or the empty string. */
  notes: string;
}

/** A plan as kept. */
export interface GrowthPlan extends GrowthPlanFields {
  /** Who makes and posts. */
  mode: GrowthMode;
  /** Whether it is held before its next video or post, which only Pause changes. */
  paused: boolean;
  /** When it was first set, as an ISO 8601 timestamp. */
  created_at: string;
  /** When it was last set, as an ISO 8601 timestamp. */
  updated_at: string;
}

/** The week that runs from Monday, in UTC, and what was made in it. */
export interface GrowthWeek {
  /** Its Monday, as `YYYY-MM-DD`. */
  since: string;
  /** Its Sunday, as `YYYY-MM-DD`. */
  until: string;
  /** Posts out in it. */
  posts: number;
  /** Credits spent in it. */
  credits: number;
}

/** The last 28 days on the plan's metric. */
export interface GrowthProgress {
  /** The first day, as `YYYY-MM-DD`. */
  since: string;
  /** The last, as `YYYY-MM-DD`. */
  until: string;
  /** Posts in it. */
  posts: number;
  /** Those of them whose numbers were read. */
  read: number;
  /** The metric's sum over them, or `null` where no network gave it. */
  value: number | null;
  /** Its median for a judged post, or `null` where there are too few. */
  typical: number | null;
  /** The same of the 28 days before. */
  typical_before: number | null;
}

/** What a network said of a post. */
export interface PostMetrics {
  views: number | null;
  likes: number | null;
  comments: number | null;
  shares: number | null;
  saves: number | null;
  profile_visits: number | null;
  followers: number | null;
  /** The average seconds watched. */
  watched_seconds: number | null;
  /** The share who watched to the end. */
  finished: number | null;
  /** The share who skipped in the first seconds. */
  skipped: number | null;
}

/** The names of {@link PostMetrics}' figures. */
export const POST_METRICS = [
  'views',
  'likes',
  'comments',
  'shares',
  'saves',
  'profile_visits',
  'followers',
  'watched_seconds',
  'finished',
  'skipped',
] as const satisfies readonly (keyof PostMetrics)[];

/** One point of a retention curve: a second, and the share still watching at it. */
export type CurvePoint = [second: number, share: number];

/** The second at which the largest part of those still watching left. */
export interface Drop {
  /** The second. */
  second: number;
  /** The part of those still watching who left there. */
  lost: number;
}

/** Where viewers came from. */
export interface ViewerSource {
  name: string;
  /** Its share of the views. */
  share: number;
}

/** One post the project sent out. */
export interface GrowthPost {
  id: string;
  network: string;
  url: string | null;
  posted_at: string;
  title: string;
  caption: string;
  /** The library entry it carries. */
  asset_id: string | null;
  /** That entry's tag. */
  tag: string | null;
  seconds: number | null;
  /** Its lane's name, or the empty string. */
  lane: string;
  /** Its first line, as said or shown, or the empty string. */
  hook: string;
  /** The theory it tests. */
  theory_id: string | null;
  status: PostStatus;
  /** When its numbers were last read. */
  read_at: string | null;
  /** Whether it is old enough to be judged. */
  judged: boolean;
  /** Its metric over the median of the judged posts of its network, or `null`. */
  ratio: number | null;
  metrics: PostMetrics;
  curve: CurvePoint[];
  /** The share still watching at 3 seconds. */
  opening: number | null;
  drop: Drop | null;
  sources: ViewerSource[];
}

/** A lane as the numbers stand. */
export interface GrowthLane extends LaneFields {
  posts: number;
  judged: number;
  /** The median of its posts' ratios. */
  ratio: number | null;
  /** How much of the next batch it gets. */
  share: number;
  /** What it was given before, or `null` where there was none. */
  share_before: number | null;
  /** Whether it has 3 judged posts. */
  enough: boolean;
}

/** A theory of why viewers left, and the verdict the numbers give so far. */
export interface GrowthTheory {
  id: string;
  claim: string;
  because: string;
  post_ids: string[];
  second: number | null;
  test: string;
  status: TheoryStatus;
  /** Judged posts that carry it. */
  with: number;
  /** Other judged posts. */
  without: number;
  /** The median ratio with it over that without. */
  ratio: number | null;
  made_at: string;
  closed_at: string | null;
  note: string;
}

/** A turn Moody began by itself. */
export interface GrowthRun {
  id: string;
  at: string;
  turn_id: string | null;
  status: RunStatus;
  credits: number;
  summary: string;
}

/** A project's channel at a glance. */
export interface GrowthOverview {
  /** Whether `auto` is open to the account. */
  auto_open: boolean;
  /** The networks with a connected account. */
  connected: string[];
  plan: GrowthPlan | null;
  week: GrowthWeek;
  progress: GrowthProgress;
  /** The newest 60. */
  posts: GrowthPost[];
  lanes: GrowthLane[];
  /** The newest 40. */
  theories: GrowthTheory[];
  /** The newest 20. */
  runs: GrowthRun[];
}

/**
 * Builds a guard for one of a fixed set of strings.
 *
 * @param values The strings.
 * @returns The guard.
 */
function among<T extends string>(values: readonly T[]): Guard<T> {
  return (value): value is T => values.some((one) => one === value);
}

/**
 * Checks a value into a {@link GrowthMetric}.
 *
 * @param value The value.
 * @returns Whether it names one of {@link GROWTH_METRICS}.
 */
export const isGrowthMetric: Guard<GrowthMetric> = among(GROWTH_METRICS);

const isFigure = nullable(isNumber);
const isText = nullable(isString);

/**
 * Whether a value is a moment.
 *
 * @param value The value.
 * @returns Whether a date can be read from it.
 */
function isMoment(value: unknown): value is string {
  return isString(value) && !Number.isNaN(Date.parse(value));
}

/** Checks a value into a {@link LaneFields}. */
const isLaneFields: Guard<LaneFields> = (value): value is LaneFields =>
  isRecord(value) && isString(value.name) && isString(value.note);

/** Checks a value into a {@link GrowthPlan}. */
export const isGrowthPlan: Guard<GrowthPlan> = (value): value is GrowthPlan =>
  isRecord(value) &&
  isString(value.objective) &&
  isGrowthMetric(value.metric) &&
  isFigure(value.target) &&
  arrayOf(isString)(value.networks) &&
  arrayOf(isLaneFields)(value.lanes) &&
  value.lanes.length <= MAX_LANES &&
  isNumber(value.posts_per_week) &&
  isNumber(value.credits_per_week) &&
  among(GROWTH_MODES)(value.mode) &&
  isBoolean(value.paused) &&
  isString(value.notes) &&
  isMoment(value.created_at) &&
  isMoment(value.updated_at);

/** Checks a value into a {@link GrowthWeek}. */
const isWeek: Guard<GrowthWeek> = (value): value is GrowthWeek =>
  isRecord(value) && isString(value.since) && isString(value.until) && isNumber(value.posts) && isNumber(value.credits);

/** Checks a value into a {@link GrowthProgress}. */
const isProgress: Guard<GrowthProgress> = (value): value is GrowthProgress =>
  isRecord(value) &&
  isString(value.since) &&
  isString(value.until) &&
  isNumber(value.posts) &&
  isNumber(value.read) &&
  isFigure(value.value) &&
  isFigure(value.typical) &&
  isFigure(value.typical_before);

/** Checks a value into {@link PostMetrics}. */
const isMetrics: Guard<PostMetrics> = (value): value is PostMetrics =>
  isRecord(value) && POST_METRICS.every((metric) => isFigure(value[metric]));

/** Checks a value into a {@link CurvePoint}. */
const isCurvePoint: Guard<CurvePoint> = (value): value is CurvePoint =>
  Array.isArray(value) && value.length === 2 && value.every(isNumber);

/** Checks a value into a {@link Drop}. */
const isDrop: Guard<Drop> = (value): value is Drop => isRecord(value) && isNumber(value.second) && isNumber(value.lost);

/** Checks a value into a {@link ViewerSource}. */
const isSource: Guard<ViewerSource> = (value): value is ViewerSource =>
  isRecord(value) && isString(value.name) && isNumber(value.share);

/** Checks a value into a {@link GrowthPost}. */
export const isGrowthPost: Guard<GrowthPost> = (value): value is GrowthPost =>
  isRecord(value) &&
  isString(value.id) &&
  isString(value.network) &&
  isText(value.url) &&
  isMoment(value.posted_at) &&
  isString(value.title) &&
  isString(value.caption) &&
  isText(value.asset_id) &&
  isText(value.tag) &&
  isFigure(value.seconds) &&
  isString(value.lane) &&
  isString(value.hook) &&
  isText(value.theory_id) &&
  among(POST_STATUSES)(value.status) &&
  nullable(isMoment)(value.read_at) &&
  isBoolean(value.judged) &&
  isFigure(value.ratio) &&
  isMetrics(value.metrics) &&
  arrayOf(isCurvePoint)(value.curve) &&
  isFigure(value.opening) &&
  nullable(isDrop)(value.drop) &&
  arrayOf(isSource)(value.sources);

/** Checks a value into a {@link GrowthLane}. */
const isLane: Guard<GrowthLane> = (value): value is GrowthLane =>
  isRecord(value) &&
  isString(value.name) &&
  isString(value.note) &&
  isNumber(value.posts) &&
  isNumber(value.judged) &&
  isFigure(value.ratio) &&
  isNumber(value.share) &&
  isFigure(value.share_before) &&
  isBoolean(value.enough);

/** Checks a value into a {@link GrowthTheory}. */
const isTheory: Guard<GrowthTheory> = (value): value is GrowthTheory =>
  isRecord(value) &&
  isString(value.id) &&
  isString(value.claim) &&
  isString(value.because) &&
  arrayOf(isString)(value.post_ids) &&
  isFigure(value.second) &&
  isString(value.test) &&
  among(THEORY_STATUSES)(value.status) &&
  isNumber(value.with) &&
  isNumber(value.without) &&
  isFigure(value.ratio) &&
  isMoment(value.made_at) &&
  nullable(isMoment)(value.closed_at) &&
  isString(value.note);

/** Checks a value into a {@link GrowthRun}. */
const isRun: Guard<GrowthRun> = (value): value is GrowthRun =>
  isRecord(value) &&
  isString(value.id) &&
  isMoment(value.at) &&
  isText(value.turn_id) &&
  among(RUN_STATUSES)(value.status) &&
  isNumber(value.credits) &&
  isString(value.summary);

/** Checks a value into a {@link GrowthOverview}. */
export const isGrowthOverview: Guard<GrowthOverview> = (value): value is GrowthOverview =>
  isRecord(value) &&
  isBoolean(value.auto_open) &&
  arrayOf(isString)(value.connected) &&
  nullable(isGrowthPlan)(value.plan) &&
  isWeek(value.week) &&
  isProgress(value.progress) &&
  arrayOf(isGrowthPost)(value.posts) &&
  arrayOf(isLane)(value.lanes) &&
  arrayOf(isTheory)(value.theories) &&
  arrayOf(isRun)(value.runs);
