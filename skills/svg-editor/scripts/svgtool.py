#!/usr/bin/env python3
"""Run the SVG editor (https://svg.s3tech.vn) headless: open a drawing, optionally run JavaScript against its
window.svgtool API, and write exports (PNG, PDF, ICO, iOS / Android / web icon sets, optimised SVG, React JSX...).

  python3 svgtool.py logo.svg -e png:512 -e pdf -e ios -o out/
  python3 svgtool.py logo.svg -e svg -o out/                       # optimised SVG (numbers rounded, defaults dropped)
  python3 svgtool.py blank:1080x1080 --js poster.js -e png -o out/  # build a drawing with the API, then export it
  python3 svgtool.py logo.svg --info                               # size, boards, layer outline (bounded)
  python3 svgtool.py logo.svg --js 'return await svgtool.contrast()'   # inline JS: its return value is printed

Input: an .svg file, an editor project .json, "-" (SVG or JSON on stdin), or blank:WxH.
Exports (-e, repeatable):  link (a file with a link that opens the edited drawing in the editor)  svg  png[:W | :W,W2,... | :2x]  jpeg[:W]  webp[:W]  pdf  ico  pack (web icons ZIP)
                           ios (AppIcon.appiconset ZIP)  android (mipmap ZIP)  jsx  css  uri  json
                           gif[:W[@FPS]]  mp4[:W[@FPS]]  lottie[:FPS]   (animated drawings: timeline, keyframes, presets)
--font FILE (repeatable): fonts for text outlines, warped text and vector PDF text (otherwise text is drawn with
      system fonts, stays straight under warps and goes into PDFs as an image).
--js: a file, or inline code, run as the body of `async function (svgtool) { ... }` before exporting.
Output: files in --out, and one JSON object on stdout: {"files": [{path, bytes}], "result": ..., "info": ..., "errors": [...]}.

Needs Chrome, Chromium, Edge or Brave (set SVGTOOL_CHROME to override). Standard library only. The editor page is
fetched from --page (default the live site) and served from 127.0.0.1 with a throwaway browser profile; nothing is
uploaded: the drawing stays on this machine.
"""
import argparse, base64, functools, http.server, json, os, platform, re, shutil, subprocess, sys, tempfile, threading, time, urllib.request

PAGE = 'https://svg.s3tech.vn/'
FORMATS = {'link', 'svg', 'png', 'jpeg', 'jpg', 'webp', 'pdf', 'ico', 'pack', 'ios', 'android', 'jsx', 'css', 'uri', 'json', 'gif', 'mp4', 'lottie'}
RESULT_LIMIT = 20000      # characters of the --js result printed (answers stay bounded)


def find_chrome():
    env = os.environ.get('SVGTOOL_CHROME')
    if env:
        return env
    cands = []
    if platform.system() == 'Darwin':
        cands = ['/Applications/Google Chrome.app/Contents/MacOS/Google Chrome', '/Applications/Chromium.app/Contents/MacOS/Chromium',
                 '/Applications/Microsoft Edge.app/Contents/MacOS/Microsoft Edge', '/Applications/Brave Browser.app/Contents/MacOS/Brave Browser']
    elif platform.system() == 'Windows':
        for root in filter(None, [os.environ.get('PROGRAMFILES'), os.environ.get('PROGRAMFILES(X86)'), os.environ.get('LOCALAPPDATA')]):
            cands += [os.path.join(root, 'Google', 'Chrome', 'Application', 'chrome.exe'), os.path.join(root, 'Microsoft', 'Edge', 'Application', 'msedge.exe')]
    for c in cands:
        if os.path.exists(c):
            return c
    for name in ['google-chrome', 'google-chrome-stable', 'chromium', 'chromium-browser', 'microsoft-edge', 'brave-browser', 'chrome']:
        p = shutil.which(name)
        if p:
            return p
    return None


def parse_export(spec):
    fmt, _, arg = spec.partition(':')
    fmt = fmt.lower()
    if fmt not in FORMATS:
        raise SystemExit(f'unknown export format "{fmt}" (one of: {", ".join(sorted(FORMATS))})')
    opts = {}
    if arg:
        if fmt in ('png', 'jpeg', 'jpg', 'webp'):
            if arg.endswith('x'):
                opts['scale'] = float(arg[:-1])
            elif ',' in arg:
                opts['sizes'] = [int(v) for v in arg.split(',') if v]
            else:
                opts['width'] = int(arg)
        elif fmt == 'ico':
            opts['sizes'] = [int(v) for v in arg.split(',') if v]
        elif fmt == 'svg':
            opts['precision'] = int(arg)
        elif fmt in ('gif', 'mp4'):
            w, _, fps = arg.partition('@')          # gif:480  mp4:1080@30
            if w:
                opts['width'] = int(w)
            if fps:
                opts['fps'] = int(fps)
        elif fmt == 'lottie':
            opts['fps'] = int(arg)
    return {'format': fmt, 'opts': opts}


def read_input(src):
    if src.startswith('blank:'):
        m = re.fullmatch(r'blank:(\d+)x(\d+)', src)
        if not m:
            raise SystemExit('blank input is blank:WIDTHxHEIGHT, e.g. blank:1024x1024')
        return {'kind': 'blank', 'width': int(m.group(1)), 'height': int(m.group(2)), 'name': 'Bản vẽ'}
    text = sys.stdin.read() if src == '-' else open(src, encoding='utf-8').read()
    name = 'stdin' if src == '-' else os.path.splitext(os.path.basename(src))[0]
    return {'kind': 'text', 'text': text, 'name': name}


def load_page(page):
    if re.match(r'https?://', page):
        req = urllib.request.Request(page, headers={'User-Agent': 'svgtool-skill/1'})
        with urllib.request.urlopen(req, timeout=60) as r:
            return r.read().decode('utf-8')
    return open(page, encoding='utf-8').read()


RUNNER = r"""<script>(async () => {
  const J = __JOB__, R = { files: [], errors: [] }; window.SVGTOOL_SHARE_BASE = J.linkBase;
  addEventListener('error', e => R.errors.push('page: ' + e.message));
  try {
    for (let i = 0; i < 100 && !window.svgtool; i++) await new Promise(r => setTimeout(r, 100));
    if (!window.svgtool) throw new Error('window.svgtool not found: the page is not the SVG editor, or too old');
    for (const f of J.fonts || []) R.fonts = (R.fonts || []).concat(await svgtool.addFont(f.b64, f.name));
    const inp = J.input;
    R.opened = inp.kind === 'blank' ? svgtool.open(null, { width: inp.width, height: inp.height, name: inp.name }) : svgtool.open(inp.text, { name: inp.name });
    if (J.scope) J.exports.forEach(e => e.opts.scope = e.opts.scope || J.scope);
    if (J.noBg) J.exports.forEach(e => e.opts.noBg = true);
    if (J.background) J.exports.forEach(e => e.opts.background = J.background);
    if (J.js) { const F = Object.getPrototypeOf(async function () {}).constructor; R.result = await new F('svgtool', J.js)(svgtool); }
    if (J.name) svgtool.update !== undefined && (window.SVGTOOL.doc.name = J.name);
    for (const e of J.exports) { if (e.format === 'link') { const l = await svgtool.shareLink(); R.link = l; R.files.push({ name: (window.SVGTOOL.doc.name || 'drawing') + '-link.txt', base64: btoa(l.url + '\n') }); continue; }
      R.files.push(...await svgtool.exportBase64(e.format, e.opts)); }
    if (J.info) R.info = { info: svgtool.info(), layers: svgtool.layers({ depth: 3, limit: 200 }) };
  } catch (e) { const at = String(e && e.stack || '').split('\n').find(l => /<anonymous>|eval/.test(l)); R.errors.push(String(e && e.message || e) + (at ? ' (' + at.trim().replace(/^at /, '') + ': line numbers count from your --js code, plus 2)' : '')); }
  let body; try { body = JSON.stringify(R); } catch (e) { R.result = String(R.result); body = JSON.stringify(R); }
  await fetch('/result', { method: 'POST', body });
})();</script>"""


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('input', help='.svg, editor .json, "-" for stdin, or blank:WxH')
    ap.add_argument('-e', '--export', action='append', default=[], metavar='FORMAT[:OPT]')
    ap.add_argument('-o', '--out', default='.', help='output folder (created if missing)')
    ap.add_argument('--js', help='JavaScript file or inline code; body of async function (svgtool)')
    ap.add_argument('--font', action='append', default=[], metavar='FILE', help='a font file (.ttf .otf .woff .ttc) for text outlines, warps and PDF text')
    ap.add_argument('--info', action='store_true', help='print the document summary and layer outline')
    ap.add_argument('--scope', help='board (default), all, fit, square, selection, or board:<id>')
    ap.add_argument('--no-bg', action='store_true', help='leave the background transparent')
    ap.add_argument('--name', help='document name: names the exported files and the link (default: the input file name)')
    ap.add_argument('--link-base', default=PAGE, help='address share links point at (default the live site)')
    ap.add_argument('--background', help='background colour for ios / android / pack icon sets, e.g. "#5a3522" (iOS icons are opaque squares)')
    ap.add_argument('--page', default=os.environ.get('SVGTOOL_PAGE', PAGE), help='editor page: URL or a local index.html')
    ap.add_argument('--chrome', default=None, help='browser executable (default: found automatically)')
    ap.add_argument('--timeout', type=float, default=180, help='seconds')
    a = ap.parse_args()

    chrome = a.chrome or find_chrome()
    if not chrome:
        raise SystemExit('no Chrome, Chromium, Edge or Brave found; install one or set SVGTOOL_CHROME')
    js = None
    if a.js:
        js = open(a.js, encoding='utf-8').read() if os.path.isfile(a.js) else a.js
    job = {'input': read_input(a.input), 'exports': [parse_export(s) for s in a.export], 'js': js, 'info': a.info, 'scope': a.scope, 'noBg': a.no_bg, 'linkBase': a.link_base, 'background': a.background, 'name': a.name,
           'fonts': [{'name': os.path.basename(f), 'b64': base64.b64encode(open(f, 'rb').read()).decode()} for f in a.font]}
    if not job['exports'] and not js and not a.info:
        job['info'] = True
    page = load_page(a.page)
    if '</body>' not in page:
        raise SystemExit('the page has no </body>: not the SVG editor')
    page = page.replace('</body>', RUNNER.replace('__JOB__', json.dumps(job).replace('</', '<\\/')) + '</body>', 1)

    tmp = tempfile.mkdtemp(prefix='svgtool-')
    got = {}
    try:
        open(os.path.join(tmp, 'index.html'), 'w', encoding='utf-8').write(page)

        class H(http.server.SimpleHTTPRequestHandler):
            def log_message(self, *x): pass
            def do_POST(self):
                got['r'] = self.rfile.read(int(self.headers['Content-Length'])).decode('utf-8')
                self.send_response(204); self.end_headers()
        srv = http.server.ThreadingHTTPServer(('127.0.0.1', 0), functools.partial(H, directory=tmp))
        threading.Thread(target=srv.serve_forever, daemon=True).start()
        url = f'http://127.0.0.1:{srv.server_address[1]}/index.html'
        proc = subprocess.Popen([chrome, '--headless=new', '--disable-gpu', '--no-first-run', '--no-default-browser-check', '--disable-extensions',
                                 f'--user-data-dir={tmp}/profile', '--window-size=1400,900', '--remote-debugging-port=0', url],
                                stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        t0 = time.time()
        while 'r' not in got and time.time() - t0 < a.timeout and proc.poll() is None:
            time.sleep(0.2)
        proc.terminate()
        try: proc.wait(10)
        except subprocess.TimeoutExpired: proc.kill()
        srv.shutdown()
        if 'r' not in got:
            raise SystemExit(json.dumps({'files': [], 'errors': ['no answer from the page within %ss (browser exited: %s)' % (a.timeout, proc.poll() is not None)]}))
        R = json.loads(got['r'])
    finally:
        shutil.rmtree(tmp, ignore_errors=True)

    os.makedirs(a.out, exist_ok=True)
    written = []
    for f in R.get('files', []):
        name = f['name'].replace('\\', '/').lstrip('/')
        if '..' in name.split('/'):
            continue
        path = os.path.join(a.out, name)
        os.makedirs(os.path.dirname(path) or '.', exist_ok=True)
        data = base64.b64decode(f['base64'])
        open(path, 'wb').write(data)
        written.append({'path': path, 'bytes': len(data)})
    out = {'files': written, 'errors': R.get('errors', [])}
    if 'result' in R:
        s = json.dumps(R['result'], ensure_ascii=False)
        out['result'] = R['result'] if len(s) <= RESULT_LIMIT else s[:RESULT_LIMIT] + '… (cut: ask for less)'
    if 'info' in R:
        out['info'] = R['info']
    if 'link' in R:
        out['link'] = R['link']
    if 'fonts' in R:
        out['fonts'] = R['fonts']
    print(json.dumps(out, ensure_ascii=False, indent=1))
    sys.exit(1 if out['errors'] else 0)


if __name__ == '__main__':
    main()
