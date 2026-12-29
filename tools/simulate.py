"""Generate numbered JPEG test charts. No camera, network or employee photographs."""
from pathlib import Path
import argparse, time, io
from PIL import Image, ImageDraw, ImageFont
ROOT=Path(__file__).resolve().parents[1]

def chart(index):
    im=Image.new('RGB',(720,960),(216+index%32,228,226))
    p=ImageDraw.Draw(im)
    p.rectangle((40,40,680,920),outline='#13473E',width=6)
    p.ellipse((180,164,540,524),fill='#13836A')
    p.polygon([(360,115),(316,160),(404,160)],fill='#094438')
    font=str(ROOT/'renderer/Templates/Fonts/Poppins/Poppins_700Bold.ttf')
    for y,s,size,color in [(340,'TES',65,'white'),(625,f'{index:06d}',105,'#063F31'),(796,'BUKAN FOTO KRU',40,'#164343')]:
        p.text((360,y),s,anchor='mm',font=ImageFont.truetype(font,size),fill=color)
    b=io.BytesIO()
    im.save(b,format='JPEG',quality=94)
    return b.getvalue()

if __name__=='__main__':
    a=argparse.ArgumentParser(description=__doc__)
    a.add_argument('--out',type=Path,required=True,help='Isolated TEST folder, never a live roll')
    a.add_argument('--start',type=int,default=1)
    a.add_argument('--count',type=int,default=3)
    a.add_argument('--delay',type=float,default=.25)
    a.add_argument('--mode',choices=['normal','slow','rename','broken','duplicate'],default='normal')
    x=a.parse_args()
    if not 1<=x.count<=1800 or x.start<1 or x.delay<0:a.error('Invalid range')
    x.out.mkdir(parents=True,exist_ok=True)
    for i in range(x.start,x.start+x.count):
        b=chart(x.start if x.mode=='duplicate' else i)
        path=x.out/f'TEST_{i:06d}.JPG'
        if path.exists():raise FileExistsError(path)
        dest=path.with_suffix('.part') if x.mode=='rename' else path
        with dest.open('xb') as f:
            if x.mode=='slow':
                f.write(b[:2000])
                f.flush()
                time.sleep(max(2,x.delay))
                f.write(b[2000:])
            else:f.write(b[:50] if x.mode=='broken' else b)
        if dest!=path:
            if path.exists():raise FileExistsError(path)
            dest.rename(path)
        time.sleep(x.delay)
