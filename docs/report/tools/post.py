import sys
from docx import Document
from docx.shared import Pt, RGBColor, Cm, Emu
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
d = Document(sys.argv[1])
NAVY="1F3A5F"
def el(tag, **attrs):
    e = OxmlElement(tag)
    for k,v in attrs.items(): e.set(qn(k), v)
    return e
# tables
for t in d.tables:
    t.alignment = WD_TABLE_ALIGNMENT.CENTER
    tblPr = t._tbl.tblPr
    for old in tblPr.findall(qn('w:tblBorders')): tblPr.remove(old)
    b = el('w:tblBorders')
    for side in ('top','left','bottom','right','insideH','insideV'):
        b.append(el(f'w:{side}', **{'w:val':'single','w:sz':'4','w:space':'0','w:color':'A6B8CC'}))
    tblPr.append(b)
    # full width
    for old in tblPr.findall(qn('w:tblW')): tblPr.remove(old)
    tblPr.append(el('w:tblW', **{'w:w':'5000','w:type':'pct'}))
    for ri,row in enumerate(t.rows):
        for c in row.cells:
            tcPr = c._tc.get_or_add_tcPr()
            if ri == 0:
                tcPr.append(el('w:shd', **{'w:val':'clear','w:color':'auto','w:fill':NAVY}))
            elif ri % 2 == 0:
                tcPr.append(el('w:shd', **{'w:val':'clear','w:color':'auto','w:fill':'F2F6FB'}))
            mar = el('w:tcMar')
            for s in ('top','bottom'): mar.append(el(f'w:{s}', **{'w:w':'15','w:type':'dxa'}))
            for s in ('left','right'): mar.append(el(f'w:{s}', **{'w:w':'80','w:type':'dxa'}))
            tcPr.append(mar)
            for p in c.paragraphs:
                p.paragraph_format.space_after = Pt(0); p.paragraph_format.space_before = Pt(0)
                p.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.LEFT
                for r in p.runs:
                    r.font.size = Pt(8.5)
                    if ri == 0: r.font.bold = True; r.font.color.rgb = RGBColor(255,255,255)
    # repeat header row
    trPr = t.rows[0]._tr.get_or_add_trPr(); trPr.append(el('w:tblHeader'))
# Contents heading -> not in TOC
for p in d.paragraphs:
    if p.style.name.lower().startswith('heading') and p.text.strip() == 'Contents':
        p.style = [s for s in d.styles if s.name == 'TOC Heading'][0]
        p.paragraph_format.page_break_before = False
        p.paragraph_format.space_before = Pt(14)
        for r in p.runs: r.font.size = Pt(15); r.font.bold = True; r.font.color.rgb = RGBColor(0x1F,0x3A,0x5F)
# title page: center + extra lines
paras = d.paragraphs
title = next(p for p in paras if p.style.name == 'Title')
title.paragraph_format.space_before = Pt(120)
date = next(p for p in paras if p.style.name == 'Date')
extra = ["", "Submitted in partial fulfilment of the requirements for the degree of",
         "Bachelor of Technology in Electronics and Instrumentation Engineering", "",
         "Under the guidance of: [Guide's name]", "[Department], [College name]", "Roll number: [Roll number]"]
anchor = date
for line in reversed(extra):
    np_ = OxmlElement('w:p'); date._p.addnext(np_)
from docx.text.paragraph import Paragraph
cur = date._p.getnext()
for line in extra:
    para = Paragraph(cur, date._parent)
    para.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = para.add_run(line); r.font.size = Pt(11); r.font.color.rgb = RGBColor(0x33,0x33,0x33)
    cur = cur.getnext()
for p in paras:
    if p.style.name in ('Title','Subtitle','Author','Date'): p.alignment = WD_ALIGN_PARAGRAPH.CENTER
# image captions centered, figures centered
for p in d.paragraphs:
    if p.style.name in ('Captioned Figure','Figure','Image Caption'):
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
for p in d.paragraphs:
    if p.text.strip()=='' and p._p.xpath('.//w:drawing'):
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
for p in d.paragraphs:
    if p.style.name.lower().startswith('heading 1') and p.text.strip() in ('Abstract',):
        p.paragraph_format.page_break_before = True
# footer page numbers
sec = d.sections[0]
fp = sec.footer.paragraphs[0] if sec.footer.paragraphs else sec.footer.add_paragraph()
fp.alignment = WD_ALIGN_PARAGRAPH.CENTER
r = fp.add_run(); r._r.append(el('w:fldChar', **{'w:fldCharType':'begin'}))
r2 = fp.add_run(); it = el('w:instrText'); it.set(qn('xml:space'),'preserve'); it.text = ' PAGE '; r2._r.append(it)
r3 = fp.add_run(); r3._r.append(el('w:fldChar', **{'w:fldCharType':'end'}))
for rr in (r,r2,r3): rr.font.size = Pt(9)
hp = sec.header.paragraphs[0] if sec.header.paragraphs else sec.header.add_paragraph()
hp.alignment = WD_ALIGN_PARAGRAPH.RIGHT
hr = hp.add_run("RL-tuned PID control of unstable processes"); hr.font.size = Pt(8.5); hr.font.color.rgb = RGBColor(0x88,0x88,0x88)
sec.different_first_page_header_footer = True
d.save(sys.argv[2])
