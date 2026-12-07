#!/bin/bash
set -e
cd "$(dirname "$0")"
python3 tools/prep.py
python3 tools/mkref.py
pandoc build_md/00_front.md build_md/01_intro.md build_md/02_motivation.md build_md/03_design.md build_md/04_work.md build_md/05_results.md build_md/06_end.md \
  -f markdown+pipe_tables+implicit_figures+superscript+subscript --resource-path=. --reference-doc=reference.docx -o raw.docx
rm -f build_md/pages.json
for pass in 1 2 3; do
  python3 tools/post.py raw.docx post.docx
  timeout 300 python3 tools/lo.py post.docx final.docx final.pdf >/dev/null
  python3 tools/pages.py
done
