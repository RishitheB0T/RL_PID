#!/bin/bash
# Builds the report: Markdown sources -> Word (final.docx) and PDF (final.pdf).
set -e
cd "$(dirname "$0")"
python3 tools/eqs.py
pandoc build_md/01_front.md build_md/02_intro.md build_md/03_processes.md build_md/04_method.md build_md/05_design.md \
  build_md/06_results.md build_md/07_pendulum.md build_md/08_embedded.md build_md/09_showcase.md build_md/10_end.md \
  -f markdown+pipe_tables+implicit_figures+superscript+subscript --resource-path=.:build_md \
  --number-sections --reference-doc=reference.docx -o raw.docx
python3 tools/post.py raw.docx post.docx
timeout 300 python3 tools/lo.py post.docx final.docx final.pdf
