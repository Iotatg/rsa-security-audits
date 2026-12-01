"""report_common.py -- shared data access, formatting helpers and CSS."""

import base64
import json
import math
import os

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, ".."))
R = json.load(open(os.path.join(ROOT, "results", "results.json")))


def fig_b64(name):
    with open(os.path.join(ROOT, "figures", name), "rb") as fh:
        return "data:image/png;base64," + base64.b64encode(fh.read()).decode()


def sci(x, digits=2):
    if x == 0:
        return "0"
    e = int(math.floor(math.log10(abs(x))))
    m = x / 10 ** e
    return f"{m:.{digits}f}×10<sup>{e}</sup>"


def num(x, digits=0):
    return f"{x:,.{digits}f}"


def pill(text, kind="ok"):
    return f'<span class="pill pill-{kind}">{text}</span>'


CSS = """
@page { size: A4; margin: 17mm 15mm 18mm 15mm; }
* { box-sizing: border-box; }
body { font-family: Georgia, "Times New Roman", serif; font-size: 10.1pt; line-height: 1.55;
       color: #1a1a1a; margin: 0; }
h1, h2, h3, h4, .sans { font-family: "Helvetica Neue", Helvetica, Arial, sans-serif; }
h1 { font-size: 23pt; line-height: 1.15; color: #14283d; margin: 0 0 6pt 0; font-weight: 700; }
h2 { font-size: 14.5pt; color: #14283d; margin: 22pt 0 8pt 0; padding-bottom: 3pt;
     border-bottom: 1.6pt solid #b3541e; page-break-after: avoid; }
h3 { font-size: 10.6pt; color: #1b3a5c; margin: 14pt 0 5pt 0; text-transform: uppercase;
     letter-spacing: .6pt; page-break-after: avoid; }
h4 { font-size: 10pt; color: #333; margin: 11pt 0 4pt 0; page-break-after: avoid; }
p { margin: 0 0 7pt 0; text-align: justify; hyphens: auto; }
ul, ol { margin: 0 0 8pt 0; padding-left: 16pt; }
li { margin-bottom: 3pt; text-align: justify; }
small, .small { font-size: 8.4pt; color: #555; }
sup { font-size: 66%; line-height: 0; vertical-align: baseline; position: relative; top: -0.42em; }
.mono, code, pre { font-family: "DejaVu Sans Mono", Menlo, Consolas, monospace; }
code { font-size: 8.4pt; background: #f2f4f6; padding: 0 2pt; border-radius: 2pt; }
pre { font-size: 7.6pt; line-height: 1.35; background: #f6f7f9; border: 0.5pt solid #dde1e6;
      border-left: 2.5pt solid #1b3a5c; padding: 6pt 8pt; overflow-x: auto; white-space: pre-wrap;
      margin: 6pt 0 9pt 0; }
table { width: 100%; border-collapse: collapse; margin: 7pt 0 10pt 0; font-size: 8.3pt;
        font-family: "Helvetica Neue", Helvetica, Arial, sans-serif; page-break-inside: avoid; }
th { background: #14283d; color: #fff; text-align: left; padding: 4.5pt 5pt; font-weight: 600;
     font-size: 8pt; letter-spacing: .2pt; }
td { padding: 3.6pt 5pt; border-bottom: 0.5pt solid #d9dde2; vertical-align: top; }
tr:nth-child(even) td { background: #f7f8fa; }
table.compact td, table.compact th { padding: 2.6pt 4pt; font-size: 7.9pt; }
.num { text-align: right; font-variant-numeric: tabular-nums; white-space: nowrap; }
.box { border-left: 3pt solid #1b3a5c; background: #f3f6f9; padding: 8pt 10pt; margin: 9pt 0;
       page-break-inside: avoid; }
.box-warn { border-left-color: #b3541e; background: #fbf4ef; }
.box-ok { border-left-color: #2f6f4f; background: #f1f7f3; }
.box h4 { margin-top: 0; }
.cover { height: 250mm; display: flex; flex-direction: column; justify-content: flex-start;
         page-break-after: always; }
.cover .meta { margin-top: auto; }
.cover-top { border-top: 5pt solid #14283d; padding-top: 10pt; }
.eyebrow { font-family: "Helvetica Neue", Arial, sans-serif; font-size: 8.6pt; letter-spacing: 2.2pt;
           text-transform: uppercase; color: #b3541e; font-weight: 700; }
.subtitle { font-size: 12.5pt; color: #3d4d5c; margin-top: 8pt; line-height: 1.4; font-style: italic; }
.meta { font-family: "Helvetica Neue", Arial, sans-serif; font-size: 8.6pt; color: #555;
        border-top: 0.6pt solid #ccc; padding-top: 6pt; }
.toc { page-break-after: always; }
.toc ol { list-style: none; padding-left: 0; counter-reset: item; }
.toc li { margin: 0 0 5pt 0; font-family: "Helvetica Neue", Arial, sans-serif; font-size: 9.6pt; }
.toc .sub { padding-left: 18pt; font-size: 8.8pt; color: #555; margin-bottom: 2pt; }
.toc-right { float: right; font-size: 8pt; color: #777; }
.pill { font-family: "Helvetica Neue", Arial, sans-serif; font-size: 7pt; font-weight: 700;
        padding: 1pt 5pt; border-radius: 8pt; letter-spacing: .3pt; white-space: nowrap; }
.pill-ok { background: #dcefe2; color: #1d5c37; }
.pill-warn { background: #fbe6d5; color: #8a3b0d; }
.pill-bad { background: #f6d9d9; color: #8a1c1c; }
.pill-neutral { background: #e6e9ed; color: #333; }
.figure { margin: 10pt 0 12pt 0; page-break-inside: avoid; text-align: center; }
.figure img { width: 100%; max-width: 165mm; }
.caption { font-size: 8.2pt; color: #555; text-align: left; margin-top: 3pt; line-height: 1.35; }
.kv { font-family: "Helvetica Neue", Arial, sans-serif; font-size: 8.6pt; }
.tag { font-family: "Helvetica Neue", Arial, sans-serif; font-size: 7.4pt; color: #b3541e;
       font-weight: 700; letter-spacing: 1pt; text-transform: uppercase; }
.pagebreak { page-break-before: always; }
.quote { border-left: 2pt solid #bbb; padding-left: 9pt; color: #444; font-style: italic;
         margin: 8pt 0 10pt 0; font-size: 9.6pt; }
.footer-note { font-size: 7.8pt; color: #666; border-top: 0.5pt solid #ccc; padding-top: 4pt;
               margin-top: 14pt; }
"""
