"""build_report.py -- assembles the HTML report and (optionally) the PDF."""

import os
import re
import subprocess
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from report_common import CSS, R
import report_part1 as p1
import report_part2 as p2

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, ".."))
PDF = os.path.join(ROOT, "RSA-2048_Security_Assessment.pdf")

NEEDLES = {
    "0": "0 · Executive summary",
    "1": "1 · Mathematical foundations",
    "2": "2 · The factorization laboratory",
    "3": "3 · Encryption, signature",
    "4": "4 · Implementation security",
    "5": "5 · AI-assisted cryptographic research",
    "6": "6 · Proof annex",
    "7": "7 · Post-quantum comparison",
    "8": "8 · Evidence-based conclusion",
    "A": "Appendix A · Reproducibility",
    "B": "Appendix B · References",
}


def build(pages=None):
    body = "".join([
        p1.cover(),
        p1.toc(pages),
        p1.executive(),
        p1.section1(),
        p1.section2(),
        p1.section3(),
        p2.section4(),
        p2.section5(),
        p2.section6(),
        p2.section7(),
        p2.section8(),
        p2.appendices(),
    ])
    html = f"""<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8"/>
<title>RSA-2048: A Mathematical and Implementation Security Assessment</title>
<style>{CSS}</style></head>
<body>{body}</body></html>"""
    out = os.path.join(ROOT, "report.html")
    with open(out, "w", encoding="utf-8") as fh:
        fh.write(html)
    return out


def to_pdf(html_path):
    cmd = ["chromium", "--headless", "--disable-gpu", "--no-sandbox",
           "--no-pdf-header-footer", "--print-to-pdf=" + PDF,
           "file://" + html_path]
    subprocess.run(cmd, check=True, capture_output=True, timeout=240)


def find_pages():
    txt = subprocess.run(["pdftotext", "-layout", PDF, "-"],
                         capture_output=True, text=True, check=True).stdout
    pages = txt.split("\f")
    out = {}
    for key, needle in NEEDLES.items():
        for i, page in enumerate(pages):
            if i < 2:          # skip cover and TOC
                continue
            if needle in page:
                out[key] = i + 1
                break
    return out


if __name__ == "__main__":
    h = build()
    if "--pdf" not in sys.argv:
        print(f"wrote {h}")
        sys.exit(0)

    to_pdf(h)
    pages = find_pages()
    h = build(pages)
    to_pdf(h)
    pages2 = find_pages()
    if pages2 != pages:
        h = build(pages2)
        to_pdf(h)
        pages = pages2
    n = int(re.search(r"Pages:\s+(\d+)",
                      subprocess.run(["pdfinfo", PDF], capture_output=True,
                                     text=True).stdout).group(1))
    print(f"wrote {PDF} ({n} pages); TOC: {pages}")
