from PIL import Image, ImageDraw, ImageFont
W=1200
rows=[
 ("Arroz 5 kg","R$ 19,95","1 kg R$ 3,59*","1 kg R$ 5,99"),
 ("Feijão 1 kg","R$ 7,89","—","500 g R$ 6,97"),
 ("Óleo soja 900 ml","R$ 6,98","—","canola R$ 11,78"),
 ("Açúcar 1 kg","R$ 3,79","R$ 3,19","—"),
 ("Café 500 g","R$ 23,90","R$ 21,90**","R$ 26,98"),
 ("Leite 1 L","R$ 4,69","R$ 4,49","—"),
 ("Macarrão 500 g","R$ 4,68","400 g R$ 2,49","R$ 7,89"),
 ("Farinha 1 kg","R$ 3,39","5 kg R$ 15,90","R$ 3,79"),
 ("Papel hig. 4 rolos","R$ 7,99","12 rol. R$ 26,90**","12 rol. R$ 18,90"),
 ("Sabonete","R$ 1,49","R$ 1,59","—"),
 ("Shampoo","R$ 8,90","kit R$ 15,80**","R$ 16,90"),
 ("Pasta de dente","R$ 3,89","R$ 4,99","R$ 9,90"),
 ("Sabão em pó","800 g R$ 10,98","4 kg R$ 21,90","1,4 kg R$ 17,98"),
]
H=180+60+len(rows)*62+330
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
d.rectangle([0,0,W,180],fill=(10,42,94))
d.text((40,30),"COMPARATIVO DE PREÇOS — SÃO LEOPOLDO",font=font(36,True),fill=(255,255,255))
d.text((40,95),"Bourbon (Zaffari online) x Macromix x Andreazza • 09/12/2026",font=font(26),fill=(190,210,240))
y=200
cols=[40,330,640,950]
d.rectangle([40,y,W-40,y+52],fill=(10,42,94))
for c,t in zip(cols,["ITEM","BOURBON","MACROMIX","ANDREAZZA"]):
    d.text((c+10,y+12),t,font=font(24,True),fill=(255,255,255))
y+=52
for i,(a,b,c,dd) in enumerate(rows):
    bg=(255,255,255) if i%2==0 else (232,238,246)
    d.rectangle([40,y,W-40,y+62],fill=bg)
    d.text((50,y+18),a,font=font(22,True),fill=(20,20,20))
    d.text((340,y+18),b,font=font(22),fill=(20,20,20))
    d.text((650,y+18),c,font=font(22),fill=(20,20,20))
    d.text((960,y+18),dd,font=font(22),fill=(20,20,20))
    y+=62
y+=16
notes=[
 "Cesta de 13 itens no Bourbon (menores preços): R$ 108,52.",
 "Melhores achados: açúcar Macromix R$ 3,19 • café Macromix (Feirão, só hoje) R$ 21,90 • sabão em pó Macromix 4 kg R$ 21,90 • papel higiênico Andreazza 12 rolos R$ 18,90 (leve 2: R$ 16,90 cada).",
 "* Arroz Macromix só em 1 kg: 5 pacotes sairiam ~R$ 17,95. ** Preço do Feirão Macromix, só em 09/12.",
 "Atenção: preços do Bourbon são do site (delivery só em Porto Alegre, não garantido na gôndola de São Leopoldo). Encarte Macromix vale até 09/12. Revista Andreazza não cita a loja de São Leopoldo — confirmar antes.",
]
for n in notes:
    for ln in wrap(n,font(22),W-80):
        d.text((40,y),ln,font=font(22),fill=(80,80,80)); y+=30
    y+=6
img.save("/home/hatch/workspace/comparativo-mercados-sao-leopoldo-2026-12-09.png")
print("ok",img.size)
