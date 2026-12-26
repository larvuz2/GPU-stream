<!--
  This Source Code Form is subject to the terms of the Mozilla Public
  License, v. 2.0. If a copy of the MPL was not distributed with this
  file, You can obtain one at https://mozilla.org/MPL/2.0/.
-->

# The components of a card

A card is one component: {"type": name, ...properties}, with others in `children`. An input has an `id`, and the card's answer is {id: value}. Marks: * required, ~ also takes "$id" to follow that input live, = the default. A text shows an input's value as {id}. Every component also takes `when`: Show the component only while this holds: {id: value}, {id: [any of these]}, or {id: {not|gt|lt|has: value}}; every entry must hold.
Layout:
- stack(label, children*): Children one under another; with a label, a titled group.
- row(children*): Children side by side, sharing the width; they stack on a phone.
- grid(columns=2, children*): Children in equal columns.
- tabs(id, children*): One tab of children in view at a time. With an id, the open tab is an answer. Answer: the open tab's value.
- tab(label*, value, children*): One tab of tabs.
Content:
- text(text*, tone="body"): A line or a paragraph; {id} shows an input's value live.
- image(src*, caption, adjust): A picture, with adjustments that can follow inputs live.
- video(src*, caption, adjust, loop=false): A video that plays in place, with the same adjustments.
- audio(src*, label): A sound with its waveform and a player.
- track(title*, src*, facts, length, markers, stems, files): A piece of music you made, to hear, listen into, and take away: the mix with its waveform and any markers, its stems to mute, solo, and set the volume of, all in time, and a download of every file the card carries (`src`, the stems, and `files`).
- gallery(items*, columns=3): Pictures in a grid, each opening larger.
- compare(before*, after*, adjust): Two pictures under one divider the person drags: before on the left, after on the right. Adjustments apply to the after side.
- swatches(label, colors*): A palette of colors.
- table(id, columns*, rows*, pick="one", value): Rows under column headings. With an id, the person picks rows, and the answer is each picked row's first cell. Answer: the picked row's first cell, or a list of them with pick: many.
- chart(kind="bar", label, data*, unit, highlight~): Values as ranked bars, a line or an area over an ordered axis, or the shares of one whole.
- model(id, src*, azimuth=35, elevation=15, finish~="original", color~, spin~=false): A 3D model the person orbits and zooms. With an id, the view they leave it at is an answer. Answer: {azimuth, elevation, zoom}: the view in degrees and a zoom factor.
- layers(id, layers*): Pictures composited as layers. With an id, the person picks a layer from a dropdown and sets its visibility and opacity. Answer: {selected, layers: {name: {visible, opacity}}}.
Input:
- slider(id*, label, min=0, max=100, step=1, value, unit): A number the person drags. Answer: a number.
- number(id*, label, min, max, step=1, value=0, unit): A number the person types. Answer: a number.
- select(id*, label, options*, value): One of many options, in a dropdown. Answer: the option's value.
- segmented(id*, label, options*, value): One of two to five options, all in view. Answer: the option's value.
- toggle(id*, label*, value=false): On or off. Answer: true or false.
- checkboxes(id*, label, options*, value, required=false): Any of several options. Answer: a list of option values.
- field(id*, label, placeholder, value="", lines=1, required=false): Words the person types: a note, a name, a line of dialogue. Answer: a string.
- color(id*, label, value="#808080", suggest): A color the person picks, from suggestions or any. Answer: a #rrggbb color.
- pick(id*, label, options*, many=false, columns=3, value, required=true): One of several options shown as tiles: pictures, pixel icons, sounds that play, or words; with many, any of them. Answer: the option's value, or a list of them with many.
- reorder(id*, label, options*): Items the person puts in order by dragging or with the arrow buttons. Answer: the options' values in the person's order.
- upload(id*, label, accept="any", record=false, section, required=false): A file the person drops or picks from their device, or with record a sound they record right there. It goes into the project's library, and the card shows it once it is in. Answer: {tag, name, kind}: the library entry the file became, or null while there is none.
- style_picker(id*, styles*, scene="place", own=true, required=true): How a video drawn in code will look, as large cards, each playing its example: yours first, under For you, more behind their tabs, and, with own, a style of the person's own, a picture or a line. For an explainer or another video drawn in code whose look is still open; a filmed or animated one takes a look_picker. It shows one of two sets, by the ids you give, never both: the library's drawn styles from video_styles, whose tabs are the explainers and the whole library; or the art styles (mf-hyperreal, mf-3d, and the rest), whose tabs are Realistic, Animated, Painted, and Handmade. Answer: {id, name}: the library's style picked; or {own: true, line}: a style of their own, in their words, with any picture they add attached to the same message.
- look_picker(id*, scene="place", for, styles, lights, colors, own=true, required=true): The look of something cinematic as large pictures under the tabs Style, Lighting, and Color, one pick on each. Yours are picked already, so the person only presses the button or changes what they like. For a video made from scratch that should look filmed or cinematic, and whenever the person talks about light, color, or cinematography: show only the lists the talk is about, as a tab is left out with its list. The first id of each list is your recommendation. The rest of each library is behind Show more. Give the card a submit label, such as Use this look. Answer: {style: {id, name}, light: {id, name}, color: {id, name}, own: {line}}, each only where there is one: light.id and color.id are look frame ids; own is a style in their words, in place of style, with any picture they add attached to the same message.
- showcase(id, library, tabs, required=true): Pictures and clips as large cards, the clips playing by themselves, one shape to a row (vertical, horizontal, ultra-wide), under tabs: for options judged by eye. Give exactly one of `library` (Moody's own examples: a card for every kind of light, or every camera move, with more of each behind its tab) and `tabs` (your own files). With an id the person picks one; without, it only shows. Answer: {id, name}: the picked item's value and its title; from a library, id is the kind's, such as backlit, or backlit/cf-614 where they picked one example of it (a style id).
List items:
- option {value*, label, image, note}: One choice. A bare string or number is short for {value}.
- tile {value*, label, image, icon, audio, note}: One choice of a pick, drawn as a tile. A bare string or number is short for {value}. A tile shows one of `image` (a picture of the card's media), `icon` (a pixel icon: rows of 0 and 1, a square of 8 to 16 cells; such tiles are squares, two or three to a row), and `audio` (a sound of the card's media, which the tile plays with its waveform, so two or three are compared by ear), or its words alone.
- picture {src*, caption}: One picture of a gallery. A bare string is short for {src}.
- showcase_tab {label*, items*}: One tab of a showcase, whose label heads its cards. A showcase with one tab shows no row of tabs.
- showcase_item {value*, title*, line, media*, shape}: One card of a showcase: a picture or a clip of the card's media, its title over it, and a few words under the title in `line`. `value` is what the answer carries, different for every item of the card. `shape` is vertical, horizontal, or ultrawide; give it where you know it, else it is read from the file.
- point {label*, value*}: One value of a chart.
- layer {name*, src*, visible=true, opacity=100, blend="normal"}: One layer of a composite, the first at the bottom.
- marker {name*, at*}: One moment of a track worth jumping to, such as a drop: its name, and its time in seconds, inside the track's `length`.
- stem {name*, src*}: One part of a track by itself, such as its piano. Every stem starts where the mix does, silence included, since they all play at once from one clock.
- track_file {src*, label}: One more file of a track to take away. A bare string is short for {src}. It is named by what it is (another WAV or MP3 is Mix, a .mid Notes, a .scraft Project, a .zip All files) unless `label` says otherwise.
- swatch {color*, label}: One color of a palette. A bare color is short for {color}.
`adjust` is {name: number | "$id"} over: brightness -100..100, contrast -100..100, saturation -100..100, hue -180..180, warmth -100..100, tint -100..100, fade 0..100, sepia 0..100, blur 0..40, grain 0..100, vignette 0..100.
finishes: original, clay, metal, gloss, wire.
blends: normal, multiply, screen, overlay, soft-light, lighten, darken.
