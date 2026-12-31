/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * The demo's agent: a sample of the skills, tools, subagents, and ways the control plane lists, all of its dials
 * and rules, and settings that are kept in memory (`/admin/?demo`).
 *
 * Its uses are made up, a trial scores a way by the words it shares with the request, and its model is a script:
 * the control plane's own scoring and its model are only reached by a deployment.
 * @module
 */
import { AdminError, type TriedRequest } from './api';
import { byPriority, offeredTo, type Controls, type FirstStep, type PastVersion, type Preview, type StoredControls, type Workings } from './workings';

/** What the demo's agent has, with nothing set. */
export const DEMO_WORKINGS: Workings = {
  controls: {},
  version: null,
  ready: true,
  dials: [
    {
      id: 'effort',
      group: 'Thinking',
      label: 'Effort',
      help: 'How hard the agent thinks on its own work. Higher is slower and costs more.',
      kind: 'choice',
      shipped: 'high',
      least: 0,
      most: 0,
      step: 1,
      unit: '',
      choices: [
        { value: 'low', label: 'Low' },
        { value: 'medium', label: 'Medium' },
        { value: 'high', label: 'High' },
        { value: 'xhigh', label: 'Extra high' },
        { value: 'max', label: 'Maximum' },
      ],
    },
    {
      id: 'opening_effort',
      group: 'Thinking',
      label: 'Effort while finding ideas',
      help: "Used while a film's story, look, and cast are still being found. Never above Effort.",
      kind: 'choice',
      shipped: 'medium',
      least: 0,
      most: 0,
      step: 1,
      unit: '',
      choices: [
        { value: 'low', label: 'Low' },
        { value: 'medium', label: 'Medium' },
        { value: 'high', label: 'High' },
        { value: 'xhigh', label: 'Extra high' },
        { value: 'max', label: 'Maximum' },
      ],
    },
    {
      id: 'helper_effort',
      group: 'Thinking',
      label: "Subagents' effort",
      help: 'How hard its subagents think.',
      kind: 'choice',
      shipped: 'same',
      least: 0,
      most: 0,
      step: 1,
      unit: '',
      choices: [
        { value: 'same', label: 'Same as the agent' },
        { value: 'low', label: 'Low' },
        { value: 'medium', label: 'Medium' },
        { value: 'high', label: 'High' },
        { value: 'xhigh', label: 'Extra high' },
        { value: 'max', label: 'Maximum' },
      ],
    },
    {
      id: 'thinking',
      group: 'Thinking',
      label: 'Extended thinking',
      help: 'Whether it reasons before it answers.',
      kind: 'switch',
      shipped: true,
      least: 0,
      most: 0,
      step: 1,
      unit: '',
      choices: [],
    },
    {
      id: 'context_tokens',
      group: 'Thinking',
      label: 'Memory of one conversation',
      help: 'How much of a conversation is read before the older part is summarized. More remembers longer and costs more per step.',
      kind: 'number',
      shipped: 150000,
      least: 100000,
      most: 500000,
      step: 10000,
      unit: 'tokens',
      choices: [],
    },
    {
      id: 'tool_loading',
      group: 'Tools',
      label: 'How tools are given',
      help: "On demand sends each conversation the tools its kind of project starts with and loads the rest when they are needed, so it starts light. All at once sends every tool's instructions with every request.",
      kind: 'choice',
      shipped: 'on_demand',
      least: 0,
      most: 0,
      step: 1,
      unit: '',
      choices: [
        { value: 'up_front', label: 'All at once' },
        { value: 'on_demand', label: 'On demand (search)' },
      ],
    },
    {
      id: 'decide_seconds',
      group: 'Pace',
      label: 'Go on with the recommended answer after',
      help: 'How long a question with a recommended answer waits before the page answers it. 0 always waits for the person.',
      kind: 'number',
      shipped: 60,
      least: 0,
      most: 600,
      step: 5,
      unit: 'seconds',
      choices: [],
    },
    {
      id: 'quiet_steps',
      group: 'Pace',
      label: 'Steps in silence before a nudge',
      help: 'After this many steps with nothing written, the agent is told to say where it is.',
      kind: 'number',
      shipped: 5,
      least: 1,
      most: 40,
      step: 1,
      unit: 'steps',
      choices: [],
    },
    {
      id: 'quiet_reminders',
      group: 'Pace',
      label: 'Nudges to speak, per turn',
      help: '0 turns them off.',
      kind: 'number',
      shipped: 2,
      least: 0,
      most: 10,
      step: 1,
      unit: 'nudges',
      choices: [],
    },
    {
      id: 'picture_seconds',
      group: 'Pace',
      label: 'Engine work before a picture is asked for',
      help: 'After this much work on a machine with nothing shown, the agent is told to show it.',
      kind: 'number',
      shipped: 120,
      least: 30,
      most: 1200,
      step: 10,
      unit: 'seconds',
      choices: [],
    },
    {
      id: 'picture_reminders',
      group: 'Pace',
      label: 'Nudges to show a picture, per turn',
      help: '0 turns them off.',
      kind: 'number',
      shipped: 2,
      least: 0,
      most: 10,
      step: 1,
      unit: 'nudges',
      choices: [],
    },
    {
      id: 'fits',
      group: 'Picking a way',
      label: 'How sure a match has to be',
      help: 'The least score at which a request is matched to one way of making. Higher answers “nothing fits” more often and leaves the choice to the agent.',
      kind: 'number',
      shipped: 4.0,
      least: 1,
      most: 20,
      step: 0.5,
      unit: 'points',
      choices: [],
    },
    {
      id: 'also',
      group: 'Picking a way',
      label: 'Runners-up shown to the agent',
      help: 'How many near matches it sees beside the best one.',
      kind: 'number',
      shipped: 3,
      least: 0,
      most: 8,
      step: 1,
      unit: 'ways',
      choices: [],
    },
    {
      id: 'measured_percent',
      group: 'Picking a way',
      label: 'Projects that follow measured results',
      help: 'The share of projects where the generation model is picked by how it did before, not by the shipped order. A model a person chose in Settings always stands.',
      kind: 'number',
      shipped: 0,
      least: 0,
      most: 100,
      step: 5,
      unit: '%',
      choices: [],
    },
    {
      id: 'turn_budget_usd',
      group: 'Limits',
      label: 'Model cost of one turn',
      help: 'What one message may cost in model use, for people who set no limit of their own.',
      kind: 'number',
      shipped: 15.0,
      least: 0.5,
      most: 100,
      step: 0.5,
      unit: 'USD',
      choices: [],
    },
    {
      id: 'turn_limit',
      group: 'Limits',
      label: 'Steps of one turn',
      help: 'The most steps one message may take, for people who set no limit of their own.',
      kind: 'number',
      shipped: 200,
      least: 10,
      most: 1000,
      step: 10,
      unit: 'steps',
      choices: [],
    },
  ],
  rules: [
    {
      id: 'take_first',
      label: 'Approve the shot before it is made',
      help: 'No video is generated until the person approves its shot on a card.',
      off: 'The agent may generate a video straight away. It costs credits with nobody having seen the shot.',
    },
    {
      id: 'look_first',
      label: 'Show the look on every take',
      help: "No take is shown without a look: its card names one, chosen, which the person can change before Generate.",
      off: 'The agent may show shots in a look it chose itself.',
    },
    {
      id: 'story_first',
      label: 'Show the story first',
      help: 'On a story film, the first paid picture waits until a numbered story is in the conversation.',
      off: 'It may draw before the story was shown.',
    },
    {
      id: 'words_first',
      label: 'Show the words before they are voiced',
      help: 'A narration waits, once in a project, until its words are in the conversation.',
      off: 'It may voice a line the person never read.',
    },
    {
      id: 'sound_always',
      label: 'Every video has sound',
      help: 'A silent video is refused unless the person asked for silence or a recording goes over it.',
      off: 'It may make and deliver silent videos.',
    },
    {
      id: 'answer_first',
      label: 'Answer the person before working on',
      help: 'A question or a message sent during work is answered in words before the next call runs.',
      off: 'It may keep working and answer at the end.',
    },
    {
      id: 'show_before_asking',
      label: 'Show what a question is about',
      help: 'A question like “should I use this one?” is sent back when nothing is on screen yet.',
      off: 'It may ask about something the person cannot see.',
    },
    {
      id: 'short_endings',
      label: 'End short work in a line',
      help: 'After a short video or a file, a next-steps question is sent back once in a project.',
      off: 'It may end small jobs with a question card.',
    },
    {
      id: 'never_hand_back',
      label: 'Never hand its work back',
      help: 'When it says it cannot make music or a voice, or asks for a plug-in, it is corrected, and the third time the music is made for it.',
      off: 'What it refuses stays refused.',
    },
    {
      id: 'draft_pictures',
      label: 'Quick pictures while finding ideas',
      help: "Until a film's story and cast are approved, pictures are drawn small, which is quicker.",
      off: 'Every picture is drawn at full size, slower and at a higher price.',
    },
  ],
  bounds: {
    priority: 50,
    priority_most: 100,
    weight: 1.0,
    weight_most: 3.0,
    house_rules: 6000,
    when: 1024,
    note: 600,
    tiers: ['inherit', 'balanced', 'light'],
    every_discipline: 'all',
  },
  disciplines: [
    { id: 'media', name: 'Media' },
    { id: 'music', name: 'Music' },
    { id: 'art', name: 'Art' },
    { id: 'design', name: 'Design' },
    { id: 'photography', name: 'Photography' },
    { id: 'animation', name: 'Animation' },
    { id: 'games', name: 'Games' },
    { id: 'architecture', name: 'Architecture' },
    { id: 'fashion', name: 'Fashion' },
    { id: 'writing', name: 'Writing' },
    { id: 'technology', name: 'Technology' },
    { id: 'experiences', name: 'Experiences' },
  ],
  tools: [
    {
      name: 'ask_user',
      description: 'Ask the person for a decision only they can make that changes the direction of substantial work (a look to choose, a long or large step, the scope of a big piece), or…',
      activity: 'curious',
      tokens: 476,
      reads: false,
      approval: false,
      askable: false,
      core: true,
      uses: 0,
    },
    {
      name: 'media_route',
      description: 'Plan a media request before anything is made. Interpret the request in its language and pass the deliverable, whether its story, cast, and picture are locked on one card…',
      activity: 'analyzing',
      tokens: 1322,
      reads: true,
      approval: false,
      askable: false,
      core: true,
      uses: 37,
    },
    {
      name: 'generate_image',
      description: "Generate images with the person's image model, a preset, or any image model of the catalog.",
      activity: 'creating',
      tokens: 879,
      reads: false,
      approval: false,
      askable: true,
      core: true,
      uses: 74,
    },
    {
      name: 'generate_video',
      description: 'For exact opening or closing frames and motion guides use media_edit with explicit roles.',
      activity: 'creating',
      tokens: 1358,
      reads: false,
      approval: false,
      askable: true,
      core: false,
      uses: 21,
    },
    {
      name: 'show_take',
      description: 'Only once the look is chosen: a style they picked, a picture of theirs, or their own words in `look`.',
      activity: 'creating',
      tokens: 1821,
      reads: false,
      approval: false,
      askable: false,
      core: true,
      uses: 58,
    },
    {
      name: 'generate_audio',
      description: "Make sound: music, a film's score, a song, or an instrumental, which a music model composes and plays from your description (kind music); an effect or an ambience (kind…",
      activity: 'creating',
      tokens: 1018,
      reads: false,
      approval: false,
      askable: true,
      core: false,
      uses: 5,
    },
    {
      name: 'media_edit',
      description: 'Apply one specialized edit to media already in the project library. Choose by intent and give library tags by role.',
      activity: 'creating',
      tokens: 1130,
      reads: false,
      approval: false,
      askable: true,
      core: false,
      uses: 42,
    },
    {
      name: 'game_world',
      description: "Change the world of the Three.js game on the person's Screen, in place: that game is the game, and this is how its world changes.",
      activity: 'creating',
      tokens: 2166,
      reads: false,
      approval: false,
      askable: true,
      core: false,
      uses: 79,
    },
    {
      name: 'show_ui',
      description: 'Answer with an interactive card: something the person sees, plays with, and locks in, where prose or a list of options would make them imagine it.',
      activity: 'creating',
      tokens: 3468,
      reads: false,
      approval: false,
      askable: false,
      core: true,
      uses: 26,
    },
    {
      name: 'shader_render',
      description: 'Render a shader to a PNG still or an MP4 kept in the library.',
      activity: 'creating',
      tokens: 5325,
      reads: false,
      approval: false,
      askable: true,
      core: false,
      uses: 63,
    },
    {
      name: 'social_post',
      description: "Post to one of this project's socials (a Discord channel, or an Instagram, TikTok, YouTube, or X account connected in it), as the project's state lists them: words, with…",
      activity: 'processing',
      tokens: 671,
      reads: false,
      approval: true,
      askable: false,
      core: false,
      uses: 10,
    },
    {
      name: 'ads',
      description: "Meta Ads and Google Ads, through the ad accounts the person connected in this project, which the project's state lists.",
      activity: 'processing',
      tokens: 1529,
      reads: false,
      approval: true,
      askable: false,
      core: false,
      uses: 47,
    },
  ],
  skills: [
    {
      name: 'animated-short',
      description: 'Make an animated short of 20 to 45 seconds for a feed, or one shot of it, from generated pictures and video - a painted 2D story, a 3D character short, a cutaway or…',
      disciplines: ['animation', 'media'],
      tokens: 3382,
      source: '',
      uses: 11,
    },
    {
      name: 'cinematic',
      description: 'Direct a generated, acted, cinematic video with someone who has never made one, in an art style chosen with them from pictures (live action, animation, or another kind…',
      disciplines: ['animation', 'media'],
      tokens: 7262,
      source: '',
      uses: 48,
    },
    {
      name: 'cutroom',
      description: 'Edit video by code in the Cut Room, an engine with no application to click, or with the same commands on your workspace: map footage (a frame a second, scene cuts, a…',
      disciplines: ['animation', 'media'],
      tokens: 9379,
      source: '',
      uses: 85,
    },
    {
      name: 'games',
      description: "Start and steer a Games project by its kind (Three.js game, Unreal Engine game, World, or Game assets) once the work goes past the kind's opening card, which the first…",
      disciplines: ['games'],
      tokens: 3377,
      source: '',
      uses: 32,
    },
    {
      name: 'motion',
      description: 'Make a motion-graphics video drawn in code in the Cut Room (`cutroom motion`) from an idea, a script, or a voice-over, every piece landing on the word that names it, in…',
      disciplines: ['animation', 'media'],
      tokens: 3193,
      source: '',
      uses: 69,
    },
    {
      name: 'movie',
      description: 'Make longer work with the person as director, generated shot by shot from the first idea to the cut - a film over three minutes, an episode or a series planned as a…',
      disciplines: ['animation', 'media'],
      tokens: 6733,
      source: '',
      uses: 16,
    },
    {
      name: 'pdf',
      description: 'Make or work on PDFs in the workspace: one PDF of pictures or pages (a storyboard, a lookbook), merge, split, rotate, watermark, encrypt, fill a form, extract tables or…',
      disciplines: ['all'],
      tokens: 2620,
      source: 'https://github.com/anthropics/skills',
      uses: 53,
    },
    {
      name: 'previs-film',
      description: 'Makes a generated film scene whose camera, blocking, and timing are settled first in a rough 3D draft, then written into the prompt as numbers, with a style learned as…',
      disciplines: ['all'],
      tokens: 1866,
      source: '',
      uses: 0,
    },
    {
      name: 'storytelling',
      description: "How a video's story holds attention from its first frame to the moment someone sends it to a friend, in five steps (stop, stay, feel, finish, send), each a rule with its…",
      disciplines: ['animation', 'experiences', 'games', 'media', 'writing'],
      tokens: 3614,
      source: '',
      uses: 37,
    },
    {
      name: 'unreal',
      description: "Build and work on an Unreal Engine game on a cloud machine, from a ready-made template or from a GitHub repository a whole team shares, leaving the team's branches and…",
      disciplines: ['architecture', 'experiences', 'games'],
      tokens: 11023,
      source: '',
      uses: 74,
    },
    {
      name: 'video',
      description: 'Start and steer any video project. Open it in a Media project as the work begins, and in an Animation project that makes a video or a Parable, to choose the road from…',
      disciplines: ['animation', 'media'],
      tokens: 5223,
      source: '',
      uses: 21,
    },
    {
      name: 'walkable-worlds',
      description: 'Build a small first-person 3D place a person walks through in their browser (a room, a yard, a ruin, a rooftop at dusk) as one self-contained Three.js page published as…',
      disciplines: ['architecture', 'art', 'experiences', 'games'],
      tokens: 3055,
      source: '',
      uses: 58,
    },
  ],
  agents: [
    {
      name: 'ads',
      title: 'Ads specialist',
      description: "Manages the person's Meta Ads and Google Ads toward the project's ads plan.",
      model: 'inherit',
      disciplines: ['all'],
      tools: ['ads'],
      skills: ['ads'],
      engine: false,
      uses: 22,
    },
    {
      name: 'animation',
      title: 'Animation agent',
      description: 'Generates moving picture from library references. Hand it an animation test (a few seconds at the lowest resolution that show whether a character, a place, or a look…',
      model: 'balanced',
      disciplines: ['all'],
      tools: ['library_list', 'library_upsert', 'generate_image', 'generate_video', 'video_frame', 'media_route'],
      skills: [],
      engine: false,
      uses: 59,
    },
    {
      name: 'art-direction',
      title: 'Art direction agent',
      description: 'Explores how a project could look. Hand it the story or subject, the audience, the aspect ratio, and any references, and it returns two or three visual directions that…',
      model: 'inherit',
      disciplines: ['all'],
      tools: ['library_list', 'library_upsert', 'generate_image', 'fal_models', 'fal_model'],
      skills: [],
      engine: false,
      uses: 6,
    },
    {
      name: 'builder',
      title: 'Builder agent',
      description: 'Writes and tests code for one self-contained piece of a bigger work: a script or a stretch of the world of a Three.js game, a page or a small tool built on the…',
      model: 'balanced',
      disciplines: ['all'],
      tools: ['workspace', 'preview', 'library_list', 'library_look', 'library_read', 'library_keep'],
      skills: ['games', 'studio'],
      engine: false,
      uses: 43,
    },
    {
      name: 'character-design',
      title: 'Character design agent',
      description: "Designs one character of a large library, such as a season's, where more than about six entries are made at once; one to four pictures are the agent's own calls in one…",
      model: 'balanced',
      disciplines: ['animation', 'art', 'design', 'experiences', 'fashion', 'games', 'media', 'writing'],
      tools: ['library_list', 'library_upsert', 'generate_image', 'fal_models', 'fal_model'],
      skills: [],
      engine: false,
      uses: 80,
    },
    {
      name: 'filmcraft',
      title: 'FilmCraft agent',
      description: "Does one self-contained job in a FilmCraft engine that is already running, by the filmcraft skill's recipes where the engine has a skill.",
      model: 'balanced',
      disciplines: ['all'],
      tools: ['engine_call', 'engine_exec', 'engine_files', 'engine_import', 'engine_screenshot', 'preview'],
      skills: ['filmcraft'],
      engine: true,
      uses: 27,
    },
    {
      name: 'cutroom',
      title: 'Cut Room agent',
      description: "Does one self-contained job in a Cut Room engine that is already running, by the cutroom skill's recipes where the engine has a skill.",
      model: 'balanced',
      disciplines: ['all'],
      tools: ['engine_call', 'engine_exec', 'engine_files', 'engine_import', 'engine_screenshot', 'preview'],
      skills: ['cutroom'],
      engine: true,
      uses: 64,
    },
  ],
  approaches: [
    {
      id: 'long-takes-film',
      name: 'Acted film in long takes',
      group: 'cinema',
      what: 'A generated, acted film of up to three minutes with dialogue, made in takes of up to 43 seconds and cut into shots.',
      good_for: 'Short dramas, cinematic stories, and trailers where characters act and speak.',
      skill: 'cinematic',
      models: ['kling-draft', 'happy-wan', 'storyboard', 'nano-banana-2'],
    },
    {
      id: 'vertical-episodes',
      name: 'Vertical show, episode by episode',
      group: 'cinema',
      what: 'A serial drama in vertical episodes, each one begun from the last frame of the one before.',
      good_for: 'Series for phone feeds where the same cast comes back in every episode.',
      skill: 'cinematic',
      models: ['kling-draft'],
    },
    {
      id: 'short-shots-film',
      name: 'Mini film in short shots',
      group: 'cinema',
      what: 'A quiet vertical film of 10 to 90 seconds: a still for every shot, a clip from every still, and a few subtitled lines.',
      good_for: 'Small stories with a turn at the end, told without long acting takes.',
      skill: 'cinematic',
      models: ['nano-banana-2', 'bytedance/seedance-2.5/image-to-video'],
    },
    {
      id: 'one-take-clip',
      name: 'One clip',
      group: 'cinema',
      what: 'A short video of one place, moment, person, or thing, made as a single take in an art style you pick.',
      good_for: 'A lighthouse in a storm, a product turning, a picture brought to life.',
      skill: 'video',
      models: ['kling-draft'],
    },
    {
      id: 'animated-story',
      name: 'Animated short',
      group: 'animation',
      what: 'A painted or 3D character story of 20 to 45 seconds, with the look locked in stills before anything moves.',
      good_for: 'Feed-length stories, character pieces, and physics or action moments.',
      skill: 'animated-short',
      models: ['kling-draft', 'nano-banana-2'],
    },
    {
      id: 'motion-graphics',
      name: 'Motion graphics in your own look',
      group: 'explainers and motion',
      what: 'An explainer drawn in code, in a style made from your words or pictures, with every piece landing on the word that names it.',
      good_for: 'Animated explainers and branded videos from an idea, a script, or a voice-over.',
      skill: 'motion',
      models: [],
    },
    {
      id: 'vertical-clips',
      name: 'Vertical clips from a long video',
      group: 'edit and social',
      what: 'The best moments of a recording cut to vertical clips with captions and a hook.',
      good_for: 'Turning streams, talks, and gameplay into posts.',
      skill: 'cutroom',
      models: [],
    },
    {
      id: 'blender-animation',
      name: '3D animation and renders',
      group: '3D and engines',
      what: 'Models, turntables, fly-arounds, and simulations built and rendered in Blender while you watch.',
      good_for: 'Products, buildings, logos, and things that fall, drape, or flow.',
      skill: 'blender',
      models: [],
    },
    {
      id: 'composed-score',
      name: 'Composed score',
      group: 'music',
      what: 'Music written note by note and played on recorded instruments, with separate parts and exact timing.',
      good_for: 'Film scores, themes, loops, and anything you want to change one part at a time.',
      skill: 'soundcraft',
      models: [],
    },
  ],
  used: {
    days: 7,
    turns: 214,
  },
};


/** The saved versions, newest first. */
const versions: PastVersion[] = [];

/**
 * Reads the settings in use.
 *
 * @returns The newest version's, or none.
 */
function stored(): StoredControls {
  const [newest] = versions;
  return { controls: newest?.controls ?? {}, version: newest ?? null, ready: true };
}

/**
 * Reads everything the agent has, with the settings in use.
 *
 * @returns What the view opens on.
 */
export function demoAgent(): Workings {
  return { ...DEMO_WORKINGS, ...stored() };
}

/**
 * Puts settings in use, refused where they were made from another version as the control plane refuses them.
 *
 * @param controls The settings.
 * @param note What the operator says of them.
 * @param after The version they were made from.
 * @returns The settings in use.
 * @throws AdminError 409 where another version was saved since.
 */
export function saveDemoAgent(controls: Controls, note: string, after: number | null): StoredControls {
  if ((versions[0]?.id ?? null) !== after) {
    throw new AdminError(409, 'Someone saved other changes since you opened this page. Reload it, then make yours again.');
  }
  versions.unshift({ id: (after ?? 0) + 1, note, created_at: new Date().toISOString(), controls });
  return stored();
}

/**
 * Lists the saved versions.
 *
 * @returns Them, newest first.
 */
export function demoVersions(): PastVersion[] {
  return [...versions];
}

/**
 * Works out a trial of a request.
 *
 * @param tried The request and the settings.
 * @returns What the demo decides.
 */
export function previewDemoAgent({ text, discipline, controls }: TriedRequest): Preview {
  const { bounds, tools, skills, agents, approaches, dials } = DEMO_WORKINGS;
  const every = bounds.every_discipline;
  const typed = new Set(text.toLowerCase().match(/[a-z]{4,}/g) ?? []);
  const dial = (id: string): unknown => controls.dials?.[id] ?? dials.find((one) => one.id === id)?.shipped;
  const fits = Number(dial('fits'));
  const ways = approaches
    .filter((way) => controls.approaches?.[way.id]?.on !== false)
    .map(({ id, name, group, skill, what, good_for }) => {
      const words = new Set(`${name} ${what} ${good_for} ${group}`.toLowerCase().match(/[a-z]{4,}/g) ?? []);
      const base = [...typed].filter((word) => words.has(word)).length * 2.4;
      const weight = controls.approaches?.[id]?.weight ?? bounds.weight;
      return { id, name, group, skill, base, weight, score: base * weight };
    })
    .filter((way) => way.score > 0)
    .toSorted((one, other) => other.score - one.score);
  const offered = byPriority(
    skills.filter(
      (skill) =>
        controls.skills?.[skill.name]?.on !== false &&
        offeredTo(controls.skills?.[skill.name]?.disciplines ?? skill.disciplines, discipline, every),
    ),
    controls,
    bounds.priority,
  );
  const live = tools.filter((tool) => controls.tools?.[tool.name]?.on !== false);
  const carried = live.filter(
    (tool) =>
      dial('tool_loading') !== 'on_demand' || (controls.tools?.[tool.name]?.loading ?? (tool.core ? 'always' : 'searched')) === 'always',
  );
  const best = ways[0];
  return {
    ways,
    fits,
    picked: best !== undefined && best.score >= fits ? best.id : null,
    skills: offered.map(({ name }) => ({ name, priority: controls.skills?.[name]?.priority ?? bounds.priority })),
    agents: agents
      .filter((one) => controls.agents?.[one.name]?.on !== false && offeredTo(one.disciplines, discipline, every))
      .map((one) => one.name),
    carried: carried.map((tool) => tool.name),
    searched: live.filter((tool) => !carried.includes(tool)).map((tool) => tool.name),
    prompt: `The demo has no prompt of its own.${controls.house_rules ? `\n\n# House rules\n\n${controls.house_rules}` : ''}`,
    tokens: { prompt: 2900, tools: carried.reduce((sum, tool) => sum + tool.tokens, 0) },
    asks: { model: 'the demo’s model', usd: 0.12 },
  };
}

/**
 * Answers a trial as a model would.
 *
 * @param tried The request and the settings.
 * @returns A scripted first step: the first skill offered, opened.
 */
export function askDemoAgent(tried: TriedRequest): FirstStep {
  const [first] = previewDemoAgent(tried).skills;
  return {
    model: 'The demo’s model',
    calls: first === undefined ? [] : [{ tool: 'skill', arguments: { name: first.name } }],
    words: 'I’ll start with how this kind of film is made.',
    tokens: { input: 48_200, output: 96 },
    cost_usd: 0.15,
  };
}
