/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * AI film: films, animation, storyboards, scripts, editing, VFX, and commercials.
 *
 * Every price and credit figure is read from the catalog where the page is built (the starting
 * credits, a credit's worth, the monthly plans, the idle shutdown), so the copy cannot drift from
 * what the product charges. Model names, clip lengths, and formats are the control plane's
 * (`moody/control/generation.py`) and the skills' (`moody/skills/movie`, `cutroom`, `filmcraft`,
 * `motion`, `hyperframes`, `blender`, `video`), and are written as those sources state them.
 * @module
 */
import { IDLE_SHUTDOWN_MINUTES, catalog } from '../../lib/catalog';
import { creditCount, usd } from '../../lib/format';
import type { ContentPage } from '../types';
import { AGENT_BLENDER, BEYOND_FREE, FREE_COVER, FREE_VIDEO } from './free';

/** How a list reads inside a sentence: “a, b, and c”. */
const listFormat = new Intl.ListFormat('en-US', { style: 'long', type: 'conjunction' });

/** The credits a new account starts with, written as the site writes credits. */
const START_CREDITS = creditCount(catalog.signup_credits);

/** What one credit is worth, in dollars. */
const CREDIT_PRICE = usd(catalog.credit_usd);

/** The price of the cheapest monthly plan, the step after the starting credits. */
const CHEAPEST_PLAN = usd(Math.min(...catalog.plans.map((plan) => plan.usd)));

/** The plans as one phrase: each plan's price a month and the credits it gives a week. */
const PLANS = listFormat.format(
  catalog.plans.map((plan) => `${usd(plan.usd)} a month for ${creditCount(plan.week_credits)} credits a week`),
);

/** The cluster's pages, in the order its hub and the footer list them. */
export const filmPages: readonly ContentPage[] = [
  {
    slug: 'ai-film-maker',
    cluster: 'film',
    keyword: 'ai film maker',
    title: 'AI Film Maker: Write, Shoot, and Cut a Film | Moody AI',
    description:
      'Moody’s AI film maker writes the script with you, designs consistent characters, generates every shot, and cuts the film in a real editor, with sound.',
    eyebrow: 'AI film',
    h1: 'An AI film maker that makes the whole film with you',
    lede: `Moody is an AI film maker: you describe a film, and its agent writes the script with you, designs the characters and places as reference images, generates each shot as a video clip from those references, and cuts the takes together with voices, music, and sound in FilmCraft and the Cut Room. You decide the story, the look, the takes, and the cut; the agent does the making. You can start free, with ${START_CREDITS} credits and no card.`,
    start: {
      discipline: 'media',
      format: 'Film & TV',
      placeholder: 'A short film about a lighthouse keeper who finds a radio that plays tomorrow’s news',
      examples: [
        'A five-minute short about two sisters who run a night bakery, and the customer who only comes at 3 a.m.',
        'I have a 10-page sci-fi script. Help me cast it, find the look, and plan the shots.',
        'A one-minute silent comedy in black and white about a man chasing his hat across Paris',
        'Pitch me three short horror films set in a ski lodge, then let’s make the best one',
      ],
    },
    films: [
      {
        src: '/media/minifilm/the-brass-token.mp4',
        poster: '/media/minifilm/the-brass-token-poster.webp',
        caption: 'Photoreal: “The brass token”. Made with Moody’s tools.',
      },
      {
        src: '/media/motion/theater-cat-mayor.mp4',
        poster: '/media/motion/theater-cat-mayor-poster.webp',
        caption: 'Paper Theater: “The cat who was mayor”. Made with Moody’s tools.',
      },
    ],
    apps: ['filmcraft', 'cutroom', 'soundcraft', 'photocraft', 'blender'],
    sections: [
      {
        heading: 'What an AI film maker does in Moody',
        paragraphs: [
          'Most AI video tools give you one clip from one prompt. A film needs more: a story that holds, the same faces in every scene, coverage to cut between, and sound. Moody, an [AI creative studio](/creative-ai/), treats a film as a production. A project opens with the story, settles the look, builds a library of everything the film shows, tests it in motion, plans the shots, generates them, and edits them. The agent carries each step and asks you at the ones that are yours.',
          'All of it happens in one project in your browser. The conversation is where you and the agent talk; the Library panel holds the characters, places, props, and takes; the Screen shows any app the agent opens; and the Latest panel always has the newest version of the film to play or download, with the versions before it.',
        ],
        bullets: [
          'Story: a logline, a beat sheet, and a script in screenplay form, written with you or taken from yours.',
          'Look: two or three style frames to choose from, then one style line that every prompt repeats.',
          'Library: each character, place, and prop as a tagged entry, such as @mara, with a reference image you approved.',
          'Shots: a shot list with sizes, lenses, moves, and lengths, then one generated clip per shot.',
          'Edit: the takes cut together, with voice-over, music, effects, titles, and color.',
        ],
      },
      {
        heading: 'From an idea to shots with consistent characters',
        paragraphs: [
          'Consistency is the hard part of making a film with AI, and Moody handles it with references rather than luck. Every character, environment, and prop gets a library entry with a one-sentence description and a reference image you approved. When a shot is generated, the agent passes the tags of what is in the frame, and the video model is shown those pictures. A face drawn once is the face the model sees in every later shot.',
          'Shots are generated with Kling 4.5, which takes up to 9 reference pictures a call and makes clips of 3 to 43 seconds, first as 480p drafts and then in 1080p. Stills come from Google’s Nano Banana 2, guided by up to 14 references. You can choose other models under Models in Settings. Each shot arrives with its own ambience and lip-synced lines. The [AI video generator](/ai-video-generator/) page covers the models in detail.',
          'Before any full shot, the agent runs short, low-resolution tests of each main character and place in motion, so a look that drifts is fixed at its reference before money goes into shots.',
        ],
      },
      {
        heading: 'The edit: Cut Room and FilmCraft',
        paragraphs: [
          'Once takes are selected, the agent opens the Cut Room, an editor driven entirely by commands, and assembles the shots in script order at their cut lengths. You watch a small, quick glimpse of each cut, give notes in plain words (“a second more on the door”, “swap shots three and four”), and the full render is made only when you say it is right. It comes out as an H.264 MP4 brought to -14 LUFS, the loudness web platforms play at.',
          'When the film needs a timeline, the work moves into FilmCraft, a full non-linear editor the agent drives through more than 650 commands: shots graded and matched, picture over picture, sound that leads its picture, a mix on tracks, and a ProRes master. FilmCraft can run in your own browser tab with no machine, and you can take the controls and cut by hand at any point. The [AI video editor](/ai-video-editor/) page covers both editors.',
        ],
      },
      {
        heading: 'Voices, music, and sound for the film',
        paragraphs: [
          'A shot’s production sound comes with its picture. Everything else is made on its own and laid in the edit: voice-over and narration with Google’s Gemini 3.8 Flash TTS in thirty voices, directed by a line of tone, pace, and accent; music with MiniMax Music 3, songs or instrumentals up to five minutes; and sound effects with ElevenLabs Sound Effects v3, from half a second to thirty. You hear several takes side by side and choose. For a score written to the locked cut, the agent opens SoundCraft, a digital audio workstation. See the [AI voice generator](/ai-voice-generator/) and the [AI music generator](/ai-music-generator/).',
        ],
      },
      {
        heading: 'What it costs to make a film with AI',
        paragraphs: [
          `A new account starts with ${START_CREDITS} free credits and no card, and one credit is ${CREDIT_PRICE}. Writing, planning, and building the library cost only the agent’s work and the pictures it makes. Generated images, video, and sound are charged at the model’s price; you press Generate on each video’s card unless you turn on “Generate videos without asking” in Settings, and other results say what they cost. Apps on cloud machines are charged by the minute and stop themselves after ${IDLE_SHUTDOWN_MINUTES} minutes unused.`,
          `Most of a film’s money goes into its shots. Each one can be drafted cheaply at 480p, and the takes you like then made at 1080p. ${FREE_VIDEO} Monthly plans start at ${CHEAPEST_PLAN}; the [pricing](/pricing/) page lists them all.`,
        ],
      },
      {
        heading: 'What an AI film maker cannot do yet',
        paragraphs: [
          'Moody’s agent says plainly what failed and what a model cannot do. These are the limits you will meet first:',
        ],
        bullets: [
          'The agent sees a still or four frames of a clip, not its motion, and it does not hear. You judge movement, performance, and sound, and it tells you what to check.',
          'Letters drawn by an image or video model are unreliable, so titles are set in the edit and a real logo goes in as its own file.',
          'A take cannot be made sharper after the fact: a higher resolution is a new take. A shot is continued by giving the take before it as a reference.',
          'A shot is one clip, at most 43 seconds on Kling 4.5, so longer scenes are built from several shots, as on a set.',
        ],
      },
    ],
    steps: [
      {
        title: 'Describe the film',
        body: 'Start a Film & TV project and say where the story comes from: your script, an idea in a line or two, or three pitches from the agent.',
      },
      {
        title: 'Settle the cast and the look',
        body: 'Approve the main characters and pick one of the style frames; the agent builds the library and tests it in motion.',
      },
      {
        title: 'Lock the shot list and generate',
        body: 'Approve the shot list, then each scene is generated, each video from a card with its price, and you choose the takes.',
      },
      {
        title: 'Cut, score, and deliver',
        body: 'The agent assembles the takes, lays voice and music, and renders the cut on your yes, ready to download from the Latest panel.',
      },
    ],
    faq: [
      {
        question: 'Is there a free AI film maker?',
        answer: `Free to start, not free to finish. A new account gets ${START_CREDITS} credits with no card, which cover the conversation, the script, and pictures. ${FREE_VIDEO} Plans start at ${CHEAPEST_PLAN} a month.`,
      },
      {
        question: 'Can AI make a whole film?',
        answer: 'Every picture, voice, and note of music can be generated and cut together, and Moody carries a film from logline to final render. It is made shot by shot, as a film on a set is, with you choosing the story, the look, and the takes. What AI does not do is judge the film for you: the agent cannot watch motion or hear, so the cut is yours to approve.',
      },
      {
        question: 'How long can an AI film be?',
        answer: 'There is no fixed limit on the film. Each generated clip runs 3 to 43 seconds on Kling 4.5, and the film is as many shots as the story needs; the agent plans a short film at two to twenty minutes with shots averaging three to six seconds. A longer film means more shots and a higher generation cost.',
      },
      {
        question: 'Can I use my own script or footage?',
        answer: 'Yes. Paste a script or attach it as a file, and the agent reads all of it and keeps your story and your lines as you wrote them. Footage, photos, music, and logos come in as attachments, uploads in the Library panel, or a Google Drive link, and the editors cut them beside generated shots.',
      },
      {
        question: 'Does it work on a laptop without a GPU?',
        answer: 'Yes. Moody is a web page in a current version of Chrome, Edge, Firefox, or Safari. Generation runs on the model providers’ servers and the apps on cloud machines, so nothing is installed and your computer only plays the stream.',
      },
      {
        question: 'Which apps does the AI film maker use?',
        answer: 'The Cut Room and FilmCraft for the edit, SoundCraft for a score, PhotoCraft for the poster from a frame of the cut, and Blender when a scene needs 3D or a CG element. HyperFrames, when you switch it on, sets titles and motion graphics as code.',
      },
    ],
    related: [
      'ai-filmmaking',
      'ai-movie-maker',
      'ai-film-studio',
      'ai-script-writer',
      'ai-storyboard-generator',
      'ai-video-editor',
      'ai-video-generator',
      'creative-ai',
    ],
    updated: '2026-12-26',
  },
  {
    slug: 'ai-filmmaking',
    cluster: 'film',
    keyword: 'ai filmmaking',
    title: 'AI Filmmaking: You Direct, the Agent Makes It | Moody AI',
    description:
      'AI filmmaking in Moody keeps you directing: you decide story, look, and takes while the agent writes, designs, generates, and edits, asking at every key choice.',
    eyebrow: 'AI film',
    h1: 'AI filmmaking where you stay the director',
    lede: 'AI filmmaking in Moody is a production you direct and an agent carries out: it proposes options with its reasons, you choose, it makes exactly what you chose, shows you the result, and records it. The story, the look, the cast, the takes, and the cut stay your decisions; the writing, designing, generating, and editing are the agent’s work.',
    start: {
      discipline: 'media',
      format: 'Film & TV',
      placeholder: 'A ten-minute drama about a retired boxer teaching his granddaughter to swim',
      examples: [
        'I want to direct a short noir film. Show me three looks before we write anything.',
        'Here is my treatment for a six-minute documentary-style short. Keep my story and help me shoot it.',
        'A two-hander in a stalled elevator, mostly close-ups, about four minutes',
        'Pitch me three quiet sci-fi shorts I could direct in under three minutes each',
      ],
    },
    apps: ['cutroom', 'filmcraft', 'soundcraft', 'photocraft', 'blender'],
    sections: [
      {
        heading: 'The director’s loop: propose, decide, make, show',
        paragraphs: [
          'Every stage of a Moody film runs the same loop. The agent proposes two to four options, its recommendation first, each with a line of why. You pick one or answer in your own words. It makes exactly that, shows it in the conversation, and records it in the library or the project’s documents. Questions come one at a time with the agent’s pick marked, and a choice between pictures comes as a card of pictures rather than a paragraph.',
          'The agent settles the craft questions a professional would settle without asking (prompt wording, file names, the order of work) and tells you what it chose. What is yours, it asks before it goes on:',
        ],
        bullets: [
          'Locking the logline, the beats, and the script',
          'Choosing the visual direction',
          'Approving each character’s and place’s reference image before a test or a shot uses it',
          'Going from tests to shots, and locking the shot list',
          'Choosing takes, and moving from the shots to the edit',
          'Every full render, after you have seen its glimpse',
        ],
      },
      {
        heading: 'The AI filmmaking workflow, stage by stage',
        paragraphs: [
          'The workflow keeps a production’s order, and nothing runs on a cloud machine until there is something to cut. The brief settles the story in a line, the main characters, and the art style, then the length and the audience. From there the story and the library run together, so you see your characters while the script is still being written.',
          'The look is chosen from pictures. The art-direction subagent makes two or three style frames that differ in idea, and the one you pick becomes the film’s style line, a sentence every later prompt repeats word for word. Characters, environments, props, and logos are each designed by a subagent of their own, as candidates to choose from and then a reference sheet you approve. Animation tests follow: four or five seconds of each main character and key place at the lowest resolution, to see whether the look holds in motion. Only then is the shot list written and locked, and the shots generated a scene at a time.',
        ],
      },
      {
        heading: 'How film craft carries over to AI film',
        paragraphs: [
          'Generated film still runs on the rules of the cutting room, and the agent plans with them. A dialogue scene gets a master, an over-the-shoulder on each speaker, close-ups of both, an insert, and a reaction cutaway, because one alternative angle per important beat is what lets the edit fix pace. A continuity sheet for each scene records the time and weather, the light, screen direction, eyelines, wardrobe, and props, and it is checked before every shot of that scene is generated. Each shot is one camera setup with at most one motivated move, or one in two phases, and screen direction keeps to the 180-degree rule.',
          'Takes are kept like takes. Each one is saved with the prompt, the references, the model, and the seed that made it, so a retake changes one known thing and says which. The takes you pass on are marked rejected rather than deleted, so nothing you might want later is lost.',
        ],
      },
      {
        heading: 'Where a filmmaker’s eye is still needed',
        paragraphs: [
          'The agent is honest about what it cannot do. It looks at a still or four frames of a clip, never the motion, and it does not hear. So it checks what frames can show, a face against its reference sheet, hands, and text, and tells you what is yours to judge: the movement, the physics, screen direction, and how a line was spoken. It never calls a take good on its facts alone.',
          'Models still draw letters badly, so on-screen text and real logos are set in the edit. A real person’s likeness or voice, and another brand’s marks, are used only once you confirm you may use them. And your story stays yours: when you bring a script, the agent shapes how it is told and offers any change to what happens as a suggestion, made only when you say yes.',
        ],
      },
      {
        heading: 'AI filmmaking tools in one project',
        paragraphs: [
          'The tools a film passes through are generation models and Moody’s own apps, all inside one project. Shots come from Kling 4.5, stills from Nano Banana 2, voices from Gemini 3.8 Flash TTS, music from MiniMax Music 3, and effects from ElevenLabs. The Cut Room assembles the takes and takes notes; FilmCraft grades and mixes on a timeline; SoundCraft scores the locked cut; PhotoCraft makes the poster from a frame; and Blender blocks a scene in 3D when one needs it. Every app opens on the same project folder, so a file one makes is there for the next. The [AI film studio](/ai-film-studio/) page shows how the departments fit together, and the [AI film maker](/ai-film-maker/) page what comes out.',
        ],
      },
      {
        heading: 'How to start AI filmmaking without a crew',
        paragraphs: [
          'You do not need to know prompt syntax, model settings, or an editor’s shortcuts. Start with an idea and the agent asks what a producer would ask, one question at a time, each with a recommended answer. Because every step is visible (the plan as a checklist, each generation with its cost, each cut as a glimpse), a first project is also a way to learn how a film is put together. If you already know the craft, name lenses, moves, and coverage yourself; the agent uses what you name. [Writing the script](/ai-script-writer/) and [boarding the shots](/ai-storyboard-generator/) each have a page of their own.',
        ],
      },
    ],
    steps: [
      {
        title: 'Set the brief',
        body: 'Answer the opening questions one at a time: the story, the main characters, and the art style, then the length.',
      },
      {
        title: 'Approve the look and the library',
        body: 'Pick a style frame, then approve each character’s and place’s reference before anything uses it.',
      },
      {
        title: 'Test, plan, and shoot',
        body: 'Watch the motion tests, lock the shot list, and choose the takes scene by scene.',
      },
      {
        title: 'Direct the cut',
        body: 'Give notes on each glimpse of the edit until it plays right, then approve the full render.',
      },
    ],
    faq: [
      {
        question: 'What is AI filmmaking?',
        answer: 'AI filmmaking is making a film whose pictures, and often its voices, music, and sound, are generated by AI models rather than filmed. It still has a script, a look, a cast, shots, and an edit. Moody runs those stages with an agent that does the making and asks you at the decisions a director makes.',
      },
      {
        question: 'Does AI filmmaking take the creative decisions away from me?',
        answer: 'Not in Moody. The agent asks about the decisions that shape the film, such as the story and the look, and says which option it recommends. You can take it, answer in your own words, or choose something else; a question left alone for a minute goes on with the recommendation. You can ask for a change at any time, and you can take the controls of the editor at any point.',
      },
      {
        question: 'How do I keep a character consistent across shots?',
        answer: 'Give the character a library entry with an approved reference image, and every shot that shows them is generated with that picture and the same one-sentence description. If a face drifts in the motion tests, the fix is made at the reference, with a clearer turnaround or a face close-up as a second reference, rather than by rewording the shot.',
      },
      {
        question: 'Do I need filmmaking experience?',
        answer: 'No. The agent asks one question at a time with its recommendation marked and explains each choice in a line. Experience lets you direct more precisely, and the agent follows a shot size, a lens, or a move you name.',
      },
      {
        question: 'What does AI filmmaking cost?',
        answer: `Writing and planning cost only the agent’s work; generation is charged at each model’s price, with each video’s price on its card; apps on cloud machines are charged by the minute. The shots are most of the money. Every account starts with ${START_CREDITS} free credits, and the [pricing](/pricing/) page has the monthly plans.`,
      },
    ],
    related: [
      'ai-film-maker',
      'ai-script-writer',
      'ai-storyboard-generator',
      'ai-movie-maker',
      'ai-film-studio',
      'ai-video-editor',
      'ai-creative-agent',
      'image-to-video',
    ],
    updated: '2026-12-25',
  },
  {
    slug: 'ai-movie-maker',
    cluster: 'film',
    keyword: 'ai movie maker',
    title: 'AI Movie Maker: Make a Movie from an Idea | Moody AI',
    description:
      'Make a movie with AI in Moody: short films, episodes, trailers, and vertical shows, generated shot by shot from your idea and cut into a film you can download.',
    eyebrow: 'AI film',
    h1: 'AI movie maker: make a movie from an idea',
    lede: 'Moody’s AI movie maker turns an idea, a logline, or a script into a finished movie file: the agent plans the movie’s length and shots, generates each shot with the same characters throughout, and cuts them into an MP4 with dialogue, music, and sound. It makes short films, episodes, trailers, vertical shows, and music videos.',
    start: {
      discipline: 'media',
      format: 'Film & TV',
      placeholder: 'A three-minute heist movie set in a museum after closing time',
      examples: [
        'A 90-second trailer for a fantasy movie about a girl who can talk to storms',
        'A cozy mystery set on a snowed-in night train, about five minutes, widescreen',
        'Turn my two-page script into a short movie, about two minutes',
        'The first episode of a series about rival food-truck owners in the same parking lot',
      ],
    },
    apps: ['cutroom', 'filmcraft', 'soundcraft', 'photocraft'],
    sections: [
      {
        heading: 'What kind of movie can you make with AI?',
        paragraphs: [
          'A movie project opens on the kind of video it is, and the kind sets the frame, the length, and the pace the agent plans for. These are starting points, and your story can change them:',
        ],
        bullets: [
          'A short film: 16:9, or 21:9 for a scope look, two to twenty minutes, with shots of three to six seconds.',
          'An episode: 16:9, five to twenty-five minutes, with a cold open and a question at the end that the next episode answers. One library serves the whole series.',
          'A trailer: the six to twelve moments that sell the story, made as shots without writing the whole script.',
          'A vertical show: 9:16 episodes of sixty to a hundred and twenty seconds, each ending on a cliffhanger.',
          'A music video: pictures cut to one track, yours or generated, in the frame of where it will play.',
        ],
      },
      {
        heading: 'How long can an AI movie be?',
        paragraphs: [
          'A movie is made of shots, and each shot is one generated clip, as on the [AI film maker](/ai-film-maker/) page. Kling 4.5 makes clips of 3 to 43 seconds, drafted at 480p and then made in 1080p. Each clip is planned at its cut length plus a second of handle on each side, so a two-minute short of four-second shots is about thirty shots, and a ten-minute film runs into the hundreds.',
          'Length is a budget question more than a technical one. The agent offers the shortest length that tells your story and says how many shots it is, on one card where you also set the frame. A long story is split the way television splits one: a series of episodes from one bible, each episode its own shot list.',
        ],
      },
      {
        heading: 'Script to video: how the movie gets made',
        paragraphs: [
          'The agent writes the script with you or reads yours, then breaks it down scene by scene into the characters, places, props, and wardrobe changes the movie needs. Each becomes a library entry with an approved reference image. The shot list gives every shot a size, angle, lens, move, action, line of dialogue, references, length, and resolution, and you lock it.',
          'Shots are generated a scene at a time, one take of each first; you review them together and retake only the shots that need it. Dialogue goes into the prompt as it should be spoken, and the video model returns it lip-synced with the shot’s ambience. Another video model can be chosen under Models in Settings, or named. To bring a single picture to life, see [image to video](/image-to-video/); for prompts with no references, [text to video](/text-to-video/).',
        ],
      },
      {
        heading: 'Cutting the movie together',
        paragraphs: [
          'When a scene has its takes, the Cut Room assembles them in shot-list order at their cut lengths, at the delivery size you chose. Each note is one command: a second more, a flip, a swap, a shot replaced by a retake, a dissolve. Music, narration, and effects are laid on the edit, the music ducked under the voices. You judge a small glimpse after each note, and the full render waits for your yes.',
          'If the movie needs grading shot by shot, a mix on tracks, or a ProRes master, it is assembled in FilmCraft instead, a full editor whose timeline you can cut on yourself. The [AI video editor](/ai-video-editor/) page has the detail.',
        ],
      },
      {
        heading: 'What you get at the end',
        paragraphs: [
          'The finished movie is a file in the project. From the Cut Room it is an H.264 MP4 with AAC sound at -14 LUFS; from FilmCraft it can be a platform preset (YouTube 1080p, Vimeo, TikTok, Reels, or Shorts), a ProRes 422 HQ master, a WAV of the mix, and captions as SRT or VTT. The Latest panel plays the newest version and downloads it, with earlier versions beside it, and a poster can follow from a frame of the cut in PhotoCraft.',
          'With a GitHub repository connected, the script, the bible, the shot list, and the edit notes are committed to a branch of the agent’s own, so the movie’s paperwork lives outside the studio as well.',
        ],
      },
      {
        heading: 'What to expect from an AI movie generator',
        paragraphs: [
          'A generated movie is built from short shots, so a long unbroken take cannot run past a model’s longest clip. A shot’s sound is generated with its picture and cannot be changed afterward: a line that must change is a new take, or a separate voice line laid over it. Faces, hands, and screen direction are what to check in every take, and since the agent sees frames rather than motion, you are the one who watches the movie and says it works.',
        ],
      },
    ],
    steps: [
      {
        title: 'Pick the kind and the idea',
        body: 'Start a Film & TV project, choose script, idea, or three pitches, and say whether it is a short, an episode, a trailer, or a vertical show.',
      },
      {
        title: 'Set the size of the movie',
        body: 'Choose the length and the frame on one card.',
      },
      {
        title: 'Approve the shots',
        body: 'Lock the shot list, then pick takes scene by scene as they are generated.',
      },
      {
        title: 'Download the movie',
        body: 'Give notes on the glimpse, approve the full render, and download the MP4 from the Latest panel.',
      },
    ],
    faq: [
      {
        question: 'Can I make a full-length movie with AI?',
        answer: 'You can, shot by shot, but a feature means hundreds of shots and a generation budget to match. Most people start with a short or a trailer, and the agent recommends the shortest length that tells the story. A series of episodes from one bible is the practical way to tell a long story.',
      },
      {
        question: 'Is there a free AI movie maker?',
        answer: `Every Moody account starts with ${START_CREDITS} free credits and no card. Writing and planning spend only the agent’s work, while pictures and video are charged per result. ${FREE_VIDEO} A movie takes many shots, so it takes a plan, from ${CHEAPEST_PLAN} a month.`,
      },
      {
        question: 'Can the AI movie maker do dialogue and lip sync?',
        answer: 'Yes. Kling 4.5 generates the spoken line with the shot, lip-synced, along with its ambience. Lip sync holds best on one or two sentences a shot, so scripts are written that way. A narrator or voice-over is made separately with Gemini TTS in one of thirty voices.',
      },
      {
        question: 'What resolution and aspect ratios does it make?',
        answer: 'On Kling 4.5, a shot is drafted at 480p and the draft you like is made in 1080p, in 21:9, 16:9, 4:3, 1:1, 3:4, or 9:16. The edit renders at the delivery size you set.',
      },
      {
        question: 'Can I put my own characters or actors in it?',
        answer: 'Yes. A photo becomes a library entry, and its picture is the reference every shot of that character follows. For a real person’s likeness, the agent asks whether you have permission to use it before it generates with it.',
      },
    ],
    related: [
      'ai-film-maker',
      'ai-filmmaking',
      'ai-script-writer',
      'ai-video-editor',
      'text-to-animation',
      'text-to-video',
      'ai-video-generator',
      'image-to-video',
    ],
    updated: '2026-12-25',
  },
  {
    slug: 'ai-film-studio',
    cluster: 'film',
    keyword: 'ai film studio',
    title: 'AI Film Studio: The Whole Production in One Project | Moody',
    description:
      'Moody is an AI film studio in your browser: writing, design, shooting, editing, and sound run by one agent and its apps, in one project with one shared library.',
    eyebrow: 'AI film',
    h1: 'An AI film studio with the whole production in one project',
    lede: 'Moody works as an AI film studio: one project holds the script, the bible of characters and places, the generated shots, the edit, the sound, and the poster, and an agent runs the production across its departments and apps while you direct. Everything shares one library and one project folder, so nothing is exported from one tool and uploaded to the next.',
    start: {
      discipline: 'media',
      format: 'Film & TV',
      placeholder: 'A pilot episode for an animated series about a fox who runs a lost-and-found',
      examples: [
        'Set up the production for a 12-minute short: script, cast, look, shots, and edit',
        'I have a script and a mood board. Run the production and check in with me at each step.',
        'A trailer, a poster, and a 30-second teaser for my short film about a haunted radio station',
        'Build the bible for a six-episode vertical drama set in a hotel kitchen',
      ],
    },
    apps: ['filmcraft', 'cutroom', 'soundcraft', 'photocraft', 'blender'],
    sections: [
      {
        heading: 'A studio’s departments as an agent and its subagents',
        paragraphs: [
          'A film studio is a set of departments that hand work to each other. In Moody the agent is your producer and first point of contact, and it hands self-contained jobs to specialist subagents, several at once when they are independent, while it carries on with you. No design subagent approves its own work: what they make comes back to the conversation as choices for you, one decision at a time.',
        ],
        bullets: [
          'Story writes concepts, beat sheets, scripts, rewrites to notes, and breakdowns; research finds facts and references, with their sources.',
          'Art direction explores two or three looks as style frames; character design and production design make each character, place, prop, and logo, one subagent per entry.',
          'The librarian keeps the library’s tags, descriptions, and approvals in order.',
          'Animation generates the motion tests and each scene’s takes; sound makes versions of songs, effects, and voices to compare.',
          'Review checks a script against its beats, and a shot list against the library, before money is spent.',
        ],
      },
      {
        heading: 'The bible, the library, and the paperwork',
        paragraphs: [
          'The library is the studio’s bible and its vault. Its sections are the film’s own: Characters, Environments, Props, Logos, Look, Tests, Shots, and an Archive for what was replaced, while a commercial puts Products and Brand first. Each entry has a tag such as @mara, one sentence of how it looks, and its images, video, or sound, and every prompt that shows it uses the same tag and sentence. Your own photos, footage, tracks, and logos join it as uploads or attachments.',
          'The words of the production live in documents: the brief, the beats, the script in screenplay form, the bible, the shot list with its selected takes, continuity notes, and edit notes. With GitHub connected, the agent commits them to a branch of its own and opens a pull request only when you ask.',
        ],
      },
      {
        heading: 'Stages and apps on one project folder',
        paragraphs: [
          'Preparation needs no machine: writing, the library, tests, and shots are conversation and generation, as the [AI film maker](/ai-film-maker/) page walks through. The first app starts at the edit, and every app of the project opens on the same folder, so a hand-off is a file rather than an export and an upload. The Cut Room assembles the takes; FilmCraft takes a cut that needs a timeline; SoundCraft scores the locked cut; PhotoCraft makes key art from a frame; Blender blocks a scene or builds a CG element. When two apps run at once, the agent sends files between them directly.',
          'Effects work follows the same route: plates and elements are generated from the library, CG is built in Blender, a matte painting is composited in PhotoCraft, and the layers meet in FilmCraft. The [AI VFX](/ai-vfx/) page shows where compositing fits, and the [AI creative studio](/ai-creative-studio/) page covers Moody’s other disciplines.',
        ],
      },
      {
        heading: 'What the studio costs to run',
        paragraphs: [
          `A real studio costs most while it sits idle. Moody charges an app by the minute only while its machine runs, starts none until the work needs it, and stops one after ${IDLE_SHUTDOWN_MINUTES} minutes unused, so a forgotten tab does not run all night. FilmCraft can also run in your own browser tab, with no machine and no credits. Generation is charged per result at the model’s price, said with the result.`,
          `Credits pay for all of it: the agent, the generations, and the machines. Accounts start with ${START_CREDITS} free credits, and plans give ${PLANS}. With your own Anthropic key in Settings, Anthropic bills you for the agent’s model instead.`,
        ],
      },
      {
        heading: 'What an AI film studio can produce',
        paragraphs: [
          'A Media project is film and television, social media, a vertical show, a commercial, a music video, or education, and each opens with a card that asks the one thing that decides how it starts. Films, episodes, vertical shows, commercials, and music videos go through the full production; social and educational videos start from footage edited by code; an animated explainer is drawn in code with no shots at all. An Animation project makes shorts, series, and motion graphics. See the [AI commercial maker](/ai-commercial-maker/) and [text to animation](/text-to-animation/) pages for two of them.',
        ],
      },
      {
        heading: 'Sharing the studio’s work',
        paragraphs: [
          'A studio’s work has to reach other people. Connect a Discord channel in the Socials panel and the agent can post a cut, a still, or a version to it, in your name, with each post approved by you. With GitHub connected, the documents arrive as pull requests your collaborators can read and comment on. Finished files download from the Latest panel and the Library.',
        ],
      },
    ],
    steps: [
      {
        title: 'Open a project',
        body: 'Pick Media and the kind of video; the project gets its own library, folder, and plan.',
      },
      {
        title: 'Staff the production',
        body: 'Answer the brief, and the agent briefs its subagents to write, design, and research at the same time.',
      },
      {
        title: 'Shoot and cut',
        body: 'Lock the shot list, choose the takes, and approve each cut as the apps open on the shared folder.',
      },
      {
        title: 'Deliver and share',
        body: 'Download the film and its stills, keep the paperwork in GitHub, or post a version to Discord.',
      },
    ],
    faq: [
      {
        question: 'What is an AI film studio?',
        answer: 'An AI film studio is software that covers the stages of a production (writing, design, shooting, editing, and sound) with AI doing much of the making. Moody does it in one project, with an agent that runs real apps and generation models and asks you at each decision a director or producer makes.',
      },
      {
        question: 'Can a team work on the same film?',
        answer: 'A project belongs to one account. Collaborators follow and review through a connected GitHub repository, where the agent commits the script and plans to its own branch, and through a connected Discord channel, where it posts cuts and stills once you approve.',
      },
      {
        question: 'Do I need a powerful computer?',
        answer: 'No. Generation runs on the model providers’ servers and every app runs on a cloud machine streamed to your browser, or in your own tab in FilmCraft’s case. A current Chrome, Edge, Firefox, or Safari is enough.',
      },
      {
        question: 'Which AI models does the studio use?',
        answer: 'Kling 4.5 for shots, Nano Banana 2 for stills, Gemini 3.8 Flash TTS for voices, MiniMax Music 3 for music, and ElevenLabs Sound Effects v3 for effects. You can choose other video and image models under Models in Settings, from a long, searchable list. The [models](/models/) page says more.',
      },
      {
        question: 'Where are my files kept?',
        answer: 'In the project: media in its library, app files in its project folder, and documents in your GitHub repository when one is connected. Machines stop when idle, and the project and its files are kept.',
      },
    ],
    related: [
      'ai-film-maker',
      'ai-filmmaking',
      'ai-commercial-maker',
      'ai-vfx',
      'ai-video-editor',
      'ai-creative-studio',
      'creative-ai',
      'models',
    ],
    updated: '2026-12-25',
  },
  {
    slug: 'text-to-animation',
    cluster: 'film',
    keyword: 'text to animation',
    title: 'Text to Animation: Clips, Motion Graphics, and 3D | Moody AI',
    description:
      'Turn text into animation with Moody: animated clips in a style you pick, motion graphics drawn in code on a voice, and 3D animation the agent builds in Blender.',
    eyebrow: 'AI animation',
    h1: 'Text to animation, three ways',
    lede: 'Moody turns text into animation three ways: animated clips generated in a style you choose, with the same characters in every shot; motion graphics drawn in code and timed to a voice-over; and 3D animation the agent builds in Blender on a cloud machine. You describe it in words, the agent recommends the route that fits, and asks before it makes a video.',
    start: {
      discipline: 'animation',
      format: 'Short',
      placeholder: 'A two-minute cut-paper animation about a moth who falls in love with a streetlight',
      examples: [
        'An animated explainer on how vaccines train the immune system, whiteboard style, with a calm narrator',
        'A 3D camera fly-through of a floating island city at sunset, about 20 seconds',
        'The first episode of a clay-style series about a grumpy snail detective',
        'Kinetic type for a 30-second quote from my podcast, vertical',
      ],
    },
    films: [
      {
        src: '/media/motion/map-front-door.mp4',
        poster: '/media/motion/map-front-door-poster.webp',
        caption: 'Map Story: “The town where your front door picks your country”. Made with Moody’s tools.',
      },
      {
        src: '/media/motion/words-read-before.mp4',
        poster: '/media/motion/words-read-before-poster.webp',
        caption: 'Bold Words: “You read this word before you knew it”. Made with Moody’s tools.',
      },
    ],
    apps: ['blender', 'cutroom', 'hyperframes', 'filmcraft'],
    sections: [
      {
        heading: 'Animated clips from text, with characters that stay on model',
        paragraphs: [
          'For a cartoon, an animated short, or a series, the route is the production a live-action film takes, in an animated style. The style is settled first from pictures: three style frames, say a cut-paper look, a clay look, and a painted 2D look, and the one you pick becomes a style line repeated in every prompt. Each character gets a reference sheet you approve, so the model draws the same character in every shot.',
          'Shots are generated with Kling 4.5 from those references, 3 to 43 seconds a clip, and cut together in the Cut Room with voices and music. Characters can speak: the video model generates lip-synced lines with the picture. In an Animation project a short is made as a short film, and a series as episodes from one bible. To animate a single drawing or still, see [image to video](/image-to-video/).',
        ],
      },
      {
        heading: 'AI motion graphics from text and a voice-over',
        paragraphs: [
          'An animated explainer, a story told in animation, kinetic type, or data in motion is drawn in code rather than generated: one drawn world, one camera moving across it, and every piece arriving on the word of the voice that names it. The voice comes first, your recording or a generated one chosen from three readings of the first line, and it sets every cue. Nothing is filmed and no picture has to be generated, so the drawing costs only the machine’s minutes. Pieces are vertical, 1080 by 1920, unless you ask for widescreen, and run as long as their voice.',
          'If you want a look of your own rather than one of the styles below, switch on HyperFrames in Settings, under Video editing. The agent then writes the animation as HTML, CSS, and code, checks it, shows a live preview on your Screen, and renders it frame by frame to MP4. The Cut Room draws in seven styles:',
        ],
        bullets: [
          'Map Story: an engraved paper map with routes that draw themselves, for voyages, wars, and how places formed.',
          'Bold Words: big type landing word by word, for a quote, a podcast clip, or an announcement.',
          'Evidence Board: photos, cards, and red string on cork, for mysteries and connections.',
          'Whiteboard Sketch: a hand drawing icons, arrows, and words, for how-tos and processes.',
          'Chart Story: bars, lines, and counting numbers that build on their words, each with its source.',
          'Paper Theater and Shadow Play: a cut-paper stage with jointed puppets, in color or in silhouette, for fables, histories, and myths.',
        ],
      },
      {
        heading: 'AI 3D animation in Blender, driven by the agent',
        paragraphs: [
          'For 3D, the agent opens Blender, the open-source 3D suite, on a cloud machine and builds the scene with Python scripts in the window you watch: models at real size, materials, lights, cameras, and keyframed motion. It is strongest at motion that reads well without hand animation: camera moves and cuts, turntables and fly-arounds, loops whose last frame flows into the first, mechanical rigs, shape keys, and simulations of things that fall, drape, squash, burn, pour, or scatter.',
          'Every render starts as a glimpse, small and quick, and the full render runs on your yes as a background job. A finished clip is an MP4 carrying the scene’s sound, with its frames kept as a PNG sequence for the edit, and a rigged character from another tool can come in as a file. What Blender in Moody does not do yet is a character’s acting: there are no recipes for a face rig or hand-keyed performance, and sculpting with brushes needs a person at the window. For a character who acts, generated clips are the better route, made the way the [AI movie maker](/ai-movie-maker/) makes a short. The [Blender AI](/blender-ai/) page covers the agent and Blender in depth.',
        ],
      },
      {
        heading: 'Which text-to-animation route fits',
        paragraphs: [
          'The routes mix in one project: a short can open on a Blender title, cut to generated scenes, and close on a motion-graphics map. The agent recommends a route with its reason, and you decide.',
        ],
        bullets: [
          'A character-driven cartoon, short, or series: generated clips in an animated style.',
          'An explainer, a history, a quote, a statistic, or a fable with paper puppets: motion graphics in the Cut Room.',
          'Titles, captions, charts, or motion design with your own exact look: HyperFrames.',
          'A product turning, a camera flying through a place, a logo in 3D, or a simulation: Blender.',
        ],
      },
      {
        heading: 'What text-to-animation costs',
        paragraphs: [
          `Motion graphics run on the Cut Room’s cloud machine, which needs a plan or bought credits; they cost its minutes, plus any voice or music you generate. ${AGENT_BLENDER} Generated clips cost the video model’s price per second, shown on each video’s card before you press Generate, and tests run at the lowest resolution first so a look that will not hold in motion is found cheaply. The ${START_CREDITS} free credits for new accounts cover the conversation, writing, and pictures. ${FREE_VIDEO} See [pricing](/pricing/) for the plans.`,
        ],
      },
    ],
    steps: [
      {
        title: 'Describe the animation',
        body: 'Start an Animation project as a short, a series, or motion graphics, and say what it is in a few lines.',
      },
      {
        title: 'Choose the look',
        body: 'Pick from style frames for generated clips, from style demos for motion graphics, or from a first glimpse in Blender.',
      },
      {
        title: 'Settle the voice',
        body: 'For anything narrated the voice comes first: your recording, or one of three generated readings.',
      },
      {
        title: 'Review and render',
        body: 'Approve the stills or the glimpse, then the full render, and download the MP4.',
      },
    ],
    faq: [
      {
        question: 'Can AI turn text into a cartoon?',
        answer: 'Yes. Describe the story and the style, and Moody generates the cartoon shot by shot in that style, with each character drawn from a reference sheet so they stay on model. The shots are cut together with voices and music into one video.',
      },
      {
        question: 'Is there a free text to animation tool?',
        answer: `Free to start. A new account gets ${START_CREDITS} free credits and no card. ${FREE_VIDEO} ${AGENT_BLENDER} Motion graphics made in the Cut Room need a plan or added credits.`,
      },
      {
        question: 'Can I make a 3D animation without knowing Blender?',
        answer: 'Yes. You describe the shot, and the agent writes the Blender scripts, shows a glimpse, and renders on your yes. You can watch the Blender window and take the controls at any time, and the .blend file stays in the project for anyone who wants to open it later.',
      },
      {
        question: 'How long can an animated video be?',
        answer: 'A motion-graphics video is as long as its voice, with no fixed limit. A generated animated film is made of clips of 3 to 43 seconds on Kling 4.5, as many as the story needs. A Blender animation is as long as its frame range, and its render time grows with every frame.',
      },
      {
        question: 'Does it do 2D frame-by-frame animation?',
        answer: 'Not as a drawing app. Moody’s 2D comes from generated clips in a 2D style and from motion graphics drawn in code; there is no tool for drawing frames by hand today.',
      },
    ],
    related: [
      'ai-movie-maker',
      'ai-film-maker',
      'ai-storyboard-generator',
      'ai-video-editor',
      'blender-ai',
      'ai-rigging',
      'image-to-video',
      'text-to-video',
    ],
    updated: '2026-12-26',
  },
  {
    slug: 'ai-storyboard-generator',
    cluster: 'film',
    keyword: 'ai storyboard generator',
    title: 'AI Storyboard Generator: Consistent Frames | Moody AI',
    description:
      'Generate storyboards from a script with Moody: one frame per shot from consistent character references, a board to share, and an animatic with sound.',
    eyebrow: 'AI film',
    h1: 'AI storyboard generator: from script to boards to animatic',
    lede: `Paste a script and get one frame per shot, drawn from references you approve, so characters and places stay consistent. New accounts get ${START_CREDITS} free credits and no card, which cover writing and pictures. Moody’s agent breaks the script into scenes and shots first, and can then cut the frames into an animatic with a scratch voice and music.`,
    startLine: `${START_CREDITS} free credits, no card, for your script and first frames.`,
    start: {
      discipline: 'media',
      format: 'Film & TV',
      placeholder: 'Storyboard the opening of my script: a chase across rooftops at dawn',
      examples: [
        'Here is my three-page short. Break it into shots and board every one in pencil-sketch style.',
        'Board a two-minute silent short about a lost kite, in ink and wash',
        'Storyboard a dialogue scene in a diner booth with proper coverage, then make an animatic',
        'Turn these rough sketches into clean storyboard frames that keep my characters consistent',
      ],
    },
    apps: ['cutroom', 'filmcraft'],
    sections: [
      {
        heading: 'From script to shot list',
        paragraphs: [
          'A storyboard is only as good as the shot breakdown under it. Paste or attach a script, or [write one with the agent](/ai-script-writer/) first, and the agent reads all of it, then breaks it into scenes: the heading, the pages, the characters, the wardrobe, the environment, the props, and the sound. Then it writes the shot list, one row per shot, with the beat, size, angle, lens, camera move, action, line of dialogue, references, and length. Shots are numbered by scene in tens (S01-SH10, S01-SH20), so an insert fits between two without renumbering.',
          'Coverage is planned in rather than left to chance: a master, over-the-shoulders, and close-ups for a dialogue scene; a wide for geography and close-ups for impact in an action scene; a hero shot, macro details, and a pack shot for a product.',
        ],
      },
      {
        heading: 'Consistent characters in every storyboard frame',
        paragraphs: [
          'Before any panel is drawn, each character, place, and prop in the breakdown gets a library entry with an approved reference image and one sentence of how it looks. A frame is then generated from the tags of what is in it, up to 14 references a picture, with each description repeated word for word, so the detective in panel forty is drawn from the same picture as in panel one. The [AI image generator](/ai-image-generator/) page covers the models. A style line settled from pictures keeps the whole board in one look, whether that is pencil, ink and wash, or color frames close to the final film.',
          'Frames are kept in the library in a section of their own, each tagged by its shot. A frame you want changed is drawn again with one thing changed, and the old one moves to the Archive. A cheaper image model suits rough boards with many quick variations.',
        ],
      },
      {
        heading: 'Storyboards you can share',
        paragraphs: [
          'Frames appear in the conversation as they are made, and the Library panel shows them in order. Ask for the board as a page and the agent publishes one beside the chat, with each frame, its shot number, its action, and its dialogue; it is kept in the library under Artifacts and updated in place when a shot changes. With GitHub connected, the shot list is committed as a document beside the script.',
        ],
      },
      {
        heading: 'From storyboard to animatic',
        paragraphs: [
          'An animatic is the board in time. The agent opens the Cut Room, adds each frame as a clip at its shot’s cut length, and can push in slowly on a frame, hold it, or dissolve to the next. A scratch voice is generated from the script’s lines with Gemini 3.8 Flash TTS, a temp track with MiniMax Music 3, and effects with ElevenLabs, and they are laid on the edit with the music ducked under the dialogue. You watch a small glimpse, give notes as you would in an edit, and the full render comes on your yes as an MP4.',
          'Because the animatic is an edit of the same shot list, timing problems show before any video is paid for: a scene that drags, a line that needs more room, a shot that is not needed at all.',
        ],
      },
      {
        heading: 'From boards to generated shots',
        paragraphs: [
          'When the board is locked, the shots are generated from the same library references with Kling 4.5, and an approved frame can go in as a reference for its own shot. In the Cut Room, each generated take replaces its frame in the animatic, one command at a time, so the animatic grows into the rough cut. See the [AI film maker](/ai-film-maker/) for the whole production and [image to video](/image-to-video/) for turning a single frame into motion.',
        ],
      },
    ],
    steps: [
      {
        title: 'Bring the script',
        body: 'Paste it or attach it; the agent reads all of it and answers with the logline, the cast, the places, and the running time it hears.',
      },
      {
        title: 'Approve the references',
        body: 'Pick each main character’s and place’s look and approve its reference before any panel is drawn.',
      },
      {
        title: 'Generate the board',
        body: 'Lock the shot list, and the agent draws one frame per shot, kept in the library in order.',
      },
      {
        title: 'Cut the animatic',
        body: 'Lay a scratch voice and temp music over the frames and approve the timing.',
      },
    ],
    faq: [
      {
        question: 'Can AI generate a storyboard from a script?',
        answer: 'Yes. Moody reads the script, breaks it into scenes and shots, and generates a frame for each shot with the characters and places drawn from approved references. You approve the references and the shot list before the frames are drawn.',
      },
      {
        question: 'Is there a free AI storyboard generator?',
        answer: `New accounts get ${START_CREDITS} free credits with no card. Each frame is charged at the image model’s price, and its result says about what it cost.`,
      },
      {
        question: 'Can I choose the storyboard style?',
        answer: 'Yes. The agent shows two or three looks as style frames, or confirms one you describe with a single frame, and that style line is repeated in every panel’s prompt: pencil sketch, ink and wash, clean line art, or color frames close to the finished film.',
      },
      {
        question: 'What aspect ratios can the frames be?',
        answer: 'Frames come in 21:9, 16:9, 3:2, 4:3, 5:4, 1:1, 4:5, 3:4, 2:3, or 9:16, so a board matches the film’s frame, whether scope, widescreen, or vertical.',
      },
      {
        question: 'Does it make animatics?',
        answer: 'Yes, in the Cut Room: frames are laid at each shot’s length with a scratch voice, music, and effects, shown as a quick glimpse, and rendered in full on your yes.',
      },
      {
        question: 'Can I use my own sketches?',
        answer: 'Yes. Attach them and ask for clean frames that keep your layout, or have them cut into the animatic as they are. They are kept in the Library panel, where you can also upload more.',
      },
      {
        question: 'Will the faces be identical in every frame?',
        answer: 'Close, not guaranteed. Redraw a frame that drifts, one change at a time.',
      },
    ],
    related: [
      'ai-script-writer',
      'ai-film-maker',
      'ai-filmmaking',
      'ai-movie-maker',
      'ai-video-editor',
      'ai-image-generator',
      'image-to-video',
      'text-to-animation',
      'ai-voice-generator',
    ],
    updated: '2026-12-26',
  },
  {
    slug: 'ai-script-writer',
    cluster: 'film',
    keyword: 'ai script writer',
    title: 'AI Script Writer: Write a Script, Then Shoot It | Moody AI',
    description:
      'Moody’s AI script writer drafts loglines, beat sheets, and a screenplay with you, revises to your notes, and breaks the locked script into a shot list.',
    eyebrow: 'AI writing',
    h1: 'An AI script writer that takes the script to the shot list',
    lede: 'Moody’s AI script writer drafts and revises a script with you, from a logline to beats to a screenplay in standard form, then breaks the locked script into scenes and a shot list that the film is generated from. If you bring your own script, it stays yours: the agent reads it, says what it hears, and suggests changes without making them unasked.',
    start: {
      discipline: 'media',
      format: 'Film & TV',
      placeholder: 'Help me write a ten-page thriller about a night-shift nurse who hears her own voice on a voicemail',
      examples: [
        'I have an idea for a short: a grandmother who secretly races drones. Write the logline and beats with me.',
        'Here is my first draft. Tell me what you hear and what can’t be filmed as written.',
        'Write a 30-second commercial script for a reusable coffee cup, hook in the first three seconds',
        'Pitch me three loglines for a five-minute ghost story set in a laundromat',
      ],
    },
    apps: [],
    sections: [
      {
        heading: 'How the AI script writer works',
        paragraphs: [
          'Writing in Moody is a conversation with checkpoints. The logline comes first, then the beat sheet, then the script, and you can change each before the next builds on it. At each stage the agent offers two or three versions that differ in idea, its recommendation first, and asks which is the film. Once the beats are approved, a full draft can go to the story subagent, so the writing runs while you look at character designs.',
          'Starting with nothing is fine: the agent pitches three loglines that differ in genre and tone, each in the form “when an inciting incident happens, a protagonist with a flaw must reach a goal before the stakes land”. Starting with an idea, it writes your idea back as a logline with two sharper variations, and yours stays the first option.',
        ],
      },
      {
        heading: 'Beat sheets for films, episodes, ads, and vertical shows',
        paragraphs: [
          'The beats follow the format. A short or a feature runs from the opening image through the inciting incident, the midpoint, and the all-is-lost moment to a final image that echoes the first. An episode has a cold open, acts that each end on a turn, and a question the next episode answers. A vertical show is built backward from its cliffhanger, with a hook in the first three seconds. A commercial is written against the clock: at thirty seconds, a hook that asks a question, the desire or problem, the product as the turn, the proof, and the brand with its call to action.',
          'Beats are joined by “but” and “therefore”, never “and then”; every setup is logged in a ledger until it pays off; and a story check runs on the beats and again on the script, scored by the review subagent before you read a draft.',
        ],
      },
      {
        heading: 'Screenplay format written for the camera',
        paragraphs: [
          'The script is written in Fountain, the plain-text screenplay format, at about a page a minute: scene headings, action, character names, parentheticals, and dialogue. It is written to be shot by a video model, so the action describes only what a camera sees and a microphone hears, sound cues are written into the action, each character is introduced in capitals with the exact description their library entry uses, and dialogue is kept to one or two sentences a shot, where lip sync holds best.',
          'Revisions follow your notes. Ask for a scene tightened, a line sharper, an ending changed, or the whole draft in another tone, and the agent rewrites to the note and says what changed. A note that would change what happens in a story you brought is offered as a suggestion beside your version.',
        ],
      },
      {
        heading: 'Where the script is kept',
        paragraphs: [
          'The script appears in the conversation as you write it. With a GitHub repository connected, the agent saves each locked stage to a branch of its own: the brief in README.md, the logline and beats in beats.md, the screenplay in script.fountain, and the breakdown and shot list in shotlist.md. It reads the default branch before editing a file someone else may have changed there, and opens a pull request when you ask. Without a repository, the script stays in the project’s conversation, and connecting one keeps it safe outside the studio.',
          'Your own script comes in the other way: paste it, or attach it as a PDF, a Word document, or a Fountain or Final Draft (.fdx) file, and the agent reads all of it before it replies.',
        ],
      },
      {
        heading: 'From script to shots',
        paragraphs: [
          'A script is half the job. Once it is locked, the agent breaks it down scene by scene into the characters, wardrobe, places, props, and sounds the film needs, lists what the library still lacks as the next batch of design work, and writes the shot list with each shot’s size, lens, move, action, line, references, and length. That shot list is what the film is generated from; see the [AI storyboard generator](/ai-storyboard-generator/) for boarding it and the [AI film maker](/ai-film-maker/) for the rest of the production.',
          'The same writing covers voice-over and narration: an explainer’s script is one short sentence a beat with the hook first, read in one of thirty generated voices or recorded by you. See the [AI voice generator](/ai-voice-generator/).',
        ],
      },
    ],
    steps: [
      {
        title: 'Start from where you are',
        body: 'On the project’s first card, pick “I have a script”, “I have an idea”, or “Start from scratch”.',
      },
      {
        title: 'Approve the logline and the beats',
        body: 'Choose the logline from a few versions, then the beat sheet, each checked for setups that pay off.',
      },
      {
        title: 'Draft and revise',
        body: 'Read the screenplay, give notes, and lock it when it is the film.',
      },
      {
        title: 'Break it down',
        body: 'The agent turns the locked script into a breakdown and a shot list.',
      },
    ],
    faq: [
      {
        question: 'Can AI write a screenplay?',
        answer: 'Yes. Moody’s agent writes loglines, beat sheets, and full screenplays in Fountain format, and rewrites them to your notes. It writes to a story check and asks you to approve each stage, so the screenplay is shaped by your choices rather than produced in one go.',
      },
      {
        question: 'Is there a free AI script writer?',
        answer: `Writing costs only the agent’s work, which Moody charges from your credits, and every new account starts with ${START_CREDITS} free credits and no card. With your own Anthropic key in Settings, Anthropic bills you for the model instead.`,
      },
      {
        question: 'Will the AI change my script?',
        answer: 'Not without asking. A script you bring is yours: what happens, who, how it ends, and your lines stay as written. The agent says what it hears and what cannot be filmed as written, and offers a stronger version only as a suggestion beside yours, made only when you say yes.',
      },
      {
        question: 'Which script formats can it read and write?',
        answer: 'It writes Fountain, a plain-text screenplay format. It reads scripts pasted as text or attached as PDF, Word, Fountain, or Final Draft (.fdx) files.',
      },
      {
        question: 'Can it write commercials and video scripts too?',
        answer: 'Yes. A commercial is written to the second at 6, 15, 30, or 60 seconds, with the hook, the product as the turn, and the brand’s line; an explainer or a social video is written as short spoken sentences with the hook first. Every claim, price, and date in an ad is yours to type and confirm. The [AI commercial maker](/ai-commercial-maker/) page has the rest.',
      },
    ],
    related: [
      'ai-storyboard-generator',
      'ai-filmmaking',
      'ai-film-maker',
      'ai-commercial-maker',
      'ai-movie-maker',
      'ai-voice-generator',
      'ai-creative-agent',
    ],
    updated: '2026-12-09',
  },
  {
    slug: 'ai-video-editor',
    cluster: 'film',
    keyword: 'ai video editor',
    title: 'AI Video Editor: Edit by Chat in a Real Editor | Moody AI',
    description:
      'Moody’s AI video editor cuts your footage by chat: moments found, captions and hooks burned in, voice and music laid, and a full editor you can take over.',
    eyebrow: 'AI editing',
    h1: 'An AI video editor that cuts by chat, in a real editor',
    lede: 'Moody’s AI video editor is two editors an agent drives for you: the Cut Room, which edits by command (it finds the best moments in your footage, cuts vertical clips with captions and hooks, and lays voice and music), and FilmCraft, a full non-linear editor for color, mixing, titles, and masters, where you can take the timeline and cut by hand.',
    start: {
      discipline: 'media',
      format: 'Social Media',
      placeholder: 'Cut my 40-minute stream into five vertical clips with captions and hooks',
      examples: [
        'Here is a Google Drive link to my vlog footage. Make a 60-second Reel from the best moments.',
        'Turn this screen recording into a 45-second explainer with narration, subtitles, and music',
        'Edit my interview into three Shorts, mute the swearing, and give each a hook',
        'Make a horizontal and a vertical version of my product demo, each under 20 MB',
      ],
    },
    apps: ['filmcraft', 'cutroom', 'hyperframes'],
    sections: [
      {
        heading: 'Edit video by describing it',
        paragraphs: [
          'You say what you want in plain words (“find the three best moments for Shorts”, “tighten the intro”, “a second more on the reaction”), and the agent turns each note into an editing command, runs it, and shows you the result. Every cut is first made as a glimpse, small and quick, and the full render runs only when you say it is right, so trying a note costs a glimpse rather than a render.',
          'Footage arrives as an upload, an attachment, or a link: a direct link to a file, or a Google Drive file or folder shared by link, is downloaded into the project, and several recordings are joined into one source first. Turn on “Keep versions with v2” in Settings, under Video editing, and every change to a video edited by code is kept as a version with what you asked for, to play and compare on your Screen.',
        ],
      },
      {
        heading: 'The Cut Room: an AI editor that edits by code',
        paragraphs: [
          'The Cut Room is a machine with FFmpeg, speech-to-text, a voice-mastering chain, and a set of editing scripts, and no window to click. It maps footage before cutting it: a frame for every second, the scene cuts, black stretches, the level, and a transcript with word times. From that it scores every second and proposes moments with their times and the reason for each. What it makes:',
        ],
        bullets: [
          'Vertical clips at 1080 by 1920 and 30 fps, with word-by-word captions from the transcript and a hook above the picture.',
          'Explainers at 1920 by 1080 under a narration, with a subtitle a sentence, a headline thrown in word by word, and music ducked under the voice, plus a vertical version for phones.',
          'An edit of many clips, generated shots and pictures among them, taken note by note: trim, extend, roll, slip, split, swap, flip, slow, reframe, replace, and dissolve.',
          'Voices laid and mastered, swearing muted from just before the word, a version in another language, and a copy fitted to a file-size limit.',
          'A check that passes or fails each cut on its size, frame rate, length, loudness, and any swearing in its sound and captions.',
        ],
      },
      {
        heading: 'FilmCraft: a full non-linear editor the agent drives',
        paragraphs: [
          'FilmCraft is an open-source non-linear editor with a timeline, bins, tracks, effects, and scopes, and the agent drives it through its command channel, more than 650 commands, the same ones its interface runs. It takes over where a timeline is needed: shots graded one by one and matched, one look over the whole film on an adjustment layer, picture over picture, keyframed motion, speed changes with optical flow, J and L cuts, a mix with ducking and loudness matching, titles, and captions.',
          'It runs in your own browser tab, with no machine and no credits for the app, while you are watching, or on a cloud machine for what a tab cannot do: H.264 export, proxies, mask tracking, and work that goes on while you are away. Either way you can take the controls and cut by hand, and the agent reads the timeline back after every change.',
        ],
      },
      {
        heading: 'Export formats and delivery',
        paragraphs: [
          'The Cut Room renders H.264 MP4 with AAC sound at -14 LUFS, the loudness web platforms normalize to. FilmCraft exports with 45 built-in presets, among them YouTube 1080p, Vimeo, TikTok, Instagram Reels, and YouTube Shorts, plus ProRes 422 HQ masters, a 48 kHz, 24-bit WAV of the mix, captions as SRT or VTT, and AAF or OMF for an audio post house. Timelines go out as FCP7 XML or OpenTimelineIO.',
          'On its cloud machines, FilmCraft delivers H.264 or ProRes; it does not export AV1 or H.265. For video written as HTML and animation, such as titles and data in motion, HyperFrames renders MP4 frame by frame; the [text to animation](/text-to-animation/) page covers it.',
        ],
      },
      {
        heading: 'Limits of this AI video editor',
        paragraphs: [
          'The agent is plain about where it stops. These are the ones people run into first:',
        ],
        bullets: [
          'YouTube refuses downloads from the editing machine, so upload the file or share it from Google Drive instead of pasting a YouTube link.',
          'FilmCraft’s release builds have no speech-to-text, so its captions come from a script; the Cut Room is where footage is transcribed.',
          'The agent reads frames, transcripts, and loudness, but it does not watch or hear: what plays is yours to judge.',
          'It posts only to a Discord channel or an Instagram, TikTok, YouTube, or X account you connected in the project, and asks before each post; anywhere else, you get the file and the words to post with it.',
        ],
      },
      {
        heading: 'Edit footage, generated shots, or both',
        paragraphs: [
          'The same editors cut generated video. A film made in Moody is assembled from its takes in the Cut Room, and a social post can mix your footage with a generated shot or a motion-graphics opener. See the [AI film maker](/ai-film-maker/) for films made from generated shots, and the [AI video generator](/ai-video-generator/) for the shots themselves.',
        ],
      },
    ],
    steps: [
      {
        title: 'Bring the footage',
        body: 'Upload it, attach it to a message, or paste a Google Drive link.',
      },
      {
        title: 'Say what it is for',
        body: 'Name the platform and the goal, and the agent maps the footage and proposes moments with their times.',
      },
      {
        title: 'Give notes on glimpses',
        body: 'Each note becomes one command, and a small glimpse shows what it did.',
      },
      {
        title: 'Render and download',
        body: 'Approve the full render; the agent checks it, and you download it from the Latest panel.',
      },
    ],
    faq: [
      {
        question: 'Is there a free AI video editor?',
        answer: `FilmCraft in your own browser tab runs on no machine and costs no credits for the app; the agent’s turns are charged as usual. Every account starts with ${START_CREDITS} free credits and no card. The Cut Room and FilmCraft on a cloud machine are charged by the minute and need a plan or added credits.`,
      },
      {
        question: 'Can AI edit my videos automatically?',
        answer: 'It does most of the work: it maps the footage, finds the moments, cuts, captions, and mixes. It shows a glimpse of every cut and renders in full only on your yes, because the agent does not watch or hear the result the way you do.',
      },
      {
        question: 'Does it add captions automatically?',
        answer: 'Yes, in the Cut Room: captions are timed word by word from a transcript, three words at most at a time with the spoken word highlighted, and a swear is left out rather than starred. In FilmCraft, captions are built from the script’s dialogue and can be burned in or exported as a sidecar file.',
      },
      {
        question: 'Can I edit by hand too?',
        answer: 'Yes. FilmCraft is a full editor on your Screen or in your tab; take the timeline whenever you like, and the agent reads back what you changed before its next command.',
      },
      {
        question: 'What footage can I use?',
        answer: 'Videos and pictures of any size, frame rate, or color standard can sit together in one edit, along with voice takes and music from the library. Large files are easiest to share from Google Drive, and the agent downloads them into the project.',
      },
    ],
    related: [
      'ai-film-maker',
      'ai-commercial-maker',
      'ai-vfx',
      'text-to-animation',
      'ai-movie-maker',
      'ai-video-generator',
      'ai-music-generator',
      'cloud-workstation',
    ],
    updated: '2026-12-09',
  },
  {
    slug: 'ai-vfx',
    cluster: 'film',
    keyword: 'ai vfx',
    title: 'AI VFX: Generated Plates, CG, and Compositing | Moody AI',
    description:
      'AI VFX in Moody: generated plates and elements, CG and simulations in Blender, matte paintings in PhotoCraft, layers in FilmCraft, and titles in HyperFrames.',
    eyebrow: 'AI VFX',
    h1: 'AI VFX: plates, CG elements, and compositing in one project',
    lede: 'Moody does AI VFX by pairing generated plates and elements with real tools: the agent generates backgrounds, environments, and effects elements from references, builds CG elements and simulations in Blender, composites matte paintings and set extensions in PhotoCraft, layers picture over picture in FilmCraft, and sets titles in HyperFrames. Every tool on this page is open to every account.',
    start: {
      discipline: 'media',
      format: 'Film & TV',
      placeholder: 'Put a crashed spaceship in this desert plate, with smoke drifting from the hull',
      examples: [
        'A matte painting of a flooded city for a six-second establishing shot',
        'A Blender simulation of a stone wall collapsing, rendered as frames for compositing',
        'Animated opening titles for my short film, gold type over a slow cloud plate',
        'Lay our real logo over the last shot of this generated ad and grade the whole thing warmer',
      ],
    },
    apps: ['blender', 'photocraft', 'filmcraft', 'hyperframes', 'cutroom'],
    sections: [
      {
        heading: 'How AI VFX works in Moody',
        paragraphs: [
          'Effects work in Moody splits the job the way a VFX pipeline does: the elements are made, then put together, then finished. Generation makes what would otherwise be shot or painted, real tools put it together, and each step is shown to you before the next. Every app of the project opens on the same folder, so a Blender render or a PhotoCraft matte is already there for the edit. Each part has a tool:',
        ],
        bullets: [
          'Plates and elements: moving plates from Kling 4.5, and stills from Nano Banana 2, each from approved references.',
          'CG and simulations: Blender, driven by script, with its own compositor for the render’s finish.',
          'Matte paintings, set extensions, and cleanups of a still: PhotoCraft, in layers and masks.',
          'Moving shots put together: FilmCraft, picture over picture on tracks, with masks and grading.',
          'Keyed elements and assembly: the Cut Room. Titles and motion design: HyperFrames.',
        ],
      },
      {
        heading: 'Generated plates and VFX elements',
        paragraphs: [
          'A plate starts as a library entry: an environment designed in the film’s style, with its empty establishing view, its reverse angle, and the times of day the story needs, approved before anything uses it. Moving plates and effects shots are generated with Kling 4.5 from those references and finished in 1080p, and stills with Nano Banana 2 from up to 14 references, so a set extension or a matte painting keeps the place’s layout and light from shot to shot.',
          'For an element to lay over a shot, such as a sign, a creature, or a piece of debris, the agent has the image model draw it on a flat green background, or magenta when the art is green, and keys it out in the Cut Room into a PNG with transparency. Other models can be named too, upscalers among them. Plates you shot yourself come in as uploads or a Google Drive link. See the [AI video generator](/ai-video-generator/) for the models.',
        ],
      },
      {
        heading: 'CG elements and simulations in Blender',
        paragraphs: [
          'For CG, the agent builds the element in Blender on a cloud machine by script, at real size: a vehicle, a prop, a set piece, a title in 3D. Blender’s simulations cover much of what effects shots need: rigid bodies that fall and stack, cloth that drapes, soft bodies that squash, smoke and fire, liquids, and Geometry Nodes simulations, baked so they play back the same every time. Every render starts as a glimpse and runs in full as a background job on your yes.',
          'Blender’s own node compositor finishes the render inside the file: glare on what glows, a vignette, film grain, and haze from the mist pass, so the glimpse you approve is what the full render shows. An element meant for a plate renders with a transparent background, ready to lay over it. A clip comes out as an MP4 with its frames kept as a PNG sequence, and a still as OpenEXR to keep the light’s full range, or as a 16-bit PNG. Moody is not affiliated with the Blender Foundation; the [Blender AI](/blender-ai/) page covers driving Blender with the agent.',
        ],
      },
      {
        heading: 'Compositing a VFX shot in FilmCraft and PhotoCraft',
        paragraphs: [
          'A moving shot is put together in FilmCraft: picture over picture on tracks, opacity with 26 blend modes such as Screen, keyframed position and scale, masks on effects, color correction and shot matching against scopes, and one look over the whole film on an adjustment layer. Mask tracking runs when FilmCraft is on a cloud machine rather than in your tab. That covers a real logo over a generated shot, a keyed element or a Blender render over a plate, and smoke laid over live footage.',
          'A still is composited in PhotoCraft, the way a matte painting or a set extension is built. The agent reads the plate’s light first (where it comes from, how hard it is, its color, the camera’s height and lens), asks the image model for each piece lit to match on a plain background, cuts it out, and builds the picture in layers, masks, and adjustment layers, so every decision can still be changed. Grain over the whole picture ties the pieces together. The finished still can be kept in the library as the reference for a generated shot of the same place; see [image to video](/image-to-video/).',
        ],
      },
      {
        heading: 'Titles and motion graphics with HyperFrames',
        paragraphs: [
          'Titles, credits, lower thirds, and animated type can be composed in HyperFrames, which you can also make the default for videos edited by code in Settings, under Video editing. The agent writes the title as HTML, CSS, and animation, checks it for text outside the safe area and empty frames, shows a live preview on your Screen, and renders it frame by frame to MP4. Because the letters are set as type rather than generated, they are always spelled as you wrote them. Simpler titles are set in FilmCraft with its text tools. The [AI film maker](/ai-film-maker/) page shows where VFX sits in a whole production.',
        ],
      },
      {
        heading: 'Limits of AI VFX today',
        paragraphs: ['Generation changes where effects come from, not how carefully they have to be checked:'],
        bullets: [
          'A generated plate is a new take every time: a higher resolution or a small change is a new generation, not the same plate refined.',
          'Letters, labels, and logos drawn by models are unreliable, so real artwork goes in as its own file.',
          'Blender comes with no asset library, so a CG element is modeled for the shot, with procedural materials or pictures from the library, rather than pulled from a stock collection.',
          'The agent judges frames, not motion: edges, tracking, and motion blur are yours to check in the playing shot.',
        ],
      },
    ],
    steps: [
      {
        title: 'Describe the shot',
        body: 'Say what the effect is and what it sits in: a plate you bring, or one to generate.',
      },
      {
        title: 'Make the plate and the elements',
        body: 'The agent designs the environment and elements as references, then generates the plates and keys the elements.',
      },
      {
        title: 'Build the CG',
        body: 'Blender models and simulates what has to be 3D, and renders it as frames.',
      },
      {
        title: 'Composite and finish',
        body: 'Layer and grade the moving shot in FilmCraft, build a still in PhotoCraft, set the titles, and approve the render.',
      },
    ],
    faq: [
      {
        question: 'Can AI do VFX?',
        answer: 'AI can generate plates, environments, and effects elements, and Moody pairs that with the tools VFX work is finished in: Blender for CG and simulations, PhotoCraft for matte paintings and composited stills, and FilmCraft for layering and grading. Judging edges, motion, and integration is still yours.',
      },
      {
        question: 'Which apps does AI VFX in Moody use?',
        answer: 'Blender for CG, simulations, and the render’s finish in its node compositor; PhotoCraft for matte paintings and composited stills; FilmCraft for layering, masks, and grading moving shots; the Cut Room for keyed elements and assembly; and HyperFrames for titles. Each opens on the project’s shared folder.',
      },
      {
        question: 'Is there a free way to try AI VFX in Moody?',
        answer: `New accounts start with ${START_CREDITS} free credits and no card. ${FREE_COVER} ${BEYOND_FREE} FilmCraft in your own browser tab costs no credits for the app.`,
      },
      {
        question: 'Can I composite my own footage?',
        answer: 'Yes. Upload it, attach it, or share it from Google Drive, and it lands in the project folder every app opens. Plates you shot sit beside generated ones in FilmCraft, and a frame of one can be the plate a PhotoCraft matte painting is built on.',
      },
      {
        question: 'Which file formats come out?',
        answer: 'Blender writes MP4 clips with PNG frame sequences, and OpenEXR or 16-bit PNG stills. PhotoCraft saves a layered master and a flat copy for each use. FilmCraft exports H.264 or ProRes 422 HQ. HyperFrames and the Cut Room render H.264 MP4, and keyed elements come out as PNG with transparency.',
      },
    ],
    related: [
      'ai-film-maker',
      'ai-video-editor',
      'text-to-animation',
      'ai-film-studio',
      'blender-ai',
      'image-to-video',
      'ai-video-generator',
      'ai-image-generator',
    ],
    updated: '2026-12-25',
  },
  {
    slug: 'ai-commercial-maker',
    cluster: 'film',
    keyword: 'ai commercial maker',
    title: 'AI Commercial Maker: Ads for Every Platform | Moody AI',
    description:
      'Make a commercial with AI in Moody: your product photo as the reference, a script timed to the second, voiceover and music, and cuts in 16:9, 9:16, and 1:1.',
    eyebrow: 'AI advertising',
    h1: 'AI commercial maker: product shots, voiceover, music, and every aspect ratio',
    lede: 'Moody’s AI commercial maker makes an ad the way an agency does: your product photo becomes the reference every shot follows, the script is timed to the second at 6, 15, 30, or 60 seconds, a voiceover and a music bed are generated for you to choose from, and the cut is delivered as a widescreen hero with vertical and square cutdowns for each platform.',
    start: {
      discipline: 'media',
      format: 'Commercials',
      placeholder: 'A 30-second ad for my handmade ceramic mugs, widescreen with a vertical cutdown',
      examples: [
        'A 15-second TikTok ad for a cold brew can, with the hook in the first two seconds',
        'A 60-second brand story for a family bike shop opening its second location',
        'A 30-second launch ad for our running app with a calm voiceover and a piano bed',
        'Three vertical 6-second ads for a skincare serum, each with a different hook',
      ],
    },
    apps: ['cutroom', 'filmcraft', 'photocraft', 'soundcraft'],
    sections: [
      {
        heading: 'How an AI commercial is made in Moody',
        paragraphs: [
          'A Commercials project opens on one question: is the ad for a product, a brand or a service, or an event? Then one card takes the thing itself: its name, the one thing the ad should say, a photo of it, the logo, and the length. The agent climbs from what the product is to what it does for the viewer and why that matters to them, and tells the ad at that life rather than at the product’s features.',
          'It pitches three concepts at once, each a format viewers know with one thing in it they cannot predict, opening a question in the first two seconds that the product answers. You pick one, or bring your own idea or script, which is made as you have it. It is the same production as an [AI film](/ai-film-maker/), with the product and the brand first.',
        ],
      },
      {
        heading: 'Product shots that match the real product',
        paragraphs: [
          'A real product is never redesigned. Its uploaded photo becomes its entry under Products in the library, and production design builds its views from that photo: clean views on plain ground, then the product in the ad’s light. Every shot that shows it is generated with that picture as a reference. Coverage for a product is a hero at three-quarters in clean light, macro details of texture and mechanism, the product in use, a lifestyle wide, and a pack shot with room for the end card.',
          'The product is tested in motion at the lowest resolution before any final shot, because an ad’s cost is in retakes: a take that gets the product wrong is paid for again. For stills of the same product, see [AI product photography](/ai-product-photography/).',
        ],
      },
      {
        heading: 'Ad script, voiceover, and music',
        paragraphs: [
          'The script is written against the clock, second by second: picture, sound, and words on screen. At 15 seconds, a hook in the first two that asks a question, the product as the turn, then the brand and the call to action. At 30, the hook, the desire or problem, the product as the turn, the proof, and the brand. At 60, a small story: a character, a want, an obstacle, and the product that changes their world. The product is never the hook, and it has appeared by the halfway point.',
          'The voiceover is generated with Gemini 3.8 Flash TTS in one of thirty voices, directed with a line of tone, pace, and accent, and the music bed with MiniMax Music 3; the sound subagent makes several versions that differ in one way, and you choose by ear. Your own recording or track works too. Every claim, price, and date on screen is typed by you and read back before the final export. See the [AI voice generator](/ai-voice-generator/) and [AI music generator](/ai-music-generator/).',
        ],
      },
      {
        heading: 'Aspect ratios and cutdowns for every platform',
        paragraphs: [
          'Placements are named before anything is shot: online widescreen, social feeds vertical, both, or a television or cinema specification you supply. The hero shots are generated in each aspect ratio the ad runs in, and the rest are reframed in the edit, so the cutdowns are planned rather than discovered. What the edit delivers:',
        ],
        bullets: [
          'YouTube and the web: 16:9 at 1920 by 1080, at -14 LUFS.',
          'TikTok, Instagram Reels, and YouTube Shorts: 9:16 at 1080 by 1920, with captions burned in.',
          'Square and 4:5 feeds: 1080 by 1080 or 1080 by 1350.',
          'Shorter cutdowns, such as a 30-second ad cut to 15, each at its exact length.',
          'A ProRes 422 HQ master for archive or a colorist.',
        ],
      },
      {
        heading: 'The edit: exact length, logo, and end card',
        paragraphs: [
          'A generated take is whole seconds, three at the least on Kling 4.5, so the exact length is made in the edit: the Cut Room trims each take to the time it needs and holds the ad to its length. The real logo is never generated; its own file is the end card, a clip of the cut. A logo or a label laid over a moving shot goes on in FilmCraft, on the approved cut, which also grades the ad and exports each platform’s preset. See the [AI video editor](/ai-video-editor/) for both editors.',
        ],
      },
      {
        heading: 'Limits for advertising work',
        paragraphs: ['A few things are yours to own on any ad made with AI:'],
        bullets: [
          'Models draw labels, logos, and prices unreliably, so the real ones are laid in from their files.',
          'Broadcast delivery has not been verified: the agent exports to the specification you give and checks it with you.',
          'A real person’s likeness or voice, and another brand’s marks, are used only once you confirm you may.',
          'Moody does not publish ads or read their numbers on ad platforms; you get the files and the words to post.',
        ],
      },
    ],
    steps: [
      {
        title: 'Say what the ad is for',
        body: 'Choose product, brand, or event, and upload the photo and the logo with the length.',
      },
      {
        title: 'Pick the concept',
        body: 'Choose one of three concepts or bring your own, and approve the script to the second.',
      },
      {
        title: 'Check the product in motion',
        body: 'Pick a style frame with your product in it and approve the low-resolution tests.',
      },
      {
        title: 'Choose the voice and the music',
        body: 'Listen to the versions and keep one of each, or supply your own.',
      },
      {
        title: 'Cut and deliver',
        body: 'Approve the cut at its exact length, then each cutdown for its platform, and download them.',
      },
    ],
    faq: [
      {
        question: 'Can AI make a commercial?',
        answer: 'Yes. Moody writes the concept and the script, generates the shots from your product photo, makes the voiceover and music, and cuts the ad to its exact length with cutdowns for each platform. You approve the concept, the script, the look, the product’s accuracy, the voice, the music, and each cut.',
      },
      {
        question: 'How much does an AI commercial cost to make?',
        answer: `An ad is short, so its cost is mostly the generated seconds and the retakes. Each video waits on a card with its price in credits, so you see it before the shot is made. Every account starts with ${START_CREDITS} free credits, and monthly plans begin at ${CHEAPEST_PLAN}.`,
      },
      {
        question: 'Will the product look exactly like mine?',
        answer: 'Every shot is generated from your photo as the reference, the agent checks frames against it, and you decide whether the generated product matches the real one before the shots are made. Text on the product is the weak point: a label or logo that must be exact is laid in from its own file.',
      },
      {
        question: 'Which aspect ratios can it make?',
        answer: 'Shots are generated in 21:9, 16:9, 4:3, 1:1, 3:4, or 9:16, and the edit delivers 16:9, 9:16, 1:1, and 4:5. For anything that runs online, the agent recommends a widescreen ad with a vertical cutdown.',
      },
      {
        question: 'Can a presenter or a UGC-style creator be in the ad?',
        answer: 'A generated person can present the product in whatever style the concept calls for, speaking a scripted line that the video model lip-syncs. A real person’s face or voice is used only once you confirm you have their permission.',
      },
    ],
    related: [
      'ai-script-writer',
      'ai-video-editor',
      'ai-film-maker',
      'ai-film-studio',
      'ai-product-photography',
      'ai-voice-generator',
      'ai-music-generator',
      'ai-logo-generator',
    ],
    updated: '2026-12-25',
  },
];
