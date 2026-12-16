#!/usr/bin/env python3
"""Vídeo curto diário — Emprego no Brasil (Matheus Farias).

Lê dados.json + estado.json (último caso já virado vídeo).
- Sem empresa nova desde o estado: imprime
  {"gerou": false, "motivo": "sem notícia ruim nova"} e não gera nada.
- Com caso novo confirmado (já entrou em dados.json): gera roteiro .txt,
  narração pt-BR (TTS avocado_v2:vdc_31875_pt_br) e vídeo vertical
  1080x1920 com 4 telas nativas, pronto para autorização.
  NÃO posta em rede social. Atualiza o estado só depois de gerar.
- --teste / --dry-run: gera UM exemplo com a última empresa da lista,
  com TESTE no nome do arquivo e nas telas, sem tocar no estado.

Fechamento/corte é notícia ruim / más notícias. Nunca o contrário.

Uso:
  python3 video_curto.py            # modo normal (só gera se houver caso novo)
  python3 video_curto.py --teste    # exemplo demonstrável, sem marcar estado
  python3 video_curto.py --dados caminho/dados.json --estado caminho/estado.json

Requisitos: Pillow, ffmpeg/ffprobe e o TTS /opt/hatch/bin/tts (mesmo
mecanismo dos vídeos completos: make_audio_videos_*.py +
make_video_vertical_*.py). Sem o TTS o script falha sem atualizar o
estado; nesse caso o roteiro .txt já gerado pode ser narrado depois.
"""
import argparse
import json
import os
import re
import subprocess
import sys
import unicodedata
from concurrent.futures import ThreadPoolExecutor
from datetime import date
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

# Voz da narração (pt-BR, masculina, calma). Não trocar sem o Matheus pedir.
VOZ_TTS = "avocado_v2:vdc_31875_pt_br"
TTS_BIN = "/opt/hatch/bin/tts"
W, H = 1080, 1920
SITE = "matheusfs92.github.io/emprego-no-brasil"
MESES = ["janeiro", "fevereiro", "março", "abril", "maio", "junho", "julho",
         "agosto", "setembro", "outubro", "novembro", "dezembro"]
AQUI = Path(__file__).resolve().parent


def log(*a):
    print(*a, file=sys.stderr, flush=True)


def slug(texto):
    t = unicodedata.normalize("NFKD", texto).encode("ascii", "ignore").decode()
    return re.sub(r"[^a-z0-9]+", "-", t.lower()).strip("-")[:40] or "empresa"


def num_pt(n):
    return f"{int(n):,}".replace(",", ".")


def vagas_fala(vagas):
    """Frase falada a partir do campo vagas do dados.json."""
    v = str(vagas).strip()
    if v.lower().startswith("não informado"):
        return "O número de vagas afetadas não foi informado"
    detalhe = ""
    m = re.search(r"\(([^)]*)\)", v)
    if m:
        detalhe = f" ({m.group(1)})"
        v = v[:m.start()].strip()
    v = v.replace("~", "cerca de ").replace("+", " ou mais")
    v = re.sub(r"\s+", " ", v).strip()
    if v.endswith("em risco"):
        return f"São {v[:-len('em risco')].strip()} vagas em risco{detalhe}"
    if re.search(r"\d", v) and not re.search(r"[a-zA-Z]{3,}", v.replace("cerca de", "").replace("ou mais", "").replace("até", "")):
        return f"São {v} vagas afetadas{detalhe}"
    return f"Vagas afetadas: {v}{detalhe}"


def vagas_tela(vagas):
    v = str(vagas).strip()
    if v.lower().startswith("não informado"):
        resto = v[len("não informado"):].strip(" ()")
        return "Vagas não informadas", resto
    return f"Vagas: {v}", ""


# ---------------------------------------------------------------- slides
def font(sz, bold=False):
    nome = "DejaVuSans-Bold.ttf" if bold else "DejaVuSans.ttf"
    for base in ("/usr/share/fonts/truetype/dejavu/", "/usr/share/fonts/"):
        p = base + nome
        if os.path.exists(p):
            return ImageFont.truetype(p, sz)
    return ImageFont.load_default()


def wrap(d, text, fnt, max_w):
    lines, cur = [], ""
    for w in text.split():
        t = (cur + " " + w).strip()
        if d.textlength(t, font=fnt) <= max_w:
            cur = t
        else:
            if cur:
                lines.append(cur)
            cur = w
    if cur:
        lines.append(cur)
    return lines


def tb(d, x, y, lines, fnt, fill=(30, 30, 30), lh=None):
    lh = lh or fnt.size + 16
    for ln in lines:
        d.text((x, y), ln, font=fnt, fill=fill)
        y += lh
    return y


def base(parte, total, sub, teste, hoje):
    img = Image.new("RGB", (W, H), (240, 243, 248))
    d = ImageDraw.Draw(img)
    d.rectangle([0, 0, W, 210], fill=(10, 30, 70))
    d.text((40, 38), "EMPREGO NO BRASIL", font=font(52, True), fill=(255, 255, 255))
    d.text((40, 112), sub, font=font(34), fill=(180, 200, 230))
    if teste:
        d.rounded_rectangle([700, 36, 1040, 110], radius=16, fill=(200, 0, 0))
        d.text((748, 50), "TESTE", font=font(44, True), fill=(255, 255, 255))
    d.text((40, 1760), f"{parte} de {total}  •  {hoje.strftime('%d/%m/%Y')}"
           + ("  •  TESTE — não postar" if teste else ""),
           font=font(30), fill=(120, 130, 150))
    return img, d


def gerar_slides(casos, dados, teste, hoje, pasta):
    """4 telas nativas: título, caso, contexto, fonte. Cartões até x=880
    (margem direita livre p/ a interface) e rodapé livre, como no padrão."""
    total_emp = dados.get("total_empresas", len(dados.get("empresas", [])))
    vagas_total = dados.get("vagas_afetadas_aprox")
    caged = dados.get("caged", {})
    nomes = ", ".join(c["empresa"] for c in casos)
    slides = []

    # 1 — título: notícia ruim
    img, d = base(1, 4, "Vídeo curto do dia", teste, hoje)
    d.rounded_rectangle([30, 300, 880, 1250], radius=20, fill=(255, 255, 255))
    y = tb(d, 60, 360, ["NOTÍCIA RUIM"], font(72, True), fill=(200, 0, 0))
    y = tb(d, 60, y + 30, wrap(d, nomes, font(64, True), 780), font(64, True), fill=(10, 30, 70))
    y = tb(d, 60, y + 20, wrap(d, " • ".join(c["cidade_uf"] for c in casos), font(44), 780), font(44))
    y = tb(d, 60, y + 40, wrap(d, "Mais um caso de fechamento ou corte de vagas no Brasil."
                               if len(casos) == 1 else
                               f"{len(casos)} casos novos de fechamento ou corte de vagas no Brasil.",
                               font(40), 780), font(40))
    slides.append(img)

    # 2 — empresa / cidade / vagas
    img, d = base(2, 4, "O caso", teste, hoje)
    d.rounded_rectangle([30, 300, 880, 1450], radius=20, fill=(255, 255, 255))
    y = 360
    for c in casos:
        y = tb(d, 60, y, wrap(d, f"{c['n']}. {c['empresa']}", font(56, True), 780),
               font(56, True), fill=(10, 30, 70))
        y = tb(d, 60, y + 6, wrap(d, c["cidade_uf"], font(44), 780), font(44))
        titulo_v, detalhe = vagas_tela(c.get("vagas", "não informado"))
        y = tb(d, 60, y + 16, wrap(d, titulo_v, font(52, True), 780),
               font(52, True), fill=(200, 0, 0))
        if detalhe:
            y = tb(d, 60, y + 10, wrap(d, detalhe, font(38), 780), font(38))
        y += 50
    slides.append(img)

    # 3 — contexto: total + CAGED
    img, d = base(3, 4, "O contexto", teste, hoje)
    d.rounded_rectangle([30, 300, 880, 1450], radius=20, fill=(255, 255, 255))
    y = tb(d, 60, 360, [f"{total_emp} empresas"], font(64, True), fill=(200, 0, 0))
    if vagas_total:
        y = tb(d, 60, y + 10, wrap(d, f"~{num_pt(vagas_total)} vagas afetadas nos casos encontrados",
                                   font(44, True), 780), font(44, True), fill=(200, 0, 0))
    if caged.get("mes") and caged.get("saldo") is not None:
        ano, mes = caged["mes"].split("-")
        y = tb(d, 60, y + 50, wrap(d, f"Novo CAGED de {MESES[int(mes) - 1]}/{ano}: "
                                      f"saldo de {caged['saldo']:+,.0f} vagas".replace(",", "."),
                                   font(42), 780), font(42))
    y = tb(d, 60, y + 40, wrap(d, "São os casos encontrados na varredura diária, "
                                  "não o total do Brasil.", font(38), 780), font(38),
           fill=(90, 90, 90))
    slides.append(img)

    # 4 — fonte / site
    img, d = base(4, 4, "Fonte e lista completa", teste, hoje)
    d.rounded_rectangle([30, 300, 880, 1450], radius=20, fill=(220, 235, 250))
    y = tb(d, 60, 360, wrap(d, "Lista completa, com fontes:", font(46, True), 780),
           font(46, True), fill=(10, 30, 70))
    y = tb(d, 60, y + 20, wrap(d, SITE, font(40, True), 780), font(40, True), fill=(10, 30, 70))
    y = tb(d, 60, y + 40, wrap(d, "Dados: Emprego no Brasil, de Matheus Farias "
                                  "(@matheusfs1992). Fechamentos e cortes são más notícias.",
                               font(38), 780), font(38))
    if teste:
        y = tb(d, 60, y + 40, wrap(d, "VÍDEO DE TESTE — não postar.", font(44, True), 780),
               font(44, True), fill=(200, 0, 0))
    slides.append(img)

    caminhos = []
    for i, img in enumerate(slides, 1):
        p = pasta / f"slide{i}.png"
        img.save(p)
        caminhos.append(p)
    return caminhos


# ---------------------------------------------------------------- roteiro
def gerar_roteiro(casos, dados, teste, hoje):
    total_emp = dados.get("total_empresas", len(dados.get("empresas", [])))
    vagas_total = dados.get("vagas_afetadas_aprox")
    caged = dados.get("caged", {})
    linhas = []
    if len(casos) == 1:
        c = casos[0]
        linhas.append(f"Notícia ruim no emprego. A {c['empresa']}, de {c['cidade_uf']}, "
                      f"entrou para a nossa lista de empresas fechando ou cortando vagas.")
        linhas.append(f"{vagas_fala(c.get('vagas', 'não informado'))}. "
                      f"É o caso número {c['n']} da varredura.")
    else:
        linhas.append(f"Más notícias no emprego. {len(casos)} empresas entraram para a "
                      f"nossa lista de fechamentos e cortes de vagas.")
        linhas.append(" ".join(f"{c['empresa']}, de {c['cidade_uf']}: "
                               f"{vagas_fala(c.get('vagas', 'não informado')).lower()}."
                               for c in casos))
    contexto = f"Já são {total_emp} empresas na lista"
    if vagas_total:
        contexto += f", com cerca de {num_pt(vagas_total)} vagas afetadas nos casos encontrados"
    contexto += "."
    if caged.get("mes") and caged.get("saldo") is not None:
        ano, mes = caged["mes"].split("-")
        contexto += (f" No Novo CAGED de {MESES[int(mes) - 1]} de {ano}, "
                     f"o saldo foi de apenas {num_pt(caged['saldo'])} vagas.")
    linhas.append(contexto)
    linhas.append("A lista completa, com as fontes, está em matheusfs92 ponto github ponto io, "
                  "barra emprego hífen no hífen brasil. Fechamentos e cortes são más notícias. "
                  "Compartilhe para mais gente ver.")
    cabecalho = [
        ("ROTEIRO DE TESTE — vídeo curto diário (NÃO POSTAR)" if teste
         else "Roteiro — vídeo curto diário (aguardando autorização, NÃO postado)"),
        f"Gerado em {hoje.strftime('%d/%m/%Y')} a partir de dados.json "
        f"(atualizado em {dados.get('atualizado_em', '?')}).",
        "Caso(s): " + "; ".join(f"{c['n']}. {c['empresa']} — {c['cidade_uf']} — "
                                f"vagas: {c.get('vagas', 'não informado')}" for c in casos),
        f"Voz TTS: {VOZ_TTS} (pt-BR). Uma linha = uma tela.",
        "",
    ]
    return cabecalho, linhas


# ---------------------------------------------------------------- áudio/vídeo
def duracao(path):
    out = subprocess.check_output(["ffprobe", "-v", "error", "-show_entries",
                                   "format=duration", "-of", "csv=p=0", str(path)])
    return float(out)


def sintetizar(args):
    i, texto, pasta = args
    out = pasta / f"parte{i}.mp3"
    r = subprocess.run([TTS_BIN, "speak", "--voice", VOZ_TTS, "--language", "pt_BR",
                        "--output", str(out), "--text-stdin"],
                       input=texto.encode(), capture_output=True)
    if r.returncode != 0 or not out.exists() or out.stat().st_size < 1000:
        raise RuntimeError(f"TTS falhou na parte {i}: "
                           f"{r.stderr.decode(errors='replace')[:300]} "
                           f"{r.stdout.decode(errors='replace')[:300]}")
    log(f"tts parte {i} ok")


def montar_video(linhas, slides, pasta, destino):
    """Mesmo mecanismo do vídeo completo: TTS por tela + pad de leitura,
    segmento por tela com a duração do áudio, narração concatenada."""
    aud = pasta / "audio"
    aud.mkdir(parents=True, exist_ok=True)
    with ThreadPoolExecutor(max_workers=3) as ex:
        list(ex.map(sintetizar, [(i + 1, l, aud) for i, l in enumerate(linhas)]))
    durs = []
    for i in range(1, len(linhas) + 1):
        pad = max(0.6, 4.0 - duracao(aud / f"parte{i}.mp3"))  # mínimo 4s/tela
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(aud / f"parte{i}.mp3"),
                        "-af", f"apad=pad_dur={pad:.3f}", "-ar", "24000", "-ac", "1",
                        str(aud / f"pad{i}.wav")], check=True)
        durs.append(round(duracao(aud / f"pad{i}.wav"), 2))
    (aud / "list.txt").write_text("".join(f"file 'pad{i}.wav'\n"
                                         for i in range(1, len(linhas) + 1)))
    narracao = aud / "narracao-completa.wav"
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0",
                    "-i", str(aud / "list.txt"), "-c", "copy", str(narracao)], check=True)
    seg = pasta / "segments"
    seg.mkdir(exist_ok=True)
    for i, d in enumerate(durs, 1):
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-loop", "1", "-t", f"{d:.3f}",
                        "-i", str(slides[i - 1]), "-vf", "fps=20,format=yuv420p",
                        "-c:v", "libx264", "-preset", "veryfast", "-crf", "20", "-r", "20",
                        str(seg / f"seg{i}.mp4")], check=True)
    (seg / "list.txt").write_text("".join(f"file 'seg{i}.mp4'\n"
                                         for i in range(1, len(durs) + 1)))
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0",
                    "-i", str(seg / "list.txt"), "-i", str(narracao),
                    "-map", "0:v", "-map", "1:a", "-c:v", "copy",
                    "-c:a", "aac", "-b:a", "160k", "-shortest", str(destino)], check=True)
    return narracao, durs


# ---------------------------------------------------------------- main
def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--teste", "--dry-run", action="store_true", dest="teste",
                    help="gera exemplo com a última empresa, sem tocar no estado")
    ap.add_argument("--dados", default=None, help="caminho do dados.json")
    ap.add_argument("--estado", default=str(AQUI / "estado.json"))
    ap.add_argument("--saida-dir", default=str(AQUI))
    args = ap.parse_args()

    dados_path = Path(args.dados) if args.dados else next(
        (p for p in (AQUI.parent / "site-emprego" / "dados.json",
                     AQUI / "dados.json", Path("dados.json")) if p.exists()), None)
    if dados_path is None or not dados_path.exists():
        print(json.dumps({"gerou": False, "motivo": "dados.json não encontrado"},
                         ensure_ascii=False))
        return 1
    dados = json.loads(dados_path.read_text(encoding="utf-8"))
    empresas = sorted(dados.get("empresas", []), key=lambda c: c["n"])
    if not empresas:
        print(json.dumps({"gerou": False, "motivo": "sem empresas em dados.json"},
                         ensure_ascii=False))
        return 1

    estado_path = Path(args.estado)
    hoje = date.today()

    if args.teste:
        casos = [empresas[-1]]
    else:
        if estado_path.exists():
            ultimo = json.loads(estado_path.read_text(encoding="utf-8")).get("ultimo_n", 0)
        else:
            # Primeira execução: baseline no caso atual, para não gerar
            # vídeo de caso antigo. Só caso que entrar depois gera vídeo.
            ultimo = empresas[-1]["n"]
            estado_path.write_text(json.dumps(
                {"ultimo_n": ultimo, "empresa": empresas[-1]["empresa"],
                 "observacao": "estado inicial (baseline); nenhum vídeo gerado"},
                ensure_ascii=False, indent=1), encoding="utf-8")
            log(f"estado inicial criado na empresa {ultimo}")
        casos = [c for c in empresas if c["n"] > ultimo]
        if not casos:
            print(json.dumps({"gerou": False, "motivo": "sem notícia ruim nova"},
                             ensure_ascii=False))
            return 0

    saida = Path(args.saida_dir)
    saida.mkdir(parents=True, exist_ok=True)
    nome_base = (f"video-curto-{'TESTE-' if args.teste else ''}"
                 f"{slug(casos[-1]['empresa'])}-{hoje.isoformat()}")
    pasta = saida / f"trabalho-{nome_base}"
    pasta.mkdir(parents=True, exist_ok=True)

    cabecalho, linhas = gerar_roteiro(casos, dados, args.teste, hoje)
    roteiro = saida / f"{nome_base}-roteiro.txt"
    roteiro.write_text("\n".join(cabecalho + linhas) + "\n", encoding="utf-8")
    slides = gerar_slides(casos, dados, args.teste, hoje, pasta)
    destino = saida / f"{nome_base}.mp4"
    try:
        narracao, durs = montar_video(linhas, slides, pasta, destino)
    except Exception as e:  # estado NÃO é atualizado em caso de falha
        print(json.dumps({"gerou": False, "motivo": f"falha ao gerar: {e}",
                          "roteiro": str(roteiro)}, ensure_ascii=False))
        return 1

    if not args.teste:  # atualiza o estado só após gerar com sucesso
        estado_path.write_text(json.dumps(
            {"ultimo_n": casos[-1]["n"], "empresa": casos[-1]["empresa"],
             "video": destino.name, "gerado_em": hoje.isoformat(),
             "observacao": "vídeo gerado, aguardando autorização (não postado)"},
            ensure_ascii=False, indent=1), encoding="utf-8")

    print(json.dumps({
        "gerou": True, "teste": args.teste,
        "empresas": [f"{c['n']}. {c['empresa']} ({c['cidade_uf']})" for c in casos],
        "video": str(destino), "roteiro": str(roteiro),
        "narracao": str(narracao), "telas": len(slides),
        "duracao_s": round(duracao(destino), 1),
        "resolucao": f"{W}x{H}", "postado": False,
        "estado_atualizado": not args.teste,
    }, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
