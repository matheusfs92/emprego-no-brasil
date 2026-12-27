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
d.text((40,95),"Novo CAGED + empresas fechando  •  15/12/2026",font=font(30),fill=(170,190,220))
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
yy=tb(d,70,yy+5,["60 empresas"],font(48,True),fill=(200,0,0))
yy=tb(d,70,yy+5,["~18.581 vagas afetadas"],font(44,True),fill=(200,0,0))
yy=tb(d,70,yy+8,wrap(d,"23 fechando fábrica/unidade  •  5 encerrando operação  •  7 reduzindo produção  •  20 cortando vagas  •  5 fechando lojas / varejo",font(28),1060),font(28))
yy=tb(d,70,yy+6,["Próximo CAGED (nov/2026): 30/12/2026"],font(28,True),fill=(10,60,160))
y=yy+40
d.rounded_rectangle([40,y,1160,y+560],radius=20,fill=(255,235,235))
yy=tb(d,70,y+25,["NOVAS NESTA ATUALIZAÇÃO"],font(34,True),fill=(200,0,0))
yy=tb(d,70,yy+8,["3 novas empresas, +229 vagas informadas:"],font(30,True))
yy=tb(d,70,yy+4,["•  R2 Injetados — Nazaré/BA — 129"],font(28,True))
yy=tb(d,70,yy+4,["  queda da demanda calçadista"],font(28,True))
yy=tb(d,70,yy+4,["•  Nomad — Brasil — ~100"],font(28,True))
yy=tb(d,70,yy+4,["  corte após aporte de R$ 172 mi"],font(28,True))
yy=tb(d,70,yy+4,["•  Hospital COT — Salvador/BA"],font(28,True))
yy=tb(d,70,yy+4,["  falência decretada em 14/12"],font(28,True))
yy=tb(d,70,yy+10,["Ata do Copom 15/12: Selic segue em 13,75%."],font(28))
y=yy+40
yy=tb(d,70,y,wrap(d,"Fonte: MTE / Novo Caged e jornais, até 15/12/2026.",font(26),1120),font(26),fill=(80,90,110))
yy=tb(d,70,yy,wrap(d,"Os números são os casos encontrados, não o total do Brasil.",font(26),1120),font(26),fill=(80,90,110))
im=im.crop((0,0,W,yy+30))
im.save("/home/hatch/workspace/caged-empresas-resumo-2026-12-15.png")
print(im.size)
