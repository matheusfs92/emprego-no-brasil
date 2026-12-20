from PIL import Image, ImageDraw, ImageFont
import os
W,H=1920,1080
OUT="/home/hatch/workspace/video-slides-youtube-67-2026-12-17"; os.makedirs(OUT,exist_ok=True)
NAVY=(10,30,70); BG=(240,243,248); RED=(200,0,0); BLUE=(10,90,180); GREEN=(0,120,60); ORANGE=(220,120,20); DARK=(30,30,30); GREY=(90,90,90)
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
def tb(d,x,y,lines,fnt,fill=DARK,lh=None):
    lh=lh or fnt.size+16
    for ln in lines:
        d.text((x,y),ln,font=fnt,fill=fill); y+=lh
    return y
def base(parte,sub):
    img=Image.new("RGB",(W,H),BG); d=ImageDraw.Draw(img)
    d.rectangle([0,0,W,150],fill=NAVY)
    d.text((60,32),"EMPREGO NO BRASIL",font=font(56,True),fill=(255,255,255))
    tw=d.textlength(sub,font=font(38))
    d.text((W-60-tw,52),sub,font=font(38),fill=(180,200,230))
    d.text((60,1010),f"{parte} de 17  •  17/12/2026",font=font(30),fill=(120,130,150))
    s="matheusfs92.github.io/emprego-no-brasil"
    d.text((W-60-d.textlength(s,font=font(30)),1010),s,font=font(30),fill=(120,130,150))
    return img,d
def card(d,x,y,w,h,fill=(255,255,255),outline=None):
    d.rounded_rectangle([x,y,x+w,y+h],radius=24,fill=fill,outline=outline,width=3 if outline else 1)
def bars(d,x,y,rows,label_w=260,bar_max=900,scale=None,fmt=lambda v:f"{v:.1f}%".replace(".",",")):
    yy=y
    for lab,v,cor in rows:
        d.text((x,yy+8),lab,font=font(42,True),fill=NAVY)
        bw=int(bar_max*abs(v)/scale)
        d.rounded_rectangle([x+label_w,yy+6,x+label_w+max(bw,12),yy+58],radius=10,fill=cor)
        d.text((x+label_w+bw+18,yy+8),fmt(v),font=font(42,True),fill=cor if cor==RED else NAVY)
        yy+=88
    return yy

ALL=["1  Grupo Bimbo — Guarapuava/PR — 02/12 — 100+","2  ABB — Contagem/MG — 12/11 — ~300","3  Toyota — Indaiatuba/SP — 30/06 — ~1.500","4  Kohler — Andradas/MG — 31/08 — 400+","5  Isover — São Paulo/SP — 04/07 — ~150","6  Adama — Taquari/RS — 09/11 — 62","7  Medabil — Chapecó/SC — 07/12 — 70","8  Parker Hannifin — Jacareí/SP — 17/07 — ~100","9  Sasazaki — Marília/SP — 25/09 — ~60","10  Morita Motors — Schroeder/SC — 29/10 — 80+","11  Gerdau — Divinópolis/MG — 03/11 — 280","12  Cisam — Pará de Minas/MG — 05/11 — ~70","13  JMN Mineração — MG — 07/10 — 49","14  Cabo Verde — MG — set/26 — ~10","15  Vetorial — Ribas do Rio Pardo/MS — 220 em risco*","16  Nutrien — Brasil — dez/26 — ~800","17  Yaskawa — Diadema/SP — 07/12 — n/inf.","18  Mangels — Três Corações/MG — 14/12 — ~400","19  Globo (Extra) — Brasil — ~50 no Extra","20  Grupo Mateus — Norte/NE — 28 lojas — 6.673","21  Casas Bahia — Brasil — 13/08 — 298 lojas — ~1.900","22  Banco BV — Brasil — nov/26 — 275","23  Inter — Belo Horizonte/MG — 24/11 — ~240","24  Itaú — Brasil — nov/26 — 123","25  Fernanda Yamamoto — SP — dez/26 — n/inf.","26  SBT — São Paulo/SP — cortes 16/12 — 217 comunicados","27  TV Gazeta — São Paulo/SP — 04/12 — ~30","28  Lunelli — Luiz Alves/SC — 09/12 — ~100","29  Grupo Cativa — SC/MS — 07/12 — 184","30  Super Barão — Goiânia/GO — 30/11 — ~800","31  Metalgráfica Iguaçu — Ponta Grossa/PR — 01/12 — ~100","32  Karsten — Ibirama/SC — 27/11 — ~75","33  Haribo — Bauru/SP — jul/26 — ~150","34  Häagen-Dazs — Brasil — 25/08 — n/inf.","35  Mosaic — Brasil — 10/12 — n/inf.","36  Lavoro — Brasil — jul/26 — ~265","37  Âncora Consórcios — Franca/SP — 30/11 — 120+","38  Primo Tedesco — Lages/SC — 30/11 — ~200","39  Pérola Supermercados — Anápolis/GO — 29/11 — ~150","40  Cerâmica Incefra — Cordeirópolis/SP — 03/11 — ~265","41  Calçados Tabita — Igrejinha/RS — mar/26 — ~200","42  Móveis Três Irmãos — Campo Alegre/SC — 10/08 — ~301","43  Fredini (Fictor) — Maravilhas/MG — 01/09 — 303","44  BrasPine — Jaguariaíva/T. Borba/PR — 12/11 — ~180","45  Clicksign — Brasil — dez/26 — 50+","46  Sankhya — Uberlândia/MG — 09/12 — 140","47  Record — São Paulo/SP — até mar/27 — 110","48  Nubank — São Paulo/SP — 03/11 — ~30","49  Galapagos Capital — Brasil — nov/26 — 45","50  Diários Associados — MG/DF — 338 (sindicatos)","51  +Energia — Ribas do Rio Pardo/MS — 11/12 — ~89","52  J. Jacometi — Franca/SP — 15/11 — ~80","53  Calçados Q-Sonho — Três Coroas/RS — 23/11 — ~56","54  Hélios Coletivos — Carazinho/RS — 01/12 — n/inf.","55  Maré Mansa — Currais Novos/RN — 26/11 — n/inf.","56  Inonibrás — Pirapora/MG — out/26 — ~150","57  Rotavi — Várzea da Palma/MG — nov/26 — n/inf.","58  R2 Injetados — Nazaré/BA — 10/12 — 129","59  Nomad — Brasil — 19/11 — ~100","60  Hospital COT — Salvador/BA — 14/12 — n/inf.","61  Ecopaper — Manaus/AM — 14/12 — n/inf.","62  Grupo Ditália — Monte Belo do Sul/RS — ~120","63  RD Station — Florianópolis/SC — ~100 *NOVA*","64  Senior Sistemas — Blumenau/SC — ~50 *NOVA*","65  Grupo Massa — Paraná — >30 *NOVA*","66  Cybelar — interior de SP — n/inf. *NOVA*","67  Banco Sofisa — São Paulo/SP — n/inf. *NOVA*"]

# 1 CAGED + resumo lado a lado
img,d=base(1,"Novo CAGED outubro/2026  •  Empresas fechando")
card(d,60,200,870,795)
yy=tb(d,110,240,["NOVO CAGED — OUT/2026"],font(44,True),fill=NAVY)
yy=tb(d,110,yy+16,["Saldo: +3.271"],font(72,True),fill=GREEN)
for ln in ["Admissões 2.107.702","Desligamentos 2.104.431","Acumulado 2026: +1.263.935","Estoque: 48.374.598","Salário médio: R$ 2.420,63"]:
    yy=tb(d,110,yy+14,[ln],font(44))
yy=tb(d,110,yy+20,wrap(d,"Variação vs out/2025: -96,4% (out/2025: +92.054)",font(42,True),760),font(42,True),fill=RED)
card(d,990,200,870,795)
yy=tb(d,1040,240,["EMPRESAS FECHANDO"],font(44,True),fill=NAVY)
yy=tb(d,1040,yy+16,["67 empresas"],font(84,True),fill=RED)
yy=tb(d,1040,yy+6,["~19.169 vagas afetadas"],font(56,True),fill=RED)
for ln in ["Onde estão: SP 16  •  MG 12  •  nacionais 12","SC 8  •  RS 5  •  PR 4  •  MS 3  •  GO 3","BA 2  •  RN 1  •  AM 1"]:
    yy=tb(d,1040,yy+10,wrap(d,ln,font(38),760),font(38))
yy=tb(d,1040,yy+12,wrap(d,"5 a mais hoje: RD Station, Senior, Grupo Massa, Cybelar, Banco Sofisa",font(42,True),760),font(42,True),fill=RED)
yy=tb(d,1040,yy+8,wrap(d,"+ 12 estabelecimentos (contagem separada)",font(32),760),font(32),fill=GREY)
img.save(f"{OUT}/slide1.png"); print(1)

# 2-4 listas em 2 colunas
for idx,(a,b) in enumerate([(0,22),(22,44),(44,67)]):
    img,d=base(2+idx,f"Todas as empresas ({a+1} a {b})")
    card(d,60,190,1800,790)
    items=ALL[a:b]; half=(len(items)+1)//2
    for col,chunk in enumerate([items[:half],items[half:]]):
        x=90+col*920; yy=240
        for ln in chunk:
            f=font(24,True) if "*NOVA*" in ln else font(26)
            d.text((x,yy),ln,font=f,fill=RED if "*NOVA*" in ln else DARK); yy+=60
    img.save(f"{OUT}/slide{2+idx}.png"); print(2+idx)

# 5 rotatividade
img,d=base(5,"Taxa de rotatividade (DIEESE)")
card(d,60,190,1800,790,fill=(255,243,205),outline=(230,190,80))
yy=tb(d,110,230,["TAXA DE ROTATIVIDADE NO BRASIL"],font(52,True),fill=(120,80,0))
yy=bars(d,110,yy+30,[("2022",49.4,BLUE),("2023",50.3,BLUE),("2024",52.4,BLUE),("2025",52.9,BLUE),("2026*",44.9,ORANGE)],scale=60,bar_max=1100)
yy=tb(d,110,yy+16,wrap(d,"Em 2025, mais da metade do estoque formal passou por desligamento: 52,9%.",font(44,True),1700),font(44,True),fill=(120,80,0))
yy=tb(d,110,yy+8,["*2026 parcial (jan-out). Método DIEESE, dados do Novo CAGED."],font(34),fill=(90,80,50))
img.save(f"{OUT}/slide5.png"); print(5)

# 6 rua
img,d=base(6,"Pessoas em situação de rua")
card(d,60,190,1800,790,fill=(235,240,250),outline=(120,150,200))
yy=tb(d,110,230,["PESSOAS EM SITUAÇÃO DE RUA (CadÚnico)"],font(52,True),fill=NAVY)
yy=bars(d,110,yy+30,[(y,n,BLUE) for y,n in [("2021",158191),("2022",191896),("2023",261653),("2024",327925),("2025",365822)]],
        scale=400000,bar_max=950,fmt=lambda v:f"{v:,}".replace(",","."))
yy=tb(d,110,yy+16,wrap(d,"De 158.191 em 2021 para 365.822 em 2025: +131% em 4 anos.",font(44,True),1700),font(44,True),fill=NAVY)
yy=tb(d,110,yy+8,["CadÚnico é registro, não censo. Fonte: OBPopRua/UFMG."],font(34),fill=GREY)
img.save(f"{OUT}/slide6.png"); print(6)

# 7 servicos
img,d=base(7,"Volume de serviços (PMS/IBGE)")
card(d,60,190,1800,790,fill=(255,243,230),outline=(220,140,60))
yy=tb(d,110,230,["VOLUME DE SERVIÇOS — VARIAÇÃO ANUAL"],font(52,True),fill=(120,60,0))
rows=[(y,v,BLUE if v>=0 else RED) for y,v in [("2021",10.9),("2022",8.3),("2023",2.3),("2024",3.1),("2025",2.8),("out/26",-1.3)]]
yy=bars(d,110,yy+20,rows,scale=12,bar_max=1050,fmt=lambda v:(f"+{v:.1f}%" if v>=0 else f"{v:.1f}%").replace(".",","))
yy=tb(d,110,yy+8,wrap(d,"Out/2026: -1,3%, pior desde fev/2021. Aéreo -14,1%, cargas -5,3%. Fonte: PMS/IBGE.",font(42,True),1700),font(42,True),fill=(120,60,0))
img.save(f"{OUT}/slide7.png"); print(7)

# 8 o que isso mostra
img,d=base(8,"O que isso mostra")
card(d,60,190,1800,790,fill=(220,235,250))
yy=tb(d,110,240,["O QUE ISSO MOSTRA"],font(56,True),fill=NAVY); yy+=20
yy=tb(d,110,yy,wrap(d,"O CAGED de outubro quase zerou (+3.271) e Indústria e Construção fecharam vagas. Só Serviços e Comércio seguraram o saldo positivo — e agora o volume de serviços também encolhe (-1,3%). As notícias ruins de hoje: RD Station (Florianópolis/SC) ~100, estimativa do SINDPD/SC, sem confirmação da empresa; Senior Sistemas (Blumenau/SC) ~50 relatos, sem número oficial; Grupo Massa (PR) >30 cortes, 19 jornalistas; Cybelar fechou 8 lojas no interior de SP em out/2026 + São Manuel em dez/2026, vagas n/inf.; Banco Sofisa (SP) demitiu em 11/12, número apurado pelo sindicato.",font(42),1700),font(42),lh=56)
yy=tb(d,110,yy+14,wrap(d,"~19.169 são os casos encontrados, não o total do Brasil. Próximo CAGED: 30/12/2026.",font(44,True),1700),font(44,True),fill=NAVY)
img.save(f"{OUT}/slide8.png"); print(8)

# 9 Focus 2 colunas
img,d=base(9,"Economia — Boletim Focus 14/12/2026")
card(d,60,190,1800,790,fill=(255,243,230),outline=(220,140,60))
yy=tb(d,110,230,["BOLETIM FOCUS — 14/12/2026 (Banco Central)"],font(52,True),fill=(120,60,0))
left=["IPCA 2026: 5,20% (era 5,18%)","4ª alta seguida, acima do teto da meta","PIB 2026: 1,70% (mantido)","PIB 2027: 0,70% (era 0,71%)"]
right=["9ª queda seguida da previsão","Selic: 13,75% ao ano (Copom manteve)","Projeção fim de 2027: 13%","Dólar fim de 2026: R$ 5,60"]
for x,col in [(110,left),(1010,right)]:
    y2=yy+36
    for ln in col:
        y2=tb(d,x,y2,wrap(d,ln,font(46,True),800),font(46,True),lh=60); y2+=22
yy=tb(d,110,830,wrap(d,"Inflação projetada sobe e crescimento de 2027 cai: juros altos por mais tempo pressionam empresas e empregos.",font(42),1700),font(42),fill=(90,80,50))
img.save(f"{OUT}/slide9.png"); print(9)

# 10 inflacao - numeros grandes lado a lado + barras
img,d=base(10,"Inflação comparada (12 meses)")
card(d,60,190,1800,790)
yy=tb(d,110,230,["INFLAÇÃO EM 12 MESES"],font(56,True),fill=NAVY)
data=[("Venezuela","306,8%",RED),("Argentina","33,1%",ORANGE),("Brasil","4,82%",BLUE),("EUA","3,7%",GREEN)]
x=110
for pais,val,cor in data:
    d.text((x,yy+30),pais,font=font(44,True),fill=NAVY)
    d.text((x,yy+96),val,font=font(88,True),fill=cor)
    x+=450
yy+=245
yy=bars(d,110,yy,[("Venezuela",306.8,RED),("Argentina",33.1,ORANGE),("Brasil",4.82,BLUE),("EUA",3.7,GREEN)],
        label_w=320,scale=320,bar_max=1050,fmt=lambda v:f"{v:.2f}%".replace(".",",").rstrip("0").rstrip(","))
yy=tb(d,110,yy+6,wrap(d,"Brasil: 4,82% em 12 meses até nov/2026, acima do teto da meta (4,5%). Fontes: IBGE (IPCA), INDEC, BCV e BLS. Argentina até out/2026.",font(34,True),1700),font(34,True),fill=RED)
img.save(f"{OUT}/slide10.png"); print(10)

# 11 cesta
img,d=base(11,"Cesta básica x salário mínimo")
card(d,60,190,1800,790,fill=(255,243,205),outline=(230,190,80))
yy=tb(d,110,230,["CESTA BÁSICA (SP) / SALÁRIO MÍNIMO LÍQUIDO"],font(52,True),fill=(120,80,0))
yy=bars(d,110,yy+30,[(y,v,ORANGE) for y,v in [("2020",65.3),("2022",70.6),("2024",64.4),("2025",60.3),("set/26",61.5)]],scale=80,bar_max=1100)
yy=tb(d,110,yy+16,wrap(d,"Em set/2026, só a cesta básica levava 61,5% do salário mínimo líquido. Salário mínimo 2026: R$ 1.621. Fonte: DIEESE (São Paulo).",font(42,True),1700),font(42,True),fill=(120,80,0))
img.save(f"{OUT}/slide11.png"); print(11)

# 12 PNAD
img,d=base(12,"Desemprego e informalidade (PNAD)")
card(d,60,190,1800,790,fill=(235,240,250),outline=(120,150,200))
yy=tb(d,110,230,["DESEMPREGO — PNAD/IBGE"],font(56,True),fill=NAVY)
yy=bars(d,110,yy+24,[(y,v,BLUE) for y,v in [("2020",13.7),("2021",14.0),("2023",7.7),("2025",5.6),("ago-out/26",5.1)]],label_w=340,scale=16,bar_max=1000)
yy=tb(d,110,yy+14,wrap(d,"Desemprego na mínima: 5,1%. Mas a informalidade segue em 37,5% dos ocupados. Fonte: PNAD Contínua/IBGE, trimestre ago-out/2026.",font(44,True),1700),font(44,True),fill=NAVY)
img.save(f"{OUT}/slide12.png"); print(12)

# 13 reduflacao 2 colunas
img,d=base(13,"Reduflação: produto encolhendo")
card(d,60,190,1800,790,fill=(255,243,230),outline=(220,140,60))
yy=tb(d,110,230,["REDUFLAÇÃO: MENOS PRODUTO, MESMO PREÇO"],font(52,True),fill=(120,60,0))
items=["Chocolate: 200g → 90–120g","Biscoito recheado: 200g → 140–170g","Sabão em pó: 1kg → 800g","Óleo de soja: 1L → 900ml","Ovos: 12 → 10 unidades","Papel higiênico: 40m → 30m","Sorvete: 2L → 1,5L","Café torrado: 500g → 450g"]
for x,col in [(110,items[:4]),(1010,items[4:])]:
    y2=yy+36
    for ln in col:
        y2=tb(d,x,y2,[ln],font(43,True)); y2+=34
yy=tb(d,110,760,wrap(d,"~40% dos produtos de mercado já encolheram. Perda de poder de compra: 3,78% em 2023. Fontes: IDEC/Proteste e IBPT. Compare o preço por kg/litro.",font(40,True),1700),font(40,True),fill=RED)
img.save(f"{OUT}/slide13.png"); print(13)

# 14 Milei x Lula lado a lado
img,d=base(14,"Milei x Lula — mesma régua")
yy=tb(d,60,190,["MILEI x LULA"],font(60,True),fill=NAVY)
card(d,60,290,870,460)
y2=tb(d,110,340,["ARGENTINA — MILEI"],font(46,True),fill=BLUE)
for ln,cor in [("Pobreza (Banco Mundial, 2024): 15,2%",DARK),("Inflação: 33,1% (out/26)",DARK),("Pobreza voltou a 32,3%",RED),("Desemprego: 7,9%",DARK)]:
    y2=tb(d,110,y2+16,wrap(d,ln,font(44,True),760),font(44,True),fill=cor)
card(d,990,290,870,460)
y2=tb(d,1040,340,["BRASIL — LULA"],font(46,True),fill=GREEN)
for ln,cor in [("Pobreza (Banco Mundial, 2024): 20,6%",DARK),("Pobreza oficial: 24,8%",DARK),("Desemprego: 5,1%",GREEN),("Inflação: 4,82% em 12 meses",DARK)]:
    y2=tb(d,1040,y2+16,wrap(d,ln,font(44,True),760),font(44,True),fill=cor)
yy=tb(d,60,780,wrap(d,"Milei cortou gasto e inflação, mas cobrou caro do trabalhador. Lula manteve emprego e renda, financiados com imposto e dívida. Fontes: Banco Mundial, INDEC e IBGE.",font(42),1800),font(42))
img.save(f"{OUT}/slide14.png"); print(14)

# 15 impostos 2 colunas
img,d=base(15,"Cenário: impostos e dívida")
card(d,60,190,1800,790,fill=(255,243,230),outline=(220,140,60))
yy=tb(d,110,230,["IMPOSTOS E DÍVIDA SUBINDO EM 2027"],font(56,True),fill=(120,60,0))
items=["Dívida bruta: 83,7% do PIB","Juros em 12 meses: ~R$ 1,2 trilhão","Selic: 13,75% ao ano","CIDE-Digital: 5% das plataformas","CBS: cobrança desde 01/01/2027","CSLL dos bancos: 20% → 25%"]
for x,col in [(110,items[:3]),(1010,items[3:])]:
    y2=yy+44
    for ln in col:
        y2=tb(d,x,y2,wrap(d,ln,font(46,True),800),font(46,True),lh=58); y2+=30
yy=tb(d,110,800,wrap(d,"Mais imposto e juros altos: a conta chega em preço, crédito caro e empresa fechando. Fontes: Banco Central, Congresso Nacional e Boletim Focus.",font(42,True),1700),font(42,True),fill=RED)
img.save(f"{OUT}/slide15.png"); print(15)

# 16 fim da 6x1 / EC 141/2026
img,d=base(16,"Fim da escala 6x1 — já em vigor")
card(d,60,190,1800,790,fill=(230,248,238),outline=(80,180,120))
yy=tb(d,110,230,["FIM DA ESCALA 6x1 — EC 141/2026"],font(56,True),fill=(0,100,50))
left=["Desde 16/12/2026 está em vigor:","42 horas semanais","2 folgas por semana","Sem corte de salário"]
right=["STF manteve o cronograma: 7 a 3","Sem adiamento","Dez/2027: 40 horas semanais","CAGED out/2026 (+3.271) segue o último"]
for x,col in [(110,left),(1010,right)]:
    y2=yy+40
    for ln in col:
        y2=tb(d,x,y2,wrap(d,ln,font(44,True),800),font(44,True),lh=56); y2+=24
yy=tb(d,110,810,wrap(d,"A regra muda para o trabalhador, mas empresas seguem fechando e cortando vagas. Próximo CAGED: 30/12/2026.",font(40,True),1700),font(40,True),fill=(0,100,50))
img.save(f"{OUT}/slide16.png"); print(16)


# 17 quem investiu
img,d=base(17,"Quem abriu / investiu")
card(d,60,190,1800,790,fill=(230,248,238),outline=(80,180,120))
yy=tb(d,110,230,["O OUTRO LADO: QUEM INVESTIU"],font(56,True),fill=(0,100,50))
left=["Quem investiu: 21 casos","Jacaúna (AP): 130 vagas","Rissul (POA/RS): R$ 15 mi, 130","Fibrasa (Serra/ES): 200 vagas"]
right=["St George (Araxá/MG): ~200","Brasbio (Uruçuí/PI): ~180","Promessas: 12 casos","Aclara GO • Cidade Imperial BA","Bistek (Florianópolis/SC): R$ 20 mi, 115"]
for x,col in [(110,left),(1010,right)]:
    y2=yy+40
    for ln in col:
        y2=tb(d,x,y2,wrap(d,ln,font(44,True),800),font(44,True),lh=56); y2+=24
yy=tb(d,110,810,wrap(d,"Investimento existe, mas concentrado. Não compensa, sozinho, os fechamentos da lista. Dados: matheusfs92.github.io/emprego-no-brasil",font(40,True),1700),font(40,True),fill=(0,100,50))
img.save(f"{OUT}/slide17.png"); print(17)

# Thumbnail 1280x720
img=Image.new("RGB",(1280,720),NAVY); d=ImageDraw.Draw(img)
d.rectangle([0,0,1280,26],fill=RED)
yy=tb(d,60,70,["67 EMPRESAS"],font(118,True),fill=(255,255,255))
yy=tb(d,60,yy,["FECHANDO"],font(118,True),fill=(255,80,80))
yy=tb(d,60,yy+26,["~19.169 vagas afetadas"],font(64,True),fill=(255,210,60))
yy=tb(d,60,yy+30,wrap(d,"RD Station, Senior, Grupo Massa, Cybelar e Banco Sofisa",font(52,True),1160),font(52,True),fill=(255,255,255))
d.text((60,640),"EMPREGO NO BRASIL  •  17/12/2026",font=font(36,True),fill=(180,200,230))
img.save("/home/hatch/workspace/atualizacao-67-2026-12-17/thumbnail-youtube-2026-12-17.jpg",quality=92)
print("thumb")
