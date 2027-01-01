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
- model(id, src*, azimuth=35, elevation=15, finish~="original", color~, spin~=false): A 3D model the person orbits and zooms. With an id, the view they leave it at is an answer. Answer: {azimuth, elevation, zoom}: the view in degrees and a zoom factor.
Input:
- field(id*, label, placeholder, value="", lines=1, required=false): Words the person types: a note, a name, a line of dialogue. Answer: a string.
- color(id*, label, value="#808080", suggest): A color the person picks, from suggestions or any. Answer: a #rrggbb color.
- pick(id*, label, options*, many=false, columns=3, value, required=true): One of several options shown as tiles: pictures, pixel icons, sounds that play, or words; with many, any of them. Answer: the option's value, or a list of them with many.
- upload(id*, label, accept="any", record=false, section, required=false): A file the person drops or picks from their device, or with record a sound they record right there. It goes into the project's library, and the card shows it once it is in. Answer: {tag, name, kind}: the library entry the file became, or null while there is none.
- style_picker(id*, styles*, scene="place", own=true, required=true): How a video drawn in code will look, as large cards, each playing its example: yours first, under For you, more behind their tabs, and, with own, a style of the person's own, a picture or a line. For an explainer or another video drawn in code whose look is still open; a filmed or animated one takes a look_picker. It shows one of two sets, by the ids you give, never both: the library's drawn styles from video_styles, whose tabs are the explainers and the whole library; or the art styles (mf-hyperreal, mf-3d, and the rest), whose tabs are Realistic, Animated, Painted, and Handmade. Answer: {id, name}: the library's style picked; or {own: true, line}: a style of their own, in their words, with any picture they add attached to the same message.
- look_picker(id*, scene="place", for, styles, lights, colors, own=true, required=true): The look of something cinematic as large pictures under the tabs Style, Lighting, and Color, one pick on each. Yours are picked already, so the person only presses the button or changes what they like. For a video made from scratch that should look filmed or cinematic, and whenever the person talks about light, color, or cinematography: show only the lists the talk is about, as a tab is left out with its list. The first id of each list is your recommendation. The rest of each library is behind Show more. Give the card a submit label, such as Use this look. Answer: {style: {id, name}, light: {id, name}, color: {id, name}, own: {line}}, each only where there is one: light.id and color.id are look frame ids; own is a style in their words, in place of style, with any picture they add attached to the same message.
List items:
- tile {value*, label, image, icon, audio, note}: One choice of a pick, drawn as a tile. A bare string or number is short for {value}. A tile shows one of `image` (a picture of the card's media), `icon` (a pixel icon: rows of 0 and 1, a square of 8 to 16 cells; such tiles are squares, two or three to a row), and `audio` (a sound of the card's media, which the tile plays with its waveform, so two or three are compared by ear), or its words alone.
- picture {src*, caption}: One picture of a gallery. A bare string is short for {src}.
- marker {name*, at*}: One moment of a track worth jumping to, such as a drop: its name, and its time in seconds, inside the track's `length`.
- stem {name*, src*}: One part of a track by itself, such as its piano. Every stem starts where the mix does, silence included, since they all play at once from one clock.
- track_file {src*, label}: One more file of a track to take away. A bare string is short for {src}. It is named by what it is (another WAV or MP3 is Mix, a .mid Notes, a .scraft Project, a .zip All files) unless `label` says otherwise.
- swatch {color*, label}: One color of a palette. A bare color is short for {color}.
`adjust` is {name: number | "$id"} over: brightness -100..100, contrast -100..100, saturation -100..100, hue -180..180, warmth -100..100, tint -100..100, fade 0..100, sepia 0..100, blur 0..40, grain 0..100, vignette 0..100.
finishes: original, clay, metal, gloss, wire.
blends: normal, multiply, screen, overlay, soft-light, lighten, darken.
