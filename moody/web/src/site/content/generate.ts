/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * AI generation: images, image editing, art, video, music, voices, and sound effects.
 *
 * The models and their limits are the presets of `moody/control/generation.py` (`IMAGE_MODELS`,
 * `VIDEO_MODELS`, `AUDIO_MODELS`, and the limits beside them), and what a page says of a price is
 * how that module and the agent settle one: fal's price for the call, plus the margin of what it
 * makes. Every figure of credits, margins, and plans is read from the catalog here, so a page
 * cannot drift from what the product charges.
 * @module
 */
import { brand, catalog, IDLE_SHUTDOWN_MINUTES } from '../../lib/catalog';
import { creditCount, usd } from '../../lib/format';
import type { ContentPage } from '../types';

/**
 * The default margin on a kind of spending, in percent of the provider's price.
 *
 * @param item The margin item's identifier in the catalog (`images`, `videos`, `sound`).
 * @returns The percent the catalog gives it.
 * @throws Error where the catalog has no such item, so a renamed item fails the build instead of
 *   printing a wrong figure.
 */
function marginOf(item: string): number {
  const found = catalog.margins.find((entry) => entry.id === item);
  if (found === undefined) {
    throw new Error(`catalog.json has no margin "${item}"`);
  }
  return found.percent;
}

/** The plan with the lowest monthly price, which the pages name as where plans start. */
const FIRST_PLAN = catalog.plans.reduce((lowest, plan) => (plan.usd < lowest.usd ? plan : lowest));

/** The credits a new account starts with, as the pages write a count. */
const FREE_CREDITS = creditCount(catalog.signup_credits);

/** What one credit is worth, as the pages write money. */
const CREDIT_VALUE = usd(catalog.credit_usd);

/** Where the monthly plans start, as a clause. */
const PLANS_FROM = `monthly plans start at ${usd(FIRST_PLAN.usd)} for ${creditCount(FIRST_PLAN.credits)} credits`;

/** The voices of the speech preset (`SPEECH_VOICES` in `moody/control/generation.py`), in its order. */
const SPEECH_VOICES = [
  'Achernar',
  'Achird',
  'Algenib',
  'Algieba',
  'Alnilam',
  'Aoede',
  'Autonoe',
  'Callirrhoe',
  'Charon',
  'Despina',
  'Enceladus',
  'Erinome',
  'Fenrir',
  'Gacrux',
  'Iapetus',
  'Kore',
  'Laomedeia',
  'Leda',
  'Orus',
  'Pulcherrima',
  'Puck',
  'Rasalgethi',
  'Sadachbia',
  'Sadaltager',
  'Schedar',
  'Sulafat',
  'Umbriel',
  'Vindemiatrix',
  'Zephyr',
  'Zubenelgenubi',
];

/** The speech voices as one list in a sentence. */
const VOICE_LIST = new Intl.ListFormat('en-US', { style: 'long', type: 'conjunction' }).format(SPEECH_VOICES);

/** The cluster's pages, in the order its hub and the footer list them. */
export const generatePages: readonly ContentPage[] = [
  {
    slug: 'ai-image-generator',
    cluster: 'generate',
    keyword: 'ai image generator',
    title: `AI Image Generator: Nano Banana Pro and Seedream | ${brand} AI`,
    description:
      'Generate images from text with Nano Banana Pro or Seedream 5.5, guided by up to 14 reference images, then finish them in layers or turn them into video.',
    eyebrow: 'AI images',
    h1: 'An AI image generator with a studio around it',
    lede: `${brand} is an AI image generator inside a creative studio: describe a picture, or attach up to 14 reference images, and its agent generates it with Google’s Nano Banana Pro or ByteDance’s Seedream 5.5, then carries it on into PhotoCraft for layers and retouching, or into a video, a storyboard, or a 3D scene.`,
    start: {
      discipline: 'art',
      placeholder: 'A ceramic coffee cup on wet slate, morning window light, 4:5 for Instagram',
      examples: [
        'A product shot of a matte black water bottle on a mossy rock by a stream, soft morning light, 4:5',
        'Four looks for a fantasy heroine in a rust-red cloak, painterly, 3:4',
        'Turn this pencil sketch into a finished illustration at 2:3, keeping the composition',
        'A wide 21:9 shot of a desert town at dusk, neon signs just coming on',
      ],
    },
    apps: ['photocraft', 'blender'],
    sections: [
      {
        heading: 'Text to image with two models, or any model you name',
        paragraphs: [
          'Type what you want to see in plain words. The agent turns it into the prompt a model needs (the subject, the frame and the lens, the light and where it comes from, the style, and the aspect ratio of wherever the picture will be used) and runs it on one of two presets. You can name either one, or let the agent choose: Seedream for exploring, Nano Banana Pro for the picture you keep.',
        ],
        bullets: [
          'Nano Banana Pro, from Google: the default, and the stronger of the two. It makes pictures about 2,000 pixels on the long side, as PNG, and takes up to 14 reference images.',
          'Seedream 5.5, from ByteDance: the cheaper one, for drafts, directions, and many variations. It takes up to 10 reference images.',
          'One to four images per request, at 21:9, 16:9, 3:2, 4:3, 5:4, 1:1, 4:5, 3:4, 2:3, or 9:16, or at a shape the model picks. Seedream works in size classes, so it takes the nearest of square, 4:3, and 16:9, either way up, rather than the exact ratio.',
          'Any other image model fal.ai carries, a FLUX or a GPT Image model for instance, by name. fal’s catalog holds over a thousand models and changes every week, so the agent searches it live, reads the model’s inputs and price, and runs it with your prompt and references.',
        ],
      },
      {
        heading: 'Image generation with reference images',
        paragraphs: [
          'A prompt alone draws a new face every time. A reference fixes it. Everything a project uses lives in its library under a tag such as @mara or @bottle, and the agent hands those tags to the model as references, writing each one into the prompt where it belongs. The model knows references only by position, so the prompt it receives names them @Image1, @Image2, and so on, with a line saying what each one is.',
          'A typical run: two to four candidate looks for a character from a description, your pick, then a turnaround sheet (front, three-quarter, profile, and back) that every later picture uses as its reference. Your own photographs work the same way. Attach them to a message and each becomes a library entry, ready to use by its tag. Two to four references per picture is the range that works best, because every extra one competes for the model’s attention.',
        ],
      },
      {
        heading: 'What happens after the image is generated',
        paragraphs: [
          `A generated picture is rarely the finished piece, and in ${brand} it does not have to leave for another tool. The agent takes it into whichever app the next step needs, on the same project folder:`,
        ],
        bullets: [
          'Layers and retouching in PhotoCraft: type, masks, adjustment layers, cut-outs, and composites, saved as a layered PSD and exported as PNG, JPEG, TIFF, or WebP. The [AI image editor](/ai-image-editor/) page covers what it does.',
          'A video: the approved picture becomes a reference for a Seedance 2.5 shot, so the character who moves is the one you chose ([image to video](/image-to-video/)).',
          'A storyboard: a still for each shot, laid out on a card you put in order before any video is paid for ([AI storyboard generator](/ai-storyboard-generator/)).',
          'A 3D scene: a texture, a backdrop, or a poster on a wall in Blender, or a character picture built into a 3D model for a game ([AI 3D model generator](/ai-3d-model-generator/)).',
        ],
      },
      {
        heading: 'How to write a prompt for an AI image',
        paragraphs: [
          'The agent writes the final prompt, but it helps to know what it reaches for, because these are the words worth giving it:',
        ],
        bullets: [
          'The frame: a close-up or a wide shot, the angle, and the lens (an 85mm portrait, a 24mm interior).',
          'The light: a window on the left, golden hour, an overcast sky, or a single lamp in a dark room.',
          'The style, in one sentence that every picture of the project ends with, so a series looks like a series.',
          'What you want rather than what you do not: “an empty street” works better than “no people”.',
          'No lettering. Generated text and logos come out wrong too often, so headlines are set afterward in PhotoCraft as real type, and logos are placed from your own files.',
        ],
      },
      {
        heading: 'What an AI image costs in credits',
        paragraphs: [
          `There is no fixed price per picture, because the models are priced by their provider. ${brand} runs them on fal.ai: it asks fal for the model’s price before every call, refuses any call fal gives no price for, and charges a finished image at fal’s price for what was made plus ${brand}’s margin on images (${marginOf('images')}% by default), in credits worth ${CREDIT_VALUE} each.`,
          `An image runs as soon as you ask for it, and its result says what it cost in credits. Before a batch, such as four directions or a set of product shots, the agent says how many pictures it will make and what they will cost. A new account starts with ${FREE_CREDITS} free credits and no card.`,
        ],
      },
      {
        heading: 'Limits of AI image generation, stated plainly',
        paragraphs: ['Knowing where generated pictures go wrong is part of getting a good one:'],
        bullets: [
          'Hands, teeth, jewelry that should match on both sides, and backgrounds that melt are where generated pictures fail most. The agent checks for them when it looks at a result, and says what it sees.',
          'The agent does not look at every picture it makes. When a choice or the next step depends on one, it looks first; otherwise it tells you what it asked for, and the judgment is yours.',
          'About 2,000 pixels covers screens and small prints. A 24 by 36 inch poster at 300 pixels an inch is several times that, so the agent generates again at the poster’s shape, enlarges with grain, or runs an upscale model, and says which.',
          'A real person’s likeness or another brand’s mark is used only after the agent has asked whose it is and whether you may use it.',
        ],
      },
    ],
    steps: [
      {
        title: 'Describe the picture',
        body: 'Say what it shows and where it will be used, or attach the photos it has to match. The agent asks only what is yours to decide.',
      },
      {
        title: 'Choose from candidates',
        body: 'It generates a few options at the right aspect ratio, usually on Seedream 5.5 to explore, and keeps each in the library under its own tag.',
      },
      {
        title: 'Refine with references',
        body: 'The one you pick becomes the reference for the next pictures, made on Nano Banana Pro, so the subject stays the same while the angle, the light, or the setting changes.',
      },
      {
        title: 'Finish it or move it on',
        body: 'The agent opens PhotoCraft for type, retouching, and exports, or carries the picture into a video, a storyboard, or a 3D scene.',
      },
    ],
    faq: [
      {
        question: `Is ${brand} a free AI image generator?`,
        answer: `It is paid in credits, with free credits to start: a new account gets ${FREE_CREDITS} of them, and no card is asked for. Every image’s result says what it cost, so you can see what the credits buy before you spend more. After that, ${PLANS_FROM}, and unused credits carry over.`,
      },
      {
        question: `Which AI image model does ${brand} use?`,
        answer: `Two presets: Google’s Nano Banana Pro by default, and ByteDance’s Seedream 5.5 where a cheaper draft or many variations make more sense. Name any other image model fal.ai carries and the agent runs that one instead, with your prompt and references. The [models page](/models/) says what each preset is for.`,
      },
      {
        question: 'Can I use my own photos as references?',
        answer:
          'Yes. Attach them to a message and each becomes a library entry with a tag. Nano Banana Pro takes up to 14 references in one picture and Seedream 5.5 up to 10. The agent writes each tag into the prompt and says what to take from it, such as the face from one photo and the light from another.',
      },
      {
        question: 'Can an AI image generator put text in the picture?',
        answer:
          'It can try, and it is often wrong: misspelled words and warped logos are among the most common faults of generated pictures. So the picture is generated without lettering, and the words are set afterward in PhotoCraft as real, editable type, with your logo placed from its own file.',
      },
      {
        question: 'How long does it take to generate an image?',
        answer:
          'Seconds for a picture, a little longer for four at once or for a request that carries many references. You can stop the agent at any point, and a generation still waiting in fal’s queue is canceled rather than finished.',
      },
      {
        question: 'Do I need a powerful computer?',
        answer:
          'No. Generating runs on fal’s servers and needs nothing but the studio open in a current Chrome, Edge, Firefox, or Safari. PhotoCraft and Blender run on cloud machines streamed to the tab, so your device only plays the stream. [How the studio works](/creative-ai/) explains the rest.',
      },
    ],
    related: [
      'ai-image-editor',
      'ai-art-generator',
      'ai-photo-editor',
      'image-to-video',
      'ai-storyboard-generator',
      'ai-product-photography',
      'models',
      'creative-ai',
    ],
    updated: '2026-12-09',
  },
  {
    slug: 'ai-image-editor',
    cluster: 'generate',
    keyword: 'ai image editor',
    title: `AI Image Editor: Edit With References and Layers | ${brand} AI`,
    description:
      'Edit any image by describing the change, with up to 14 reference images, then finish it in PhotoCraft with layers, masks, and retouching you can undo.',
    eyebrow: 'AI image editing',
    h1: 'AI image editor: describe the change, then fine-tune it in layers',
    lede: `${brand}’s AI image editor works two ways: describe a change and its agent makes it with an edit model, Nano Banana Pro (up to 14 reference images) or Seedream 5.5 (up to 10); where the change needs precision, it opens PhotoCraft and makes it with layers, masks, and adjustment layers you can still change.`,
    start: {
      discipline: 'design',
      placeholder: 'Change the sky in this photo to a stormy dusk and keep everything else',
      examples: [
        'Put the sneaker from my photo on a concrete plinth in a white gallery, same angle',
        'Cut out the woman in this picture and place her on a warm gray studio background',
        'Make this image 4:5 for Instagram and set the headline “Made to last”',
        'Combine my three product photos into one flat lay on linen, soft daylight',
      ],
    },
    apps: ['photocraft', 'lightcraft'],
    sections: [
      {
        heading: 'Edit an image with a text instruction',
        paragraphs: [
          'Your picture becomes a library entry with a tag, and the agent gives it to an edit model as the first reference. The prompt then does two things in order: it names what must not change, read from the picture itself (the camera, the framing, the face, the product’s shape and label), and only then the change you asked for. Saying what stays is what keeps an edit from turning into a different picture.',
          'Edits that work well by instruction:',
        ],
        bullets: [
          'A new background, setting, season, weather, or time of day.',
          'New light: late-afternoon sun from the left, an overcast sky, the glow of a neon sign.',
          'Clothes, colors, and materials changed while the person or the object stays.',
          'Several pictures combined: the jacket from one, the model from another, the street from a third, each passed as a reference and named in the prompt as @Image1, @Image2, and @Image3.',
          'Variants of one subject: another expression, another angle, the same coat soaked by rain.',
        ],
      },
      {
        heading: 'When an AI edit drifts',
        paragraphs: [
          `An edit model redraws the whole picture, so it can change what you did not ask it to: a single door comes back as a pair, a face loosens, the words on a label rearrange. The agent shows the original and the edit side by side, says in a line what drifted, and runs it again with that part named first and more exactly, with fewer other references, or on another edit model from fal.ai’s catalog (see [the models ${brand} uses](/models/)). A picture that drifted is not presented as the one you asked for.`,
          'Every edited picture also says how it was made: which pictures went in, by tag, the model, and the prompt. That record stays on its library entry, so the next edit starts from it. To make a picture from nothing rather than change one, see the [AI image generator](/ai-image-generator/).',
        ],
      },
      {
        heading: 'Layers, masks, and retouching in PhotoCraft',
        paragraphs: [
          `PhotoCraft is ${brand}’s layered image editor, for posters, key art, thumbnails, and retouching. It runs on a cloud machine streamed to your browser tab; the agent drives it through the same commands its menus run while you watch, and you can take the controls at any moment. It works without destroying anything:`,
        ],
        bullets: [
          'A picture that will be scaled becomes a smart object first, so it can be resized again without getting softer.',
          'Masks hide, nothing is erased, and every mask can be repainted.',
          'Color and tone change through adjustment layers, never on the pixels.',
          'Retouching happens on a layer above the original, which stays at the bottom, untouched.',
          'Layers and groups are named for what they are, and two treatments of one design are two layer comps.',
        ],
      },
      {
        heading: 'Cut-outs, composites, and generative fill',
        paragraphs: [
          'Removing a background is one command in PhotoCraft: it finds the subject and makes a mask, which the agent feathers and cleans of the old background’s color. Hair, fur, glass, and smoke are where cut-outs struggle, and the agent says what is not clean rather than calling it done.',
          'PhotoCraft has no generative fill of its own: its healing and content-aware tools work from the pixels already there. Anything new is generated with an edit model and brought in as its own layer. For a composite, the agent reads the photograph first (where the light comes from, how hard the shadows are, how high the camera sits), asks for the new piece lit the same way on a plain background so it cuts cleanly, then matches scale, black levels, color, shadows, and grain, each on its own adjustment.',
        ],
      },
      {
        heading: 'Files, costs, and limits',
        paragraphs: [
          'PhotoCraft opens PNG, TIFF, PSD, and EXR renders, and saves layered work as PSD, PSB, ORA, or its own .pcraft, with flat copies as PNG, JPEG, TIFF, WebP, or PDF. It does not read or write AVIF or HEIC, has no SVG export, and delivers RGB with its color profile embedded rather than a printer’s CMYK. Photographs that need developing first go through LightCraft, covered on the [AI photo editor](/ai-photo-editor/) page.',
          `An AI edit is charged like any generated image: fal’s price for it plus ${brand}’s margin on images, in credits, said in its result. PhotoCraft’s machine is billed by the minute while it runs: it asks your approval with its hourly price before it starts, and shuts itself down after ${IDLE_SHUTDOWN_MINUTES} minutes without activity. The agent settles the brief and generates the pictures before it starts one.`,
        ],
      },
    ],
    steps: [
      {
        title: 'Bring the picture',
        body: 'Attach it to a message. It becomes a library entry under Attachments, with a tag both you and the agent can use.',
      },
      {
        title: 'Say what changes and what stays',
        body: 'One sentence is enough. The agent reads the picture, writes down what must not move, and asks only where two readings would lead to different edits.',
      },
      {
        title: 'Compare before and after',
        body: 'The original and the edit come back side by side. Ask for another pass, another model, or the exact version in layers.',
      },
      {
        title: 'Finish and export',
        body: 'PhotoCraft adds the type, the grade, and the last retouch, then exports a layered master and a flat copy for each place the picture goes.',
      },
    ],
    faq: [
      {
        question: 'Can AI edit an image from a text description?',
        answer:
          'Yes. Describe the change in plain words, and the agent runs it on an edit model with your picture as the first reference: Nano Banana Pro by default, Seedream 5.5 for cheaper drafts. For changes that have to be exact, such as one color, one mask, or one line of type, it uses PhotoCraft instead.',
      },
      {
        question: 'Does editing change my original image?',
        answer:
          'No. An AI edit makes a new picture, kept as the newest image of its library entry while the earlier ones stay. In PhotoCraft the original layer stays at the bottom, untouched, and every change sits on a layer or an adjustment above it.',
      },
      {
        question: 'Can it remove the background from an image?',
        answer:
          'Yes. PhotoCraft’s Remove Background finds the subject and masks the rest, and the agent refines the edge. A background-removal model from fal.ai’s catalog is another route, run when you ask for it, with its price said first.',
      },
      {
        question: 'Is there generative fill?',
        answer:
          'Not inside PhotoCraft. New content comes from an edit model, generated to fit the picture and laid in as its own layer with a mask, so it can be moved, toned, or removed later.',
      },
      {
        question: 'Can I edit the layers myself?',
        answer:
          'Yes. PhotoCraft is on your Screen while the agent works, and you can take the controls whenever you like. The master is saved in the project folder as .pcraft or PSD, so the next session opens it where you left off.',
      },
      {
        question: 'Will it change a face or a body?',
        answer: `Only if you ask. Reshaping a face or a body, removing a permanent feature, and changing skin are decisions the agent brings to you first, asking what you want kept. [How ${brand} works with you](/creative-ai/) covers the decisions that stay yours.`,
      },
    ],
    related: [
      'ai-photo-editor',
      'ai-image-generator',
      'ai-art-generator',
      'image-to-video',
      'ai-product-photography',
      'ai-logo-generator',
      'creative-ai',
    ],
    updated: '2026-12-09',
  },
  {
    slug: 'ai-photo-editor',
    cluster: 'generate',
    keyword: 'ai photo editor',
    title: `AI Photo Editor: Retouch, Relight, and Grade | ${brand} AI`,
    description:
      'Develop, grade, retouch, and relight your photos with an AI agent: LightCraft for raw files, PhotoCraft for retouching, Nano Banana Pro for new light.',
    eyebrow: 'AI photo editing',
    h1: 'An AI photo editor that develops, retouches, and relights your photos',
    lede: `${brand} is an AI photo editor where an agent works on your photographs with you: it develops and grades them non-destructively in LightCraft, retouches and cuts them out in PhotoCraft, and, where a change needs pixels the camera never caught, such as new light or a new background, generates them with Nano Banana Pro from your photo.`,
    start: {
      discipline: 'photography',
      placeholder: 'Develop these wedding photos with one warm, soft look',
      examples: [
        'Develop these 40 wedding photos with one warm, soft look and pick the best 12',
        'Retouch this headshot: clean up the skin but keep the freckles',
        'Relight this product photo as if it were shot by a window at golden hour',
        'Swap the cluttered background of this portrait for a plain studio gray',
      ],
    },
    apps: ['lightcraft', 'photocraft'],
    sections: [
      {
        heading: 'Develop and grade photos in LightCraft',
        paragraphs: [
          'LightCraft is the darkroom. It develops raw files and JPEGs through profile and lens corrections, white balance, exposure, tone, color, local adjustments, detail, and crop. A look built on one hero photo carries across a whole set and is kept as a preset, and black and white is a look of its own rather than a filter.',
          'Nothing done in LightCraft changes a photograph’s file. Every edit is a record kept beside it, with undo, a history, and versions, so the original can always be had again. LightCraft can run in your own browser tab with no machine and no credits, for JPEG and PNG photos, keeping its edits in that browser; raw files, and the measurements below, use a cloud machine.',
          'On a machine, before it proposes anything, the agent renders the photo and reads its histogram, then speaks in a photographer’s numbers: how much of the sky is clipped, where the faces sit, how far it would pull the highlights. You decide the look; it carries it out and shows a before-and-after.',
        ],
      },
      {
        heading: 'AI photo retouching in PhotoCraft',
        paragraphs: [
          'Skin, cut-outs, composites, and type are PhotoCraft’s work, on a layered master the agent never flattens unasked (the [AI image editor](/ai-image-editor/) page covers its layers). It retouches in a fixed order: develop, clean up dust and blemishes and stray hairs, even the skin with tone and texture treated apart, shape with dodge and burn, correct the color and then grade it, and finish with grain.',
          'The rule is retouching nobody notices. What is temporary goes (a spot, a crease, dust on the lens); what is the person stays (lines, moles, freckles, texture), and skin still has pores at full size. Reshaping a face or a body, or changing a complexion, never happens unless you ask for it.',
        ],
      },
      {
        heading: 'Relight a photo or change its background with AI',
        paragraphs: [
          'New light and a new background are not development: the camera never recorded them, so they are generated. The agent gives your photo to Nano Banana Pro’s edit model as the first reference and writes the prompt in two parts: first what must not change (the face, the pose, the clothes, the camera’s angle and framing), then the change, such as golden-hour light from a window on the left, or a plain warm studio wall.',
          'The result is a new picture made from yours, so the agent shows it beside the original and checks what generated pictures tend to get wrong: hands, teeth, glasses and earrings that do not match, skin too smooth, a likeness that drifted. Where your own pixels must stay, it takes the other route: it cuts the subject out in PhotoCraft and sets it on a generated background lit to match, with a contact shadow and one grain over both. Product photos follow the same path; see [AI product photography](/ai-product-photography/).',
        ],
      },
      {
        heading: 'Photo enhancer and upscaling: what is possible',
        paragraphs: ['An honest list of what each tool can and cannot do to a photo:'],
        bullets: [
          'Exposure, color, shadow detail, and sharpness are developed in LightCraft from what the file holds. LightCraft has no AI denoise or super resolution, and its masks are rule-based rather than found by a model.',
          'Dust, blemishes, and small distractions are healed in PhotoCraft from the pixels around them.',
          'Upscaling is a model from fal.ai’s catalog, run when you ask for it, with its price said first. PhotoCraft can enlarge a picture too, but resampling makes it bigger and softer, not more detailed, and the agent says so.',
          'HEIC photos from a phone are not a format either app is known to read, so export JPEGs from the phone or convert them first.',
        ],
      },
      {
        heading: 'Exporting photos for web, print, and social',
        paragraphs: [
          'LightCraft exports a set for the web, for print, and for each social platform, and asks before it exports a delivery, naming the format, the size, and the count. A retouched master from PhotoCraft goes out as a TIFF that carries its color profile, which is what most printers ask for, and as flat JPEG or PNG copies for screens. To make a picture that was never photographed, the [AI image generator](/ai-image-generator/) is the place to start.',
        ],
      },
    ],
    steps: [
      {
        title: 'Bring the photos',
        body: 'Attach the shoot, raw files or JPEGs. Each one becomes an entry in the project’s library.',
      },
      {
        title: 'Cull and set the look',
        body: 'The agent proposes picks and a look on one hero frame; nothing is rejected or applied to the set until you say so.',
      },
      {
        title: 'Retouch and relight what needs it',
        body: 'Portraits and products go to PhotoCraft; anything the camera did not catch is generated from your photo and shown beside it.',
      },
      {
        title: 'Export the set',
        body: 'Each destination gets its own files, at the size and format it needs, listed in the project with where they are.',
      },
    ],
    faq: [
      {
        question: 'Is there a free AI photo editor?',
        answer: `LightCraft itself can run in your browser tab with no machine and no credits, for JPEG and PNG photos. The agent’s work and any generated pixels are paid in credits, and a new account starts with ${FREE_CREDITS} free credits and no card, so you can try a whole edit before paying anything.`,
      },
      {
        question: 'Does it work with raw files?',
        answer:
          'Yes, on a cloud machine. LightCraft develops raw files (Nikon NEF, Sony ARW, and Fujifilm RAF among those checked) and JPEGs non-destructively, and never changes the original file. A few raw variants, such as some Canon CR3 files, open only from their camera preview, and for those the agent asks for a DNG or a JPEG. Retouching and composites then happen in PhotoCraft on the developed photo.',
      },
      {
        question: 'Can AI change the background of my photo?',
        answer:
          'Yes, two ways. The whole photo can be generated again with a new background while the prompt holds the subject, or the subject can be cut out in PhotoCraft and placed on a generated background lit to match. The second keeps your own pixels of the person or the product.',
      },
      {
        question: 'Will the AI change my face?',
        answer:
          'Not unless you ask. Retouching removes what is temporary and keeps what is you, and any change to a face, a body, or skin is a question the agent puts to you first. A relit photo is checked against the original for likeness, and the agent says if it drifted.',
      },
      {
        question: 'Can it fix a blurry or low-resolution photo?',
        answer: `Partly. Sharpness and detail are developed from what the file holds, and an upscale model can make a photo larger with detail the model adds. A badly out-of-focus face cannot be recovered as it was, and the agent says what it can and cannot do with a given file. [The models ${brand} uses](/models/) are listed in one place.`,
      },
    ],
    related: [
      'ai-image-editor',
      'ai-image-generator',
      'ai-art-generator',
      'image-to-video',
      'ai-product-photography',
      'models',
      'creative-ai',
    ],
    updated: '2026-12-09',
  },
  {
    slug: 'ai-art-generator',
    cluster: 'generate',
    keyword: 'ai art generator',
    title: `AI Art Generator: Illustration and Concept Art | ${brand} AI`,
    description:
      'Make illustration, concept art, and painterly pieces with an AI art director: styles from your references, consistent characters, finished in PhotoCraft.',
    eyebrow: 'AI art',
    h1: 'AI art generator with an art director built in',
    lede: `${brand} is an AI art generator that starts with the look: its agent proposes two or three visual directions as style frames, you choose one, and every piece after it, from character sheets to finished illustrations, is generated with Nano Banana Pro or Seedream 5.5 against your references, then finished in PhotoCraft or built in 3D in Blender.`,
    start: {
      discipline: 'art',
      format: 'Illustration',
      placeholder: 'Three looks for a picture book about a fox who keeps a lighthouse',
      examples: [
        'Three looks for a picture book about a fox who keeps a lighthouse',
        'Concept art for a rain-soaked market street in a floating city, 21:9',
        'A character sheet for a young knight in patched armor: front, side, and back',
        'A painterly portrait of my dog from these three photos, warm and loose',
      ],
    },
    apps: ['photocraft', 'blender'],
    sections: [
      {
        heading: 'Start from a direction, not a lucky prompt',
        paragraphs: [
          'Ask for art and the agent first shows you ways it could look. An art direction agent makes two or three directions that differ in idea, not in detail: hand-drawn 2D against painted against stylized 3D, say, rather than three shades of one. Each comes with a name, a style line, and one style frame of the same moment, so you compare looks rather than subjects.',
          'The style line is one sentence of at most 25 words, naming the medium first and then the palette, the light, and the texture. Once you choose, it is refined into the project’s look and ends every prompt after it, which is what makes the tenth picture belong with the first. Directions are explored on Seedream 5.5, the cheaper model; the look you keep is made on Nano Banana Pro.',
        ],
      },
      {
        heading: 'AI art styles from references, not from names',
        paragraphs: [
          'Style lines describe qualities. They do not name a living artist, a studio, or another work, and the agent will not prompt with one: it describes what you like about it instead, such as flat fields of color, a dry-brush edge, or a palette of rust and slate.',
          'The surest way to a style is to show it. Attach your own sketches, paintings, or a mood board, and the agent passes them as references, up to 14 on Nano Banana Pro, and says in the prompt what to take from each: “the palette of @ref-harbor, not its subject”, or “the line weight of @sketch-03”.',
        ],
      },
      {
        heading: 'Illustration, concept art, painting, and 3D objects',
        paragraphs: [`The Art discipline in ${brand} has four formats, and the agent works each a little differently:`],
        bullets: [
          'Illustration: finished pieces at the shape they will be used, a cover at 2:3, a spread at 3:2, with any type set afterward in PhotoCraft.',
          'Concept art: two to four candidate looks for a character, your pick turned into a turnaround sheet (front, three-quarter, profile, back), a face close-up, and the variants the story needs; places as empty plates; props on plain ground.',
          'Painting: painterly pieces from a style line and your references, finished in PhotoCraft with a grade and grain over everything, and open there for you to paint over by hand.',
          'A 3D object: a picture of one object, whole and seen from the front, becomes a 3D model through an image-to-3D model on fal.ai, after your approval of its price, and is finished in Blender. See the [AI 3D model generator](/ai-3d-model-generator/).',
        ],
      },
      {
        heading: 'Keeping a character the same across a series',
        paragraphs: [
          'Every approved design is a library entry with a tag, and a reference to the tag always sends the entry’s newest image. So candidates, extra views, and variants are entries of their own, the picture a prompt should use is the last one made into its entry, and superseded pictures move to an archive rather than disappearing. When a face drifts in a later piece, the fix goes back to the sheet, not to the wording of one prompt.',
          'The same entries carry into motion: an approved character can be animated with [image to video](/image-to-video/), and a set of stills becomes a [storyboard](/ai-storyboard-generator/) before a film is shot.',
        ],
      },
      {
        heading: 'Printing AI art, and other honest limits',
        paragraphs: ['What to expect before a piece goes on a wall or a cover:'],
        bullets: [
          'A generated picture is about 2,000 pixels on its long side. That covers screens and small prints; a large print means generating again at the print’s shape, enlarging with grain, or an upscale model, and the agent says which it chose.',
          'Prints are delivered as TIFF in RGB with the color profile embedded, for the printer to convert.',
          'Hands, lettering, and anything that should be symmetrical are checked before a piece is built on, and text is set as real type.',
          'The taste is yours. The agent recommends, but it does not generate a piece again because it would have chosen differently.',
        ],
      },
      {
        heading: 'What AI art costs',
        paragraphs: [
          `Each picture is charged at fal.ai’s price for it plus ${brand}’s margin on images, in credits, and its result says the figure. Directions run on the cheaper model, and the agent says what a batch will cost before it starts one. PhotoCraft and Blender run on cloud machines billed by the minute, started only when the work needs them.`,
        ],
      },
    ],
    steps: [
      {
        title: 'Name the subject and the use',
        body: 'A picture book, a game’s cast, a print for a wall: the use decides the shape and the size.',
      },
      {
        title: 'Choose a direction',
        body: 'Two or three style frames of the same moment, each with its style line. Pick one, or keep what you like from two.',
      },
      {
        title: 'Design the characters and places',
        body: 'Candidates, then sheets, each approved by you before anything is built on it.',
      },
      {
        title: 'Make and finish the pieces',
        body: 'The finals run on Nano Banana Pro with the approved entries as references, then PhotoCraft adds type, grade, and grain.',
      },
    ],
    faq: [
      {
        question: 'Can an AI art generator copy a famous artist’s style?',
        answer:
          'The agent does not prompt with a living artist’s name, a studio, or another work. It describes the qualities you are after, and your own references show the model the rest. That gives you a style of your own rather than an imitation.',
      },
      {
        question: 'Is there a free AI art generator?',
        answer: `${brand} starts you with free credits rather than a free tier: ${FREE_CREDITS} credits for a new account, with no card. Each picture’s cost is shown in its result, and directions run on the cheaper Seedream 5.5, so the credits go further while you explore.`,
      },
      {
        question: 'Can I keep the same character across many images?',
        answer:
          'Yes. That is what the library is for: an approved turnaround sheet is the reference every later picture uses, and up to 14 references can go into one picture on Nano Banana Pro. The [AI image generator](/ai-image-generator/) page covers references in more detail.',
      },
      {
        question: 'Can AI art become a 3D model or an animation?',
        answer:
          'Both. A picture of one object or character, drawn whole and from the front, can be built into a 3D model and finished in Blender, and approved characters and places can be animated in video with Seedance 2.5.',
      },
      {
        question: 'Can I paint on the AI art myself?',
        answer: `Yes. PhotoCraft is on your Screen while the agent works, and you can take the controls to paint, mask, or move anything; the layered master stays in the project folder for the next session. [What ${brand} is](/creative-ai/) explains how you and the agent share the apps.`,
      },
    ],
    related: [
      'ai-image-generator',
      'ai-image-editor',
      'image-to-video',
      'ai-photo-editor',
      'pixel-art-generator',
      'ai-3d-model-generator',
      'ai-storyboard-generator',
      'creative-ai',
    ],
    updated: '2026-12-09',
  },
  {
    slug: 'ai-video-generator',
    cluster: 'generate',
    keyword: 'ai video generator',
    title: `AI Video Generator: Seedance 2.5, Then the Edit | ${brand} AI`,
    description:
      'Generate AI video with Seedance 2.5 from text and up to 30 references, in 4 to 30 second clips up to 1080p, then cut them into a film with sound.',
    eyebrow: 'AI video',
    h1: 'An AI video generator that also cuts the film',
    lede: `${brand} is an AI video generator that does not stop at the clip: its agent generates shots with ByteDance’s Seedance 2.5 (standard, fast, or draft; 4 to 14 seconds, or up to 30 on fast; 480p to 1080p; up to 30 references), keeps every take in your project’s library, and cuts them into a film with sound in the Cut Room or FilmCraft.`,
    start: {
      discipline: 'media',
      placeholder: 'A one-minute short about a lighthouse keeper who finds a message in a bottle',
      examples: [
        'A one-minute short about a lighthouse keeper who finds a message in a bottle',
        'A 30-second vertical ad for a cold brew coffee, bright, with fast cuts',
        'Five 6-second clips from my product photos for a launch post',
        'A music video for my song: a neon city at night, a dancer on a rooftop',
      ],
    },
    apps: ['cutroom', 'filmcraft'],
    sections: [
      {
        heading: 'Seedance 2.5 standard, fast, and draft',
        paragraphs: [
          'Every shot runs on one of three settings of Seedance 2.5, ByteDance’s video model, and the agent picks the one the step calls for:',
        ],
        bullets: [
          'Standard: the reference-to-video model, at 480p, 720p (the default), or 1080p, in clips of 4 to 14 seconds. For working shots and finals.',
          'Fast: Seedance 2.5 Flash, quicker and cheaper, at 480p or 720p, in clips of 4 to 30 seconds. For longer takes and quick iterations.',
          'Draft: Seedance 2.5’s own 480p preview, 4 to 14 seconds. For testing whether a look holds in motion before paying for the shot.',
          'Aspect ratios 21:9, 16:9, 4:3, 1:1, 3:4, and 9:16, or one the model picks.',
        ],
      },
      {
        heading: 'Consistent characters with up to 30 references',
        paragraphs: [
          'A generated video drifts when the model has only words. In a project, every character, place, prop, and product is a library entry with an approved picture, and a shot names the ones in frame as references, up to 30 per clip. The model reads them by position: pictures as @Image1 and @Image2, an earlier take as @Video1, a track as @Audio1. Two to four per shot is the working range.',
          'A shot that has to flow out of the one before takes that take as a reference, so the motion and the light carry across the cut; the seconds of the referenced take are billed along with the new ones. Name another video model fal.ai carries, a Kling or a Veo model for instance, and the agent finds it in fal’s catalog, reads its inputs and price, and runs it with the same prompt and references.',
        ],
      },
      {
        heading: 'AI video with sound',
        paragraphs: [
          'Seedance 2.5 generates sound with each shot: ambience, effects, and lip-synced speech. Write the line in the prompt as it should be spoken, and that production sound becomes the dialogue track in the edit. It cannot be changed afterward without generating the shot again, so dialogue is settled in the script first. Music, a narrator, and extra effects come later, from the [AI music generator](/ai-music-generator/) and its siblings, or from your own files.',
        ],
      },
      {
        heading: 'From AI clips to a cut film',
        paragraphs: [
          'Clips are takes, not a film. When the takes of a scene are chosen, the agent opens the Cut Room, an editing machine it drives by commands: it assembles the shots in order with handles, shows a small, quick glimpse of every cut, takes your notes (a second more, a flip, a swap, a shot made again) one command each, lays music, voice, and effects, and renders in full only when you say it is right.',
          'What only a timeline does, such as a grade, picture over picture, a mix on tracks, or a ProRes master, goes on in FilmCraft, a full non-linear editor that runs in your browser tab at no cost or on a cloud machine. The [AI video editor](/ai-video-editor/) and [AI film maker](/ai-film-maker/) pages cover the edit and the whole production.',
        ],
      },
      {
        heading: 'What AI video costs, and when you are asked',
        paragraphs: [
          `Seedance bills a clip by its pixels and its length, so a second at 1080p costs more than a second at 720p, and 720p more than 480p. ${brand} charges fal.ai’s price for the call plus its margin on video (${marginOf('videos')}% by default), in credits worth ${CREDIT_VALUE} each.`,
          'Every video waits for your approval before it runs. The card names the model, the length, the resolution, and the estimated cost in credits; you can approve it once, or always for that project, and take the “always” back in the Environment panel. The agent always gives a length, since a clip left to choose its own has no price until it is made, and it locks a film’s shot list with its total cost before generating the shots.',
        ],
      },
      {
        heading: 'Limits of AI video generation',
        paragraphs: ['Three things worth knowing before the first shot:'],
        bullets: [
          'One generation is one camera setup, at most 14 seconds (30 on fast). Longer scenes are several shots, cut together.',
          'Faces, hands, and screen direction can drift in motion. The agent can look at frames of a take, but it cannot watch the motion itself, so it tells you what to look for.',
          'A video takes minutes, not seconds. You can stop the agent, and a clip still waiting in fal’s queue is canceled.',
        ],
      },
    ],
    steps: [
      {
        title: 'Say what the video is',
        body: 'A film, a social clip, a vertical episode, an ad, a music video, or a lesson. The kind decides how the agent starts.',
      },
      {
        title: 'Approve the look and the cast',
        body: 'Style frames, then each character, place, and product as a picture you approve, all generated before any video.',
      },
      {
        title: 'Test, then shoot',
        body: 'Four- or five-second drafts at 480p prove the look in motion; then each shot is generated with its price on the approval card.',
      },
      {
        title: 'Cut it together',
        body: 'The Cut Room assembles the chosen takes, shows a glimpse of each cut, and renders the film in full on your yes.',
      },
    ],
    faq: [
      {
        question: 'How long can an AI video be?',
        answer:
          'A single generated clip runs 4 to 14 seconds on Seedance 2.5 standard and draft, and up to 30 on fast. A longer video is several shots cut together in the Cut Room or FilmCraft, so its length is the edit’s, not the model’s.',
      },
      {
        question: 'Is there a free AI video generator?',
        answer: `Video comes with a plan; the ${FREE_CREDITS} free credits a new account gets make its first pictures. Video costs more to generate than pictures, so the agent tests at 480p first and asks your approval, with the estimate, before every clip.`,
      },
      {
        question: 'Can AI make a whole film?',
        answer: `It can make every shot, and in ${brand} it also writes the script with you, designs the cast, and cuts and scores the result. The decisions that are yours stay yours: the story, the look, and which takes to keep. See the [AI film maker](/ai-film-maker/).`,
      },
      {
        question: 'Does AI-generated video have sound?',
        answer:
          'Yes. Seedance 2.5 makes ambience, effects, and lip-synced speech with each shot. Music, a narrator, or a specific sound effect is generated separately and laid in the edit.',
      },
      {
        question: 'Can I edit my own footage too?',
        answer:
          'Yes. Attach the footage and the Cut Room or FilmCraft opens it beside generated shots; clips of any size, frame rate, or color standard sit together in one edit.',
      },
      {
        question: `Which video model does ${brand} use?`,
        answer: `Seedance 2.5 from ByteDance, in three settings, standard, fast, and draft, chosen per shot. Any other video model fal.ai carries can be named and run instead. The [models page](/models/) explains how ${brand} chooses.`,
      },
    ],
    related: [
      'image-to-video',
      'text-to-video',
      'ai-image-generator',
      'ai-music-generator',
      'ai-film-maker',
      'ai-video-editor',
      'ai-commercial-maker',
      'moody-vs-runway',
    ],
    updated: '2026-12-09',
  },
  {
    slug: 'image-to-video',
    cluster: 'generate',
    keyword: 'image to video',
    title: `Image to Video: Animate Stills With References | ${brand} AI`,
    description:
      'Turn images into video: up to 30 stills named @Image1, @Image2 in the prompt, animated by Seedance 2.5 into 4 to 30 second clips, then edited into a cut.',
    eyebrow: 'Image to video',
    h1: 'Image to video: animate your stills, shot by shot',
    lede: `${brand} turns images into video by handing your stills to ByteDance’s Seedance 2.5 as references: each picture is named in the prompt as @Image1, @Image2, and so on, up to 30 of them, and the prompt says what moves, how the camera moves, and what is heard, for a clip of 4 to 14 seconds, or up to 30 on the fast model.`,
    start: {
      discipline: 'media',
      placeholder: 'Animate this product photo: a slow orbit, 6 seconds, 9:16',
      examples: [
        'Animate this product photo: a slow orbit around the bottle on a wet black table, 6 seconds, 9:16',
        'Make my fox illustration move: wind in the grass, the fox looks up at the moon',
        'Put my three character pictures in one shot, walking into the tavern together',
        'Turn these five travel photos into short clips with gentle camera moves',
      ],
    },
    apps: ['cutroom', 'filmcraft'],
    sections: [
      {
        heading: 'How image to video works',
        paragraphs: [
          'Every picture in a project is a library entry with a tag, whether you uploaded it or the agent generated it. The tags go into the prompt where they belong, and the studio rewrites the prompt for the model, which knows references only by position:',
        ],
        bullets: [
          'You write: “Medium shot. @mara turns from the window of @kitchen-night. Static camera.”',
          'The model reads: “Medium shot. @Image1 turns from the window of @Image2. Static camera. @Image1 is Mara. @Image2 is Kitchen, night.”',
        ],
      },
      {
        heading: 'Photo to video: products, art, and characters',
        paragraphs: [
          'Every reference is named in the prompt, the references are listed in the order the prompt first names them, and each is introduced once with its description, word for word. A tag that is not passed as a reference is only text to the model. With that in place, stills of very different kinds animate the same way:',
        ],
        bullets: [
          'A product photo becomes a slow orbit on a wet black table, a hero push-in, or the product in use in a generated place; see [AI product photography](/ai-product-photography/). An ad gets its hero shots generated in each delivery shape ([AI commercial maker](/ai-commercial-maker/)).',
          'An illustration or a painting moves in its own style: wind in the grass, a lantern flickering, the camera drifting across the scene.',
          'A character sheet and an environment plate go into one shot together, so the character is the one you approved, standing in the place you approved.',
          'A portrait takes a turn of the head, a breath, a slow push-in. Before a real person’s photo is used, the agent asks whose likeness it is and whether you may use it.',
        ],
      },
      {
        heading: 'Writing the motion prompt',
        paragraphs: [
          'An image-to-video prompt is 40 to 120 words in the present tense, in this order: the frame (shot size, angle, lens), the subject and one action with a clear start and end, the place and the light, one camera move, the style line, any dialogue, and the sound. The picture already shows what things look like, so the words go to what changes.',
        ],
        bullets: [
          'Camera moves that steer a shot: static and locked off, push-in, pull-back, pan, tilt, tracking, crane up or down, handheld, orbit, whip pan, and rack focus.',
          'One action per shot. Several beats from one setup come from one longer take, cut apart in the edit.',
          'Normal speed. A slow-motion or sped-up moment you may want to change is generated at normal speed and retimed in the edit.',
        ],
      },
      {
        heading: 'Settings, tests, and cost',
        paragraphs: [
          'Stills animate on Seedance 2.5 standard at 480p, 720p, or 1080p in 4 to 14 seconds, on fast at 480p or 720p for up to 30 seconds, or as a 480p draft. The aspect ratio follows the delivery: 9:16 for a phone, 16:9 or 21:9 for a film, 1:1 or 3:4 for a feed. The [models page](/models/) sets the presets side by side.',
          `The first test of a still costs a fraction of a shot: four or five seconds at the lowest resolution, which answers the question that matters early, whether the face and the clothes hold when they move. Each clip then asks your approval with its estimated cost in credits before it runs, charged at fal.ai’s price plus ${brand}’s margin on video. A video among the references adds its own seconds to the bill.`,
        ],
      },
      {
        heading: 'When the clip has to start on your exact frame',
        paragraphs: [
          'Seedance 2.5’s reference-to-video takes your pictures as references for who and what is in the shot and how they look; it is not told to open on any one of them. Where a clip must begin exactly on your frame, or a still has to speak a line in sync with a voice, ask for an image-to-video or lip-sync model by name: the agent finds one in fal.ai’s catalog, reads its inputs and price, and runs it after your approval.',
        ],
      },
      {
        heading: 'Then edit the clips',
        paragraphs: [
          'Animated stills are raw material. The agent keeps every take in the library, continues a shot by giving it the take before as a reference, and cuts the chosen takes together in the Cut Room with music, a voice, and captions, or in FilmCraft when the edit needs a timeline. The [AI video generator](/ai-video-generator/) page follows the whole path from clips to a film.',
        ],
      },
    ],
    steps: [
      {
        title: 'Bring or make the stills',
        body: 'Upload photos or art, or have the agent generate pictures for you to approve. Each becomes a tagged entry.',
      },
      {
        title: 'Describe the motion',
        body: 'Say what moves and how the camera moves; the agent writes the full prompt with every tag in place.',
      },
      {
        title: 'Test at draft',
        body: 'A four-second draft at 480p shows whether the look holds before you pay for the shot.',
      },
      {
        title: 'Generate and approve',
        body: 'Each clip runs after you approve its card, which names the model, the length, the resolution, and the estimate.',
      },
      {
        title: 'Cut and export',
        body: 'The chosen takes are cut together with sound and exported for wherever they will play.',
      },
    ],
    faq: [
      {
        question: 'Can I turn a photo into a video for free?',
        answer: `Video comes with a plan; a new account’s ${FREE_CREDITS} free credits make its first pictures. Video costs more than images, so start with a 480p draft of four or five seconds, which is the cheapest way to see your photo move.`,
      },
      {
        question: 'How many images can I use in one video?',
        answer:
          'Up to 30 references per clip on Seedance 2.5. In practice two to four work best: the characters in frame, the place, and the one prop the shot is about. Every extra reference competes for the model’s attention.',
      },
      {
        question: 'Will the video keep the face from my image?',
        answer:
          'References keep it far closer than words alone, and a short test shows whether it holds in motion. When a face drifts, the fix is at the reference: a clearer turnaround sheet, or a face close-up passed as a second reference.',
      },
      {
        question: 'What resolution and aspect ratio can I get?',
        answer:
          'Up to 1080p on Seedance 2.5 standard, 720p on fast, and 480p for drafts, at 21:9, 16:9, 4:3, 1:1, 3:4, or 9:16, or at a shape the model picks.',
      },
      {
        question: 'Can I add music or a voice to the clip?',
        answer:
          'Seedance 2.5 already makes ambience, effects, and spoken lines with the picture. For a song, a narrator, or a precise effect, see the [AI music generator](/ai-music-generator/) and the [AI voice generator](/ai-voice-generator/); the agent lays them in the edit.',
      },
    ],
    related: [
      'ai-video-generator',
      'text-to-video',
      'ai-image-generator',
      'ai-art-generator',
      'ai-product-photography',
      'ai-commercial-maker',
      'text-to-animation',
      'models',
    ],
    updated: '2026-12-09',
  },
  {
    slug: 'text-to-video',
    cluster: 'generate',
    keyword: 'text to video',
    title: `Text to Video: From a Sentence or a Script | ${brand} AI`,
    description:
      'Text to video at two scales: one sentence becomes a Seedance 2.5 clip, and a whole script becomes a shot list of consistent shots, cut with sound.',
    eyebrow: 'Text to video',
    h1: 'Text to video, from one sentence to a whole script',
    lede: `${brand} turns text into video at two scales: a sentence becomes a 4 to 14 second clip from ByteDance’s Seedance 2.5 (up to 30 seconds on its fast model), and a script becomes a shot list whose shots are generated with the same characters and places in each, then cut together with sound in the Cut Room.`,
    start: {
      discipline: 'media',
      format: 'Film & TV',
      placeholder: 'A 45-second short: a girl teaches a robot to fly a kite',
      examples: [
        'A 45-second short: a girl teaches a robot to fly a kite on a windy beach',
        'Here is my two-page script for a thriller scene; turn it into shots',
        'A red fox crossing fresh snow at dawn, 8 seconds, 16:9',
        'A vertical teaser for my web series: three shots, ending on a cliffhanger',
      ],
    },
    apps: ['cutroom', 'filmcraft', 'hyperframes'],
    sections: [
      {
        heading: 'From a sentence to a clip',
        paragraphs: [
          'A sentence is enough to start. The agent expands it into the prompt a video model needs, in a fixed order: the frame, the subject and one action with a beginning and an end, the place and its light, one camera move, a style line, any spoken words, and the sound. Typed as “a fox in the snow”, it might reach the model as a wide shot at eye level on a 35mm lens, a red fox trotting across fresh snow at the edge of a birch wood, a slow pan left, soft overcast light, and the crunch of snow under the wind.',
          'You choose the shape (9:16 for a phone, 16:9 or 21:9 for a screen), the agent sets the length and the resolution, and the clip runs once you approve its card, which shows the estimated cost.',
        ],
      },
      {
        heading: 'Script to video: a sequence of shots',
        paragraphs: [
          'A story needs more than one clip, and more than one clip needs a plan. Bring a script, or write one with the agent (see the [AI script writer](/ai-script-writer/)), and the production runs in order:',
        ],
        bullets: [
          'Breakdown: every character, place, and prop the script names.',
          'Library: each one designed as a picture you approve, under a tag the shots will use.',
          'Tests: four or five seconds of each main character and place at 480p, to see the look hold in motion.',
          'Shot list: each shot with its size, angle, lens, move, action, line of dialogue, references, length, resolution, and cost, locked with its total.',
          'Shots: one take of every shot of a scene, reviewed with you, and retakes only where they are needed.',
        ],
      },
      {
        heading: 'Why text alone is not enough for a story',
        paragraphs: [
          'Text alone gives a model nothing to hold a face to, so the same character comes out different in every shot. That is why the script’s cast and places become pictures first: each shot passes the ones in frame as references, up to 30, named in the prompt as @Image1 and @Image2, and the face, the coat, and the kitchen stay what you approved. The style line, one sentence that ends every prompt, does the same for the look.',
          'Each shot is generated a second longer than its cut at each end, so the edit has handles to trim. Before any video is paid for, the shots can also be seen as a [storyboard](/ai-storyboard-generator/): a still per shot, put in order on a card.',
        ],
      },
      {
        heading: 'Text to animation without generated footage',
        paragraphs: [
          'Not every text wants generated footage. For an explainer or a story told in graphics, the Cut Room draws a motion-graphics video in code from your script and its voiceover, in one of seven styles: a map story, bold kinetic words, an evidence board, a whiteboard sketch, a chart story, a paper theater, or a shadow play. Every piece lands on the word of the voice that names it, and no picture is generated. See [text to animation](/text-to-animation/).',
          'HyperFrames, which renders video written as HTML and animation frame by frame, is the other route for titles, captions, and charts in motion, once you turn it on in Settings, under Video editing.',
        ],
      },
      {
        heading: 'Costs, approvals, and limits',
        paragraphs: [
          `A clip is charged at fal.ai’s price for it plus ${brand}’s margin on video, in credits, and the price follows the pixels and the seconds: 1080p costs more per second than 480p. A script’s shot list adds every shot up before anything is generated, so you agree the budget once; each clip then asks its own approval, unless you allow them for the project.`,
        ],
        bullets: [
          'Spoken lines are generated with the picture and lip-synced, and cannot be changed afterward without making the shot again. Lock the dialogue in the script first, or put the words in a voiceover instead.',
          'One generation is one camera setup unless you ask the model to cut; the cut is otherwise made in the edit.',
          'Screen direction and eyelines are kept by a continuity sheet the agent checks before every shot, but motion is judged by you: the agent sees frames, not movement.',
        ],
      },
    ],
    steps: [
      {
        title: 'Write or paste the text',
        body: 'A sentence for a clip, or a treatment or a script for a story.',
      },
      {
        title: 'Agree the look and the cast',
        body: 'Style frames first, then each character and place as a picture you approve.',
      },
      {
        title: 'Lock the shot list',
        body: 'Every shot with its length, resolution, and cost, and the total, before anything is generated.',
      },
      {
        title: 'Generate the shots',
        body: 'One take per shot, a scene at a time, each approved with its estimate.',
      },
      {
        title: 'Cut and export',
        body: 'The Cut Room assembles the takes with music and voice, and renders in full on your yes.',
      },
    ],
    faq: [
      {
        question: 'Can AI turn a script into a video?',
        answer:
          'Yes, as a production rather than one generation: the script is broken down, the cast and places are designed and approved, a shot list is locked with its cost, and every shot is generated with the right references and cut together. The [AI film maker](/ai-film-maker/) covers the whole path.',
      },
      {
        question: 'How long can a text to video clip be?',
        answer:
          'From 4 to 14 seconds on Seedance 2.5 standard and draft, and up to 30 on fast. A longer video is several clips edited together, so its length is set in the edit.',
      },
      {
        question: 'Is text to video free?',
        answer: `Video comes with a plan; the ${FREE_CREDITS} free credits a new account gets make its first pictures. Video costs more than pictures, so drafts at 480p come first, and every clip shows its estimate before it runs.`,
      },
      {
        question: 'Can I add a voiceover to a text to video?',
        answer:
          'Yes. A narration is generated line by line with Gemini 3.8 Flash TTS in one of thirty voices, or recorded by you, and laid in the Cut Room, where the footage is fitted to the voice. See the [AI voice generator](/ai-voice-generator/).',
      },
      {
        question: 'What is the difference between text to video and image to video?',
        answer: `Text to video starts from words alone; [image to video](/image-to-video/) starts from pictures passed as references. In a story the two meet: the text is the prompt, and the approved pictures keep every shot consistent. [How ${brand} works](/creative-ai/) shows where each fits.`,
      },
    ],
    related: [
      'ai-video-generator',
      'image-to-video',
      'ai-voice-generator',
      'ai-script-writer',
      'ai-film-maker',
      'text-to-animation',
      'ai-storyboard-generator',
      'creative-ai',
    ],
    updated: '2026-12-09',
  },
  {
    slug: 'ai-music-generator',
    cluster: 'generate',
    keyword: 'ai music generator',
    title: `AI Music Generator: Songs and Instrumentals | ${brand} AI`,
    description:
      'Generate songs with lyrics or instrumentals up to five minutes with MiniMax Music 3, compare takes by ear, then arrange, mix, and master in SoundCraft.',
    eyebrow: 'AI music',
    h1: 'AI music generator for songs, instrumentals, and scores',
    lede: `${brand}’s AI music generator writes with MiniMax Music 3: describe the genre, mood, tempo, instruments, and voice, add your lyrics or ask for an instrumental, and get a piece of up to five minutes, in up to four takes to compare by ear, which the agent can then cut, layer, mix, and master in SoundCraft, a digital audio workstation.`,
    start: {
      discipline: 'music',
      format: 'Song',
      placeholder: 'An upbeat indie pop song about a summer road trip',
      examples: [
        'An upbeat indie pop song about a summer road trip, female vocals, around 120 bpm',
        'A two-minute lo-fi instrumental for studying: warm Rhodes, soft drums, vinyl crackle',
        'Here are my lyrics: three versions, one acoustic, one synth-pop, one rock',
        'A tense orchestral cue for a 45-second chase scene',
      ],
    },
    apps: ['soundcraft', 'filmcraft', 'cutroom'],
    sections: [
      {
        heading: 'An AI song generator: lyrics, structure, and length',
        paragraphs: [
          'A song starts from a sentence or two about how it sounds (the genre, the mood, the tempo, the instruments, the kind of voice) and the lyrics, with structure tags such as [verse] and [chorus] each on a line of its own. A piece is either sung or instrumental: MiniMax Music 3 requires a lyric sheet, so an instrumental is asked for with one that holds a single [instrumental] tag.',
        ],
        bullets: [
          'Length: a minute unless you ask for more, and up to five minutes.',
          'Takes: one to four per request, each its own call, run at once. A take that fails is reported and charged nothing, and the others are kept.',
          'Listening: every take plays in the conversation, and versions can be laid side by side on a card of tiles that each play, to compare by ear.',
        ],
      },
      {
        heading: 'Your lyrics, your call',
        paragraphs: [
          'Lyrics are yours. The agent can write them with you, but what goes to the model is the approved text, word for word, and the sound agent that makes the versions never rewrites a line. Versions differ in one named way, the arrangement, the tempo, or the voice, so you hear that difference and nothing else.',
          'Prompts describe qualities rather than naming an artist, a band, or a song to imitate: “brushed drums, a warm upright bass, a hushed voice close to the microphone” rather than a name. For a single effect rather than a piece of music, use the [AI sound effects generator](/ai-sound-effects-generator/).',
        ],
      },
      {
        heading: 'Arrange, mix, and master in SoundCraft',
        paragraphs: [
          `A generated take is a finished mix in one file. To make it yours, the agent brings it into SoundCraft, ${brand}’s digital audio workstation, which runs on a cloud machine streamed to your tab:`,
        ],
        bullets: [
          'Edit it: sections trimmed, moved, repeated, and faded at every edge, for a longer intro or a cleaner ending.',
          'Write around it: drums, a bass line, chords with real voicings, or a melody, as notes on SoundCraft’s instruments, humanized rather than locked to the grid at one velocity.',
          'Bring your own: vocals, recordings, and samples imported and lined up against it.',
          'Mix and master: balance, EQ, compression, reverb, and automation, then a master to a stated loudness, by default a -14 LUFS WAV and an MP3 for streaming, with stems of the parts written in SoundCraft.',
        ],
      },
      {
        heading: 'You listen, the agent measures',
        paragraphs: [
          'The agent cannot hear. It measures every bounce (its loudness and its true peak) and asks you to listen at each checkpoint, telling you where to listen and for what, and it never calls a mix good on its own say-so. Because a generated song arrives as one mix, the parts you can change on their own are the ones made in SoundCraft.',
        ],
      },
      {
        heading: 'Music for films, videos, and games',
        paragraphs: [
          `Music is often for something else. For a film, the agent spots the cut, writes cues in SoundCraft or generates them, and hands them over as 48 kHz, 24-bit WAV files with their start times; the Cut Room lays them under the voice, ducked while it speaks, and FilmCraft makes the final mix. A music video starts from the track, brought or generated, and its shots are cut to it ([AI video generator](/ai-video-generator/)). In a browser game made in ${brand}, a generated theme becomes one of the game’s files that a game script loops ([AI game maker](/ai-game-maker/)).`,
        ],
      },
      {
        heading: 'What AI music costs',
        paragraphs: [
          `A song is charged at fal.ai’s price for it plus ${brand}’s margin on sound (${marginOf('sound')}% by default), in credits, and each result says the figure. Before a batch of versions, the agent says how many it will make and what they will cost. SoundCraft’s machine is billed by the minute while it runs and stops itself after ${IDLE_SHUTDOWN_MINUTES} minutes without activity. [The models page](/models/) lists every model the studio uses.`,
        ],
      },
    ],
    steps: [
      {
        title: 'Write the brief',
        body: 'Genre, mood, tempo, length, and what it is for: a release, a film, a game, a gift.',
      },
      {
        title: 'Approve the lyrics',
        body: 'Bring them or write them with the agent; nothing is generated until the words are settled. An instrumental skips this.',
      },
      {
        title: 'Compare versions',
        body: 'Two to four takes that differ in one way, each playing in the conversation. Pick one, or ask for another pass.',
      },
      {
        title: 'Produce it in SoundCraft',
        body: 'Edit, add parts, mix, and master, listening at every checkpoint.',
      },
      {
        title: 'Export the master',
        body: 'A WAV and an MP3, or cue files for a film, kept in the project’s library.',
      },
    ],
    faq: [
      {
        question: 'Can AI make a full song with vocals?',
        answer:
          'Yes. MiniMax Music 3 sings your lyrics in the voice you describe, in a piece of up to five minutes. Give the structure with tags such as [verse] and [chorus], and the song follows it.',
      },
      {
        question: 'Is there a free AI music generator?',
        answer: `${brand} starts you with free credits rather than a free tier: ${FREE_CREDITS} for a new account, with no card. Each song’s result says what it cost, and ${PLANS_FROM} once the free credits run out.`,
      },
      {
        question: 'Can I make instrumental music?',
        answer:
          'Yes. Ask for an instrumental and the lyric sheet sent to the model is a single [instrumental] tag. Background music for a video, a loop to study to, and a film cue are all made this way.',
      },
      {
        question: 'Can I get stems?',
        answer:
          'Of the parts made in SoundCraft, yes: the session exports a master and stems of its tracks. A generated song is one mixed file, so it comes as one stem of its own.',
      },
      {
        question: 'Can it imitate a famous artist?',
        answer: `No. Prompts describe the sound, the instruments, the tempo, and the kind of voice, instead of naming an artist, a band, or a song to copy. [What ${brand} is](/creative-ai/) explains what the agent will and will not do.`,
      },
    ],
    related: [
      'ai-sound-effects-generator',
      'ai-voice-generator',
      'ai-video-generator',
      'text-to-video',
      'ai-film-maker',
      'ai-video-editor',
      'ai-game-maker',
      'creative-ai',
    ],
    updated: '2026-12-09',
  },
  {
    slug: 'ai-voice-generator',
    cluster: 'generate',
    keyword: 'ai voice generator',
    title: `AI Voice Generator: Text to Speech in 30 Voices | ${brand} AI`,
    description:
      'Text to speech with Gemini 3.8 Flash TTS: thirty voices, a line of direction for tone, pace, and accent, and voiceovers laid and mastered under your video.',
    eyebrow: 'AI voice',
    h1: 'AI voice generator and text to speech, directed like a read',
    lede: `${brand}’s AI voice generator speaks your words with Google’s Gemini 3.8 Flash TTS, in any of thirty voices, with a line of direction for the delivery (tone, pace, accent) that shapes the read without being spoken; its agent then lays the takes as voiceover in a film or an explainer, mastered, with the music ducked under it.`,
    start: {
      discipline: 'media',
      format: 'Education',
      placeholder: 'Read this 90-second product intro in a warm, confident voice',
      examples: [
        'Read this 90-second product intro in a warm, confident voice',
        'Audition five voices for my documentary narrator on the same line',
        'A calm, slow bedtime story narration with a soft British accent',
        'Voice the narrator of my explainer and lay it under the footage with music',
      ],
    },
    apps: ['cutroom', 'filmcraft', 'soundcraft'],
    sections: [
      {
        heading: 'Text to speech in thirty voices',
        paragraphs: [
          `Gemini 3.8 Flash TTS has thirty voices, each with a name: ${VOICE_LIST}. Kore is the one used when none is chosen. They are the model’s own voices; [the models page](/models/) lists the rest of what ${brand} runs.`,
          `A spoken line is as long as its words, so there is no length to set: pace is part of the direction. Each request makes one take, and up to four takes run at once. Speech is estimated by the thousand characters spoken, charged at fal.ai’s price plus ${brand}’s margin on sound, in credits, and each result says what it cost.`,
        ],
      },
      {
        heading: 'Directing the delivery',
        paragraphs: [
          'The direction is one line on how the words are said, the way a director talks to a voice actor: “warm and unhurried, a slight smile”, “clipped and urgent, a news reader’s pace”, “a soft Scottish accent, close to the microphone”. The model follows it and does not speak it.',
          'The words themselves go in exactly as they should be heard, and a few habits keep the read clean:',
        ],
        bullets: [
          'Normal case. A word in capitals may be spelled out letter by letter.',
          'A name the voice gets wrong is written the way it sounds.',
          'No word of a line is changed by the agent. A line that looks wrong is pointed out to you, not rewritten.',
          'Narration is made a line at a time, so one bad take is redone on its own.',
        ],
      },
      {
        heading: 'Voice auditions by ear',
        paragraphs: [
          'Choosing a voice is easier by ear than by name. For an audition, the same line is read by several voices with the same direction, each saved as its own entry, and the takes come back on a card of tiles you play one after another. The voice you pick, and its direction, are then used for every line that speaker has.',
        ],
      },
      {
        heading: 'AI voiceover for videos, films, and explainers',
        paragraphs: [
          'A voice is usually for picture. In the Cut Room the agent lays the narration on a timeline, a line at a time with its timing written out for subtitles, masters it with a voice chain (a dry, warm preset at -16 LUFS by default), and cuts the footage to the voice: the narration sets the length, and every key word lands on its shot. Music sits about 10 dB under the voice and ducks further while it speaks. FilmCraft takes over where the mix needs tracks.',
          'A motion-graphics explainer is timed the same way, with each drawn piece arriving on the word that names it ([text to video](/text-to-video/)). Characters who speak inside generated shots are voiced by the video model itself, lip-synced; a generated voice can also be matched to a still or a clip through a lip-sync model in fal.ai’s catalog, after your approval of its price. The [AI video editor](/ai-video-editor/) covers the edit around the voice.',
        ],
      },
      {
        heading: 'Whose voice it is',
        paragraphs: [
          'The thirty voices belong to the model, not to any person. The sound agent that makes voices never imitates a real person’s voice and never builds one from someone’s recordings; a request for either comes back to you as a question about the right to that voice. A commercial that features a real person’s voice needs that person’s permission, and the agent asks for it.',
        ],
      },
    ],
    steps: [
      {
        title: 'Paste the script',
        body: 'The exact words, in normal case, and who says each line.',
      },
      {
        title: 'Audition the voices',
        body: 'One line, several voices, the same direction. Pick by ear.',
      },
      {
        title: 'Direct the read',
        body: 'Tone, pace, and accent in a line. Redo any take on its own.',
      },
      {
        title: 'Lay it under picture',
        body: 'The Cut Room lays and masters the voice, ducks the music, and fits the cut to it.',
      },
    ],
    faq: [
      {
        question: 'Is there a free AI voice generator?',
        answer: `Not free, but every new account gets ${FREE_CREDITS} free credits and no card is needed. Speech is estimated by the characters spoken, so a longer line costs more, and each result says exactly what it cost.`,
      },
      {
        question: 'Can it clone my voice?',
        answer:
          'Cloning is not one of the presets. The thirty voices are the model’s own, and a request to imitate a real person, or to build a voice from recordings, is met first with a question about whose voice it is and whether you have the right to use it.',
      },
      {
        question: 'Can I choose an accent?',
        answer:
          'Yes. An accent is set in the direction line, along with tone and pace: “a light Irish accent, relaxed, a little slower than conversation”. The words are spoken as written, so spell a name the way it should sound.',
      },
      {
        question: 'How long can the text be?',
        answer:
          'A line is as long as its words; there is no length to set. Narration is generated a line or a paragraph at a time, which keeps every take short enough to redo on its own and makes the timing easy to fit to picture.',
      },
      {
        question: 'Can I use the voice in my video or podcast?',
        answer:
          'Yes. Each take is kept in the project’s library to download, lay in the Cut Room or FilmCraft, or mix in SoundCraft with music from the [AI music generator](/ai-music-generator/).',
      },
    ],
    related: [
      'ai-music-generator',
      'ai-sound-effects-generator',
      'text-to-video',
      'ai-video-generator',
      'ai-video-editor',
      'text-to-animation',
      'creative-ai',
    ],
    updated: '2026-12-09',
  },
  {
    slug: 'ai-sound-effects-generator',
    cluster: 'generate',
    keyword: 'ai sound effects generator',
    title: `AI Sound Effects Generator: 0.5 to 30 Seconds | ${brand} AI`,
    description:
      'Generate sound effects from a description with ElevenLabs Sound Effects v3: 0.5 to 30 seconds, up to four takes, then placed in a film, a mix, or a game.',
    eyebrow: 'AI sound effects',
    h1: 'AI sound effects generator, from a description to a placed sound',
    lede: `${brand}’s AI sound effects generator makes each effect with ElevenLabs Sound Effects v3 from a description of up to 450 characters, half a second to thirty seconds long, in up to four takes to compare by ear, and its agent places the one you choose in a film’s edit, a SoundCraft mix, or a browser game.`,
    start: {
      discipline: 'music',
      placeholder: 'Footsteps on gravel, a man in heavy boots, slow, 6 seconds',
      examples: [
        'Footsteps on gravel, a man in heavy boots, slow, 6 seconds',
        'A sci-fi door whooshing open with a hydraulic hiss, three takes',
        'Rain on a tin roof with distant thunder, 30 seconds, to loop',
        'A soft UI click and a short success chime for an app',
      ],
    },
    apps: ['soundcraft', 'filmcraft', 'cutroom'],
    sections: [
      {
        heading: 'Text to sound effect: describe what is heard',
        paragraphs: [
          'A good description says what is heard, in the order it is heard, in plain words: the source, the action, and the space. “A heavy wooden door slams in a stone hall, one short echo” gives the model all three. Longer is not better; the model takes at most 450 characters, and a longer description is refused before anything is paid for.',
        ],
        bullets: [
          'Length: from half a second to thirty seconds. Give it, or leave it to the model, which then picks a length that suits the sound.',
          'Takes: one to four per request, run at once. Each is kept in the project’s library under a tag a mix, an edit, or a game can name, and a take that does not come back is charged nothing.',
          `Cost: each take is charged at fal.ai’s price plus ${brand}’s margin on sound, in credits, said in its result; giving a length lets the agent quote it more closely before it runs.`,
        ],
      },
      {
        heading: 'Compare takes by ear',
        paragraphs: [
          'The agent cannot hear, so it never tells you an effect sounds right. It tells you what it asked for and what to listen for in each take (a tail cut short, a sound that changes halfway, a space bigger than the scene), and lays the takes on a card of tiles that each play, so you choose by ear. Music and voices are made the same way; see the [AI music generator](/ai-music-generator/) and the [AI voice generator](/ai-voice-generator/).',
        ],
      },
      {
        heading: 'Placing sound effects in a mix',
        paragraphs: [
          'An effect only works in its place. In SoundCraft, a digital audio workstation on a cloud machine, the agent imports the take, lines it up, trims it, fades every edge, sits it in the scene’s space with EQ and reverb, and automates its level. A thirty-second ambience can be looped for as long as the scene runs.',
          'For picture, effects go to the edit: the Cut Room lays each one at its time, under the voice, and FilmCraft places it on a track of its own, so the final mix can move it frame by frame. SoundCraft delivers cues as 48 kHz, 24-bit WAV files with their start times written down, ready for either. The [AI video editor](/ai-video-editor/) covers the edit itself.',
        ],
      },
      {
        heading: 'Sound effects for video and games',
        paragraphs: [
          'A Seedance 2.5 shot already carries ambience and effects generated with its picture, and they cannot be changed afterward. A generated effect is for what the shot lacks or what has to land exactly: the door, the hit, the whoosh on a title. Where a whole clip needs sound made from its picture, a video-to-audio model in fal.ai’s catalog can make it, run after your approval of its price.',
          `In a browser game made in ${brand}, a generated sound becomes one of the game’s files, and a game script plays it on an event: a coin collected, a jump, a door opening. See the [AI game maker](/ai-game-maker/).`,
        ],
      },
      {
        heading: 'Where the work runs',
        paragraphs: [
          `Generating needs no machine: the takes are made on fal’s servers and play in the conversation. SoundCraft and the Cut Room start on cloud machines only when a mix or an edit needs them, ask your approval with their hourly price first, and shut themselves down after ${IDLE_SHUTDOWN_MINUTES} minutes without activity. The Cut Room’s own commands call no paid service, so an edit there costs only its machine’s minutes. [How ${brand} works](/creative-ai/) covers the rest of the studio.`,
        ],
      },
    ],
    steps: [
      {
        title: 'Describe the sound',
        body: 'Source, action, and space, in the order they are heard, with a length if you know it.',
      },
      {
        title: 'Compare the takes',
        body: 'Up to four at once, played side by side. Pick one, or change one thing and go again.',
      },
      {
        title: 'Place it',
        body: 'In the edit at its time, in a SoundCraft mix in its space, or in a game on its event.',
      },
      {
        title: 'Export the mix',
        body: 'The finished scene or cue goes out as WAV, with the effect where it belongs.',
      },
    ],
    faq: [
      {
        question: 'Is there a free AI sound effects generator?',
        answer: `${brand} gives a new account ${FREE_CREDITS} free credits and asks for no card, so you can try the generator and see each effect’s cost in its result before paying anything. After that, ${PLANS_FROM}.`,
      },
      {
        question: 'How long can an AI sound effect be?',
        answer:
          'From half a second to thirty seconds per take. A longer ambience is a thirty-second take looped and crossfaded in SoundCraft, or several takes laid end to end.',
      },
      {
        question: 'Can it add sound effects to my video automatically?',
        answer:
          'The agent places effects at the moments you name, or that it finds in the cut. To make sound for a whole clip from its picture, it can run a video-to-audio model from fal.ai’s catalog after your approval.',
      },
      {
        question: 'Can I use the sound effects in a game?',
        answer: `Yes. In a Three.js game made in ${brand}, the effect joins the game’s files and a script plays it on an event. For a game made elsewhere, download the file from the project’s library.`,
      },
      {
        question: 'What makes a good sound effect prompt?',
        answer:
          'Plain words for the source, the action, and the space, in the order they are heard, with a length. “Footsteps on gravel, a man in heavy boots, slow, outdoors, 6 seconds” works better than a list of adjectives.',
      },
    ],
    related: [
      'ai-music-generator',
      'ai-voice-generator',
      'ai-video-generator',
      'image-to-video',
      'ai-video-editor',
      'ai-game-maker',
      'ai-film-maker',
      'creative-ai',
    ],
    updated: '2026-12-09',
  },
];
