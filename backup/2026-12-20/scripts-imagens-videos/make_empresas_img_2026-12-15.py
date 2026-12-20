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

cats=[("Fechando fábrica / unidade",23),("Encerrando operação",5),("Reduzindo produção / paralisando",7),("Cortando vagas / demitindo",20),("Cortando investimento / gastos",0),("Fechando lojas / varejo",5)]
rows=[
 ("1  Grupo Bimbo","Guarapuava/PR","02/12","Fábrica","100+"),
 ("2  ABB","Contagem/MG","12/11","Fábrica","~300"),
 ("3  Toyota","Indaiatuba/SP","30/06","Fábrica","~1.500"),
 ("4  Kohler","Andradas/MG","31/08","Fábrica","400+"),
 ("5  Isover","São Paulo/SP","04/07","Fábrica","~150"),
 ("6  Adama","Taquari/RS","09/11","Fábrica","62"),
 ("7  Medabil","Chapecó/SC","07/12","Fábrica","70"),
 ("8  Parker Hannifin","Jacareí/SP","17/07","Fábrica","~100"),
 ("9  Sasazaki","Marília/SP","25/09","Fábrica","~60"),
 ("10  Morita Motors","Schroeder/SC","29/10","Fábrica","80+"),
 ("11  Gerdau","Divinópolis/MG","03/11","Fábrica","280"),
 ("12  Cisam","Pará de Minas/MG","05/11","Reduzindo","~70"),
 ("13  JMN Mineração","MG","07/10","Reduzindo","49"),
 ("14  Cabo Verde","MG","set/26","Reduzindo","~10"),
 ("15  Vetorial","Ribas do Rio Pardo/MS","11/12","Reduzindo","220*"),
 ("16  Nutrien","Brasil","dez/26","Saindo","~800"),
 ("17  Yaskawa","Diadema/SP","07/12","Saindo","n/inf."),
 ("18  Mangels","Três Corações/MG","14/12","Reduzindo","~400"),
 ("19  Globo (Extra)","Brasil","13/12","Demitindo","~50"),
 ("20  Grupo Mateus","Norte/NE","2025/26","Demitindo","6.673**"),
 ("21  Casas Bahia","Brasil","13/08","Demitindo","~1.900"),
 ("22  Banco BV","Brasil","nov/26","Demitindo","275"),
 ("23  Inter","Belo Horizonte/MG","24/11","Demitindo","~240"),
 ("24  Itaú","Brasil","nov/26","Demitindo","123"),
 ("25  Fernanda Yamamoto","São Paulo/SP","dez/26","Lojas","n/inf."),
 ("26  SBT","São Paulo/SP","14/12","Demitindo","217"),
 ("27  TV Gazeta","São Paulo/SP","04/12","Demitindo","~30"),
 ("28  Lunelli","Luiz Alves/SC","09/12","Fábrica","~100"),
 ("29  Grupo Cativa","SC/MS","07/12","Fábrica","184"),
 ("30  Super Barão","Goiânia/GO","30/11","Lojas","~800"),
 ("31  Metalgráfica Iguaçu","Ponta Grossa/PR","01/12","Fábrica","~100"),
 ("32  Karsten","Ibirama/SC","27/11","Fábrica","~75"),
 ("33  Haribo","Bauru/SP","jul/26","Fábrica","~150"),
 ("34  Häagen-Dazs","Brasil","25/08","Saindo","n/inf."),
 ("35  Mosaic","Brasil","10/12","Demitindo","n/inf."),
 ("36  Lavoro","Brasil (SP/MG/GO)","jul/26","Lojas","~265"),
 ("37  Âncora Consórcios","Franca/SP","30/11","Demitindo","120+"),
 ("38  Primo Tedesco","Lages/SC","30/11","Fábrica","~200"),
 ("39  Pérola Supermerc.","Anápolis/GO","29/11","Lojas","~150"),
 ("40  Cerâmica Incefra","Cordeirópolis/SP","03/11","Reduzindo","~265"),
 ("41  Calçados Tabita","Igrejinha/RS","mar/26","Fábrica","~200"),
 ("42  Móveis Três Irmãos","Campo Alegre/SC","10/08","Fábrica","~301"),
 ("43  Fredini (Fictor)","Maravilhas/MG","01/09","Fábrica","303"),
 ("44  BrasPine","Jaguariaíva/PR","12/11","Demitindo","~180"),
 ("45  Clicksign","Brasil","dez/26","Demitindo","50+"),
 ("46  Sankhya","Uberlândia/MG","09/12","Demitindo","140"),
 ("47  Record","São Paulo/SP","2027","Demitindo","110"),
 ("48  Nubank","São Paulo/SP","03/11","Demitindo","~30"),
 ("49  Galapagos Capital","Brasil","nov/26","Demitindo","45"),
 ("50  Correio Braziliense","Brasília/DF","11/12","Demitindo","até 50"),
 ("51  +Energia","Ribas do Rio Pardo/MS","11/12","Fábrica","~89"),
 ("52  J. Jacometi","Franca/SP","15/11","Demitindo","~80"),
 ("53  Calçados Q-Sonho","Três Coroas/RS","23/11","Fábrica","~56"),
 ("54  Hélios Coletivos","Carazinho/RS","01/12","Encerrando","n/inf."),
 ("55  Maré Mansa","Currais Novos/RN","26/11","Lojas","n/inf."),
 ("56  Inonibrás","Pirapora/MG","out/26","Reduzindo","~150"),
 ("57  Rotavi","Várzea da Palma/MG","nov/26","Fábrica","n/inf."),
 ("58  R2 Injetados","Nazaré/BA","10/12","Demitindo","129"),
 ("59  Nomad","Brasil","19/11","Demitindo","~100"),
 ("60  Hospital COT","Salvador/BA","14/12","Encerrando","n/inf."),
]
H=130+20+180+20+420+20+1010+20+270
img=Image.new("RGB",(W,H),(240,243,248)); d=ImageDraw.Draw(img)
d.rectangle([0,0,W,130],fill=(10,30,70))
d.text((30,22),"EMPRESAS FECHANDO NO BRASIL",font=font(40,True),fill=(255,255,255))
d.text((30,80),"Varredura diária  •  atualizado em 15/12/2026",font=font(25),fill=(180,200,230))
y=150
d.rounded_rectangle([20,y,580,y+160],radius=16,fill=(255,255,255))
d.rounded_rectangle([600,y,1180,y+160],radius=16,fill=(255,255,255))
tb(d,45,y+20,["60 EMPRESAS"],font(36,True),fill=(200,0,0))
tb(d,45,y+85,["encontradas na varredura"],font(23),fill=(90,90,90))
tb(d,625,y+20,["~18.581 VAGAS AFETADAS"],font(36,True),fill=(200,0,0))
tb(d,625,y+85,["soma das vagas informadas"],font(23),fill=(90,90,90))
y2=y+180
d.rounded_rectangle([20,y2,1180,y2+400],radius=16,fill=(255,255,255))
yy=tb(d,45,y2+18,["EMPRESAS POR CATEGORIA"],font(28,True),fill=(10,30,70))
yy+=8
for name,n in cats:
    bw=int(480*n/23)
    d.text((45,yy+8),name,font=font(23,True),fill=(10,30,70))
    if n>0:
        d.rounded_rectangle([560,yy+6,560+bw,yy+38],radius=8,fill=(200,0,0))
    d.text((575+bw,yy+8),str(n),font=font(23,True),fill=(10,30,70))
    yy+=50
y3=y2+420
d.rounded_rectangle([20,y3,1180,y3+990],radius=16,fill=(255,255,255))
yy=tb(d,45,y3+18,["LISTA POR EMPRESA — DATA E CATEGORIA"],font(28,True),fill=(10,30,70))
yy+=12
col_w=565
for col in range(2):
    x0=45+col*col_w
    for i in range(30 if col==0 else 30):
        if col*30+i >= len(rows): break
        r=rows[col*30+i]
        yy2=yy+i*32
        d.text((x0,yy2),r[0],font=font(18,True),fill=(30,30,30))
        d.text((x0+255,yy2),r[1],font=font(18),fill=(60,60,60))
        d.text((x0+460,yy2),r[4],font=font(19,True),fill=(200,0,0))
y4=y3+970
d.rounded_rectangle([20,y4,1180,y4+250],radius=16,fill=(220,235,250))
yy=tb(d,45,y4+14,wrap(d,"* Vetorial: 220 empregos em risco, demissões ainda não confirmadas.  ** Grupo Mateus: redução líquida do quadro, não demissões pontuais.  Âncora: 120+ segundo ex-funcionárias. Record: 110 até mar/2027. Correio Braziliense: até 50, número em divergência. Hélios e Maré Mansa: falência decretada, vagas não informadas. Inonibrás: ~150 é a redução do quadro. R2: 129 segundo Blog do Valente/Recôncavo no Ar. Nomad: ~100 é estimativa de ex-funcionários, empresa não confirmou o número. Hospital COT: falência decretada 14/12, vagas não informadas, cabe recurso.",font(20),1090),font(20),fill=(60,60,60))
tb(d,45,yy+6,wrap(d,"Fonte: G1, UOL, Folha, Estadão, Metrópoles, Valor, Exame, InfoMoney, GZH, NSC, portais regionais e sindicatos, até 15/12/2026. Novas: Blog do Valente/Recôncavo no Ar, Finsiders Brasil e Alô Alô Bahia.",font(20),1090),font(20),fill=(60,60,60))
img.save("/home/hatch/workspace/empresas-fechando-2026-12-15.png")
print("empresas",img.size)
