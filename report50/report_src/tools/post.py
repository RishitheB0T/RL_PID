# raw.docx -> post.docx : page-numbered sections (cover none, front matter i, ii, ..., body 1, 2, ...),
# chapters on new pages, static contents / list of figures / list of tables with page numbers from pages.json,
# table and caption styling, equations centred, IEEE reference list.
import sys, json, re, copy, os
from docx import Document
from docx.shared import Pt, Cm, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_TAB_ALIGNMENT, WD_TAB_LEADER
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.text.paragraph import Paragraph
os.chdir(os.path.join(os.path.dirname(__file__), ".."))
d = Document(sys.argv[1])
meta = json.load(open("build_md/meta.json"))
pages = json.load(open("build_md/pages.json")) if os.path.exists("build_md/pages.json") else {}
def el(tag, **a):
    e = OxmlElement(tag)
    for k, v in a.items(): e.set(qn(k), v)
    return e
body = d.element.body
final_sp = body.find(qn("w:sectPr"))

# ---------- sections
for p in list(d.paragraphs):
    if "SECTIONBREAK_" in p.text:
        for r in p.runs: r.text = ""
        sp = p._p.pPr.find(qn("w:sectPr"))
        for tag in ("w:pgSz", "w:pgMar", "w:cols"):
            src = final_sp.find(qn(tag))
            if src is not None: sp.append(copy.deepcopy(src))
        p.paragraph_format.space_after = Pt(0); p.paragraph_format.line_spacing = 1.0
def page_numbers(section, fmt):
    sp = section._sectPr
    for old in sp.findall(qn("w:pgNumType")): sp.remove(old)
    if fmt: sp.append(el("w:pgNumType", **{"w:fmt": fmt, "w:start": "1"}))
    section.footer.is_linked_to_previous = False
    f = section.footer; fp = f.paragraphs[0] if f.paragraphs else f.add_paragraph()
    for r in fp.runs: r.text = ""
    if fmt:
        fp.alignment = WD_ALIGN_PARAGRAPH.CENTER
        r1 = fp.add_run(); r1._r.append(el("w:fldChar", **{"w:fldCharType": "begin"}))
        r2 = fp.add_run(); it = el("w:instrText"); it.set(qn("xml:space"), "preserve"); it.text = " PAGE "; r2._r.append(it)
        r3 = fp.add_run(); r3._r.append(el("w:fldChar", **{"w:fldCharType": "end"}))
        for r in (r1, r2, r3): r.font.size = Pt(12); r.font.name = "Times New Roman"
secs = d.sections
assert len(secs) == 3, len(secs)
page_numbers(secs[0], None); page_numbers(secs[1], "lowerRoman"); page_numbers(secs[2], "decimal")
for s in secs: s.header.is_linked_to_previous = False

# ---------- headings: every Heading 1 starts a new page, except the first one of a section
prev_break = True
for p in d.paragraphs:
    if p._p.pPr is not None and p._p.pPr.find(qn("w:sectPr")) is not None: prev_break = True; continue
    if p.style.name == "Heading 1":
        p.paragraph_format.page_break_before = not prev_break; prev_break = False
        for r in p.runs: r.font.underline = False
    elif p.text.strip() or p._p.xpath(".//w:drawing"):
        prev_break = False

# ---------- body text justified, captions, figures
for p in d.paragraphs:
    sn = p.style.name
    if sn in ("Body Text", "First Paragraph"): p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    if sn in ("Image Caption", "Table Caption") and p.runs:
        m = re.match(r"^((?:Fig\.|Table) \d+\.\d+:)", p.text)
        if m:
            r0 = p.runs[0]
            if r0.text.startswith(m.group(1)):
                rest = r0.text[len(m.group(1)):]; r0.text = m.group(1); r0.font.bold = True
                nr = copy.deepcopy(r0._r); r0._r.addnext(nr)
                from docx.text.run import Run
                rr = Run(nr, p); rr.text = rest; rr.font.bold = False
        for r in p.runs: r.font.italic = False
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        if sn == "Table Caption": p.paragraph_format.keep_with_next = True
    if p._p.xpath(".//w:drawing") and sn not in ("CoverLogo",):
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER; p.paragraph_format.keep_with_next = True
        p.paragraph_format.line_spacing = 1.0
    if p._p.xpath(".//m:oMathPara") or (p._p.xpath(".//m:oMath") and not p.text.strip()):
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
for fig in body.iter(qn("w:p")):
    pass

# ---------- tables: thin black grid, shaded bold header, 10.5 pt
for t in d.tables:
    t.alignment = WD_TABLE_ALIGNMENT.CENTER
    tp = t._tbl.tblPr
    for tag in ("w:tblBorders", "w:tblW", "w:tblCellMar", "w:tblStyle", "w:tblLook"):
        for o in tp.findall(qn(tag)): tp.remove(o)
    b = el("w:tblBorders")
    for side in ("top", "left", "bottom", "right", "insideH", "insideV"):
        b.append(el(f"w:{side}", **{"w:val": "single", "w:sz": "4", "w:space": "0", "w:color": "000000"}))
    tp.append(b); tp.append(el("w:tblW", **{"w:w": "5000", "w:type": "pct"}))
    mar = el("w:tblCellMar")
    for s_, w in (("top", "20"), ("bottom", "20"), ("left", "70"), ("right", "70")): mar.append(el(f"w:{s_}", **{"w:w": w, "w:type": "dxa"}))
    tp.append(mar)
    for ri, row in enumerate(t.rows):
        row._tr.get_or_add_trPr().append(el("w:cantSplit"))
        for c in row.cells:
            tcPr = c._tc.get_or_add_tcPr()
            for o in tcPr.findall(qn("w:shd")): tcPr.remove(o)
            if ri == 0: tcPr.append(el("w:shd", **{"w:val": "clear", "w:color": "auto", "w:fill": "D9D9D9"}))
            tcPr.append(el("w:vAlign", **{"w:val": "center"}))
            for p in c.paragraphs:
                pf = p.paragraph_format; pf.space_after = Pt(1); pf.space_before = Pt(1); pf.line_spacing = 1.1
                if len(t.rows) <= 15 and ri < len(t.rows) - 1: pf.keep_with_next = True
                pf.alignment = WD_ALIGN_PARAGRAPH.CENTER if ri == 0 else WD_ALIGN_PARAGRAPH.LEFT
                for r in p.runs:
                    r.font.size = Pt(10.5); r.font.name = "Times New Roman"
                    if ri == 0: r.font.bold = True
    t.rows[0]._tr.get_or_add_trPr().append(el("w:tblHeader"))
    nxt = t._tbl.getnext()
    if nxt is not None and nxt.tag == qn("w:p"):
        Paragraph(nxt, d._body).paragraph_format.space_before = Pt(10)

# ---------- references: hanging numbers
inref = False
for p in d.paragraphs:
    if p.style.name.startswith("Heading"): inref = p.text.strip() == "References"; continue
    if inref and re.match(r"^\[\d+\] ", p.text):
        pf = p.paragraph_format; pf.left_indent = Cm(1.0); pf.first_line_indent = Cm(-1.0)
        pf.space_after = Pt(4); pf.line_spacing = 1.15; p.alignment = WD_ALIGN_PARAGRAPH.LEFT
        pf.tab_stops.add_tab_stop(Cm(1.0))
        r0 = p.runs[0]; mm = re.match(r"^(\[\d+\]) ", r0.text)
        if mm: r0.text = mm.group(1) + "\t" + r0.text[mm.end():]

# ---------- placeholders
sec = d.sections[2]; TW = sec.page_width - sec.left_margin - sec.right_margin
def roman(n):
    out = "";
    for v, s in ((10, "x"), (9, "ix"), (5, "v"), (4, "iv"), (1, "i")):
        while n >= v: out += s; n -= v
    return out
def line(anchor, text, page, indent=0.0, bold=False, before=0):
    p_el = OxmlElement("w:p"); anchor.addprevious(p_el); p = Paragraph(p_el, d._body)
    p.style = [s for s in d.styles if s.name == "Compact"][0]
    pf = p.paragraph_format; pf.left_indent = Cm(indent); pf.first_line_indent = Cm(0)
    pf.tab_stops.add_tab_stop(TW, WD_TAB_ALIGNMENT.RIGHT, WD_TAB_LEADER.DOTS)
    pf.space_after = Pt(3); pf.space_before = Pt(before); pf.line_spacing = 1.15
    pf.right_indent = Cm(0)
    r = p.add_run(f"{text}\t{page}"); r.font.bold = bold; r.font.size = Pt(12)
    return p
def short(cap):
    cap = re.sub(r"\s*\[@[^\]]+\]", "", cap); cap = re.sub(r"\s*\[\d+\](–\[\d+\])?", "", cap)
    cap = re.sub(r"\*", "", cap); cap = re.sub(r"\s*\(\s*\)", "", cap)
    cut = re.split(r"(?<=[a-z0-9\)])\. |: (?=[a-z(A-Z])| \((?=[a-z0-9])|, one | \(each| \(lower| \(output| \(reference", cap)[0].strip()
    if len(cut) > 78: cut = cut[:75].rsplit(" ", 1)[0].rstrip(",;:") + " …"
    return cut
def pg(key): return pages.get(key, "00")
items = meta["items"]
for p in list(d.paragraphs):
    t = p.text.strip()
    if t == "PLACEHOLDER_TOC":
        for kind, n, text in items:
            if kind == "front" and text != "Table of Contents":
                line(p._p, text, pg("H:" + text), bold=True)
            elif kind == "h1": line(p._p, text, pg("H:" + text), bold=True, before=8)
            elif kind == "h2": line(p._p, text, pg("H:" + text), indent=0.8)
            elif kind == "h3": line(p._p, text, pg("H:" + text), indent=1.8)
            elif kind == "back": line(p._p, text, pg("H:" + text), bold=True, before=8)
        p._p.getparent().remove(p._p)
    elif t in ("PLACEHOLDER_LOF", "PLACEHOLDER_LOT"):
        k = "fig" if t.endswith("LOF") else "tbl"
        for kind, n, text in items:
            if kind == k:
                q = line(p._p, f"{n}\t{short(text)}", pg(("F:" if k == "fig" else "T:") + n), indent=1.4)
                q.paragraph_format.first_line_indent = Cm(-1.4)
                q.paragraph_format.tab_stops.add_tab_stop(Cm(0), WD_TAB_ALIGNMENT.LEFT)
        p._p.getparent().remove(p._p)
    elif t == "PLACEHOLDER_SIGNATURES":
        for name in ["Rishikesh Kallapally (2315007)", "Vivek Shankar (2315008)", "Manvendra Kushwaha (2315011)", "Ishita Shekhawat (2315012)"]:
            q = line(p._p, "", "", before=20); q.paragraph_format.tab_stops.clear_all()
            q.runs[0].text = f"Signature: ______________________\t{name}"
            q.paragraph_format.tab_stops.add_tab_stop(TW, WD_TAB_ALIGNMENT.RIGHT)
        p._p.getparent().remove(p._p)
    elif t == "PLACEHOLDER_SUPERVISOR":
        for i, s_ in enumerate(["", "", "(Signature of the Supervisor)", "Dr. Shuprajhaa T.", "Assistant Professor",
                                "Department of Electronics & Instrumentation Engineering", "National Institute of Technology Silchar"]):
            q = line(p._p, "", "", before=6 if i else 30); q.paragraph_format.tab_stops.clear_all()
            q.runs[0].text = s_; q.alignment = WD_ALIGN_PARAGRAPH.RIGHT; q.runs[0].font.bold = i == 3
        q = line(p._p, "", "", before=24); q.paragraph_format.tab_stops.clear_all(); q.runs[0].text = "Date:"
        q = line(p._p, "", "", before=4); q.paragraph_format.tab_stops.clear_all(); q.runs[0].text = "Place: Silchar"
        p._p.getparent().remove(p._p)


# ---------- display equations: image centred at a centre tab, number "(c.n)" at the right margin
for p in d.paragraphs:
    m = re.search(r"⟦EQN([\d.]+)⟧", p.text)
    if not m: continue
    for r in p.runs:
        if "⟦EQN" in r.text: r.text = re.sub(r"\s*⟦EQN[\d.]+⟧", "", r.text)
    pf = p.paragraph_format; p.alignment = WD_ALIGN_PARAGRAPH.LEFT; pf.keep_with_next = False
    pf.tab_stops.add_tab_stop(int(TW / 2), WD_TAB_ALIGNMENT.CENTER)
    pf.tab_stops.add_tab_stop(int(TW), WD_TAB_ALIGNMENT.RIGHT)
    pf.space_before = Pt(4); pf.space_after = Pt(8); pf.first_line_indent = 0; pf.line_spacing = 1.0
    first = p.runs[0]; tr = OxmlElement("w:r"); first._r.addprevious(tr); tr.append(OxmlElement("w:tab"))
    nr = p.add_run(); nr._r.append(OxmlElement("w:tab")); t = p.add_run(f"({m.group(1)})"); t.font.size = Pt(12)
    ext = p._p.xpath(".//wp:extent")
    if ext:
        hpt = int(ext[0].get("cy")) / 12700
        t._r.get_or_add_rPr().append(el("w:position", **{"w:val": str(max(0, int(hpt - 9)))}))

# ---------- cover pages: no extra space around section break, logo paragraph
for p in d.paragraphs:
    if p.style.name.startswith("Cover"):
        p.paragraph_format.keep_with_next = False; p.paragraph_format.line_spacing = 1.0
d.save(sys.argv[2]); print("post ok", "pages known" if pages else "first pass")
