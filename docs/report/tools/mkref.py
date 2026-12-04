# Builds reference.docx (the Word styles pandoc uses): A4, Times New Roman 12 pt,
# roomy line spacing, navy headings, every chapter on a new page.
import sys, subprocess
from docx import Document
from docx.shared import Pt, RGBColor, Cm
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.style import WD_STYLE_TYPE
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
pandoc = sys.argv[1] if len(sys.argv) > 1 else "pandoc"
subprocess.run([pandoc, "-o", "ref_default.docx", "--print-default-data-file", "reference.docx"], check=True)
d = Document("ref_default.docx")
NAVY = RGBColor(0x1F, 0x38, 0x64)
def S(name):
    for s in d.styles:
        if s.name == name: return s
    return d.styles.add_style(name, WD_STYLE_TYPE.PARAGRAPH)
def font(s, size=None, bold=None, color=None, italic=None, name="Times New Roman"):
    f = s.font; f.name = name
    rpr = s.element.get_or_add_rPr(); rf = rpr.find(qn('w:rFonts'))
    if rf is None: rf = OxmlElement('w:rFonts'); rpr.append(rf)
    for a in ("w:ascii", "w:hAnsi", "w:cs", "w:eastAsia"): rf.set(qn(a), name)
    for a in ("w:asciiTheme", "w:hAnsiTheme", "w:cstheme", "w:eastAsiaTheme"):
        if rf.get(qn(a)) is not None: del rf.attrib[qn(a)]
    if size: f.size = Pt(size)
    if bold is not None: f.bold = bold
    if italic is not None: f.italic = italic
    if color is not None: f.color.rgb = color
for n in ["Normal", "Body Text", "First Paragraph", "Compact"]:
    s = S(n); font(s, size=12)
    pf = s.paragraph_format; pf.line_spacing = 1.3
    pf.space_before = Pt(0); pf.space_after = Pt(4 if n == "Compact" else 9)
    if n in ("Body Text", "First Paragraph"): pf.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
for lvl, size, before, after in [(1, 18, 0, 20), (2, 14, 20, 8), (3, 12.5, 16, 6), (4, 12, 12, 4)]:
    s = S(f"Heading {lvl}"); font(s, size=size, bold=True, color=NAVY, italic=(lvl == 4))
    pf = s.paragraph_format; pf.space_before = Pt(before); pf.space_after = Pt(after)
    pf.keep_with_next = True; pf.line_spacing = 1.15
    if lvl == 1: pf.page_break_before = True
for n in ["Image Caption", "Table Caption", "Caption"]:
    s = S(n); font(s, size=10.5, italic=False, color=RGBColor(0x26, 0x26, 0x26))
    pf = s.paragraph_format; pf.alignment = WD_ALIGN_PARAGRAPH.CENTER; pf.line_spacing = 1.15
s = S("Table Caption"); s.paragraph_format.space_before = Pt(14); s.paragraph_format.space_after = Pt(6); s.paragraph_format.keep_with_next = True
s = S("Image Caption"); s.paragraph_format.space_before = Pt(2); s.paragraph_format.space_after = Pt(16)
for n in ["Captioned Figure", "Figure"]:
    s = S(n); s.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.CENTER
    s.paragraph_format.space_before = Pt(12); s.paragraph_format.space_after = Pt(2); s.paragraph_format.keep_with_next = True
for name, ind, bold, before in (("toc 1", 0, True, 8), ("toc 2", 0.6, False, 2)):
    s = S(name); font(s, size=11.5, bold=bold)
    pf = s.paragraph_format; pf.space_before = Pt(before); pf.space_after = Pt(2); pf.line_spacing = 1.15; pf.left_indent = Cm(ind)
s = S("TOC Heading"); font(s, size=18, bold=True, color=NAVY)
s.paragraph_format.page_break_before = True; s.paragraph_format.space_after = Pt(16)
sec = d.sections[0]
sec.page_height = Cm(29.7); sec.page_width = Cm(21.0)
sec.left_margin = Cm(3.0); sec.right_margin = Cm(2.5)
sec.top_margin = Cm(2.5); sec.bottom_margin = Cm(2.3)
sec.header_distance = Cm(1.1); sec.footer_distance = Cm(1.1)
d.save("reference.docx")
print("reference ok")
