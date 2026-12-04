# Post-processes the pandoc .docx: title page (as in the final presentation), table styling,
# numbered table/figure captions, header logo and page numbers.
import sys, copy
from docx import Document
from docx.shared import Pt, RGBColor, Cm
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.text.paragraph import Paragraph

LOGO = "figures/nit_logo.png"
HEAD_BLUE = "5B9BD5"; ROW_A = "CFDDEE"; ROW_B = "E9EFF7"
NAVY = RGBColor(0x1F, 0x38, 0x64)
d = Document(sys.argv[1])

def el(tag, **attrs):
    e = OxmlElement(tag)
    for k, v in attrs.items(): e.set(qn(k), v)
    return e

# ---- tables: blue header, alternating light-blue rows, white grid (as in the slides)
for t in d.tables:
    t.alignment = WD_TABLE_ALIGNMENT.CENTER
    tblPr = t._tbl.tblPr
    for old in tblPr.findall(qn('w:tblBorders')): tblPr.remove(old)
    b = el('w:tblBorders')
    for side in ('top', 'left', 'bottom', 'right', 'insideH', 'insideV'):
        b.append(el(f'w:{side}', **{'w:val': 'single', 'w:sz': '6', 'w:space': '0', 'w:color': 'FFFFFF'}))
    tblPr.append(b)
    for old in tblPr.findall(qn('w:tblW')): tblPr.remove(old)
    tblPr.append(el('w:tblW', **{'w:w': '5000', 'w:type': 'pct'}))
    for ri, row in enumerate(t.rows):
        for c in row.cells:
            tcPr = c._tc.get_or_add_tcPr()
            fill = HEAD_BLUE if ri == 0 else (ROW_A if ri % 2 else ROW_B)
            tcPr.append(el('w:shd', **{'w:val': 'clear', 'w:color': 'auto', 'w:fill': fill}))
            mar = el('w:tcMar')
            for s in ('top', 'bottom'): mar.append(el(f'w:{s}', **{'w:w': '15', 'w:type': 'dxa'}))
            for s in ('left', 'right'): mar.append(el(f'w:{s}', **{'w:w': '70', 'w:type': 'dxa'}))
            tcPr.append(mar)
            for p in c.paragraphs:
                p.paragraph_format.space_after = Pt(0); p.paragraph_format.space_before = Pt(0)
                p.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.CENTER if ri == 0 else WD_ALIGN_PARAGRAPH.LEFT
                for r in p.runs:
                    r.font.size = Pt(9)
                    if ri == 0: r.font.bold = True; r.font.color.rgb = RGBColor(255, 255, 255)
    t.rows[0]._tr.get_or_add_trPr().append(el('w:tblHeader'))

# ---- numbered captions: "Table N." above tables, "Figure N." below figures
nt = nf = 0
for p in d.paragraphs:
    sn = p.style.name
    if sn in ('Table Caption', 'Image Caption') and p.text.strip():
        if sn == 'Table Caption': nt += 1; label = f"Table {nt}. "
        else: nf += 1; label = f"Figure {nf}. "
        first = p.runs[0] if p.runs else p.add_run()
        r = OxmlElement('w:r'); first._r.addprevious(r)
        from docx.text.run import Run
        run = Run(r, p); run.text = label
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        for rr in p.runs: rr.font.italic = False; rr.font.size = Pt(10)
    if sn in ('Captioned Figure', 'Figure'):
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
for p in d.paragraphs:
    if p.text.strip() == '' and p._p.xpath('.//w:drawing'):
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER

# ---- "Contents" heading: not itself listed in the contents
for p in d.paragraphs:
    if p.style.name.lower().startswith('heading') and p.text.strip() == 'Contents':
        p.style = [s for s in d.styles if s.name == 'TOC Heading'][0]
        p.paragraph_format.space_before = Pt(14)
        for r in p.runs: r.font.size = Pt(16); r.font.bold = True; r.font.color.rgb = NAVY; r.font.name = "Times New Roman"
    if p.style.name.lower().startswith('heading 1') and p.text.strip() == 'Abstract':
        p.paragraph_format.page_break_before = True

# ---- title page, exactly as the presentation's front slide
body = d.element.body
first = body[0]
def tp(text, size=12, bold=False, before=0, after=2, color=None):
    p_el = OxmlElement('w:p'); first.addprevious(p_el)
    p = Paragraph(p_el, d._body)
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_before = Pt(before); p.paragraph_format.space_after = Pt(after)
    if text:
        r = p.add_run(text); r.font.size = Pt(size); r.font.bold = bold; r.font.name = "Times New Roman"
        if color: r.font.color.rgb = color
    return p
tp("Edge-Deployed Reinforcement Learning Based Tuning", 20, before=90, after=0)
tp("of PID Control", 20, after=18)
tp("By (Team Viper)", 13, after=6)
for name in ["Rishikesh Kallapally (2315007)", "Vivek Shankar (2315008)",
             "Manvendra Kushwaha (2315011)", "Ishita Shekhawat (2315012)"]:
    tp(name, 14, bold=True, after=2)
tp("Under the guidance of", 13, before=14, after=4)
tp("Dr. Shuprajhaa T.", 16, bold=True, after=14)
logo_p = tp("", after=14)
logo_p.add_run().add_picture(LOGO, width=Cm(3.2))
tp("In Partial Fulfillment of the Fourth year UG Project Work", 13, after=8)
tp("Department of Electronics & Instrumentation Engineering", 15, bold=True, after=2)
tp("NIT Silchar, Assam", 15, bold=True, after=2)

# ---- header (logo, right) and footer (page number, right), not on the title page
sec = d.sections[0]
sec.different_first_page_header_footer = True
hp = sec.header.paragraphs[0] if sec.header.paragraphs else sec.header.add_paragraph()
hp.alignment = WD_ALIGN_PARAGRAPH.RIGHT
hr = hp.add_run("Edge-Deployed RL Based Tuning of PID Control   ")
hr.font.size = Pt(8.5); hr.font.color.rgb = RGBColor(0x66, 0x66, 0x66); hr.font.name = "Times New Roman"
hp.add_run().add_picture(LOGO, width=Cm(0.9))
fp = sec.footer.paragraphs[0] if sec.footer.paragraphs else sec.footer.add_paragraph()
fp.alignment = WD_ALIGN_PARAGRAPH.RIGHT
r = fp.add_run(); r._r.append(el('w:fldChar', **{'w:fldCharType': 'begin'}))
r2 = fp.add_run(); it = el('w:instrText'); it.set(qn('xml:space'), 'preserve'); it.text = ' PAGE '; r2._r.append(it)
r3 = fp.add_run(); r3._r.append(el('w:fldChar', **{'w:fldCharType': 'end'}))
for rr in (r, r2, r3): rr.font.size = Pt(9)
d.save(sys.argv[2])
print("tables", nt, "figures", nf)
