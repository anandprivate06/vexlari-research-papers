#!/usr/bin/env python3
"""Render a paper markdown file to PDF with headless Chromium. Usage: python3 -I build_pdf.py 03-safety-floors-in-composite-scoring.md"""
import glob, html, os, pathlib, re, subprocess, sys

def inline(t):
    t = html.escape(t, quote=False)
    t = re.sub(r'`([^`]+)`', r'<code>\1</code>', t)
    t = re.sub(r'\*\*([^*]+)\*\*', r'<b>\1</b>', t)
    return re.sub(r'(?<![\w*])\*([^*]+)\*(?![\w*])', r'<i>\1</i>', t)

def render(md):
    out, ul, ol = [], False, False
    def close():
        nonlocal ul, ol
        if ul: out.append('</ul>'); ul = False
        if ol: out.append('</ol>'); ol = False
    for line in md.splitlines():
        m = re.match(r'(\d+)\.\s+(.*)', line)
        if line.startswith('- '):
            if ol: out.append('</ol>'); ol = False
            if not ul: out.append('<ul>'); ul = True
            out.append(f'<li>{inline(line[2:])}</li>'); continue
        if m:
            if ul: out.append('</ul>'); ul = False
            if not ol: out.append('<ol>'); ol = True
            out.append(f'<li>{inline(m.group(2))}</li>'); continue
        close()
        if line.startswith('# '): out.append(f'<h1>{inline(line[2:])}</h1>')
        elif line.startswith('## '): out.append(f'<h2>{inline(line[3:])}</h2>')
        elif line.strip(): out.append(f'<p>{inline(line)}</p>')
    close()
    return '\n'.join(out)

CSS = """@page{size:A4;margin:22mm 20mm}body{font-family:'Liberation Serif','DejaVu Serif',Georgia,serif;font-size:10.8pt;line-height:1.38;color:#111}
h1{font-size:17pt;line-height:1.2;margin:0 0 8pt}h2{font-size:12.5pt;margin:14pt 0 4pt;page-break-after:avoid}p{margin:4pt 0;text-align:justify}
ul,ol{margin:3pt 0 3pt 16pt;padding:0}li{margin:2pt 0}code{font-family:'DejaVu Sans Mono',monospace;font-size:9pt;background:#f2f2f2;padding:0 2pt}"""

src = pathlib.Path(sys.argv[1]); h = src.with_suffix('.render.html')
h.write_text(f'<!doctype html><meta charset=utf-8><style>{CSS}</style>{render(src.read_text(encoding="utf-8"))}', encoding='utf-8')
chrome = glob.glob(os.path.expanduser('~/.cache/ms-playwright/chromium_headless_shell-*/chrome-headless-shell-linux64/chrome-headless-shell'))[0]
pdf = src.with_suffix('.pdf')
subprocess.run([chrome, '--no-sandbox', '--disable-gpu', '--no-pdf-header-footer', f'--print-to-pdf={pdf.resolve()}', h.resolve().as_uri()], check=True, capture_output=True)
if os.environ.get('KEEP_HTML'): print('kept', h)
else: h.unlink()
print('wrote', pdf.name, pdf.stat().st_size // 1024, 'KB')
