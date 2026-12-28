<!--
  This Source Code Form is subject to the terms of the Mozilla Public
  License, v. 2.0. If a copy of the MPL was not distributed with this
  file, You can obtain one at https://mozilla.org/MPL/2.0/.
-->

# Writing a scene

The calls a scene makes (meshes, camera, materials, light, shadows, the passes, particles, and what
a sound is doing) are in the kit's own guide on the workspace, which matches the kit a new scene
copies. Read it there before writing, and again for any call you are unsure of:

```sh
cat /opt/moody-blood/kit/GUIDE.md
```

For Three.js with Blood, read `/opt/moody-blood/three/GUIDE.md` instead.

## A scene's folder

```text
scenes/NAME/
  scene/scene.blood    what is in the picture: the part you write
  scene.json           {title, background, sound: {media?: name}, poster_at: seconds}
  kit/                 the scene's copy of the kit; leave it as it is
  dist/index.html      what build writes: the page to publish
```

## A sound from the library

1. Give the sound a short name in `scene.json`: `"sound": {"media": "track"}`.
2. Build, then publish with the library entry under that name:

```text
artifact(title, path="scenes/NAME/dist/index.html", name="NAME",
         media=[{"name": "track", "tag": "@the-entry", "kind": "audio"}])
```

The page finds it at `moody-media://track` and plays it when the visitor presses play. A page that
names a file `media` does not give is refused.
