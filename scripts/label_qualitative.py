"""Add explicit Ground truth / tracker columns to the selected overlap panels.

Uses the already-reviewed selected cases/prediction panels; raw MOT20 images
are supplied externally and GT comes from the checked-in half-split protocol.
"""
import argparse, json
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
OFFSETS={"MOT20-01":216,"MOT20-02":1393,"MOT20-03":1204,"MOT20-05":1659}

def main():
 ap=argparse.ArgumentParser()
 ap.add_argument('--images-root',default='../ByteTrack_Project/datasets/MOT20/train')
 ap.add_argument('--cases',default='results/figures/qualitative_examples_cases.json')
 ap.add_argument('--panels',default='results/figures/qualitative_examples.png')
 ap.add_argument('--out-prefix',default='results/figures/qualitative_examples_labeled')
 a=ap.parse_args(); root=Path('.')
 cases=json.loads(Path(a.cases).read_text(encoding='utf-8'))[:2]
 old=Image.open(a.panels).convert('RGB'); panel=640
 names=['Ground truth','Fixed-rate','Score-only','Score + occlusion']
 header=42; gap=4; zoom_crop=400
 canvas=Image.new('RGB',(4*panel+3*gap,header+len(cases)*(panel+gap)),(255,255,255))
 draw=ImageDraw.Draw(canvas); font=ImageFont.load_default(size=24)
 for c,name in enumerate(names):
  draw.text((c*(panel+gap)+8,10),name,fill=(20,20,20),font=font)
 for ri,case in enumerate(cases):
  seq=case['seq']; fr=case['frame']; gid=case['gt_id']; orig=case['orig_frame']
  img=Image.open(Path(a.images_root)/seq/'img1'/f'{orig:06d}.jpg').convert('RGB')
  gtfile=root/'protocol'/'gt'/seq/'gt.txt'; boxes=[]
  for line in gtfile.open(encoding='utf-8'):
   q=line.strip().split(',')
   if len(q)>=6 and int(float(q[0]))==fr:
    boxes.append((int(float(q[1])),tuple(float(z) for z in q[2:6])))
  focal=next((b for ident,b in boxes if ident==gid),None)
  if focal is None: raise ValueError(f'missing GT {seq} frame {fr} id {gid}')
  gx,gy,gw,gh=focal; cx=min(max(gx-1.5*gw,0),max(img.width-panel,0)); cy=min(max(gy-1.5*gh,0),max(img.height-panel,0))
  gt=img.crop((int(cx),int(cy),int(cx+panel),int(cy+panel)))
  gd=ImageDraw.Draw(gt)
  for ident,(x,y,w,h) in boxes:
   col=(0,255,0) if ident==gid else (120,220,120)
   width=4 if ident==gid else 1
   gd.rectangle((x-cx,y-cy,x+w-cx,y+h-cy),outline=col,width=width)
  gd.text((6,6),f'{seq}, GT {gid}, frame {orig}',fill=(255,255,255),stroke_width=2,stroke_fill=(0,0,0))
  # Zoom every panel equally around the event crop center to make the focal
  # person and identity labels legible in the paper's four-column layout.
  off=(panel-zoom_crop)//2
  gt=gt.crop((off,off,off+zoom_crop,off+zoom_crop)).resize((panel,panel),Image.Resampling.LANCZOS)
  row_y=header+ri*(panel+gap)
  canvas.paste(gt,(0,row_y))
  for ci in range(3):
   source=old.crop((ci*panel,ri*panel,(ci+1)*panel,(ri+1)*panel))
   source=source.crop((off,off,off+zoom_crop,off+zoom_crop)).resize((panel,panel),Image.Resampling.LANCZOS)
   canvas.paste(source,((ci+1)*(panel+gap),row_y))
 out=Path(a.out_prefix); out.parent.mkdir(parents=True,exist_ok=True)
 canvas.save(str(out)+'.png'); canvas.save(str(out)+'.pdf',resolution=200)
 print('wrote',str(out)+'.pdf')
if __name__=='__main__': main()
