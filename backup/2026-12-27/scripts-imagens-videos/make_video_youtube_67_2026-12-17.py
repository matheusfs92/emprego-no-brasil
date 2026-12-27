import subprocess, os, math
from PIL import Image, ImageDraw, ImageFont
OUT="/home/hatch/workspace/video-slides-youtube-67-2026-12-17"
SEG=f"{OUT}/segments"; os.makedirs(SEG,exist_ok=True)
FPS=10
NAVY=(10,30,70); RED=(200,0,0); BLUE=(10,90,180); GREEN=(0,120,60); ORANGE=(220,120,20)
def font(sz,bold=False):
    return ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf" if bold else "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", sz)
def ease(p): return 1-(1-p)**3
def fmtbr(n): return f"{n:,}".replace(",",".")

# durations from original parts
import json as _json
DUR=_json.load(open(f"{OUT}/audio/duracoes.json"))

# bar specs: slide -> (card_bg, x, y_start, label_w, bar_max, scale, rows[(label,val,color,fmt)])
def pct1(v): return f"{v:.1f}%".replace(".",",")
BARS={
5:((255,243,205),110,None,260,1100,60,[("2022",49.4,BLUE,pct1),("2023",50.3,BLUE,pct1),("2024",52.4,BLUE,pct1),("2025",52.9,BLUE,pct1),("2026*",44.9,ORANGE,pct1)]),
6:((235,240,250),110,None,260,950,400000,[(y,n,BLUE,lambda v:fmtbr(int(v))) for y,n in [("2021",158191),("2022",191896),("2023",261653),("2024",327925),("2025",365822)]]),
7:((255,243,230),110,None,260,1050,12,[(y,v,BLUE if v>=0 else RED,lambda v:(f"+{v:.1f}%" if v>=0 else f"{v:.1f}%").replace(".",",")) for y,v in [("2021",10.9),("2022",8.3),("2023",2.3),("2024",3.1),("2025",2.8),("out/26",-1.3)]]),
10:((255,255,255),110,None,320,1050,320,[("Venezuela",306.8,RED,lambda v:f"{v:.1f}%".replace(".",",")),("Argentina",33.1,ORANGE,lambda v:f"{v:.1f}%".replace(".",",")),("Brasil",4.82,BLUE,lambda v:f"{v:.2f}%".replace(".",",")),("EUA",3.7,GREEN,lambda v:f"{v:.1f}%".replace(".",","))]),
11:((255,243,205),110,None,260,1100,80,[(y,v,ORANGE,pct1) for y,v in [("2020",65.3),("2022",70.6),("2024",64.4),("2025",60.3),("set/26",61.5)]]),
12:((235,240,250),110,None,340,1000,16,[(y,v,BLUE,pct1) for y,v in [("2020",13.7),("2021",14.0),("2023",7.7),("2025",5.6),("ago-out/26",5.1)]]),
}
# y_start computed like script: title at 230, tb returns 230+52+16=298; then +30 (5,6,11), +20 (7), +24 (12); slide10 special
YSTART={5:328,6:328,7:318,11:328,12:322,10:230+72+245}

# reveal boxes (x0,y0,x1,y1,bg) sequential
REVEAL={
2:[(60,225+60*i,1860,285+60*i,(255,255,255)) for i in range(12)],
3:[(60,225+60*i,1860,285+60*i,(255,255,255)) for i in range(12)],
4:[(60,225+60*i,1860,285+60*i,(255,255,255)) for i in range(12)],
8:[(60,330+68*i,1860,398+68*i,(220,235,250)) for i in range(8)],
9:[(90,330+110*i,1830,440+110*i,(255,243,230)) for i in range(4)],
13:[(90,330+95*i,1830,425+95*i,(255,243,230)) for i in range(4)],
14:[(60,290,930,750,(240,243,248)),(990,290,1860,750,(240,243,248))],
15:[(90,340+130*i,1830,470+130*i,(255,243,230)) for i in range(3)],
16:[(90,340+120*i,1830,460+120*i,(230,248,238)) for i in range(4)],
17:[(90,340+120*i,1830,460+120*i,(230,248,238)) for i in range(4)],
}

def render(slide,p):
    """p 0..1 animation progress"""
    img=Image.open(f"{OUT}/slide{slide}.png").convert("RGB")
    d=ImageDraw.Draw(img)
    e=ease(p)
    if slide==1:
        d.rectangle([1030,318,1860,512],fill=(255,255,255))
        n=int(round(67*e)); v=int(round(19169*e))
        d.text((1040,326),f"{n} empresas",font=font(84,True),fill=RED)
        d.text((1040,438),f"~{fmtbr(v)} vagas afetadas",font=font(56,True),fill=RED)
    elif slide in BARS:
        bg,x,_,lw,bmax,scale,rows=BARS[slide]
        y=YSTART[slide]
        for i,(lab,val,cor,fmt) in enumerate(rows):
            # stagger each bar
            lp=min(max((p*1.4)-i*0.1,0),1); le=ease(lp)
            yy=y+i*88
            d.rectangle([x+lw-5,yy,1860,yy+66],fill=bg)
            bw=int(bmax*abs(val)/scale*le)
            if bw>10:
                d.rounded_rectangle([x+lw,yy+6,x+lw+bw,yy+58],radius=10,fill=cor)
            cur=val*le
            d.text((x+lw+bw+18,yy+8),fmt(cur),font=font(42,True),fill=cor if cor==RED else NAVY)
    elif slide in REVEAL:
        boxes=REVEAL[slide]
        for i,(x0,y0,x1,y1,bg) in enumerate(boxes):
            # item i appears at p > i/len, fade via cover alpha not possible on RGB: slide-in cover shrink
            start=i/len(boxes)*0.85
            if p<start:
                d.rectangle([x0,y0,x1,y1],fill=bg)
            elif p<start+0.12:
                # wipe reveal left->right
                frac=(p-start)/0.12
                d.rectangle([x0+int((x1-x0)*frac),y0,x1,y1],fill=bg)
    return img

import sys
for slide in [int(a) for a in sys.argv[1:]] or range(1,18):
    dur=DUR[slide-1]
    anim=min(5.0,dur*0.7)
    nframes=int(anim*FPS)
    seg=f"{SEG}/seg{slide}.mp4"
    # animated part via pipe
    cmd=["ffmpeg","-v","error","-y","-f","rawvideo","-pix_fmt","rgb24","-s","1920x1080","-r",str(FPS),"-i","-",
         "-loop","1","-framerate","10","-t",f"{dur-anim:.3f}","-i",f"{OUT}/slide{slide}.png",
         "-filter_complex","[0:v]format=yuv420p[a];[1:v]fps=10,format=yuv420p[b];[a][b]concat=n=2:v=1:a=0[v]",
         "-map","[v]","-c:v","libx264","-preset","ultrafast","-crf","20","-r","10",seg]
    proc=subprocess.Popen(cmd,stdin=subprocess.PIPE)
    for f in range(nframes):
        p=f/max(nframes-1,1)
        proc.stdin.write(render(slide,p).tobytes())
    proc.stdin.close(); proc.wait()
    print(slide,"rc",proc.returncode,flush=True)

# concat + audio from completo
with open(f"{SEG}/list.txt","w") as fh:
    for i in range(1,18): fh.write(f"file 'seg{i}.mp4'\n")
subprocess.run(["ffmpeg","-v","error","-y","-f","concat","-safe","0","-i",f"{SEG}/list.txt",
                "-i",f"{OUT}/audio/narracao-completa.wav",
                "-map","0:v","-map","1:a","-c:v","copy","-c:a","aac","-b:a","160k","-shortest",
                "/home/hatch/workspace/atualizacao-67-2026-12-17/video-youtube-2026-12-17.mp4"],check=True)
print("done")
