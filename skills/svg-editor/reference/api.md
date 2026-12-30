# window.svgtool (API version 1)

Available on https://svg.s3tech.vn/ once the page has loaded (`window.svgtool.version === 1`), and as the `svgtool`
argument of `--js` code in `scripts/svgtool.py`. Functions marked *async* return a Promise: `await` them.
`sel` arguments take an id, a layer name, or an array of them; when omitted, the current selection is used.
Every change is one undo step.

## Documents

| Function | Returns / does |
|---|---|
| `open(svgString, {name})` | Opens an SVG as a new document (new tab, or the current tab if it is empty). Returns `info()`. |
| `open(docObjectOrJSON, {name})` | Opens an editor project (see document.md). |
| `open(null, {width, height, name, background})` | A blank page. Same as `newDocument(width, height, {name, background})`. |
| `info()` | `{name, width, height, background, boards: [{id, name, x, y, width, height, main}], topLevel, selection, tool, tabs, canUndo, canRedo}` |
| `layers({depth = 3, limit = 300})` | Outline, top layer first: `{layers: [{id, type, name, box: [x, y, w, h], fill, stroke, text, children, repeat, blend, warp, qr, marks, mask, bool, hidden, locked}], shown, truncated}`. Boxes are in page coordinates. Past `depth`, `children` is a number (how many), not an array. |
| `find({type, name, text, fill, limit = 100})` | Searches the whole tree (names and text: contained, accents optional; fill: exact `#rrggbb`). Returns summaries like `layers()`. |
| `node(sel)` | One node's full data (a copy), or `null`. |
| `getDocument()` / `setDocument(doc)` | The whole project as an object (a copy) / replace it. Prefer `layers()` and `node()` for reading: a document can be large. |
| `undo()` / `redo()` | Returns `info()`. |

## Editing

| Function | Returns / does |
|---|---|
| `addSVG(svgString, {x, y})` | Imports an SVG fragment into the current document; top-left at x, y (page units). Several elements arrive as one group (its id is returned); use `find()` for the layers inside. Returns the new top-level ids. |
| `select(sel)` / `selectAll()` | Sets the selection; returns the selected ids. |
| `update(sel, props)` | Sets node properties, e.g. `{fill: '#ff0000', stroke: '#000', sw: 3, op: 0.5, name: 'Logo', hidden: true}`. Colour strings become solid paints; other values are set as given (see document.md). |
| `remove(sel)` | Deletes; returns how many. |
| `box(sel)` | Where the nodes are on the page: `{x0, y0, x1, y1, width, height, cx, cy}` (their union box, copies of repeats included). Use it to check placement instead of reading matrices. |
| `align(sel, {x, y, to, each})` | Moves the nodes so their box lines up. `x`: left, center, right; `y`: top, center, bottom (either or both). `to`: 'page' (default), 'selection', a node id (e.g. centre a title on its banner), a box `{x0, y0, x1, y1}` / `{x, y, width, height}`, or a point `{x, y}`. They move together as one block unless `each: true`. Returns the new box. |
| `commands()` | Every menu command and tool: `[{title, where, key, enabled, dialog, on}]` (titles are Vietnamese). |
| `run(title)` | Runs a command by exact title, or the best match ignoring accents (e.g. `run('nhom')` groups the selection, `run('ghep thanh mot path')`). Throws if nothing matches or the command is disabled. Commands with `dialog: true` open a dialog for a person. |
| `setTool(name)` | `select, direct, pen, pencil, rect, ellipse, star, line, spiral, lasso, text, builder, knife, eraser, scissors, width, board, pick, hand, zoom` (for a person watching; agents edit through the API). |

Useful `run()` titles: `Nhóm` (group), `Bỏ nhóm`, `Ghép thành một path (lỗ chồng thành khoét)`, `Tách các phần rời`, `Đổi viền thành hình` (outline stroke), `Làm mượt, bớt điểm` (simplify), `Đưa lên trên cùng`, `Đưa xuống dưới cùng`, `Lật ngang`, `Lật dọc`, `Nhân bản`, `Áp biến đổi vào toạ độ điểm`, `Hợp (gộp làm một)` (union), `Trừ (hình trên trừ khỏi hình dưới)`, `Giao (giữ phần chung)`, `Loại trừ (bỏ phần chung)`, the same with `(giữ hình gốc)` to keep the originals editable, `Khoét lỗ: đục hình trên cùng ra khỏi phần còn lại` (cut out), `Cắt theo hình trên cùng` (clip).

## Live shapes

| Function | Notes |
|---|---|
| `shape(kind, params, style)` | Editable like shapes drawn with the tools. `rect {x, y, width, height, rx}`, `circle` / `ellipse {cx, cy, r \| rx, ry}`, `polygon {cx, cy, r, n}`, `star {cx, cy, r \| rx, ry, n, inner (0–1)}`, `spiral {cx, cy, r, turns, startAngle (deg), decay: 'arch' \| 'log'}`. Style: `{fill, stroke, strokeWidth, name}` (colour strings or paints; spirals default to a stroke). Returns `{id, shape}`. Change it later with `update(id, {shape: {r: 80}})`. |

## Generators (placed centred on the page, or with `at: {x, y}` as the top-left)

| Function | Notes |
|---|---|
| `qr(text, {size = 300, ecc = 'M', style = 'square', color = '#000000', background = '#ffffff', quiet = true, at})` | Byte mode, UTF-8 (Vietnamese fine). `ecc`: L, M, Q, H (raised automatically when it still fits). `style`: square, rounded, dots. `background: null` = transparent. Returns `{id, version, modules, ecc}`. Vector, decodes with standard readers. |
| `chart(table, {type = 'column', width = 640, height = 400, colors, values = true, at})` | `table`: tab- or comma-separated text, first row = series names, first column = labels (or the parsed form). `type`: column, bar, line, area, pie, donut. Returns `{id}`; the chart is plain shapes and text. |
| `icons(query, limit = 40)` | Search 133 line icons (Vietnamese with or without accents, or English): `[{id, words}]`. |
| `icon(idOrQuery, {size = 96, strokeWidth = 2, color, at})` | Places one icon as a stroked path. Returns `{id, icon}`. |

## Live effects (stay editable; export flattens them)

| Function | Notes |
|---|---|
| `repeat(kind, params, sel)` | `radial {n, cx, cy, span (degrees), turn (rotate copies)}`, `grid {cols, rows, gx, gy (gaps), brick}`, `mirror {axis: 'v' \| 'h' \| 'both', ax, ay}`. `cx, cy, ax, ay` are page coordinates. `gx, gy` are the gaps between copies, not the pitch: a 14-column grid of 36-wide cells with `gx: 36` is 14·36 + 13·36 wide; centre it with `align` rather than by arithmetic. The selection becomes a group whose copies follow the original. Returns `{id, repeat}`. |
| `blend(steps, sel)` | Exactly two paths: intermediate shapes morphing shape and colour. Returns `{id, steps}`. |
| *async* `warp(kind, {bend, h, v, dir}, sel)` | `kind`: arc, arcLower, arcUpper, arch, bulge, flag, wave, rise, fisheye, inflate, squeeze, twist, mesh. `bend` −1…1 (0.5 default), `h`/`v` −1…1 perspective-like distortion, `dir` 'h' or 'v'. Text bends only if its font has a file (`addFont`); otherwise the result has `warning` and `texts`. Returns `{warped: [{id, warp}], warning?, texts?}`. A repeat, blend or boolean group is wrapped in a new group that carries the warp (every copy bends): use the returned id from then on. |
| `marks(start, end, {scale = 1}, sel)` | Arrowheads and end marks on paths: '' (none), tri, barb, arrow, circle, square, diamond, bar. Their size follows the stroke width (× scale). |
| `textOnCircle(side = 'top', sel, circle)` | The selected text runs around a circle, reading upright on the top or bottom, like a seal. `circle = {cx, cy, r}` (page units; r = the radius of the text's middle line, so a top and a bottom text on the same circle share one ring). Without it: a circle selected with the text (an ellipse/circle shape) is used, else a new one centred where the text is, sized from its width. |

## Motion (one timeline for the drawing)

Every moving thing shares one clock: `timeline({duration, loop, fps})`. Keyframes, presets, paths and morphs are all evaluated on it, so the canvas, the animated SVG, GIF, MP4 and Lottie show the same motion.

| Function | What it does |
|---|---|
| `timeline({duration, loop, fps, poster})` | Sets and returns `{duration, loop, fps, poster, longestKey}`. `loop`: 'loop' (default), 'once', 'alternate' (forward then back). Default 3 s at 30 fps. `poster` (s, default 0): the moment still exports show (PNG, PDF, icons) and what the SVG shows before its animation runs (keyframes, paths, morphs; ready-made presets show the drawing at rest). |
| `keyframe(sel, prop, t, value, ease)` | Sets one key at time `t` (s). `prop`: `x`, `y` (offset in px from where the node rests), `rot` (degrees about its own centre), `sc` (size %, 100 = as drawn), `op` (opacity %, multiplies its own), `fill`, `stroke` (colours '#rrggbb'), `dr` (% of the stroke drawn, for "drawing on" lines), `mp` (morph %, after `morph`). `ease` is how the value arrives at this key: ease (default), linear, in, out, inout, back (overshoots), step (jumps). Returns the track. |
| `keyframes(sel, {prop: [[t, value, ease], ...]})` | Replaces whole tracks at once (an empty list removes a track). |
| `animate(sel, type, {duration, delay, loop, amount, ease})` | A ready-made motion on the same clock: spin, pulse, float, shake, blink, fade, pop, slide, draw; `type` null removes it. `loop` here: once, loop, alternate. |
| `motionPath(sel, guidePathId, {t0, t1, ease, orient, hideGuide})` | The node's centre travels along the path from `t0` to `t1` (default the whole timeline); `orient: true` turns it with the path's direction. The guide's shape is copied: you can hide or delete the guide afterwards. |
| `morph(sel, targetPathId, {t0, t1, ease, hideTarget})` | A path turns into another path (shape, place and colour); adds `mp` keys 0 → 100 %. The target is hidden (it is only a shape to reach). Different anchor counts are matched automatically. |
| `clearMotion(sel)` | Removes keyframes, path, morph and preset. |
| `stateAt(sel, t)` | Where the node is at time `t`: `{box: {x0, y0, x1, y1, cx, cy}, opacity, fill?, morph?, draw}`. Check motion with this instead of exporting. |
| `seek(t)` | Opens the timeline under the canvas and shows the drawing at `t` (for a person watching). |

Tips: keys hold their value before the first and after the last key. Offsets (`x`, `y`) are relative to where the node is drawn, so place the node at its resting position first. A logo intro: `op` 0 → 100 and `sc` 80 → 100 with `ease: 'back'` over 0.6 s, then `dr` on the outline. Text bends and morphs only as outlines: call `textToPaths` before morphing letters.

## Colour and checks

| Function | Notes |
|---|---|
| `colors(sel)` | Colours in use: `[{color, uses}]`, most used first (solid fills, strokes and gradient stops). |
| `recolor({'#old': '#new', ...}, sel)` | Replaces colours everywhere (or in sel). Returns how many paints changed. |
| *async* `contrast()` | Text only (not icons or strokes): every text against what is really behind it: `[{id, text, fg, bg, ratio, large, aa, aaa}]` (WCAG 2: AA needs 4.5:1, or 3:1 for large text; AAA 7:1 / 4.5:1). |

## Fonts

| Function | Notes |
|---|---|
| *async* `addFont(data, filename)` | `data`: ArrayBuffer, Uint8Array or base64. Stored in this browser (the editor's font list). Returns `[{family, weight, italic}]`. |
| `fonts()` | Uploaded fonts. |
| *async* `textToPaths(sel)` | Text → outlines (needs the font file); a warp on the text is kept on the outlines. Returns the new ids. |

## Output

| Function | Notes |
|---|---|
| *async* `export(format, opts)` | `[{name, type, blob}]`. Formats: svg, png, jpeg, webp, pdf, ico, pack, ios, android, jsx, css, uri, json, gif, mp4, lottie (the last three play the timeline; `fps`, `width`, `background`; an animated drawing exported as svg keeps its motion as CSS keyframes and SMIL). Opts: `scope` (board, fit, square, all, selection, board:<id>), `noBg`, `width` or `size` or `scale` or `sizes: [w1, w2]` (raster), `quality` (jpeg/webp), `optimize` (svg, default true), `precision` (svg decimals, default 2), `editable` (svg: embed the project so the editor can reopen every layer), `sizes` (ico), `zip: false` (icon sets as separate files), `background` (ios / android / pack: the icon background colour; iOS PNGs are written without an alpha channel). |
| *async* `exportBase64(format, opts)` | Same, as `[{name, type, size, base64}]` (what `svgtool.py` uses). |
| `svg(opts)` | The SVG text directly (same opts as export svg). |
| *async* `shareLink()` | `{url, length, warnings}`: a link that opens this document in the editor (in the fragment; nothing uploaded). Warnings: too long for chat apps, fonts the opener must have, a local address (set `window.SVGTOOL_SHARE_BASE`; svgtool.py does). |
| *async* `download(format, opts)` | Saves files through the browser (for a person's tab). |

## Links

- `https://svg.s3tech.vn/#s=<SVG, deflate-raw, base64url>[&n=<name>]` opens an SVG.
- `https://svg.s3tech.vn/#d=<project JSON, deflate-raw, base64url>[&n=<name>]` opens a project.

`scripts/svglink.py` makes and reads both. In Python: `base64.urlsafe_b64encode(zlib.compressobj(9, zlib.DEFLATED, -15)…)` without `=` padding.
