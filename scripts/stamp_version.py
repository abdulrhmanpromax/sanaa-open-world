#!/usr/bin/env python3
"""Stamps a version query on every relative ES import so browsers never serve a stale module."""
import re, sys, glob, os
ver = sys.argv[1] if len(sys.argv) > 1 else str(int(os.path.getmtime('index.html')))
for path in glob.glob('src/*.js'):
    s = open(path).read()
    s2 = re.sub(r"from '\./([A-Za-z0-9_]+)\.js(\?v=\d+)?'", lambda m: f"from './{m.group(1)}.js?v={ver}'", s)
    if s2 != s:
        open(path, 'w').write(s2)
h = open('index.html').read()
h = re.sub(r'src="\./src/main\.js(\?v=\d+)?"', f'src="./src/main.js?v={ver}"', h)
h = re.sub(r'href="style\.css(\?v=\d+)?"', f'href="style.css?v={ver}"', h)
open('index.html','w').write(h)
print('stamped', ver)
