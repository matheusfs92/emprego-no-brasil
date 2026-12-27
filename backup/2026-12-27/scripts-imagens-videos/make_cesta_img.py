from PIL import Image, ImageDraw, ImageFont
W,H=1200,1750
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
block(40,26,["CESTA BÁSICA — SÃO LEOPOLDO (RS)"],font(40,True),fill=(255,255,255))
block(40,95,["Pesquisa do Procon Municipal • dezembro de 2026"],font(27),fill=(190,210,240))
y=210
d.rounded_rectangle([40,y,W-40,y+170],radius=16,fill=(255,255,255))
yy=block(65,y+18,["MENOR PREÇO DA CESTA EM DEZEMBRO:  R$ 805,23"],font(30,True),fill=(200,0,0))
yy=block(65,yy+6,["Aumento de 2,30% em relação a novembro (R$ 787,15)."],font(24),fill=(30,30,30))
block(65,yy+6,["Em outubro era R$ 781,10. São 27 itens: alimentação, higiene pessoal e limpeza."],font(22),fill=(90,90,90))
y+=200
yy=block(40,y,["MAIORES ALTAS EM NOVEMBRO (último detalhe por item divulgado)"],font(24,True),fill=(10,30,70)); y=yy+10
for t in ["Macarrão (1 kg) — R$ 2,99  (+50%)","Frango resfriado (1 kg) — R$ 12,80  (+24%)","Arroz (5 kg) — R$ 17,89  (+20%)"]:
    y=block(60,y,[t],font(24))
y+=10
yy=block(40,y,["MAIORES QUEDAS EM NOVEMBRO"],font(24,True),fill=(10,30,70)); y=yy+10
for t in ["Papel higiênico (4 rolos) — R$ 3,99  (-39%)","Pão (1 kg) — R$ 9,99  (-33%)","Banana (1 kg) — R$ 2,98  (-25%)"]:
    y=block(60,y,[t],font(24))
y+=20
d.rounded_rectangle([40,y,W-40,y+400],radius=16,fill=(255,255,255))
yy=block(65,y+18,["MERCADOS PERTO DO BAIRRO CAMPINA"],font(26,True),fill=(10,30,70)); y=yy+8
for t in ["Mercado Komprão — Rua Ipamoriti, 175, Campina","Macromix Atacado — Av. João Corrêa, 1827","Bourbon Hipermercado — R. Primeiro de Março, 821","Supermercado 2000 — Av. João Alberto, 1408","Viezzer — R. São Joaquim, 1200","Andreazza — Av. Imperatriz Leopoldina, 45","Super Barato — R. São Joaquim, 1568"]:
    y=block(65,y,[t],font(22))
y+=30
yy=block(40,y,wrap("O Procon pesquisa os 27 itens em vários mercados da cidade e divulga só o menor valor total da cesta, não o preço item a item por mercado. Por isso, para comparar mercado por mercado, o jeito é olhar o encarte ou o site de cada um na semana.",font(22),W-80),font(22),fill=(90,90,90))
y=yy+20
block(40,y,["Fontes: Procon São Leopoldo / Prefeitura (nov/2026 e dez/2026, via Portal Dia Dia News 09/12)."],font(20),fill=(120,120,120))
img.save("/home/hatch/workspace/cesta-basica-sao-leopoldo-2026-12-09.png")
print("ok")
