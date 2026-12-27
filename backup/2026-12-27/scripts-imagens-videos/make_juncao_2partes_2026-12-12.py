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
    lh=lh or fnt.size+9
    for ln in lines:
        d.text((x,y),ln,font=fnt,fill=fill); y+=lh
    return y

# ---------- IMAGEM 1: CAGED + EMPRESAS (lista 1 a 17) ----------
H1=150+590+20+790+20+260
img=Image.new("RGB",(W,H1),(240,243,248)); d=ImageDraw.Draw(img)
d.rectangle([0,0,W,130],fill=(10,30,70))
d.text((30,22),"EMPREGO NO BRASIL — PARTE 1 DE 2",font=font(36,True),fill=(255,255,255))
d.text((30,78),"Novo CAGED outubro/2026  •  Empresas fechando  •  12/12/2026",font=font(25),fill=(180,200,230))
y=150
d.rounded_rectangle([20,y,580,y+570],radius=16,fill=(255,255,255))
d.rounded_rectangle([600,y,1180,y+570],radius=16,fill=(255,255,255))
yy=tb(d,45,y+18,["NOVO CAGED — OUTUBRO/2026"],font(28,True),fill=(10,30,70))
yy=tb(d,45,yy+6,["Saldo:  +3.271 vagas"],font(32,True),fill=(0,120,60))
for ln in ["Admissões 2.107.702  •  Desligamentos 2.104.431","Acumulado 2026: +1.263.935  •  Estoque: 48.374.598","Salário médio de admissão: R$ 2.420,63"]:
    yy=tb(d,45,yy+4,wrap(d,ln,font(23),470),font(23))
yy=tb(d,45,yy+6,wrap(d,"Variação vs out/2025:  -96,4%  (out/2025: +92.054)",font(23,True),470),font(23,True),fill=(200,0,0))
for ln in ["Setores: Serviços +28.289  •  Comércio +12.595","Agropecuária -10.359  •  Indústria -11.764","Construção -15.486"]:
    yy=tb(d,45,yy+4,wrap(d,ln,font(23),470),font(23))
tb(d,45,yy+8,wrap(d,"Próximo CAGED: 30/12/2026",font(23,True),470),font(23,True),fill=(10,30,70))
yy=tb(d,625,y+18,["EMPRESAS FECHANDO"],font(28,True),fill=(10,30,70))
yy=tb(d,625,yy+6,["49 empresas"],font(28,True),fill=(200,0,0))
yy=tb(d,625,yy+2,["~17.850 vagas afetadas"],font(28,True),fill=(200,0,0))
for ln in ["20 fechando fábrica  •  3 saindo do Brasil","6 reduzindo produção  •  16 cortando vagas","4 fechando lojas / encerrando"]:
    yy=tb(d,625,yy+4,wrap(d,ln,font(23),500),font(23))
yy=tb(d,625,yy+6,wrap(d,"12 NOVAS HOJE: Primo Tedesco, Pérola, Incefra, Tabita, Três Irmãos, Fredini, BrasPine, Clicksign, Sankhya, Record, Nubank e Galapagos — +1.974 vagas",font(23,True),500),font(23,True),fill=(200,0,0))
for ln in ["* Vetorial: 220 empregos em risco, sem demissão","confirmada. Record: 110 previstos até mar/2027.","Fonte: MTE/Caged e jornais, até 12/12/2026"]:
    yy=tb(d,625,yy+4,wrap(d,ln,font(21),500),font(21),fill=(90,90,90))
y2=y+590
d.rounded_rectangle([20,y2,1180,y2+770],radius=16,fill=(255,255,255))
yy=tb(d,45,y2+18,["TODAS AS EMPRESAS — PARTE 1 (1 a 20)"],font(28,True),fill=(10,30,70))
lst1=["1  Grupo Bimbo — Guarapuava/PR — 02/12 — 100+","2  ABB — Contagem/MG — 12/11 — ~300","3  Toyota — Indaiatuba/SP — 30/06 — ~1.500","4  Kohler — Andradas/MG — 31/08 — 400+","5  Isover — São Paulo/SP — 04/07 — ~150","6  Adama — Taquari/RS — 09/11 — 62","7  Medabil — Chapecó/SC — 07/12 — 70","8  Parker Hannifin — Jacareí/SP — 17/07 — ~100","9  Sasazaki — Marília/SP — 25/09 — ~60","10  Morita Motors — Schroeder/SC — 29/10 — 80+","11  Gerdau — Divinópolis/MG — 03/11 — 280","12  Cisam — Pará de Minas/MG — 05/11 — ~70","13  JMN Mineração — MG — 07/10 — 49","14  Cabo Verde — MG — set/26 — ~10","15  Vetorial — Ribas do Rio Pardo/MS — 220 em risco*","16  Nutrien — Brasil — dez/26 — ~800","17  Yaskawa — Diadema/SP — 07/12 — n/inf.","18  Mangels — Três Corações/MG — 14/12 — ~400","19  Globo (Extra) — Brasil — ~50 no Extra","20  Grupo Mateus — Norte/NE — 28 lojas — 6.673"]
yy2=yy+10
for i,ln in enumerate(lst1):
    d.text((45,yy2+i*34),ln,font=font(24),fill=(30,30,30))
y3=y2+790
d.rounded_rectangle([20,y3,1180,y3+240],radius=16,fill=(220,235,250))
yy=tb(d,45,y3+18,["O QUE ISSO MOSTRA (continua na parte 2)"],font(28,True),fill=(10,30,70))
for ln in ["O CAGED de outubro quase zerou (+3.271) e Indústria e","Construção fecharam vagas — justamente onde estão a","maioria das empresas desta lista."]:
    yy=tb(d,45,yy+2,wrap(d,ln,font(25),1090),font(25))
img.save("/home/hatch/workspace/caged-empresas-parte1-2026-12-12.png")
print("parte1",img.size)

# ---------- IMAGEM 2: EMPRESAS (18 a 34) + ROTATIVIDADE + MORADORES DE RUA + PMS ----------
lst2=["21  Casas Bahia — Brasil — 13/08 — 298 lojas — ~1.900","22  Banco BV — Brasil — nov/26 — 275","23  Inter — Belo Horizonte/MG — 24/11 — 200+","24  Itaú — Brasil — nov/26 — 123","25  Fernanda Yamamoto — SP — dez/26 — n/inf.","26  SBT — São Paulo/SP — 14/12 — 164","27  TV Gazeta — São Paulo/SP — 04/12 — ~30","28  Lunelli — Luiz Alves/SC — 09/12 — ~100","29  Grupo Cativa — SC/MS — 07/12 — ~200","30  Super Barão — Goiânia/GO — 30/11 — ~800","31  Metalgráfica Iguaçu — Ponta Grossa/PR — 01/12 — ~100","32  Karsten — Ibirama/SC — 27/11 — ~75","33  Haribo — Bauru/SP — jul/26 — ~150","34  Häagen-Dazs — Brasil — 25/08 — n/inf.","35  Mosaic — Brasil — 10/12 — n/inf.","36  Lavoro — Brasil — jul/26 — ~265","37  Âncora Consórcios — Franca/SP — 30/11 — 120+","38  Primo Tedesco — Lages/SC — 30/11 — ~200 *NOVA*","39  Pérola Supermercados — Anápolis/GO — 29/11 — ~150 *NOVA*","40  Cerâmica Incefra — Cordeirópolis/SP — 03/11 — ~265 *NOVA*","41  Calçados Tabita — Igrejinha/RS — mar/26 — ~200 *NOVA*","42  Móveis Três Irmãos — Campo Alegre/SC — 10/08 — ~301 *NOVA*","43  Fredini (Fictor) — Maravilhas/MG — 01/09 — 303 *NOVA*","44  BrasPine — Jaguariaíva/T. Borba/PR — 12/11 — ~180 *NOVA*","45  Clicksign — Brasil — dez/26 — 50+ *NOVA*","46  Sankhya — Uberlândia/MG — 09/12 — 140 *NOVA*","47  Record — São Paulo/SP — até mar/27 — 110 *NOVA*","48  Nubank — São Paulo/SP — 03/11 — ~30 *NOVA*","49  Galapagos Capital — Brasil — nov/26 — 45 *NOVA*"]
H2=130+20+1080+20+560+20+460+20+540+20+320
img2=Image.new("RGB",(W,H2),(240,243,248)); d=ImageDraw.Draw(img2)
d.rectangle([0,0,W,130],fill=(10,30,70))
d.text((30,22),"EMPREGO NO BRASIL — PARTE 2 DE 2",font=font(36,True),fill=(255,255,255))
d.text((30,78),"Empresas (21 a 49)  •  Rotatividade  •  Moradores de rua  •  12/12/2026",font=font(25),fill=(180,200,230))
y=150
d.rounded_rectangle([20,y,1180,y+1060],radius=16,fill=(255,255,255))
yy=tb(d,45,y+18,["TODAS AS EMPRESAS — PARTE 2 (21 a 49)"],font(28,True),fill=(10,30,70))
yy2=yy+10
for i,ln in enumerate(lst2):
    d.text((45,yy2+i*34),ln,font=font(24),fill=(30,30,30))
y2=y+1080
d.rounded_rectangle([20,y2,1180,y2+540],radius=16,fill=(255,243,205),outline=(230,190,80),width=3)
yy=tb(d,45,y2+18,["TAXA DE ROTATIVIDADE NO BRASIL (método DIEESE — Novo CAGED)"],font(26,True),fill=(120,80,0))
for yr,pct in [("2022",49.4),("2023",50.3),("2024",52.4),("2025",52.9),("2026*",44.9)]:
    bw=int(700*pct/60)
    d.text((45,yy+10),yr,font=font(24,True),fill=(10,30,70))
    d.rounded_rectangle([150,yy+8,150+bw,yy+40],radius=8,fill=(220,120,20) if yr=="2026*" else (10,90,180))
    d.text((160+bw,yy+10),f"{pct:.1f}%".replace(".",","),font=font(24,True),fill=(10,30,70))
    yy+=52
yy+=8
yy=tb(d,45,yy+8,wrap(d,"Em 2025, mais da metade do estoque formal passou por desligamento: 52,9%. Subiu todos os anos, de 49,4% em 2022 para 52,9% em 2025.",font(24,True),1090),font(24,True),fill=(120,80,0))
yy=tb(d,45,yy+6,wrap(d,"*2026 é parcial (jan-out, 10 meses) — não é taxa anual. Não existe taxa oficial por empresa, só o agregado nacional.",font(21),1090),font(21),fill=(90,80,50))
y3=y2+560
d.rounded_rectangle([20,y3,1180,y3+440],radius=16,fill=(235,240,250),outline=(120,150,200),width=3)
yy=tb(d,45,y3+18,["PESSOAS EM SITUAÇÃO DE RUA NO BRASIL (CadÚnico — OBPopRua/UFMG)"],font(26,True),fill=(10,30,70))
for yr,n in [("2021",158191),("2022",191896),("2023",261653),("2024",327925),("2025",365822)]:
    bw=int(700*n/400000)
    d.text((45,yy+10),yr,font=font(24,True),fill=(10,30,70))
    d.rounded_rectangle([150,yy+8,150+bw,yy+40],radius=8,fill=(10,90,180))
    d.text((160+bw,yy+10),f"{n:,}".replace(",","."),font=font(24,True),fill=(10,30,70))
    yy+=52
yy+=8
yy=tb(d,45,yy+6,wrap(d,"De 158.191 em 2021 para 365.822 em 2025: +131% em 4 anos.",font(24,True),1090),font(24,True),fill=(10,30,70))
yy=tb(d,45,yy+4,wrap(d,"CadÚnico é um registro, não um censo. Parte do aumento é o fortalecimento do cadastro e da busca ativa.",font(21),1090),font(21),fill=(90,90,90))
y4=y3+460
d.rounded_rectangle([20,y4,1180,y4+520],radius=16,fill=(255,243,230),outline=(220,140,60),width=3)
yy=tb(d,45,y4+18,["VOLUME DE SERVIÇOS (PMS/IBGE) — VARIAÇÃO ANUAL"],font(26,True),fill=(120,60,0))
for yr,v in [("2021",10.9),("2022",8.3),("2023",2.3),("2024",3.1),("2025",2.8),("out/26",-1.3)]:
    bw=int(700*abs(v)/12)
    d.text((45,yy+10),yr,font=font(24,True),fill=(10,30,70))
    if v>=0:
        d.rounded_rectangle([150,yy+8,150+bw,yy+40],radius=8,fill=(10,90,180))
        d.text((160+bw,yy+10),f"+{v:.1f}%".replace(".",","),font=font(24,True),fill=(10,30,70))
    else:
        d.rounded_rectangle([150,yy+8,150+bw,yy+40],radius=8,fill=(200,0,0))
        d.text((160+bw,yy+10),f"{v:.1f}%".replace(".",","),font=font(24,True),fill=(200,0,0))
    yy+=52
yy+=8
yy=tb(d,45,yy+6,wrap(d,"Out/2026: -1,3% na comparação anual, pior desde fev/2021. Transportes puxaram a queda: aéreo -14,1%, rodoviário de cargas -5,3%.",font(24,True),1090),font(24,True),fill=(120,60,0))
yy=tb(d,45,yy+4,wrap(d,"Serviços é o maior setor da economia e o que segura o CAGED — e agora encolhe. Fonte: IBGE/PMS, @varosbr 10/12/2026.",font(21),1090),font(21),fill=(90,80,50))
y5=y4+540
d.rounded_rectangle([20,y5,1180,y5+340],radius=16,fill=(220,235,250))
yy=tb(d,45,y5+18,["O QUE ISSO MOSTRA"],font(28,True),fill=(10,30,70))
for ln in ["Só Serviços e Comércio seguraram o saldo positivo do","CAGED. A onda de notícias ruins agora atinge também","papel, cerâmica, calçados, móveis, supermercados,","tecnologia, bancos digitais e a TV: Record entra na","lista com 110 postos previstos até março de 2027."]:
    yy=tb(d,45,yy+2,wrap(d,ln,font(25),1090),font(25))
tb(d,45,yy+8,wrap(d,"~17.850 são os casos encontrados, não o total do Brasil. CAGED é o dado oficial nacional.",font(22,True),1090),font(22,True),fill=(10,30,70))
img2.save("/home/hatch/workspace/caged-empresas-parte2-2026-12-12.png")
print("parte2",img2.size)
