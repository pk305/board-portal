import asyncio, sys
from pathlib import Path
from playwright.async_api import async_playwright
from pypdf import PdfReader, PdfWriter
OUT = Path("/var/www/board-portal/docs/pdf-build/build")
DOCS = {1: "Project Scope and Objectives", 2: "Project Modules", 3: "System Workflow", 4: "System Architecture", 5: "Technology Stack", 6: "Implementation Plan"}
N = int(sys.argv[1]) if len(sys.argv) > 1 else 1
SUB = DOCS[N]
async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(channel="chrome")
        pg = await b.new_page()
        await pg.goto(f"file://{OUT}/cover.html"); await pg.wait_for_timeout(500)
        await pg.pdf(path=str(OUT/"cover.pdf"), format="A4", print_background=True, margin={"top":"0","bottom":"0","left":"0","right":"0"})
        await pg.goto(f"file://{OUT}/body.html"); await pg.wait_for_timeout(800)
        await pg.wait_for_function("window.__diagramsDone !== false", timeout=60000)  # Mermaid diagrams drawn
        await pg.pdf(path=str(OUT/"body.pdf"), format="A4", print_background=True, display_header_footer=True, scale=174/192,
                     header_template=(OUT/"hdr.html").read_text(), footer_template=(OUT/"ftr.html").read_text(),
                     margin={"top":"24mm","bottom":"18mm","left":"18mm","right":"18mm"})
        await b.close()
    w = PdfWriter()
    for f in ("cover.pdf", "body.pdf"):
        for page in PdfReader(OUT/f).pages: w.add_page(page)
    w.add_metadata({"/Title": f"Board Portal — {SUB}", "/Author": "Acentria Group", "/Subject": f"Project documentation {N} of 6", "/Keywords": f"ACG-ICT-BP-{N:02d}"})
    dest = Path(f"/var/www/board-portal/docs/pdf/Board Portal - {N:02d} {SUB}.pdf")
    with open(dest, "wb") as fh: w.write(fh)
    print("pages:", len(w.pages))
asyncio.run(main())
