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
def text_block(d,x,y,lines,fnt,fill=(30,30,30),lh=None):
    lh=lh or fnt.size+8
    for ln in lines:
        d.text((x,y),ln,font=fnt,fill=fill); y+=lh
    return y

img=Image.new("RGB",(W,2900),(240,243,248))
d=ImageDraw.Draw(img)
d.rectangle([0,0,W,130],fill=(10,30,70))
d.text((30,22),"EMPREGO NO BRASIL: NOVO CAGED + EMPRESAS FECHANDO",font=font(34,True),fill=(255,255,255))
d.text((30,78),"CAGED outubro/2026  •  varredura até 10/12/2026  •  TODAS AS EMPRESAS",font=font(24),fill=(180,200,230))

# top two cards
y=150
card_h=500
d.rounded_rectangle([20,y,580,y+card_h],radius=16,fill=(255,255,255))
d.rounded_rectangle([600,y,1180,y+card_h],radius=16,fill=(255,255,255))
yy=text_block(d,45,y+18,["NOVO CAGED — OUTUBRO/2026"],font(27,True),fill=(10,30,70))
yy=text_block(d,45,yy+6,["Saldo:  +3.271 vagas"],font(30,True),fill=(0,120,60))
for ln in ["Admissões 2.107.702  •  Desligamentos 2.104.431","Acumulado 2026: +1.263.935  •  Estoque: 48.374.598","Salário médio de admissão: R$ 2.420,63"]:
    yy=text_block(d,45,yy+4,wrap(d,ln,font(21),470),font(22))
yy=text_block(d,45,yy+6,wrap(d,"Variação vs out/2025:  -96,4%  (out/2025: +92.054)",font(21,True),470),font(22,True),fill=(200,0,0))
for ln in ["Setores: Serviços +28.289  •  Comércio +12.595","Agropecuária -10.359  •  Indústria -11.764","Construção -15.486"]:
    yy=text_block(d,45,yy+4,wrap(d,ln,font(21),470),font(22))
text_block(d,45,yy+8,wrap(d,"Próximo CAGED (nov/2026): esperado em 30/12/2026",font(21,True),470),font(22,True),fill=(10,30,70))

yy=text_block(d,625,y+18,["EMPRESAS FECHANDO / CORTANDO"],font(27,True),fill=(10,30,70))
yy=text_block(d,625,yy+6,["30 empresas"],font(26,True),fill=(200,0,0))
yy=text_block(d,625,yy+2,["~15.166 vagas afetadas"],font(26,True),fill=(200,0,0))
for ln in ["13 fechando fábrica  •  2 saindo do Brasil","2 reduzindo produção  •  11 cortando vagas/gastos  •  2 encerrando"]:
    yy=text_block(d,625,yy+4,wrap(d,ln,font(21),500),font(22))
yy=text_block(d,625,yy+6,wrap(d,"NOVAS HOJE: Lunelli (~100), Cativa (~200) e Super Barão (~800)",font(21,True),500),font(22,True),fill=(200,0,0))
for ln in ["Atualização Globo: jornal Extra fecha 13/12 (~50)","* Vetorial: 220 empregos em risco, sem demissão","confirmada ainda. Extra já estava na lista (Globo).","Fonte: MTE / Novo Caged e jornais, até 10/12/2026"]:
    yy=text_block(d,625,yy+4,wrap(d,ln,font(19),500),font(20),fill=(90,90,90))

# companies list card
y2=y+card_h+20
list_h=1250
d.rounded_rectangle([20,y2,1180,y2+list_h],radius=16,fill=(255,255,255))
yy=text_block(d,45,y2+18,["TODAS AS EMPRESAS — LISTA COMPLETA (1 a 30)"],font(27,True),fill=(10,30,70))
left=["1  Grupo Bimbo — Guarapuava/PR — 02/12 — 100+","2  ABB — Contagem/MG — 12/11 — ~300","3  Toyota — Indaiatuba/SP — 30/06 — ~1.500","4  Kohler — Andradas/MG — 31/08 — 400+","5  Isover — São Paulo/SP — 04/07 — ~150","6  Adama — Taquari/RS — 09/11 — 62","7  Medabil — Chapecó/SC — 07/12 — 70","8  Parker Hannifin — Jacareí/SP — 17/07 — ~100","9  Sasazaki — Marília/SP — 25/09 — ~60","10  Morita Motors — Schroeder/SC — 29/10 — 80+","11  Gerdau — Divinópolis/MG — 03/11 — 280","12  Cisam — Pará de Minas/MG — 05/11 — ~70 *NOVA*"]
right=["13  JMN Mineração — MG — 07/10 — 49 *NOVA*","14  Cabo Verde — MG — set/26 — ~10 *NOVA*","15  Vetorial — Ribas do Rio Pardo/MS — 220 em risco*","16  Nutrien — Brasil — dez/26 — ~800","17  Yaskawa — Diadema/SP — 07/12 — n/inf.","18  Mangels — Três Corações/MG — 14/12 — ~400","19  Globo (Extra) — Brasil — ~50 no Extra","20  Grupo Mateus — Norte/NE — 28 lojas — 6.673","21  Casas Bahia — Brasil — 13/08 — 298 lojas — ~1.9k","22  Banco BV — Brasil — nov/26 — 275","23  Inter — Belo Horizonte/MG — 24/11 — 200+","24  Itaú — Brasil — nov/26 — 123","25  Fernanda Yamamoto — SP — dez/26 — n/inf.","26  SBT — São Paulo/SP — 14/12 — 164 *NOVA*","27  TV Gazeta — São Paulo/SP — 04/12 — ~30","28  Lunelli — Luiz Alves/SC — 09/12 — ~100 *NOVA*","29  Grupo Cativa — SC/MS — 07/12 — ~200 *NOVA*","30  Super Barão — Goiânia/GO — 30/11 — ~800 *NOVA*"]
yy2=yy+10
for i,ln in enumerate(left):
    d.text((45,yy2+i*42),ln,font=font(19),fill=(30,30,30))
for i,ln in enumerate(right):
    d.text((620,yy2+i*42),ln,font=font(19),fill=(30,30,30))
yy=yy2+18*42+15
for ln in ["Fechando fábrica: 1 a 12, 28 e 29  •  Saindo do Brasil: 16 e 17  •  Reduzindo produção: 15 e 18","Cortando vagas/gastos/lojas: 13, 14, 19 a 24, 26 e 27  (JMN e Cabo Verde são mineração, sem retorno)\nEncerrando atividades: 25 e 30 — Fernanda Yamamoto, marca de moda após 17 anos (loja online até 13/12, física até 19/12); Super Barão fecha todas as lojas.","Grupo Mateus: redução líquida de pessoal. Casas Bahia: demissões suspensas por liminar, lojas fechadas.","Gerdau: 278 demissões segundo o MTE em algumas fontes, 280 em outras.","Não somadas aqui: paralisações temporárias sem demissão confirmada — Cedro (~500 em férias),","Itaminas (~300 em férias, já retornaram), CSN e Usiminas (redução temporária)."]:
    yy=text_block(d,45,yy+2,wrap(d,ln,font(21),1090),font(21))
yy=text_block(d,45,yy+8,wrap(d,"~15.166 são os casos encontrados, não o total do Brasil. CAGED é o dado oficial nacional.",font(21,True),1090),font(21,True),fill=(10,30,70))

# turnover box
y3=y2+list_h+20
box_h=500
d.rounded_rectangle([20,y3,1180,y3+box_h],radius=16,fill=(255,243,205),outline=(230,190,80),width=3)
yy=text_block(d,45,y3+18,["TAXA DE ROTATIVIDADE NO BRASIL (método DIEESE — Novo CAGED)"],font(26,True),fill=(120,80,0))
vals=[("2022",49.4),("2023",50.3),("2024",52.4),("2025",52.9),("2026*",44.9)]
for yr,pct in vals:
    bw=int(700*pct/60)
    d.text((45,yy+10),yr,font=font(22,True),fill=(10,30,70))
    d.rounded_rectangle([140,yy+8,140+bw,yy+38],radius=8,fill=(220,120,20) if yr=="2026*" else (10,90,180))
    d.text((150+bw,yy+10),f"{pct:.1f}%".replace(".",","),font=font(22,True),fill=(10,30,70))
    yy+=48
yy+=10
yy=text_block(d,45,yy+10,wrap(d,"Em 2025, mais da metade do estoque formal passou por desligamento: 52,9%. A rotatividade subiu todos os anos, de 49,4% em 2022 para 52,9% em 2025.",font(23,True),1090),font(23,True),fill=(120,80,0))
yy=text_block(d,45,yy+8,wrap(d,"*2026 é parcial (jan-out, 10 meses) — não é taxa anual. Não existe taxa oficial por empresa para as 30 da lista, só o agregado nacional.",font(20),1090),font(20),fill=(90,80,50))

# moradores de rua box
y3b=y3+box_h+20
box2_h=380
d.rounded_rectangle([20,y3b,1180,y3b+box2_h],radius=16,fill=(235,240,250),outline=(120,150,200),width=3)
yy=text_block(d,45,y3b+18,["PESSOAS EM SITUAÇÃO DE RUA NO BRASIL (CadÚnico — OBPopRua/UFMG)"],font(26,True),fill=(10,30,70))
for yr,n in [("2021",158191),("2022",191896),("2023",261653),("2024",327925),("2025",365822)]:
    bw=int(700*n/400000)
    d.text((45,yy+10),yr,font=font(22,True),fill=(10,30,70))
    d.rounded_rectangle([140,yy+8,140+bw,yy+38],radius=8,fill=(10,90,180))
    d.text((150+bw,yy+10),f"{n:,}".replace(",","."),font=font(22,True),fill=(10,30,70))
    yy+=48
yy+=10
yy=text_block(d,45,yy+8,wrap(d,"De 158.191 em 2021 para 365.822 em 2025: +131% em 4 anos.",font(23,True),1090),font(23,True),fill=(10,30,70))
yy=text_block(d,45,yy+6,wrap(d,"CadÚnico é um registro, não um censo. Parte do aumento é o fortalecimento do cadastro e da busca ativa.",font(20),1090),font(20),fill=(90,90,90))

# synthesis
y4=y3b+box2_h+20
syn_h=300
d.rounded_rectangle([20,y4,1180,y4+syn_h],radius=16,fill=(220,235,250))
yy=text_block(d,45,y4+18,["O QUE ISSO MOSTRA"],font(27,True),fill=(10,30,70))
for ln in ["O CAGED de outubro quase zerou (+3.271) e Indústria e Construção","fecharam vagas — justamente onde estão a maioria das empresas","desta lista. Só Serviços e Comércio seguraram o saldo positivo.","A onda agora chega também à mineração e à siderurgia em Minas"]:
    yy=text_block(d,45,yy+2,wrap(d,ln,font(23),1090),font(23))
yy=text_block(d,45,yy+4,wrap(d,"e no Mato Grosso do Sul: Cisam, JMN, Cabo Verde e Vetorial. Agora a crise chega também às emissoras de TV: SBT (164) e TV Gazeta (~30). E ao varejo e ao têxtil: Super Barão fecha todas as lojas (~800) e Lunelli e Cativa fecham fábricas em SC (~300).",font(23,True),1090),font(23,True),fill=(200,0,0))
text_block(d,45,yy+12,wrap(d,"Quer postar essa atualização no Facebook e no X? Peço sua autorização antes.",font(21),1090),font(21),fill=(80,80,80))

img=img.crop((0,0,W,y4+syn_h+20))
img.save("/home/hatch/workspace/caged-empresas-juncao-rotatividade-2026-12-09.png")
print(img.size)
