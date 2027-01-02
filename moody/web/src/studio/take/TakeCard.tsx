/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * A take card: a video, or the shots of one sequence, shown before anything is made, which the
 * person approves with Generate (a `ui` event of kind `take`, which `show_take` in
 * `moody/control/agent.py` writes).
 *
 * The card opens folded, every time and also as the log is read back, on what a person needs to
 * press Generate with their eyes open: the look in one row (`TakeLook.tsx`: a small picture, its
 * name, and Change), what is seen in at most three short lines with their seconds (`shotLines` in
 * `take.ts`), a row of small squares of the pictures the video is made from (`madeFrom`; each opens
 * in the studio's viewer, whose arrows move through the row), one sentence of the length and the
 * model (`madeLine`: "A 43-second video in 9 shots, made with Kling 4.5 draft.") with how long that
 * takes, and two controls: Generate, with its price in credits, and View details. It fits a phone
 * without scrolling past most of the screen.
 *
 * The look arrives chosen: their words, the project's, a reference they gave, else the one the
 * agent recommends. The takes are written in it, so another cannot be swapped into the words: a
 * pick of another turns the button into "Update the take", which sends it to the agent to write
 * them again (`{ action: 'revise', takes, look }`), and Generate comes back with the card that
 * follows. Picking the first one again brings Generate back. No look goes ahead on a countdown,
 * and nothing is generated without the press.
 *
 * View details unfolds it in place. Each take then shows what it makes (length, model, frame, and
 * resolution, each model bringing its own, and no control where it leaves no choice), how long it
 * takes, which follows each of those as it is changed, and its price in credits, the library
 * entries it names as small square pictures each with its tag and nothing more (a press opens the
 * studio's viewer), its time as a bar drawn to scale, then its two halves. The general part,
 * folded: who each reference picture is, its note edited in place, and the standing paragraphs
 * every take keeps (look, staging, lighting, camera, acting, continuity, music, and what to avoid).
 * Then shot by shot, as a list or, under "As text", as one text to write or paste whole
 * (`shotsText` and `readShots`). In the list a shot is closed on its number, its time, the start of
 * what happens, and a line each of its camera and sound, so a take of fifteen long shots is read at
 * a glance; a press opens it on its time and its five parts (`BEAT_PARTS`), each under a plain
 * label and edited in place, with the shot moved earlier or later, a shot added after it, or the
 * shot removed, and one control opens or closes them all. Below them the exact prompt it would be
 * sent as, in full view with a button that copies the whole of it and its length in characters,
 * since the card is where the person reads the prompt. Undo walks back through every edit.
 *
 * The roles the references play are not edited here: the answer carries each as the card received
 * it, so what the control plane reads (`takes.read_answer`) is the same as when the card edited
 * them. A text that does not read as shots, a shot that says nothing of what happens, or a timeline
 * with a gap says why in place of the price, and Generate waits for it.
 *
 * A film take that is long to make comes with a fast first version the person can see their film
 * move in before they wait for it (`takes.fast_first`), in one line with one button, folded as
 * unfolded. Where one take holds it, the button switches the take to the fast model on the card:
 * that is the Model control's own edit, so Undo and that control take it back, the wait and the
 * price follow it, and Generate makes it with no turn of the agent between. Where it needs more
 * takes than the card has, or leaves out something the take uses, the takes are the agent's to
 * write, and the button sends that request as "Ask for changes" would.
 *
 * The prompt, the price, and the wait are the control plane's, never the page's: the card shows what the
 * agent wrote until the person changes something, then asks for the take as it stands
 * ({@link TakeServices.preview}), which assembles and prices it the way the generation will. A take
 * the control plane would refuse says why instead, and Generate waits for it.
 *
 * Generate locks the card in with the takes as the person left them and the ones they approve
 * (`{ action: 'generate', takes, approve }`); the control plane makes a video only from an approved
 * take as it stands. "Ask for changes" sends what to change in words (`{ action: 'revise', takes,
 * note }`), and the agent shows the takes again. A card locked in stays as the record of what was
 * made, folded on what it was answered with, with Generate again, which sends the same answer
 * once more.
 *
 * What the person changed and has not sent is kept in this browser under the card, as every card's
 * is, so a reload loses nothing.
 * @module
 */
import {
  lazy,
  Suspense,
  useCallback,
  useEffect,
  useId,
  useLayoutEffect,
  useMemo,
  useRef,
  useState,
  type ReactNode,
} from "react";
import {
  ArrowDown,
  ArrowUp,
  Check,
  ChevronDown,
  Lock,
  MessageSquare,
  Plus,
  Redo2,
  RotateCcw,
  Trash2,
  Undo2,
  Zap,
} from "lucide-react";
import {
  cardMedia,
  type Asset,
  type Media,
  type ShownTake,
  type TakeBeat,
  type TakeFields,
  type TakeModel,
  type TakePreview,
  type TakeReference,
  type TakeStanding,
  type UiData,
  type UiMedia,
} from "../../lib/api";
import { chargeText } from "../../lib/format";
import { arrayOf, isRecord } from "../../lib/narrow";
import { AssetThumb, Square } from "../AssetThumb";
import { readPreference, writePreference } from "../hooks";
import {
  entryCover,
  entryKind,
  filePicture,
  fileKind,
  type FileKind,
} from "../kinds";
import { useSending } from "../ui/hooks";
import { describeError } from "../messages";
import { CopyButton } from "../rich/BlockFrame";
import { useViewer } from "../viewer/context";
import { viewerItems } from "../viewer/items";
import { Viewable } from "../viewer/Viewable";
import type { Locked } from "../transcript";
import { useTakeServices } from "./context";
import {
  addReference,
  addShot,
  askFastWords,
  BEAT_PARTS,
  canAddShot,
  choiceWords,
  entryTagged,
  fastFirst,
  fastWords,
  fieldsOf,
  historyOf,
  isTakeFields,
  madeFrom,
  madeLine,
  moveShot,
  namedTags,
  paragraphOf,
  pickable,
  pushed,
  readAnswer,
  readShots,
  redone,
  removeShot,
  sameLook,
  secondsSaid,
  setCut,
  setDuration,
  setModel,
  setPart,
  shotLines,
  shownChoice,
  shotsText,
  timelineProblem,
  undone,
  waitLine,
  waitText,
  type FastOffer,
  type History,
  type LookChoice,
} from "./take";
import "./take.css";
import type { Attaching } from "../useAttachments";

/** The look row, loaded with the style library the first time a card shows a look. */
const TakeLook = lazy(() => import("./TakeLook"));

/** How long the card waits after an edit before asking for the take's prompt and price, in milliseconds. */
const PREVIEW_DELAY_MS = 400;

/** What a reference's square shows, and what the viewer opens from it. */
interface Pictured {
  /** The entry's name, which the viewer captions the file with. */
  name: string;
  /** Its small picture, never the file itself, or `null` for none. */
  thumb: string | null;
  /** What it is, whose icon stands in where it has no small picture. */
  kind: FileKind;
  /** The file the viewer opens, or `null` for an entry with none it can show. */
  file: Media | null;
}

/**
 * A take's text as the person last typed it, which stands while the take's beats are the ones it
 * read as: an undo, a new length, or an edit in the list writes the beats anew, and the text follows.
 */
interface Draft {
  /** The words, as typed. */
  text: string;
  /** The beats it stands for, as JSON. */
  beats: string;
  /** Why it does not read as shots, or `null`. */
  problem: string | null;
}

/** What an empty standing paragraph with no house default asks for, by its key. */
const PARAGRAPH_HINTS: Readonly<Record<string, string>> = {
  staging:
    "The place as a map: who is left and right, what stands where, and where the light comes from.",
  lighting:
    "Every light: where it is, how warm, how hard or soft, what it falls on, and how it changes.",
  music: "The score, second by second. Left empty, there is no music.",
};

/** Props of {@link TakeCard}. */
export interface TakeCardProps {
  /** The `ui` event's data, of kind `take`. */
  ui: UiData;
  /** What the card's changes not yet sent are kept under in this browser. */
  remember: string;
  /** What the person locked in, or `null`. */
  locked: Locked | null;
  /** Whether the card can be answered now. */
  live: boolean;
  /** Whether a card locked in can send its answer again now (Generate again). */
  again: boolean;
  /**
   * Locks the card in, or sends its answer again.
   *
   * @param value The answer.
   * @param attached Whether the files being attached to the next message go with it.
   */
  onSubmit: (value: unknown, attached?: boolean) => void;
  /** The files being attached to the next message, which a style of their own takes a picture from. */
  attachments?: Attaching | null;
}

/** Checks a value into takes, as a card keeps them and an answer carries them. */
const isTakes = arrayOf(isTakeFields);

/**
 * The takes a locked-in answer carried, where it carried the card's own.
 *
 * @param value What the card was locked in with.
 * @param shown The takes the card showed.
 * @returns The takes as the person left them, or `null`.
 */
function lockedTakes(
  value: unknown,
  shown: readonly ShownTake[],
): TakeFields[] | null {
  if (!isRecord(value) || !isTakes(value.takes)) {
    return null;
  }
  const ids = new Set(shown.map((take) => take.take_id));
  return value.takes.every((take) => ids.has(take.take_id))
    ? value.takes
    : null;
}

/**
 * What a reference's square is of: the card's file under its tag, else what its role is.
 *
 * @param reference The reference.
 * @param file The file the card carries under its tag, if any.
 * @returns What its square shows.
 */
function picturedOf(
  reference: TakeReference,
  file: UiMedia | undefined,
): Pictured {
  const media = file === undefined ? null : cardMedia(file);
  const kind: FileKind =
    media !== null
      ? fileKind(media)
      : file?.kind === "model"
        ? "model"
        : reference.role === "voice"
          ? "audio"
          : "image";
  return {
    name: reference.name ?? reference.tag,
    thumb: file?.thumb_url ?? null,
    kind,
    file: media,
  };
}

/**
 * Renders a take card.
 *
 * @param props The component's props.
 * @returns The card.
 */
export function TakeCard({
  ui,
  remember,
  locked,
  live,
  again,
  onSubmit,
  attachments = null,
}: TakeCardProps) {
  const title = useId();
  const shown = useMemo(() => ui.takes ?? [], [ui.takes]);
  const opened = useMemo(() => shown.map(fieldsOf), [shown]);
  const kept = `card.${remember}`;
  const [history, setHistory] = useState<History<TakeFields[]>>(() =>
    historyOf(readPreference(kept, isTakes)?.map(fieldsOf) ?? opened),
  );
  const frozen = locked !== null;
  const takes = frozen
    ? (lockedTakes(locked.value, shown) ?? opened)
    : history.present;
  const answer = frozen ? readAnswer(locked.value) : null;
  const written = ui.look === undefined ? null : shownChoice(ui.look);
  const [picked, setPicked] = useState<LookChoice | null>(() => {
    const stored = readPreference(`${kept}.look`, isRecord);
    return stored === undefined ? null : (readAnswer({ action: "revise", look: stored })?.look ?? null);
  });
  const [carries, setCarries] = useState(false);
  const [waiting, setWaiting] = useState<string | null>(null);
  const choice = (frozen ? (answer?.look ?? null) : picked) ?? written;
  // Another look than the takes were written in: they are written again before anything is made.
  const restyled = !frozen && written !== null && choice !== null && !sameLook(choice, written) ? choice : null;
  const choose = useCallback((next: LookChoice, attached: boolean): void => {
    setPicked(next);
    setCarries(attached);
  }, []);
  const [approve, setApprove] = useState<ReadonlySet<string>>(
    () => new Set(shown.map((take) => take.take_id)),
  );
  const [unfolded, setUnfolded] = useState(false);
  const [asking, setAsking] = useState(false);
  const [note, setNote] = useState("");
  const [drafts, setDrafts] = useState<ReadonlyMap<string, Draft>>(new Map());
  const [sending, sent] = useSending();
  const view = useViewer();
  const [added, setAdded] = useState<ReadonlyMap<string, Pictured>>(new Map());
  const previews = usePreviews(ui.ui_id, takes, opened, shown);
  const changed =
    history.present !== opened &&
    JSON.stringify(history.present) !== JSON.stringify(opened);

  useEffect(() => {
    writePreference(kept, !frozen && changed ? history.present : undefined);
  }, [kept, frozen, changed, history.present]);

  useEffect(() => {
    writePreference(`${kept}.look`, restyled === null ? undefined : picked);
  }, [kept, restyled, picked]);

  const pictures = useMemo(() => {
    const files = new Map(
      ui.media.map((file): [string, UiMedia] => [
        file.name.toLowerCase(),
        file,
      ]),
    );
    const map = new Map<string, Pictured>(added);
    for (const take of shown) {
      for (const reference of take.references) {
        const tag = reference.tag.toLowerCase();
        map.set(tag, picturedOf(reference, files.get(tag)));
      }
    }
    return map;
  }, [ui.media, shown, added]);

  /** Opens the references of the take a tag is in, in the viewer, on that tag's file. */
  const open = (tag: string): void => {
    const take = takes.find((each) =>
      each.references.some((reference) => reference.tag.toLowerCase() === tag),
    );
    const named = (take?.references ?? []).flatMap((reference) => {
      const each = reference.tag.toLowerCase();
      const picture = pictures.get(each);
      return picture?.file == null
        ? []
        : [{ tag: each, media: { ...picture.file, name: picture.name } }];
    });
    const items = viewerItems(named.map((each) => each.media));
    if (view !== null && items.length > 0) {
      view({
        items,
        index: Math.max(
          0,
          named.findIndex((each) => each.tag === tag),
        ),
      });
    }
  };

  const edit = (
    index: number,
    change: (take: TakeFields) => TakeFields,
    replace = false,
  ): void => {
    if (frozen) {
      return;
    }
    setHistory((current) => {
      const next = current.present.map((take, at) =>
        at === index ? change(take) : take,
      );
      return replace ? { ...current, present: next } : pushed(current, next);
    });
  };
  /** The text a take's shots are edited in, where the person's own still stands for its beats. */
  const draftOf = (take: TakeFields): Draft | null => {
    const draft = drafts.get(take.take_id);
    return !frozen && draft?.beats === JSON.stringify(take.beats)
      ? draft
      : null;
  };
  /**
   * Takes a take's text as typed: beats that read are the take's from then on, and a text that
   * does not read is kept with why, the take's beats left as they were.
   *
   * @returns Whether the take changed.
   */
  const typeShots = (
    index: number,
    take: TakeFields,
    text: string,
    first: boolean,
  ): boolean => {
    const read = readShots(text);
    const before = JSON.stringify(take.beats);
    const after = read.problem === null ? JSON.stringify(read.beats) : before;
    setDrafts((current) =>
      new Map(current).set(take.take_id, {
        text,
        beats: after,
        problem: read.problem,
      }),
    );
    if (after === before) {
      return false;
    }
    edit(index, (each) => ({ ...each, beats: read.beats }), !first);
    return true;
  };

  const problems = takes.map(
    (take, index) =>
      draftOf(take)?.problem ??
      timelineProblem(take.beats, take.duration_seconds) ??
      previews[index]?.problem ??
      null,
  );
  const chosen = takes.filter((take) => approve.has(take.take_id));
  const previewOf = (take: TakeFields): TakePreview | undefined =>
    previews[takes.indexOf(take)];
  const total = takes.reduce(
    (sum, take, index) =>
      sum + (approve.has(take.take_id) ? (previews[index]?.credits ?? 0) : 0),
    0,
  );
  const blocked =
    chosen.length === 0
      ? "Choose at least one take to make."
      : (problems.find(
          (problem, index) =>
            problem !== null && approve.has(takes[index]?.take_id ?? ""),
        ) ?? null);
  const send = (value: unknown, attached = false): void => {
    sent();
    onSubmit(value, attached);
  };
  const labelOf = (take: TakeFields): string => {
    const offered = shown.find((each) => each.take_id === take.take_id);
    return (
      previewOf(take)?.model_label ??
      offered?.models.find((each) => each.id === take.model)?.label ??
      take.model
    );
  };
  const made = frozen
    ? takes.filter((take) => answer?.approve.includes(take.take_id) ?? false)
    : chosen;
  const said = made.length > 0 ? made : takes;
  const line = madeLine(said, labelOf);
  const row = madeFrom(said, (tag) => {
    const picture = pictures.get(tag);
    const file = picture?.file;
    if (file?.kind !== "image" && file?.kind !== "video") {
      return null;
    }
    const small = filePicture(file);
    return small === null
      ? null
      : {
          small,
          plays: file.kind === "video",
          media: { ...file, name: picture?.name },
        };
  });
  const rowItems = viewerItems(row.map((each) => each.shows.media));
  const wait = frozen
    ? null
    : waitLine(chosen.map((take) => previewOf(take)?.expected_minutes));
  const fast =
    frozen || !live
      ? null
      : fastFirst(
          chosen.map((take) => ({ take, fast: previewOf(take)?.fast })),
        );
  /** The model a take may be switched to by its id, as its card offers it. */
  const modelFor = (take: TakeFields, id: string): TakeModel | undefined =>
    shown
      .find((each) => each.take_id === take.take_id)
      ?.models.find((each) => each.id === id);
  const fastLabel =
    fast?.of[0] === undefined
      ? ""
      : (modelFor(fast.of[0], fast.model)?.label ?? fast.model);
  /** Takes the fast first version: switched to here where the card can, else asked of the agent. */
  const takeFast = (offer: FastOffer): void => {
    if (!offer.switch) {
      send({
        action: "revise",
        takes: takes.map(fieldsOf),
        approve: [],
        note: askFastWords(offer, fastLabel, chosen.length),
      });
      return;
    }
    const of = new Set(offer.of.map((take) => take.take_id));
    setHistory((current) =>
      pushed(
        current,
        current.present.map((take) => {
          const model = modelFor(take, offer.model);
          return of.has(take.take_id) && model !== undefined
            ? setModel(take, model)
            : take;
        }),
      ),
    );
  };
  const state = frozen
    ? answer?.action === "revise"
      ? "Changes asked"
      : "Approved"
    : live
      ? "Your call"
      : "On hold";
  const single = takes.length === 1 ? takes[0] : undefined;
  const hint = !live
    ? "This cannot be sent right now: the agent is working, or the conversation has moved past it."
    : restyled !== null
      ? (waiting ?? "The take is written again in this look. Generate comes back with it.")
      : (blocked ??
      (unfolded
        ? `Makes ${String(chosen.length)} ${chosen.length === 1 ? "video" : "videos"} for ${chargeText(total)}.`
        : null));
  const summary = shotLines(said, shown);
  const details = (
    <button
      type="button"
      className="ui-default"
      aria-expanded={unfolded}
      onClick={() => {
        setUnfolded((open) => !open);
      }}
    >
      <ChevronDown className="take-caret size-3.5" aria-hidden="true" />
      {unfolded ? "Hide details" : "View details"}
    </button>
  );

  return (
    <section
      className="ai-card ui-card take-card"
      aria-labelledby={title}
      data-kind="take"
      data-locked={frozen}
      data-open={unfolded}
      data-ui={ui.ui_id}
    >
      <header className="ui-card-head">
        <p className="ai-label">{state}</p>
        <h3 id={title} className="ui-card-title">
          {/* One take is the card: its title is the card's heading, said once, and edited there. */}
          {single !== undefined && unfolded ? (
            <input
              className="take-title take-heading"
              aria-label="Take title"
              value={single.title}
              disabled={frozen}
              onChange={(event) => {
                const value = event.target.value;
                edit(0, (each) => ({ ...each, title: value }));
              }}
            />
          ) : (
            (single?.title ?? ui.title)
          )}
        </h3>
      </header>
      {ui.look === undefined || choice === null ? null : (
        <Suspense fallback={<p className="take-look-row ui-hint">Look {choiceWords(choice)}</p>}>
          <TakeLook
            look={ui.look}
            choice={choice}
            picture={
              ui.look.tag === undefined ? null : (pictures.get(ui.look.tag.toLowerCase())?.thumb ?? null)
            }
            disabled={frozen || !live || sending}
            attachments={attachments}
            onChoose={choose}
            onHold={setWaiting}
          />
        </Suspense>
      )}
      {unfolded ? null : (
        <ul className="take-lines" aria-label="What is seen">
          {summary.lines.map((each, index) => (
            <li key={index}>
              <span className="take-when">{each.when}</span> {each.seen}
            </li>
          ))}
          {summary.more > 0 ? <li>and {String(summary.more)} more</li> : null}
        </ul>
      )}
      {unfolded || row.length === 0 ? null : (
        <ul className="take-shown" aria-label="Pictures the video is made from">
          {row.map(({ tag, shows }, index) => (
            <li key={tag}>
              <Viewable
                items={rowItems}
                index={index}
                label={`Open ${tag} larger`}
                title={tag}
              >
                <Square
                  picture={shows.small}
                  kind={shows.plays ? "video" : "image"}
                  className="take-shown-square"
                  plays={shows.plays}
                />
              </Viewable>
            </li>
          ))}
        </ul>
      )}
      <p className="take-made">
        {line}
        {wait === null ? null : (
          <>
            {" "}
            <span className="take-wait">{wait}</span>
          </>
        )}
      </p>
      {unfolded
        ? takes.map((take, index) => {
            const offered = shown.find((each) => each.take_id === take.take_id);
            return (
              <TakeView
                key={take.take_id}
                take={take}
                shown={offered}
                preview={previews[index] ?? {}}
                problem={problems[index] ?? null}
                shots={draftOf(take)?.text ?? shotsText(take.beats)}
                onShots={(text, first) => typeShots(index, take, text, first)}
                standing={ui.standing ?? []}
                aspects={ui.aspects ?? [take.aspect_ratio]}
                frozen={frozen}
                batch={takes.length > 1}
                approved={approve.has(take.take_id)}
                onApprove={(yes) => {
                  setApprove((current) => {
                    const next = new Set(current);
                    if (yes) {
                      next.add(take.take_id);
                    } else {
                      next.delete(take.take_id);
                    }
                    return next;
                  });
                }}
                pictures={pictures}
                onEdit={(change, replace) => {
                  edit(index, change, replace);
                }}
                onAdd={(asset, role) => {
                  const cover = entryCover(asset);
                  setAdded((current) =>
                    new Map(current).set((asset.tag ?? "").toLowerCase(), {
                      name: asset.name,
                      thumb: asset.thumbnail_url ?? cover?.thumb_url ?? null,
                      kind: entryKind(asset),
                      file: cover ?? null,
                    }),
                  );
                  edit(index, (each) =>
                    addReference(each, { tag: asset.tag ?? "", role }),
                  );
                }}
                onView={view === null ? null : open}
              />
            );
          })
        : null}
      {fast === null ? null : (
        <div className="take-fast">
          <p>{fastWords(fast, fastLabel, chosen.length)}</p>
          <button
            type="button"
            className="ui-default"
            disabled={sending}
            onClick={() => {
              takeFast(fast);
            }}
          >
            <Zap className="size-3.5" aria-hidden="true" />
            {fast.switch ? "Switch to the fast version" : "Ask for the fast version"}
          </button>
        </div>
      )}
      <footer className="ui-lockbar take-bar">
        {frozen ? (
          <>
            <p className="ui-locked-line">
              <Lock className="size-3.5 flex-none" aria-hidden="true" />
              <span>
                {answer?.action !== "revise"
                  ? "You approved these takes."
                  : answer.look !== null
                    ? `You changed the look to ${choiceWords(answer.look)}.`
                    : `You asked for changes${answer.note === "" ? "" : `: ${answer.note}`}`}
              </span>
            </p>
            <div className="take-actions">
              {details}
              {answer?.action === "generate" && locked.value !== undefined ? (
                <button
                  type="button"
                  className="btn btn-sm take-again"
                  disabled={!again || sending}
                  onClick={() => {
                    send(locked.value);
                  }}
                >
                  <RotateCcw className="size-3.5" aria-hidden="true" />
                  Generate again
                </button>
              ) : null}
            </div>
          </>
        ) : (
          <>
            {unfolded ? (
              <div className="take-history">
                <button
                  type="button"
                  className="ui-default"
                  disabled={history.past.length === 0}
                  onClick={() => {
                    setHistory(undone);
                  }}
                >
                  <Undo2 className="size-3.5" aria-hidden="true" />
                  Undo
                </button>
                <button
                  type="button"
                  className="ui-default"
                  disabled={history.future.length === 0}
                  onClick={() => {
                    setHistory(redone);
                  }}
                >
                  <Redo2 className="size-3.5" aria-hidden="true" />
                  Redo
                </button>
              </div>
            ) : null}
            <p className="ui-hint" role="status">
              {hint}
            </p>
            <div className="take-actions">
              {unfolded ? (
                <button
                  type="button"
                  className="ui-default"
                  disabled={!live || sending}
                  aria-expanded={asking}
                  onClick={() => {
                    setAsking((open) => !open);
                  }}
                >
                  <MessageSquare className="size-3.5" aria-hidden="true" />
                  Ask for changes
                </button>
              ) : null}
              {details}
              <button
                type="button"
                className="btn btn-primary btn-sm"
                disabled={!live || sending || (restyled === null ? blocked !== null : waiting !== null)}
                onClick={() => {
                  if (restyled !== null) {
                    send(
                      {
                        action: "revise",
                        takes: takes.map(fieldsOf),
                        approve: [],
                        note: note.trim(),
                        look: restyled,
                      },
                      carries,
                    );
                    return;
                  }
                  send({
                    action: "generate",
                    takes: takes.map(fieldsOf),
                    approve: chosen.map((take) => take.take_id),
                  });
                }}
              >
                {sending ? (
                  <span className="spinner size-3.5" aria-hidden="true" />
                ) : (
                  <Check className="size-4" aria-hidden="true" />
                )}
                {restyled === null ? (ui.submit ?? "Generate") : "Update the take"}
                {restyled === null && total > 0 ? (
                  <span className="take-price">{chargeText(total)}</span>
                ) : null}
              </button>
            </div>
            {asking && unfolded ? (
              <form
                className="take-ask"
                onSubmit={(event) => {
                  event.preventDefault();
                  send({
                    action: "revise",
                    takes: takes.map(fieldsOf),
                    approve: [],
                    note: note.trim(),
                    ...(restyled === null ? {} : { look: restyled }),
                  }, restyled !== null && carries);
                }}
              >
                <label className="ui-hint" htmlFor={`${title}-note`}>
                  What should change?
                </label>
                <textarea
                  id={`${title}-note`}
                  className="field take-note"
                  rows={2}
                  value={note}
                  onChange={(event) => {
                    setNote(event.target.value);
                  }}
                  placeholder="Slower at the start, and end on her face."
                />
                <button
                  type="submit"
                  className="btn btn-sm"
                  disabled={!live || sending || note.trim() === ""}
                >
                  Send
                </button>
              </form>
            ) : null}
          </>
        )}
      </footer>
    </section>
  );
}

/**
 * Keeps each take's prompt, price, and wait as the control plane gives them for the take as it stands.
 *
 * A take as the agent wrote it reads its own; a take the person changed is asked for a moment
 * after the last change, and keeps the last answer, or at its first change the agent's own, until a
 * newer one arrives: the price does not pass through nothing, and no line leaves the card and comes
 * back as the person types.
 *
 * @param uiId The card.
 * @param takes The takes as they stand.
 * @param opened The takes as the card opened.
 * @param shown The takes as the agent wrote them, with their prompts and prices.
 * @returns Each take's prompt, price, and wait, in order.
 */
function usePreviews(
  uiId: string,
  takes: readonly TakeFields[],
  opened: readonly TakeFields[],
  shown: readonly ShownTake[],
): TakePreview[] {
  const services = useTakeServices();
  // Each answer by the take's words it answers, in the order they arrived, with the take it is of.
  const [answers, setAnswers] = useState<
    ReadonlyMap<string, { take: string; preview: TakePreview }>
  >(new Map());
  const wanted = useMemo(
    () =>
      takes.map((take) => {
        const said = JSON.stringify(fieldsOf(take));
        const original = opened.find((each) => each.take_id === take.take_id);
        return {
          take,
          said,
          same: original !== undefined && JSON.stringify(original) === said,
        };
      }),
    [takes, opened],
  );
  useEffect(() => {
    if (services === null) {
      return;
    }
    const asked = wanted.filter(
      (each) => !each.same && !answers.has(each.said),
    );
    if (asked.length === 0) {
      return;
    }
    let current = true;
    const keep = (said: string, take: string, preview: TakePreview): void => {
      if (current) {
        setAnswers((before) => new Map(before).set(said, { take, preview }));
      }
    };
    const timer = window.setTimeout(() => {
      for (const each of asked) {
        services
          .preview(uiId, fieldsOf(each.take))
          .then((preview) => {
            keep(each.said, each.take.take_id, preview);
          })
          .catch((failure: unknown) => {
            keep(each.said, each.take.take_id, {
              problem: describeError(failure),
            });
          });
      }
    }, PREVIEW_DELAY_MS);
    return () => {
      current = false;
      window.clearTimeout(timer);
    };
  }, [services, uiId, wanted, answers]);
  return wanted.map((each) => {
    const original = shown.find((take) => take.take_id === each.take.take_id);
    if (each.same && original !== undefined) {
      return original;
    }
    const exact = answers.get(each.said);
    if (exact !== undefined) {
      return exact.preview;
    }
    // The take's last answer stands while the one for its newest words is on its way.
    const earlier = [...answers.values()]
      .filter((answer) => answer.take === each.take.take_id)
      .at(-1);
    return {
      ...(earlier?.preview ?? original),
      problem: undefined,
      model_label: undefined,
    };
  });
}

/** Props of {@link TakeView}. */
interface TakeViewProps {
  /** The take as it stands. */
  take: TakeFields;
  /** The take as the agent wrote it, with the models it may switch to. */
  shown: ShownTake | undefined;
  /** Its prompt, price, and wait as the control plane last gave them, each absent while first asked for. */
  preview: TakePreview;
  /** What keeps it from being made, or `null`. */
  problem: string | null;
  /** Its shots as one text. */
  shots: string;
  /**
   * Takes its shots' text as typed.
   *
   * @param text The words.
   * @param first Whether no edit has reached the take since the text was entered.
   * @returns Whether the take changed.
   */
  onShots: (text: string, first: boolean) => boolean;
  /** The standing paragraphs, with their defaults. */
  standing: readonly TakeStanding[];
  /** The frames it may be made in. */
  aspects: readonly string[];
  /** Whether the card is locked in. */
  frozen: boolean;
  /** Whether it is one of several takes, each approved, titled, and priced on its own; one take's price is the card's. */
  batch: boolean;
  /** Whether it is to be made. */
  approved: boolean;
  /** Sets whether it is to be made. */
  onApprove: (yes: boolean) => void;
  /** Each reference's square, by its tag. */
  pictures: ReadonlyMap<string, Pictured>;
  /** Changes it; with `replace`, as the same edit as the last, so Undo takes both back at once. */
  onEdit: (change: (take: TakeFields) => TakeFields, replace?: boolean) => void;
  /** Adds a library entry to what it names. */
  onAdd: (asset: Asset, role: string) => void;
  /** Opens a reference in the studio's viewer, or `null` where there is none. */
  onView: ((tag: string) => void) | null;
}

/**
 * Renders one take unfolded: what it makes, its references, its timeline, its shots, its standing paragraphs, and the prompt it would be sent as.
 *
 * @param props The component's props.
 * @returns The take.
 */
function TakeView({
  take,
  shown,
  preview,
  problem,
  shots,
  onShots,
  standing,
  aspects,
  frozen,
  batch,
  approved,
  onApprove,
  pictures,
  onEdit,
  onAdd,
  onView,
}: TakeViewProps) {
  const models = shown?.models ?? [];
  const model = models.find((each) => each.id === take.model);
  const [shortest = take.duration_seconds, longest = take.duration_seconds] =
    model?.seconds ?? [];
  const offered =
    model?.lengths !== undefined && model.lengths.length > 0
      ? model.lengths
      : Array.from(
          { length: longest - shortest + 1 },
          (_, at) => shortest + at,
        );
  const lengths = [...new Set([take.duration_seconds, ...offered])].sort(
    (a, b) => a - b,
  );
  const label = preview.model_label ?? model?.label ?? take.model;
  const frames =
    model?.shapes === undefined || model.shapes.length === 0
      ? aspects
      : model.shapes;
  // A model with no choice of resolution has none to show.
  const resolutions = [
    ...new Set([take.resolution, ...(model?.resolutions ?? [])]),
  ].filter((each) => each !== "");

  return (
    <article className="take" data-take={take.take_id} data-approved={approved}>
      {batch ? (
        <div className="take-head">
          <label className="take-approve">
            <input
              type="checkbox"
              checked={approved}
              disabled={frozen}
              onChange={(event) => {
                onApprove(event.target.checked);
              }}
            />
            <span className="sr-only">Make this take</span>
          </label>
          <input
            className="take-title"
            aria-label="Take title"
            value={take.title}
            disabled={frozen}
            onChange={(event) => {
              const value = event.target.value;
              onEdit((each) => ({ ...each, title: value }));
            }}
          />
          <span
            className="take-credits"
            data-pending={preview.credits === undefined ? true : undefined}
          >
            {preview.credits === undefined
              ? "…"
              : chargeText(preview.credits)}
          </span>
        </div>
      ) : null}
      <div className="take-specs">
        <Choice
          label="Length"
          value={String(take.duration_seconds)}
          options={lengths.map((seconds) => [String(seconds), `${String(seconds)}s`])}
          disabled={frozen}
          onPick={(value) => {
            const seconds = Number(value);
            onEdit((each) => setDuration(each, seconds));
          }}
        />
        <Choice
          label="Model"
          value={take.model}
          options={[
            ...(model === undefined ? [[take.model, label]] : []),
            ...models.map((each) => [each.id, each.label]),
          ]}
          disabled={frozen}
          onPick={(value) => {
            const picked = models.find((each) => each.id === value);
            if (picked !== undefined) {
              onEdit((each) => setModel(each, picked));
            }
          }}
        />
        <Choice
          label="Frame"
          value={take.aspect_ratio}
          options={[...new Set([take.aspect_ratio, ...frames])].map((aspect) => [aspect, aspect])}
          disabled={frozen}
          onPick={(aspect) => {
            onEdit((each) => ({ ...each, aspect_ratio: aspect }));
          }}
        />
        <Choice
          label="Resolution"
          value={take.resolution}
          options={resolutions.map((resolution) => [resolution, resolution])}
          disabled={frozen}
          onPick={(resolution) => {
            onEdit((each) => ({ ...each, resolution }));
          }}
        />
        {preview.expected_minutes === undefined ? null : (
          <Spec label="Wait">
            <output className="take-spec-value">
              {waitText(preview.expected_minutes)}
            </output>
          </Spec>
        )}
      </div>
      <References
        take={take}
        frozen={frozen}
        pictures={pictures}
        onAdd={onAdd}
        onView={onView}
      />
      <Timeline take={take} />
      <div className="take-general">
        <h4 className="take-half">The general part</h4>
        <People
          take={take}
          frozen={frozen}
          pictures={pictures}
          onEdit={onEdit}
        />
        <details className="take-standing">
          <summary>
            <ChevronDown className="take-caret size-3.5" aria-hidden="true" />
            How every second is made, and what to avoid
          </summary>
          {standing.map((paragraph) => {
            const { value, house } = paragraphOf(take, paragraph);
            return (
              <section key={paragraph.key} className="take-paragraph">
                <header>
                  <h4>{paragraph.label}</h4>
                  {frozen || value === house || house === "" ? null : (
                    <button
                      type="button"
                      className="ui-default"
                      onClick={() => {
                        onEdit((each) => ({
                          ...each,
                          standing: {
                            ...each.standing,
                            [paragraph.key]: house,
                          },
                        }));
                      }}
                    >
                      <RotateCcw className="size-3" aria-hidden="true" />
                      Reset this section
                    </button>
                  )}
                </header>
                <Words
                  label={paragraph.label}
                  className="take-paragraph-text"
                  value={value}
                  placeholder={PARAGRAPH_HINTS[paragraph.key]}
                  readOnly={frozen}
                  rows={3}
                  onChange={(next, first) => {
                    onEdit(
                      (each) => ({
                        ...each,
                        standing: { ...each.standing, [paragraph.key]: next },
                      }),
                      !first,
                    );
                    return true;
                  }}
                />
              </section>
            );
          })}
        </details>
      </div>
      <Shots
        take={take}
        frozen={frozen}
        onEdit={onEdit}
        text={shots}
        onType={onShots}
      />
      {problem === null ? null : (
        <p className="take-problem" role="status">
          {problem}
        </p>
      )}
      {/* A take that is refused has no prompt to show, and none is being put together. */}
      {preview.prompt === undefined && problem !== null ? null : (
        <details className="take-prompt" open>
          <summary>
            <ChevronDown className="take-caret size-3.5" aria-hidden="true" />
            The full prompt
            {preview.prompt === undefined ? null : (
              <span className="take-prompt-length">
                {Array.from(preview.prompt).length.toLocaleString("en-US")}{" "}
                characters
              </span>
            )}
          </summary>
          {preview.prompt === undefined ? null : (
            <span className="take-prompt-copy">
              <CopyButton text={preview.prompt} label="Copy the prompt" />
            </span>
          )}
          <pre className="mono">{preview.prompt ?? "Putting it together…"}</pre>
        </details>
      )}
    </article>
  );
}

/** Props of {@link People}. */
interface PeopleProps {
  /** The take. */
  take: TakeFields;
  /** Whether the card is locked in. */
  frozen: boolean;
  /** Each reference's square, by its tag, which has its entry's name. */
  pictures: ReadonlyMap<string, Pictured>;
  /** Changes the take, as {@link TakeViewProps.onEdit} does. */
  onEdit: TakeViewProps["onEdit"];
}

/**
 * Renders who each reference picture is, folded: its tag, name, and role over its note, which the
 * prompt says after them and the person edits in place.
 *
 * @param props The component's props.
 * @returns The fold, or nothing for a take that names no reference.
 */
function People({ take, frozen, pictures, onEdit }: PeopleProps) {
  const id = useId();
  if (take.references.length === 0) {
    return null;
  }
  return (
    <details className="take-standing take-people">
      <summary>
        <ChevronDown className="take-caret size-3.5" aria-hidden="true" />
        Who and what the reference pictures are
      </summary>
      {take.references.map((reference) => (
        <div key={reference.tag} className="take-paragraph">
          <label className="take-person" htmlFor={`${id}-${reference.tag}`}>
            <span className="mono take-ref-tag">{reference.tag}</span>
            <span>
              {pictures.get(reference.tag.toLowerCase())?.name}, {reference.role}
            </span>
          </label>
          <Words
            id={`${id}-${reference.tag}`}
            className="take-paragraph-text"
            value={reference.note ?? ""}
            placeholder="Who or what this is, for someone who cannot see it, and what to take from the picture."
            readOnly={frozen}
            rows={3}
            onChange={(note, first) => {
              onEdit(
                (each) => ({
                  ...each,
                  references: each.references.map((other) =>
                    other.tag === reference.tag ? { ...other, note } : other,
                  ),
                }),
                !first,
              );
              return true;
            }}
          />
        </div>
      ))}
    </details>
  );
}

/** Props of {@link Shots}. */
interface ShotsProps {
  /** The take. */
  take: TakeFields;
  /** Whether the card is locked in. */
  frozen: boolean;
  /** Changes the take, as {@link TakeViewProps.onEdit} does. */
  onEdit: TakeViewProps["onEdit"];
}

/** Props of {@link Shots}. */
interface ShotsViewProps extends ShotsProps {
  /** The shots as one text. */
  text: string;
  /** Takes the text as typed, as {@link TakeViewProps.onShots} does. */
  onType: TakeViewProps["onShots"];
}

/**
 * Renders a take's shots as a list, each closed on its summary until it is pressed, under one
 * control that opens or closes them all. Which shots are open is the page's alone, kept by their
 * places and moved with them as one is added or removed. "As text" shows them as one text instead.
 *
 * @param props The component's props.
 * @returns The shots.
 */
function Shots({ take, frozen, onEdit, text, onType }: ShotsViewProps) {
  const [asText, setAsText] = useState(false);
  const textId = useId();
  const [open, setOpen] = useState<ReadonlySet<number>>(new Set());
  const all = take.beats.every((_, index) => open.has(index));
  /** The open places after a shot is put in (`by` 1) or taken out (`by` -1) at a place. */
  const shifted = (at: number, by: 1 | -1): Set<number> =>
    new Set(
      [...open].flatMap((each) =>
        each < at ? [each] : by === -1 && each === at ? [] : [each + by],
      ),
    );
  return (
    <div className="take-shots">
      <div className="take-shots-head">
        <h4 className="take-half">Shot by shot</h4>
        <div className="take-views" role="group" aria-label="How shots show">
          {([false, true] as const).map((view) => (
            <button
              key={String(view)}
              type="button"
              className="take-view"
              aria-pressed={asText === view}
              onClick={() => {
                setAsText(view);
              }}
            >
              {view ? "As text" : "Shots"}
            </button>
          ))}
        </div>
        {asText ? null : (
          <button
            type="button"
            className="ui-default"
            onClick={() => {
              setOpen(new Set(all ? [] : take.beats.map((_, index) => index)));
            }}
          >
            {all ? "Close all shots" : "Open all shots"}
          </button>
        )}
      </div>
      {asText ? (
        <>
          {frozen ? null : (
            <p className="ui-hint" id={`${textId}-hint`}>
              Each shot starts with its time, like 0–3s, then its parts, each
              after its name. Any part may be left out.
            </p>
          )}
          <Words
            id={textId}
            label="Shots as text"
            className="take-shots-text"
            value={text}
            readOnly={frozen}
            rows={8}
            onChange={onType}
          />
        </>
      ) : (
        <ol className="take-shot-list">
          {take.beats.map((beat, index) => (
            <Shot
              key={index}
              take={take}
              index={index}
              beat={beat}
              open={open.has(index)}
              frozen={frozen}
              onEdit={onEdit}
              onToggle={() => {
                const next = new Set(open);
                if (!next.delete(index)) {
                  next.add(index);
                }
                setOpen(next);
              }}
              onAdd={() => {
                onEdit((each) => addShot(each, index));
                setOpen(shifted(index + 1, 1).add(index + 1));
              }}
              onMove={(by) => {
                onEdit((each) => moveShot(each, index, by));
                const next = new Set(open);
                next.delete(index);
                if (open.has(index + by)) {
                  next.add(index);
                }
                setOpen(next.add(index + by));
              }}
              onRemove={() => {
                onEdit((each) => removeShot(each, index));
                setOpen(shifted(index, -1));
              }}
            />
          ))}
        </ol>
      )}
    </div>
  );
}

/** Props of {@link Shot}. */
interface ShotProps extends ShotsProps {
  /** Its place among the shots, from 0. */
  index: number;
  /** The shot. */
  beat: TakeBeat;
  /** Whether it is opened. */
  open: boolean;
  /** Opens or closes it. */
  onToggle: () => void;
  /** Adds a shot after it. */
  onAdd: () => void;
  /** Removes it. */
  onRemove: () => void;
  /**
   * Moves it one place.
   *
   * @param by -1 for earlier, 1 for later.
   */
  onMove: (by: -1 | 1) => void;
}

/**
 * Renders one shot: closed, its number, time, what happens in two lines, and a line each of its
 * camera and sound; opened, the times it runs between and its five parts, a card locked in leaving
 * out those with no words.
 *
 * @param props The component's props.
 * @returns The shot.
 */
function Shot({
  take,
  index,
  beat,
  open,
  frozen,
  onEdit,
  onToggle,
  onAdd,
  onRemove,
  onMove,
}: ShotProps) {
  const body = useId();
  const number = String(index + 1);
  const last = index === take.beats.length - 1;
  return (
    <li className="take-shot" data-open={open}>
      <button
        type="button"
        className="take-shot-head"
        aria-expanded={open}
        aria-controls={open ? body : undefined}
        onClick={onToggle}
      >
        <ChevronDown className="take-caret size-3.5" aria-hidden="true" />
        <span className="take-shot-number">Shot {number}</span>
        <span className="take-shot-time">
          {secondsSaid(beat.start)}–{secondsSaid(beat.end)}s
        </span>
        {open ? null : (
          <span className="take-shot-summary">
            <span className="take-shot-action">
              {beat.action.trim() === ""
                ? "Nothing happens yet."
                : beat.action}
            </span>
            {BEAT_PARTS.filter(
              (part) => part.key === "camera" || part.key === "sound",
            ).map((part) =>
              (beat[part.key] ?? "") === "" ? null : (
                <span key={part.key} className="take-shot-note">
                  <span className="take-shot-note-label">{part.label}</span>{" "}
                  {beat[part.key]}
                </span>
              ),
            )}
          </span>
        )}
      </button>
      {open ? (
        <div className="take-shot-body" id={body}>
          <div className="take-shot-times">
            <Time
              label="From"
              shot={number}
              value={beat.start}
              readOnly={frozen || index === 0}
              onCommit={(seconds) => {
                onEdit((each) => setCut(each, index - 1, seconds));
              }}
            />
            <Time
              label="To"
              shot={number}
              value={beat.end}
              readOnly={frozen || last}
              onCommit={(seconds) => {
                onEdit((each) => setCut(each, index, seconds));
              }}
            />
          </div>
          {BEAT_PARTS.filter(
            (part) => !frozen || (beat[part.key] ?? "") !== "",
          ).map((part) => (
            <div key={part.key} className="take-part">
              <label
                className="take-part-label"
                htmlFor={`${body}-${part.key}`}
              >
                {part.label}
              </label>
              <Words
                id={`${body}-${part.key}`}
                className="take-part-text"
                value={beat[part.key] ?? ""}
                readOnly={frozen}
                rows={2}
                onChange={(words, first) => {
                  onEdit(
                    (each) => setPart(each, index, part.key, words),
                    !first,
                  );
                  return true;
                }}
              />
            </div>
          ))}
          {frozen ? null : (
            <div className="take-shot-actions">
              <button
                type="button"
                className="ui-default"
                disabled={index === 0}
                onClick={() => {
                  onMove(-1);
                }}
              >
                <ArrowUp className="size-3.5" aria-hidden="true" />
                Move earlier
              </button>
              <button
                type="button"
                className="ui-default"
                disabled={last}
                onClick={() => {
                  onMove(1);
                }}
              >
                <ArrowDown className="size-3.5" aria-hidden="true" />
                Move later
              </button>
              <button
                type="button"
                className="ui-default"
                disabled={!canAddShot(take, index)}
                onClick={onAdd}
              >
                <Plus className="size-3.5" aria-hidden="true" />
                Add a shot after
              </button>
              <button
                type="button"
                className="ui-default"
                disabled={take.beats.length < 2}
                onClick={onRemove}
              >
                <Trash2 className="size-3.5" aria-hidden="true" />
                Remove shot
              </button>
            </div>
          )}
        </div>
      ) : null}
    </li>
  );
}

/** Props of {@link Time}. */
interface TimeProps {
  /** Which end of the shot it is. */
  label: "From" | "To";
  /** The shot's number, for the field's accessible name. */
  shot: string;
  /** The time, in seconds. */
  value: number;
  /** Whether it is only read: the take's first and last times are its start and its length. */
  readOnly: boolean;
  /**
   * Called with the time typed, as the field is left or Enter is pressed.
   *
   * @param seconds The time.
   */
  onCommit: (seconds: number) => void;
}

/**
 * Renders one end of a shot's time, taken when the person is done with it rather than at each
 * keystroke, since the first digit of `12` is a time of its own.
 *
 * @param props The component's props.
 * @returns The field.
 */
function Time({ label, shot, value, readOnly, onCommit }: TimeProps) {
  const [typed, setTyped] = useState<string | null>(null);
  const commit = (): void => {
    if (typed !== null && typed.trim() !== "") {
      onCommit(Number(typed));
    }
    setTyped(null);
  };
  return (
    <label className="take-time">
      <span className="take-part-label">{label}</span>
      <input
        type="number"
        inputMode="decimal"
        step="0.5"
        min="0"
        aria-label={`Shot ${shot} ${label.toLowerCase()}, in seconds`}
        value={typed ?? secondsSaid(value)}
        readOnly={readOnly}
        onChange={(event) => {
          setTyped(event.target.value);
        }}
        onBlur={commit}
        onKeyDown={(event) => {
          if (event.key === "Enter") {
            commit();
          }
        }}
      />
      <span aria-hidden="true">s</span>
    </label>
  );
}

/** Props of {@link Words}. */
interface WordsProps {
  /** Its element's id, for a label that names it; give `label` instead where there is none. */
  id?: string;
  /** Its accessible name, where no label names it. */
  label?: string;
  /** Its classes. */
  className: string;
  /** The words. */
  value: string;
  /** What stands in the field while it is empty. */
  placeholder?: string | undefined;
  /** Whether they are only read. */
  readOnly: boolean;
  /** How many lines it shows. */
  rows: number;
  /**
   * Called with the words as they are edited.
   *
   * @param text The words.
   * @param first Whether no edit has reached the take since the field was entered.
   * @returns Whether this edit reached it.
   */
  onChange: (text: string, first: boolean) => boolean;
}

/**
 * Renders words the person edits in a text area that grows with them, each stay in it one edit for
 * Undo: the first change that reaches the take after the field is entered starts a new state, and
 * the rest join it. `rows` is how tall it is before it is measured.
 *
 * @param props The component's props.
 * @returns The text area.
 */
function Words({
  id,
  label,
  className,
  value,
  placeholder,
  readOnly,
  rows,
  onChange,
}: WordsProps) {
  const reached = useRef(false);
  const element = useRef<HTMLTextAreaElement>(null);
  useLayoutEffect(() => {
    const area = element.current;
    if (area === null) {
      return;
    }
    const fit = (): void => {
      // A text area in a closed fold measures nothing, and keeps its rows until it does.
      if (area.scrollHeight > 0) {
        area.style.height = "auto";
        area.style.height = `${String(area.scrollHeight + area.offsetHeight - area.clientHeight)}px`;
      }
    };
    fit();
    const fold = area.closest("details");
    fold?.addEventListener("toggle", fit);
    return () => {
      fold?.removeEventListener("toggle", fit);
    };
  }, [value]);
  return (
    <textarea
      ref={element}
      id={id}
      aria-label={label}
      className={`field take-words ${className}`}
      value={value}
      placeholder={readOnly ? undefined : placeholder}
      readOnly={readOnly}
      rows={rows}
      spellCheck
      onFocus={() => {
        reached.current = false;
      }}
      onChange={(event) => {
        if (onChange(event.target.value, !reached.current)) {
          reached.current = true;
        }
      }}
    />
  );
}

/** Props of {@link Spec}. */
interface SpecProps {
  /** What it sets. */
  label: string;
  /** Its control. */
  children: ReactNode;
}

/**
 * Renders one of what a take makes, over its control.
 *
 * @param props The component's props.
 * @returns The spec.
 */
function Spec({ label, children }: SpecProps) {
  return (
    <span className="take-spec">
      <span className="take-spec-label">{label}</span>
      {children}
    </span>
  );
}

/** Props of {@link Choice}. */
interface ChoiceProps {
  /** What is chosen, which also names the control. */
  label: string;
  /** The chosen value, one of the options' where there are any. */
  value: string;
  /** Each option's value and the words it shows. */
  options: readonly (readonly string[])[];
  /** Whether the choice is only read. */
  disabled: boolean;
  /** Called with the value picked. */
  onPick: (value: string) => void;
}

/**
 * Renders one of what a take makes as far as its model leaves it open: a control where there are
 * two options or more, the one there is as words, and nothing where the model has no such choice.
 *
 * @param props The component's props.
 * @returns The spec, or nothing.
 */
function Choice({ label, value, options, disabled, onPick }: ChoiceProps) {
  const [only] = options;
  if (only === undefined) {
    return null;
  }
  return (
    <Spec label={label}>
      {options.length === 1 ? (
        <output className="take-spec-value">{only[1]}</output>
      ) : (
        <select
          aria-label={label}
          value={value}
          disabled={disabled}
          onChange={(event) => {
            onPick(event.target.value);
          }}
        >
          {options.map(([each, words]) => (
            <option key={each} value={each}>
              {words}
            </option>
          ))}
        </select>
      )}
    </Spec>
  );
}

/** Props of {@link References}. */
interface ReferencesProps {
  /** The take. */
  take: TakeFields;
  /** Whether the card is locked in. */
  frozen: boolean;
  /** Each reference's square, by its tag. */
  pictures: ReadonlyMap<string, Pictured>;
  /** Adds a library entry. */
  onAdd: (asset: Asset, role: string) => void;
  /** Opens a reference in the studio's viewer, or `null` where there is none. */
  onView: ((tag: string) => void) | null;
}

/** The role a library section's entries most likely are to a take. */
const SECTION_ROLES: Readonly<Record<string, string>> = {
  characters: "character",
  cast: "character",
  environments: "place",
  places: "place",
  locations: "place",
  style: "style",
  "art direction": "style",
  storyboards: "frame",
  props: "prop",
  voices: "voice",
};

/**
 * Renders what a take names of the library, as small squares each with its tag and nothing more,
 * and a square that adds one from the library.
 *
 * @param props The component's props.
 * @returns The references.
 */
function References({
  take,
  frozen,
  pictures,
  onAdd,
  onView,
}: ReferencesProps) {
  const services = useTakeServices();
  const [library, setLibrary] = useState<Asset[] | null>(null);
  const [adding, setAdding] = useState(false);
  const [typed, setTyped] = useState("");
  const [unknown, setUnknown] = useState<string | null>(null);
  const named = namedTags(take);
  const add = (asset: Asset): void => {
    onAdd(asset, SECTION_ROLES[asset.section.toLowerCase()] ?? "other");
    setAdding(false);
  };
  const addTyped = (): void => {
    const entry = library === null ? null : entryTagged(library, typed);
    if (entry === null) {
      setUnknown(
        `No library entry is tagged ${typed.trim().startsWith("@") ? typed.trim() : `@${typed.trim()}`}.`,
      );
      return;
    }
    add(entry);
    setTyped("");
    setUnknown(null);
  };
  return (
    <div className="take-refs">
      <ul className="take-ref-list" aria-label="References">
        {take.references.map((reference) => {
          const tag = reference.tag.toLowerCase();
          const pictured = pictures.get(tag);
          const square = (
            <>
              <Square
                picture={pictured?.thumb ?? null}
                kind={pictured?.kind ?? "image"}
                className="take-ref-square"
                iconClassName="size-5"
              />
              <span className="take-ref-tag mono">{reference.tag}</span>
            </>
          );
          return (
            <li key={reference.tag}>
              {onView === null || pictured?.file == null ? (
                <span className="take-ref">{square}</span>
              ) : (
                <button
                  type="button"
                  className="take-ref"
                  aria-label={`Open ${reference.tag}`}
                  onClick={() => {
                    onView(tag);
                  }}
                >
                  {square}
                </button>
              )}
            </li>
          );
        })}
        {frozen || services === null ? null : (
          <li>
            <button
              type="button"
              className="take-ref take-ref-add"
              aria-expanded={adding}
              onClick={() => {
                setAdding((open) => !open);
                if (library === null) {
                  services
                    .library()
                    .then((read) => {
                      setLibrary(read.assets);
                    })
                    .catch(() => {
                      setLibrary([]);
                    });
                }
              }}
            >
              <span className="take-ref-square take-ref-plus">
                <Plus className="size-5" aria-hidden="true" />
              </span>
              <span className="take-ref-tag">Add</span>
            </button>
          </li>
        )}
      </ul>
      {adding && !frozen ? (
        <ul className="take-library" aria-label="Library entries to add">
          {library === null ? (
            <li className="ui-hint">Reading the library…</li>
          ) : (
            pickable(library, named).map(({ asset }) => (
              <li key={asset.id}>
                <button
                  type="button"
                  className="take-library-entry"
                  onClick={() => {
                    add(asset);
                  }}
                >
                  <AssetThumb asset={asset} className="take-library-square" />
                  <span>{asset.name}</span>
                  <span className="mono ui-hint">{asset.tag}</span>
                </button>
              </li>
            ))
          )}
          <li>
            <form
              className="take-library-typed"
              onSubmit={(event) => {
                event.preventDefault();
                addTyped();
              }}
            >
              <input
                className="mono"
                aria-label="Add an entry by its tag"
                placeholder="Or type a tag, like @mara"
                value={typed}
                onChange={(event) => {
                  setTyped(event.target.value);
                  setUnknown(null);
                }}
              />
              <button
                type="submit"
                className="ui-default"
                disabled={typed.trim() === "" || library === null}
              >
                Add
              </button>
            </form>
            {unknown === null ? null : (
              <p className="take-problem" role="status">
                {unknown}
              </p>
            )}
          </li>
        </ul>
      ) : null}
    </div>
  );
}

/** Props of {@link Timeline}. */
interface TimelineProps {
  /** The take. */
  take: TakeFields;
}

/**
 * Renders a take's time as a bar drawn to scale, a stretch per beat, each with its times, or its
 * shot's number where it is too narrow for them, as most are with many shots on a phone.
 *
 * @param props The component's props.
 * @returns The bar.
 */
function Timeline({ take }: TimelineProps) {
  const total = take.duration_seconds || 1;
  return (
    <div className="take-timeline" aria-hidden="true">
      {take.beats.map((beat, index) => (
        <span
          key={index}
          className="take-stretch"
          style={{ flexGrow: Math.max(beat.end - beat.start, 0) / total }}
        >
          <span className="take-stretch-time">
            {secondsSaid(beat.start)}–{secondsSaid(beat.end)}s
          </span>
          <span className="take-stretch-number">{index + 1}</span>
        </span>
      ))}
    </div>
  );
}
