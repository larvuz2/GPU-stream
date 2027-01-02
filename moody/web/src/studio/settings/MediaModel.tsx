/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * The video model and the image model, as the Models tab of Settings offers them.
 *
 * Both are the catalog's settings (`video_model`, `image_model`, of kind `media_model`), saved as
 * the others are, but the models on offer are the control plane's (`MediaChoices`, read from
 * `GET /v1/media/models` as the tab first shows). Each is chosen from a list under a search box
 * that behaves as the Agent tab's does (`pickerList.ts`): "Default", Moody's own choice, first
 * (kept as the empty string, so the account follows Moody where its default moves), then the
 * featured models, then the rest, newest first. A row names the model, the lab that makes it, and a
 * few words on what sets it apart; the search matches the name and the lab. The list opens with
 * the chosen row in view.
 *
 * A saved model the list no longer holds is not rewritten here, since the control plane already
 * uses the default for it: a notice over the list says so.
 * @module
 */
import { useEffect, useId, useRef, useState } from 'react';
import { Check } from 'lucide-react';
import type { MediaList, MediaModel } from '../../lib/api';
import { mediaKind } from '../../lib/catalog';
import { describeError } from '../messages';
import { Notice } from '../Notice';
import type { ControlProps } from './CatalogSettings';
import { SettingHead } from './parts';
import { PickerSearch } from './PickerSearch';
import { holds, searchWords, usePickerList } from './pickerList';

/** The value of the setting that leaves the choice to Moody. */
const DEFAULT_MODEL = '';

/**
 * Renders the choice of the video or the image model: its label and help, and the list to choose
 * from once the control plane has said what it offers.
 *
 * @param props The component's props.
 * @returns The setting, or nothing where no control plane is connected.
 */
export function MediaModelControl({ setting, value, busy, onChange, media }: ControlProps) {
  const labelId = useId();
  const helpId = useId();
  const load = media?.load;
  const kind = mediaKind(setting);
  useEffect(() => {
    load?.();
  }, [load]);
  if (media === null || media.availability === 'offline' || kind === undefined) {
    return null;
  }
  const head = <SettingHead label={setting.label} help={setting.help} labelId={labelId} helpId={helpId} />;
  if (media.offer === null) {
    return (
      <div>
        {head}
        {media.availability === 'missing' ? (
          <p className="mt-3 text-sm text-faint">There is no choice of model here yet.</p>
        ) : media.availability === 'failed' ? (
          <div className="mt-3">
            <Notice
              tone="bad"
              action={
                <button type="button" className="btn btn-ghost btn-sm" onClick={media.reload}>
                  Try again
                </button>
              }
            >
              {describeError(media.error)}
            </Notice>
          </div>
        ) : (
          <div
            className="mt-3 h-64 animate-pulse rounded-xl bg-white/[0.04]"
            role="status"
            aria-label={`Loading the ${kind} models`}
          />
        )}
      </div>
    );
  }
  return (
    <div>
      {head}
      <MediaPicker
        labelId={labelId}
        helpId={helpId}
        searchLabel={`Search ${kind} models`}
        value={typeof value === 'string' ? value : DEFAULT_MODEL}
        busy={busy}
        offer={media.offer[kind]}
        onChange={onChange}
      />
    </div>
  );
}

/** Props of {@link MediaPicker}. */
interface MediaPickerProps {
  /** The `id` of the setting's label, which names the list. */
  labelId: string;
  /** The `id` of the setting's help, which describes it. */
  helpId: string;
  /** The search box's name. */
  searchLabel: string;
  /** The model saved, by its id, or the empty string for the default. */
  value: string;
  /** Whether a change is being saved. */
  busy: boolean;
  /** The models on offer. */
  offer: MediaList;
  /** Saves another model. */
  onChange: (value: string) => void;
}

/**
 * The text a model is found by: its name and the lab that makes it.
 *
 * @param model The model.
 * @returns The text.
 */
function searchText(model: MediaModel): string {
  return `${model.name} ${model.by}`;
}

/**
 * Renders the search box, the notice of a saved model no longer offered, and the list.
 *
 * @param props The component's props.
 * @returns The picker.
 */
function MediaPicker({ labelId, helpId, searchLabel, value, busy, offer, onChange }: MediaPickerProps) {
  const [query, setQuery] = useState('');
  const scroller = useRef<HTMLDivElement>(null);
  const groupId = useId();
  const words = searchWords(query);
  const fallback = offer.models.find((model) => model.id === offer.default);
  const defaultLabel = fallback === undefined ? 'Default' : `Default (${fallback.name})`;
  const defaultShown = holds(`default ${defaultLabel} ${fallback === undefined ? '' : searchText(fallback)}`, words);
  const found = offer.models.filter((model) => holds(searchText(model), words));
  const groups = [
    { key: 'featured', label: 'Featured', models: found.filter((model) => model.featured) },
    { key: 'more', label: 'More models', models: found.filter((model) => !model.featured) },
  ].filter((group) => group.models.length > 0);
  const options = [
    ...(defaultShown ? [DEFAULT_MODEL] : []),
    ...groups.flatMap((group) => group.models.map((model) => model.id)),
  ];
  const gone = value !== DEFAULT_MODEL && !offer.models.some((model) => model.id === value);

  /**
   * Saves a model, unless it is the one saved or a change is still being saved.
   *
   * @param id The model, or the empty string for the default.
   */
  function choose(id: string): void {
    if (!busy && id !== value) {
      onChange(id);
    }
  }

  const { search, stop, setFocused, keep, element, onListKey, onSearchKey } = usePickerList(options, value, choose);
  // The row to bring into view as the list first shows; later choices leave the list where it is.
  const opened = useRef({ element, value });

  useEffect(() => {
    // A frame later, since the dialog opens after its content has mounted and nothing has a size before.
    const frame = requestAnimationFrame(() => {
      const box = scroller.current;
      const row = opened.current.element(opened.current.value);
      if (box !== null && row !== undefined) {
        const offset = row.getBoundingClientRect().top - box.getBoundingClientRect().top;
        box.scrollTop += offset - (box.clientHeight - row.offsetHeight) / 2;
      }
    });
    return () => {
      cancelAnimationFrame(frame);
    };
  }, []);

  /**
   * Renders one row of the list: a mark while it is the one saved, its name and lab, and its note.
   *
   * @param id The row's model, or the empty string for the default.
   * @param label What the row calls it.
   * @param model The model whose lab and note the row shows, or `undefined` for none described.
   * @returns The option.
   */
  const row = (id: string, label: string, model: MediaModel | undefined) => (
    <div
      key={id}
      ref={(node) => {
        keep(id, node);
      }}
      role="option"
      className="model-row"
      aria-selected={id === value}
      aria-disabled={busy}
      aria-label={[label, model?.by, model?.note].filter((part) => part !== undefined && part !== '').join(', ')}
      tabIndex={id === stop ? 0 : -1}
      onFocus={() => {
        setFocused(id);
      }}
      onClick={() => {
        setFocused(id);
        choose(id);
      }}
    >
      <span className="model-mark" aria-hidden="true">
        {id === value ? <Check /> : null}
      </span>
      <span className="model-name" aria-hidden="true">
        <span className="model-label">{label}</span>
        {model === undefined || model.by === '' ? null : <span className="model-provider">{model.by}</span>}
      </span>
      {model === undefined || model.note === '' ? null : (
        <span className="model-note" aria-hidden="true">
          {model.note}
        </span>
      )}
    </div>
  );

  return (
    <>
      {gone ? (
        <div className="mt-3">
          <Notice tone="warn">
            Your saved model is not offered here now, so Moody uses{' '}
            {fallback === undefined ? 'the default' : `${fallback.name}, the default`}.
          </Notice>
        </div>
      ) : null}
      <PickerSearch ref={search} label={searchLabel} query={query} onQuery={setQuery} onKeyDown={onSearchKey} />
      <div ref={scroller} className="model-list model-media thin-scroll mt-2">
        <div
          role="listbox"
          aria-labelledby={labelId}
          aria-describedby={helpId}
          aria-busy={busy}
          className="py-1.5"
          onKeyDown={onListKey}
        >
          {defaultShown ? row(DEFAULT_MODEL, defaultLabel, fallback) : null}
          {groups.map((group) => (
            <div key={group.key} role="group" aria-labelledby={`${groupId}-${group.key}`}>
              <div id={`${groupId}-${group.key}`} role="presentation" className="model-group">
                {group.label}
              </div>
              {group.models.map((model) => row(model.id, model.name, model))}
            </div>
          ))}
        </div>
        {options.length === 0 ? (
          <p className="px-3.5 pb-3 text-sm text-faint">No model matches “{query.trim()}”.</p>
        ) : null}
      </div>
      <p className="sr-only" role="status">
        {words.length === 0 ? '' : `${options.length} ${options.length === 1 ? 'model matches' : 'models match'}`}
      </p>
    </>
  );
}
