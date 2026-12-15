from PIL import Image, ImageDraw, ImageFont
import textwrap
W=1200
def font(s,b=False):
    return ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf" if b else "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", s)
def tb(d,x,y,lines,f,fill=(10,30,70),lh=None):
    lh=lh or int(f.size*1.35)
    for ln in lines:
        d.text((x,y),ln,font=f,fill=fill); y+=lh
    return y
def wrap(d,t,f,w):
    out=[]
    for para in t.split("\n"):
        out+=textwrap.wrap(para,width=max(10,int(w/(f.size*0.55)))) or [""]
    return out

H=1560
im=Image.new("RGB",(W,H),(235,238,245)); d=ImageDraw.Draw(im)
d.rectangle([0,0,W,150],fill=(10,25,60))
d.text((40,25),"EMPREGO NO BRASIL",font=font(58,True),fill="white")
d.text((40,95),"Novo CAGED + empresas fechando  •  13/12/2026",font=font(30),fill=(170,190,220))
y=180
d.rounded_rectangle([40,y,1160,y+400],radius=20,fill="white")
yy=tb(d,70,y+25,["NOVO CAGED — OUTUBRO/2026"],font(34,True))
yy=tb(d,70,yy+5,["Saldo:  +3.271 vagas"],font(44,True),fill=(0,120,60))
yy=tb(d,70,yy+5,["-96,4% vs outubro/2025"],font(34,True),fill=(200,0,0))
yy=tb(d,70,yy+8,wrap(d,"Admissões 2.107.702  •  Desligamentos 2.104.431",font(28),1060),font(28))
yy=tb(d,70,yy+2,["Salário médio: R$ 2.420,63"],font(28))
y=yy+40
d.rounded_rectangle([40,y,1160,y+400],radius=20,fill="white")
yy=tb(d,70,y+25,["EMPRESAS FECHANDO / CORTANDO"],font(34,True))
yy=tb(d,70,yy+5,["55 empresas"],font(48,True),fill=(200,0,0))
yy=tb(d,70,yy+5,["~18.202 vagas afetadas"],font(44,True),fill=(200,0,0))
yy=tb(d,70,yy+8,wrap(d,"22 fechando fábrica/unidade  •  4 encerrando operação  •  6 reduzindo produção  •  18 cortando vagas  •  5 fechando lojas / varejo",font(28),1060),font(28))
yy=tb(d,70,yy+6,["Próximo CAGED (nov/2026): 30/12/2026"],font(28,True),fill=(10,60,160))
y=yy+40
d.rounded_rectangle([40,y,1160,y+560],radius=20,fill=(255,235,235))
yy=tb(d,70,y+25,["NOVAS NESTA ATUALIZAÇÃO"],font(34,True),fill=(200,0,0))
yy=tb(d,70,yy+8,["6 novas empresas, +275 vagas informadas:"],font(30,True))
yy=tb(d,70,yy+4,["•  +Energia (MS) ~89  •  J. Jacometi (SP) ~80"],font(28,True))
yy=tb(d,70,yy+4,["•  Q-Sonho (RS) ~56  •  Correio Braziliense até 50"],font(28,True))
yy=tb(d,70,yy+4,["•  Hélios (RS) falência  •  Maré Mansa (RN) falência"],font(28,True))
yy=tb(d,70,yy+4,["SBT atualizado: 217  •  Inter: ~240"],font(28,True))
yy=tb(d,70,yy+10,["Volume de serviços (PMS/IBGE) em out/26: -1,3%, pior desde fev/2021."],font(28))
y=yy+40
yy=tb(d,70,y,wrap(d,"Fonte: MTE / Novo Caged e jornais, até 13/12/2026.",font(26),1120),font(26),fill=(80,90,110))
yy=tb(d,70,yy,wrap(d,"Os números são os casos encontrados, não o total do Brasil.",font(26),1120),font(26),fill=(80,90,110))
im=im.crop((0,0,W,yy+30))
im.save("/home/hatch/workspace/caged-empresas-resumo-2026-12-13.png")
print(im.size)
