/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * The pricing strategy of the admin page's demo: plans, promotions, and perks kept in memory for
 * the visit, with the control plane's bounds, so every dialog's refusals can be seen with no
 * control plane.
 *
 * The seed is the migration's three plans, with a later version of Plus that added annual billing,
 * annual prices on Ultra, and a dearer Ultra version scheduled ten days out; a promotion that is
 * running, one scheduled after the running one's gap, and one that ended; a perk running with a
 * few accounts' use; and a cost study of four models. Times are placed from the moment the page
 * loaded, so the seed always reads as now.
 *
 * Every write is checked by the rules the dialogs show (`strategy.ts`), refused with an
 * {@link AdminError} of the control plane's status, and kept for the visit. The cost floor follows
 * the demo's margins as the control plane's follows its own: a margin lowered in the pricing
 * section lowers the floor here. The public answer ({@link OffersPreview}) is worked out from the
 * kept offers by the quote rules of the contract, so a promotion created here shows on the page's
 * preview of the public cards as soon as it runs.
 * @module
 */
import {
  AdminError,
  INTERVALS,
  type AdminModel,
  type AdminOffers,
  type AdminPerk,
  type AdminPlan,
  type AdminPlanVersion,
  type AdminPromotion,
  type AnnualPrice,
  type BillingInterval,
  type NewPerk,
  type NewPlan,
  type NewPromotion,
  type NewVersion,
  type OfferSettings,
  type OffersPreview,
  type Period,
  type PlanEdit,
  type PreviewPlan,
  type PreviewPrice,
  type StripeSyncObject,
  type WindowEdit,
} from './api';
import {
  belowCost,
  belowCostSentence,
  DAY_MS,
  detailsProblem,
  editProblem,
  effectiveProblem,
  endOf,
  listCents,
  MOST_SHOWCASE,
  onSaleProblem,
  pairsOf,
  perkProblem,
  planProblem,
  promotionProblem,
  referenceCents,
  stateAt,
  versionAt,
  versionProblem,
  type Refusal,
} from './strategy';

/** What the offers demo needs from the rest of the demo. */
export interface OffersDemoContext {
  /** The moment the demo's figures are placed back from. */
  now: number;
  /** What a credit is worth, in US dollars. */
  creditUsd: number;
  /** A priced item's margin now, in percent. */
  marginOf: (item: string) => number;
  /** Every priced item's id. */
  items: readonly string[];
  /** The first moment of a period. */
  periodStart: (days: Period) => number;
}

/** The offers routes as the demo answers them, at once; the demo's client adds the latency and the password. */
export interface OffersDemo {
  /** Answers `GET /v1/admin/offers`. */
  offers: (days: Period) => AdminOffers;
  /** Answers `POST /v1/admin/plans`. */
  createPlan: (body: NewPlan) => AdminPlan;
  /** Answers `PATCH /v1/admin/plans/{id}`. */
  updatePlan: (id: string, body: PlanEdit) => AdminPlan;
  /** Answers `POST /v1/admin/plans/{id}/versions`. */
  createVersion: (id: string, body: NewVersion) => AdminPlan;
  /** Answers `PUT /v1/admin/plans/{id}/versions/{version}/annual`. */
  setAnnual: (id: string, version: number, body: AnnualPrice) => AdminPlan;
  /** Answers `DELETE /v1/admin/plans/{id}/versions/{version}`. */
  deleteVersion: (id: string, version: number) => void;
  /** Answers `POST /v1/admin/promotions`. */
  createPromotion: (body: NewPromotion) => AdminPromotion;
  /** Answers `PATCH /v1/admin/promotions/{id}`. */
  updatePromotion: (id: string, body: WindowEdit) => AdminPromotion;
  /** Answers `POST /v1/admin/promotions/{id}/end`. */
  endPromotion: (id: string) => AdminPromotion;
  /** Answers `POST /v1/admin/perks`. */
  createPerk: (body: NewPerk) => AdminPerk;
  /** Answers `PATCH /v1/admin/perks/{id}`. */
  updatePerk: (id: string, body: WindowEdit) => AdminPerk;
  /** Answers `POST /v1/admin/perks/{id}/end`. */
  endPerk: (id: string) => AdminPerk;
  /** Answers `PUT /v1/admin/offers/settings`. */
  saveOfferSettings: (body: OfferSettings) => OfferSettings;
  /** Answers `POST /v1/admin/offers/stripe`. */
  syncStripe: () => StripeSyncObject[];
}

/** The period a write's answer reports over, the control plane's default. */
const WRITE_PERIOD: Period = 7;

/**
 * Turns a rule a write broke into the error the control plane answers with.
 *
 * @param refusal The rule, or `null`.
 * @throws AdminError With the rule's status and sentence, where there is one.
 */
function refuse(refusal: Refusal | null): void {
  if (refusal !== null) {
    throw new AdminError(refusal.status, refusal.message);
  }
}

/**
 * Builds the offers demo over the rest of the demo's state.
 *
 * @param context The demo's moment, credit, margins, and periods.
 * @returns The routes.
 */
export function createOffersDemo(context: OffersDemoContext): OffersDemo {
  const { now: loaded, creditUsd } = context;
  const at = (days: number): string => new Date(loaded + days * DAY_MS).toISOString();
  const day = (iso: string): number => Math.floor((Date.parse(iso) - loaded) / DAY_MS);

  /**
   * Makes a version of the seed.
   *
   * @param version Its number.
   * @param monthly Its monthly price, in cents.
   * @param annual Its annual price, in cents, or `null`.
   * @param credits Its credits a month.
   * @param ago How many days ago it took over; negative for one scheduled.
   * @param subscribers Accounts on it.
   * @returns The version.
   */
  const seedVersion = (
    version: number,
    monthly: number,
    annual: number | null,
    credits: number,
    ago: number,
    subscribers: number,
  ): AdminPlanVersion => ({
    version,
    monthly_cents: monthly,
    annual_cents: annual,
    credits,
    effective_at: at(-ago),
    stripe: { month: ago > 0 ? `price_demo_${String(version)}m${String(monthly)}` : null, year: ago > 0 && annual !== null ? `price_demo_${String(version)}y${String(annual)}` : null },
    subscribers,
  });

  const plans: AdminPlan[] = [
    {
      id: 'lite',
      name: 'Lite',
      blurb: 'A real project or two each month.',
      featured: false,
      sort: 10,
      on_sale: true,
      current_version: 1,
      versions: [seedVersion(1, 2000, null, 2000, 60, 4)],
      subscribers: { month: 4, year: 0 },
    },
    {
      id: 'plus',
      name: 'Plus',
      blurb: 'Steady work across your projects.',
      featured: true,
      sort: 20,
      on_sale: true,
      current_version: 2,
      versions: [seedVersion(1, 10000, null, 10500, 60, 2), seedVersion(2, 10000, 60000, 10500, 21, 3)],
      subscribers: { month: 3, year: 2 },
    },
    {
      id: 'ultra',
      name: 'Ultra',
      blurb: 'Daily production, for a studio.',
      featured: false,
      sort: 30,
      on_sale: true,
      current_version: 1,
      versions: [seedVersion(1, 20000, 120000, 22000, 60, 1), seedVersion(2, 25000, 150000, 27000, -10, 0)],
      subscribers: { month: 0, year: 1 },
    },
  ];

  const models: AdminModel[] = [
    {
      id: 'fal-ai/nano-banana-3',
      name: 'Nano Banana 3',
      category: 'image',
      unit: 'image',
      standard_job_usd: 0.039,
      standard_job_units: 1,
      endpoints: ['fal-ai/nano-banana-3', 'fal-ai/nano-banana-3/edit'],
    },
    {
      id: 'fal-ai/flux-2/pro',
      name: 'FLUX.2 Pro',
      category: 'image',
      unit: 'image',
      standard_job_usd: 0.05,
      standard_job_units: 1,
      endpoints: ['fal-ai/flux-2/pro'],
    },
    {
      id: 'fal-ai/seedance-2/pro',
      name: 'Seedance 2 Pro',
      category: 'video',
      unit: 'second',
      standard_job_usd: 1.25,
      standard_job_units: 5,
      endpoints: ['fal-ai/seedance-2/pro/text-to-video', 'fal-ai/seedance-2/pro/image-to-video'],
    },
    {
      id: 'fal-ai/kling-3/standard',
      name: 'Kling 3 Standard',
      category: 'video',
      unit: 'second',
      standard_job_usd: 0.7,
      standard_job_units: 5,
      endpoints: ['fal-ai/kling-3/standard/image-to-video'],
    },
  ];

  /** A promotion as kept: its row, and the checkouts it discounted. */
  interface KeptPromotion {
    /** The row, its period figures aside. */
    row: Omit<AdminPromotion, 'state' | 'redemptions' | 'discount_cents'>;
    /** Each checkout it discounted: when, and what it took off. */
    redeemed: { at: number; cents: number }[];
  }

  /** A perk as kept: its row, and each free generation under it. */
  interface KeptPerk {
    /** The row, its period figures aside. */
    row: Omit<AdminPerk, 'state' | 'claims' | 'uses' | 'units' | 'cost_usd' | 'credits_waived' | 'capped_accounts'>;
    /** Each free generation: when, whose, its units, and what it cost. */
    used: { at: number; account: number; units: number; usd: number }[];
  }

  /**
   * Draws checkouts spread over days, each with its discount.
   *
   * @param count How many.
   * @param from How many days ago the first could be.
   * @param to How many days ago the last could be.
   * @param discount What each took off, in cents.
   * @returns The checkouts.
   */
  const checkouts = (count: number, from: number, to: number, discount: number): KeptPromotion['redeemed'] =>
    Array.from({ length: count }, (_, index) => ({
      at: loaded - (from - ((from - to) * (index + 0.5)) / count) * DAY_MS,
      cents: discount,
    }));

  const promotions: KeptPromotion[] = [
    {
      row: {
        id: '6f1c2c1e-0f7a-4c55-9e7e-2a1d1f5b7c10',
        name: 'Holiday sale, annual',
        headline: 'Holiday sale',
        percent_off: 20,
        intervals: ['year'],
        months: null,
        plan_ids: ['plus', 'ultra'],
        new_subscribers_only: true,
        max_redemptions: null,
        starts_at: at(-3),
        ends_at: at(16),
        ended_at: null,
        accepted_below_cost: true,
        coupons: [{ interval: 'year', id: 'moody-promo-6f1c2c1e0f7a-year' }],
      },
      redeemed: [...checkouts(5, 3, 0, 12000), ...checkouts(2, 2, 0, 24000)],
    },
    {
      row: {
        id: '8a2d4e10-3b1c-4d2e-9f00-5c6b7a8d9e01',
        name: 'January restart, monthly',
        headline: 'New year, half off',
        percent_off: 50,
        intervals: ['month'],
        months: 3,
        plan_ids: ['lite', 'plus'],
        new_subscribers_only: true,
        max_redemptions: 200,
        starts_at: at(24),
        ends_at: at(38),
        ended_at: null,
        accepted_below_cost: true,
        coupons: [],
      },
      redeemed: [],
    },
    {
      row: {
        id: '1c9e7b2a-6d4f-4a3b-8e2c-0f1d2e3c4b5a',
        name: 'Launch week',
        headline: 'Launch week',
        percent_off: 30,
        intervals: ['month'],
        months: 2,
        plan_ids: null,
        new_subscribers_only: false,
        max_redemptions: null,
        starts_at: at(-50),
        ends_at: at(-43),
        ended_at: null,
        accepted_below_cost: false,
        coupons: [{ interval: 'month', id: 'moody-promo-1c9e7b2a6d4f-month' }],
      },
      redeemed: [...checkouts(8, 50, 43, 600), ...checkouts(4, 49, 44, 3000)],
    },
  ];

  const perks: KeptPerk[] = [
    {
      row: {
        id: '0b9e5d0e-55c2-4f8e-a0b6-6a8a2a9b1e77',
        name: 'Nano Banana 3 free for a month',
        headline: 'Nano Banana 3 Unlimited',
        model: 'fal-ai/nano-banana-3',
        model_label: 'Nano Banana 3',
        endpoints: ['fal-ai/nano-banana-3', 'fal-ai/nano-banana-3/edit'],
        unit: 'image',
        plan_ids: ['plus', 'ultra'],
        new_subscribers_only: false,
        days: 30,
        day_cap: 200,
        period_cap: 3000,
        starts_at: at(-6),
        ends_at: at(24),
        ended_at: null,
      },
      // Four accounts claimed it; the third reaches the daily cap on two days
      used: Array.from({ length: 6 }, (_, ago) =>
        [0, 1, 2, 3].map((account) => {
          const units = account === 2 && ago % 3 === 1 ? 200 : 18 + ((account * 37 + ago * 11) % 70);
          return { at: loaded - (ago + 0.3) * DAY_MS, account, units, usd: units * 0.039 };
        }),
      ).flat(),
    },
  ];

  let settings: OfferSettings = { showcase: ['fal-ai/nano-banana-3', 'fal-ai/seedance-2/pro'], default_interval: 'year' };

  /** The cost floor now: a credit's worth over the lowest margin. */
  const floor = (): number => creditUsd / (1 + Math.min(...context.items.map(context.marginOf)) / 100);

  /**
   * Finds a plan, or refuses as the control plane does.
   *
   * @param id The plan's id.
   * @returns The plan.
   * @throws AdminError 404 for no such plan.
   */
  const planOf = (id: string): AdminPlan => {
    const plan = plans.find((candidate) => candidate.id === id);
    if (plan === undefined) {
      throw new AdminError(404, 'The control plane has no such plan.');
    }
    return plan;
  };

  /**
   * Refuses a price under the cost floor unless it was accepted.
   *
   * @param lines The prices under it.
   * @param accepted Whether the write accepted them.
   * @throws AdminError 409 `Below cost: ...` where any is not accepted.
   */
  const checkFloor = (lines: ReturnType<typeof belowCost>, accepted: boolean | undefined): void => {
    if (lines.length > 0 && accepted !== true) {
      throw new AdminError(409, belowCostSentence(lines, floor()));
    }
  };

  /**
   * A plan as answered: its current version worked out now.
   *
   * @param plan The plan.
   * @returns A copy.
   */
  const planAnswer = (plan: AdminPlan): AdminPlan => {
    plan.current_version = versionAt(plan, Date.now())?.version ?? plan.current_version;
    return structuredClone(plan);
  };

  /**
   * A promotion as answered, with its figures over a period.
   *
   * @param kept The promotion.
   * @param since The period's first moment.
   * @returns The answer.
   */
  const promotionAnswer = (kept: KeptPromotion, since: number): AdminPromotion => {
    const inPeriod = kept.redeemed.filter((checkout) => checkout.at >= since);
    return {
      ...structuredClone(kept.row),
      state: stateAt(kept.row, Date.now()),
      redemptions: inPeriod.length,
      discount_cents: inPeriod.reduce((sum, checkout) => sum + checkout.cents, 0),
    };
  };

  /**
   * A perk as answered, with its figures over a period.
   *
   * @param kept The perk.
   * @param since The period's first moment.
   * @returns The answer.
   */
  const perkAnswer = (kept: KeptPerk, since: number): AdminPerk => {
    const inPeriod = kept.used.filter((use) => use.at >= since);
    const cost = inPeriod.reduce((sum, use) => sum + use.usd, 0);
    const margin = context.marginOf(kept.row.unit === 'image' ? 'images' : 'videos');
    return {
      ...structuredClone(kept.row),
      state: stateAt(kept.row, Date.now()),
      claims: new Set(inPeriod.map((use) => use.account)).size,
      uses: inPeriod.length * 3,
      units: inPeriod.reduce((sum, use) => sum + use.units, 0),
      cost_usd: cost,
      credits_waived: (cost * (1 + margin / 100)) / creditUsd,
      capped_accounts: new Set(inPeriod.filter((use) => use.units >= kept.row.day_cap).map((use) => use.account)).size,
    };
  };

  /**
   * Finds a promotion, or refuses as the control plane does.
   *
   * @param id Its id.
   * @returns The promotion.
   * @throws AdminError 404 for no such promotion.
   */
  const promotionOf = (id: string): KeptPromotion => {
    const kept = promotions.find((candidate) => candidate.row.id === id);
    if (kept === undefined) {
      throw new AdminError(404, 'The control plane has no such promotion.');
    }
    return kept;
  };

  /**
   * Finds a perk, or refuses as the control plane does.
   *
   * @param id Its id.
   * @returns The perk.
   * @throws AdminError 404 for no such perk.
   */
  const perkOf = (id: string): KeptPerk => {
    const kept = perks.find((candidate) => candidate.row.id === id);
    if (kept === undefined) {
      throw new AdminError(404, 'The control plane has no such perk.');
    }
    return kept;
  };

  /**
   * The promotion running on a plan and interval now that still has redemptions left.
   *
   * @param plan The plan.
   * @param interval The interval.
   * @param now The moment.
   * @returns The promotion, or `undefined`.
   */
  const runningOn = (plan: AdminPlan, interval: BillingInterval, now: number): KeptPromotion | undefined =>
    promotions.find(
      (kept) =>
        stateAt(kept.row, now) === 'running' &&
        pairsOf(kept.row, plans).includes(`${plan.id}:${interval}`) &&
        (kept.row.max_redemptions === null || kept.redeemed.length < kept.row.max_redemptions),
    );

  /**
   * Quotes one plan and interval as the public page shows it, by the contract's rules.
   *
   * @param plan The plan.
   * @param version Its version in effect.
   * @param interval The interval.
   * @param now The moment.
   * @returns The price, or `null` where the interval is not sold.
   */
  const quote = (plan: AdminPlan, version: AdminPlanVersion, interval: BillingInterval, now: number): PreviewPrice | null => {
    const list = listCents(version, interval);
    if (list === null) {
      return null;
    }
    const months = interval === 'year' ? 12 : 1;
    const running = runningOn(plan, interval, now)?.row;
    const factor = 1 - (running?.percent_off ?? 0) / 100;
    const display = Math.round((list * factor) / months);
    const compare =
      interval === 'year'
        ? { cents: version.monthly_cents, kind: 'monthly_price' as const }
        : running === undefined
          ? null
          : { cents: referenceCents(plan, 'month', Date.parse(running.starts_at)) ?? list, kind: 'regular_price' as const };
    return {
      interval,
      list_cents: list,
      display_per_month_cents: display,
      compare_at: compare,
      saving_percent: compare === null ? 0 : Math.max(0, Math.floor(100 * (1 - display / compare.cents))),
      months_free: interval === 'year' && version.annual_cents !== null ? Math.floor((12 * version.monthly_cents - version.annual_cents) / version.monthly_cents) : null,
      pay_now_cents: Math.round(list * factor),
      promotion:
        running === undefined
          ? null
          : {
              id: running.id,
              headline: running.headline,
              percent_off: running.percent_off,
              months: interval === 'month' ? running.months : null,
              ends_at: new Date(endOf(running)).toISOString(),
            },
      then:
        running === undefined
          ? null
          : interval === 'month'
            ? { cents: version.monthly_cents, interval: 'month', after: 'months', months: running.months }
            : { cents: list, interval: 'year', after: 'first_year', months: null },
    };
  };

  /**
   * Works out the public answer as it stands now.
   *
   * @param now The moment.
   * @returns The answer.
   */
  const preview = (now: number): OffersPreview => {
    const open = perks.filter((kept) => stateAt(kept.row, now) === 'running');
    const shown: PreviewPlan[] = plans
      .filter((plan) => plan.on_sale)
      .sort((a, b) => a.sort - b.sort || a.id.localeCompare(b.id))
      .flatMap((plan) => {
        const version = versionAt(plan, now);
        const month = version === undefined ? null : quote(plan, version, 'month', now);
        if (version === undefined || month === null) {
          return [];
        }
        return [
          {
            id: plan.id,
            name: plan.name,
            version: version.version,
            credits_per_month: version.credits,
            prices: { month, year: quote(plan, version, 'year', now) },
            examples: settings.showcase.flatMap((id) => {
              const model = models.find((candidate) => candidate.id === id);
              if (model === undefined) {
                return [];
              }
              const margin = context.marginOf(model.category === 'image' ? 'images' : 'videos');
              const perUnit = ((model.standard_job_usd / model.standard_job_units) * (1 + margin / 100)) / creditUsd;
              const count = Math.floor(version.credits / perUnit);
              const scale = 10 ** Math.max(0, String(count).length - 2);
              return [{ model: id, label: model.name, unit: model.unit, about: Math.floor(count / scale) * scale }];
            }),
            perks: open.filter((kept) => kept.row.plan_ids.includes(plan.id)).map((kept) => kept.row.id),
          },
        ];
      });
    const savings = INTERVALS.map((interval) =>
      Math.max(0, ...shown.map((plan) => plan.prices[interval]?.saving_percent ?? 0)),
    );
    let banner: OffersPreview['banner'] = null;
    for (const plan of shown) {
      for (const price of [plan.prices.month, plan.prices.year]) {
        if (price !== null && price.promotion !== null && (banner === null || price.saving_percent > banner.up_to_percent)) {
          banner = {
            promotion: price.promotion.id,
            headline: price.promotion.headline,
            up_to_percent: price.saving_percent,
            ends_at: price.promotion.ends_at,
          };
        }
      }
    }
    return {
      now: new Date(now).toISOString(),
      billing: true,
      default_interval: settings.default_interval,
      max_saving_percent: { month: savings[0] ?? 0, year: savings[1] ?? 0 },
      banner,
      plans: shown,
      perks: open.map((kept) => ({ id: kept.row.id, headline: kept.row.headline })),
    };
  };

  /**
   * Refuses a version's money as the control plane does: out of bounds, or under the cost floor
   * without acceptance.
   *
   * @param plan The plan, for the refusal's words.
   * @param number The version's number.
   * @param money The version's money.
   * @param accepted Whether a price under the floor was accepted.
   */
  const checkVersion = (
    plan: { name: string },
    number: number,
    money: { monthly_cents: number; annual_cents: number | null; credits: number },
    accepted: boolean | undefined,
  ): void => {
    refuse(versionProblem(money, creditUsd));
    checkFloor(belowCost(`${plan.name} v${String(number)}`, money, floor()), accepted);
  };

  /**
   * Makes a version's lookup keys and adds it to its plan.
   *
   * @param plan The plan.
   * @param money The version's money.
   * @param effective When it takes over.
   */
  const addVersion = (plan: AdminPlan, money: { monthly_cents: number; annual_cents: number | null; credits: number }, effective: number): void => {
    plan.versions.push({
      version: Math.max(0, ...plan.versions.map((version) => version.version)) + 1,
      monthly_cents: money.monthly_cents,
      annual_cents: money.annual_cents,
      credits: money.credits,
      effective_at: new Date(effective).toISOString(),
      stripe: { month: null, year: null },
      subscribers: 0,
    });
  };

  return {
    offers: (days) => {
      const now = Date.now();
      const since = context.periodStart(days);
      const annualRows = plans.flatMap((plan) =>
        plan.versions.filter((version) => version.annual_cents !== null).map((version) => ({ plan, version })),
      );
      return {
        days,
        now: new Date(now).toISOString(),
        migrated: true,
        credit_usd: creditUsd,
        cost_floor_usd_per_credit: floor(),
        plans: plans.map(planAnswer),
        promotions: promotions.map((kept) => promotionAnswer(kept, since)),
        perks: perks.map((kept) => perkAnswer(kept, since)),
        settings: structuredClone(settings),
        models: structuredClone(models),
        annual: {
          // Each annual subscriber is a few months into the year, with the rest of its months to come
          pending_credits: annualRows.reduce((sum, { version }) => sum + version.subscribers * version.credits * 8, 0),
          granted_credits: annualRows.reduce(
            (sum, { version }) => sum + version.subscribers * version.credits * Math.ceil((now - since) / (30 * DAY_MS)),
            0,
          ),
        },
        preview: preview(now),
      };
    },
    createPlan: (body) => {
      refuse(planProblem(body, plans));
      checkVersion(body, 1, body, body.accept_below_cost);
      const plan: AdminPlan = {
        id: body.id,
        name: body.name.trim(),
        blurb: body.blurb.trim(),
        featured: body.featured,
        sort: body.sort,
        on_sale: true,
        current_version: 1,
        versions: [],
        subscribers: { month: 0, year: 0 },
      };
      addVersion(plan, body, Date.now());
      plans.push(plan);
      return planAnswer(plan);
    },
    updatePlan: (id, body) => {
      const plan = planOf(id);
      refuse(detailsProblem(body));
      if (body.on_sale !== undefined && body.on_sale !== plan.on_sale) {
        refuse(onSaleProblem(body.on_sale, id, plans));
      }
      Object.assign(plan, {
        ...(body.name === undefined ? {} : { name: body.name.trim() }),
        ...(body.blurb === undefined ? {} : { blurb: body.blurb.trim() }),
        ...(body.featured === undefined ? {} : { featured: body.featured }),
        ...(body.sort === undefined ? {} : { sort: body.sort }),
        ...(body.on_sale === undefined ? {} : { on_sale: body.on_sale }),
      });
      return planAnswer(plan);
    },
    createVersion: (id, body) => {
      const plan = planOf(id);
      const now = Date.now();
      const effective = body.effective_at === undefined ? null : Date.parse(body.effective_at);
      refuse(effectiveProblem(effective, now));
      checkVersion(plan, Math.max(0, ...plan.versions.map((version) => version.version)) + 1, body, body.accept_below_cost);
      addVersion(plan, body, effective ?? now);
      return planAnswer(plan);
    },
    setAnnual: (id, number, body) => {
      const plan = planOf(id);
      const version = plan.versions.find((candidate) => candidate.version === number);
      if (version === undefined) {
        throw new AdminError(404, 'The control plane has no such version of that plan.');
      }
      if (version.annual_cents !== null) {
        throw new AdminError(409, `${plan.name} v${String(number)} has an annual price already; a new price is a new version.`);
      }
      checkVersion(plan, number, { ...version, annual_cents: body.annual_cents }, body.accept_below_cost);
      version.annual_cents = body.annual_cents;
      return planAnswer(plan);
    },
    deleteVersion: (id, number) => {
      const plan = planOf(id);
      const version = plan.versions.find((candidate) => candidate.version === number);
      if (version === undefined) {
        throw new AdminError(404, 'The control plane has no such version of that plan.');
      }
      if (Date.parse(version.effective_at) <= Date.now()) {
        throw new AdminError(409, 'A version in effect is never deleted: subscribers may be on it.');
      }
      plan.versions = plan.versions.filter((candidate) => candidate !== version);
    },
    createPromotion: (body) => {
      const now = Date.now();
      refuse(promotionProblem(body, plans, promotions.map((kept) => promotionAnswer(kept, 0)), now));
      const start = Date.parse(body.starts_at);
      const covered = plans.filter((plan) => (body.plan_ids === null ? plan.on_sale : body.plan_ids.includes(plan.id)));
      const lines = covered.flatMap((plan) => {
        const version = versionAt(plan, start) ?? versionAt(plan, now);
        return version === undefined
          ? []
          : belowCost(plan.name, version, floor(), { percent: body.percent_off, intervals: body.intervals });
      });
      checkFloor(lines, body.accept_below_cost);
      const id = crypto.randomUUID();
      const kept: KeptPromotion = {
        row: {
          id,
          name: body.name.trim(),
          headline: body.headline.trim(),
          percent_off: body.percent_off,
          intervals: [...body.intervals],
          months: body.months,
          plan_ids: body.plan_ids === null ? null : [...body.plan_ids],
          new_subscribers_only: body.new_subscribers_only,
          max_redemptions: body.max_redemptions,
          starts_at: new Date(start).toISOString(),
          ends_at: new Date(Date.parse(body.ends_at)).toISOString(),
          ended_at: null,
          accepted_below_cost: lines.length > 0,
          coupons: [],
        },
        redeemed: [],
      };
      promotions.push(kept);
      return promotionAnswer(kept, context.periodStart(WRITE_PERIOD));
    },
    updatePromotion: (id, body) => {
      const kept = promotionOf(id);
      refuse(editProblem(kept.row, body, Date.now(), 'promotion'));
      if (body.starts_at !== undefined || body.ends_at !== undefined) {
        const start = Date.parse(body.starts_at ?? kept.row.starts_at);
        const end = Date.parse(body.ends_at ?? kept.row.ends_at);
        refuse(
          // A moved window is held to the same neighbors as a new one
          (start !== Date.parse(kept.row.starts_at) || end !== Date.parse(kept.row.ends_at)) && stateAt(kept.row, Date.now()) === 'scheduled'
            ? promotionProblem(
                { ...kept.row, starts_at: new Date(start).toISOString(), ends_at: new Date(end).toISOString() },
                plans,
                promotions.filter((other) => other !== kept).map((other) => promotionAnswer(other, 0)),
                Date.now(),
              )
            : null,
        );
        kept.row.starts_at = new Date(start).toISOString();
        kept.row.ends_at = new Date(end).toISOString();
      }
      kept.row.name = body.name?.trim() ?? kept.row.name;
      kept.row.headline = body.headline?.trim() ?? kept.row.headline;
      return promotionAnswer(kept, context.periodStart(WRITE_PERIOD));
    },
    endPromotion: (id) => {
      const kept = promotionOf(id);
      if (stateAt(kept.row, Date.now()) === 'ended') {
        throw new AdminError(409, 'That promotion has ended already.');
      }
      kept.row.ended_at = new Date().toISOString();
      return promotionAnswer(kept, context.periodStart(WRITE_PERIOD));
    },
    createPerk: (body) => {
      refuse(perkProblem(body, plans, models, Date.now()));
      const model = models.find((candidate) => candidate.id === body.model);
      if (model === undefined) {
        throw new AdminError(400, 'No cost data for that model.');
      }
      const kept: KeptPerk = {
        row: {
          id: crypto.randomUUID(),
          name: body.name.trim(),
          headline: body.headline.trim(),
          model: model.id,
          model_label: model.name,
          endpoints: [...model.endpoints],
          unit: model.unit,
          plan_ids: [...body.plan_ids],
          new_subscribers_only: body.new_subscribers_only,
          days: body.days,
          day_cap: body.day_cap,
          period_cap: body.period_cap,
          starts_at: new Date(Date.parse(body.starts_at)).toISOString(),
          ends_at: new Date(Date.parse(body.ends_at)).toISOString(),
          ended_at: null,
        },
        used: [],
      };
      perks.push(kept);
      return perkAnswer(kept, context.periodStart(WRITE_PERIOD));
    },
    updatePerk: (id, body) => {
      const kept = perkOf(id);
      refuse(editProblem(kept.row, body, Date.now(), 'perk'));
      kept.row.starts_at = body.starts_at === undefined ? kept.row.starts_at : new Date(Date.parse(body.starts_at)).toISOString();
      kept.row.ends_at = body.ends_at === undefined ? kept.row.ends_at : new Date(Date.parse(body.ends_at)).toISOString();
      kept.row.name = body.name?.trim() ?? kept.row.name;
      kept.row.headline = body.headline?.trim() ?? kept.row.headline;
      return perkAnswer(kept, context.periodStart(WRITE_PERIOD));
    },
    endPerk: (id) => {
      const kept = perkOf(id);
      if (stateAt(kept.row, Date.now()) === 'ended') {
        throw new AdminError(409, 'That perk is switched off already.');
      }
      kept.row.ended_at = new Date().toISOString();
      return perkAnswer(kept, context.periodStart(WRITE_PERIOD));
    },
    saveOfferSettings: (body) => {
      if (body.showcase.length > MOST_SHOWCASE || new Set(body.showcase).size !== body.showcase.length) {
        throw new AdminError(400, `The showcase is at most ${String(MOST_SHOWCASE)} different models.`);
      }
      if (body.showcase.some((id) => !models.some((model) => model.id === id))) {
        throw new AdminError(400, 'No cost data for that model.');
      }
      settings = { showcase: [...body.showcase], default_interval: body.default_interval };
      return structuredClone(settings);
    },
    syncStripe: () => {
      const now = Date.now();
      const objects: StripeSyncObject[] = [];
      for (const plan of plans) {
        objects.push({ kind: 'product', key: `moody-plan-${plan.id}`, id: `moody-plan-${plan.id}`, ok: true, error: null });
        const version = versionAt(plan, now);
        if (version === undefined || !plan.on_sale) {
          continue;
        }
        for (const interval of INTERVALS) {
          if (listCents(version, interval) === null) {
            continue;
          }
          const key =
            version.version === 1 && interval === 'month'
              ? `moody-plan-${plan.id}-${String(version.monthly_cents)}-usd-month`
              : `moody-plan-${plan.id}-v${String(version.version)}-${interval}`;
          const id = version.stripe[interval] ?? `price_demo_${String(day(version.effective_at) + 100)}${plan.id}${interval}`;
          version.stripe[interval] = id;
          objects.push({ kind: 'price', key, id, ok: true, error: null });
        }
      }
      for (const kept of promotions.filter((candidate) => stateAt(candidate.row, now) === 'running')) {
        for (const interval of kept.row.intervals) {
          const id = `moody-promo-${kept.row.id.replaceAll('-', '').slice(0, 12)}-${interval}`;
          if (!kept.row.coupons.some((coupon) => coupon.id === id)) {
            kept.row.coupons.push({ interval, id });
          }
          objects.push({ kind: 'coupon', key: `${kept.row.name} · ${interval}`, id, ok: true, error: null });
        }
      }
      objects.push({ kind: 'portal', key: 'customer portal', id: 'bpc_demo_offers', ok: true, error: null });
      return objects;
    },
  };
}
