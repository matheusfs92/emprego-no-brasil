from PIL import Image, ImageDraw, ImageFont
W,H=1200,1250
img=Image.new("RGB",(W,H),(245,247,250))
d=ImageDraw.Draw(img)
def font(sz,bold=False):
    return ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf" if bold else "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", sz)
def wrap(text,fnt,max_w):
    lines=[]
    for para in text.split("\n"):
        cur=""
        for w in para.split():
            t=(cur+" "+w).strip()
            if d.textlength(t,font=fnt)<=max_w: cur=t
            else:
                if cur: lines.append(cur)
                cur=w
        if cur: lines.append(cur)
    return lines
def block(x,y,lines,fnt,fill=(30,30,30)):
    for ln in lines:
        d.text((x,y),ln,font=fnt,fill=fill); y+=fnt.size+9
    return y
d.rectangle([0,0,W,180],fill=(10,42,94))
block(40,26,["PESSOAS EM SITUAÇÃO DE RUA NO BRASIL"],font(42,True),fill=(255,255,255))
block(40,95,["Pessoas registradas no CadÚnico — 2020 a 2025"],font(27),fill=(190,210,240))
y=210
vals=[("2020",194824),("2021",158191),("2022",191896),("2023",261653),("2024",327925),("2025",365822)]
for yr,n in vals:
    bw=int(700*n/400000)
    d.text((40,y+10),yr,font=font(30,True),fill=(10,42,94))
    d.rounded_rectangle([150,y+8,150+bw,y+48],radius=9,fill=(220,120,20) if yr=="2021" else (10,90,180))
    d.text((160+bw,y+10),f"{n:,}".replace(",","."),font=font(30,True),fill=(10,42,94))
    y+=70
y+=10
d.rounded_rectangle([40,y,W-40,y+150],radius=16,fill=(255,243,205),outline=(230,190,80),width=3)
block(65,y+18,wrap("De 158.191 em 2021 para 365.822 em 2025: +131% em 4 anos. Só em 2025, +11,6% em um ano.",font(26,True),W-130),font(26,True),fill=(120,80,0))
y+=175
block(40,y,wrap("A queda de 2020 para 2021 foi na pandemia, quando o cadastro e a abordagem nas ruas diminuíram. A partir de 2022, o número voltou a subir todos os anos.",font(24),W-80),font(24))
y+=110
block(40,y,wrap("Atenção: o CadÚnico é um registro administrativo, não um censo. Parte do aumento é o fortalecimento do cadastro e da busca ativa — pessoas antes não contadas passam a aparecer. O número real pode ser maior que o registrado.",font(22),W-80),font(22),fill=(110,110,110))
y+=110
block(40,y,wrap("61% estão no Sudeste. O Ipea estimou 281.472 pessoas em 2022, por outro método.",font(22),W-80),font(22),fill=(110,110,110))
y+=55
block(40,y,["Fontes: OBPopRua / Polos-UFMG, com base no CadÚnico (MDS); Ipea, 2022."],font(20),fill=(120,120,120))
img.save("/home/hatch/workspace/moradores-de-rua-2020-2025.png")
print("ok")
