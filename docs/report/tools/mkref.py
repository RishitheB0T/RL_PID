from docx import Document
from docx.shared import Pt, RGBColor, Cm
from docx.enum.text import WD_ALIGN_PARAGRAPH
d = Document("ref_default.docx")
NAVY = RGBColor(0x1F,0x3A,0x5F); ACC = RGBColor(0x2E,0x75,0xB6)
st0 = d.styles
class _S:
    def __getitem__(self,k): return [s for s in st0 if s.name==k][0]
    def __iter__(self): return iter(st0)
st = _S()
def font(s, name="Calibri", size=None, bold=None, color=None, italic=None):
    f = s.font; f.name = name
    rpr = s.element.get_or_add_rPr(); rf = rpr.find('{http://schemas.openxmlformats.org/wordprocessingml/2006/main}rFonts')
    if rf is None:
        from docx.oxml import OxmlElement; rf = OxmlElement('w:rFonts'); rpr.append(rf)
    from docx.oxml.ns import qn
    for a in ("w:ascii","w:hAnsi","w:cs","w:eastAsia"): rf.set(qn(a), name)
    for a in ("w:asciiTheme","w:hAnsiTheme","w:cstheme","w:eastAsiaTheme"):
        if rf.get(qn(a)) is not None: del rf.attrib[qn(a)]
    if size: f.size = Pt(size)
    if bold is not None: f.bold = bold
    if italic is not None: f.italic = italic
    if color is not None: f.color.rgb = color
for n in ["Normal","Body Text","First Paragraph","Compact"]:
    if n in [s.name for s in st]:
        s = st[n]; font(s, size=10.5)
        pf = s.paragraph_format; pf.space_after = Pt(4); pf.line_spacing = 1.08
        if n in ("Body Text","First Paragraph"): pf.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
font(st["Title"], size=26, bold=True, color=NAVY)
font(st["Subtitle"], size=14, color=ACC, italic=False)
font(st["Author"], size=13, bold=True, color=NAVY)
font(st["Date"], size=11, color=RGBColor(0x55,0x55,0x55))
for lvl,size,col,before,after in [(1,15,NAVY,14,6),(2,12.5,ACC,9,3),(3,11,NAVY,6,2)]:
    s = st[f"Heading {lvl}"]; font(s, size=size, bold=True, color=col)
    pf = s.paragraph_format; pf.space_before = Pt(before); pf.space_after = Pt(after); pf.keep_with_next = True
for n in ["Image Caption","Table Caption","Caption"]:
    if n in [s.name for s in st]: font(st[n], size=9, italic=True, color=RGBColor(0x44,0x44,0x44))
if "Source Code" in [s.name for s in st]: pass
sec = d.sections[0]
sec.page_height = Cm(29.7); sec.page_width = Cm(21.0)
for m in ("left_margin","right_margin"): setattr(sec, m, Cm(2.0))
sec.top_margin = Cm(1.8); sec.bottom_margin = Cm(1.8)
d.save("reference.docx")
# compact table of contents
from docx.enum.style import WD_STYLE_TYPE
d = Document("reference.docx")
for name, ind in (("toc 1", 0), ("toc 2", 0.4)):
    try: s = d.styles.add_style(name, WD_STYLE_TYPE.PARAGRAPH)
    except Exception: s = [x for x in d.styles if x.name.lower()==name][0]
    s.font.size = Pt(9.5); s.font.name = "Calibri"
    pf = s.paragraph_format; pf.space_before = Pt(0); pf.space_after = Pt(0); pf.line_spacing = 1.0; pf.left_indent = Cm(ind)
    if name == "toc 1": s.font.bold = True
d.save("reference.docx")
