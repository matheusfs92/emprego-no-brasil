from PIL import Image, ImageDraw, ImageFont

W, H = 1200, 1350
img = Image.new("RGB", (W, H), (245,247,250))
d = ImageDraw.Draw(img)

def font(sz, bold=False):
    p = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf" if bold else "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
    return ImageFont.truetype(p, sz)

def wrap(text, fnt, max_w):
    lines=[]
    for para in text.split("\n"):
        cur=""
        for w in para.split():
            t=(cur+" "+w).strip()
            if d.textlength(t, font=fnt) <= max_w: cur=t
            else:
                if cur: lines.append(cur)
                cur=w
        if cur: lines.append(cur)
    return lines

def block(x, y, w, lines, fnt, fill=(30,30,30), spacing=8):
    for ln in lines:
        d.text((x, y), ln, font=fnt, fill=fill)
        y += fnt.size + spacing
    return y

d.rectangle([0,0,W,180], fill=(10,42,94))
block(40, 26, W-80, ["TAXA DE ROTATIVIDADE NO BRASIL"], font(46, True), fill=(255,255,255))
block(40, 95, W-80, ["Quantos trabalhadores formais trocam de emprego por ano"], font(27), fill=(190,210,240))

y=210
block(40, y, W-80, wrap("Método DIEESE: desligamentos do ano divididos pelo estoque médio de vínculos. É a taxa de reposição do mercado formal.", font(25), W-80), font(25))
y=290
# bars
vals = [("2022", 49.4, "22,6 mi adm. • 20,6 mi desl."), ("2023", 50.3, "23,3 mi adm. • 21,8 mi desl."), ("2024", 52.4, "25,6 mi adm. • 23,9 mi desl."), ("2025", 52.9, "26,6 mi adm. • 25,3 mi desl."), ("2026*", 44.9, "jan-out: 23,0 mi adm. • 21,8 mi desl.")]
bar_x0, bar_w_max = 180, 800
row_h = 130
for i,(yr, pct, detail) in enumerate(vals):
    yy = y + i*row_h
    d.text((40, yy+18), yr, font=font(30, True), fill=(10,42,94))
    bw = int(bar_w_max * pct / 60)
    color = (220,120,20) if yr=="2026*" else (10,90,180)
    d.rounded_rectangle([bar_x0, yy, bar_x0+bw, yy+55], radius=10, fill=color)
    d.text((bar_x0+bw+15, yy+12), f"{pct:.1f}%".replace(".", ","), font=font(32, True), fill=(10,42,94))
    d.text((bar_x0, yy+65), detail, font=font(22), fill=(90,90,90))
y += len(vals)*row_h + 10
d.rounded_rectangle([40, y, W-40, y+150], radius=16, fill=(255,243,205), outline=(230,190,80), width=3)
block(65, y+18, W-130, wrap("Em 2025, mais da metade do estoque formal passou por desligamento: 52,9%. A rotatividade subiu todos os anos, de 49,4% em 2022 para 52,9% em 2025.", font(26, True), W-130), font(26, True), fill=(120,80,0))
y += 175
block(40, y, W-80, wrap("• *2026 é parcial (jan-out, 10 meses) — não é taxa anual. Anualizada, ficaria perto de 54%. O ano fecha só com os dados de dezembro, em janeiro de 2027.", font(23), W-80), font(23), fill=(80,80,80))
y += 75
block(40, y, W-80, wrap("• Não existe taxa de rotatividade oficial por empresa para as 24 empresas da lista — o CAGED divulga o agregado nacional e por setor, não por empresa.", font(23), W-80), font(23), fill=(80,80,80))
y += 75
block(40, y, W-80, wrap("Fontes: Novo CAGED / MTE — balanços anuais 2022 a 2025 e jan-out/2026. Cálculo pelo método DIEESE.", font(20), W-80), font(20), fill=(120,120,120))
img.save("/home/hatch/workspace/rotatividade-brasil-2022-2026.png")
print("ok")
