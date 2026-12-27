from PIL import Image, ImageDraw, ImageFont
import textwrap

W, H = 1200, 1450
bg = (245, 247, 250)
img = Image.new("RGB", (W, H), bg)
d = ImageDraw.Draw(img)

def font(sz, bold=False):
    for p in ["/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf" if bold else "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"]:
        try:
            return ImageFont.truetype(p, sz)
        except Exception:
            pass
    return ImageFont.load_default()

def wrap_text(draw, text, fnt, max_w):
    lines=[]
    for para in text.split("\n"):
        words=para.split()
        cur=""
        for w in words:
            t=(cur+" "+w).strip()
            if draw.textlength(t, font=fnt) <= max_w:
                cur=t
            else:
                if cur: lines.append(cur)
                cur=w
        if cur: lines.append(cur)
    return lines

def block(x, y, w, lines, fnt, fill=(30,30,30), align="left", spacing=8):
    for ln in lines:
        if align=="center":
            tw=d.textlength(ln, font=fnt)
            d.text((x+(w-tw)/2, y), ln, font=fnt, fill=fill)
        else:
            d.text((x, y), ln, font=fnt, fill=fill)
        y += fnt.size + spacing
    return y

# header
d.rectangle([0,0,W,190], fill=(10,42,94))
block(40, 28, W-80, wrap_text(d, "POBREZA: BRASIL x ARGENTINA", font(52, True), W-80), font(52, True), fill=(255,255,255))
block(40, 100, W-80, wrap_text(d, "A mesma régua muda tudo — entenda a comparação", font(28), W-80), font(28), fill=(190,210,240))
y=220
block(40, y, W-80, wrap_text(d, "O post de Desiree Rugani (08/12) diz: com o critério da Argentina, 70% dos brasileiros seriam pobres; com o critério do Brasil, a pobreza na Argentina cairia para 11%.", font(26), W-80), font(26))
y=330
# verdict box
d.rounded_rectangle([40, y, W-40, y+110], radius=16, fill=(255,243,205), outline=(230,190,80), width=3)
block(65, y+18, W-130, wrap_text(d, "VEREDITO: é uma ESTIMATIVA, não um dado oficial. A conta dos 70% é plausível, mas as réguas medem coisas diferentes.", font(26, True), W-130), font(26, True), fill=(120,80,0))
y+=140

# two columns
col_w=540
for x, title, color, items in [
    (40, "BRASIL — oficial", (0,120,70), [
        ("Pobreza oficial (IBGE, 2025):", "24,8% — 52,8 mi de pessoas"),
        ("Linha usada:", "US$ 8,30/dia — R$ 773/mês por pessoa"),
        ("Extrema pobreza:", "4,6% — 9,8 mi de pessoas"),
        ("Com a régua da Argentina:", "~70% (estimativa, não oficial)"),
    ]),
    (620, "ARGENTINA — oficial", (0,90,180), [
        ("Pobreza oficial (INDEC, 1º sem/2026):", "32,3%"),
        ("Linha usada:", "Canasta Básica Total — ~R$ 1.850/mês por adulto"),
        ("Com a régua do Brasil:", "~11% (estimativa, não oficial)"),
        ("Pela régua do Banco Mundial:", "11,2% em 2025"),
    ]),
]:
    d.rounded_rectangle([x, y, x+col_w, y+430], radius=16, fill=(255,255,255), outline=color, width=4)
    block(x+25, y+20, col_w-50, [title], font(30, True), fill=color)
    yy=y+75
    for label, val in items:
        yy=block(x+25, yy, col_w-50, wrap_text(d, label, font(24), col_w-50), font(24), fill=(90,90,90))
        yy=block(x+25, yy, col_w-50, wrap_text(d, val, font(27, True), col_w-50), font(27, True))
        yy+=12
y+=460
block(40, y, W-80, ["POR QUE OS NÚMEROS MUDAM TANTO?"], font(30, True), fill=(10,42,94))
y+=50
for t in [
    "• Argentina: cesta completa — comida + aluguel, transporte, saúde, roupa e educação.",
    "• Brasil (IBGE): linha de renda do Banco Mundial — US$ 8,30/dia, sem cesta de moradia.",
    "• A linha argentina (~R$ 1.850) fica acima da renda mediana brasileira (R$ 1.490) — por isso mais da metade do Brasil cairia abaixo dela.",
    "• Na MESMA régua (Banco Mundial, US$ 8,30/dia): Argentina 11,2% x Brasil 19,5% em 2025.",
]:
    y=block(40, y, W-80, wrap_text(d, t, font(25), W-80), font(25))
    y+=6
y+=10
d.rounded_rectangle([40, y, W-40, y+90], radius=14, fill=(10,42,94))
block(65, y+15, W-130, wrap_text(d, "Conclusão: comparar os números oficiais direto é enganoso. Cada país usa uma régua diferente.", font(26, True), W-130), font(26, True), fill=(255,255,255))
y+=110
block(40, y, W-80, wrap_text(d, "Fontes: IBGE (04/12/2026) • INDEC • Banco Mundial • Post @desireerugani, 08/12/2026", font(20), W-80), font(20), fill=(120,120,120))

img.save("/home/hatch/workspace/pobreza-brasil-argentina-2026-12-09.png")
print("ok", img.size)
