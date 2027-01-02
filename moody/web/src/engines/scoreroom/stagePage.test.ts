/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * Checks of the documents the stage writes (`stagePage.ts`), which run under Node with no page
 * (`npm test -- scoreroom/stagePage`). A failure throws.
 * @module
 */
import { besideNamed, cameraMessage, namedBeside, packedPage, stageDocument, withKit, withWords, wordsOfPage } from './stagePage';

/**
 * Fails unless a condition holds.
 *
 * @param condition The condition.
 * @param message What failed.
 * @throws Error Where the condition does not hold.
 */
function check(condition: boolean, message: string): void {
  if (!condition) {
    throw new Error(message);
  }
}

check(withKit('<head><script src="./lib/soundmap.js"></script></head><script src=soundmap.js></script><p>', 'KIT') === '<head><script>KIT</script></head><p>', 'the kit takes the place of the page’s own loading of it, once');
check(withKit('<!doctype html><html><head><title>a</title></head>', 'KIT').startsWith('<!doctype html><html><head><script>KIT</script><title>'), 'a page that loads no kit is given it first in its head');
check(withKit('<p>a</p>', 'KIT') === '<script>KIT</script><p>a</p>', 'a fragment is given it ahead');
check(withKit('', 'a="</script><!--"') === '<script>a="<\\/script><\\!--"</script>', 'nothing in the kit ends its script');
check(withKit('<script src="soundmap.js"></script>', '$& $1') === '<script>$& $1</script>', 'the kit is written as it is');

const document = stageDocument('<img src="moody-media://picture">', { picture: 'data:image/png;base64,AA' }, { kit: 'KIT', maps: 'MAPS', camera: 'CAMERA', outside: 'OUTSIDE' });
check(document.includes('src="data:image/png;base64,AA"') && document.indexOf('CAMERA') < document.indexOf('KIT'), 'the page has its picture, and the camera hears it from its start');

const packed = packedPage('<head></head><img src="moody-media://a"><img src="moody-media://b">', { a: 'data:,' }, { kit: 'KIT', maps: 'MAPS', camera: 'CAMERA', outside: 'OUTSIDE' }, { track: { title: '</script><script>alert(1)' }, bindings: { glow: null }, values: { glow: 1 }, sound: 'UklGRg==' });
check(packed.includes('src="data:,"') && packed.includes('moody-media://b'), 'a page taken away has the files it was given');
check(!packed.includes('</script><script>alert') && packed.indexOf('soundmap-control') < packed.indexOf('KIT'), 'its track is ahead of the kit, and nothing in it is markup');
check(packed.indexOf('UklGRg==') < packed.indexOf('KIT') && packed.indexOf('KIT') < packed.indexOf('OUTSIDE') && !packed.includes('CAMERA'), 'its sound is in it, and what runs it goes behind the kit');

const looks = stageDocument('<script src="soundmap.js"></script><script src="soundmap-maps.js"></script>', {}, { kit: 'KIT', maps: 'MAPS $&', camera: 'CAMERA', outside: 'OUTSIDE' });
const often = stageDocument(`<head>${'<script src="soundmap-maps.js"></script>'.repeat(30_000)}</head><p>end</p>`, {}, { kit: 'KIT', maps: 'MAPS', camera: 'CAMERA', outside: 'OUTSIDE' });
check(often.split('<script>MAPS</script>').length === 2 && !often.includes('soundmap-maps.js') && often.includes('</head><p>end</p>'), 'however often a page loads the looks, they are in it once');
check(looks.indexOf('KIT') < looks.indexOf('<script>MAPS $&</script>') && !packed.includes('MAPS'), 'a page that loads the looks has them behind the kit, and no other has');

const titled = '<h1 id="words" class="a" data-stage-words="Title">Salt &amp; sea</h1><p id="other">Hi</p>';
check(JSON.stringify(wordsOfPage(titled)) === '[{"id":"words","label":"Title","text":"Salt & sea"}]', 'the words a page lets be set are found, and no others');
check(withWords(titled, { words: '<b>$& &', other: 'No' }) === titled.replace('Salt &amp; sea', () => '&lt;b&gt;$&amp; &amp;'), 'they are set as text, whatever is in them');

const apart = '<p data-stage-words="Line" class="b" id="line">Two</p><p id="held" data-stage-words="No">one <b>two</b></p><p data-id="x" data-stage-words="None">x</p>';
check(JSON.stringify(wordsOfPage(apart)) === '[{"id":"line","label":"Line","text":"Two"}]', 'whatever the order they are written in, and only where the element holds text alone');

// A page is anyone's text, and is read while the music plays.
const pages: [string, string][] = [
  ['words that never end', '<a id="a" data-stage-words="'],
  ['tags that never end', '<a id="a" '],
  ['scripts that never end', '<script src='],
  ['scripts with no end', '<script src="soundmap.js">'],
  ['scripts of nothing', '<script '],
  ['heads that never end', '<head '],
  ['spaces', '<script src="soundmap.js">          '],
  ['words', '<a id="a" data-stage-words="b">c</a>'],
  ['names beside', '="a'],
  ['quotes', '="'],
  ['one long name', 'a.pn'],
  ['references', 'moody-media://a'],
];
for (const [what, one] of pages) {
  for (const text of [one.repeat(Math.ceil(2_000_000 / one.length)), `<p ${one.repeat(Math.ceil(2_000_000 / one.length))}`, `="${one.repeat(Math.ceil(2_000_000 / one.length))}`]) {
    const from = performance.now();
    wordsOfPage(text);
    withWords(text, { a: 'x' });
    namedBeside(text);
    besideNamed(text, {});
    stageDocument(text, {}, { kit: 'KIT', maps: 'MAPS', camera: 'CAMERA', outside: 'OUTSIDE' });
    packedPage(text, {}, { kit: 'KIT', maps: 'MAPS', camera: 'CAMERA', outside: 'OUTSIDE' }, { track: {}, bindings: {}, values: {}, sound: null });
    const took = performance.now() - from;
    check(took < 3000, `two megabytes of ${what} are read in a moment: ${Math.round(took)} ms`);
  }
}

const named = '<img src="dot.png"><img src="my folder/dot.png"><i style="background:url(dot.png)"><img src="https://x.test/dot.png"><img src="a/dot.png">';
check(namedBeside(named).join() === 'dot.png', 'a file beside the page is found by its name, and no address of another host or folder');
check(besideNamed(named, { 'dot.png': 'beside-0' }).split('moody-media://beside-0').length === 3, 'it is named the way the stage gives files');

check(cameraMessage({ moodyStage: 'shot', id: 1, png: 'https://x.test/a.png', width: 1, height: 1 }) === null, 'a picture is a picture and no address');
check(cameraMessage({ moodyStage: 'error', error: 'e'.repeat(9000) })?.moodyStage === 'error' && JSON.stringify(cameraMessage({ moodyStage: 'error', error: 'e'.repeat(9000) })).length < 400, 'an error is cut to a length');
check(cameraMessage('shot') === null && cameraMessage({ moodyStage: 'other' }) === null, 'anything else is nothing');
