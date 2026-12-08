"""Create the self-contained HTML and PDF guides from README and real screenshots."""
from pathlib import Path
import base64,json,re,html,textwrap
import markdown
from PIL import Image as PILImage
from reportlab.pdfgen import canvas
from reportlab.platypus import SimpleDocTemplate,Paragraph,Spacer,PageBreak,Image,Table,TableStyle,Preformatted,KeepTogether
from reportlab.lib import colors
from reportlab.lib.styles import ParagraphStyle
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.lib.enums import TA_LEFT
ROOT=Path(__file__).resolve().parents[1];DOC=ROOT/'docs';SHOTS=DOC/'screenshots'
shots=json.loads((DOC/'screenshots.json').read_text());readme=(ROOT/'README.md').read_text()
NAVY='#142448';RED='#ef3640';CREAM='#f2f0e7';INK='#1d2a42'
def data(path,mime):return f'data:{mime};base64,'+base64.b64encode(path.read_bytes()).decode()
fontcss=''
for name,file in [('Display','font6.ttf'),('Sans','font0.ttf'),('Mono','font4.ttf')]:
 fontcss+=f"@font-face{{font-family:{name};src:url('{data(ROOT/'static/fonts'/file,'font/ttf')}') format('truetype');font-display:swap}}"
body=markdown.markdown(readme[readme.index('## What is included'):],extensions=['fenced_code','tables'])
# Stable in-document anchors for the guide navigation.
body=re.sub(r'<h2>(.*?)</h2>',lambda m:f'<h2 id="guide-{re.sub("[^a-z0-9]+","-",re.sub("<.*?>","",m[1]).lower()).strip("-")}">{m[1]}</h2>',body)
groups=list(dict.fromkeys(s['group'] for s in shots));screenhtml=''
for gi,group in enumerate(groups):
 group_shots=[s for s in shots if s['group']==group]
 screenhtml+=f'<section class="screen-group" id="shots-{gi}"><div class="group-heading"><span class="label">THE VISUAL INVENTORY / {gi+1:02d}</span><h2>{html.escape(group)}<span>{len(group_shots):02d}</span></h2></div><div class="screens-grid">'
 for s in group_shots:
  screenhtml+=f'''<article class="shot"><div class="shot-top"><span class="label">FIG. {shots.index(s)+1:03d} / {s['kind']}</span><code>{html.escape(s['path'])}</code></div><h3>{html.escape(s['title'])}</h3><button class="expand" aria-label="Expand screenshot: {html.escape(s['title'])}" onclick="this.parentElement.classList.toggle('expanded');this.lastElementChild.textContent=this.parentElement.classList.contains('expanded')?'Reduce overview −':'Inspect full screenshot ↗'"><img src="{data(SHOTS/s['file'],'image/jpeg')}" alt="Actual browser screenshot of {html.escape(s['title'])}" loading="lazy"><span>Inspect full screenshot ↗</span></button><div class="shot-file label">{s['file']}</div></article>'''
 screenhtml+='</div></section>'
css=fontcss+'''
:root{--navy:#142448;--red:#ef3640;--cream:#f2f0e7;--ink:#1d2a42}*{box-sizing:border-box}html{scroll-behavior:smooth;scroll-padding-top:90px}body{margin:0;background:var(--cream);color:var(--ink);font:15px/1.8 Sans,Arial,sans-serif}a{color:inherit;text-decoration-thickness:1px;text-underline-offset:4px}button{cursor:pointer;font:inherit}h1,h2,h3{line-height:1.1;font-weight:400}h1,h2{font-family:Display,Georgia,serif;letter-spacing:-.05em}.label,code{font:10px/1.7 Mono,monospace;letter-spacing:.6px}.topbar{background:var(--navy);color:var(--cream);padding:20px 5%;display:flex;justify-content:space-between;border-bottom:1px dashed #f2f0e760}.wordmark{font:25px Display;color:var(--red)}.cover{min-height:730px;background:var(--navy);color:var(--cream);padding:60px 6% 35px;position:relative;overflow:hidden}.cover>img{position:absolute;top:35px;right:-5%;width:50%;height:80%;object-fit:cover;clip-path:polygon(10% 2%,28% 5%,48% 0,65% 5%,90% 2%,98% 25%,94% 50%,100% 70%,85% 99%,60% 94%,40% 100%,15% 95%,3% 70%,8% 50%,0 25%);opacity:.65}.cover>*:not(img){position:relative;z-index:1}.cover h1{font-size:clamp(62px,8.3vw,122px);margin:55px 0 35px;color:var(--red);max-width:950px}.cover h1 i{font:italic 1em Georgia;color:var(--cream);letter-spacing:-.06em}.cover p{max-width:430px;font-size:14px;opacity:.8}.cover-bottom{display:flex;gap:45px;margin-top:55px;padding-top:20px;border-top:1px dashed #f2f0e760}.cover-bottom strong{font:35px Display;display:block;color:var(--cream)}.cover-bottom span{font:8px Mono;letter-spacing:1px;color:#ddd}.nav{position:sticky;top:0;z-index:20;background:var(--cream);border-bottom:1px solid #14244830;display:flex;align-items:center;gap:25px;padding:16px 6%;font:9px Mono;overflow:auto;white-space:nowrap}.nav a{text-decoration:none}.nav button{margin-left:auto;background:var(--navy);color:var(--cream);padding:8px 15px;border:0;font:9px Mono}.intro{padding:65px 8%;display:grid;grid-template-columns:1fr 1fr;gap:60px;border-bottom:1px dashed #14244840}.intro h2{font-size:53px;margin:15px 0 25px}.intro p{font-size:14px;margin:0}.chips{display:flex;gap:8px;flex-wrap:wrap;margin-top:25px}.chips span{border:1px solid #14244830;padding:6px 10px;font:9px Mono}.callout{background:#e8e5d9;border-left:4px solid var(--red);padding:25px;align-self:center;font-size:13px}.callout strong{display:block;font:11px Mono;color:var(--red);margin-bottom:15px}.guide{max-width:1120px;margin:0 auto;padding:25px 6% 70px}.guide h2{font-size:40px;margin:65px 0 30px;border-top:1px dashed #14244830;padding-top:25px;scroll-margin-top:110px}.guide h3{font:27px Georgia;margin:35px 0 20px;letter-spacing:-.7px}.guide p,.guide li{font-size:14px}.guide li{padding:5px 0}.guide ul,.guide ol{padding-left:22px}.guide code{font-size:11px;background:#e4e2d6;padding:2px 5px;overflow-wrap:anywhere}.guide pre{white-space:pre;overflow:auto;background:var(--navy);padding:25px;color:var(--cream);border-left:3px solid var(--red);font-size:11px}.guide pre code{background:transparent;padding:0;color:var(--cream);letter-spacing:0}.guide table{border-collapse:collapse;width:100%;margin:30px 0;font-size:12px}.guide th,.guide td{border-bottom:1px solid #14244830;padding:13px;text-align:left}.guide th{background:#e7e4d9;font:10px Mono;text-transform:uppercase}.visual-cover{background:var(--red);color:var(--cream);padding:65px 8%}.visual-cover h2{font-size:72px;max-width:800px;margin:25px 0}.visual-cover p{max-width:800px;font-size:14px}.visual-nav{display:flex;gap:12px;flex-wrap:wrap;margin-top:30px}.visual-nav a{font:9px Mono;text-decoration:none;border:1px dashed #f2f0e7a0;padding:9px 12px}.screen-group{padding:60px 5%;border-bottom:1px dashed #14244830}.group-heading h2{font-size:48px;margin:15px 0 35px;display:flex;justify-content:space-between;align-items:center}.group-heading h2>span{color:var(--red);font-size:30px}.screens-grid{display:grid;grid-template-columns:1fr 1fr;gap:25px}.shot{border:1px solid #14244825;background:#e8e5dc;padding:20px;min-width:0;align-self:start}.shot-top{display:flex;justify-content:space-between;gap:15px;flex-wrap:wrap}.shot-top .label{font-size:8px;opacity:.6}.shot-top code{font-size:8px;max-width:100%;overflow-wrap:anywhere}.shot h3{font:25px Georgia;letter-spacing:-.8px;margin:15px 0 20px}.expand{display:block;width:100%;padding:0;background:var(--cream);color:var(--navy);border:0;text-align:left}.expand img{display:block;width:100%;height:360px;object-fit:contain;object-position:top;background:#d8d6cd}.expand span{display:block;padding:12px 15px;border-top:1px solid #14244820;font:9px Mono}.shot.expanded{grid-column:1/-1}.shot.expanded img{height:auto;max-height:none}.shot-file{font-size:7px;opacity:.5;margin-top:15px;overflow-wrap:anywhere}.closing{padding:70px 8%;background:var(--navy);color:var(--cream)}.closing h2{font-size:70px;margin:25px 0;color:var(--red)}.closing p{font-size:13px;max-width:700px}.closing-bottom{border-top:1px dashed #f2f0e750;padding-top:20px;margin-top:40px;display:flex;justify-content:space-between;font:8px Mono}*:focus-visible{outline:2px solid var(--red);outline-offset:5px}@media(max-width:750px){.cover{min-height:680px}.cover h1{font-size:64px}.cover>img{width:80%;right:-35%;top:80px}.cover-bottom{gap:25px;flex-wrap:wrap}.cover-bottom strong{font-size:29px}.cover-bottom span{font-size:7px}.topbar .label{font-size:7px}.intro{grid-template-columns:1fr;gap:25px;padding:40px 6%}.intro h2{font-size:42px}.guide{padding:0 6% 50px}.guide h2{font-size:33px}.nav{gap:18px;padding:12px 6%;font-size:8px}.nav button{display:none}.visual-cover{padding:45px 6%}.visual-cover h2{font-size:50px}.screens-grid{grid-template-columns:1fr}.group-heading h2{font-size:36px}.shot h3{font-size:23px}.expand img{height:380px}.closing h2{font-size:48px}.closing-bottom{gap:20px}.cover-bottom{margin-top:40px}.guide table{display:block;overflow:auto}.cover p{max-width:280px}}@media print{.nav{display:none}.cover{page-break-after:always}.shot{page-break-inside:avoid}.expand img{height:auto;max-height:650px}.screens-grid{display:block}.shot{margin-bottom:25px}.guide pre{white-space:pre-wrap}.shot-file{font-size:8px}}
'''
htmlout=f'''<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>ATELIER / The Art & The System — Project Guide</title><style>{css}</style></head><body><header class="topbar"><div class="wordmark">✳ ATELIER.</div><span class="label">PROJECT FIELD GUIDE / EDITION 01 / 05 DEC 2026</span></header><section class="cover"><img src="{data(ROOT/'static/img/hero.jpg','image/jpeg')}" alt="Botanical artwork used in the Atelier theme"><span class="label">ART EXHIBITION MANAGEMENT / DESIGN + DEVELOPMENT</span><h1>The art.<br><i>The system.</i></h1><p>An independent art space, thoughtfully connected.<br>A complete guide to the website, curator studio,<br>design language, and the code behind it.</p><div class="cover-bottom"><div><strong>{len(shots)}</strong><span>ACTUAL BROWSER CAPTURES</span></div><div><strong>12</strong><span>DOMAIN MODELS</span></div><div><strong>34</strong><span>AUTOMATED TESTS PASSED</span></div><div><strong>01</strong><span>CONNECTED EXPERIENCE</span></div></div></section><nav class="nav" aria-label="Guide navigation"><a href="#overview">OVERVIEW</a><a href="#guide-1-quick-start-sqlite-demo">INSTALLATION</a><a href="#guide-4-curator-journeys">CURATOR MANUAL</a><a href="#guide-7-theme-and-motion">THEME & MOTION</a><a href="#guide-11-connect-your-email-and-social-media-resend-update">EMAIL SETUP</a><a href="#screens">SCREENSHOT ATLAS</a><button onclick="window.print()">PRINT GUIDE ↗</button></nav><section class="intro" id="overview"><div><span class="label">A NOTE BEFORE YOU BEGIN</span><h2>Built to be<br><i>looked into.</i></h2><p>This is a real, runnable Django application—not a set of static mock-ups. The public gallery and staff-only workspace share a single relational data model and an original editorial visual identity.</p><div class="chips"><span>DJANGO 6.1.4</span><span>PYTHON 3.13 TESTED</span><span>MYSQL CONFIGURED</span><span>SQLITE PREVIEW</span><span>RESPONSIVE</span></div></div><aside class="callout"><strong>DEMONSTRATION, WITH CLEAR BOUNDARIES</strong>The running preview and automated tests use SQLite. MySQL settings and migrations are included, but a live MySQL server was not tested. Reservations, enquiries and subscriptions are stored locally; there are no payments or permanent production hosting. Resend transactional email is implemented, but no live API key has been supplied and live sending remains off. All gallery identities, prices and business details are fictional demo content.</aside></section><article class="guide">{body}</article><section class="visual-cover" id="screens"><span class="label">APPENDIX / THE SCREENSHOT ATLAS</span><h2>Every page.<br><i>A closer look.</i></h2><p>{len(shots)} browser captures: 95 updated site views and four locally rendered, non-sending email templates. Public pages and seeded artwork, artist and exhibition records; every top-level public content section; all themed studio modules; add/edit/reply/delete/profile/password screens; mobile layouts and key result states. Full-page overviews include shared navigation and footer. Click any screenshot to inspect it at full in-document width. Motion was switched off during capture to keep every section visible.</p><div class="visual-nav">{''.join(f'<a href="#shots-{i}">{g.upper()} ↗</a>' for i,g in enumerate(groups))}</div></section>{screenhtml}<footer class="closing"><span class="label">THE THREAD CONTINUES</span><h2>Make it<br><i>your atelier.</i></h2><p>Replace the demo collection, set up your database, and bring your own point of view. Start with README.md, retain the asset license notices, and use the production checklist before opening the doors.</p><div class="closing-bottom"><span>ATELIER / PROJECT FIELD GUIDE</span><span>ORIGINAL IMPLEMENTATION · 05 DECEMBER 2026</span></div></footer></body></html>'''
(DOC/'ATELIER-Guide.html').write_text(htmlout)
# PDF: cover, structured developer guide, then one real screenshot per appendix page.
pdfmetrics.registerFont(TTFont('AtelierDisplay',str(ROOT/'static/fonts/font6.ttf')))
pdfmetrics.registerFont(TTFont('AtelierSans',str(ROOT/'static/fonts/font0.ttf')))
pdfmetrics.registerFont(TTFont('AtelierMono',str(ROOT/'static/fonts/font4.ttf')))
pdfmetrics.registerFont(TTFont('AtelierSerif','/usr/share/fonts/truetype/dejavu/DejaVuSerif.ttf'))
C=colors.HexColor;W,H=595.276,841.89
styles={
 'body':ParagraphStyle('body',fontName='AtelierSans',fontSize=9.1,leading=15,textColor=C(INK),spaceAfter=10),
 'h1':ParagraphStyle('h1',fontName='AtelierDisplay',fontSize=34,leading=39,textColor=C(NAVY),spaceBefore=24,spaceAfter=20,keepWithNext=True),
 'h2':ParagraphStyle('h2',fontName='AtelierSerif',fontSize=18,leading=24,textColor=C(NAVY),spaceBefore=18,spaceAfter=12,keepWithNext=True),
 'code':ParagraphStyle('code',fontName='AtelierMono',fontSize=7,leading=11,textColor=C(CREAM),backColor=C(NAVY),borderPadding=13,spaceBefore=8,spaceAfter=16),
 'small':ParagraphStyle('small',fontName='AtelierMono',fontSize=7.1,leading=12,textColor=C('#6d7479'),spaceAfter=10),
 'caption':ParagraphStyle('caption',fontName='AtelierSerif',fontSize=25,leading=30,textColor=C(NAVY),spaceAfter=12),
}
def inline(s):
 s=html.escape(s)
 s=re.sub(r'`([^`]+)`',r'<font name="AtelierMono" size="8">\1</font>',s)
 s=re.sub(r'\*\*([^*]+)\*\*',r'<b>\1</b>',s)
 s=re.sub(r'(?<!\*)\*([^*]+)\*(?!\*)',r'<i>\1</i>',s)
 return s
# Explicit family mapping for bold/italic source markdown while keeping fonts embedded.
pdfmetrics.registerFontFamily('AtelierSans',normal='AtelierSans',bold='AtelierSans',italic='AtelierSans',boldItalic='AtelierSans')
def frame(canv,doc):
 canv.saveState();canv.setFillColor(C(CREAM));canv.rect(0,0,W,H,fill=1,stroke=0)
 canv.setFillColor(C(RED));canv.setFont('AtelierDisplay',15);canv.drawString(38,H-35,'ATELIER.')
 canv.setFillColor(C(NAVY));canv.setFont('AtelierMono',6.8);canv.drawRightString(W-38,H-31,'PROJECT FIELD GUIDE / EDITION 01')
 canv.setStrokeColor(C('#14244844'));canv.setLineWidth(.4);canv.setDash(3,3);canv.line(38,H-48,W-38,H-48);canv.line(38,38,W-38,38)
 canv.setFont('AtelierMono',6.3);canv.drawString(38,24,'ART EXHIBITION MANAGEMENT / 05 DEC 2026');canv.drawRightString(W-38,24,f'{doc.page:03d}')
 canv.restoreState()
def cover(canv,doc):
 canv.saveState();canv.setFillColor(C(NAVY));canv.rect(0,0,W,H,fill=1,stroke=0)
 canv.drawImage(str(ROOT/'static/img/hero.jpg'),270,95,width=310,height=590,preserveAspectRatio=False,mask='auto')
 canv.setFillColor(C(NAVY));canv.setFillAlpha(.3);canv.rect(270,95,310,590,fill=1,stroke=0);canv.setFillAlpha(1)
 canv.setFillColor(C(RED));canv.setFont('AtelierDisplay',26);canv.drawString(40,H-65,'ATELIER.')
 canv.setFillColor(C(CREAM));canv.setFont('AtelierMono',8);canv.drawString(40,H-110,'PROJECT FIELD GUIDE / EDITION 01')
 canv.setFillColor(C(RED));canv.setFont('AtelierDisplay',69);canv.drawString(38,H-260,'The art.')
 canv.setFillColor(C(CREAM));canv.setFont('Times-Italic',75);canv.drawString(38,H-340,'The system.')
 canv.setFont('AtelierSans',12);lines=['Art exhibition management.','An original gallery experience,','and the code that connects it.']
 for i,l in enumerate(lines):canv.drawString(40,H-405-i*21,l)
 canv.setFont('AtelierMono',8);canv.drawString(40,143,f'{len(shots)} REAL SCREENSHOTS');canv.drawString(40,121,'12 DOMAIN MODELS');canv.drawString(40,99,'34 TESTS PASSED')
 canv.setStrokeColor(C(CREAM));canv.setDash(3,3);canv.line(40,65,W-40,65)
 canv.setFont('AtelierMono',6.8);canv.drawString(40,43,'DJANGO / MYSQL-READY / SQLITE DEMO');canv.drawRightString(W-40,43,'05 DECEMBER 2026');canv.restoreState()
story=[Spacer(1,50),PageBreak()]
# Readme to flowables with wrapped code, readable tables and clear section hierarchy.
lines=readme.splitlines();i=0
while i<len(lines):
 line=lines[i].strip()
 if not line or line.startswith('# ATELIER'):
  i+=1;continue
 if line.startswith('```'):
  code=[];i+=1
  while i<len(lines) and not lines[i].startswith('```'):
   code+=textwrap.wrap(lines[i],width=96,replace_whitespace=False,drop_whitespace=False) or [''];i+=1
  codebox=Table([[Preformatted('\n'.join(code),styles['code'])]],colWidths=[W-84],hAlign='LEFT');codebox.setStyle(TableStyle([('BACKGROUND',(0,0),(-1,-1),C(NAVY)),('LEFTPADDING',(0,0),(-1,-1),13),('RIGHTPADDING',(0,0),(-1,-1),13),('TOPPADDING',(0,0),(-1,-1),13),('BOTTOMPADDING',(0,0),(-1,-1),13)]));story.append(codebox);story.append(Spacer(1,15));i+=1;continue
 if line.startswith('## '):
  story.append(Paragraph(inline(line[3:]),styles['h1']));i+=1;continue
 if line.startswith('### '):story.append(Paragraph(inline(line[4:]),styles['h2']));i+=1;continue
 if line.startswith('|'):
  rows=[]
  while i<len(lines) and lines[i].strip().startswith('|'):
   l=lines[i].strip();i+=1
   if re.match(r'^\|[\s|:-]+\|$',l):continue
   rows.append([Paragraph(inline(c.strip()),styles['body']) for c in l.strip('|').split('|')])
  table=Table(rows,colWidths=[(W-84)/len(rows[0])]*len(rows[0]),hAlign='LEFT');table.setStyle(TableStyle([('BACKGROUND',(0,0),(-1,0),C('#e5e2d7')),('VALIGN',(0,0),(-1,-1),'TOP'),('LINEBELOW',(0,0),(-1,-1),.4,C('#c5c6bc')),('LEFTPADDING',(0,0),(-1,-1),8),('RIGHTPADDING',(0,0),(-1,-1),8),('TOPPADDING',(0,0),(-1,-1),9)]));story.append(table);story.append(Spacer(1,14));continue
 if line.startswith('- '):story.append(Paragraph('• '+inline(line[2:]),styles['body']));i+=1;continue
 # Join text lines (but retain enumerated list separation).
 text=line;i+=1
 while i<len(lines) and lines[i].strip() and not re.match(r'^(#|```|\||- |\d+\.)',lines[i].strip()):text+=' '+lines[i].strip();i+=1
 # Avoid unbreakable URLs in PDF.
 text=inline(text).replace('https://','https:/<wbr/>/').replace('management-system-using-python-django-and-mysql/','management-system-using-<wbr/>python-django-and-mysql/')
 story.append(Paragraph(text,styles['body']))
story.append(PageBreak());story.append(Paragraph('The screenshot atlas.',styles['h1']))
story.append(Paragraph('Every page. A closer look.',styles['h2']))
story.append(Paragraph(f'The following {len(shots)} captures show the running Django application and four locally rendered email templates in Chromium. Desktop viewport: 1440 × 1000. Mobile viewport: 390 × 844. Full-page images are overview records; the separate section captures provide closer, more readable views. Each image is also included at original resolution in docs/screenshots/ and in the self-contained HTML guide.',styles['body']))
story.append(Paragraph('Motion was switched off during capture so all scroll-reveal content remains visible. Browser-created sample enquiries and bookings are demo data. This atlas covers the original themed public site and curator studio, not the secondary stock Django maintenance interface.',styles['body']))
for gi,g in enumerate(groups):story.append(Paragraph(f'{gi+1:02d} / {g} — '+str(sum(s['group']==g for s in shots))+' captures',styles['h2']))
for idx,s in enumerate(shots):
 story.append(PageBreak());story.append(Paragraph(f'FIG. {idx+1:03d} / {s["group"].upper()} / {s["kind"].upper()}',styles['small']));story.append(Paragraph(html.escape(s['title']),styles['caption']));story.append(Paragraph(html.escape(s['path']),styles['small']))
 f=SHOTS/s['file'];im=PILImage.open(f);iw,ih=im.size;maxw=W-84;maxh=H-340;ratio=min(maxw/iw,maxh/ih)
 story.append(Image(str(f),width=iw*ratio,height=ih*ratio,hAlign='CENTER'));story.append(Spacer(1,14));story.append(Paragraph(html.escape(s['file'])+f' / {iw} × {ih} px',styles['small']))
 if ih/iw>2.8:story.append(Paragraph('Full-page overview. Use the original JPEG or the corresponding section close-ups to inspect small text.',styles['small']))
doc=SimpleDocTemplate(str(DOC/'ATELIER-Guide.pdf'),pagesize=(W,H),rightMargin=42,leftMargin=42,topMargin=70,bottomMargin=55,title='ATELIER — The Art & The System',author='Atelier Project Guide')
doc.build(story,onFirstPage=cover,onLaterPages=frame)
print('Created HTML and PDF guides with',len(shots),'screenshots.')
