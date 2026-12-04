# Post-processes the pandoc .docx: title page (as in the presentations), table styling with
# room around every table, numbered table/figure captions, header logo and page numbers.
import sys
from docx import Document
from docx.shared import Pt, RGBColor, Cm
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.text.paragraph import Paragraph
from docx.text.run import Run

LOGO = "figures/nit_logo.png"
HEAD_BLUE = "4F81BD"; ROW_A = "DCE6F2"; ROW_B = "F2F6FB"
NAVY = RGBColor(0x1F, 0x38, 0x64)
d = Document(sys.argv[1])

def el(tag, **attrs):
    e = OxmlElement(tag)
    for k, v in attrs.items(): e.set(qn(k), v)
    return e

# ---- tables: blue header, alternating light rows, thin white grid, 10 pt with padding
for t in d.tables:
    t.alignment = WD_TABLE_ALIGNMENT.CENTER
    tblPr = t._tbl.tblPr
    for tag in ('w:tblBorders', 'w:tblW', 'w:tblCellMar', 'w:tblLayout'):
        for old in tblPr.findall(qn(tag)): tblPr.remove(old)
    b = el('w:tblBorders')
    for side in ('top', 'left', 'bottom', 'right', 'insideH', 'insideV'):
        b.append(el(f'w:{side}', **{'w:val': 'single', 'w:sz': '8', 'w:space': '0', 'w:color': 'FFFFFF'}))
    tblPr.append(b)
    tblPr.append(el('w:tblW', **{'w:w': '5000', 'w:type': 'pct'}))
    mar = el('w:tblCellMar')
    for s_, w in (('top', '50'), ('bottom', '50'), ('left', '100'), ('right', '100')):
        mar.append(el(f'w:{s_}', **{'w:w': w, 'w:type': 'dxa'}))
    tblPr.append(mar)
    for ri, row in enumerate(t.rows):
        trPr = row._tr.get_or_add_trPr(); trPr.append(el('w:cantSplit'))
        for c in row.cells:
            tcPr = c._tc.get_or_add_tcPr()
            for old in tcPr.findall(qn('w:shd')): tcPr.remove(old)
            fill = HEAD_BLUE if ri == 0 else (ROW_A if ri % 2 else ROW_B)
            tcPr.append(el('w:shd', **{'w:val': 'clear', 'w:color': 'auto', 'w:fill': fill}))
            tcPr.append(el('w:vAlign', **{'w:val': 'center'}))
            for p in c.paragraphs:
                pf = p.paragraph_format
                pf.space_after = Pt(0); pf.space_before = Pt(0); pf.line_spacing = 1.1
                pf.alignment = WD_ALIGN_PARAGRAPH.CENTER if ri == 0 else WD_ALIGN_PARAGRAPH.LEFT
                for r in p.runs:
                    r.font.size = Pt(10)
                    if ri == 0: r.font.bold = True; r.font.color.rgb = RGBColor(255, 255, 255)
    t.rows[0]._tr.get_or_add_trPr().append(el('w:tblHeader'))
    # breathing room after every table
    nxt = t._tbl.getnext()
    if nxt is not None and nxt.tag == qn('w:p'):
        p = Paragraph(nxt, d._body)
        if not p.style.name.lower().startswith('heading'):
            p.paragraph_format.space_before = Pt(14)

# ---- numbered captions: "Table N." above tables, "Figure N." below figures
nt = nf = 0
for p in d.paragraphs:
    sn = p.style.name
    if sn in ('Table Caption', 'Image Caption') and p.text.strip():
        if sn == 'Table Caption': nt += 1; label = f"Table {nt}. "
        else: nf += 1; label = f"Figure {nf}. "
        first = p.runs[0] if p.runs else p.add_run()
        r = OxmlElement('w:r'); first._r.addprevious(r)
        run = Run(r, p); run.text = label; run.font.bold = True
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        for rr in p.runs: rr.font.italic = False; rr.font.size = Pt(10.5)
for p in d.paragraphs:
    if p._p.xpath('.//w:drawing') and not p.text.strip():
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        if p.style.name not in ('Captioned Figure', 'Figure'):   # display equations
            p.paragraph_format.space_before = Pt(6); p.paragraph_format.space_after = Pt(10)

# ---- "Contents" heading: not itself listed in the contents
for p in d.paragraphs:
    if p.style.name.lower().startswith('heading') and p.text.strip() == 'Contents':
        p.style = [s for s in d.styles if s.name == 'TOC Heading'][0]

# ---- title page, as the presentation's front slide
body = d.element.body
first = body[0]
def tp(text, size=12, bold=False, before=0, after=2, color=None):
    p_el = OxmlElement('w:p'); first.addprevious(p_el)
    p = Paragraph(p_el, d._body)
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    pf = p.paragraph_format; pf.space_before = Pt(before); pf.space_after = Pt(after); pf.line_spacing = 1.15
    if text:
        r = p.add_run(text); r.font.size = Pt(size); r.font.bold = bold; r.font.name = "Times New Roman"
        if color: r.font.color.rgb = color
    return p
tp("A Project Report on", 14, before=40, after=14)
tp("Edge-Deployed Reinforcement Learning", 22, bold=True, after=0, color=NAVY)
tp("Based Tuning of PID Control", 22, bold=True, after=30, color=NAVY)
tp("By (Team Viper)", 13, after=8)
for name in ["Rishikesh Kallapally (2315007)", "Vivek Shankar (2315008)",
             "Manvendra Kushwaha (2315011)", "Ishita Shekhawat (2315012)"]:
    tp(name, 14, bold=True, after=3)
tp("Under the guidance of", 13, before=24, after=6)
tp("Dr. Shuprajhaa T.", 16, bold=True, after=26)
logo_p = tp("", after=26)
logo_p.add_run().add_picture(LOGO, width=Cm(3.6))
tp("In Partial Fulfillment of the Fourth year UG Project Work", 13, after=10)
tp("Department of Electronics & Instrumentation Engineering", 15, bold=True, after=3)
tp("National Institute of Technology Silchar, Assam", 15, bold=True, after=14)
tp("December 2026", 13, after=0)

# ---- header (title + logo, right) and footer (page number, centre); none on the title page
sec = d.sections[0]
sec.different_first_page_header_footer = True
hp = sec.header.paragraphs[0] if sec.header.paragraphs else sec.header.add_paragraph()
hp.alignment = WD_ALIGN_PARAGRAPH.RIGHT
hr = hp.add_run("Edge-Deployed RL Based Tuning of PID Control   ")
hr.font.size = Pt(9); hr.font.color.rgb = RGBColor(0x70, 0x70, 0x70); hr.font.name = "Times New Roman"
hp.add_run().add_picture(LOGO, width=Cm(0.9))
pPr = hp._p.get_or_add_pPr()
bdr = el('w:pBdr'); bdr.append(el('w:bottom', **{'w:val': 'single', 'w:sz': '4', 'w:space': '4', 'w:color': 'BFBFBF'})); pPr.append(bdr)
fp = sec.footer.paragraphs[0] if sec.footer.paragraphs else sec.footer.add_paragraph()
fp.alignment = WD_ALIGN_PARAGRAPH.CENTER
r = fp.add_run(); r._r.append(el('w:fldChar', **{'w:fldCharType': 'begin'}))
r2 = fp.add_run(); it = el('w:instrText'); it.set(qn('xml:space'), 'preserve'); it.text = ' PAGE '; r2._r.append(it)
r3 = fp.add_run(); r3._r.append(el('w:fldChar', **{'w:fldCharType': 'end'}))
for rr in (r, r2, r3): rr.font.size = Pt(10)
d.save(sys.argv[2])
print("tables", nt, "figures", nf)
