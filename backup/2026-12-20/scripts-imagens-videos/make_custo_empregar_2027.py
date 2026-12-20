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

NAVY=(10,30,70); RED=(200,0,0); GREY=(90,90,90)

H=2600
img=Image.new("RGB",(W,H),(240,243,248)); d=ImageDraw.Draw(img)
# header
d.rectangle([0,0,W,190],fill=NAVY)
d.text((30,22),"2027: QUANTO CUSTARÁ",font=font(52,True),fill=(255,255,255))
d.text((30,86),"EMPREGAR NO BRASIL?",font=font(52,True),fill=(250,204,21))
d.text((30,150),"Fim da 6x1 + reoneração da folha + reforma tributária + juros + inflação",font=font(26),fill=(180,200,230))

y=215
# Row1 left: reoneração
d.rounded_rectangle([20,y,590,y+630],radius=16,fill=(255,255,255))
yy=tb(d,45,y+20,["1. REONERAÇÃO DA FOLHA"],font(32,True),fill=NAVY)
yy=tb(d,45,yy+4,wrap(d,"17 setores voltam a pagar contribuição sobre a folha (Lei 14.973/2024):",font(27),500),font(27))
yy+=8
for yr,pct in [("2024",0),("2025",5),("2026",10),("2027",15),("2028",20)]:
    d.text((45,yy+6),yr,font=font(28,True),fill=NAVY)
    bw=int(300*pct/20) if pct else 6
    col=RED if yr in ("2027","2028") else (10,90,180)
    d.rounded_rectangle([150,yy+4,150+bw,yy+42],radius=8,fill=col)
    d.text((165+bw,yy+6),f"{pct}%",font=font(28,True),fill=col)
    yy+=58
yy=tb(d,45,yy+6,wrap(d,"De 2026 para 2027: +50% nessa conta (10% → 15%). Em 2028 dobra (20%).",font(27,True),500),font(27,True),fill=RED)

# Row1 right: fim 6x1
d.rounded_rectangle([610,y,1180,y+630],radius=16,fill=(255,255,255))
yy=tb(d,635,y+20,["2. FIM DA ESCALA 6x1"],font(32,True),fill=NAVY)
yy=tb(d,635,yy+4,wrap(d,"EC 141/2026: 42h semanais de 16/12/2026 e 40h em dez/2027, sem corte de salário.",font(27),500),font(27))
yy+=10
yy=tb(d,635,yy,wrap(d,"Mesmo salário, menos horas = custo por hora trabalhada sobe:",font(27),500),font(27))
yy+=8
for a,b in [("44h → 42h","+4,76%"),("44h → 40h","+10,00%")]:
    d.rounded_rectangle([635,yy,1155,yy+74],radius=12,fill=(255,243,205))
    d.text((660,yy+16),a,font=font(34,True),fill=NAVY)
    tw=d.textlength(b,font=font(38,True))
    d.text((1130-tw,yy+12),b,font=font(38,True),fill=RED)
    yy+=90
yy=tb(d,635,yy+4,wrap(d,"Para manter o mesmo atendimento, a empresa precisa de mais gente — ou produz menos.",font(27),500),font(27))

y+=655
# Row2 left: setores
d.rounded_rectangle([20,y,590,y+690],radius=16,fill=(255,255,255))
yy=tb(d,45,y+20,["3. SETORES MAIS IMPACTADOS"],font(30,True),fill=NAVY)
yy+=10
setores=["Supermercados e varejo","Restaurantes e bares","Hotelaria","Segurança privada","Limpeza e conservação","Saúde e hospitais","Transporte e logística","Indústria","Construção civil","Tecnologia (TI)"]
for s in setores:
    d.text((45,yy),"•  "+s,font=font(29),fill=(30,30,30)); yy+=48
yy=tb(d,45,yy+6,wrap(d,"São os que mais empregam gente em escala — onde hora e folha pesam mais.",font(25),500),font(25),fill=GREY)

# Row2 right: simulação
d.rounded_rectangle([610,y,1180,y+690],radius=16,fill=(235,240,250),outline=(120,150,200),width=3)
yy=tb(d,635,y+20,["4. SIMULAÇÃO DE IMPACTO"],font(30,True),fill=NAVY)
yy=tb(d,635,yy+4,wrap(d,"Empresa de TI, folha de R$ 1 milhão/mês (simulação de @BrandiYeda):",font(26),500),font(26))
yy+=8
for yr,val,extra in [("2026","R$ 1,154 mi/mês","referência"),("2027","R$ 1,301 mi/mês","+12,74%"),("2028","R$ 1,320 mi/mês","+14,38% vs 2026")]:
    d.text((635,yy),yr,font=font(30,True),fill=NAVY)
    d.text((760,yy),val,font=font(30,True),fill=RED if yr!="2026" else (30,30,30))
    yy+=42
    d.text((760,yy),extra,font=font(25),fill=GREY); yy+=48
yy=tb(d,635,yy+4,wrap(d,"Custo extra: ~R$ 147 mil/mês em 2027 e ~R$ 166 mil/mês em 2028. É simulação teórica — varia por setor e porte.",font(26,True),500),font(26,True),fill=NAVY)

y+=715
# Row3 dominó
d.rounded_rectangle([20,y,1180,y+390],radius=16,fill=(255,255,255))
yy=tb(d,45,y+20,["5. O EFEITO DOMINÓ NA ECONOMIA"],font(32,True),fill=NAVY)
yy+=8
for a,b in [("Custos maiores nas empresas","pressão nos preços"),
            ("Revisão de equipes","menos contratações e investimentos"),
            ("Consumo mais fraco","PIB andando mais devagar")]:
    d.text((45,yy),a,font=font(29,True),fill=(30,30,30))
    aw=d.textlength(a,font=font(29,True))
    d.text((60+aw,yy),"→",font=font(29,True),fill=RED)
    d.text((115+aw,yy),b,font=font(29),fill=RED)
    yy+=56
yy+=6
yy=tb(d,45,yy,wrap(d,"E ainda somam: reforma tributária (adaptação e CBS a partir de 2027), juros altos (Selic 13,75%) encarecendo o crédito e inflação acima da meta.",font(27),1090),font(27))

y+=415
# conclusão
d.rounded_rectangle([20,y,1180,y+250],radius=16,fill=NAVY)
yy=tb(d,45,y+22,["CONCLUSÃO"],font(34,True),fill=(250,204,21))
yy=tb(d,45,yy+6,wrap(d,"Em 2027, empregar fica mais caro por vários lados ao mesmo tempo. Quem paga a conta: a empresa no preço, o trabalhador na vaga que não abre — ou os dois.",font(30,True),1090),font(30,True),fill=(255,255,255))
y+=275
yy=tb(d,30,y,wrap(d,"Fontes: Lei 14.973/2024 (reoneração); EC 141/2026 (fim da 6x1). Simulação e ideia inspiradas em @BrandiYeda — x.com/BrandiYeda/status/2132547253827256805 • Emprego no Brasil, 14/12/2026",font(23),1140),font(23),fill=GREY)
img=img.crop((0,0,W,yy+25))
img.save("/home/hatch/workspace/custo-empregar-2027-2026-12-14.png")
print(img.size)
