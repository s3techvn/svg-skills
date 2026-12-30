# The editor's project JSON

What `getDocument()` returns, `setDocument()` / `open()` take, "Lưu dự án (.json)" saves and `#d=` links carry.
Writing SVG and importing it is usually easier; use this format to read or patch what is already in the editor.

```json
{ "v": 1, "name": "Logo", "w": 1024, "h": 1024, "bg": "#ffffff",
  "boards": [{ "id": "b2", "name": "Bảng vẽ 2", "x": 1104, "y": 0, "w": 512, "h": 512, "bg": null }],
  "nodes": [ ...bottom to top... ] }
```

- `w`, `h`, `bg`: the main page (origin 0,0; `bg` null = transparent). `boards`: extra artboards (optional).
- Coordinates: SVG user units, y down.

## Every node

`id` (unique string), `type` (path, text, image, group, inst), `name`, `m` (matrix `[a, b, c, d, e, f]` to the parent's
frame, as in SVG `matrix()`), `op` (0–1), `blend` (normal, multiply, screen, overlay, ...), `hidden`, `locked`,
`fill`, `stroke` (paints), `sw` (stroke width), `cap` (butt, round, square), `join` (miter, round, bevel), `miter`,
`dash` (array), `fr` (nonzero, evenodd), `fx` (`{shadow: {on, dx, dy, blur, c, a}, inner: {...}}`).

## Paints

- `null` (none)
- `{"type": "solid", "c": "#rrggbb", "a": 1}`
- `{"type": "linear", "x1", "y1", "x2", "y2", "units": "box" | "user", "stops": [{"o": 0, "c": "#rrggbb", "a": 1}, ...]}`
  (`box`: 0–1 across the node's bounding box)
- `{"type": "radial", "cx", "cy", "r", "fx", "fy", "units", "stops"}`

## Kinds

- **path**: `sp` = subpaths `[{closed, pts: [{x, y, i, o, t}]}]`; `i` / `o` are the incoming / outgoing Bézier handles
  (absolute points, or null for a straight join); `t` is the anchor kind (corner; smooth: handles in line; sym: in line and equal length). `shape`: null, or the live
  parameters of a rect / ellipse / star / spiral the path was drawn as.
- **text**: `text` (lines separated by `\n`), `ff` (font family), `fs` (size), `fw` (weight), `it` (italic), `ls`
  (letter spacing), `ta` (start, middle, end), `lh` (line height). The baseline of the first line is at the origin of `m`.
- **image**: `href` (a data URL), `w`, `h`.
- **group**: `children` (bottom to top), `mask` (none; clip: the top child clips the rest; cut: the top child is cut
  out of the rest), `bool` (a live boolean of the children).
- **inst**: an instance of a component (`ref` = the main component's id).

## Live features (optional fields; the editor draws and exports them)

- `rep` on a group: `{kind: "radial", n, cx, cy, span, turn}` | `{kind: "grid", cols, rows, gx, gy, brick}` | `{kind: "mirror", axis, ax, ay}`
- `tween` on a group of two paths: `{steps}`
- `warp` on a path, text or group: `{kind, bend, h, v, dir, mesh}` (mesh: 16 control points in −1…1)
- `mk` on a path: `{s, e, k}` end marks (tri, barb, arrow, circle, square, diamond, bar; k = size)
- `wp` on a path: variable stroke width profile
- `tp` on a text: the path it runs along
- `anim`: `{type, dur, delay, loop, amt, ease}` CSS animation in exported SVG
- `qr` on a group: the QR settings it was made with

Unknown fields are kept but ignored. Ids must be unique; new nodes can use any unused string.

## Motion

- `doc.tl = {dur, loop: 'loop' | 'once' | 'alternate', fps}`: the one timeline (absent = 3 s, loop, 30 fps).
- `node.kf = {tracks, path, morph}`: `tracks[prop] = [{t, v, e}]` sorted by `t` (props x, y, rot, sc, op, fill, stroke, dr, mp; `e` = the ease into that key); `path = {sp, t0, t1, e, orient}` (the guide in the node's parent frame); `morph = {sp, fill, stroke}` (the target in the node's own frame).
- `node.anim = {type, dur, delay, loop, amt, ease}`: a preset (spin, pulse, float, shake, blink, fade, pop, slide, draw).

## Effects

`node.fx = {shadow, inner, glow, blur}`: `shadow` / `inner` = `{on, dx, dy, blur, c, a}`; `glow` = `{on, blur, c, a}` (outer light in colour `c`; `a` up to 2 stacks it); `blur` = `{on, blur}` (the shape itself softened: mist, soft light). Set with `svgtool.update(id, {fx: {glow: {on: true, blur: 20, c: '#ffb468', a: 1.2}}})`. PDF draws nodes with effects as 300 dpi images; Lottie leaves effects out.
