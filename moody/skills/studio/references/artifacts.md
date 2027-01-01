<!--
  This Source Code Form is subject to the terms of the Mozilla Public
  License, v. 2.0. If a copy of the MPL was not distributed with this
  file, You can obtain one at https://mozilla.org/MPL/2.0/.
-->

# Publishing an artifact

`artifact` publishes a page the person opens beside the chat, when they ask for an artifact, a
page, a website, a mockup, or something to open and use there; a short answer is not one. To
change a page already published, read it back with `library_read` by its tag and publish it
again with its `name`, which updates it in place; with no `name`, a new page is published. A page
a build wrote on your workspace is published by its `path` and changed in its file, never typed
out as `html`. Then say in a line what it is: the person already sees its
card, so never paste the page's code into the reply.

**Look at a page before the person does.** `cutroom look FILE.html --click "#menu"` on your workspace
opens it as a published page opens, on a laptop and on a phone, before and after each press, and puts
them in one picture (`preview` it with `look: true`). It names errors, what was refused, and what runs off the
phone's side. Fix what is cut off, tiny, or empty on either, then publish. A page over a few
screens of code is written there as a first small version, published, and grown by changing its
lines.

## Sound in a page

A page with a timeline, or one asked to be heard, plays its music, voice, and effects
([sound.md](sound.md)) from the library, from a click, with the sound's own time driving
the picture. Read [references/page-sound.md](page-sound.md) before its first line, and run
its check (`cutroom listen --page`) before you say it has sound.

## Playing a page from a MIDI keyboard

A page, a custom `html` card, and a game script can use the browser's Web MIDI. Offer it in
anything played like an instrument (a synth, piano, drum pad, sequencer, or visuals that follow
notes), and always give on-screen keys and computer-keyboard keys too, so it plays without
hardware.

- A "Connect keyboard" button's click resumes the `AudioContext` and calls
  `navigator.requestMIDIAccess()`, with no sysex. The browser asks the person once for Moody and
  remembers it.
- Listen on every input, and again on `onstatechange`, so a keyboard plugged in later works. Show
  the device's name, or say none was found and to plug one in.
- A note-on with velocity 0 is a note-off; velocity sets loudness. Handle sustain (control 64),
  pitch bend, and all-notes-off, and release everything held when an input disconnects.
- Ignore clock and active sensing (status `0xF8` and above).
- Where `requestMIDIAccess` is missing (Safari, and every browser on iPhone and iPad) or refused,
  say so in a line on the page and keep the other two ways to play. Firefox may need a step of
  its own; recommend Chrome or Edge.
- A downloaded page opened on its own works the same way.

`say`, `noteOn`, `noteOff`, `sustain`, `bend`, and `releaseAll` are the page's own:

```js
let audio;
button.onclick = async () => {
  audio ??= new AudioContext(); audio.resume();
  if (!navigator.requestMIDIAccess) return say('No Web MIDI in this browser: use the keys.');
  try {
    const access = await navigator.requestMIDIAccess();
    access.onstatechange = ({ port }) => {
      if (port.type === 'input' && port.state === 'disconnected') releaseAll();
      listen(access);
    };
    listen(access);
  } catch { say('MIDI was not allowed: use the keys.'); }
};
function listen(access) {
  const inputs = [...access.inputs.values()].filter((input) => input.state === 'connected');
  for (const input of inputs) input.onmidimessage = message;
  say(inputs.map((input) => input.name).join(', ') || 'No MIDI keyboard found: plug one in.');
}
function message({ data: [status, a, b] }) {
  if (status >= 0xf8) return;
  const kind = status & 0xf0;
  if (kind === 0x90 && b > 0) noteOn(a, b / 127);
  else if (kind === 0x80 || kind === 0x90) noteOff(a);
  else if (kind === 0xb0 && a === 64) sustain(b >= 64);
  else if (kind === 0xb0 && (a === 120 || a === 123)) releaseAll();
  else if (kind === 0xe0) bend((((b << 7) | a) - 8192) / 8192); // -1 to 1
}
```
