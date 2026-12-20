from PIL import Image, ImageDraw, ImageFont
import os
W,H=1080,1920
OUT="/home/hatch/workspace/video-slides-67-2026-12-17"; os.makedirs(OUT,exist_ok=True)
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
    lh=lh or fnt.size+14
    for ln in lines:
        d.text((x,y),ln,font=fnt,fill=fill); y+=lh
    return y
def base(parte,total,sub):
    img=Image.new("RGB",(W,H),(240,243,248)); d=ImageDraw.Draw(img)
    d.rectangle([0,0,W,210],fill=(10,30,70))
    d.text((40,38),"EMPREGO NO BRASIL",font=font(52,True),fill=(255,255,255))
    d.text((40,112),sub,font=font(34),fill=(180,200,230))
    d.text((40,1820),f"{parte} de {total}  •  17/12/2026",font=font(30),fill=(120,130,150))
    return img,d

ALL=["1  Grupo Bimbo — Guarapuava/PR — 02/12 — 100+","2  ABB — Contagem/MG — 12/11 — ~300","3  Toyota — Indaiatuba/SP — 30/06 — ~1.500","4  Kohler — Andradas/MG — 31/08 — 400+","5  Isover — São Paulo/SP — 04/07 — ~150","6  Adama — Taquari/RS — 09/11 — 62","7  Medabil — Chapecó/SC — 07/12 — 70","8  Parker Hannifin — Jacareí/SP — 17/07 — ~100","9  Sasazaki — Marília/SP — 25/09 — ~60","10  Morita Motors — Schroeder/SC — 29/10 — 80+","11  Gerdau — Divinópolis/MG — 03/11 — 280","12  Cisam — Pará de Minas/MG — 05/11 — ~70","13  JMN Mineração — MG — 07/10 — 49","14  Cabo Verde — MG — set/26 — ~10","15  Vetorial — Ribas do Rio Pardo/MS — 220 em risco*","16  Nutrien — Brasil — dez/26 — ~800","17  Yaskawa — Diadema/SP — 07/12 — n/inf.","18  Mangels — Três Corações/MG — 14/12 — ~400","19  Globo (Extra) — Brasil — ~50 no Extra","20  Grupo Mateus — Norte/NE — 28 lojas — 6.673","21  Casas Bahia — Brasil — 13/08 — 298 lojas — ~1.900","22  Banco BV — Brasil — nov/26 — 275","23  Inter — Belo Horizonte/MG — 24/11 — ~240","24  Itaú — Brasil — nov/26 — 123","25  Fernanda Yamamoto — SP — dez/26 — n/inf.","26  SBT — São Paulo/SP — cortes 16/12 — 217 comunicados","27  TV Gazeta — São Paulo/SP — 04/12 — ~30","28  Lunelli — Luiz Alves/SC — 09/12 — ~100","29  Grupo Cativa — SC/MS — 07/12 — 184","30  Super Barão — Goiânia/GO — 30/11 — ~800","31  Metalgráfica Iguaçu — Ponta Grossa/PR — 01/12 — ~100","32  Karsten — Ibirama/SC — 27/11 — ~75","33  Haribo — Bauru/SP — jul/26 — ~150","34  Häagen-Dazs — Brasil — 25/08 — n/inf.","35  Mosaic — Brasil — 10/12 — n/inf.","36  Lavoro — Brasil — jul/26 — ~265","37  Âncora Consórcios — Franca/SP — 30/11 — 120+","38  Primo Tedesco — Lages/SC — 30/11 — ~200","39  Pérola Supermercados — Anápolis/GO — 29/11 — ~150","40  Cerâmica Incefra — Cordeirópolis/SP — 03/11 — ~265","41  Calçados Tabita — Igrejinha/RS — mar/26 — ~200","42  Móveis Três Irmãos — Campo Alegre/SC — 10/08 — ~301","43  Fredini (Fictor) — Maravilhas/MG — 01/09 — 303","44  BrasPine — Jaguariaíva/T. Borba/PR — 12/11 — ~180","45  Clicksign — Brasil — dez/26 — 50+","46  Sankhya — Uberlândia/MG — 09/12 — 140","47  Record — São Paulo/SP — até mar/27 — 110","48  Nubank — São Paulo/SP — 03/11 — ~30","49  Galapagos Capital — Brasil — nov/26 — 45","50  Diários Associados — MG/DF — 338 (sindicatos)","51  +Energia — Ribas do Rio Pardo/MS — 11/12 — ~89","52  J. Jacometi — Franca/SP — 15/11 — ~80","53  Calçados Q-Sonho — Três Coroas/RS — 23/11 — ~56","54  Hélios Coletivos — Carazinho/RS — 01/12 — n/inf.","55  Maré Mansa — Currais Novos/RN — 26/11 — n/inf.","56  Inonibrás — Pirapora/MG — out/26 — ~150","57  Rotavi — Várzea da Palma/MG — nov/26 — n/inf.","58  R2 Injetados — Nazaré/BA — 10/12 — 129","59  Nomad — Brasil — 19/11 — ~100","60  Hospital COT — Salvador/BA — 14/12 — n/inf.","61  Ecopaper — Manaus/AM — 14/12 — n/inf.","62  Grupo Ditália — Monte Belo do Sul/RS — ~120","63  RD Station — Florianópolis/SC — ~100 *NOVA*","64  Senior Sistemas — Blumenau/SC — ~50 *NOVA*","65  Grupo Massa — Paraná — >30 *NOVA*","66  Cybelar — interior de SP — n/inf. *NOVA*","67  Banco Sofisa — São Paulo/SP — n/inf. *NOVA*"]
T=11
# Slide 1: CAGED + resumo
img,d=base(1,T,"Novo CAGED outubro/2026  •  Empresas fechando")
y=260
d.rounded_rectangle([30,y,880,y+560],radius=20,fill=(255,255,255))
yy=tb(d,60,y+30,["NOVO CAGED — OUT/2026"],font(38,True),fill=(10,30,70))
yy=tb(d,60,yy+10,["Saldo: +3.271 vagas"],font(54,True),fill=(0,120,60))
for ln in ["Admissões 2.107.702","Desligamentos 2.104.431","Acumulado 2026: +1.263.935","Estoque: 48.374.598","Salário médio: R$ 2.420,63"]:
    yy=tb(d,60,yy+6,[ln],font(36))
yy=tb(d,60,yy+10,wrap(d,"Variação vs out/2025: -96,4% (out/2025: +92.054)",font(36,True),780),font(36,True),fill=(200,0,0))
y=y+600
d.rounded_rectangle([30,y,880,y+720],radius=20,fill=(255,255,255))
yy=tb(d,60,y+30,["EMPRESAS FECHANDO"],font(38,True),fill=(10,30,70))
yy=tb(d,60,yy+10,["67 empresas"],font(54,True),fill=(200,0,0))
yy=tb(d,60,yy+4,["~19.169 vagas afetadas"],font(44,True),fill=(200,0,0))
for ln in ["Onde estão: SP 16  •  MG 12  •  nacionais 12","SC 8  •  RS 5  •  PR 4  •  MS 3  •  GO 3","BA 2  •  RN 1  •  AM 1"]:
    yy=tb(d,60,yy+8,wrap(d,ln,font(36),780),font(36))
yy=tb(d,60,yy+12,wrap(d,"5 a mais hoje: RD Station, Senior Sistemas, Grupo Massa, Cybelar e Banco Sofisa",font(36,True),780),font(36,True),fill=(200,0,0))
yy=tb(d,60,yy+10,wrap(d,"+ 12 estabelecimentos pequenos (contagem separada)",font(32),780),font(32),fill=(90,90,90))
img.save(f"{OUT}/slide1.png"); print("slide1")
# Slides 2-4: listas
for idx,(a,b) in enumerate([(0,22),(22,44),(44,67)]):
    img,d=base(2+idx,T,f"Todas as empresas ({a+1} a {b})")
    y=260
    d.rounded_rectangle([30,y,880,y+1240],radius=20,fill=(255,255,255))
    yy=y+36
    for ln in ALL[a:b]:
        nova="*NOVA*" in ln
        d.text((56,yy),ln,font=font(23,True) if nova else font(25),fill=(200,0,0) if nova else (30,30,30)); yy+=50
    img.save(f"{OUT}/slide{2+idx}.png"); print(f"slide{2+idx}")
# Slide 5: rotatividade
img,d=base(5,T,"Taxa de rotatividade (DIEESE)")
y=260
d.rounded_rectangle([30,y,880,y+980],radius=20,fill=(255,243,205),outline=(230,190,80),width=3)
yy=tb(d,60,y+36,wrap(d,"TAXA DE ROTATIVIDADE NO BRASIL",font(40,True),780),font(40,True),fill=(120,80,0))
yy+=16
for yr,pct in [("2022",49.4),("2023",50.3),("2024",52.4),("2025",52.9),("2026*",44.9)]:
    bw=int(520*pct/60)
    d.text((60,yy+6),yr,font=font(36,True),fill=(10,30,70))
    d.rounded_rectangle([210,yy+4,210+bw,yy+50],radius=8,fill=(220,120,20) if yr=="2026*" else (10,90,180))
    d.text((222+bw,yy+6),f"{pct:.1f}%".replace(".",","),font=font(36,True),fill=(10,30,70))
    yy+=82
yy+=10
yy=tb(d,60,yy,wrap(d,"Em 2025, mais da metade do estoque formal passou por desligamento: 52,9%.",font(36,True),780),font(36,True),fill=(120,80,0))
yy=tb(d,60,yy+8,wrap(d,"*2026 parcial (jan-out). Método DIEESE, dados do Novo CAGED.",font(30),780),font(30),fill=(90,80,50))
img.save(f"{OUT}/slide5.png"); print("slide5")
# Slide 6: moradores de rua
img,d=base(6,T,"Pessoas em situação de rua")
y=260
d.rounded_rectangle([30,y,880,y+980],radius=20,fill=(235,240,250),outline=(120,150,200),width=3)
yy=tb(d,60,y+36,wrap(d,"PESSOAS EM SITUAÇÃO DE RUA (CadÚnico)",font(40,True),780),font(40,True),fill=(10,30,70))
yy+=16
for yr,n in [("2021",158191),("2022",191896),("2023",261653),("2024",327925),("2025",365822)]:
    bw=int(460*n/400000)
    d.text((60,yy+6),yr,font=font(36,True),fill=(10,30,70))
    d.rounded_rectangle([210,yy+4,210+bw,yy+50],radius=8,fill=(10,90,180))
    d.text((222+bw,yy+6),f"{n:,}".replace(",","."),font=font(34,True),fill=(10,30,70))
    yy+=82
yy+=10
yy=tb(d,60,yy,wrap(d,"De 158.191 em 2021 para 365.822 em 2025: +131% em 4 anos.",font(36,True),780),font(36,True),fill=(10,30,70))
yy=tb(d,60,yy+8,wrap(d,"CadÚnico é registro, não censo. Fonte: OBPopRua/UFMG.",font(30),780),font(30),fill=(90,90,90))
img.save(f"{OUT}/slide6.png"); print("slide6")
# Slide 7: serviços
img,d=base(7,T,"Volume de serviços (PMS/IBGE)")
y=260
d.rounded_rectangle([30,y,880,y+1060],radius=20,fill=(255,243,230),outline=(220,140,60),width=3)
yy=tb(d,60,y+36,wrap(d,"VOLUME DE SERVIÇOS — VARIAÇÃO ANUAL",font(40,True),780),font(40,True),fill=(120,60,0))
yy+=16
for yr,v in [("2021",10.9),("2022",8.3),("2023",2.3),("2024",3.1),("2025",2.8),("out/26",-1.3)]:
    bw=int(520*abs(v)/12)
    d.text((60,yy+6),yr,font=font(36,True),fill=(10,30,70))
    if v>=0:
        d.rounded_rectangle([230,yy+4,230+bw,yy+50],radius=8,fill=(10,90,180))
        d.text((242+bw,yy+6),f"+{v:.1f}%".replace(".",","),font=font(36,True),fill=(10,30,70))
    else:
        d.rounded_rectangle([230,yy+4,230+bw,yy+50],radius=8,fill=(200,0,0))
        d.text((242+bw,yy+6),f"{v:.1f}%".replace(".",","),font=font(36,True),fill=(200,0,0))
    yy+=82
yy+=10
yy=tb(d,60,yy,wrap(d,"Out/2026: -1,3%, pior desde fev/2021. Aéreo -14,1%, cargas -5,3%.",font(36,True),780),font(36,True),fill=(120,60,0))
img.save(f"{OUT}/slide7.png"); print("slide7")
# Slide 8: o que isso mostra
img,d=base(8,T,"O que isso mostra")
y=260
d.rounded_rectangle([30,y,880,y+1100],radius=20,fill=(220,235,250))
yy=tb(d,60,y+36,["O QUE ISSO MOSTRA"],font(42,True),fill=(10,30,70))
yy+=14
for ln in wrap(d,"O CAGED de outubro quase zerou (+3.271) e Indústria e Construção fecharam vagas. Só Serviços e Comércio seguraram o saldo positivo — e agora o volume de serviços também encolhe (-1,3%). As notícias ruins de hoje: RD Station (Florianópolis/SC) ~100, estimativa do SINDPD/SC; Senior Sistemas (Blumenau/SC) ~50 relatos; Grupo Massa (PR) >30 cortes; Cybelar fechou lojas no interior de SP, vagas n/inf.; Banco Sofisa (SP) demitiu em 11/12, número apurado pelo sindicato.",font(38),780):
    yy=tb(d,60,yy,[ln],font(38))
yy=tb(d,60,yy+16,wrap(d,"~19.169 são os casos encontrados, não o total do Brasil. Próximo CAGED: 30/12/2026.",font(34,True),780),font(34,True),fill=(10,30,70))
img.save(f"{OUT}/slide8.png"); print("slide8")

# Slide 9: economia Focus
img,d=base(9,T,"Economia — Focus 14/12 e ata do Copom")
y=260
d.rounded_rectangle([30,y,880,y+1060],radius=20,fill=(255,243,230),outline=(220,140,60),width=3)
yy=tb(d,60,y+36,wrap(d,"BOLETIM FOCUS 14/12 + ATA DO COPOM 15/12",font(40,True),780),font(40,True),fill=(120,60,0))
yy+=14
for ln in ["IPCA 2026: 5,20% (era 5,18%)","4ª alta seguida, acima do teto da meta","PIB 2026: 1,70% (mantido)","PIB 2027: 0,70% (era 0,71%)","9ª queda seguida da previsão","Selic: 13,75% ao ano (Copom manteve)","Projeção fim de 2027: 13%","Dólar fim de 2026: R$ 5,60"]:
    yy=tb(d,60,yy+6,wrap(d,ln,font(38,True),780),font(38,True))
yy=tb(d,60,yy+14,wrap(d,"Inflação projetada sobe e crescimento de 2027 cai: juros altos por mais tempo pressionam empresas e empregos.",font(34),780),font(34),fill=(90,80,50))
img.save(f"{OUT}/slide9.png"); print("slide9")

# Slide 10: fim da 6x1 / EC 141/2026
img,d=base(10,T,"Fim da escala 6x1 — já em vigor")
y=260
d.rounded_rectangle([30,y,880,y+1160],radius=20,fill=(230,248,238),outline=(80,180,120),width=3)
yy=tb(d,60,y+36,wrap(d,"FIM DA ESCALA 6x1",font(46,True),780),font(46,True),fill=(0,100,50))
yy=tb(d,60,yy+10,wrap(d,"Desde 16/12/2026 está em vigor:",font(40,True),780),font(40,True))
for ln in ["42 horas semanais","2 folgas por semana","Sem corte de salário"]:
    yy=tb(d,60,yy+14,wrap(d,"•  "+ln,font(46,True),780),font(46,True),fill=(0,100,50))
yy=tb(d,60,yy+24,wrap(d,"O STF manteve, por 7 votos a 3, o cronograma da EC 141/2026, sem adiamento.",font(38),780),font(38))
yy=tb(d,60,yy+16,wrap(d,"Em dezembro de 2027, a jornada cai para 40 horas semanais.",font(38,True),780),font(38,True),fill=(0,100,50))
yy=tb(d,60,yy+16,wrap(d,"CAGED de out/2026 (+3.271) segue o último. Próximo: 30/12/2026.",font(34),780),font(34),fill=(90,90,90))
img.save(f"{OUT}/slide10.png"); print("slide10")

# Slide 11: o outro lado — quem investiu / promessas
img,d=base(11,T,"O outro lado: quem investiu")
y=260
d.rounded_rectangle([30,y,880,y+1320],radius=20,fill=(230,248,238),outline=(80,180,120),width=3)
yy=tb(d,60,y+36,wrap(d,"O OUTRO LADO: QUEM INVESTIU (21)",font(42,True),780),font(42,True),fill=(0,100,50))
yy+=10
for ln in ["Jacaúna (AP) — 130 vagas","Rissul (Porto Alegre/RS) — R$ 15 mi, 130","Fibrasa (Serra/ES) — 200 vagas","St George (Araxá/MG) — ~200 vagas","Brasbio (Uruçuí/PI) — ~180 vagas","Bistek (Florianópolis/SC) — R$ 20 mi, 115 vagas"]:
    yy=tb(d,60,yy+10,wrap(d,"•  "+ln,font(40,True),780),font(40,True))
yy=tb(d,60,yy+24,wrap(d,"PROMESSAS ACOMPANHADAS (12)",font(42,True),780),font(42,True),fill=(0,100,50))
for ln in ["Aclara (GO) — terras raras","Cervejaria Cidade Imperial (BA)"]:
    yy=tb(d,60,yy+10,wrap(d,"•  "+ln,font(40,True),780),font(40,True))
yy=tb(d,60,yy+24,wrap(d,"Investimento existe, mas não compensa sozinho os fechamentos da lista.",font(36),780),font(36),fill=(90,90,90))
yy=tb(d,60,yy+14,wrap(d,"Próximo CAGED: 30/12/2026. Dados: matheusfs92.github.io/emprego-no-brasil",font(32,True),780),font(32,True),fill=(0,100,50))
img.save(f"{OUT}/slide11.png"); print("slide11")
