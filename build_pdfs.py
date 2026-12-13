#!/usr/bin/env python3
"""Render each paper (NN-*.md) to pdf/NN-*.pdf: markdown (tables) -> HTML -> headless Chromium.
Needs `pip install markdown` and a Playwright chromium_headless_shell under ~/.cache/ms-playwright."""
import glob, os, pathlib, subprocess, tempfile, markdown
root = pathlib.Path(__file__).resolve().parent
chrome = sorted(glob.glob(os.path.expanduser('~/.cache/ms-playwright/chromium_headless_shell-*/chrome-headless-shell-linux64/chrome-headless-shell')))[-1]
css = """body{font-family:Georgia,'Times New Roman',serif;font-size:10.5pt;line-height:1.4;max-width:46em;margin:auto;padding:0 1em}
h1{font-size:17pt}h2{font-size:13pt;margin-top:1.3em}h3{font-size:11.5pt}code{font-size:9pt;background:#f3f3f3;padding:0 2px}
pre{background:#f3f3f3;padding:6px;overflow-wrap:anywhere;white-space:pre-wrap;font-size:8.5pt}
table{border-collapse:collapse;font-size:9pt;margin:8px 0;width:100%}th,td{border:1px solid #999;padding:3px 5px;vertical-align:top;overflow-wrap:anywhere}th{background:#eee}
a{color:#124;word-break:break-all}"""
for md in sorted(root.glob('[01][0-9]-*.md')):
    body = markdown.markdown(md.read_text(encoding='utf-8'), extensions=['tables', 'fenced_code', 'sane_lists'])
    title = md.read_text(encoding='utf-8').splitlines()[0].lstrip('# ').strip()
    html = f'<!doctype html><meta charset="utf-8"><title>{title}</title><style>{css}</style>{body}'
    with tempfile.TemporaryDirectory() as d:
        h = pathlib.Path(d) / 'p.html'; h.write_text(html, encoding='utf-8')
        out = root / 'pdf' / (md.stem + '.pdf')
        subprocess.run([chrome, '--no-sandbox', '--disable-gpu', '--no-pdf-header-footer', f'--print-to-pdf={out}', h.as_uri()], check=True, capture_output=True, timeout=120)
    print(out.name, out.stat().st_size)
