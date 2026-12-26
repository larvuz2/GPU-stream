/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * What the Ads panel and the dashboard ask of Moody, as the person would type it.
 *
 * Nothing on the page changes an ad platform: every action is one of these messages, sent in the
 * chat, where the agent carries it out and asks before each change. So each names all the agent
 * needs to find the thing meant (a campaign's name, its identifier, its platform, and its ad
 * account), and each that leads to a change says to ask first. A name comes from the platform, where
 * anyone with the account can write it, so it is quoted on one line and cannot close its own quotes.
 * @module
 */
import type { AdCampaign, AdsPlan } from '../../lib/adsDepartment';
import type { AdAccount } from '../../lib/api';
import { findAdPlatform } from '../../lib/catalog';
import { adName } from '../adConnect';
import { METRIC_NAMES, moneyText } from './figures';

/** What a campaign's new budget is counted by. */
export type BudgetSpan = 'day' | 'total';

/**
 * Names an ad platform.
 *
 * @param platform The platform's identifier.
 * @returns The catalog's name, or the identifier for one it does not list.
 */
export function platformName(platform: string): string {
  return findAdPlatform(platform)?.name ?? platform;
}

/**
 * Quotes words that came from a platform, which the Growth requests do too.
 *
 * @param words The words.
 * @returns Them on one line between quotes, any quote inside made single.
 */
export function quoted(words: string): string {
  return `"${words.replace(/\s+/g, ' ').trim().replaceAll('"', "'")}"`;
}

/**
 * Names a campaign so the agent finds the one meant.
 *
 * @param campaign The campaign.
 * @returns Its name, its identifier, its platform, and its account.
 */
function campaignText(campaign: AdCampaign): string {
  return `the campaign ${quoted(campaign.name)} (campaign ${campaign.campaign} on ${platformName(campaign.platform)}, ad account ${campaign.account})`;
}

/**
 * Names the project's ad accounts.
 *
 * @param accounts The accounts.
 * @returns Them as a sentence that follows another, or the empty string for none.
 */
function accountsText(accounts: readonly AdAccount[]): string {
  const named = accounts.map(
    (account) => `${quoted(adName(account))} (${platformName(account.platform)}, ad account ${account.external_id})`,
  );
  return named.length === 0 ? '' : ` Accounts: ${named.join('; ')}.`;
}

/**
 * Asks for the figures to be read again.
 *
 * @param accounts The project's ad accounts.
 * @returns The message.
 */
export function refreshRequest(accounts: readonly AdAccount[]): string {
  return `Read the latest ads figures and keep the reading, so the dashboard shows it. Tell me in a few lines what moved since the last one. Change nothing on the ad platforms.${accountsText(accounts)}`;
}

/**
 * Asks for the ads to be reviewed against the plan.
 *
 * @param plan The plan, or `null` where none is set.
 * @param accounts The project's ad accounts.
 * @returns The message.
 */
export function reviewRequest(plan: AdsPlan | null, accounts: readonly AdAccount[]): string {
  const [first] = plan?.kpis ?? [];
  const against =
    plan === null
      ? 'There is no ads plan yet, so ask me for the objective and the budget first.'
      : `Hold them against the plan: ${quoted(plan.objective)}, ${moneyText(plan.budget, plan.currency)} ${plan.currency} a ${plan.period}${first === undefined ? '' : `, judged by ${METRIC_NAMES[first].toLowerCase()}`}.`;
  return `Review my ads with me. ${against} Tell me what works and what does not, then propose the changes you would make, each with its reason. Ask me before you make any of them.${accountsText(accounts)}`;
}

/**
 * Asks for the plan to be settled.
 *
 * @param accounts The project's ad accounts.
 * @returns The message.
 */
export function setUpRequest(accounts: readonly AdAccount[]): string {
  return `Set up the ads plan for this project with me. Ask me what the ads are for, the budget and whether it is for each week or each month, which figures to judge it by, and what to avoid. Then show me the plan to approve before you save it.${accountsText(accounts)}`;
}

/**
 * Asks for a campaign to be paused.
 *
 * @param campaign The campaign.
 * @returns The message.
 */
export function pauseRequest(campaign: AdCampaign): string {
  return `Pause ${campaignText(campaign)}. Ask me to approve it before you change anything.`;
}

/**
 * Asks for a paused campaign to run again.
 *
 * @param campaign The campaign.
 * @returns The message.
 */
export function resumeRequest(campaign: AdCampaign): string {
  return `Resume ${campaignText(campaign)}. Tell me its current budget, and ask me to approve it before you change anything.`;
}

/**
 * Asks for a campaign's budget to be changed.
 *
 * @param campaign The campaign.
 * @param amount The new budget, in the campaign's currency.
 * @param span Whether that is for each day or for the campaign's whole run.
 * @returns The message.
 */
export function budgetRequest(campaign: AdCampaign, amount: number, span: BudgetSpan): string {
  const money = `${moneyText(amount, campaign.currency)}${campaign.currency === '' ? '' : ` ${campaign.currency}`}`;
  return `Change the budget of ${campaignText(campaign)} to ${money} ${span === 'day' ? 'a day' : 'in total'}. Tell me its current budget, and ask me to approve it before you change anything.`;
}
