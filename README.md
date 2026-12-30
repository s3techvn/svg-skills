# SVG editor skill

An [Agent Skill](https://agentskills.io) that lets AI agents (Claude, Claude Code, Codex, Cursor and others) make, edit and export vector graphics with the free SVG editor at **[svg.s3tech.vn](https://svg.s3tech.vn/)**.

With it an agent can:

- turn an SVG it wrote into PNG, JPEG, WebP, PDF, ICO, a favicon set, an iOS AppIcon set or Android mipmaps;
- add QR codes, charts and line icons; bend text and shapes, repeat or mirror them, blend two shapes, add arrowheads;
- animate: keyframes on a timeline, motion along a path, morphing, and export as animated SVG, GIF, MP4 or Lottie;
- check text contrast (WCAG) or recolour a drawing;
- hand a person a link that opens the drawing in the editor, so they can keep editing it.

Everything runs locally (headless Chrome) or in a browser tab. Nothing is uploaded.

## Install

**Claude Code**: copy `skills/svg-editor` into `~/.claude/skills/` (for you) or `.claude/skills/` (for one project).

**Claude (claude.ai, Desktop)**: zip the `skills/svg-editor` folder and upload it under Settings → Capabilities → Skills.

**Other agents**: give the agent `skills/svg-editor/SKILL.md`; it points to the scripts and references it needs.

The scripts use only the Python standard library. `svgtool.py` needs Chrome, Chromium, Edge or Brave (or set `SVGTOOL_CHROME`).

## Quick start

```bash
# an editable link to an SVG
python3 skills/svg-editor/scripts/svglink.py encode drawing.svg

# export files
python3 skills/svg-editor/scripts/svgtool.py drawing.svg -e png:1024 -e pdf -o out/
```

Read [skills/svg-editor/SKILL.md](skills/svg-editor/SKILL.md) for the workflow and [reference/api.md](skills/svg-editor/reference/api.md) for the full `window.svgtool` API.

The same skill is served at https://svg.s3tech.vn/skills/svg-editor/ (and as one ZIP: https://svg.s3tech.vn/skills/svg-editor.zip).

---

**Tiếng Việt.** Bộ skill cho AI agent dùng trình vẽ SVG miễn phí tại [svg.s3tech.vn](https://svg.s3tech.vn/): vẽ, sửa, tạo chuyển động và xuất SVG, PNG, PDF, ICO, bộ biểu tượng iOS/Android, GIF, MP4, Lottie; tạo link để người dùng mở bản vẽ và sửa tiếp. Cài cho Claude Code: chép thư mục `skills/svg-editor` vào `~/.claude/skills/`.

## License

MIT, see [LICENSE](LICENSE). The skill drives the SVG editor at svg.s3tech.vn; the editor itself is a separate S3Tech service.
