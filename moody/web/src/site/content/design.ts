/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * Design and architecture: CAD, buildings, interiors, floor plans, products, logos, and fashion.
 *
 * Every figure that is a price or a credit count is read from the catalog here, so the pages cannot
 * drift from the product: the credits a new account starts with, the lowest plan's price, the GPUs
 * of the machine tiers, the minutes after which an idle engine stops, and the versions of the apps
 * a page names. What CADCraft, VectorCraft, PhotoCraft, LightCraft, Blender, and Unreal Engine do
 * here is what their skills under `moody/skills/` record as run; what those skills list as not
 * possible yet is said on the page as a limit.
 * @module
 */
import { brand, catalog, findApp, IDLE_SHUTDOWN_MINUTES } from '../../lib/catalog';
import { creditCount, usd } from '../../lib/format';
import type { ContentPage } from '../types';
import { AGENT_BLENDER, FREE_MACHINE } from './free';

/** What a new account starts with, as a phrase: "500 free credits". */
const FREE_CREDITS = `${creditCount(catalog.signup_credits)} free credits`;

/** The lowest monthly plan's price, as text such as "$20". */
const PLANS_FROM = usd(Math.min(...catalog.plans.map((plan) => plan.usd)));

/** The GPUs of the tiers that have one, as a list such as "T4, L4, or A10". */
const GPUS = new Intl.ListFormat('en-US', { type: 'disjunction' }).format(
  catalog.tiers.flatMap((tier) => (tier.gpu === null ? [] : [tier.gpu])),
);

/**
 * An app's name with the version the catalog offers, such as "Blender 5.2 LTS".
 *
 * @param id The app's catalog identifier.
 * @returns The name and its version, the name alone where no version is offered, or the
 *   identifier where the catalog has no such app.
 */
function withVersion(id: string): string {
  const app = findApp(id);
  if (app === undefined) {
    return id;
  }
  return app.version === '' ? app.name : `${app.name} ${app.version}`;
}

/** The cluster's pages, in the order its hub and the footer list them. */
export const designPages: readonly ContentPage[] = [
  {
    slug: 'ai-cad',
    cluster: 'design',
    keyword: 'ai cad',
    title: `AI CAD: Draft Plans and Parts with an Agent | ${brand} AI`,
    description: `${brand}’s agent drafts floor plans and part drawings in CADCraft at real size, dimensions and checks them, and exports DXF, DWG, PDF, or an STL through Blender.`,
    eyebrow: 'AI CAD',
    h1: 'AI CAD that drafts with you, at real size',
    lede: `AI CAD in ${brand} is an agent that drafts in CADCraft, an open-source 2D CAD application, through its command channel: it asks the questions that fix a drawing, draws plans and part drawings at real size, dimensions and checks them, and delivers PDF, DXF, DWG, SVG, or PNG. When you need 3D, it builds the model from the drawing in Blender, which also writes STL for printing.`,
    start: {
      discipline: 'architecture',
      placeholder: 'Describe the part, plan, or building, and the file you need at the end',
      examples: [
        'Draft a 120 × 80 mm mounting bracket in 3 mm aluminum with four M5 holes on a 90 × 50 mm pattern, and give me a DXF for the laser cutter.',
        'Turn my hand sketch of a 10 × 8 m two-bedroom flat into a furnished floor plan at 1:50 on an A3 sheet.',
        'Open the DWG of our ground floor and add a dimensioned detail of the new stair.',
        'A 450 mm high stool from 12 mm birch plywood that slots together, drawn for a CNC router and rendered in Blender.',
      ],
    },
    apps: ['cadcraft', 'blender'],
    sections: [
      {
        heading: `What AI CAD means in ${brand}`,
        paragraphs: [
          `In ${brand}, AI CAD is not a picture of a drawing. The agent works the way a drafter does, in a real CAD application you can watch on your Screen: ${withVersion('cadcraft')}, a 2D drafting program in the command-line tradition, with layers, line weights, blocks, hatches, every kind of dimension, feature control frames, paper-space layouts with scaled viewports, and constraints with named parameters. Every action is a command the agent sends it, so what you see is the drawing itself. CADCraft is one of the apps of [${brand}’s creative studio](/creative-ai/), where one agent drives several apps on the same project.`,
          'You stay the designer. The agent proposes two to four options with a reason for each (a wall thickness, a hole pattern, a sheet scale), you choose, and it draws exactly that. It asks before anything you would live with or pay to make: the units and the standard, room sizes, door positions, hole sizes, and any dimension your brief does not give, because a guessed dimension on a drawing looks exactly like a decided one. Layer names, line weights, and text heights it decides and reports.',
        ],
      },
      {
        heading: 'AI CAD drawings the agent can make',
        paragraphs: ['CADCraft covers the drawing stage of buildings, interiors, and products:'],
        bullets: [
          'Floor plans furnished from a block library: walls cut solid, doors with their swings, windows, furniture and fixtures at real sizes, room names with measured areas, a north arrow, and a scale bar. The [AI floor plan generator](/ai-floor-plan-generator/) page goes through one.',
          'Elevations, sections, and details on sheets with a border and title block, at a standard scale such as 1:50, or a quarter inch to the foot in US practice.',
          'Part and product drawings with tolerances: general tolerances to ISO 2768-1, geometric tolerances to ISO 1101 or ASME Y14.5, and design intent held by constraints, so a hole pattern stays centered when the plate grows.',
          'Cutting files for a laser, waterjet, or router: a DXF at 1:1 holding only closed outlines on the cut layer, with doubled lines removed.',
          'Drawings you bring: a DXF or DWG opened with its layers and dimensions, an SVG brought to real size from one known dimension, or a scan or photo traced over on a layer that does not print.',
        ],
      },
      {
        heading: 'Is AI CAD accurate? How the drawing is checked',
        paragraphs: [
          'A drawing is a promise someone will build from, so the agent reads every number back from the geometry instead of trusting the picture. It adds up each dimension chain and confirms it closes on the overall size, measures areas from closed outlines, audits the file, removes doubled geometry, and confirms the units are the ones the brief named. Before a plan or a part is issued, you get the checks as a table: what was required, what was measured, and whether it passed.',
          'Checks for people and for making come from published figures: door openings and turning circles from the ADA Standards, corridor and stair sizes from the International Residential Code, kitchen aisles from NKBA guidelines, and hole-to-edge distances, bend radii, and wall thicknesses for sheet metal, CNC milling, and 3D printing. A failed check is yours to fix or accept, never changed quietly. The agent is not the engineer or architect of record: a licensed professional confirms code compliance and structure.',
        ],
      },
      {
        heading: 'From CAD drawing to 3D model, render, and STL',
        paragraphs: [
          `CADCraft is two-dimensional, so 3D happens in ${withVersion('blender')} on the same project folder. The agent exports the drawing as DXF, imports it into Blender at true size, and extrudes each layer’s closed outlines to the heights you state, because a plan holds none: walls to the ceiling height you gave, furniture to its own height, openings filled above and below at the sill and head you agree. You can also open [Blender in the browser](/blender-online/) and work in it yourself.`,
          'From there Blender makes renders, turntables, and files for other tools: STL for printing, and GLB, OBJ, FBX, or USD for the web and game engines. A flat part with holes becomes a printable STL in millimeters, checked for non-manifold edges and for a volume that matches the drawing. The drawing stays the source: when a size changes, it changes in CADCraft first, and the model is imported again.',
        ],
      },
      {
        heading: 'CAD file formats: what goes in and what comes out',
        paragraphs: [
          'A DWG that CADCraft saves drops what its DWG library does not model, such as custom objects and some extended data, and its DWG files have not yet been confirmed to open cleanly in AutoCAD. If you will send DWG to a consultant, have them open the first one before you rely on it; DXF is the safer exchange format.',
        ],
        bullets: [
          'Writes PDF sheets, DXF (the format it keeps in full), DWG, SVG, and PNG.',
          'Reads DXF, DWG, and SVG; a PDF, a scan, or a photo comes in as a picture to draw over.',
          'Through Blender: STL, GLB, OBJ, FBX, and USD meshes.',
          'Not available: STEP, IGES, parametric solids, and BIM objects. A part for a shop that asks for STEP is delivered as a dimensioned drawing.',
        ],
      },
      {
        heading: 'Is AI CAD free? Your browser tab or a cloud machine',
        paragraphs: [
          `CADCraft runs in two places. In your own browser tab it costs nothing to run: it works while your ${brand} tab is in front, and saves the open drawing with your project, as DXF, a few seconds after each change. A cloud machine is for what the tab cannot do (writing DWG, tracing over a PDF, working while you are away), charged by the minute at its tier’s price, and an engine left idle for ${IDLE_SHUTDOWN_MINUTES} minutes shuts itself down.`,
          `What you pay for is the agent’s work and any machine time. Every account starts with ${FREE_CREDITS} and no card; after that, plans start at ${PLANS_FROM} a month. [Pricing](/pricing/) lists what credits cover. CADCraft on a cloud machine needs a plan or added credits.`,
        ],
      },
    ],
    steps: [
      {
        title: 'Say what you are making',
        body: 'Describe the building, room, or part and what you need at the end: a drawing set, a cutting file, a model, or a render. Add a DXF, DWG, sketch, or photo if you have one.',
      },
      {
        title: 'Settle units, scale, and fixed sizes',
        body: 'The agent asks one question at a time: millimeters with ISO or feet and inches with US practice, the sheet and its scale, and what cannot move. It writes the answers down before the first line.',
      },
      {
        title: 'Watch it draw, and decide',
        body: 'CADCraft opens on your Screen. The agent draws each stage at real size, shows a clean render of the drawing as it prints, and stops at every decision that is yours.',
      },
      {
        title: 'Check and export',
        body: 'You get the checks with their numbers, then PDF sheets and DXF or DWG files, and an STL or renders from Blender if you asked for 3D.',
      },
    ],
    faq: [
      {
        question: 'Is there an AI that can do CAD?',
        answer: `Yes. In ${brand}, an AI agent drafts in CADCraft, a real 2D CAD application, through its command channel. It draws at real size on layers, dimensions and checks the drawing, and exports DXF, DWG, PDF, SVG, or PNG. You direct it in plain language and approve each decision.`,
      },
      {
        question: 'Can AI make 3D CAD models?',
        answer: 'Partly. CADCraft is 2D, so the agent builds 3D in Blender from the drawing: a mesh at true size that can be rendered or exported as STL, GLB, OBJ, FBX, or USD. It does not make parametric solids or STEP files, so a machined part that needs STEP goes to a solid modeler with the dimensioned drawing as its brief.',
      },
      {
        question: 'Is there a free AI CAD tool?',
        answer: `${brand} gives every new account ${FREE_CREDITS}, with no card needed, and CADCraft itself runs in your browser tab at no cost. The agent’s turns and any cloud machine are paid from credits, so the free credits are a start rather than unlimited use.`,
      },
      {
        question: 'Can it open my AutoCAD files?',
        answer: 'It opens DXF and DWG files with their layers, blocks, and dimensions, works on a copy, and reads them back to you before changing anything. A DWG it saves may lose custom objects and some extended data, so exchange in DXF, and have the recipient of a first DWG open it before anyone relies on it.',
      },
      {
        question: 'Will the drawings meet building code?',
        answer: 'The agent checks what a drawing can show: dimensions that close, measured areas, and clearances against published figures such as the ADA Standards and the International Residential Code. It is not the architect or engineer of record, and local rules it looks up are leads to confirm. A licensed professional confirms code compliance and structure.',
      },
      {
        question: 'Do I need to know CAD to use it?',
        answer: 'No. You describe the job and answer the questions that decide it; the agent handles layers, line weights, dimension styles, and file names. If you do know CAD, you can watch every command land and ask for exact changes, like moving a wall 150 mm or switching a sheet to 1:50.',
      },
    ],
    related: [
      'text-to-cad',
      'ai-floor-plan-generator',
      'ai-architecture-generator',
      'ai-interior-design',
      'blender-online',
      'ai-3d-model-generator',
      'creative-ai',
    ],
    updated: '2026-12-09',
  },
  {
    slug: 'text-to-cad',
    cluster: 'design',
    keyword: 'text to cad',
    title: `Text to CAD: A Dimensioned PDF or DXF From Words | ${brand} AI`,
    description: `Describe a part and ${brand}’s agent drafts it in CADCraft: dimensioned and checked, then exported as a PDF drawing or a DXF cutting file.`,
    eyebrow: 'Text to CAD',
    h1: 'Text to CAD: describe it, and get a drawing you can make',
    lede: `Text to CAD in ${brand} turns a written description into a dimensioned drawing in CADCraft: the agent asks for the sizes and the process your words leave open, draws at 1:1 with the tolerances that matter, checks it against how it will be made, and hands you a PDF, a DXF cutting file, or an STL for a flat-profile part, made in Blender. CADCraft runs in your browser tab; new accounts get ${FREE_CREDITS} for the agent’s work, with no card.`,
    start: {
      discipline: 'architecture',
      format: 'Product',
      placeholder: 'Describe the part: what it does, what it must fit, and how it will be made',
      examples: [
        'A wall hook for a road bike, 3D printed in PETG on a 220 × 220 mm bed, holding the top tube with a 28 mm opening.',
        'A 3 mm aluminum bracket that bolts a shelf to a 40 mm square post with two M6 bolts, laser cut and bent once.',
        'A slot-together side table from 12 mm birch plywood, 500 mm high, cut on a CNC router with no screws.',
        'An acrylic lid for a 150 × 100 mm box, laser cut from 3 mm sheet, with a finger hole and four M3 screw holes in the corners.',
      ],
    },
    apps: ['cadcraft', 'blender'],
    sections: [
      {
        heading: 'What you get, and what you don’t',
        paragraphs: [
          'You get a PDF drawing or a DXF cutting file, and an STL for a flat-profile part, made in Blender. You don’t get STEP or IGES, a parametric solid, or any load or stress calculation.',
        ],
      },
      {
        heading: `How text to CAD works in ${brand}`,
        paragraphs: [
          `A sentence is not a drawing yet. “A bracket for a shelf” leaves the material, the thickness, the hole sizes, and the load open, and a drawing that fills them in silently hands you guesses that look like decisions. The agent of [${brand}’s creative studio](/creative-ai/) reads your description, says what it fixes and what it leaves open, and asks for the rest one question at a time, its own recommendation first: how the part will be made, the material and its thickness, what it must fit (a 28 mm tube, an M8 bolt, a wall stud), and the units.`,
          'Then it writes the design down in numbers and waits for your yes before it opens CADCraft. It draws the fixed features first (the outline, the mating holes, the faces everything is measured from) and builds the rest from them, with constraints and named parameters so the design intent survives a change. You watch the drawing build on your Screen and see a clean render of it at each stage, with the numbers it measured.',
        ],
      },
      {
        heading: 'What comes out of text to CAD',
        paragraphs: ['Each file is made for the person or machine that reads it:'],
        bullets: [
          'A part drawing on a sheet: the views, dimensions to the features that function, general tolerances to ISO 2768-1 with tighter ones only where a fit needs them, and a title block, as PDF.',
          'A cutting file for a laser, waterjet, plasma cutter, or router: a DXF at 1:1 with only closed outlines on the cut layer, no dimensions or text, no doubled lines, in an older DXF version if your shop asks.',
          'The working drawing as DXF, or DWG for someone who needs it, plus SVG and PNG.',
          'A 3D-printable STL, made in Blender from the drawing’s outlines and the thickness you set, for a part that is a flat profile.',
          'A render or a turntable of the object from Blender, and a GLB model you can turn around in the conversation.',
        ],
      },
      {
        heading: 'Text to CAD for laser cutting and CNC',
        paragraphs: [
          'A cut part is designed around its sheet: the thickness becomes the module every slot and tab is sized to. Before it issues the file, the agent checks the rules of the process against your thickness: holes at least as wide as the sheet is thick for a laser, holes at least twice the thickness from an edge, inside corners rounded rather than sharp, and holes far enough from a bend. For CNC milling it rounds inside corners to the cutter’s radius and keeps pockets within reach of a standard cutter.',
          `Kerf compensation stays with the shop: the drawing holds nominal sizes and says so, and the file name or a note gives the unit and thickness. ${brand} does not drive the machine; you or your maker run the cut. For larger projects, the [AI CAD](/ai-cad/) page covers plans and drawing sets.`,
        ],
      },
      {
        heading: 'Text to 3D print: STL through Blender',
        paragraphs: [
          'CADCraft writes no STL, so a printable part goes through Blender on the same project. The closed outlines of the part’s layer are filled between the outer edge and the holes, extruded by the thickness, and written as an STL in millimeters. The agent confirms there are no non-manifold edges and that the volume matches the drawing’s area times the thickness before calling it printable.',
          `It designs for your printer in the drawing: walls at least two nozzle widths thick, holes drawn a little larger because they print small, a gap on each side of a sliding fit, and the whole part inside your bed with room to spare. A part with bosses, pockets, chamfers, or bends is more than an extruded outline: the agent models it from the drawing’s views in [Blender](/blender-online/) as a mesh, or tells you it belongs in a solid modeler.`,
        ],
      },
      {
        heading: 'What text to CAD does not replace',
        paragraphs: [
          'The agent tells you what a hook or a bracket was sized by (a rule of thumb, a stock section) and that it is untested until someone builds one. If a part carries a load that matters to anyone’s safety, an engineer checks it before it is used.',
        ],
        bullets: [
          'Curves are approximated where ellipses and splines meet, so precise work is built from lines, arcs, and circles.',
          'DWG files it saves have not yet been confirmed in AutoCAD: send DXF, or have the recipient open the first DWG.',
          'The printer or the cutter is yours to run: you get the file and the settings to check.',
        ],
      },
    ],
    steps: [
      {
        title: 'Describe the part',
        body: 'Say what it is, what it must do, and how it will be made. Add a sketch, a photo with one known size, or a DXF if you have one.',
      },
      {
        title: 'Agree the numbers',
        body: 'The agent asks what your words leave open, writes the sizes and tolerances back to you, and waits for your yes before it draws.',
      },
      {
        title: 'Watch the drawing and the checks',
        body: 'CADCraft draws it at 1:1 in your browser tab or on a cloud machine, and you get a render and a table of checks for the process.',
      },
      {
        title: 'Take the files',
        body: 'Download the PDF drawing and the DXF, or ask for an STL and a render from Blender.',
      },
    ],
    faq: [
      {
        question: 'Is there a free text to CAD tool?',
        answer: `Partly. New accounts get ${FREE_CREDITS} with no card, and CADCraft runs in your browser tab, so a drawing needs no cloud machine. ${AGENT_BLENDER} That covers an STL too. Each step spends credits; plans start at ${PLANS_FROM} a month.`,
      },
      {
        question: 'Can text to CAD make STEP files?',
        answer: `Not in ${brand}. CADCraft writes DXF, DWG, PDF, SVG, and PNG, and Blender writes meshes such as STL, GLB, and OBJ; neither writes STEP or IGES. For a machined part that needs a solid model, the dimensioned drawing is the brief a solid modeler works from.`,
      },
      {
        question: 'Can I open the file in my CAD program?',
        answer: 'DXF opens in most CAD and cutting programs. DWG saved by CADCraft has not yet been confirmed in AutoCAD, so send DXF.',
      },
      {
        question: 'How accurate is text to CAD?',
        answer: 'The geometry is drawn at real size in the units you chose, and every dimension is read back from it, so the drawing is as exact as the numbers you agreed. What is not verified is how the part behaves: strength, stiffness, and fit under real tolerances are an engineer’s check, and a first printed or cut part is the test.',
      },
      {
        question: 'Can I edit the drawing afterwards?',
        answer: `Yes. The DXF opens in any CAD program that reads DXF, and in ${brand} you can come back days later: the agent reopens the drawing, tells you where it stands, and changes what you ask, running the dimensions and checks again.`,
      },
      {
        question: 'Can it make a 3D model from text?',
        answer: 'A part with exact sizes is drawn first and made 3D in Blender. For an organic shape that needs no exact dimensions, a generated 3D model is quicker; the [AI 3D model generator](/ai-3d-model-generator/) page covers those.',
      },
    ],
    related: [
      'ai-cad',
      'ai-floor-plan-generator',
      'ai-architecture-generator',
      'ai-product-photography',
      'ai-3d-model-generator',
      'blender-online',
      'creative-ai',
    ],
    updated: '2026-12-26',
  },
  {
    slug: 'ai-architecture-generator',
    cluster: 'design',
    keyword: 'ai architecture generator',
    title: `AI Architecture Generator: Concepts to Renders | ${brand} AI`,
    description: `Generate three architecture concepts, agree the sizes, then get a drawn plan, a Blender massing, renders at your chosen hour, and a board, with ${brand}’s agent.`,
    eyebrow: 'AI architecture',
    h1: 'An AI architecture generator that goes past the first picture',
    lede: `${brand}’s AI architecture generator starts with three concept images of different ideas for your site, then carries the one you choose into real work: sizes agreed in numbers, a furnished plan drawn in CADCraft, a massing and a lit model in Blender, renders and an orbit clip, a presentation board, and, if you want one, a scene to walk through in Unreal Engine.`,
    start: {
      discipline: 'architecture',
      format: 'Building',
      placeholder: 'Describe the building, who it is for, and where it stands',
      examples: [
        'A one-story timber house of about 90 m² on a south-facing meadow, with two bedrooms and a covered terrace.',
        'A 4 × 6 m garden studio for painting, with north light and a flat green roof.',
        'Extend my 1930s brick house with a kitchen and dining room opening onto the garden. I have the floor plan as a PDF.',
        'A lakeside sauna pavilion in charred timber, seen at blue hour, with a dock and a cold plunge.',
      ],
    },
    apps: ['blender', 'cadcraft', 'unreal', 'photocraft'],
    sections: [
      {
        heading: 'Architecture concepts from a brief',
        paragraphs: [
          'A project starts on one card: whether you have a site, an existing building, a plan, or just an idea. Then the size: floor area, number of floors, and a flat or pitched roof. For a real place, a research agent looks up its climate, the sun’s path, and what is typically built there while you go on.',
          'Then three directions, each a different idea about the building rather than three colors of one house: its form, its main material, how it meets the ground, how light enters. All three are generated from the same eye-level view of the approach, so you compare designs, not camera angles, and each is kept in the project’s library under a tag later prompts can name. Each picture takes seconds and says what it cost, so the work billed by the minute starts only once you know what you want.',
          'The agent never puts a living architect’s name or someone else’s building in a prompt. It describes the qualities instead: board-marked concrete, deep window reveals, a long low roof.',
        ],
      },
      {
        heading: 'A generated picture is not yet a design',
        paragraphs: [
          'An image model does not keep to numbers. It can draw a span nobody could build, or a window that changes size between views. So the agent says once what a picture is: an idea with no dimensions. Before anything is drawn, it writes the program as a table, each room with its area and what it sits next to, the footprint and the floor-to-floor height, and asks whether these are the sizes to draw.',
          'A plan you bring, a brochure page, or a sketch is read into meters by measurement, never by eye: a scale bar or one dimensioned wall gives the scale, a grid in meters is laid over it, and every door and window is read by hand. The approved plan is then drawn in CADCraft, furnished and dimensioned; the [AI floor plan generator](/ai-floor-plan-generator/) page shows that drawing.',
        ],
      },
      {
        heading: 'From massing to architectural renders in Blender',
        paragraphs: [
          `The plan goes to ${withVersion('blender')} at true size. The agent builds the massing in clay first, with openings, slabs, roof, site, and simple trees, shown from eye height so you judge the form before any material exists. Then the light: the sun and sky for your place, date, and hour, shown as the same view at two times side by side. Then level cameras outside and in, then the palette of materials on the approved form.`,
          `Final frames render at full size only once you like the quick glimpses: an exterior on any tier, an interior on a GPU tier (${GPUS}), with the minutes said before each render starts. An orbit or a walk becomes a short clip. Each stage ends on a picture and one decision, and the agent says what it cost and what comes next.`,
        ],
      },
      {
        heading: 'Mood images that keep the building',
        paragraphs: [
          'Once a render exists, a generated picture can add what a render takes long to make: low light after rain, planting, people at a table. The render goes in as the first reference on an edit model, and the prompt names first what must not move: the camera, every door and window by its place and size, the number of floors, the materials. The agent then compares render and picture side by side and says where anything drifted. A picture whose design drifted is never shown as the design.',
          'The models, references, and prompting behind these pictures are on the [AI image generator](/ai-image-generator/) page.',
        ],
      },
      {
        heading: 'Boards, walkthroughs, and a build film',
        paragraphs: [`One project in [${brand}’s creative studio](/creative-ai/) carries the design to the forms people present it in:`],
        bullets: [
          'A presentation board in PhotoCraft: the views, the plan, the palette, and a few words.',
          'A scene to walk through in [Unreal Engine](/unreal-engine-online/), on a GPU machine. Moving the model across from Blender is the least-tried step of the chain, so the agent measures it in the editor before saying it arrived.',
          'A build film: the design assembling itself on your plan, its materials arriving, ending on the approved view, rendered frame by frame on a GPU tier.',
        ],
      },
      {
        heading: 'What an AI architecture generator cannot decide',
        paragraphs: [
          `${brand}’s agent is not the architect or engineer of record. Structure, fire, energy, accessibility, and planning rules are for a licensed professional to check and sign. Setbacks and height limits it looks up are leads with their source, marked to confirm with the local authority. There is no building information model, so quantities are measured from the drawing and nothing prices the construction. And it does not survey your site: levels, boundaries, and north come from you or your survey.`,
        ],
      },
    ],
    steps: [
      {
        title: 'Start from your site or an idea',
        body: 'Pick what you have on the opening card, set the size and the roof, and add a plot photo, a survey, or a plan.',
      },
      {
        title: 'Pick one of three directions',
        body: 'Three generated concepts from the same view; choose one, mix two, or say what to change.',
      },
      {
        title: 'Agree the sizes and the plan',
        body: 'Confirm the rooms and areas in numbers, then the furnished plan CADCraft draws from them.',
      },
      {
        title: 'Light, render, and present',
        body: 'Approve the massing, the hour, and the materials in Blender, then the final frames, an orbit, and the board.',
      },
    ],
    faq: [
      {
        question: 'Can AI design a house?',
        answer: `It can help you design one. In ${brand} the agent proposes directions, sizes, and layouts with reasons, draws the plan, and renders the result, while you make every decision. Structure, code, and planning approval stay with a licensed architect or engineer.`,
      },
      {
        question: 'Is there a free AI architecture generator?',
        answer: `Every ${brand} account starts with ${FREE_CREDITS}, no card needed. Concept images say what they cost, and CADCraft drafts in your browser tab at no cost. ${AGENT_BLENDER} ${FREE_MACHINE} The free credits cover the first steps rather than a whole project.`,
      },
      {
        question: 'Can it render my own drawings or model?',
        answer: 'Yes. A DXF or DWG opens in CADCraft and goes to Blender at true size; a 3D model in GLB, OBJ, FBX, or STL opens in Blender directly. A PDF or a photo of a plan is measured into meters first, from one dimension you confirm.',
      },
      {
        question: 'How long do architectural renders take?',
        answer: 'A concept image takes seconds. In Blender, every view is a quick glimpse first; full-size frames and clips take longer, depending on the scene, interior or exterior, and the tier. The agent states its estimate before each full render starts.',
      },
      {
        question: 'Can I walk through the design?',
        answer: 'Blender renders an orbit or a walk through the design as a short video. For a scene you move through yourself, the model can go on to Unreal Engine on a GPU machine; that hand-off is the newest part of the chain, so the agent checks the model’s size in the editor before calling it done.',
      },
    ],
    related: [
      'ai-interior-design',
      'ai-floor-plan-generator',
      'ai-cad',
      'text-to-cad',
      'blender-online',
      'unreal-engine-online',
      'ai-image-generator',
      'creative-ai',
    ],
    updated: '2026-12-25',
  },
  {
    slug: 'ai-interior-design',
    cluster: 'design',
    keyword: 'ai interior design',
    title: `AI Interior Design from a Photo of Your Room | ${brand} AI`,
    description: `Start from a photo of your room for three looks, then get a furnished plan to scale, a material palette, and 3D renders of the room, with ${brand}’s design agent.`,
    eyebrow: 'AI interior design',
    h1: 'AI interior design that starts from your own room',
    lede: `AI interior design in ${brand} starts from the room you have: a photo of it guides three generated looks, your measurements fix the layout, and the agent draws the furnished plan to scale in CADCraft, builds the room in Blender with the palette and light you choose, and lays out a board of views, plan, and materials in PhotoCraft.`,
    start: {
      discipline: 'architecture',
      format: 'Interior',
      placeholder: 'Describe the room and what you want it to become',
      examples: [
        'Redesign my 5.2 × 3.8 m living room with windows on the long wall: warm and low, lots of oak, a sofa for four, and space for a piano.',
        'A 28 m² studio apartment that sleeps two, works for one, and still has a table for four.',
        'Here’s a photo of my kitchen. Keep the layout, make the cabinets deep green and the counters a pale stone.',
        'A café fit-out for forty covers in a 9 × 12 m shop, with the counter along the back wall.',
      ],
    },
    apps: ['blender', 'cadcraft', 'photocraft'],
    sections: [
      {
        heading: 'AI interior design from a photo of your room',
        paragraphs: [
          'Add a photo and the agent looks at it with you: where the windows are, how the light falls, what you want kept. The photo becomes a reference for every picture after it, so the three looks show your room from the doorway, with the window wall where it really is, rather than a showroom somewhere else.',
          'To restyle the photo itself, the agent passes it as the first reference to an edit model and names in the prompt what must stay (the camera, the walls, each window and door by its place and size) before what should change: the floor, the wall color, the furniture, the lamps. It then shows the before and after side by side and says if anything drifted; the [AI image editor](/ai-image-editor/) page covers edits like this in general. Images run on Google’s Nano Banana 2, which takes up to 14 reference images, unless you choose another image model, so your own mood pictures can guide a look too.',
        ],
      },
      {
        heading: 'Room measurements come first',
        paragraphs: [
          'A photo gives the feel of a room but not its sizes, and a layout drawn in a room of the wrong size helps nobody. So the agent asks for the room on one card: length, width, ceiling height, which wall the windows are on, and what has to stay (the radiator under the window, the kitchen’s water point, the piano). A plan you already have is better still: a DXF or DWG opens as drawn, and a scan or PDF goes under a new drawing once one dimension on it is confirmed. A layout from photos alone is a sketch until the room is measured, and the drawing says so.',
        ],
      },
      {
        heading: 'Three looks and a material palette',
        paragraphs: [
          'The three looks differ in idea, fitted to what the room is for and who uses it, for example warm and low with oak, linen, and lamps at table height; bright and bare with white plaster and one strong color; dark and close with deep green walls, brass, and pools of light. You pick one, or say what to change. From it the agent proposes four to six materials and colors, each a library entry with its own close picture, which become the references for every later image and the materials of the model.',
          'Furniture in a generated picture is not a product you can buy. The agent describes pieces by size and material, and does not name a brand or promise that a piece exists.',
        ],
      },
      {
        heading: 'A furnished room layout, drawn to scale',
        paragraphs: [
          'Before any 3D, the agent writes the layout in numbers with the clearances that decide it: the passage behind a dining chair, a door’s swing, the distance from the sofa to the screen. Once you agree, CADCraft draws the room with furniture and fixtures at real sizes from a block library: beds sized for your region, wardrobes, sofas, dining sets, the kitchen run, the bathroom. It checks that every door sweeps free, that a bed has room beside it and a wardrobe in front of it, and that a kitchen aisle is wide enough, and reports the numbers. The plan prints as a PDF sheet and saves as DXF; the [AI floor plan generator](/ai-floor-plan-generator/) page covers the drawing in detail.',
        ],
      },
      {
        heading: '3D interior design and renders',
        paragraphs: [
          'The room is built in Blender from the approved plan: walls, openings, floor, and furniture rising to its own height. An interior is judged by its light, so the agent asks which hour the room matters most at and renders that hour first, then applies the palette and frames the view from the door and one or two more. Quick glimpses come first; final interior frames render on a GPU tier once you approve, with the minutes said before they start. To work in the 3D app yourself, open [Blender in the browser](/blender-online/).',
          `The board, made in PhotoCraft, puts the views, the plan, and the palette on one sheet to present or print. The same steps scale up to a whole home in the [AI architecture generator](/ai-architecture-generator/), and every app involved is part of [${brand}’s creative studio](/creative-ai/).`,
        ],
      },
    ],
    steps: [
      {
        title: 'Show the room',
        body: 'Add a photo, a plan, or just the measurements, and say what has to stay.',
      },
      {
        title: 'Choose a look',
        body: 'Pick one of three generated looks of your room, then confirm its palette of four to six materials.',
      },
      {
        title: 'Agree the layout',
        body: 'Approve the furniture plan in numbers, then the furnished drawing CADCraft makes to scale.',
      },
      {
        title: 'See it rendered',
        body: 'Blender builds the room, lights it at your hour, and renders the views; PhotoCraft lays out the board.',
      },
    ],
    faq: [
      {
        question: 'Can AI redesign my room from a photo?',
        answer: 'Yes. The photo is the first reference on an edit model, with the camera, walls, windows, and doors named as what stays, and you see the result beside the original. It is a picture of an idea: the layout you can build from comes from your measurements.',
      },
      {
        question: 'Is there a free AI interior design app?',
        answer: `${brand} starts every account with ${FREE_CREDITS}, no card needed. Each image says what it cost, and CADCraft drafts in your browser tab at no cost. ${AGENT_BLENDER} ${FREE_MACHINE} The balance in your sidebar shows what is left.`,
      },
      {
        question: 'Can it tell me where to buy the furniture?',
        answer: 'No. The agent describes each piece by its size and material, and the plan’s furniture schedule counts them, but it does not name brands or promise that a piece in a picture exists.',
      },
      {
        question: 'Can it plan a kitchen or a bathroom?',
        answer: 'Yes, as a layout: the kitchen run with sink, hob, fridge, and washer, or a bathroom with toilet, basin, shower, or bath, checked against common clearances such as the NKBA work aisle and the space in front of a toilet. Plumbing, wiring, and structure are for your builder and a licensed professional.',
      },
      {
        question: 'Do I have to measure the room?',
        answer: 'For the looks, no: a photo is enough. For a layout you can build from, yes, at least the length, width, ceiling height, and where the windows and doors are, because a photo carries no sizes.',
      },
    ],
    related: [
      'ai-floor-plan-generator',
      'ai-architecture-generator',
      'ai-cad',
      'ai-product-photography',
      'ai-image-editor',
      'blender-online',
      'ai-image-generator',
      'creative-ai',
    ],
    updated: '2026-12-25',
  },
  {
    slug: 'ai-floor-plan-generator',
    cluster: 'design',
    keyword: 'ai floor plan generator',
    title: `AI Floor Plan Generator: Drawn to Scale in CAD | ${brand} AI`,
    description: `Describe the rooms or upload a sketch, and ${brand}’s agent drafts a furnished floor plan to scale in CADCraft, dimensioned and checked, as PDF, DXF, or DWG.`,
    eyebrow: 'AI floor plans',
    h1: 'AI floor plan generator, drawn to scale in real CAD',
    lede: `${brand}’s AI floor plan generator drafts your plan in CADCraft at real size: walls, doors with their swings, windows, furniture and fixtures, room names with measured areas, dimension chains that close, a north arrow, and a scale bar, on a sheet at a standard scale. It is a design tool, not a permit drawing service: the agent checks the clearances a plan can show, and a licensed professional confirms code compliance.`,
    start: {
      discipline: 'architecture',
      format: 'Building',
      placeholder: 'List the rooms and the overall size, or describe the plan you have',
      examples: [
        'A two-bedroom flat of 10 × 8 m with an open kitchen and living room, one bathroom, and a storage cupboard, furnished, at 1:50 on A3.',
        'A one-story three-bedroom house of about 1,500 sq ft in feet and inches, with an en-suite and a mudroom off the garage.',
        'Here’s a photo of my hand sketch. The front wall is 9.2 m. Turn it into a dimensioned floor plan.',
        'Open the DXF of my ground floor and try two layouts for the kitchen and dining area.',
      ],
    },
    apps: ['cadcraft', 'blender'],
    sections: [
      {
        heading: 'How the AI floor plan generator works',
        paragraphs: [
          `You start with what you have, in a project of [${brand}’s creative studio](/creative-ai/): a list of rooms and a rough size, a sketch on paper, a brochure plan, or a DXF from your architect. The agent writes the program back as numbers, each room with its area and what it sits next to, plus the outer size and the wall thickness, and asks whether these are the sizes to draw. Nothing is drawn from sizes nobody agreed.`,
          'Then CADCraft opens on your Screen and the plan is drawn at 1:1 in millimeters, or in feet and inches if that is how you work, on named layers with line weights that read as a drawing: what is cut heaviest, what is seen beyond lighter, annotation thin. Doors, windows, furniture, and fixtures come from one block library and go in together, so a whole flat is furnished at once and you see where every bed, table, and door goes before anything is built in 3D.',
        ],
      },
      {
        heading: 'What a furnished floor plan shows',
        paragraphs: ['The plan is the drawing an architect would hand a builder to agree an arrangement:'],
        bullets: [
          'Walls cut solid, stopping at each opening.',
          'Doors with the leaf open at 90° and the swing drawn, plus double and sliding doors; windows with their glass and jambs.',
          'Furniture at real sizes for your region (a European double bed is 1400 × 2000 mm, a US queen 60 × 80 in), and fixtures: the kitchen run, sink, hob, fridge, washer, toilet, basin, shower, and bath.',
          'Each room’s name over its measured area, dimension chains along every front closing on the overall size, a north arrow, a scale bar, and a title.',
          'A sheet with a border and title block, and a furniture schedule counted from the drawing.',
        ],
      },
      {
        heading: 'Is an AI floor plan to scale?',
        paragraphs: [
          'Yes, in the strict sense: every wall is drawn at its real length in the drawing’s units, and scale belongs to the sheet, not the geometry. You choose the sheet and the scale from the standard lists (1:50 or 1:100 for a plan, a quarter or an eighth inch to the foot in US practice), and text and dimensions are sized for it. A 4.6 m room at 1:25 takes 184 mm of an A3 sheet with room for its dimensions; at 1:50 it would look lost.',
          'A plan is only as accurate as the measurements behind it. A picture has no scale, so a plan traced from a photo or a sketch stays a sketch until at least one dimension on it is confirmed, and each direction of a hand sketch takes its scale from a span of its own, since sketches are rarely drawn to one scale. A written dimension always outranks the pixels, and every size the agent assumed, such as a wall thickness, is marked until you confirm it.',
        ],
      },
      {
        heading: 'Turn a sketch, a PDF, or a DXF into a floor plan',
        paragraphs: ['Whatever you bring is opened or measured, never redrawn by eye, and your original stays as you gave it:'],
        bullets: [
          'DXF or DWG: opened with its layers, blocks, and dimensions, saved as a working copy, and read back to you (overall size, rooms and areas, what did not come through) before anything changes.',
          'SVG: opened as outlines, then brought to real size from one known dimension.',
          'PDF, scan, or photo of a sketch: measured into meters from a scale bar or a dimensioned wall, placed under a new drawing on a layer that does not print, and redrawn from the numbers.',
        ],
      },
      {
        heading: 'AI floor plans and building code: what this is not',
        paragraphs: [
          'The agent checks what a drawing can show, against published figures, and reports each as required, measured, and pass or fail: dimension chains that add up, room areas, door openings and turning space from the 2010 ADA Standards, corridor width, ceiling height, and stair rise and run from the International Residential Code, and kitchen aisles from NKBA guidelines. A failed check is yours to fix or accept.',
          'It does not stamp, submit, or certify drawings. Structure, fire, energy, and local zoning are outside what it checks, local rules it looks up are leads with their source, and it is not the architect or engineer of record. Use the plan to decide your layout, to brief an architect, or to talk to a builder; a licensed professional prepares or signs what goes to a permit office.',
        ],
      },
      {
        heading: 'From floor plan to 3D, and the files you get',
        paragraphs: [
          'The finished plan exports as a PDF sheet, DXF, SVG, and PNG, and as DWG from a cloud machine (the browser tab writes no DWG). When the plan is approved it can go to Blender: walls extrude to the ceiling height you give, furniture rises to its own heights, and openings close above and below at the sill and head you agree. The [AI architecture generator](/ai-architecture-generator/) page follows a whole building to its renders, [AI interior design](/ai-interior-design/) a single room, and [AI CAD](/ai-cad/) the drafting itself.',
        ],
      },
    ],
    steps: [
      {
        title: 'List the rooms, or upload a plan',
        body: 'Describe the rooms and the overall size, or add a sketch, a PDF, or a DXF of what exists.',
      },
      {
        title: 'Confirm the sizes and the sheet',
        body: 'Agree each room in numbers, the units, and the sheet and scale the plan is drawn for.',
      },
      {
        title: 'Review the furnished plan',
        body: 'Look at the plan as it prints, with each room’s area and the checks, and ask for changes.',
      },
      {
        title: 'Export it, or take it to 3D',
        body: 'Download the PDF and DXF, or send the plan to Blender for a model and renders.',
      },
    ],
    faq: [
      {
        question: 'Is there a free AI floor plan generator?',
        answer: `${brand} gives every new account ${FREE_CREDITS}, no card needed, and CADCraft drafts in your browser tab at no cost. The agent’s work is paid from credits, so the free credits are a start, and plans begin at ${PLANS_FROM} a month.`,
      },
      {
        question: 'Can I use an AI floor plan for a building permit?',
        answer: 'Not on its own. The plan is drawn to scale and checked for clearances, but it is not stamped or checked against your local code, structure, or energy rules. A licensed architect or engineer can work from it as a brief.',
      },
      {
        question: 'Can it turn a hand-drawn sketch into a floor plan?',
        answer: 'Yes, once at least one dimension on the sketch is confirmed. The agent measures the sketch into meters, puts it under a new drawing as a guide, and draws the plan from the numbers you agree, marking any size it had to assume.',
      },
      {
        question: 'What file formats do the floor plans come in?',
        answer: 'PDF sheets for printing and sharing, DXF for any CAD program, SVG and PNG for documents and the web, and DWG when the drawing is saved on a cloud machine. Blender adds STL, GLB, OBJ, FBX, or USD for a 3D model.',
      },
      {
        question: 'Can it make a 3D floor plan?',
        answer: 'Yes. The approved plan is imported into Blender at true size, walls and furniture rise to the heights you state, and the result renders as a top view, interior views, or an orbit.',
      },
      {
        question: 'Does it work in feet and inches?',
        answer: 'Yes. A US plan is drawn in inches and shown in feet and inches, with US sheet sizes and scales such as a quarter inch to the foot, and furniture inserted at US sizes.',
      },
    ],
    related: [
      'ai-interior-design',
      'ai-architecture-generator',
      'ai-cad',
      'text-to-cad',
      'blender-online',
      'ai-image-generator',
      'creative-ai',
    ],
    updated: '2026-12-09',
  },
  {
    slug: 'ai-product-photography',
    cluster: 'design',
    keyword: 'ai product photography',
    title: `AI Product Photography from Your Own Photo | ${brand} AI`,
    description: `Turn a photo of your product into studio shots and scenes with AI, keep the product exact, then retouch and finish each image in PhotoCraft with ${brand}’s agent.`,
    eyebrow: 'AI product photography',
    h1: 'AI product photography that keeps your product exact',
    lede: `AI product photography in ${brand} starts from a real photo of your product: the agent uses it as the reference for studio shots, new backgrounds, and lifestyle scenes, checks every result against the original for drift, and finishes the keepers in PhotoCraft with cut-outs, shadows, retouching, and exports for each place they run.`,
    start: {
      discipline: 'photography',
      format: 'Product shot',
      placeholder: 'Describe the product and the shots you need',
      examples: [
        'Here’s my ceramic mug. Make five shots: one on white, one on a linen tablecloth at breakfast, and three in a sunny kitchen.',
        'Put this serum bottle on wet black stone with soft side light and a few drops of water, square for a social post.',
        'Clean up my photo of a leather wallet: remove the dust, even out the white background, and add a soft shadow.',
        'A hero image of these running shoes mid-stride on a city street at dusk, keeping the colorway exactly.',
      ],
    },
    apps: ['photocraft', 'lightcraft'],
    sections: [
      {
        heading: 'Product photos from a reference image',
        paragraphs: [
          `Start a Photography project in [${brand}’s creative studio](/creative-ai/) with the Product shot format and add a photo of the product: on a plain background, evenly lit, with the whole object in frame, is best. The photo goes into the project’s library under a tag, and every generation names it as the first reference. Images run on Google’s Nano Banana 2, which takes up to 14 reference images, unless you choose another image model, so several angles of the product and a mood picture can guide one shot. More on the models is on the [AI image generator](/ai-image-generator/) page.`,
          'The prompt states what must not change before what should: the product’s shape and proportions, its colors, its label and every word on it, the cap, the stitching. Then the scene: a marble counter in morning light, a white sweep with a soft shadow, a hand holding it on a busy street. A picture where the product drifted, a lid that changed shape or a label that misspells your brand, is never shown as your product: the agent says what drifted and runs it again with that part named first.',
        ],
      },
      {
        heading: 'AI product backgrounds: white, studio, and lifestyle',
        paragraphs: ['The same product photo can become every kind of shot a store or a campaign needs:'],
        bullets: [
          'A clean white or colored background: the product cut out with a mask in PhotoCraft, or with a background-removal model, the edge softened and cleaned of the old color, and judged on the destination color at full size.',
          'Studio scenes: a sweep, a plinth, or a set of surfaces in the light you describe.',
          'Lifestyle scenes: the product in use, in a kitchen, on a desk, in a hand, with the light direction matched so it sits in the scene.',
          'A composite with your own photograph: a generated scene and your real shot combined on layers, with the light, perspective, and color matched first.',
        ],
      },
      {
        heading: 'Product photo retouching in PhotoCraft',
        paragraphs: [
          `PhotoCraft is ${brand}’s layered image editor, and the agent works in it without destroying anything: adjustment layers, masks, smart objects, and named groups, so every step can be changed later. It removes dust and scratches with healing and clone tools, clears larger distractions with a content-aware fill, rebuilds a shadow under a cut-out, brightens the edge that defines the product’s shape, and sets type for an ad. Glass, smoke, and fine fibers are where a cut-out mask is weakest, and the agent says what is not clean.`,
          'The layered master is saved first, then a flat copy for each destination, sized for it: PNG, JPEG, TIFF, WebP, PDF, or a PSD for another designer. The [AI photo editor](/ai-photo-editor/) page covers PhotoCraft’s editing in full.',
        ],
      },
      {
        heading: 'Color you can trust: developing real product photos',
        paragraphs: [
          'If you shoot the product yourself, LightCraft develops the photos before anything is generated, from raw files or JPEGs: white balance taken from a gray card or the white sweep, so the product’s color is the product’s color; a white background kept white without clipping the product’s own highlights; verticals straightened; dust spotted out; and one neutral look saved as a preset for the whole set. LightCraft runs in your browser tab at no cost.',
          'Check generated color against the real product wherever color matters: a model can shift a brand color slightly, and the original photo is the only evidence of what arrives in the box. Read every word on a generated label before an image is published.',
        ],
      },
      {
        heading: 'Product renders and video',
        paragraphs: [
          'A product that exists as a 3D model, or one designed from a drawing in CADCraft, can be shot in Blender instead: three views and a turntable on a studio backdrop, with nothing invented. That is a project of its own: a 3D object, or a Product in Architecture when it starts from a drawing. A finished still can also become a short clip on Kling 4.5, guided by up to 9 reference pictures; see [image to video](/image-to-video/).',
        ],
      },
    ],
    steps: [
      {
        title: 'Add a photo of the product',
        body: 'Upload one or more clean photos, ideally on a plain background with the whole product in frame.',
      },
      {
        title: 'Describe the shots',
        body: 'Say where each image runs and what it should show: white background, studio, lifestyle, or an ad with type.',
      },
      {
        title: 'Compare and choose',
        body: 'Each result is shown beside the original with any drift named; keep the ones that are right, rerun the rest.',
      },
      {
        title: 'Retouch and export',
        body: 'PhotoCraft finishes the keepers and saves a flat copy at the size and format each destination needs.',
      },
    ],
    faq: [
      {
        question: 'Can AI make product photos from one picture?',
        answer: 'Yes, from one clean photo, though more angles help. The model sees only what the photo shows, so the back of a box it never saw is invented: add a photo of each side that will appear in a shot.',
      },
      {
        question: 'Is AI product photography free?',
        answer: `Every ${brand} account starts with ${FREE_CREDITS}, no card needed. Each image’s cost shows with its result; LightCraft runs in your tab at no cost, and PhotoCraft runs on a cloud machine, which is charged by the minute and needs a plan or added credits.`,
      },
      {
        question: 'Will the AI change my product or its label?',
        answer: 'It can try to, which is why the prompt names what must stay and the agent compares every result with your photo. Where a shape, a color, or a word drifted, it says so and runs the shot again; a drifted picture is never presented as your product.',
      },
      {
        question: 'Can it remove the background from my product photo?',
        answer: 'Yes. PhotoCraft finds the subject, makes a mask, softens and cleans its edge, and you judge it on the new background at full size. Clear glass, smoke, and fine fibers are the hard cases, and the agent says where the edge is not clean.',
      },
      {
        question: 'What sizes and formats do I get?',
        answer: 'A layered master you can come back to, and a flat copy for each destination at its size: PNG, JPEG, TIFF, WebP, or PDF, and PSD for a designer who wants the layers. Marketplaces set their own image rules, so check them before you upload.',
      },
    ],
    related: [
      'ai-logo-generator',
      'ai-fashion-design',
      'ai-interior-design',
      'ai-photo-editor',
      'ai-image-generator',
      'ai-image-editor',
      'image-to-video',
      'ai-commercial-maker',
    ],
    updated: '2026-12-25',
  },
  {
    slug: 'ai-logo-generator',
    cluster: 'design',
    keyword: 'ai logo generator',
    title: `AI Logo Generator: Vector Logos That Scale | ${brand} AI`,
    description: `${brand}’s agent designs your logo in VectorCraft: directions in black, a refined mark, color and type, and SVG, PDF, and PNG files that stay sharp at any size.`,
    eyebrow: 'AI logo design',
    h1: 'An AI logo generator that draws real vectors',
    lede: `${brand}’s AI logo generator designs a logo with you in VectorCraft, a vector design app: the agent takes a short brief, draws three directions in black, refines the one you choose with real geometry and type, builds the color, lockup, one-color, and reversed versions around it, and delivers SVG, PDF, and PNG files that stay sharp at any size.`,
    start: {
      discipline: 'design',
      format: 'Logo',
      placeholder: 'Give the name, what it is for, and where the logo will appear first',
      examples: [
        'A logo for Morrow, a small bakery that opens at 6 a.m., warm and plain, that has to work as a stamp on a paper bag and as an app icon.',
        'A monogram for my design studio, Ada & Ivo, in one color, for embroidery on aprons.',
        'A symbol and wordmark for a cycling club called Tailwind, with a reversed version for dark jerseys.',
        'Redraw our old logo as clean vectors and give me SVG, PDF, and a favicon.',
      ],
    },
    apps: ['vectorcraft', 'photocraft'],
    sections: [
      {
        heading: 'Why a logo should be vector, not a generated picture',
        paragraphs: [
          `An image model paints pixels. Its logo can look right at one size and fall apart as a favicon, its letters may be invented, and nobody can cut it in vinyl or embroider it without redrawing it. So in ${brand} a generated image is only reference, for a mood board or a sketch, and never the logo. The mark itself is built from shapes, Pathfinder operations, pen paths, and type set and outlined in VectorCraft, so every edge is a curve that scales without loss. The result is a true vector file, the thing people look for in an AI SVG or AI vector generator. Mood pictures come from the [AI image generator](/ai-image-generator/), and VectorCraft is one of the apps of [${brand}’s creative studio](/creative-ai/).`,
        ],
      },
      {
        heading: 'The logo brief, one question at a time',
        paragraphs: [
          'A logo answers a brief, so the agent asks first, one question at a time, and skips what you already said: what the mark is for (a new company, a rebrand, a product, an event); the name exactly as written and what it means; what the organization does and for whom; three words it should feel like and three it must never feel like; the competitors and what their marks look like; where it will live first, from an app icon to a shop sign or embroidery; anything fixed about color and type; and what you need at the end. The smallest and roughest uses set the constraints.',
        ],
      },
      {
        heading: 'From three directions to one mark',
        paragraphs: [
          'The agent draws three directions on separate artboards, each in solid black and each a different idea: a pictorial mark, a letterform, a wordmark. A mark that needs color or a gradient to be understood is not finished, so color comes later. Before you see them, the agent tests each at a glance and at favicon size, and redraws what fails.',
          'You pick one, and it is refined: one family of corner radii and angles, optical overshoots so round shapes look as large as flat ones, type tracked by eye, pair by pair. Then the small test again, copies 32 and 16 points wide viewed at actual size, where counters that close up and lines thinner than a pixel get opened, thickened, or removed.',
        ],
      },
      {
        heading: 'A logo system: color, type, and versions',
        paragraphs: ['Around the approved mark, the agent builds what it needs to be used everywhere:'],
        bullets: [
          'A palette as roles: a primary, one or two supports, a dark and a light neutral, each with hex and CMYK values, and text contrast checked at 4.5 to 1.',
          'Type for the wordmark from the open font families in the app, or a font you hold a license for.',
          'Lockups of the mark and the name, side by side and stacked, with clear space defined by a unit taken from the mark.',
          'One-color and reversed versions, where shape alone separates the parts, for stamps, engraving, single-ink print, and dark grounds.',
          'An icon for apps and social avatars, and a repeat pattern from a piece of the mark for packaging or tissue paper.',
        ],
      },
      {
        heading: 'Logo files: SVG, PDF, PNG, and a favicon',
        paragraphs: [
          'Delivery comes from one master file whose artboards are named for what they hold, so the file names explain themselves: an SVG per artboard for the web and apps, one PDF of every artboard for printers and sign makers, transparent PNGs 2000, 800, and 400 pixels wide, and icon PNGs from 1024 down to 16 pixels. On a cloud machine the agent also makes a favicon file holding the 16 and 32 pixel sizes, and a CMYK copy exported as PDF/X-4 for press. Type is outlined in the delivered files, so nobody needs your fonts.',
          `VectorCraft runs in your browser tab at no cost while you work on the mark together; a cloud machine is for delivery that needs folders and for work while you are away. A mockup of the logo on a photo goes to PhotoCraft as a smart object; see the [AI photo editor](/ai-photo-editor/). The mark can also become a pattern for a fabric or a lining on the [AI fashion design](/ai-fashion-design/) page.`,
        ],
      },
      {
        heading: 'What an AI logo maker cannot check for you',
        paragraphs: [
          'The agent never traces or imitates an existing logo, and says so if a direction comes close to a known mark. It cannot run a trademark search: a lawyer does that before launch. Colors on screen are sRGB and there is no Pantone matching; spot colors can be named with CMYK or Lab values, and a printed proof, not the screen, decides how they come out on press.',
        ],
      },
    ],
    steps: [
      {
        title: 'Answer the brief',
        body: 'Give the name, what it is for, the feel, the competitors, and where the logo will appear first.',
      },
      {
        title: 'Choose a direction in black',
        body: 'Three different ideas, each tested at favicon size, side by side; pick one or ask for changes.',
      },
      {
        title: 'Refine, then add color and type',
        body: 'The chosen mark is drawn cleanly, then given its palette, wordmark, lockups, and one-color and reversed versions.',
      },
      {
        title: 'Take the files',
        body: 'SVG, PDF, and PNG files for each version, icon sizes, a favicon, and a press-ready CMYK copy.',
      },
    ],
    faq: [
      {
        question: 'Is there a free AI logo generator?',
        answer: `${brand} gives every new account ${FREE_CREDITS}, no card needed, and VectorCraft runs in your browser tab at no cost. The agent’s work, any images for a mood board, and any cloud machine are paid from credits, with plans from ${PLANS_FROM} a month after that.`,
      },
      {
        question: 'Can I get my logo as an SVG?',
        answer: 'Yes. Every version of the mark is its own artboard and its own SVG, with type outlined, alongside one PDF of all of them and PNGs at the sizes each use needs.',
      },
      {
        question: 'Can I trademark a logo made with AI?',
        answer: 'That is a question for a trademark lawyer in your country. The agent draws original vector shapes under your direction and never traces an existing mark, but it cannot run a trademark search, so have the mark searched before you launch.',
      },
      {
        question: 'Can it redraw my existing logo as a vector?',
        answer: 'Yes. VectorCraft opens SVG, PDF, AI, and EPS files, and a PNG or JPEG can be placed as a guide while the mark is rebuilt as clean vector shapes. You then get the same set of files as for a new logo.',
      },
      {
        question: 'How long does an AI logo take?',
        answer: 'Drawing is the quick part: the commands that build a whole mark run in under a minute. The time goes to the brief, the directions, and your decisions, at whatever pace you set, and the work keeps between visits.',
      },
    ],
    related: [
      'ai-fashion-design',
      'ai-product-photography',
      'ai-image-generator',
      'ai-art-generator',
      'ai-photo-editor',
      'ai-image-editor',
      'creative-ai',
    ],
    updated: '2026-12-09',
  },
  {
    slug: 'ai-fashion-design',
    cluster: 'design',
    keyword: 'ai fashion design',
    title: `AI Fashion Design: Collections, Prints, and Flats | ${brand} AI`,
    description: `Design a collection, a textile print, or an accessory with ${brand}’s agent: looks generated from your references, seamless vector repeats, flats, and a lookbook.`,
    eyebrow: 'AI fashion design',
    h1: 'AI fashion design for collections, textiles, and accessories',
    lede: `AI fashion design in ${brand} covers the three things a Fashion project makes: collections, textiles, and accessories. Looks are generated from your references and kept consistent across a lookbook, prints are built as seamless vector repeats in VectorCraft, and flats are drawn as clean vector line art, with the pages exported as one PDF.`,
    start: {
      discipline: 'fashion',
      format: 'Collection',
      placeholder: 'Describe the collection, the print, or the piece',
      examples: [
        'A 12-look resort collection in washed linen and raffia, sun-faded terracotta and sea blue, for a customer who travels light.',
        'A half-drop repeat of small lemons and leaves for a cotton summer dress, at two scales, with the tile size in millimeters.',
        'Front and back flats for a cropped utility jacket with four patch pockets and a two-way zip.',
        'A lookbook of eight looks on the same model, on a windy Atlantic beach in late afternoon.',
      ],
    },
    apps: ['vectorcraft', 'lightcraft'],
    sections: [
      {
        heading: 'AI clothing design: a collection from references',
        paragraphs: [
          'A collection starts with what it is about: the season, the customer, the fabrics, the silhouettes, and the pictures that set its mood. Those references go into the project’s library under tags, and every look is generated with them, on Google’s Nano Banana 2 with up to 14 reference images, or the image model you choose, so color, fabric, and attitude carry from one look to the next. The agent proposes directions that differ in idea, you choose, and it develops the chosen one into looks. The models are covered on the [AI image generator](/ai-image-generator/) page.',
          'Generated garments are pictures of an idea. A model does not know how a seam is built or how a fabric drapes, so a look can show construction no pattern cutter could make. Treat the images as a design sketch and a mood, and settle construction with a pattern cutter and a sample.',
        ],
      },
      {
        heading: 'AI lookbooks with a consistent model',
        paragraphs: [
          'A lookbook needs the same person in every frame. A character design agent makes a reference sheet of your model first, full figure on a plain gray ground in even light, and every later image names it, so the face and build hold across the story while the clothes change. Use a real person’s photo as a reference only with their permission.',
          `The pages can be laid out on VectorCraft artboards, one artboard a page, with the looks placed beside type and the collection’s palette, and exported as one PDF without leaving [${brand}’s creative studio](/creative-ai/). If you shoot the samples for real, a Photography project develops the pictures in LightCraft, which keeps fabric color true and checks saturated garments for clipped color.`,
        ],
      },
      {
        heading: 'Textile and print design: seamless repeats in VectorCraft',
        paragraphs: [
          'A print is drawn as vectors, so it scales to any yardage without blurring. The agent draws the motif, makes it a pattern tile, and chooses the repeat for it: a straight grid, a half-drop or brick repeat that hides rows and columns, or a hex repeat for round motifs. It fills a large swatch and looks at a 3 × 3 field from a distance, where any seam, stripe, or gap shows, and fixes what crosses an edge so it enters again on the other side at the same height.',
          'For production it exports the tile itself, an artboard exactly one repeat in size, with a filled swatch for preview, and states the tile’s size in millimeters and the repeat type, at two scales: a small, even texture for a lining reads differently from a large, sparse one for a hero piece. Colors are designed on screen in sRGB; a CMYK copy is made for print, and a printed strike-off, not the screen, decides how they come out.',
        ],
      },
      {
        heading: 'Fashion flats and accessories',
        paragraphs: [
          `Flats, the front and back line drawings a factory works from, are drawn in VectorCraft with shapes and pen paths at consistent line weights, and exported as SVG or PDF. They are drawings, not patterns: ${brand} does not cut garment pattern pieces, grade sizes, add seam allowances, or build a tech pack, so those stay with your pattern cutter and manufacturer.`,
          'Accessories start the same way, as directions you choose between. Hard parts, a buckle, a clasp, a frame, can be designed as a product and drawn to size for cutting or printing; see [text to CAD](/text-to-cad/). A logo or monogram for labels and hardware comes from the [AI logo generator](/ai-logo-generator/).',
        ],
      },
      {
        heading: 'Is AI fashion design free? What it costs',
        paragraphs: [
          `Every ${brand} account starts with ${FREE_CREDITS}, no card needed. Each generated image’s cost shows with its result. VectorCraft runs in your browser tab at no cost while you work together, and a cloud machine, charged by the minute, is only needed for delivery that wants folders or for work while you are away. After the free credits, plans start at ${PLANS_FROM} a month.`,
        ],
      },
    ],
    steps: [
      {
        title: 'Choose collection, textile, or accessory',
        body: 'Start a Fashion project with the format that fits, and describe the season, the customer, or the motif.',
      },
      {
        title: 'Bring references',
        body: 'Add mood pictures, fabric swatches, sketches, or a logo; each becomes a tagged reference in the library.',
      },
      {
        title: 'Pick a direction',
        body: 'Choose between generated directions that differ in idea, then refine the one you chose.',
      },
      {
        title: 'Take the deliverables',
        body: 'Looks and a lookbook PDF, pattern tiles with their size and repeat, and flats as SVG or PDF.',
      },
    ],
    faq: [
      {
        question: 'Can AI design clothes?',
        answer: 'It can sketch them fast: looks generated from your references, flats drawn as vectors, and prints made as seamless repeats. It does not make garment patterns or check construction, so a pattern cutter and a sample turn a look into a garment.',
      },
      {
        question: 'Is there a free AI fashion design app?',
        answer: `${brand} starts every account with ${FREE_CREDITS}, no card needed, and VectorCraft runs in your browser at no cost. Generated images and the agent’s work are paid from credits after that.`,
      },
      {
        question: 'Can I make a seamless pattern for fabric printing?',
        answer: 'Yes. The repeat is built as a vector tile in VectorCraft, checked for seams on a 3 × 3 field, and delivered as the tile and a swatch with its size in millimeters and its repeat type. Ask your printer which file they want, and judge the colors on a printed strike-off.',
      },
      {
        question: 'Can AI make technical flats or a tech pack?',
        answer: 'Flats, yes: front and back line drawings in VectorCraft, exported as SVG or PDF. A tech pack, with measurements, grading, and construction specs, is not something it builds; your manufacturer or a technical designer adds that.',
      },
      {
        question: 'Can I start from my own sketches?',
        answer: 'Yes. A photo of a sketch can guide generated looks as a reference, and a PNG or JPEG of a sketch can be placed in VectorCraft as a guide while the flat or motif is redrawn as clean vectors.',
      },
    ],
    related: [
      'ai-logo-generator',
      'ai-product-photography',
      'ai-image-generator',
      'ai-art-generator',
      'ai-photo-editor',
      'ai-image-editor',
      'creative-ai',
    ],
    updated: '2026-12-25',
  },
];
