import uno, sys, time, subprocess, os
from com.sun.star.beans import PropertyValue
def pv(n,v):
    p=PropertyValue(); p.Name=n; p.Value=v; return p
proc = subprocess.Popen(["soffice","--headless","--invisible","--norestore",
  "--accept=socket,host=localhost,port=2002;urp;"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
local = uno.getComponentContext()
res = local.ServiceManager.createInstanceWithContext("com.sun.star.bridge.UnoUrlResolver", local)
for i in range(60):
    try:
        ctx = res.resolve("uno:socket,host=localhost,port=2002;urp;StarOffice.ComponentContext"); break
    except Exception: time.sleep(1)
desk = ctx.ServiceManager.createInstanceWithContext("com.sun.star.frame.Desktop", ctx)
src, outdocx, outpdf = [os.path.abspath(a) for a in sys.argv[1:4]]
doc = desk.loadComponentFromURL(uno.systemPathToFileUrl(src), "_blank", 0, (pv("Hidden",True),))
idx = doc.getDocumentIndexes(); print("indexes:", idx.getCount())
for _ in range(2):
    for i in range(idx.getCount()): idx.getByIndex(i).update()
    doc.refresh()
doc.storeToURL(uno.systemPathToFileUrl(outdocx), (pv("FilterName","MS Word 2007 XML"),))
doc.storeToURL(uno.systemPathToFileUrl(outpdf), (pv("FilterName","writer_pdf_Export"),))
doc.close(True)
try: desk.terminate()
except Exception: pass
proc.wait(timeout=30)
