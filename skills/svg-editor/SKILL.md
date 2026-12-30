---
name: svg-editor
description: Make, edit and export vector graphics with the SVG editor at svg.s3tech.vn. Use it to turn an SVG you wrote into PNG, JPEG, WebP, PDF, ICO, a favicon/web icon set, an iOS AppIcon set or Android mipmaps; to add QR codes, charts or line icons; to bend text and shapes, repeat or mirror them, blend two shapes, add arrowheads, check text contrast (WCAG) or recolour a drawing; or to hand a person a link that opens the drawing in the editor so they can keep editing it. Runs locally (headless Chrome) or in a browser tab; nothing is uploaded.
---

# SVG editor (svg.s3tech.vn)

A full vector editor in one web page. Three ways to use it, from simplest:

| You want to | Do this |
|---|---|
| Give a person a drawing they can open and edit | `python3 scripts/svglink.py encode drawing.svg` → a link (the drawing is inside the link, after `#`) |
| Export files (PNG, PDF, icon sets...), or use the editor's features from the command line | `python3 scripts/svgtool.py drawing.svg -e png:1024 -e pdf -o out/` |
| Work in a browser tab you already control (Claude in Chrome, Playwright...) | open https://svg.s3tech.vn/ and call `window.svgtool` (see [reference/api.md](reference/api.md)) |

Both scripts use only the Python standard library. `svgtool.py` needs Chrome, Chromium, Edge or Brave (or set `SVGTOOL_CHROME`).

## Workflow

1. **Write the SVG yourself** (you are good at it): a `viewBox`, inline attributes, no external files. Paths, rect, circle, ellipse, line, polyline, polygon, text, image (data URLs), groups, linear and radial gradients, opacity, blend modes, transforms, `<use>` all import as editable layers.
2. **Use the editor for what is hard to write by hand**: QR codes, charts, icons, warps, radial or grid repeats, blends, arrowheads, text around a circle, contrast checks, and every export format. Do it with `--js` (code run against `svgtool`, see below).
3. **Check the result by looking at it**: export a PNG and view the image. To target layers, use `svgtool.find({type, name, text, fill})` (searches the whole tree) or `--info` (an outline). An imported SVG with several elements arrives as **one group** named after the file, so its layers are children of that group.
4. **Hand over**: the files from `-o`, and/or a link so the person can open and tweak it: `svglink.py encode file.svg` (an SVG) or `return await svgtool.shareLink()` in `--js` (the edited project, with its live effects; returns `{url, length, warnings}`: read the warnings).

When the person should both keep editing the text and see it exactly, give both: an editable link (text stays text) and one with outlines.

**Links do not carry fonts.** A text in an uploaded font (`--font`) shows in a fallback font on the person's machine, and a warp on it stays straight, unless they upload the same font. When the look must survive, turn text into outlines first (`await svgtool.textToPaths(id)`; a warp on it is kept), at the cost of a longer link and no more text editing.

## svgtool.py

```
python3 scripts/svgtool.py INPUT [-e FORMAT[:OPT]]... [-o DIR] [--js FILE_OR_CODE] [--font FILE]... [--info] [--scope S] [--no-bg]
```

- INPUT: `.svg`, an editor project `.json`, `-` (stdin), or `blank:WIDTHxHEIGHT`.
- Exports: `link` (writes `<name>-link.txt`: a link that opens the edited project in the editor; its warnings go to stdout as `link.warnings`), `svg[:precision]` (optimised), `png[:W | :W1,W2,... | :2x]`, `jpeg[:W]`, `webp[:W]`, `pdf` (vector, one page per artboard), `ico[:16,32,48]`, `pack` (favicons + apple-touch + android + manifest + head.html, ZIP), `ios` (AppIcon.appiconset with Contents.json, ZIP), `android` (mipmap-*, adaptive icon, Play Store 512, ZIP), `jsx` (React component), `css`, `uri` (data URI), `json` (editor project).
- `--scope`: `board` (default: the page), `fit` (tight around the content), `square` (square around the content: good for app icons), `all` (every artboard), `board:<id>`, `selection`.
- `--js`: JavaScript run as the body of `async function (svgtool) { ... }` after the input opens and before exporting; its `return` value is printed (JSON, at most 20 000 characters).
- `--font FILE`: a .ttf/.otf/.woff/.ttc. Needed for text that must be warped, turned into outlines, or kept as vectors in PDF. Without it text renders with system fonts, stays straight under warps, and goes into PDF as a 300 dpi image. Use the font's family name in `font-family`.
- Output: files in `-o`, then one JSON object on stdout: `{"files": [{"path", "bytes"}], "result", "info", "fonts", "errors"}`. Exit code 1 when `errors` is not empty.
- `--name NAME`: the document name, which names the files and the link (default: the input file name).
- `--background COLOUR`: background of ios / android / pack icon sets.
- `--link-base URL`: the address `shareLink()` links point at (default the live site; the page itself is served from 127.0.0.1).
- `--page`: another copy of the editor (URL or local `index.html`); default the live site. If you see "window.svgtool not found", that copy predates the API.
- Errors from `--js` name the line (counted in your code, plus 2).

### Examples

App icons from one SVG (iOS icons are opaque squares with no alpha channel, the system rounds the corners; Android's adaptive icon puts the drawing on a background colour). Design the icon to fill a square, and give the background:
```
python3 scripts/svgtool.py logo.svg --scope square --background "#5a3522" -e ios -e android -e pack -o icons/
```
Without `--background` the page background is used, or white. Small sizes (20–40 px) lose fine text: check `icon-40.png`, and make a simpler variant (symbol only) if it does not read.

A poster with a QR code and a curved title (Vietnamese text is fine):
```js
// poster.js  →  python3 scripts/svgtool.py blank:1080x1350 --font Inter-Bold.ttf --js poster.js -e png -e pdf -o out/
const ids = svgtool.addSVG(`<svg xmlns="http://www.w3.org/2000/svg">
  <text x="0" y="0" font-family="Inter" font-weight="700" font-size="120" fill="#0f172a">KHAI TRƯƠNG</text></svg>`, { x: 140, y: 160 });
await svgtool.warp('arc', { bend: 0.35 }, svgtool.find({ type: 'text', text: 'khai truong' }).map(n => n.id));
svgtool.qr('https://example.com/menu', { size: 360, style: 'rounded', at: { x: 360, y: 760 } });
return svgtool.layers({ depth: 1 });
```

A pattern: one petal repeated around a centre:
```js
const [petal] = svgtool.addSVG('<svg xmlns="http://www.w3.org/2000/svg"><path d="M0 0 C 30 -60, 70 -60, 100 0 C 70 60, 30 60, 0 0z" fill="#e11d48"/></svg>', { x: 500, y: 380 });
return svgtool.repeat('radial', { n: 12, cx: 500, cy: 400, span: 360, turn: true }, petal);
```

## Rules of thumb

- Coordinates are SVG user units (px); y grows downward. The page is `info().width × info().height`, origin top-left.
- Every effect stays editable (repeat, blend, warp, marks, QR, charts are live objects), so a person can adjust it after opening your link. Export flattens them correctly.
- Answers are bounded: `layers()` is capped (`limit`, default 300) and summarises nodes; ask `node(id)` for one node's full data. Never return a whole document or image from `--js`; write files with `-e` instead.
- Placement: don't compute offsets by hand. `svgtool.align(id, {x: 'center', y: 'center'})` centres on the page; `{to: otherId}` centres on another node (a title on its banner); `svgtool.box(id)` gives `{x0, y0, x1, y1, cx, cy}` to check. Before exporting, check that what should share a centre does (e.g. every ring's `box().cx/cy` against the page centre).
- Motion: `svgtool.timeline({duration: 2})`, then `keyframe(id, 'x', 0, 0)` / `keyframe(id, 'x', 2, 300, 'inout')`, `motionPath`, `morph`, `animate(id, 'spin')`; check with `stateAt(id, t)`; export `svg` (CSS/SMIL, plays in browsers and `<img>`), `gif`, `mp4` or `lottie` (`svgtool.py … -e mp4:1080@30 -e gif:480 -e lottie`).
- Light and depth: `update(id, {fx: {glow: {on: true, blur: 30, c: '#ffb468', a: 1.5}}})` for a glowing sun or neon, `{fx: {blur: {on: true, blur: 4}}}` for mist, soft rays and water reflections; `blend: 'screen'` for light on light. Beautiful scenes come from layered gradients: lighter, warmer and hazier with distance.
- Live shapes: `svgtool.shape('star' | 'polygon' | 'circle' | 'rect' | 'spiral', {...}, {fill, stroke, strokeWidth})` makes shapes that stay editable (`update(id, {shape: {...}})`).
- Ring text: `svgtool.textOnCircle('top', textId, {cx, cy, r})` and `('bottom', ...)` with the same circle put two texts on one ring.
- Curved titles: `warp('arc' | 'arch' | 'arcUpper', {bend})` bends the text in place (best over a round badge). For `arc`, positive `bend` arcs upward (a rainbow), negative downward; the text's middle line spans `bend × 180°` (0.5 = a quarter circle, 1 = a half). To follow a circle of radius R (at the text's middle line), use `bend = textWidth / (π × R)`, and centre the text horizontally over the circle.
- Print: PDF pages are `px × 0.75` pt (96 px = 1 inch), RGB. For a print size, set the page in px = mm ÷ 25.4 × 96; for bleed, make the page larger and extend the background. No CMYK: tell the person if their printer needs it. `textOnCircle()` instead runs the text around its own new circle, sized from the text's width.
- `contrast()` checks text only, not icons or strokes.
- Commands from the menus are available by title through `svgtool.run(title)` (Vietnamese, accents optional; `svgtool.commands()` lists them). Titles ending in `…` open a dialog meant for a person: prefer the API functions.
- A link longer than ~8000 characters may be cut by chat apps (embedded raster images make links long); send the `.json` project file instead.
- Nothing leaves the machine: `svgtool.py` serves the page from 127.0.0.1 with a throwaway browser profile, and links carry the drawing in the fragment, which browsers never send to a server.

More: [reference/api.md](reference/api.md) (every `svgtool` function, with parameters), [reference/document.md](reference/document.md) (the project JSON, for `getDocument`/`setDocument` and `.json` files).
