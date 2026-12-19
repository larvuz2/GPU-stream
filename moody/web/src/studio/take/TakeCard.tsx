/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * A take card: a video, or the shots of one sequence, shown before anything is made, which the
 * person edits like a document and approves with Generate (a `ui` event of kind `take`, which
 * `show_take` in `moody/control/agent.py` writes).
 *
 * Each take shows what it makes and its price in credits, the library entries it names as chips
 * (a larger picture on hover or focus, the picture itself on a click), its time as a bar drawn to
 * scale over its beats, each beat's action, camera, and sound, and the standing paragraphs every
 * take keeps (look, camera, acting, continuity, and what to avoid). Every word is edited in place;
 * a tag stays a chip through the edits around it, times re-flow so the beats always run from 0 to
 * the take's length with no gap or overlap, and Undo walks back through every edit
 * (`take.ts`). Below each take is the exact prompt it would be sent as.
 *
 * The prompt and the price are the control plane's, never the page's: the card shows what the
 * agent wrote until the person changes something, then asks for the take as it stands
 * ({@link TakeServices.preview}), which assembles and prices it the way the generation will. A take
 * the control plane would refuse says why instead, and Generate waits for it.
 *
 * Generate locks the card in with the takes as the person left them and the ones they approve
 * (`{ action: 'generate', takes, approve }`); the control plane makes a video only from an approved
 * take as it stands. "Ask for changes" sends what to change in words (`{ action: 'revise', takes,
 * note }`), and the agent shows the takes again. A card locked in stays as the record of what was
 * made, with Generate again, which sends the same answer once more.
 *
 * What the person changed and has not sent is kept in this browser under the card, as every card's
 * is, so a reload loses nothing.
 * @module
 */
import {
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
  Scissors,
  Undo2,
  X,
} from "lucide-react";
import {
  assetStatus,
  cardMedia,
  type Asset,
  type AssetStatus,
  type Media,
  type ShownTake,
  type TakeFields,
  type TakeModel,
  type TakePreview,
  type TakeStanding,
  type UiData,
  type UiMedia,
} from "../../lib/api";
import { chargeText } from "../../lib/format";
import { arrayOf, isRecord } from "../../lib/narrow";
import { readPreference, writePreference } from "../hooks";
import { useSending } from "../ui/hooks";
import { describeError } from "../messages";
import { PictureDialog } from "../PictureDialog";
import { useViewer } from "../viewer/context";
import { viewerItems } from "../viewer/items";
import type { Locked } from "../transcript";
import { useTakeServices } from "./context";
import {
  addReference,
  entryTagged,
  fieldsOf,
  historyOf,
  isTakeFields,
  moveBeat,
  moveBoundary,
  namedTags,
  pickable,
  pushed,
  readAnswer,
  redone,
  removeBeat,
  removeReference,
  secondsSaid,
  segmentsOf,
  setDuration,
  setModel,
  splitBeat,
  timelineProblem,
  undone,
  type History,
  type Segment,
} from "./take";
import "./take.css";

/** How long the card waits after an edit before asking for the take's prompt and price, in milliseconds. */
const PREVIEW_DELAY_MS = 400;

/** What a reference's chip and its larger picture show. */
interface Pictured {
  /** The entry's name. */
  name: string;
  /** Its picture, full size, or `null` for an entry with none. */
  url: string | null;
  /** Its small picture. */
  thumb: string | null;
  /** The file the viewer opens, or `null` for an entry with no picture. */
  file: Media | null;
  /** The entry's library status, as the card was shown or the entry added, or `null` for none. */
  status: AssetStatus | null;
}

/** Where a reference's larger picture shows, and whether a tap holds it open. */
interface Peeking {
  /** The reference's tag. */
  tag: string;
  /** The middle of the chip's lower edge, in the window. */
  x: number;
  /** Its lower edge. */
  y: number;
  /** Whether a tap opened it, so it stays until a second tap or a tap elsewhere. */
  pinned: boolean;
}

/** How long the larger picture outlives the pointer leaving its chip, so the pointer can reach it, in milliseconds. */
const PEEK_GRACE_MS = 200;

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
   */
  onSubmit: (value: unknown) => void;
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
}: TakeCardProps) {
  const title = useId();
  const shown = useMemo(() => ui.takes ?? [], [ui.takes]);
  const opened = useMemo(() => shown.map(fieldsOf), [shown]);
  const kept = `card.${remember}`;
  const [history, setHistory] = useState<History<TakeFields[]>>(() =>
    historyOf(readPreference(kept, isTakes) ?? opened),
  );
  const frozen = locked !== null;
  const takes = frozen
    ? (lockedTakes(locked.value, shown) ?? opened)
    : history.present;
  const answer = frozen ? readAnswer(locked.value) : null;
  const [approve, setApprove] = useState<ReadonlySet<string>>(
    () => new Set(shown.map((take) => take.take_id)),
  );
  const [asking, setAsking] = useState(false);
  const [note, setNote] = useState("");
  const [sending, sent] = useSending();
  const [viewing, setViewing] = useState<Pictured | null>(null);
  const [peek, setPeek] = useState<Peeking | null>(null);
  const view = useViewer();
  // How the last press inside the card was made: a touch toggles a chip's picture, a click opens the viewer.
  const pointer = useRef("mouse");
  const closing = useRef<number | undefined>(undefined);
  const [added, setAdded] = useState<ReadonlyMap<string, Pictured>>(new Map());
  const previews = usePreviews(ui.ui_id, takes, opened, shown);
  const changed =
    history.present !== opened &&
    JSON.stringify(history.present) !== JSON.stringify(opened);

  useEffect(() => {
    writePreference(kept, !frozen && changed ? history.present : undefined);
  }, [kept, frozen, changed, history.present]);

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
        const file = files.get(reference.tag.toLowerCase());
        map.set(reference.tag.toLowerCase(), {
          name: reference.name ?? reference.tag,
          url: file?.kind === "image" ? file.url : (file?.thumb_url ?? null),
          thumb: file?.thumb_url ?? (file?.kind === "image" ? file.url : null),
          file: file === undefined ? null : (cardMedia(file) ?? null),
          status: reference.status ?? null,
        });
      }
    }
    return map;
  }, [ui.media, shown, added]);

  useEffect(() => {
    if (peek?.pinned !== true) {
      return;
    }
    // A tap anywhere but on the picture or a chip puts a picture a tap opened away.
    const away = (event: PointerEvent): void => {
      if (
        event.target instanceof Element &&
        event.target.closest(".take-peek, .take-ref-chip, .take-chip") === null
      ) {
        setPeek(null);
      }
    };
    document.addEventListener("pointerdown", away);
    return () => {
      document.removeEventListener("pointerdown", away);
    };
  }, [peek?.pinned]);

  /** Shows a reference's larger picture under its chip, or, with `null`, lets it go a moment later unless a tap holds it. */
  const peekAt = (
    shown: { tag: string; x: number; y: number } | null,
  ): void => {
    window.clearTimeout(closing.current);
    if (shown !== null) {
      setPeek((current) =>
        current?.tag === shown.tag
          ? { ...current, ...shown }
          : { ...shown, pinned: false },
      );
      return;
    }
    closing.current = window.setTimeout(() => {
      setPeek((current) => (current?.pinned === true ? current : null));
    }, PEEK_GRACE_MS);
  };
  /** Opens the references of the take a tag is in, in the viewer, on that tag's picture. */
  const open = (tag: string): void => {
    const take = takes.find((each) =>
      each.references.some((reference) => reference.tag.toLowerCase() === tag),
    );
    const tags = (take?.references ?? []).map((reference) =>
      reference.tag.toLowerCase(),
    );
    const named = tags.flatMap((each) => {
      const picture = pictures.get(each);
      return picture?.file == null
        ? []
        : [{ tag: each, media: { ...picture.file, name: picture.name } }];
    });
    const items = viewerItems(named.map((each) => each.media));
    const index = Math.max(
      0,
      named.findIndex((each) => each.tag === tag),
    );
    setPeek(null);
    if (view !== null && items.length > 0) {
      view({ items, index });
    } else {
      setViewing(pictures.get(tag) ?? null);
    }
  };
  /** A chip pressed: a tap shows or hides its picture, a click opens it in the viewer. */
  const press = (tag: string, element: Element): void => {
    if (pointer.current !== "touch") {
      open(tag);
      return;
    }
    const box = element.getBoundingClientRect();
    setPeek((current) =>
      current?.tag === tag && current.pinned
        ? null
        : { tag, x: box.left + box.width / 2, y: box.bottom, pinned: true },
    );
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
  const problems = takes.map(
    (take, index) =>
      timelineProblem(take.beats, take.duration_seconds) ??
      previews[index]?.problem ??
      null,
  );
  const chosen = takes.filter((take) => approve.has(take.take_id));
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
  const send = (value: unknown): void => {
    sent();
    onSubmit(value);
  };
  const state = frozen
    ? answer?.action === "revise"
      ? "Changes asked"
      : "Approved"
    : live
      ? "Your call"
      : "On hold";

  return (
    <section
      className="ai-card ui-card take-card"
      aria-labelledby={title}
      onPointerDownCapture={(event) => {
        pointer.current = event.pointerType;
      }}
      data-kind="take"
      data-locked={frozen}
      data-ui={ui.ui_id}
    >
      <header className="ui-card-head">
        <p className="ai-label">{state}</p>
        <h3 id={title} className="ui-card-title">
          {/* One take is the card: its title is the card's heading, said once, and edited there. */}
          {takes.length === 1 && takes[0] !== undefined ? (
            <input
              className="take-title take-heading"
              aria-label="Take title"
              value={takes[0].title}
              disabled={frozen}
              onChange={(event) => {
                const value = event.target.value;
                edit(0, (each) => ({ ...each, title: value }));
              }}
            />
          ) : (
            ui.title
          )}
        </h3>
        <p className="ui-hint">
          {frozen
            ? "The takes as they were sent."
            : "Nothing is made until you press Generate. Edit any word; times, tags, and the price follow."}
        </p>
      </header>
      {takes.map((take, index) => {
        const offered = shown.find((each) => each.take_id === take.take_id);
        return (
          <TakeView
            key={take.take_id}
            take={take}
            shown={offered}
            preview={previews[index] ?? null}
            problem={problems[index] ?? null}
            standing={ui.standing ?? []}
            roles={ui.roles ?? []}
            aspects={ui.aspects ?? [take.aspect_ratio]}
            frozen={frozen}
            batch={takes.length > 1}
            titled={takes.length > 1}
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
              const media = asset.media.find((file) => file.kind === "image");
              setAdded((current) =>
                new Map(current).set((asset.tag ?? "").toLowerCase(), {
                  name: asset.name,
                  url: media?.url ?? asset.thumbnail_url,
                  thumb:
                    asset.thumbnail_url ??
                    media?.thumb_url ??
                    media?.url ??
                    null,
                  file: media ?? null,
                  status: assetStatus(asset),
                }),
              );
              edit(index, (each) =>
                addReference(each, { tag: asset.tag ?? "", role }),
              );
            }}
            onPeek={peekAt}
            onView={press}
          />
        );
      })}
      {peek === null ? null : (
        <Peek
          at={peek}
          picture={pictures.get(peek.tag) ?? null}
          onStay={() => {
            window.clearTimeout(closing.current);
          }}
          onLeave={() => {
            peekAt(null);
          }}
          onOpen={() => {
            open(peek.tag);
          }}
        />
      )}
      {viewing?.url == null ? null : (
        <PictureDialog
          open
          onClose={() => {
            setViewing(null);
          }}
          url={viewing.url}
          name={viewing.name}
        />
      )}
      <footer className="ui-lockbar take-bar">
        {frozen ? (
          <>
            <p className="ui-locked-line">
              <Lock className="size-3.5 flex-none" aria-hidden="true" />
              <span>
                {answer?.action === "revise"
                  ? `You asked for changes${answer.note === "" ? "" : `: ${answer.note}`}`
                  : "You approved these takes."}
              </span>
            </p>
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
          </>
        ) : (
          <>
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
            <p className="ui-hint" role="status">
              {!live
                ? "This cannot be sent right now: the agent is working, or the conversation has moved past it."
                : (blocked ??
                  `Makes ${String(chosen.length)} ${chosen.length === 1 ? "video" : "videos"} for ${chargeText(total)}.`)}
            </p>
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
            <button
              type="button"
              className="btn btn-primary btn-sm"
              disabled={!live || blocked !== null || sending}
              onClick={() => {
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
              {ui.submit ?? "Generate"}
              <span className="take-price">{chargeText(total)}</span>
            </button>
            {asking ? (
              <form
                className="take-ask"
                onSubmit={(event) => {
                  event.preventDefault();
                  send({
                    action: "revise",
                    takes: takes.map(fieldsOf),
                    approve: [],
                    note: note.trim(),
                  });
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
 * Keeps each take's prompt and price as the control plane gives them for the take as it stands.
 *
 * A take as the agent wrote it reads its own; a take the person changed is asked for a moment
 * after the last change, and keeps the last answer until a newer one arrives.
 *
 * @param uiId The card.
 * @param takes The takes as they stand.
 * @param opened The takes as the card opened.
 * @param shown The takes as the agent wrote them, with their prompts and prices.
 * @returns Each take's prompt and price, in order.
 */
function usePreviews(
  uiId: string,
  takes: readonly TakeFields[],
  opened: readonly TakeFields[],
  shown: readonly ShownTake[],
): (TakePreview | null)[] {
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
      return {
        prompt: original.prompt,
        credits: original.credits,
        headline: original.headline,
        model_label: original.model_label,
      };
    }
    const exact = answers.get(each.said);
    if (exact !== undefined) {
      return exact.preview;
    }
    // The take's last answer stands while the one for its newest words is on its way.
    const earlier = [...answers.values()]
      .filter((answer) => answer.take === each.take.take_id)
      .at(-1);
    return earlier === undefined
      ? null
      : { ...earlier.preview, problem: undefined };
  });
}

/** Props of {@link TakeView}. */
interface TakeViewProps {
  /** The take as it stands. */
  take: TakeFields;
  /** The take as the agent wrote it, with the models it may switch to. */
  shown: ShownTake | undefined;
  /** Its prompt and price as the control plane last gave them, or `null` while asked for. */
  preview: TakePreview | null;
  /** What keeps it from being made, or `null`. */
  problem: string | null;
  /** The standing paragraphs, with their defaults. */
  standing: readonly TakeStanding[];
  /** What a reference may be to it. */
  roles: readonly string[];
  /** The frames it may be made in. */
  aspects: readonly string[];
  /** Whether the card is locked in. */
  frozen: boolean;
  /** Whether it is one of several takes, each approved on its own. */
  batch: boolean;
  /** Whether it shows its own title: on a card of several; a card of one has it as its heading. */
  titled: boolean;
  /** Whether it is to be made. */
  approved: boolean;
  /** Sets whether it is to be made. */
  onApprove: (yes: boolean) => void;
  /** Each reference's picture, by its tag. */
  pictures: ReadonlyMap<string, Pictured>;
  /** Changes it; with `replace`, as the same edit as the last, so Undo takes both back at once. */
  onEdit: (change: (take: TakeFields) => TakeFields, replace?: boolean) => void;
  /** Adds a library entry to what it names. */
  onAdd: (asset: Asset, role: string) => void;
  /** Shows a reference's larger picture beside a point, or hides it with `null`. */
  onPeek: (peek: { tag: string; x: number; y: number } | null) => void;
  /** A reference's chip was pressed: a tap shows its picture, a click opens it in the viewer. */
  onView: (tag: string, element: Element) => void;
}

/**
 * Renders one take: what it makes, its references, its timeline and beats, its standing
 * paragraphs, and the prompt it would be sent as.
 *
 * @param props The component's props.
 * @returns The take.
 */
function TakeView({
  take,
  shown,
  preview,
  problem,
  standing,
  roles,
  aspects,
  frozen,
  batch,
  titled,
  approved,
  onApprove,
  pictures,
  onEdit,
  onAdd,
  onPeek,
  onView,
}: TakeViewProps) {
  const named = useMemo(() => namedTags(take), [take]);
  const models = shown?.models ?? [];
  const model = models.find((each) => each.id === take.model);
  const [shortest = take.duration_seconds, longest = take.duration_seconds] =
    model?.seconds ?? [];
  const lengths = Array.from(
    { length: longest - shortest + 1 },
    (_, at) => shortest + at,
  );
  const label = preview?.model_label ?? model?.label ?? take.model;
  const chip = (tag: string): Pictured =>
    pictures.get(tag) ?? {
      name: tag,
      url: null,
      thumb: null,
      file: null,
      status: null,
    };
  const peekAt = (tag: string, element: Element): void => {
    const box = element.getBoundingClientRect();
    onPeek({ tag, x: box.left + box.width / 2, y: box.bottom });
  };
  const text = (
    value: string,
    where: string,
    change: (each: TakeFields, text: string) => TakeFields,
  ): ReactNode => (
    <ChipText
      value={value}
      named={named}
      chip={chip}
      label={where}
      disabled={frozen}
      onChange={(next, first) => {
        onEdit((each) => change(each, next), !first);
      }}
      onPeek={(tag, element) => {
        if (tag === null || element === null) {
          onPeek(null);
        } else {
          peekAt(tag, element);
        }
      }}
      onView={onView}
    />
  );

  return (
    <article className="take" data-take={take.take_id} data-approved={approved}>
      <div className="take-head">
        {batch ? (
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
        ) : null}
        <input
          className="take-title"
          aria-label="Take title"
          value={take.title}
          disabled={frozen}
          hidden={!titled}
          onChange={(event) => {
            const value = event.target.value;
            onEdit((each) => ({ ...each, title: value }));
          }}
        />
        <span
          className="take-credits"
          data-pending={preview === null ? true : undefined}
        >
          {preview?.credits === undefined ? "…" : chargeText(preview.credits)}
        </span>
      </div>
      <div className="take-specs">
        <Spec label="Length">
          <select
            aria-label="Length"
            value={take.duration_seconds}
            disabled={frozen}
            onChange={(event) => {
              const seconds = Number(event.target.value);
              onEdit((each) => setDuration(each, seconds));
            }}
          >
            {lengths.map((seconds) => (
              <option key={seconds} value={seconds}>
                {seconds}s
              </option>
            ))}
          </select>
        </Spec>
        <Spec label="Model">
          <select
            aria-label="Model"
            value={take.model}
            disabled={frozen || models.length < 2}
            onChange={(event) => {
              const picked: TakeModel | undefined = models.find(
                (each) => each.id === event.target.value,
              );
              if (picked !== undefined) {
                onEdit((each) => setModel(each, picked));
              }
            }}
          >
            {models.length === 0 ? (
              <option value={take.model}>{label}</option>
            ) : null}
            {models.map((each) => (
              <option key={each.id} value={each.id}>
                {each.label}
              </option>
            ))}
          </select>
        </Spec>
        <Spec label="Frame">
          <select
            aria-label="Frame"
            value={take.aspect_ratio}
            disabled={frozen}
            onChange={(event) => {
              const aspect = event.target.value;
              onEdit((each) => ({ ...each, aspect_ratio: aspect }));
            }}
          >
            {[...new Set([take.aspect_ratio, ...aspects])].map((aspect) => (
              <option key={aspect} value={aspect}>
                {aspect}
              </option>
            ))}
          </select>
        </Spec>
        <Spec label="Resolution">
          <select
            aria-label="Resolution"
            value={take.resolution}
            disabled={frozen}
            onChange={(event) => {
              const resolution = event.target.value;
              onEdit((each) => ({ ...each, resolution }));
            }}
          >
            {[...new Set([take.resolution, ...(model?.resolutions ?? [])])].map(
              (resolution) => (
                <option key={resolution} value={resolution}>
                  {resolution}
                </option>
              ),
            )}
          </select>
        </Spec>
      </div>
      <References
        take={take}
        roles={roles}
        frozen={frozen}
        chip={chip}
        onEdit={onEdit}
        onAdd={onAdd}
        onPeek={(tag, element) => {
          if (tag === null || element === null) {
            onPeek(null);
          } else {
            peekAt(tag, element);
          }
        }}
        onView={onView}
      />
      <Timeline take={take} />
      <ol className="take-beats">
        {take.beats.map((beat, index) => {
          const last = index === take.beats.length - 1;
          return (
            <li key={index} className="take-beat">
              <div className="take-beat-head">
                <span className="take-time mono">
                  {secondsSaid(beat.start)}s –{" "}
                  {last ? (
                    `${secondsSaid(beat.end)}s`
                  ) : (
                    <>
                      <input
                        type="number"
                        className="take-time-input"
                        aria-label={`Where beat ${String(index + 1)} ends, in seconds`}
                        min={beat.start + 0.5}
                        max={take.duration_seconds}
                        step={0.5}
                        value={beat.end}
                        disabled={frozen}
                        onChange={(event) => {
                          const seconds = Number(event.target.value);
                          onEdit((each) => ({
                            ...each,
                            beats: moveBoundary(each.beats, index, seconds),
                          }));
                        }}
                      />
                      s
                    </>
                  )}
                </span>
                {frozen ? null : (
                  <span className="take-beat-tools">
                    <IconButton
                      label={`Move beat ${String(index + 1)} earlier`}
                      disabled={index === 0}
                      onClick={() => {
                        onEdit((each) => ({
                          ...each,
                          beats: moveBeat(each.beats, index, -1),
                        }));
                      }}
                    >
                      <ArrowUp className="size-3.5" aria-hidden="true" />
                    </IconButton>
                    <IconButton
                      label={`Move beat ${String(index + 1)} later`}
                      disabled={last}
                      onClick={() => {
                        onEdit((each) => ({
                          ...each,
                          beats: moveBeat(each.beats, index, 1),
                        }));
                      }}
                    >
                      <ArrowDown className="size-3.5" aria-hidden="true" />
                    </IconButton>
                    <IconButton
                      label={`Split beat ${String(index + 1)} in two`}
                      disabled={beat.end - beat.start < 1}
                      onClick={() => {
                        onEdit((each) => ({
                          ...each,
                          beats: splitBeat(each.beats, index),
                        }));
                      }}
                    >
                      <Scissors className="size-3.5" aria-hidden="true" />
                    </IconButton>
                    <IconButton
                      label={`Remove beat ${String(index + 1)}`}
                      disabled={take.beats.length === 1}
                      onClick={() => {
                        onEdit((each) => ({
                          ...each,
                          beats: removeBeat(each.beats, index),
                        }));
                      }}
                    >
                      <X className="size-3.5" aria-hidden="true" />
                    </IconButton>
                  </span>
                )}
              </div>
              <dl className="take-fields">
                <div>
                  <dt>Action</dt>
                  <dd>
                    {text(
                      beat.action,
                      `Beat ${String(index + 1)}: action`,
                      (each, value) => ({
                        ...each,
                        beats: each.beats.map((item, at) =>
                          at === index ? { ...item, action: value } : item,
                        ),
                      }),
                    )}
                  </dd>
                </div>
                <div>
                  <dt>Camera</dt>
                  <dd>
                    {text(
                      beat.camera,
                      `Beat ${String(index + 1)}: camera`,
                      (each, value) => ({
                        ...each,
                        beats: each.beats.map((item, at) =>
                          at === index ? { ...item, camera: value } : item,
                        ),
                      }),
                    )}
                  </dd>
                </div>
                <div>
                  <dt>Sound</dt>
                  <dd>
                    {text(
                      beat.sound,
                      `Beat ${String(index + 1)}: sound`,
                      (each, value) => ({
                        ...each,
                        beats: each.beats.map((item, at) =>
                          at === index ? { ...item, sound: value } : item,
                        ),
                      }),
                    )}
                  </dd>
                </div>
              </dl>
            </li>
          );
        })}
      </ol>
      <details className="take-standing">
        <summary>
          <ChevronDown className="take-caret size-3.5" aria-hidden="true" />
          How every second is made: look, camera, acting, continuity, and what
          to avoid
        </summary>
        {standing.map((paragraph) => {
          const value = take.standing[paragraph.key] ?? paragraph.default;
          return (
            <section key={paragraph.key} className="take-paragraph">
              <header>
                <h4>{paragraph.label}</h4>
                {frozen || value === paragraph.default ? null : (
                  <button
                    type="button"
                    className="ui-default"
                    onClick={() => {
                      onEdit((each) => ({
                        ...each,
                        standing: {
                          ...each.standing,
                          [paragraph.key]: paragraph.default,
                        },
                      }));
                    }}
                  >
                    <RotateCcw className="size-3" aria-hidden="true" />
                    Reset this section
                  </button>
                )}
              </header>
              {text(value, paragraph.label, (each, next) => ({
                ...each,
                standing: { ...each.standing, [paragraph.key]: next },
              }))}
            </section>
          );
        })}
      </details>
      {problem === null ? null : (
        <p className="take-problem" role="status">
          {problem}
        </p>
      )}
      <details className="take-prompt">
        <summary>
          <ChevronDown className="take-caret size-3.5" aria-hidden="true" />
          See the prompt that will be sent
        </summary>
        <pre className="mono">{preview?.prompt ?? "Putting it together…"}</pre>
      </details>
    </article>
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

/** Props of {@link IconButton}. */
interface IconButtonProps {
  /** What it does, its accessible name and its tooltip. */
  label: string;
  /** Whether it can be pressed. */
  disabled?: boolean;
  /** Does it. */
  onClick: () => void;
  /** Its icon. */
  children: ReactNode;
}

/**
 * Renders a small button that is only an icon.
 *
 * @param props The component's props.
 * @returns The button.
 */
function IconButton({ label, disabled, onClick, children }: IconButtonProps) {
  return (
    <button
      type="button"
      className="take-icon"
      aria-label={label}
      title={label}
      disabled={disabled}
      onClick={onClick}
    >
      {children}
    </button>
  );
}

/** Props of {@link References}. */
interface ReferencesProps {
  /** The take. */
  take: TakeFields;
  /** What a reference may be to it. */
  roles: readonly string[];
  /** Whether the card is locked in. */
  frozen: boolean;
  /** A reference's name and picture. */
  chip: (tag: string) => Pictured;
  /** Changes the take. */
  onEdit: (change: (take: TakeFields) => TakeFields) => void;
  /** Adds a library entry. */
  onAdd: (asset: Asset, role: string) => void;
  /** Shows or hides a reference's larger picture. */
  onPeek: (tag: string | null, element: Element | null) => void;
  /** A reference's chip was pressed: a tap shows its picture, a click opens it in the viewer. */
  onView: (tag: string, element: Element) => void;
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
 * Renders what a take names of the library: a chip per entry with its role, and a way to add one.
 *
 * @param props The component's props.
 * @returns The references.
 */
function References({
  take,
  roles,
  frozen,
  chip,
  onEdit,
  onAdd,
  onPeek,
  onView,
}: ReferencesProps) {
  const services = useTakeServices();
  const [library, setLibrary] = useState<Asset[] | null>(null);
  const [adding, setAdding] = useState(false);
  const [typed, setTyped] = useState("");
  const [unknown, setUnknown] = useState<string | null>(null);
  const named = namedTags(take);
  const addTyped = (): void => {
    const entry = library === null ? null : entryTagged(library, typed);
    if (entry === null) {
      setUnknown(
        `No library entry is tagged ${typed.trim().startsWith("@") ? typed.trim() : `@${typed.trim()}`}.`,
      );
      return;
    }
    onAdd(entry, SECTION_ROLES[entry.section.toLowerCase()] ?? "other");
    setTyped("");
    setUnknown(null);
    setAdding(false);
  };
  return (
    <div className="take-refs">
      <ul className="take-ref-list">
        {take.references.map((reference) => {
          const pictured = chip(reference.tag);
          return (
            <li key={reference.tag} className="take-ref">
              <button
                type="button"
                className="take-ref-chip"
                aria-label={`${pictured.name} (${reference.tag}): open the picture`}
                onClick={(event) => {
                  onView(reference.tag.toLowerCase(), event.currentTarget);
                }}
                onPointerEnter={(event) => {
                  onPeek(reference.tag, event.currentTarget);
                }}
                onPointerLeave={() => {
                  onPeek(null, null);
                }}
                onFocus={(event) => {
                  onPeek(reference.tag, event.currentTarget);
                }}
                onBlur={() => {
                  onPeek(null, null);
                }}
              >
                {pictured.thumb === null ? null : (
                  <img src={pictured.thumb} alt="" />
                )}
                <span className="take-ref-tag mono">{reference.tag}</span>
                <span className="take-ref-name">{pictured.name}</span>
                {pictured.status === "approved" ? (
                  <span className="take-approved">Approved</span>
                ) : null}
                {pictured.status === "rejected" ? (
                  <span className="take-rejected">Rejected</span>
                ) : null}
              </button>
              <select
                aria-label={`What ${pictured.name} is to the take`}
                className="take-ref-role"
                value={reference.role}
                disabled={frozen}
                onChange={(event) => {
                  const role = event.target.value;
                  onEdit((each) => ({
                    ...each,
                    references: each.references.map((item) =>
                      item.tag === reference.tag ? { ...item, role } : item,
                    ),
                  }));
                }}
              >
                {[...new Set([reference.role, ...roles])].map((role) => (
                  <option key={role} value={role}>
                    {role}
                  </option>
                ))}
              </select>
              <input
                className="take-ref-note"
                aria-label={`What to take from ${pictured.name}`}
                placeholder="What to take from it"
                value={reference.note ?? ""}
                disabled={frozen}
                onChange={(event) => {
                  const note = event.target.value;
                  onEdit((each) => ({
                    ...each,
                    references: each.references.map((item) =>
                      item.tag === reference.tag ? { ...item, note } : item,
                    ),
                  }));
                }}
              />
              {frozen ? null : (
                <IconButton
                  label={`Take ${pictured.name} out of the take`}
                  onClick={() => {
                    onEdit((each) =>
                      removeReference(each, reference.tag, pictured.name),
                    );
                  }}
                >
                  <X className="size-3" aria-hidden="true" />
                </IconButton>
              )}
            </li>
          );
        })}
        {frozen || services === null ? null : (
          <li>
            <button
              type="button"
              className="ui-default"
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
              <Plus className="size-3.5" aria-hidden="true" />
              Add from the library
            </button>
          </li>
        )}
      </ul>
      {adding && !frozen ? (
        <ul className="take-library" aria-label="Library entries to add">
          {library === null ? (
            <li className="ui-hint">Reading the library…</li>
          ) : (
            pickable(library, named).map(({ asset, standing }) => (
              <li key={asset.id}>
                <button
                  type="button"
                  className="take-library-entry"
                  onClick={() => {
                    onAdd(
                      asset,
                      SECTION_ROLES[asset.section.toLowerCase()] ?? "other",
                    );
                    setAdding(false);
                  }}
                >
                  {asset.thumbnail_url === null ? null : (
                    <img src={asset.thumbnail_url} alt="" />
                  )}
                  <span>{asset.name}</span>
                  <span className="mono ui-hint">{asset.tag}</span>
                  {standing === "approved" ? (
                    <span className="take-approved">Approved</span>
                  ) : null}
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
 * Renders a take's time as a bar drawn to scale, a stretch per beat.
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
          {secondsSaid(beat.start)}–{secondsSaid(beat.end)}s
        </span>
      ))}
    </div>
  );
}

/** Props of {@link Peek}. */
interface PeekProps {
  /** Where it points from: the middle of the chip's lower edge, in the window. */
  at: { x: number; y: number };
  /** The picture. */
  picture: Pictured | null;
  /** The pointer came onto it, so it stays. */
  onStay: () => void;
  /** The pointer left it. */
  onLeave: () => void;
  /** Opens the picture in the viewer. */
  onOpen: () => void;
}

/**
 * Renders a reference's larger picture under the chip the pointer, the focus, or a tap is on; a
 * press on it opens the picture in the viewer.
 *
 * @param props The component's props.
 * @returns The picture.
 */
function Peek({ at, picture, onStay, onLeave, onOpen }: PeekProps) {
  if (picture === null) {
    return null;
  }
  const width = 224;
  const left = Math.min(
    Math.max(at.x - width / 2, 8),
    window.innerWidth - width - 8,
  );
  return (
    <div
      className="take-peek"
      style={{ left, top: at.y + 6, width }}
      onPointerEnter={onStay}
      onPointerLeave={onLeave}
    >
      <button
        type="button"
        className="take-peek-open"
        aria-label={`Open ${picture.name} larger`}
        onClick={onOpen}
      >
        {picture.url === null && picture.thumb === null ? null : (
          <img src={picture.url ?? picture.thumb ?? ""} alt="" />
        )}
        <span>{picture.name}</span>
      </button>
    </div>
  );
}

/** Props of {@link ChipText}. */
interface ChipTextProps {
  /** The words, tags written as themselves. */
  value: string;
  /** The tags the take names, which show as chips. */
  named: ReadonlySet<string>;
  /** A tag's name and picture. */
  chip: (tag: string) => Pictured;
  /** What the words are, as their accessible name. */
  label: string;
  /** Whether they can be edited. */
  disabled: boolean;
  /**
   * Called with the words as they are edited.
   *
   * @param text The words.
   * @param first Whether this is the first change since the field was entered.
   */
  onChange: (text: string, first: boolean) => void;
  /** Shows or hides a chip's larger picture. */
  onPeek: (tag: string | null, element: Element | null) => void;
  /** A chip was pressed: a tap shows its picture, a click opens it in the viewer. */
  onView: (tag: string, element: Element) => void;
}

/**
 * Writes runs of words and chips into an editable element, replacing what it held.
 *
 * @param element The element.
 * @param segments The runs.
 * @param chip A tag's name.
 */
function draw(
  element: HTMLElement,
  segments: readonly Segment[],
  chip: (tag: string) => Pictured,
): void {
  element.replaceChildren(
    ...segments.map((segment) => {
      if (segment.kind === "text") {
        return document.createTextNode(segment.text);
      }
      const span = document.createElement("span");
      span.className = "take-chip";
      span.contentEditable = "false";
      span.dataset.tag = segment.tag;
      span.textContent = chip(segment.tag).name;
      return span;
    }),
  );
}

/**
 * Reads the words an editable element holds, each chip as its tag.
 *
 * @param node The element.
 * @returns The words.
 */
function read(node: Node): string {
  let text = "";
  node.childNodes.forEach((child) => {
    if (child instanceof HTMLElement && child.dataset.tag !== undefined) {
      text += child.dataset.tag;
    } else if (child instanceof HTMLBRElement) {
      text += " ";
    } else if (child instanceof HTMLElement) {
      text += read(child);
    } else {
      text += child.textContent ?? "";
    }
  });
  return text;
}

/**
 * Renders words the person edits in place, the tags the take names as chips that live through the
 * edits around them; a tag typed in, such as `@mara`, becomes a chip as the field is left.
 *
 * The element is drawn from the words whenever they change from outside it (an undo, a reset)
 * and while it is not being typed in, so the caret never jumps under the person's hand.
 *
 * @param props The component's props.
 * @returns The words.
 */
function ChipText({
  value,
  named,
  chip,
  label,
  disabled,
  onChange,
  onPeek,
  onView,
}: ChipTextProps) {
  const ref = useRef<HTMLDivElement>(null);
  const typing = useRef(false);
  const changed = useRef(false);
  useLayoutEffect(() => {
    const element = ref.current;
    if (element !== null && !typing.current) {
      draw(element, segmentsOf(value, named), chip);
    }
  }, [value, named, chip]);
  return (
    <div
      ref={ref}
      className="take-text"
      role="textbox"
      aria-label={label}
      aria-multiline="true"
      aria-readonly={disabled}
      contentEditable={!disabled}
      suppressContentEditableWarning
      spellCheck
      onFocus={() => {
        typing.current = true;
        changed.current = false;
      }}
      onBlur={(event) => {
        typing.current = false;
        draw(
          event.currentTarget,
          segmentsOf(read(event.currentTarget), named),
          chip,
        );
      }}
      onInput={(event) => {
        onChange(read(event.currentTarget), !changed.current);
        changed.current = true;
      }}
      onKeyDown={(event) => {
        if (event.key === "Enter") {
          event.preventDefault();
        }
      }}
      onPaste={(event) => {
        event.preventDefault();
        const words = event.clipboardData
          .getData("text/plain")
          .replace(/\s*\n\s*/g, " ");
        const selection = window.getSelection();
        const range =
          selection?.rangeCount === 0 ? null : selection?.getRangeAt(0);
        if (range === null || range === undefined) {
          return;
        }
        range.deleteContents();
        const node = document.createTextNode(words);
        range.insertNode(node);
        range.setStartAfter(node);
        range.collapse(true);
        selection?.removeAllRanges();
        selection?.addRange(range);
        onChange(read(event.currentTarget), !changed.current);
        changed.current = true;
      }}
      onPointerOver={(event) => {
        const target =
          event.target instanceof Element
            ? event.target.closest("[data-tag]")
            : null;
        onPeek(
          target instanceof HTMLElement ? (target.dataset.tag ?? null) : null,
          target,
        );
      }}
      onPointerLeave={() => {
        onPeek(null, null);
      }}
      onClick={(event) => {
        const target =
          event.target instanceof Element
            ? event.target.closest("[data-tag]")
            : null;
        if (target instanceof HTMLElement && target.dataset.tag !== undefined) {
          onView(target.dataset.tag, target);
        }
      }}
    />
  );
}
