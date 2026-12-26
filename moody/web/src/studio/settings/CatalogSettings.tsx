/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * The catalog's settings of one tab of Settings, each drawn by its kind.
 *
 * A setting is data (`Setting` in `lib/catalog.ts`): its label, a line of help, and its kind,
 * which picks the control from {@link CONTROLS}: a switch for a `toggle`, one of its options for a
 * `choice`, and a searchable list of models for a `model` or a `media_model`. So a setting added
 * to the catalog is drawn with no code here, and a kind this page does not know yet is left out,
 * since a control that cannot hold its value would only mislead.
 *
 * The agent's engine and model are settings too, but what they offer is the control plane's
 * rather than the catalog's: which loops the deployment allows and which providers it has a key
 * for (`AgentChoices`, read from `GET /v1/agent/models`). So the engine's choice is drawn by a
 * control of its own ({@link OWN_CONTROLS}) that offers only the loops the control plane returns,
 * and the model's list holds only the models that engine runs (`AgentEngine.tsx`). The model
 * follows the engine as the person changes it, before the control plane has taken the change,
 * which is why every control is handed the values of the whole tab as they are shown. A control
 * may also save other settings with its own in one change (`onChangeSettings`), as choosing a
 * model the engine does not run saves an engine that runs it.
 *
 * The video and image models are the control plane's too (`MediaChoices`, `MediaModel.tsx`).
 *
 * A change is saved at once, with no button: the control shows the new value while the control
 * plane takes it, and goes back to the value that applies where it refuses, with its refusal
 * shown under the setting in its own words. The value shown is always the control plane's
 * (`Me.settings`), never one this page only assumed.
 * @module
 */
import { useId, useState, type ComponentType } from 'react';
import type { SettingValue } from '../../lib/api';
import { AGENT_LOOP_SETTING, type Setting } from '../../lib/catalog';
import { ErrorNotice } from '../Notice';
import type { AgentChoices, MediaChoices } from '../useAccount';
import { EngineControl, ModelControl } from './AgentEngine';
import { MediaModelControl } from './MediaModel';

/** Props of a setting's control. */
export interface ControlProps {
  /** The setting. */
  setting: Setting;
  /** The value shown. */
  value: SettingValue;
  /** Whether a change is being saved. */
  busy: boolean;
  /** Saves a new value. */
  onChange: (value: SettingValue) => void;
  /**
   * Saves new values of this setting and of others of the tab, by id, in one change; the refusal
   * of it is shown under this setting.
   */
  onChangeSettings: (values: Readonly<Record<string, SettingValue>>) => void;
  /**
   * The value shown of every setting of the tab, by id, for a control whose offer depends on
   * another setting's value, as the model's does on the engine's.
   */
  shown: Readonly<Record<string, SettingValue>>;
  /** What the control plane offers the agent to run on, on the tab that chooses it; `null` elsewhere. */
  agent: AgentChoices | null;
  /** The models videos and pictures can be made with, on the tab that chooses them; `null` elsewhere. */
  media: MediaChoices | null;
}

/**
 * Renders a setting that is on or off: its label and help, and a switch.
 *
 * @param props The component's props.
 * @returns The setting.
 */
function Toggle({ setting, value, busy, onChange }: ControlProps) {
  const labelId = useId();
  const helpId = useId();
  const on = value === true;
  return (
    <div className="flex items-start gap-4">
      <div className="min-w-0 flex-1">
        <p id={labelId} className="text-sm font-medium">
          {setting.label}
        </p>
        <p id={helpId} className="mt-1 text-sm leading-relaxed text-muted">
          {setting.help}
        </p>
      </div>
      <button
        type="button"
        role="switch"
        className="switch"
        aria-checked={on}
        aria-labelledby={labelId}
        aria-describedby={helpId}
        aria-busy={busy}
        onClick={() => {
          if (!busy) {
            onChange(!on);
          }
        }}
      >
        <span className="switch-knob" aria-hidden="true" />
      </button>
    </div>
  );
}

/**
 * Renders a setting that is one of a few options: its label and help, and the options to choose
 * from.
 *
 * @param props The component's props.
 * @returns The setting.
 */
function Choice({ setting, value, busy, onChange }: ControlProps) {
  const helpId = useId();
  return (
    <fieldset aria-describedby={helpId} aria-busy={busy}>
      <legend className="text-sm font-medium">{setting.label}</legend>
      <p id={helpId} className="mt-1 text-sm leading-relaxed text-muted">
        {setting.help}
      </p>
      <div className="mt-3 flex flex-wrap gap-2">
        {(setting.options ?? []).map((option) => (
          <label key={option.value} className="chip cursor-pointer">
            <input
              type="radio"
              className="sr-only"
              name={setting.id}
              value={option.value}
              checked={value === option.value}
              onChange={() => {
                if (!busy) {
                  onChange(option.value);
                }
              }}
            />
            {option.label}
          </label>
        ))}
      </div>
    </fieldset>
  );
}

/** The control each kind of setting is drawn with. */
const CONTROLS: Readonly<Record<string, ComponentType<ControlProps>>> = {
  toggle: Toggle,
  choice: Choice,
  model: ModelControl,
  media_model: MediaModelControl,
};

/** The settings drawn by a control of their own rather than their kind's, by id: the agent's engine. */
const OWN_CONTROLS: Readonly<Record<string, ComponentType<ControlProps>>> = {
  [AGENT_LOOP_SETTING]: EngineControl,
};

/**
 * The control a setting is drawn with.
 *
 * @param setting The setting.
 * @returns Its own control or its kind's, or `undefined` for a kind this page does not know.
 */
function controlOf(setting: Setting): ComponentType<ControlProps> | undefined {
  if (Object.hasOwn(OWN_CONTROLS, setting.id)) {
    return OWN_CONTROLS[setting.id];
  }
  return Object.hasOwn(CONTROLS, setting.kind) ? CONTROLS[setting.kind] : undefined;
}

/**
 * Leaves some settings out of a record kept by setting.
 *
 * @param record The record.
 * @param ids The settings.
 * @returns A copy without them.
 */
function without<T>(record: Readonly<Record<string, T>>, ids: readonly string[]): Record<string, T> {
  return Object.fromEntries(Object.entries(record).filter(([key]) => !ids.includes(key)));
}

/** Props of {@link CatalogSettings}. */
interface CatalogSettingsProps {
  /** The settings to draw, in order. */
  settings: readonly Setting[];
  /** The values that apply, by setting; `undefined` until the account has loaded. */
  values: Readonly<Record<string, SettingValue>> | undefined;
  /**
   * Saves new values of settings, by id, in one change. Rejects with an `ApiError`, 400 for one the
   * control plane refuses, in which case none of them changed.
   */
  onChange: (values: Readonly<Record<string, SettingValue>>) => Promise<void>;
  /** What the control plane offers the agent to run on, on the tab that chooses it. */
  agent?: AgentChoices | null;
  /** The models videos and pictures can be made with, on the tab that chooses them. */
  media?: MediaChoices | null;
}

/**
 * Renders the settings of a tab, and saves each change of one at once.
 *
 * @param props The component's props.
 * @returns The settings, each with the control plane's refusal under it where its last change was
 *   refused, or a placeholder of their size while the account loads.
 */
export function CatalogSettings({ settings, values, onChange, agent = null, media = null }: CatalogSettingsProps) {
  // The values being saved, by setting, which the controls show until the control plane has answered.
  const [saving, setSaving] = useState<Readonly<Record<string, SettingValue>>>({});
  const [errors, setErrors] = useState<Readonly<Record<string, unknown>>>({});
  if (values === undefined) {
    return <div className="h-16 animate-pulse rounded-xl bg-white/[0.04]" aria-label="Loading your settings" />;
  }
  const shown: Readonly<Record<string, SettingValue>> = {
    ...Object.fromEntries(settings.map((setting) => [setting.id, values[setting.id] ?? setting.default])),
    ...saving,
  };

  /**
   * Saves new values of settings in one change.
   *
   * @param id The setting whose control made the change, under which a refusal is shown.
   * @param next The values, by setting.
   */
  async function change(id: string, next: Readonly<Record<string, SettingValue>>): Promise<void> {
    const ids = Object.keys(next);
    setSaving((previous) => ({ ...previous, ...next }));
    setErrors((previous) => without(previous, [id, ...ids]));
    try {
      await onChange(next);
    } catch (failure) {
      setErrors((previous) => ({ ...previous, [id]: failure }));
    } finally {
      setSaving((previous) => without(previous, ids));
    }
  }

  return (
    <ul className="settings-rows">
      {settings.map((setting) => {
        const Control = controlOf(setting);
        const error = Object.hasOwn(errors, setting.id) ? errors[setting.id] : null;
        return Control === undefined ? null : (
          <li key={setting.id} data-setting={setting.id}>
            <Control
              setting={setting}
              value={shown[setting.id] ?? setting.default}
              busy={Object.hasOwn(saving, setting.id)}
              onChange={(next) => {
                void change(setting.id, { [setting.id]: next });
              }}
              onChangeSettings={(next) => {
                void change(setting.id, next);
              }}
              shown={shown}
              agent={agent}
              media={media}
            />
            {error === null || error === undefined ? null : (
              <div className="mt-3">
                <ErrorNotice error={error} />
              </div>
            )}
          </li>
        );
      })}
    </ul>
  );
}
