/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * What the studio says and decides about the person's ChatGPT plan wherever it shows: in the
 * Agent tab of Settings, in the model picker, and in a turn's footer.
 *
 * A connected plan adds its models to the agent's offer (provider `chatgpt`, identifiers
 * `chatgpt:<slug>`), which only Moody's own loop runs. The model picker lists them under a group of
 * their own whatever engine is chosen, and choosing one the engine does not run saves the model
 * and an engine that runs it in one change ({@link modelChoice}), so the person never has to know
 * that the engine decides which models are offered. A turn's `usage` says it ran on what the
 * person brought (`own_key`), and its model says which: the plan where the model is one of the
 * plan's, else their own Claude key ({@link ranOnPlan}). Every place that shows the plan in use
 * links to ChatGPT's own usage settings ({@link MANAGE_USAGE_URL}), where the plan's usage and its
 * limits are managed.
 * @module
 */
import {
  CHATGPT_MODEL_PREFIX,
  CHATGPT_PROVIDER,
  type AgentModel,
  type AgentModels,
  type SettingValue,
  type UsageData,
} from '../lib/api';
import { AGENT_LOOP_SETTING, AGENT_MODEL_SETTING } from '../lib/catalog';

/** ChatGPT's page where the person reviews their plan's usage and changes its limits. */
export const MANAGE_USAGE_URL = 'https://chatgpt.com/settings/usage';

/** What the model picker calls the group of the plan's models. */
export const PLAN_GROUP_LABEL = 'ChatGPT plan';

/** Who the model picker says serves a model of the plan. */
export const PLAN_PROVIDER_LABEL = 'ChatGPT';

/** What a model of the plan says where other models say what they cost. */
export const PLAN_PRICE_TEXT = 'Included in your ChatGPT plan';

/**
 * Whether a model is one of the person's ChatGPT plan's.
 *
 * @param model The model.
 * @returns `true` for a model of the plan.
 */
export function isPlanModel(model: AgentModel): boolean {
  return model.provider === CHATGPT_PROVIDER;
}

/**
 * Whether a model, by its identifier alone, is one of the person's ChatGPT plan's, as a turn's
 * `usage` and a saved setting name it.
 *
 * @param id The model's identifier.
 * @returns `true` for an identifier of the plan's.
 */
export function isPlanModelId(id: string): boolean {
  return id.startsWith(CHATGPT_MODEL_PREFIX);
}

/**
 * Whether a turn ran on the person's ChatGPT plan rather than on their own Claude key or credits.
 *
 * @param usage What the turn cost.
 * @returns `true` where it ran on what the person brought with a model of the plan.
 */
export function ranOnPlan(usage: Pick<UsageData, 'own_key' | 'model'>): boolean {
  return usage.own_key === true && typeof usage.model === 'string' && isPlanModelId(usage.model);
}

/**
 * The models the picker lists for an engine: those it runs, and the plan's whatever it is, since
 * choosing one of those moves the engine with it ({@link modelChoice}).
 *
 * @param offer What the control plane offers.
 * @param loop The engine chosen, by its setting's value.
 * @returns The models, in the control plane's order.
 */
export function listedModels(offer: AgentModels, loop: string): AgentModel[] {
  return offer.models.filter((model) => model.loops.includes(loop) || isPlanModel(model));
}

/**
 * The settings that choosing a model saves: the model, and, where the engine chosen does not run
 * it, the first engine the control plane offers that does, so one choice is enough.
 *
 * @param offer What the control plane offers.
 * @param loop The engine chosen, by its setting's value.
 * @param id The model chosen, or the empty string for the deployment's default.
 * @returns The settings to save, by id.
 */
export function modelChoice(offer: AgentModels, loop: string, id: string): Record<string, SettingValue> {
  const model = offer.models.find((candidate) => candidate.id === id);
  const home =
    model === undefined || model.loops.includes(loop)
      ? undefined
      : offer.loops.find((candidate) => model.loops.includes(candidate.value));
  return home === undefined
    ? { [AGENT_MODEL_SETTING]: id }
    : { [AGENT_MODEL_SETTING]: id, [AGENT_LOOP_SETTING]: home.value };
}
