# Motion examples

One short vertical video for each of the seven ready-made motion styles, made with the Cut Room's
`cutroom motion` command (`moody/skills/motion`), which also draws in styles made for a project. The rendered videos are in `moody/web/public/media/motion/`, at 720x1280
for the web, each with a poster (`NAME-poster.webp`); this folder keeps what each was made from:

- `script.txt`: what the voice says.
- `voice.wav`: the voice.
- `timing.json`: when each word is said, heard from the voice by the speech model (`cutroom motion time`).
- `scene.json`: the scene the style draws.

To render one again at full size (1080x1920), copy its folder into a Cut Room project's `motion/` folder
and run `cutroom motion render motion/NAME`.

| Folder | Style | Topic | Length |
| --- | --- | --- | --- |
| `words-half-of-you` | Bold Words (`words`) | How much of your body is bacteria | 15.3 s |
| `map-around-the-world` | Map Story (`map`) | The first voyage around the world, 1519 to 1522 | 17.0 s |
| `board-mary-celeste` | Evidence Board (`board`) | The *Mary Celeste*, found adrift in 1872 | 17.1 s |
| `sketch-blue-sky` | Whiteboard Sketch (`sketch`) | Why the sky is blue | 17.4 s |
| `chart-deadliest-animal` | Chart Story (`chart`) | The animal that kills the most people | 15.4 s |
| `theater-cat-mayor` | Paper Theater (`theater`) | Stubbs, the cat mayor of Talkeetna | 16.7 s |
| `shadow-hachiko` | Shadow Play (`shadow`) | Hachikō, the dog who waited | 18.8 s |

## What the pictures and the voices are made of

Every picture is drawn by the motion styles from the scene: no footage, photographs, or stock images.
The typefaces are the ones the styles install (Archivo Black, Bebas Neue, Caveat, Caveat Brush, Courier
Prime, and IM Fell English, all under the SIL Open Font License), the sketch icons are Lucide's (ISC
License), and the map is drawn from Natural Earth (public domain). Stubbs and Hachikō are drawn as the
styles' own stock cat and dog, not as likenesses. The voices are synthetic speech from Google's Gemini
text-to-speech, prebuilt voice Charon, with a delivery note per script.

## Facts and their sources

- **`words-half-of-you`**: about 38 trillion bacteria in a reference adult, against about 30 trillion
  human cells, a ratio near 1:1
  ([Sender, Fuchs, and Milo, 2016](https://pubmed.ncbi.nlm.nih.gov/27541692/)).
- **`map-around-the-world`**: five ships left Spain in September 1519; one, the *Victoria*, came home in
  September 1522, the first to sail around the world
  ([History.com](https://www.history.com/this-day-in-history/september-6/magellans-expedition-circumnavigates-globe)).
- **`board-mary-celeste`**: found adrift in the Atlantic in December 1872 with her cargo almost
  untouched, about six months of food and water aboard, the lifeboat missing, and none of the ten people
  aboard ([Britannica](https://www.britannica.com/topic/Mary-Celeste),
  [Royal Museums Greenwich](https://www.rmg.co.uk/stories/maritime-history/mystery-mary-celeste)).
- **`sketch-blue-sky`**: air scatters short (blue) wavelengths far more than long (red) ones; at sunset
  the light crosses more air, so the blue is scattered away and the red is left (Rayleigh scattering).
- **`chart-deadliest-animal`**: unprovoked shark bites killed 12 people worldwide in 2025
  ([Florida Museum, International Shark Attack File](https://www.floridamuseum.ufl.edu/shark-attacks/yearly-worldwide-summary/));
  snakebites kill an estimated 81,000 to 138,000 people a year
  ([WHO](https://www.who.int/news-room/fact-sheets/detail/snakebite-envenoming)); malaria killed about
  610,000 people in 2024 ([WHO World Malaria Report 2025](https://www.who.int/teams/global-malaria-programme/reports/world-malaria-report-2025)).
- **`theater-cat-mayor`**: Stubbs was the honorary mayor of Talkeetna, Alaska, for about twenty years,
  from 1997 until his death in 2017, and kept to Nagley's General Store; the town's distaste for the
  candidates is the story as it is told, which the script says
  ([Alaska Public Media](https://alaskapublic.org/news/2017-07-24/mayor-stubbs-the-cat-passes-away-at-20),
  [Wikipedia](https://en.wikipedia.org/wiki/Stubbs_(cat))).
- **`shadow-hachiko`**: Hachikō met his owner, Professor Ueno, at Shibuya Station from 1924; Ueno died in
  1925, and Hachikō came back to the station every day until his own death in 1935
  ([nippon.com](https://www.nippon.com/en/japan-glances/jg00137/hachiko-the-faithful-dog.html),
  [Wikipedia](https://en.wikipedia.org/wiki/Hachik%C5%8D)).
