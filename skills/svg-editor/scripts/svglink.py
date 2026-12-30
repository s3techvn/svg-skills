#!/usr/bin/env python3
"""Links that open a drawing in the SVG editor (https://svg.s3tech.vn), and back.

The drawing travels inside the link's fragment (after '#'), deflate-raw compressed and base64url encoded, so it is
never uploaded anywhere: whoever opens the link gets the drawing in a new editor tab.

  python3 svglink.py encode logo.svg [--name "Logo"]     # an SVG file      -> https://svg.s3tech.vn/#s=...
  python3 svglink.py encode project.json                 # an editor project -> https://svg.s3tech.vn/#d=...
  python3 svglink.py decode "https://svg.s3tech.vn/#d=..." [-o out.json]   # a link -> the SVG or project inside

Standard library only. Prints the link (encode) or writes/prints the content (decode). Links over ~8000 characters
work in browsers but may be cut by chat apps; the script warns on stderr.
"""
import argparse, base64, json, os, re, sys, urllib.parse, zlib

BASE = 'https://svg.s3tech.vn/'
WARN = 8000


def pack(data: bytes) -> str:
    c = zlib.compressobj(9, zlib.DEFLATED, -15)
    return base64.urlsafe_b64encode(c.compress(data) + c.flush()).decode().rstrip('=')


def unpack(s: str) -> bytes:
    return zlib.decompress(base64.urlsafe_b64decode(s + '=' * (-len(s) % 4)), -15)


def encode(text: str, kind: str, name: str = '', base: str = BASE) -> str:
    if kind == 'd':
        d = json.loads(text)
        if not isinstance(d.get('nodes'), list):
            raise ValueError('not an editor project: no "nodes" list')
        text = json.dumps(d, ensure_ascii=False, separators=(',', ':'))
    elif not re.search(r'<svg[\s>]', text, re.I):
        raise ValueError('not an SVG: no <svg> element')
    url = base.split('#')[0] + '#' + kind + '=' + pack(text.encode('utf-8'))
    if name:
        url += '&n=' + urllib.parse.quote(name)
    return url


def decode(url: str):
    m = re.search(r'#([ds])=([A-Za-z0-9_-]+)(?:&n=([^&]*))?$', url.strip())
    if not m:
        raise ValueError('no #s= or #d= fragment in the link')
    return m.group(1), unpack(m.group(2)).decode('utf-8'), urllib.parse.unquote(m.group(3) or '')


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest='cmd', required=True)
    e = sub.add_parser('encode', help='file (.svg or editor .json, "-" = stdin) -> link')
    e.add_argument('file'); e.add_argument('--name', default=''); e.add_argument('--base', default=BASE)
    e.add_argument('--kind', choices=['s', 'd'], help='force SVG (s) or project (d); default: from the content')
    d = sub.add_parser('decode', help='link -> content')
    d.add_argument('url'); d.add_argument('-o', '--out')
    a = ap.parse_args()
    try:
        if a.cmd == 'encode':
            text = sys.stdin.read() if a.file == '-' else open(a.file, encoding='utf-8').read()
            kind = a.kind or ('d' if text.lstrip().startswith('{') else 's')
            name = a.name or ('' if a.file == '-' else os.path.splitext(os.path.basename(a.file))[0])
            url = encode(text, kind, name, a.base)
            if len(url) > WARN:
                print(f'note: the link is {len(url)} characters; chat apps may cut it: send the file itself if so (embedded images, outlined text and long paths make links long)', file=sys.stderr)
            print(url)
        else:
            kind, text, name = decode(a.url)
            if a.out:
                open(a.out, 'w', encoding='utf-8').write(text)
                print(json.dumps({'kind': 'project' if kind == 'd' else 'svg', 'name': name, 'file': a.out, 'bytes': len(text.encode())}))
            else:
                sys.stdout.write(text)
    except (ValueError, OSError, zlib.error, json.JSONDecodeError, UnicodeDecodeError) as ex:
        print('error: ' + str(ex), file=sys.stderr); sys.exit(2)


if __name__ == '__main__':
    main()
