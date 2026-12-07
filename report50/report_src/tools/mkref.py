# reference.docx for pandoc: Times New Roman 12, 1.5 line spacing, A4, college heading styles, cover styles.
import subprocess
from docx import Document
from docx.shared import Pt, Cm, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.style import WD_STYLE_TYPE
from docx.oxml.ns import qn
subprocess.run("pandoc -o /tmp/ref0.docx --print-default-data-file reference.docx", shell=True, check=True)
d = Document("/tmp/ref0.docx")
STY = {x.name: x for x in d.styles}
TNR = "Times New Roman"
def font(st, size=None, bold=None, italic=None, color=RGBColor(0, 0, 0)):
    f = st.font; f.name = TNR
    rpr = st.element.get_or_add_rPr(); rf = rpr.find(qn("w:rFonts"))
    if rf is None: rf = rpr.makeelement(qn("w:rFonts"), {}); rpr.append(rf)
    for a in ("w:ascii", "w:hAnsi", "w:cs", "w:eastAsia"): rf.set(qn(a), TNR)
    for a in ("w:asciiTheme", "w:hAnsiTheme", "w:cstheme", "w:eastAsiaTheme"):
        if rf.get(qn(a)) is not None: del rf.attrib[qn(a)]
    if size: f.size = Pt(size)
    if bold is not None: f.bold = bold
    if italic is not None: f.italic = italic
    if color is not None: f.color.rgb = color
for name in ["Normal", "Body Text", "First Paragraph", "Compact", "Block Text"]:
    st = STY.get(name)
    if st is None: continue
    font(st, 12); pf = st.paragraph_format
    pf.line_spacing = 1.5; pf.space_after = Pt(6); pf.space_before = Pt(0)
    if name in ("Body Text", "First Paragraph"): pf.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
STY["Compact"].paragraph_format.space_after = Pt(2)
H = {"Heading 1": (16, WD_ALIGN_PARAGRAPH.CENTER, 0, 18), "Heading 2": (14, WD_ALIGN_PARAGRAPH.LEFT, 14, 6),
     "Heading 3": (12, WD_ALIGN_PARAGRAPH.LEFT, 10, 4)}
for name, (sz, al, bef, aft) in H.items():
    st = STY[name]; font(st, sz, True, False)
    pf = st.paragraph_format; pf.alignment = al; pf.space_before = Pt(bef); pf.space_after = Pt(aft)
    pf.line_spacing = 1.15; pf.keep_with_next = True
for name in ["Image Caption", "Table Caption", "Caption"]:
    st = STY.get(name)
    if st is None: continue
    font(st, 11, False, False); pf = st.paragraph_format; pf.alignment = WD_ALIGN_PARAGRAPH.CENTER
    pf.space_before = Pt(4); pf.space_after = Pt(10); pf.line_spacing = 1.15
for name in ["Source Code", "Verbatim Char"]:
    if name in STY: font(STY[name], 10)
covers = {"Cover36": (36, True, False, 0, 6), "Cover20": (20, True, False, 0, 12), "CoverTitle": (36, True, False, 4, 10),
          "CoverTitle2": (22, True, False, 20, 30), "Cover16": (16, False, False, 0, 8), "Cover14B": (14, True, False, 0, 2),
          "Cover14I": (14, False, True, 8, 2), "Cover14BI": (14, True, True, 0, 2), "Cover16B": (16, True, False, 0, 6),
          "Cover18B": (18, True, False, 0, 6), "CoverLogo": (12, False, False, 14, 14), "SignRight": (12, True, False, 18, 0)}
for name, (sz, b, i, bef, aft) in covers.items():
    st = d.styles.add_style(name, WD_STYLE_TYPE.PARAGRAPH); st.base_style = STY["Normal"]
    font(st, sz, b, i); pf = st.paragraph_format
    pf.alignment = WD_ALIGN_PARAGRAPH.RIGHT if name == "SignRight" else WD_ALIGN_PARAGRAPH.CENTER
    pf.space_before = Pt(bef); pf.space_after = Pt(aft); pf.line_spacing = 1.0 if name == "CoverTitle" else 1.15
s = d.sections[0]
s.page_width, s.page_height = Cm(21.0), Cm(29.7)
s.left_margin, s.right_margin, s.top_margin, s.bottom_margin = Cm(3.0), Cm(2.0), Cm(2.5), Cm(2.5)
d.save("reference.docx"); print("reference.docx ok")
