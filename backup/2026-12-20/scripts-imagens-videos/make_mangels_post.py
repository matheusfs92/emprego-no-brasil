# -*- coding: utf-8 -*-
"""Imagem de post sobre a Mangels (Três Corações/MG) - 10/12/2026."""
from PIL import Image, ImageDraw, ImageFont

W, H = 1200, 1260
BG = (18, 22, 30)
CARD = (32, 40, 56)
YELLOW = (255, 193, 7)
RED = (229, 57, 53)
WHITE = (245, 245, 245)
GREY = (176, 184, 196)
GREEN = (76, 175, 80)

def font(size, bold=False):
    path = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf" if bold else "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
    return ImageFont.truetype(path, size)

img = Image.new("RGB", (W, H), BG)
d = ImageDraw.Draw(img)

# faixa superior
d.rectangle([0, 0, W, 10], fill=RED)
d.text((60, 50), "INDÚSTRIA BRASILEIRA EM ALERTA", font=font(34, True), fill=YELLOW)
d.text((60, 100), "MANGELS PARA A PRODUÇÃO", font=font(64, True), fill=WHITE)
d.text((60, 180), "Maior fabricante de botijões de gás do Brasil  •  87 anos de história", font=font(30), fill=GREY)
d.text((60, 222), "Três Corações (MG)  •  Linha de botijões parada a partir de 14/12/2026", font=font(30), fill=GREY)
d.line([60, 275, W - 60, 275], fill=(70, 80, 95), width=2)

def card(y, h, big, big_color, label, sub=""):
    d.rounded_rectangle([60, y, W - 60, y + h], radius=18, fill=CARD)
    d.text((90, y + 18), big, font=font(54, True), fill=big_color)
    d.text((90, y + 88), label, font=font(30, True), fill=WHITE)
    if sub:
        d.text((90, y + 130), sub, font=font(26), fill=GREY)

y = 310
card(y, 185, "170 mil → 40 mil", RED, "botijões por mês", "Queda de 76,5% na produção mensal")
y += 205
card(y, 185, "~400 empregos cortados", RED, "Quadro de 2.200 para 1.800 trabalhadores", "Redução de 18,2% do quadro")
y += 205
card(y, 185, "ZERO pedidos para 2027", YELLOW, "Nenhuma encomenda de botijão para o próximo ano", "Situação inédita em 87 anos, diz o presidente Ivan Ciruelos")
y += 205
card(y, 185, "29 mil → 1,31 milhão", YELLOW, "botijões importados da China", "2025 inteiro x jan–set/2026")

d.text((60, H - 78), "Férias coletivas de 14/12/2026 a 21/01/2027  •  Paralisação só da linha de botijões",
       font=font(24), fill=GREY)
d.text((60, H - 44), "Fontes: Diário do Comércio, Folha de S.Paulo, Gomes News  •  dez/2026",
       font=font(24), fill=GREY)

img.save("/home/hatch/workspace/mangels-paralisacao-2026-12-10.png")
print("ok")
