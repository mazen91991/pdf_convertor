import os, io, subprocess, fitz
from PIL import Image, ImageDraw
from reportlab.pdfgen import canvas
from reportlab.lib.pagesizes import A4, letter, landscape
import openpyxl
F = os.path.join(os.path.dirname(__file__), 'fixtures'); os.makedirs(F, exist_ok=True)
def p(n): return os.path.join(F, n)
# English multipage with mixed sizes/orientations, with link
c = canvas.Canvas(p('en-5pages.pdf'))
sizes = [A4, letter, landscape(A4), A4, (400, 600)]
for i, s in enumerate(sizes, 1):
    c.setPageSize(s); c.setFont('Helvetica', 28); c.drawString(60, s[1]-100, f'PAGE-{i}-MARK')
    c.setFont('Helvetica', 12); c.drawString(60, s[1]-140, 'The quick brown fox jumps over the lazy dog 12345')
    if i == 1: c.linkURL('https://example.com', (60, s[1]-150, 300, s[1]-130), relative=0)
    c.showPage()
c.save()
# Arabic + mixed via pymupdf html
doc = fitz.open()
for i in range(1, 4):
    pg = doc.new_page()
    html = f'<div dir="rtl" style="font-family:Noto Sans Arabic;font-size:20px">صفحة رقم {i}: مرحبا بالعالم. نص عربي mixed with English 123 والأرقام ٤٥٦.</div>'
    pg.insert_htmlbox(fitz.Rect(50, 50, 545, 300), html)
doc.save(p('ar-3pages.pdf'))
# image-heavy pdf
doc = fitz.open()
for i in range(4):
    im = Image.effect_noise((1600, 1200), 80).convert('RGB'); d = ImageDraw.Draw(im); d.rectangle((50,50,700,300), fill=(200,30,30)); d.text((80,100), f'IMG{i}', fill=(255,255,255))
    b = io.BytesIO(); im.save(b, 'JPEG', quality=95)
    pg = doc.new_page(); pg.insert_image(pg.rect, stream=b.getvalue()); pg.insert_text((72,72), f'IMGPAGE-{i+1}', fontsize=30)
doc.save(p('images-4pages.pdf'))
# large: 300 pages
c = canvas.Canvas(p('big-300pages.pdf'), pagesize=A4)
for i in range(1, 301):
    c.setFont('Helvetica', 20); c.drawString(60, 760, f'BIG-PAGE-{i}')
    for k in range(40): c.setFont('Helvetica', 9); c.drawString(60, 720-k*16, 'Lorem ipsum dolor sit amet consectetur adipiscing elit ' * 2)
    c.showPage()
c.save()
subprocess.run(['qpdf','--encrypt','user123','owner123','256','--',p('en-5pages.pdf'),p('encrypted.pdf')], check=True)
# owner-only password (opens without password)
subprocess.run(['qpdf','--encrypt','','owner123','256','--print=none','--',p('en-5pages.pdf'),p('owner-restricted.pdf')], check=True)
data = open(p('en-5pages.pdf'),'rb').read(); open(p('corrupt.pdf'),'wb').write(data[:len(data)//2])
open(p('fake.pdf'),'wb').write(b'This is not a pdf at all. <script>alert(1)</script>')
# images
for name, size, fmt in [('wide.jpg',(3000,1000),'JPEG'),('tall.png',(800,2400),'PNG'),('small.webp',(200,200),'WEBP'),('huge.jpg',(6000,4500),'JPEG')]:
    im = Image.new('RGB', size, (30,120,200)); d = ImageDraw.Draw(im); d.rectangle((0,0,size[0]//4,size[1]//4), fill=(250,200,0)); d.text((10,size[1]//2), name, fill='white')
    im.save(p(name), fmt)
# EXIF rotated jpeg (orientation 6)
im = Image.new('RGB',(1200,600),(10,160,80)); ImageDraw.Draw(im).rectangle((0,0,300,150),fill=(255,0,0))
ex = im.getexif(); ex[0x0112] = 6; im.save(p('exif6.jpg'), 'JPEG', exif=ex)
im = Image.new('RGBA',(500,500),(255,0,0,0)); ImageDraw.Draw(im).ellipse((50,50,450,450), fill=(0,0,255,255)); im.save(p('transparent.png'))
# excel multi-sheet
wb = openpyxl.Workbook(); ws = wb.active; ws.title = 'Sales'
ws.append(['Item','Qty','Price']); [ws.append([f'Item {i}', i, i*1.5]) for i in range(1,80)]
w2 = wb.create_sheet('عربي'); w2.append(['الاسم','العدد','الملاحظات']); [w2.append([f'منتج {i}', i, 'ملاحظة طويلة جدا لاختبار القص في الجدول '*2]) for i in range(1,15)]
w3 = wb.create_sheet('Wide'); w3.append([f'Col{i}' for i in range(1,30)]); w3.append([f'value-number-{i}' for i in range(1,30)])
wb.create_sheet('Empty')
wb.save(p('multi.xlsx'))
rows = 'name,city,amount\nAli,Cairo,10\nمازن,المنيا,20\nSara,"Alex, EG",30\n'
open(p('utf8.csv'),'w',encoding='utf-8').write(rows)
open(p('utf8bom.csv'),'w',encoding='utf-8-sig').write(rows)
open(p('cp1256.csv'),'wb').write(rows.encode('cp1256'))
open(p('en.txt'),'w').write('Hello world\n' + 'A long line that should wrap across the page width many times. ' * 30 + '\n\nLast paragraph.\n')
open(p('ar.txt'),'w',encoding='utf-8').write('مرحبا بالعالم\n' + 'هذا سطر عربي طويل جدا يجب أن يلتف على عرض الصفحة عدة مرات. ' * 20 + '\nMixed: English داخل نص عربي 123\n')
open(p('empty.txt'),'w').write('')
print(sorted(os.listdir(F)))
