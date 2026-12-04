# Windows build of the report: Markdown -> Word -> PDF, using pandoc (pypandoc_binary) and MS Word.
# Run from docs/report:  python tools/build_win.py
import os, subprocess, sys, shutil
import pypandoc
HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); os.chdir(HERE)
PANDOC = pypandoc.get_pandoc_path()
env = dict(os.environ, PYTHONUTF8="1")
py = sys.executable
subprocess.run([py, "tools/figs.py"], check=True, env=env)
subprocess.run([py, "tools/mkref.py", PANDOC], check=True, env=env)
subprocess.run([py, "tools/eqs.py"], check=True, env=env)
src = [f"build_md/{f}" for f in ["01_front.md", "02_intro.md", "03_processes.md", "05_design.md", "06_results.md",
                                 "07_pendulum.md", "08_embedded.md", "09_showcase.md", "10_end.md"]]
subprocess.run([PANDOC, *src, "-f", "markdown+pipe_tables+implicit_figures+superscript+subscript",
                "--resource-path=.;build_md", "--number-sections", "--reference-doc=reference.docx", "-o", "raw.docx"], check=True)
subprocess.run([py, "tools/post.py", "raw.docx", "post.docx"], check=True, env=env)
import win32com.client
shutil.copy("post.docx", "FYP_Report_RL_PID.docx")
word = win32com.client.DispatchEx("Word.Application"); word.Visible = False; word.DisplayAlerts = 0
try:
    doc = word.Documents.Open(os.path.abspath("FYP_Report_RL_PID.docx"), False, False, False)
    for _ in range(2):
        for toc in doc.TablesOfContents: toc.Update()
    doc.ExportAsFixedFormat(os.path.abspath("FYP_Report_RL_PID.pdf"), 17)
    print("pages:", doc.ComputeStatistics(2))
    doc.Save()   # Save, not SaveAs: SaveAs on a compatibility-mode file waits on a hidden dialog
    doc.Close(False)
finally:
    word.Quit()
for f in ("raw.docx", "post.docx", "ref_default.docx"):
    if os.path.exists(f): os.remove(f)
print("built FYP_Report_RL_PID.docx and .pdf")
