"""Generate clearly synthetic, non-sensitive screenshots for a quick live demo."""
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
ROOT=Path(__file__).resolve().parent;OUT=ROOT/'demo-screenshots';OUT.mkdir(exist_ok=True)
from portable_fonts import load_font
def font(n,bold=False,mono=False):return load_font(n,bold=bold,mono=mono)
def frame(name,bg,title,lines,accent='#c58d35',mono=False):
    im=Image.new('RGB',(1000,720),bg);d=ImageDraw.Draw(im)
    dark=bg.startswith('#1') or bg.startswith('#0');fg='#ecefe8' if dark else '#202a23';muted='#a1afa9' if dark else '#647269'
    d.rectangle((0,0,1000,46),fill='#28312c' if dark else '#e3e7df');d.text((24,12),'SYNTHETIC DEMO / SCREENSHOT RESCUE',font=font(16),fill=muted)
    d.text((60,90),title,font=font(42,True),fill=fg)
    y=195
    for line in lines:
        d.text((60,y),line,font=font(29,mono=mono),fill=fg);y+=54
    d.rounded_rectangle((60,570,440,636),radius=9,fill=accent);d.text((85,587),'Continue' if not mono else 'Retry installation',font=font(26,True),fill='white')
    d.text((60,680),'Fictional content. No real account or transaction.',font=font(18),fill=muted)
    im.save(OUT/name)
frame('01-python-error.png','#111b19','Python installation failed',['$ pip install screenshot-rescue','ERROR: Could not build wheels','ModuleNotFoundError: No module named numpy','Try installing the missing dependency.'],mono=True)
frame('02-payment-850.png','#f6f7f1','Payment successful',['INR 850.00','Paid to Campus Cafe','Payment method: UPI','Fictional reference: DEMO-850'],accent='#278359')
frame('03-payment-1250.png','#f6f7f1','Payment successful',['INR 1,250.00','Paid to City Books','Payment method: UPI','Fictional reference: DEMO-1250'],accent='#278359')
frame('04-purple-dark-design.png','#10101b','Design your next idea',['A workspace for designers.','Projects, palettes, and inspiration.','Create something worth saving.'],accent='#9148e8')
frame('05-restaurant-receipt.png','#fffaf0','RIVER RESTAURANT',['RECEIPT / FICTIONAL DEMO','Paneer wrap                 INR 180.00','Lemon soda                   INR 60.00','Total                       INR 240.00'],accent='#9a6238')
frame('06-travel-reservation.png','#f4f7f3','Your trip is confirmed',['Bengaluru to Kochi','Departure: 09:30','Seat: 12A / Economy','Reservation: DEMO-TRAVEL'],accent='#276e91')
print('Created 6 synthetic demo images in',OUT)
