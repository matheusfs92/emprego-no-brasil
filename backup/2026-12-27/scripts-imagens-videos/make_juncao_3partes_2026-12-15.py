from PIL import Image, ImageDraw, ImageFont
W=1200
def font(sz,bold=False):
    return ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf" if bold else "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", sz)
def wrap(d,text,fnt,max_w):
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
def tb(d,x,y,lines,fnt,fill=(30,30,30),lh=None):
    lh=lh or fnt.size+12
    for ln in lines:
        d.text((x,y),ln,font=fnt,fill=fill); y+=lh
    return y
def header(d,parte,sub):
    d.rectangle([0,0,W,150],fill=(10,30,70))
    d.text((30,24),f"EMPREGO NO BRASIL — PARTE {parte} DE 3",font=font(42,True),fill=(255,255,255))
    d.text((30,90),sub,font=font(28),fill=(180,200,230))

ALL=["1  Grupo Bimbo — Guarapuava/PR — 02/12 — 100+","2  ABB — Contagem/MG — 12/11 — ~300","3  Toyota — Indaiatuba/SP — 30/06 — ~1.500","4  Kohler — Andradas/MG — 31/08 — 400+","5  Isover — São Paulo/SP — 04/07 — ~150","6  Adama — Taquari/RS — 09/11 — 62","7  Medabil — Chapecó/SC — 07/12 — 70","8  Parker Hannifin — Jacareí/SP — 17/07 — ~100","9  Sasazaki — Marília/SP — 25/09 — ~60","10  Morita Motors — Schroeder/SC — 29/10 — 80+","11  Gerdau — Divinópolis/MG — 03/11 — 280","12  Cisam — Pará de Minas/MG — 05/11 — ~70","13  JMN Mineração — MG — 07/10 — 49","14  Cabo Verde — MG — set/26 — ~10","15  Vetorial — Ribas do Rio Pardo/MS — 220 em risco*","16  Nutrien — Brasil — dez/26 — ~800","17  Yaskawa — Diadema/SP — 07/12 — n/inf.","18  Mangels — Três Corações/MG — 14/12 — ~400","19  Globo (Extra) — Brasil — ~50 no Extra","20  Grupo Mateus — Norte/NE — 28 lojas — 6.673","21  Casas Bahia — Brasil — 13/08 — 298 lojas — ~1.900","22  Banco BV — Brasil — nov/26 — 275","23  Inter — Belo Horizonte/MG — 24/11 — ~240","24  Itaú — Brasil — nov/26 — 123","25  Fernanda Yamamoto — SP — dez/26 — n/inf.","26  SBT — São Paulo/SP — 14/12 — 217","27  TV Gazeta — São Paulo/SP — 04/12 — ~30","28  Lunelli — Luiz Alves/SC — 09/12 — ~100","29  Grupo Cativa — SC/MS — 07/12 — 184","30  Super Barão — Goiânia/GO — 30/11 — ~800","31  Metalgráfica Iguaçu — Ponta Grossa/PR — 01/12 — ~100","32  Karsten — Ibirama/SC — 27/11 — ~75","33  Haribo — Bauru/SP — jul/26 — ~150","34  Häagen-Dazs — Brasil — 25/08 — n/inf.","35  Mosaic — Brasil — 10/12 — n/inf.","36  Lavoro — Brasil — jul/26 — ~265","37  Âncora Consórcios — Franca/SP — 30/11 — 120+","38  Primo Tedesco — Lages/SC — 30/11 — ~200","39  Pérola Supermercados — Anápolis/GO — 29/11 — ~150","40  Cerâmica Incefra — Cordeirópolis/SP — 03/11 — ~265","41  Calçados Tabita — Igrejinha/RS — mar/26 — ~200","42  Móveis Três Irmãos — Campo Alegre/SC — 10/08 — ~301","43  Fredini (Fictor) — Maravilhas/MG — 01/09 — 303","44  BrasPine — Jaguariaíva/T. Borba/PR — 12/11 — ~180","45  Clicksign — Brasil — dez/26 — 50+","46  Sankhya — Uberlândia/MG — 09/12 — 140","47  Record — São Paulo/SP — até mar/27 — 110","48  Nubank — São Paulo/SP — 03/11 — ~30","49  Galapagos Capital — Brasil — nov/26 — 45","50  Correio Braziliense — Brasília/DF — 11/12 — até 50","51  +Energia — Ribas do Rio Pardo/MS — 11/12 — ~89","52  J. Jacometi — Franca/SP — 15/11 — ~80","53  Calçados Q-Sonho — Três Coroas/RS — 23/11 — ~56","54  Hélios Coletivos — Carazinho/RS — 01/12 — n/inf.","55  Maré Mansa — Currais Novos/RN — 26/11 — n/inf.","56  Inonibrás — Pirapora/MG — out/26 — ~150","57  Rotavi — Várzea da Palma/MG — nov/26 — n/inf.","58  R2 Injetados — Nazaré/BA — 10/12 — 129 *NOVA*","59  Nomad — Brasil — 19/11 — ~100 *NOVA*","60  Hospital COT — Salvador/BA — 14/12 — n/inf. *NOVA*"]
LF=font(30); LH=46

def listbox(d,y,title,items):
    h=80+len(items)*LH+30
    d.rounded_rectangle([20,y,1180,y+h],radius=16,fill=(255,255,255))
    yy=tb(d,45,y+20,[title],font(32,True),fill=(10,30,70))
    yy+=14
    for i,ln in enumerate(items):
        d.text((45,yy+i*LH),ln,font=LF,fill=(30,30,30))
    return y+h

# ---------- PARTE 1 ----------
H1=150+20+710+20+(80+18*LH+30)+20+300+30
img=Image.new("RGB",(W,H1),(240,243,248)); d=ImageDraw.Draw(img)
header(d,1,"Novo CAGED outubro/2026  •  Empresas fechando  •  15/12/2026")
y=170
d.rounded_rectangle([20,y,580,y+710],radius=16,fill=(255,255,255))
d.rounded_rectangle([600,y,1180,y+710],radius=16,fill=(255,255,255))
yy=tb(d,45,y+20,["NOVO CAGED — OUT/2026"],font(30,True),fill=(10,30,70))
yy=tb(d,45,yy+8,["Saldo:  +3.271 vagas"],font(38,True),fill=(0,120,60))
for ln in ["Admissões 2.107.702","Desligamentos 2.104.431","Acumulado 2026: +1.263.935","Estoque: 48.374.598","Salário médio: R$ 2.420,63"]:
    yy=tb(d,45,yy+4,[ln],font(27))
yy=tb(d,45,yy+8,wrap(d,"Variação vs out/2025: -96,4% (out/2025: +92.054)",font(27,True),470),font(27,True),fill=(200,0,0))
for ln in ["Serviços +28.289 • Comércio +12.595","Agropecuária -10.359","Indústria -11.764","Construção -15.486"]:
    yy=tb(d,45,yy+4,wrap(d,ln,font(27),470),font(27))
tb(d,45,yy+10,["Próximo CAGED: 30/12/2026"],font(27,True),fill=(10,30,70))
yy=tb(d,625,y+20,["EMPRESAS FECHANDO"],font(30,True),fill=(10,30,70))
yy=tb(d,625,yy+8,["60 empresas"],font(36,True),fill=(200,0,0))
yy=tb(d,625,yy+2,["~18.581 vagas afetadas"],font(32,True),fill=(200,0,0))
for ln in ["23 fechando fábrica/unidade","5 encerrando operação","7 reduzindo produção","20 cortando vagas","5 fechando lojas / varejo"]:
    yy=tb(d,625,yy+4,[ln],font(27))
yy=tb(d,625,yy+8,wrap(d,"3 a mais: R2 (Nazaré/BA, 129), Nomad (~100) e Hospital COT (Salvador/BA, falência)",font(27,True),500),font(27,True),fill=(200,0,0))
for ln in ["* Vetorial: 220 em risco. SBT atualizado: 217 (164+53). Inter: ~240.","Fonte: MTE/Caged e jornais, até 15/12/2026"]:
    yy=tb(d,625,yy+6,wrap(d,ln,font(23),500),font(23),fill=(90,90,90))
y=listbox(d,y+730,"TODAS AS EMPRESAS — PARTE 1 (1 a 18)",ALL[0:18])+20
d.rounded_rectangle([20,y,1180,y+300],radius=16,fill=(220,235,250))
yy=tb(d,45,y+20,["O QUE ISSO MOSTRA (continua na parte 2)"],font(32,True),fill=(10,30,70))
for ln in ["O CAGED de outubro quase zerou (+3.271) e Indústria e","Construção fecharam vagas — justamente onde estão a","maioria das empresas desta lista."]:
    yy=tb(d,45,yy+4,[ln],font(29))
img.save("/home/hatch/workspace/caged-empresas-parte1de3-2026-12-15.png")
print("parte1de3",img.size)

# ---------- PARTE 2 ----------
H2=150+20+(80+18*LH+30)+20+640+30
img=Image.new("RGB",(W,H2),(240,243,248)); d=ImageDraw.Draw(img)
header(d,2,"Empresas (19 a 36)  •  Rotatividade  •  15/12/2026")
y=listbox(d,170,"TODAS AS EMPRESAS — PARTE 2 (19 a 36)",ALL[18:36])+20
d.rounded_rectangle([20,y,1180,y+640],radius=16,fill=(255,243,205),outline=(230,190,80),width=3)
yy=tb(d,45,y+20,["TAXA DE ROTATIVIDADE (método DIEESE — Novo CAGED)"],font(30,True),fill=(120,80,0))
yy+=10
for yr,pct in [("2022",49.4),("2023",50.3),("2024",52.4),("2025",52.9),("2026*",44.9)]:
    bw=int(680*pct/60)
    d.text((45,yy+8),yr,font=font(28,True),fill=(10,30,70))
    d.rounded_rectangle([170,yy+6,170+bw,yy+44],radius=8,fill=(220,120,20) if yr=="2026*" else (10,90,180))
    d.text((182+bw,yy+8),f"{pct:.1f}%".replace(".",","),font=font(28,True),fill=(10,30,70))
    yy+=60
yy+=6
yy=tb(d,45,yy+8,wrap(d,"Em 2025, mais da metade do estoque formal passou por desligamento: 52,9%. Subiu todos os anos, de 49,4% em 2022 para 52,9% em 2025.",font(28,True),1090),font(28,True),fill=(120,80,0))
yy=tb(d,45,yy+6,wrap(d,"*2026 é parcial (jan-out, 10 meses) — não é taxa anual. Não existe taxa oficial por empresa, só o agregado nacional.",font(24),1090),font(24),fill=(90,80,50))
img.save("/home/hatch/workspace/caged-empresas-parte2de3-2026-12-15.png")
print("parte2de3",img.size)

# ---------- PARTE 3 ----------
H3=150+20+(80+24*LH+30)+20+560+20+640+20+420+30
img=Image.new("RGB",(W,H3),(240,243,248)); d=ImageDraw.Draw(img)
header(d,3,"Empresas (37 a 60)  •  Moradores de rua  •  Serviços  •  15/12/2026")
y=listbox(d,170,"TODAS AS EMPRESAS — PARTE 3 (37 a 60)",ALL[36:60])+20
d.rounded_rectangle([20,y,1180,y+560],radius=16,fill=(235,240,250),outline=(120,150,200),width=3)
yy=tb(d,45,y+20,["PESSOAS EM SITUAÇÃO DE RUA (CadÚnico — OBPopRua/UFMG)"],font(30,True),fill=(10,30,70))
yy+=10
for yr,n in [("2021",158191),("2022",191896),("2023",261653),("2024",327925),("2025",365822)]:
    bw=int(680*n/400000)
    d.text((45,yy+8),yr,font=font(28,True),fill=(10,30,70))
    d.rounded_rectangle([170,yy+6,170+bw,yy+44],radius=8,fill=(10,90,180))
    d.text((182+bw,yy+8),f"{n:,}".replace(",","."),font=font(28,True),fill=(10,30,70))
    yy+=60
yy+=6
yy=tb(d,45,yy+6,wrap(d,"De 158.191 em 2021 para 365.822 em 2025: +131% em 4 anos.",font(28,True),1090),font(28,True),fill=(10,30,70))
yy=tb(d,45,yy+4,wrap(d,"CadÚnico é um registro, não um censo. Parte do aumento é o fortalecimento do cadastro e da busca ativa.",font(24),1090),font(24),fill=(90,90,90))
y=y+580
d.rounded_rectangle([20,y,1180,y+640],radius=16,fill=(255,243,230),outline=(220,140,60),width=3)
yy=tb(d,45,y+20,["VOLUME DE SERVIÇOS (PMS/IBGE) — VARIAÇÃO ANUAL"],font(30,True),fill=(120,60,0))
yy+=10
for yr,v in [("2021",10.9),("2022",8.3),("2023",2.3),("2024",3.1),("2025",2.8),("out/26",-1.3)]:
    bw=int(680*abs(v)/12)
    d.text((45,yy+8),yr,font=font(28,True),fill=(10,30,70))
    if v>=0:
        d.rounded_rectangle([170,yy+6,170+bw,yy+44],radius=8,fill=(10,90,180))
        d.text((182+bw,yy+8),f"+{v:.1f}%".replace(".",","),font=font(28,True),fill=(10,30,70))
    else:
        d.rounded_rectangle([170,yy+6,170+bw,yy+44],radius=8,fill=(200,0,0))
        d.text((182+bw,yy+8),f"{v:.1f}%".replace(".",","),font=font(28,True),fill=(200,0,0))
    yy+=60
yy+=6
yy=tb(d,45,yy+6,wrap(d,"Out/2026: -1,3% na comparação anual, pior desde fev/2021. Transportes puxaram a queda: aéreo -14,1%, rodoviário de cargas -5,3%.",font(28,True),1090),font(28,True),fill=(120,60,0))
yy=tb(d,45,yy+4,wrap(d,"Serviços é o maior setor da economia e o que segura o CAGED — e agora encolhe. Fonte: IBGE/PMS.",font(24),1090),font(24),fill=(90,80,50))
y=y+660
d.rounded_rectangle([20,y,1180,y+420],radius=16,fill=(220,235,250))
yy=tb(d,45,y+20,["O QUE ISSO MOSTRA"],font(32,True),fill=(10,30,70))
for ln in ["Só Serviços e Comércio seguraram o saldo do CAGED.","Notícias ruins: R2 demite 129 na Bahia, Nomad corta","~100 após aporte e o Hospital COT tem falência decretada.","Ata do Copom 15/12: Selic segue em 13,75%."]:
    yy=tb(d,45,yy+4,[ln],font(29))
tb(d,45,yy+10,wrap(d,"~18.581 são os casos encontrados, não o total do Brasil. CAGED é o dado oficial nacional.",font(25,True),1090),font(25,True),fill=(10,30,70))
img.save("/home/hatch/workspace/caged-empresas-parte3de3-2026-12-15.png")
print("parte3de3",img.size)
