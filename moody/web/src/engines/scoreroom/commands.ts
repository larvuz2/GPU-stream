/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * The commands the page adds to the program's own: what concerns the film, the finished sound,
 * and saving.
 *
 * Each is described here once, for `engine.commands`, `engine.describe`, and the guide, in the
 * shape the program describes its own tools ({@link ScoreRoomTool}); the page carries them out
 * (`room.ts`).
 * @module
 */
import type { ScoreRoomTool } from './contract';

/**
 * A JSON Schema of an object.
 *
 * @param properties The schema of each property.
 * @param required Those that must be given.
 * @returns The schema.
 */
export function object(properties: Record<string, unknown>, required: string[] = []): Record<string, unknown> {
  return { type: 'object', properties, required, additionalProperties: false };
}

/** The schema of a second of the piece. */
export const seconds = { type: 'number', minimum: 0, description: 'Seconds from the start.' };

/**
 * Describes one of the page's commands.
 *
 * @param name The command's name.
 * @param title What a person would call it.
 * @param description What it does.
 * @param readOnly Whether it changes nothing.
 * @param input The schema of its arguments.
 * @returns The command.
 */
export function command(name: string, title: string, description: string, readOnly: boolean, input: unknown): ScoreRoomTool {
  return { name, title, description, area: name.split('.')[0] ?? name, readOnly, input };
}

/** The page's commands. */
export const PAGE_COMMANDS: readonly ScoreRoomTool[] = [
  command(
    'film.info',
    'About the film',
    'The film on screen (name, seconds, width, height, or null), the playhead, the scene markers, and how long the piece is.',
    true,
    object({}),
  ),
  command(
    'film.fit',
    'Match the film’s length',
    'Makes the piece as long as the film by choosing its bars and the tempo nearest the present one, and turns the loop off, so the music plays once under the film.',
    false,
    object({}),
  ),
  command(
    'film.scenes',
    'Mark the scenes',
    'Replaces every scene marker. Names are cut to 24 characters; a scene past the end of the piece is skipped.',
    false,
    object(
      { scenes: { type: 'array', maxItems: 64, items: object({ atSec: seconds, name: { type: 'string' } }, ['atSec', 'name']) } },
      ['scenes'],
    ),
  ),
  command(
    'film.scenes.find',
    'Find the scenes',
    'Finds the film’s cuts from its picture and answers the scenes, each with atSec and a name; mark: true puts them on, in place of the markers there are. A film is searched by itself when it comes on, and marked where the piece had no markers.',
    false,
    object({ mark: { type: 'boolean' } }),
  ),
  command(
    'film.sound',
    'The film’s own sound',
    'How loud the film’s own sound plays under the music, from 0 (silent) to 1.',
    false,
    object({ level: { type: 'number', minimum: 0, maximum: 1 } }, ['level']),
  ),
  command(
    'film.frame',
    'A frame of the film',
    'Writes the film’s picture at a time to /frames/<seconds>.png and answers its path and size.',
    true,
    object({ atSec: seconds }, ['atSec']),
  ),
  command(
    'film.play',
    'Play film and music',
    'Plays film and music together from a time, to another where given. Needs a press on the page first, where the browser holds sound.',
    false,
    object({ fromSec: seconds, toSec: seconds }, ['fromSec']),
  ),
  command('film.stop', 'Stop', 'Stops film and music.', false, object({})),
  command('film.clear', 'Take the film off', 'Takes the film off the page. The piece stays.', false, object({})),
  command(
    'score.render',
    'Render the score',
    'Renders the piece to a WAV cut to the film’s exact length, with a short fade where it is cut and its silences held, in /exports/<name>.wav; answers its path, length, loudness, and true peak, which is -1.5 dB at most: a mix over that is turned down as a whole, by turnedDownDb, so that nothing clips where the film is encoded. A piece saved by an earlier version comes as it is mixed, as it did then (turnedDownDb 0): truePeakDb holds this render under that many dB, -1.5 for a film. score.levels says which of its hits is the loudest. For a picture that follows it, control.export writes the same sound as numbers over time.',
    false,
    object({ name: { type: 'string' }, truePeakDb: { type: 'number', minimum: -20, maximum: 0, description: 'The most its true peak may be; the piece’s own where not given.' } }),
  ),
  command(
    'ui.inspect',
    'Look at the page',
    'The film, the piece’s length, whether it plays, how many sounds and strokes it has, its markers, and whether it is saved.',
    true,
    object({}),
  ),
  command(
    'ui.screenshot',
    'Picture of the page',
    'A PNG of the page as it is, as base64.',
    true,
    object({ data: { type: 'boolean' } }),
  ),
  command('mood.list', 'Moods', 'The moods there are, each a whole piece for a film: id, name, and what it is for.', true, object({})),
  command(
    'mood.paint',
    'Paint a mood',
    'Paints a whole piece in a mood over the film: fits the piece to the film, marks the scenes where given, and moves the mood’s turns to the film’s scene marks where they are near. Answers the sounds made, the strokes, and the piece’s seconds. Waits up to 20 s for a film’s cuts still being looked for. Painting over something needs replace: true.',
    false,
    object(
      {
        mood: { type: 'string', description: 'An id from mood.list.' },
        scenes: { type: 'array', maxItems: 64, items: object({ atSec: seconds, name: { type: 'string' } }, ['atSec', 'name']) },
        replace: { type: 'boolean' },
      },
      ['mood'],
    ),
  ),
  command('file.save', 'Save', 'Saves the piece with the project. notKept in the answer names each file of it that the library does not have yet, with why: save again where one failed.', false, object({})),
  command('file.saveAs', 'Save as', 'Saves the piece with the project under a name.', false, object({ path: { type: 'string' } }, ['path'])),
];

/** What the guide says of the page, ahead of the program's own words. */
export const PAGE_GUIDE = `# Score Room: the film and the piece

The person sees their film above the music. The music's timeline is the clock; the film follows it.

- mood.paint paints a whole piece in one call, already fitted to the film: the quickest start. mood.list names the moods.
- engine.run {steps: [{call, args, as}]} runs up to 60 commands in one call, stopping at the first that fails; "$name" in args stands for the soundId an earlier step kept with as.
- sound.list {for: "hit when the door opens"} finds film sounds (impacts, risers, drones, whoosh, and so on), and sound.add {id, landOnSec} makes one in the piece's key and puts its peak on a cut. sound.palette {for: "sci-fi trailer"} answers a whole set. chain.list and chain.add are effect chains; add the master chain for film or social last. sound.index says what the program has of its own, by purpose.
- film.info says which film is on screen and how long it is; film.fit makes the piece that long, once, before painting.
- The film's cuts are found and marked by themselves when it comes on, so there is no time to guess: film.info answers the markers, film.scenes.find {mark: true} puts them on again, and film.scenes renames or replaces them.
- silence.add {fromSec: 7.5, toSec: 8} holds everything silent ahead of a hit at 8, tails included; undo takes it back where it was the last change, and a fresh piece begins without it. score.levels answers the piece’s moments, the loudest first: the hit it all goes toward belongs at the top.
- A page brought in again with engine_import under its name replaces the one before, at the same path; stage.open shows it. Any other file under a name that is taken gets a number, a page sent to stage.open as html too, and the answer says so (renamed, or page).
- film.play {fromSec, toSec} plays a part with the film; film.sound sets the film's own sound under the music.
- When the person likes it, score.render writes the finished WAV, cut to the film; keep it with library_keep.
- A picture that moves with the music: stage.open {template} or {path, tag, html} shows a web page over the film or in its place, stage.map says what in the music moves what, stage.look pictures it at a second, and stage.export takes it away as one file that runs anywhere. The person does the same under Moving picture. Such a page cannot reach the project, and can still tell others what it is given: give no pictures of the project to a page somebody unknown wrote.
- control.export writes the piece as numbers over time, for a renderer, an editor, or any page to follow; visuals.suited, visuals.look, and visuals.film are for the pictures the program draws by itself.

The rest is the program's own guide.
`;
