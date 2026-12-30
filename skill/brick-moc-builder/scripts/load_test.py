#!/usr/bin/env python3
"""Open the file in software that shares no code with this skill (three.js LDrawLoader) and compare every part position.

  python load_test.py model.mpd --three /path/to/three.js     (git clone --depth 1 https://github.com/mrdoob/three.js)

This catches parts that only exist in your own library: other programs drop them, or refuse the whole file.
"""
import argparse, functools, http.server, threading, urllib.parse
from brick import *

ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
ap.add_argument('file'); ap.add_argument('--three', required=True); ap.add_argument('--picture', default='load_test.png')
a = ap.parse_args()
M = {'/three/': a.three, '/ldraw/': os.environ['LDRAW_DIR'], '/model/': os.path.dirname(os.path.abspath(a.file)), '/page/': HERE}


class H(http.server.SimpleHTTPRequestHandler):
    extensions_map = {**http.server.SimpleHTTPRequestHandler.extensions_map, '.js': 'text/javascript', '.dat': 'text/plain', '.ldr': 'text/plain', '.mpd': 'text/plain'}

    def translate_path(s, p):
        p = urllib.parse.unquote(p.split('?')[0])
        return next((os.path.join(v, os.path.normpath('/' + p[len(k):])[1:]) for k, v in M.items() if p.startswith(k)), '/none')

    def log_message(s, *x):
        pass


S = http.server.ThreadingHTTPServer(('127.0.0.1', 0), H)
threading.Thread(target=S.serve_forever, daemon=True).start()
from playwright.sync_api import sync_playwright
with sync_playwright() as pw:
    exe = next((x for x in ('/usr/bin/google-chrome', '/usr/bin/chromium', '/usr/bin/chromium-browser') if os.path.exists(x)), None)
    b = pw.chromium.launch(executable_path=exe, args=['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader'])
    g = b.new_page(viewport=dict(width=1600, height=900))
    g.goto(f'http://127.0.0.1:{S.server_port}/page/load_test.html?f=' + urllib.parse.quote(os.path.basename(a.file)))
    g.wait_for_function('window.out', timeout=500000); o = g.evaluate('window.out'); g.screenshot(path=a.picture)
if 'fail' in o:
    sys.exit('FAILED TO LOAD: ' + o['fail'][:400])
mine, theirs = collections.defaultdict(list), collections.defaultdict(list)
for q in load(a.file):
    mine[q['p'] + '.dat'].append(q['t'])
for n, *p in o['pos']:
    theirs[n].append(p)
lost = [n for n in mine if n not in theirs]
off = sum(1 for n in mine if n in theirs for p in mine[n] if np.abs(np.array(theirs[n]) - p).max(1).min() > 1.01)
print(f"{sum(map(len, mine.values()))} parts here, {len(o['pos'])} there, {o['steps']} steps read. In another place: {off}. Messages: {o['er'][:5]}")
if lost:
    print('Not found under the same name (fine if the part is an assembly the other program splits up, bad if it is missing):', lost)
