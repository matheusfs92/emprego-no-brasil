from PIL import Image, ImageDraw, ImageFont
W,H=1200,1150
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
block(40,26,["ROTATIVIDADE: 10 ANOS ATRÁS x HOJE"],font(44,True),fill=(255,255,255))
block(40,95,["Taxa de rotatividade no Brasil — método DIEESE"],font(27),fill=(190,210,240))
y=210
vals=[("2014",51.8,"pico antes da recessão"),("2016",38.5,"10 anos atrás — menor nível em 10 anos"),("2022",49.4,""),("2025",52.9,"hoje — recorde recente")]
for yr,pct,det in vals:
    bw=int(750*pct/60)
    d.text((40,y+10),yr,font=font(30,True),fill=(10,42,94))
    d.rounded_rectangle([150,y+8,150+bw,y+48],radius=9,fill=(220,120,20) if yr=="2016" else (10,90,180))
    d.text((160+bw,y+10),f"{pct:.1f}%".replace(".",","),font=font(30,True),fill=(10,42,94))
    if det: d.text((150,y+58),det,font=font(22),fill=(90,90,90))
    y+=105
y+=10
d.rounded_rectangle([40,y,W-40,y+170],radius=16,fill=(255,243,205),outline=(230,190,80),width=3)
block(65,y+18,wrap("De 38,5% em 2016 para 52,9% em 2025: +14,4 pontos. O trabalhador trocava muito menos de emprego na recessão.",font(26,True),W-130),font(26,True),fill=(120,80,0))
y+=195
block(40,y,wrap("Por que caiu em 2016? Na recessão, com desemprego alto, o trabalhador evitava pedir demissão: os pedidos de demissão caíram de 5,7 milhões em 2014 para 3,0 milhões em 2016, e os desligamentos totais de 20,5 milhões para 15,5 milhões.",font(24),W-80),font(24))
y+=150
block(40,y,wrap("Atenção: a série antiga usa RAIS + Caged antigo; a de 2022 em diante usa Novo Caged. Os métodos são parecidos (DIEESE), mas não é uma série única perfeita.",font(22),W-80),font(22),fill=(110,110,110))
y+=85
block(40,y,["Fontes: DIEESE / RAIS / Caged (2014 e 2016); Novo Caged / MTE (2022 e 2025)."],font(20),fill=(120,120,120))
img.save("/home/hatch/workspace/rotatividade-10-anos.png")
print("ok")
