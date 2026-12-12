import base64, re, markdown, html, sys
from pathlib import Path
ROOT = Path("/var/www/board-portal/docs"); OUT = ROOT / "pdf-build/build"
K = Path("/home/ken/Downloads/Acentria Group Branding 1/Acentria Group Branding")
FONTS = Path("/home/ken/.local/share/fonts")
def b64(p, mime): return f"data:{mime};base64," + base64.b64encode(Path(p).read_bytes()).decode()
LOGO_K = b64(K/"RGB - online usage/SVG/Logo 1 Acentria Group red and black.svg", "image/svg+xml")
A_ART  = b64(K/"Acentria Brand Pictures/A graphic red.svg", "image/svg+xml")
APTOS = [("Aptos",400,"normal","Aptos"),("Aptos",400,"italic","Aptos-Italic"),("Aptos",600,"normal","Aptos-SemiBold"),("Aptos",600,"italic","Aptos-SemiBold-Italic"),
         ("Aptos",700,"normal","Aptos-Bold"),("Aptos",700,"italic","Aptos-Bold-Italic"),("Aptos Display",400,"normal","Aptos-Display"),("Aptos Display",700,"normal","Aptos-Display-Bold")]
fontface = "\n".join(f"@font-face{{font-family:'{f}';font-weight:{w};font-style:{st};src:url('file://{FONTS}/{n}.ttf') format('truetype')}}" for f,w,st,n in APTOS)

DOCS = {1: "Project Scope and Objectives", 2: "Project Modules", 3: "System Workflow", 4: "System Architecture", 5: "Technology Stack", 6: "Implementation Plan"}
N = int(sys.argv[1]) if len(sys.argv) > 1 else 1
TITLE = "Board Portal"; SUB = DOCS[N]
META = [("Prepared by","Kennedy Mwanzi Peter<em>Software Developer</em>"),("Date","11 December 2026"),("Classification","Internal")]

# ---------- parse doc ----------
md = (ROOT/"md"/f"{N:02d} {SUB}.md").read_text()
md = re.sub(r"^# .*\n+", "", md, count=1)
md = re.sub(rf"^Acentria Group · Document {N} of 6.*\n+", "", md, count=1, flags=re.M)
parts = re.split(r"^## (.+)$", md, flags=re.M)[1:]
sections = [(parts[i].strip(), parts[i+1].strip()) for i in range(0, len(parts), 2)]

MERMAID = ROOT / "pdf-build/vendor/mermaid.min.js"  # Mermaid 11, drawn to SVG in the page before printing
def diagrams(body):
    return re.sub(r"```mermaid\n(.*?)```", lambda m: f'\n<div class="diagram"><pre class="mermaid">{html.escape(m.group(1))}</pre></div>\n', body, flags=re.S)

def render(body, title):
    h = markdown.markdown(diagrams(body), extensions=["tables"])
    h = h.replace("<table>", '<table class="sign">' if title=="Document control" and "Signature" in body else "<table>", 1) if False else h
    # numeric-looking cells: tabular figures, no wrap
    h = re.sub(r"<td>(\s*(?:\d+(?:\.\d+)?%?|O\d|R\d|[GSW]\d|(?:W|A)?D\d|P\d|MC(?:-R)?\d+|M\d\d(?:-R\d+)?)\s*)</td>", r'<td class="num">\1</td>', h)
    # first paragraph = lead
    h = h.replace("<p>", '<p class="lead">', 1) if h.lstrip().startswith("<p>") else h
    # callouts
    h = re.sub(r"<p>(<strong>(?:Decision requested|Change control\.|Approval of this document\.)[^<]*</strong>.*?)</p>", r'<div class="callout"><p>\1</p></div>', h, flags=re.S)
    return h

body_html = []
toc = []
for i, (t, b) in enumerate(sections, 1):
    num = f"{i:02d}"
    toc.append((num, t))
    body_html.append(f'<section><div class="kicker n">{num}</div><h2>{html.escape(t)}</h2>{render(b, t)}</section>')

CSS_BASE = fontface + """
@page{size:A4;margin:0}
*{box-sizing:border-box}
html,body{margin:0;padding:0;font-family:Aptos,Arial,Helvetica,sans-serif;color:#1A1A1A;-webkit-print-color-adjust:exact;print-color-adjust:exact}
"""

# ---------- cover ----------
cover = f"""<!doctype html><html><head><meta charset="utf-8"><style>{CSS_BASE}
.page{{position:relative;width:210mm;height:297mm;background:#fff;overflow:hidden;color:#1A1A1A}}
.art{{position:absolute;right:-48mm;top:30mm;height:190mm;opacity:.08}}
.logo{{position:absolute;left:18mm;top:20mm;width:62mm}}
.block{{position:absolute;left:18mm;bottom:62mm;width:130mm}}
.eyebrow{{color:#FF1A1A;font-size:9pt;font-weight:800;letter-spacing:.18em;text-transform:uppercase}}
h1{{font-family:'Aptos Display',Aptos,sans-serif;font-size:42pt;line-height:1.02;font-weight:800;letter-spacing:-.02em;margin:5mm 0 0}}
.sub{{color:#4D4D4D;font-size:17pt;font-weight:500;margin-top:4mm}}
.bar{{width:22mm;height:3pt;background:#D11F3E;margin-top:8mm}}
.foot{{position:absolute;left:18mm;right:18mm;bottom:18mm;border-top:.6pt solid #E5E5E5;padding-top:5mm;display:grid;grid-template-columns:1.3fr 1fr .8fr;gap:6mm}}
.foot span{{display:block;color:#808080;font-size:7pt;letter-spacing:.12em;text-transform:uppercase;font-weight:700}}
.foot b{{display:block;color:#1A1A1A;font-size:8.5pt;font-weight:600;margin-top:1.5mm}}
.foot em{{display:block;font-style:normal;font-weight:400;color:#4D4D4D;margin-top:.8mm}}
</style></head><body><div class="page">
<img class="art" src="{A_ART}"><img class="logo" src="{LOGO_K}">
<div class="block"><div class="eyebrow">Project documentation · {N} of 6</div><h1>{TITLE}</h1><div class="sub">{SUB}</div><div class="bar"></div></div>
<div class="foot">{''.join(f'<div><span>{k}</span><b>{v}</b></div>' for k,v in META)}</div>
</div></body></html>"""
(OUT/"cover.html").write_text(cover)

# ---------- diagrams: brand palette, Aptos labels ----------
MERMAID_JS = f"""<script src="file://{MERMAID}"></script><script>
window.__diagramsDone = false;
mermaid.initialize({{startOnLoad:false, theme:"base", securityLevel:"strict", fontFamily:"Aptos, Arial, sans-serif",
  themeVariables:{{fontFamily:"Aptos, Arial, sans-serif", fontSize:"13px", primaryColor:"#FFFFFF", primaryBorderColor:"#1A1A1A",
    primaryTextColor:"#1A1A1A", lineColor:"#4D4D4D", secondaryColor:"#F6F6F6", tertiaryColor:"#F6F6F6", clusterBkg:"#F6F6F6",
    clusterBorder:"#E5E5E5", edgeLabelBackground:"#FFFFFF", actorBkg:"#1A1A1A", actorTextColor:"#FFFFFF", actorBorder:"#1A1A1A",
    actorLineColor:"#999999", signalColor:"#1A1A1A", signalTextColor:"#1A1A1A", noteBkgColor:"#F6F6F6", noteBorderColor:"#D11F3E",
    noteTextColor:"#1A1A1A", labelBoxBkgColor:"#F6F6F6", labelBoxBorderColor:"#999999", activationBkgColor:"#E5E5E5",
    sequenceNumberColor:"#FFFFFF", labelTextColor:"#1A1A1A", loopTextColor:"#1A1A1A"}},
  flowchart:{{curve:"basis", useMaxWidth:true, nodeSpacing:28, rankSpacing:30, padding:10}},
  sequence:{{mirrorActors:false, useMaxWidth:true, actorFontFamily:"Aptos", noteFontFamily:"Aptos", messageFontFamily:"Aptos"}}, state:{{useMaxWidth:true}}}});
document.fonts.ready.then(() => mermaid.run()).then(() => {{ window.__diagramsDone = true; }});
</script>"""

# ---------- body (contents + sections) ----------
toc_html = "".join(f'<li><span class="n">{n}</span><span class="t">{html.escape(t)}</span></li>' for n, t in toc)
body = f"""<!doctype html><html><head><meta charset="utf-8"><style>{CSS_BASE}
@page{{size:A4;margin:24mm 18mm 18mm 18mm}}
body{{font-size:9.75pt;line-height:1.5}}
.contents{{position:relative;min-height:250mm;page-break-after:always}}
.contents h2{{margin-top:2mm}}
ol.toc{{list-style:none;padding:0;margin:8mm 0 0}}
ol.toc li{{display:flex;gap:6mm;padding:2.2mm 0;border-bottom:.6pt solid #E5E5E5;font-size:11pt;font-weight:600}}
ol.toc .n{{color:#D11F3E;font-weight:800;width:9mm}}
section{{page-break-before:always}}
section:first-of-type{{page-break-before:auto}}
.kicker{{color:#D11F3E;font-size:8.5pt;font-weight:700;letter-spacing:.18em;text-transform:uppercase}}
.kicker.n{{font-size:10pt;letter-spacing:.02em;font-variant-numeric:tabular-nums}}
h2{{font-family:'Aptos Display',Aptos,sans-serif;font-size:20pt;font-weight:800;letter-spacing:-.01em;margin:1.5mm 0 5mm;page-break-after:avoid}}
p{{margin:0 0 3.2mm}}
p.lead{{font-size:11.5pt;font-weight:500;line-height:1.45;margin-bottom:5mm}}
p strong{{font-weight:700}}
p:has(+table) , p:has(+ul), p:has(+ol), p:has(+.diagram){{page-break-after:avoid}}
ul,ol{{margin:0 0 4mm;padding-left:5mm}} li{{margin:0 0 1.6mm}}
ol li::marker{{color:#D11F3E;font-weight:700}}
ul li::marker{{color:#D11F3E}}
a{{color:#1A1A1A;text-decoration:underline;text-decoration-color:#D11F3E;text-underline-offset:1.5pt}}
table{{width:100%;border-collapse:collapse;font-size:8.5pt;line-height:1.4;margin:1mm 0 6mm}}
thead{{display:table-header-group}}
tr{{page-break-inside:avoid}}
th{{background:#1A1A1A;color:#fff;font-weight:600;text-align:left;padding:2.2mm 2.6mm;vertical-align:bottom}}
td{{padding:2mm 2.6mm;border-bottom:.6pt solid #E5E5E5;vertical-align:top}}
tbody tr:nth-child(even) td{{background:#FAFAFA}}
td.num{{text-align:left;font-variant-numeric:tabular-nums;white-space:nowrap}}
.callout{{background:#F6F6F6;border-left:3pt solid #D11F3E;padding:3.5mm 4.5mm;margin:2mm 0 5mm}}
.callout p{{margin:0}}
.diagram{{margin:2mm 0 6mm;text-align:center;page-break-inside:avoid}}
.diagram pre.mermaid{{margin:0;font-family:inherit;white-space:pre}}
.diagram svg{{max-width:100%;max-height:185mm;height:auto}}
.diagram svg text,.diagram svg foreignObject *{{font-family:Aptos,Arial,sans-serif !important}}
</style></head><body>
<div class="contents"><div class="kicker">Contents</div><h2>In this document</h2><ol class="toc">{toc_html}</ol></div>
{''.join(body_html)}
{MERMAID_JS if "class=\"mermaid\"" in "".join(body_html) else ""}
</body></html>"""
(OUT/"body.html").write_text(body)

hdr = f"""<div style="width:100%;padding:0 18mm;margin-top:9mm;display:flex;justify-content:space-between;align-items:center;font-family:Aptos,Arial;font-size:7pt;color:#999;-webkit-print-color-adjust:exact">
<img src="{LOGO_K}" style="height:9mm"><span>{TITLE} · {SUB}</span></div>"""
ftr = """<div style="width:100%;padding:0 18mm;margin-bottom:8mm;display:flex;justify-content:space-between;font-family:Aptos,Arial;font-size:7pt;color:#999">
<span>Acentria Group · Internal</span><span><span class="pageNumber"></span> / <span class="totalPages"></span></span></div>"""
(OUT/"hdr.html").write_text(hdr); (OUT/"ftr.html").write_text(ftr)
print("sections:", len(sections))
