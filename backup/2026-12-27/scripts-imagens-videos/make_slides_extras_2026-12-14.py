from PIL import Image, ImageDraw, ImageFont
import os, json
W,H=1080,1920
OUT="/home/hatch/workspace/video-slides-extras-2026-12-14"; os.makedirs(OUT,exist_ok=True)
IMG="/home/hatch/workspace/dados-extras-2026-12-14"; os.makedirs(IMG,exist_ok=True)
def font(sz,bold=False):
    return ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf" if bold else "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", sz)
def wrap(d,text,fnt,max_w):
    lines=[]; cur=""
    for w in text.split():
        t=(cur+" "+w).strip()
        if d.textlength(t,font=fnt)<=max_w: cur=t
        else:
            if cur: lines.append(cur)
            cur=w
    if cur: lines.append(cur)
    return lines
def tb(d,x,y,lines,fnt,fill=(30,30,30),lh=None):
    lh=lh or fnt.size+16
    for ln in lines:
        d.text((x,y),ln,font=fnt,fill=fill); y+=lh
    return y
def base(parte,total,sub):
    img=Image.new("RGB",(W,H),(240,243,248)); d=ImageDraw.Draw(img)
    d.rectangle([0,0,W,210],fill=(10,30,70))
    d.text((40,38),"EMPREGO NO BRASIL",font=font(52,True),fill=(255,255,255))
    d.text((40,112),sub,font=font(34),fill=(180,200,230))
    d.text((40,1820),f"{parte} de {total}  •  14/12/2026",font=font(30),fill=(120,130,150))
    return img,d
def card(d,y,h,fill=(255,255,255),outline=None):
    d.rounded_rectangle([30,y,880,y+h],radius=20,fill=fill,outline=outline,width=3 if outline else 1)
def save(img,n,name):
    img.save(f"{OUT}/slide{n}.png"); img.save(f"{IMG}/{name}.png"); print(n,name)
T=16
# 10 inflacao comparada
img,d=base(10,T,"Inflação comparada (12 meses)")
y=260; card(d,y,1120)
yy=tb(d,60,y+36,wrap(d,"INFLAÇÃO EM 12 MESES",font(44,True),780),font(44,True),fill=(10,30,70)); yy+=20
for pais,v,cor in [("Venezuela",306.8,(200,0,0)),("Argentina",33.1,(220,120,20)),("Brasil",4.82,(10,90,180)),("EUA",3.7,(0,120,60))]:
    bw=int(480*min(v,60)/60) if v<100 else 480
    d.text((60,yy),pais,font=font(40,True),fill=(10,30,70))
    d.rounded_rectangle([60,yy+56,60+bw,yy+104],radius=8,fill=cor)
    d.text((72+bw,yy+58),f"{v:.2f}%".replace(".",",").rstrip("0").rstrip(","),font=font(40,True),fill=cor)
    yy+=150
yy=tb(d,60,yy+10,wrap(d,"Brasil: 4,82% em 12 meses até nov/2026, acima do teto da meta (4,5%).",font(38,True),780),font(38,True),fill=(200,0,0))
yy=tb(d,60,yy+10,wrap(d,"Fontes: IBGE (IPCA), INDEC, BCV e BLS. Argentina até out/2026.",font(30),780),font(30),fill=(90,90,90))
save(img,10,"01-inflacao-comparada")
# 11 cesta basica
img,d=base(11,T,"Cesta básica x salário mínimo")
y=260; card(d,y,1120,fill=(255,243,205),outline=(230,190,80))
yy=tb(d,60,y+36,wrap(d,"CESTA BÁSICA (SP) / SALÁRIO MÍNIMO LÍQUIDO",font(42,True),780),font(42,True),fill=(120,80,0)); yy+=16
for yr,v in [("2020",65.3),("2022",70.6),("2024",64.4),("2025",60.3),("set/26",61.5)]:
    bw=int(520*v/80)
    d.text((60,yy+6),yr,font=font(38,True),fill=(10,30,70))
    d.rounded_rectangle([230,yy+4,230+bw,yy+52],radius=8,fill=(220,120,20))
    d.text((242+bw,yy+6),f"{v:.1f}%".replace(".",","),font=font(38,True),fill=(10,30,70)); yy+=92
yy=tb(d,60,yy+14,wrap(d,"Em set/2026, só a cesta básica levava 61,5% do salário mínimo líquido.",font(38,True),780),font(38,True),fill=(120,80,0))
yy=tb(d,60,yy+10,wrap(d,"Salário mínimo 2026: R$ 1.621. Fonte: DIEESE (São Paulo).",font(30),780),font(30),fill=(90,80,50))
save(img,11,"02-cesta-basica-salario-minimo")
# 12 PNAD
img,d=base(12,T,"Desemprego e informalidade (PNAD)")
y=260; card(d,y,1180,fill=(235,240,250),outline=(120,150,200))
yy=tb(d,60,y+36,wrap(d,"DESEMPREGO — PNAD/IBGE",font(44,True),780),font(44,True),fill=(10,30,70)); yy+=14
for yr,v in [("2020",13.7),("2021",14.0),("2023",7.7),("2025",5.6),("ago-out/26",5.1)]:
    bw=int(500*v/16)
    d.text((60,yy+6),yr,font=font(36,True),fill=(10,30,70))
    d.rounded_rectangle([300,yy+4,300+bw,yy+52],radius=8,fill=(10,90,180))
    d.text((312+bw,yy+6),f"{v:.1f}%".replace(".",","),font=font(38,True),fill=(10,30,70)); yy+=88
yy=tb(d,60,yy+16,wrap(d,"Desemprego na mínima: 5,1%. Mas a informalidade segue em 37,5% dos ocupados.",font(40,True),780),font(40,True),fill=(10,30,70))
yy=tb(d,60,yy+10,wrap(d,"Fonte: PNAD Contínua/IBGE, trimestre ago-out/2026.",font(30),780),font(30),fill=(90,90,90))
save(img,12,"03-desemprego-informalidade-pnad")
# 13 reduflacao
img,d=base(13,T,"Reduflação: produto encolhendo")
y=260; card(d,y,1240,fill=(255,243,230),outline=(220,140,60))
yy=tb(d,60,y+36,wrap(d,"REDUFLAÇÃO: MENOS PRODUTO, MESMO PREÇO",font(42,True),780),font(42,True),fill=(120,60,0)); yy+=16
for ln in ["Chocolate: 200g → 90–120g","Biscoito recheado: 200g → 140–170g","Sabão em pó: 1kg → 800g","Óleo de soja: 1L → 900ml","Ovos: 12 → 10 unidades","Papel higiênico: 40m → 30m","Sorvete: 2L → 1,5L","Café torrado: 500g → 450g"]:
    yy=tb(d,60,yy+8,[ln],font(40,True))
yy=tb(d,60,yy+18,wrap(d,"~40% dos produtos de mercado já encolheram. Perda de poder de compra: 3,78% em 2023.",font(38,True),780),font(38,True),fill=(200,0,0))
yy=tb(d,60,yy+10,wrap(d,"Fontes: IDEC/Proteste e IBPT. Compare o preço por kg/litro.",font(30),780),font(30),fill=(90,80,50))
save(img,13,"04-reduflacao")
# 14 Milei x Lula
img,d=base(14,T,"Milei x Lula — mesma régua")
y=260; card(d,y,1180)
yy=tb(d,60,y+36,wrap(d,"MILEI x LULA",font(48,True),780),font(48,True),fill=(10,30,70)); yy+=10
for ln,cor in [("Pobreza (Banco Mundial, 2024):",(10,30,70)),("Argentina 15,2%  •  Brasil 20,6%",(30,30,30)),("Inflação Argentina: 33,1% (out/26)",(30,30,30)),("Pobreza Argentina voltou a 32,3%",(200,0,0)),("Desemprego: Argentina 7,9%",(30,30,30)),("Desemprego: Brasil 5,1%",(0,120,60)),("Pobreza oficial Brasil: 24,8%",(30,30,30))]:
    yy=tb(d,60,yy+10,wrap(d,ln,font(40,True),780),font(40,True),fill=cor)
yy=tb(d,60,yy+18,wrap(d,"Milei cortou gasto e inflação, mas cobrou caro do trabalhador. Lula manteve emprego e renda, financiados com imposto e dívida.",font(36),780),font(36))
yy=tb(d,60,yy+10,wrap(d,"Fontes: Banco Mundial, INDEC e IBGE.",font(30),780),font(30),fill=(90,90,90))
save(img,14,"05-milei-x-lula")
# 15 impostos e divida
img,d=base(15,T,"Cenário: impostos e dívida")
y=260; card(d,y,1180,fill=(255,243,230),outline=(220,140,60))
yy=tb(d,60,y+36,wrap(d,"IMPOSTOS E DÍVIDA SUBINDO EM 2027",font(42,True),780),font(42,True),fill=(120,60,0)); yy+=14
for ln in ["Dívida bruta: 83,7% do PIB","Juros em 12 meses: ~R$ 1,2 trilhão","Selic: 13,75% ao ano","CIDE-Digital: 5% das plataformas","CBS: cobrança desde 01/01/2027","CSLL dos bancos: 20% → 25%"]:
    yy=tb(d,60,yy+10,wrap(d,ln,font(42,True),780),font(42,True))
yy=tb(d,60,yy+18,wrap(d,"Mais imposto e juros altos: a conta chega em preço, crédito caro e empresa fechando.",font(38,True),780),font(38,True),fill=(200,0,0))
yy=tb(d,60,yy+10,wrap(d,"Fontes: Banco Central, Congresso Nacional e Boletim Focus.",font(30),780),font(30),fill=(90,80,50))
save(img,15,"06-impostos-e-divida")
# 16 empresas que abriram
img,d=base(16,T,"Quem abriu / investiu")
y=260; card(d,y,1240,fill=(230,248,238),outline=(80,180,120))
yy=tb(d,60,y+36,wrap(d,"O OUTRO LADO: QUEM INVESTIU",font(44,True),780),font(44,True),fill=(0,100,50)); yy+=12
for ln in ["Taurus (São Leopoldo/RS)","Centro de tecnologia, R$ 196 milhões","STIHL (São Leopoldo/RS)","Receita recorde de R$ 4 bilhões","Toyota — nova fábrica em Sorocaba/SP","BYD — Camaçari/BA","GWM — Iracemápolis/SP"]:
    yy=tb(d,60,yy+10,wrap(d,ln,font(40,True),780),font(40,True))
yy=tb(d,60,yy+18,wrap(d,"Investimento existe, mas concentrado. Não compensa, sozinho, os fechamentos da lista.",font(38,True),780),font(38,True),fill=(0,100,50))
yy=tb(d,60,yy+10,wrap(d,"Dados completos: matheusfs92.github.io/emprego-no-brasil",font(30,True),780),font(30,True),fill=(10,30,70))
save(img,16,"07-empresas-que-investiram")
# patch footers slides 1-9: de 9 -> de 16
for i in range(1,10):
    p=f"/home/hatch/workspace/video-slides-2026-12-14/slide{i}.png"
    im=Image.open(p); dd=ImageDraw.Draw(im)
    dd.rectangle([30,1810,500,1880],fill=(240,243,248))
    dd.text((40,1820),f"{i} de 16  •  14/12/2026",font=font(30),fill=(120,130,150))
    im.save(f"{OUT}/slide{i}.png")
print("done")
