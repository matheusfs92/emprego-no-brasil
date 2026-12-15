#!/usr/bin/env python3
"""Coletor somente-leitura de comentários e curtidas (script 2, autorizado em 15/12/2026).

Modos:
  --comentarios   comentários novos nos posts do Matheus (Facebook + Instagram via
                  conectores oficiais; YouTube via RSS público só lista vídeos
                  recentes e marca comentários como não verificados; X idem).
  --curtidas      curtidas que ELE deu: sem conector para X likes / registro de
                  atividades do Facebook, então registra "não verificado" + a
                  última base conhecida do registro, para o agente fazer a
                  leitura logada no navegador. Nunca inventa curtida.
  (padrão)        ambos.

Saída: JSON no stdout {wake, novos[], nao_verificado[], log[], ...} e um
resumo.txt legível ao lado do script. Estado (IDs já vistos) em estado.json;
--dry-run não grava estado. Dedupe também contra os registros em Markdown
(comentarios.md / curtidas.md): item já registrado não acorda de novo.

Regra absoluta: só leitura. Nunca curtir, responder, repostar ou comentar.
Em HTTP 429 de qualquer conector: para todas as chamadas e registra.

Configuração: config.json ao lado do script (não publicado) ou variáveis de
ambiente CC_FB_PROFILE_ID, CC_IG_ACCOUNT_ID, CC_YT_CHANNEL_ID,
CC_COMENTARIOS_MD, CC_CURTIDAS_MD. Só stdlib.
"""
import argparse
import json
import os
import re
import subprocess
import sys
import urllib.request
import xml.etree.ElementTree as ET
from datetime import datetime, timedelta, timezone
from pathlib import Path

BASE = Path(__file__).resolve().parent
HOME = Path.home()
FB_CLI = "/opt/hatch/bin/facebook-cli"
IG_CLI = "/opt/hatch/bin/instagram-cli"
JANELA_DIAS = 3

DEFAULTS = {
    "fb_profile_id": "",
    "ig_account_id": "",
    "yt_channel_id": "",
    "comentarios_md": str(HOME / "workspace/goals/coment-rios-nas-publica-es-do-matheus/hidden_files/comentarios.md"),
    "curtidas_md": str(HOME / "workspace/goals/curtidas-do-x/hidden_files/curtidas.md"),
}
ENV_KEYS = {
    "fb_profile_id": "CC_FB_PROFILE_ID",
    "ig_account_id": "CC_IG_ACCOUNT_ID",
    "yt_channel_id": "CC_YT_CHANNEL_ID",
    "comentarios_md": "CC_COMENTARIOS_MD",
    "curtidas_md": "CC_CURTIDAS_MD",
}


def load_config():
    cfg = dict(DEFAULTS)
    cfg_file = BASE / "config.json"
    if cfg_file.exists():
        try:
            cfg.update({k: v for k, v in json.loads(cfg_file.read_text(encoding="utf-8")).items() if v})
        except Exception:
            pass
    for key, env in ENV_KEYS.items():
        if os.environ.get(env):
            cfg[key] = os.environ[env]
    return cfg


class RateLimited(Exception):
    pass


class Collector:
    def __init__(self, cfg, dry_run=False):
        self.cfg = cfg
        self.dry_run = dry_run
        self.novos = []
        self.nao_verificado = []
        self.log = []
        self.rate_limited = False
        self.estado_path = BASE / "estado.json"
        self.estado = self._load_estado()
        self.seen = set(self.estado.get("seen_comentarios", []))
        self.registro_comentarios = self._read_text(cfg["comentarios_md"])

    # ---------- utilidades ----------
    def _load_estado(self):
        if self.estado_path.exists():
            try:
                return json.loads(self.estado_path.read_text(encoding="utf-8"))
            except Exception as e:
                self.log.append(f"estado.json ilegível ({e}); começando vazio")
        return {}

    @staticmethod
    def _read_text(path):
        try:
            return Path(path).expanduser().read_text(encoding="utf-8")
        except Exception:
            return ""

    def save_estado(self):
        if self.dry_run:
            self.log.append("dry-run: estado não gravado")
            return
        self.estado["seen_comentarios"] = sorted(self.seen)
        self.estado["ultima_execucao"] = datetime.now(timezone.utc).isoformat()
        self.estado_path.write_text(
            json.dumps(self.estado, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    def run_cli(self, cmd):
        """Roda um conector oficial (somente leitura) e devolve o JSON parseado."""
        if self.rate_limited:
            raise RateLimited("429 anterior nesta execução; chamadas paradas")
        try:
            proc = subprocess.run(cmd, capture_output=True, text=True, timeout=90)
        except Exception as e:
            raise RuntimeError(f"falha ao executar {cmd[0]}: {e}")
        out = (proc.stdout or "") + "\n" + (proc.stderr or "")
        # 429 só conta em erro de verdade: IDs/captions de uma resposta OK
        # podem conter "429" como substring e não são rate limit.
        erro_429 = re.search(r"(HTTP[ /]?429|status[\"': ]+429|Too Many Requests|rate.?limit)",
                             out, re.IGNORECASE)
        if erro_429 and (proc.returncode != 0
                         or re.search(r'"error"\s*:\s*"', (proc.stdout or "")[:2000])):
            self.rate_limited = True
            raise RateLimited(f"HTTP 429 em {' '.join(cmd[:3])}...; parando e registrando")
        start = proc.stdout.find("{")
        if proc.returncode != 0 or start < 0:
            raise RuntimeError(
                f"{' '.join(cmd[:4])} saiu com código {proc.returncode}: {out.strip()[:300]}")
        return json.loads(proc.stdout[start:])

    @staticmethod
    def parse_dt(value):
        if value is None:
            return None
        if isinstance(value, (int, float)):  # unix timestamp (Facebook created_time)
            return datetime.fromtimestamp(value, tz=timezone.utc)
        s = str(value).strip()
        for fmt in ("%Y-%m-%dT%H:%M:%S%z", "%Y-%m-%dT%H:%M:%S.%f%z",
                    "%Y-%m-%d %H:%M:%S", "%Y-%m-%dT%H:%M:%S"):
            try:
                dt = datetime.strptime(s.replace("Z", "+0000").replace("+00:00", "+0000"), fmt)
                return dt if dt.tzinfo else dt.replace(tzinfo=timezone.utc)
            except ValueError:
                continue
        try:
            dt = datetime.fromisoformat(s.replace("Z", "+00:00"))
            return dt if dt.tzinfo else dt.replace(tzinfo=timezone.utc)
        except ValueError:
            return None

    def recente(self, dt):
        if dt is None:
            return True  # sem data legível, não descarta
        return dt >= datetime.now(timezone.utc) - timedelta(days=JANELA_DIAS)

    def ja_registrado(self, item_id, link):
        if item_id and item_id in self.seen:
            return True
        reg = self.registro_comentarios
        if item_id and len(str(item_id)) >= 6 and str(item_id) in reg:
            return True
        if link and link in reg:
            return True
        return False

    def add_comentario(self, rede, item_id, autor, texto, link, data, post_link=""):
        item_id = str(item_id or link or "")
        if not item_id:
            return
        ja = self.ja_registrado(item_id, link)
        self.seen.add(item_id)
        if ja:
            self.log.append(f"{rede}: comentário {item_id} já registrado, ignorado")
            return
        self.novos.append({
            "tipo": "comentario", "rede": rede, "id": item_id,
            "autor": autor or "(autor não retornado)", "texto": (texto or "").strip(),
            "link": link or post_link, "post_link": post_link,
            "data": data.isoformat() if isinstance(data, datetime) else (data or ""),
        })

    # ---------- comentários: Facebook ----------
    def comentarios_facebook(self):
        pid = self.cfg["fb_profile_id"]
        if not pid:
            self.nao_verificado.append({"rede": "Facebook", "motivo": "fb_profile_id não configurado"})
            return
        try:
            posts, cursor = [], None
            for _ in range(2):  # até 40 posts: 20 não cobrem 3 dias dele
                cmd = [FB_CLI, "timeline", "fetch", "--profile-id", pid, "--limit", "20"]
                if cursor:
                    cmd += ["--after", cursor]
                tl = self.run_cli(cmd)
                pagina = tl.get("posts", [])
                posts += [p for p in pagina
                          if str(p.get("author_id")) == str(pid)
                          and self.recente(self.parse_dt(p.get("created_at")))]
                cursor = tl.get("next_cursor")
                datas = [self.parse_dt(p.get("created_at")) for p in pagina]
                if not cursor or (datas and min(d for d in datas if d)
                                  < datetime.now(timezone.utc) - timedelta(days=JANELA_DIAS)):
                    break
            self.log.append(f"Facebook: {len(posts)} posts próprios nos últimos {JANELA_DIAS} dias")
            total = 0
            for post in posts:
                total += self._fb_comments(post.get("post_id"), post.get("url", ""))
            self.log.append(f"Facebook: {total} comentários lidos")
        except (RateLimited, RuntimeError) as e:
            self.nao_verificado.append({"rede": "Facebook", "motivo": str(e)})

    def _fb_comments(self, post_id, post_url, parent_id=None, paginas=0):
        cmd = [FB_CLI, "post", "comments", "read", "--post-id", str(post_id), "--limit", "20"]
        if parent_id:
            cmd += ["--parent-comment-id", str(parent_id)]
        data = self.run_cli(cmd)
        items = data.get("data", []) or []
        post_url = (data.get("summary") or {}).get("post_url") or post_url
        for c in items:
            if str(c.get("author_id") or "") == str(self.cfg["fb_profile_id"]):
                self.seen.add(str(c.get("id")))
                continue  # comentário do próprio Matheus não acorda
            self.add_comentario(
                "Facebook", c.get("id"), c.get("author_name"), c.get("text"),
                c.get("comment_url"), self.parse_dt(c.get("created_time")), post_url)
            if (c.get("reply_count") or 0) > 0 and not parent_id:
                self._fb_comments(post_id, post_url, parent_id=c.get("id"))
        cursor = ((data.get("paging") or {}).get("cursors") or {}).get("after")
        if cursor and paginas < 2:
            cmd2 = cmd + ["--after", cursor]
            data2 = self.run_cli(cmd2)
            for c in data2.get("data", []) or []:
                if str(c.get("author_id") or "") == str(self.cfg["fb_profile_id"]):
                    self.seen.add(str(c.get("id")))
                    continue
                self.add_comentario(
                    "Facebook", c.get("id"), c.get("author_name"), c.get("text"),
                    c.get("comment_url"), self.parse_dt(c.get("created_time")), post_url)
        return len(items)

    # ---------- comentários: Instagram ----------
    def comentarios_instagram(self):
        aid = self.cfg["ig_account_id"]
        if not aid:
            self.nao_verificado.append({"rede": "Instagram", "motivo": "ig_account_id não configurado"})
            return
        try:
            res = self.run_cli([IG_CLI, "posts", "--account-id", aid])
            posts = [p for p in res.get("posts", [])
                     if self.recente(self.parse_dt(p.get("created_at")))][:10]
            self.log.append(f"Instagram: {len(posts)} posts nos últimos {JANELA_DIAS} dias")
            if not posts:
                return
            ids = ",".join(str(p["post_id"]) for p in posts)
            links = {str(p["post_id"]): p.get("url", "") for p in posts}
            res2 = self.run_cli([IG_CLI, "fetch-post-comments", "--account-id", aid,
                                 "--post-ids", ids])
            total = 0
            for group in res2.get("post_groups", []) or []:
                media_id = str(group.get("media_id") or "")
                permalink = ((group.get("unified_media") or {}).get("permalink")
                             or links.get(media_id, ""))
                for c in group.get("comments", []) or []:
                    total += 1
                    user = c.get("user") or c.get("author") or {}
                    autor = (c.get("username") or user.get("username") or user.get("name")
                             or c.get("author_name"))
                    if autor and autor.lstrip("@") == "matheusfs1992":
                        self.seen.add(str(c.get("id") or c.get("comment_id")))
                        continue
                    self.add_comentario(
                        "Instagram", c.get("id") or c.get("comment_id"), autor,
                        c.get("text"), permalink,
                        self.parse_dt(c.get("created_at") or c.get("timestamp")), permalink)
            self.log.append(f"Instagram: {total} comentários lidos")
        except (RateLimited, RuntimeError) as e:
            self.nao_verificado.append({"rede": "Instagram", "motivo": str(e)})

    # ---------- comentários: YouTube (RSS) e X ----------
    def comentarios_youtube(self):
        cid = self.cfg["yt_channel_id"]
        videos = []
        if cid:
            url = f"https://www.youtube.com/feeds/videos.xml?channel_id={cid}"
            try:
                req = urllib.request.Request(url, headers={"User-Agent": "coletor-curtidas-comentarios/1.0"})
                with urllib.request.urlopen(req, timeout=20) as r:
                    root = ET.fromstring(r.read())
                ns = {"a": "http://www.w3.org/2005/Atom", "yt": "http://www.youtube.com/xml/schemas/2015"}
                for entry in root.findall("a:entry", ns):
                    published = self.parse_dt(entry.findtext("a:published", "", ns))
                    if not self.recente(published):
                        continue
                    link_el = entry.find("a:link[@rel='alternate']", ns)
                    videos.append({
                        "titulo": entry.findtext("a:title", "", ns),
                        "link": link_el.get("href") if link_el is not None else "",
                        "data": published.isoformat() if published else "",
                    })
                self.log.append(f"YouTube: {len(videos)} vídeos recentes no RSS público")
            except Exception as e:
                self.log.append(f"YouTube: RSS falhou ({e})")
        self.nao_verificado.append({
            "rede": "YouTube",
            "motivo": "comentários sem API/login não são lidos pelo script (sem raspagem não oficial); "
                      "o agente confere no navegador os vídeos recentes listados",
            "videos_recentes": videos,
        })

    def comentarios_x(self):
        self.nao_verificado.append({
            "rede": "X",
            "motivo": "respostas/menções exigem leitura logada e o X vem retornando 403/cooldown "
                      "para leitura automatizada; o agente confere no navegador, sem inventar",
        })

    # ---------- curtidas dele ----------
    def curtidas(self):
        registro = self._read_text(self.cfg["curtidas_md"])
        base = self._ultima_base(registro)
        self.nao_verificado.append({
            "rede": "X (curtidas dele)",
            "motivo": "sem conector para a aba de Curtidas; leitura logada no navegador pelo agente",
            "ultima_base_conhecida": base.get("x", ""),
        })
        self.nao_verificado.append({
            "rede": "Facebook (curtidas dele)",
            "motivo": "sem conector para o registro de atividades; leitura logada no navegador pelo agente",
            "ultima_base_conhecida": base.get("facebook", ""),
        })
        self.log.append("Curtidas: marcadas como não verificadas pelo script (leitura logada é do agente)")

    @staticmethod
    def _ultima_base(registro):
        """Extrai, do registro em Markdown, a última verificação e os itens mais
        recentes citados por rede. É só contexto para o agente deduplicar."""
        if not registro:
            return {}
        secoes = re.split(r"\n## ", registro)
        ultima = secoes[-1] if secoes else ""
        titulo = ultima.splitlines()[0].strip() if ultima else ""
        links_x = re.findall(r"https://x\.com/\S+", registro)
        links_fb = re.findall(r"https://www\.facebook\.com/\S+", registro)
        return {
            "x": f"última seção do registro: {titulo}; último link X registrado: "
                 f"{links_x[-1] if links_x else '(nenhum)'}",
            "facebook": f"última seção do registro: {titulo}; último link Facebook registrado: "
                        f"{links_fb[-1] if links_fb else '(nenhum)'}",
        }


def resumo_texto(resultado):
    linhas = [f"Coleta de {resultado['gerado_em']} (modo: {resultado['modo']})", ""]
    if resultado["novos"]:
        linhas.append(f"NOVOS ({len(resultado['novos'])}):")
        for n in resultado["novos"]:
            linhas.append(f"- [{n['rede']}] {n['autor']} — {n['data']}")
            if n["texto"]:
                linhas.append(f"  \"{n['texto'][:500]}\"")
            linhas.append(f"  {n['link']}")
    else:
        linhas.append("Nenhum comentário novo.")
    if resultado["nao_verificado"]:
        linhas += ["", "NÃO VERIFICADO pelo script:"]
        for nv in resultado["nao_verificado"]:
            linhas.append(f"- {nv['rede']}: {nv['motivo']}")
            if nv.get("ultima_base_conhecida"):
                linhas.append(f"  base: {nv['ultima_base_conhecida']}")
            for v in nv.get("videos_recentes", []):
                linhas.append(f"  vídeo recente: {v['titulo']} — {v['link']} ({v['data']})")
    if resultado["log"]:
        linhas += ["", "Log:"] + [f"- {l}" for l in resultado["log"]]
    return "\n".join(linhas) + "\n"


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--comentarios", action="store_true", help="só comentários novos")
    ap.add_argument("--curtidas", action="store_true", help="só curtidas dele (não verificadas)")
    ap.add_argument("--dry-run", action="store_true", help="não grava estado.json")
    args = ap.parse_args()
    modo = "comentarios" if args.comentarios and not args.curtidas else \
           "curtidas" if args.curtidas and not args.comentarios else "ambos"

    c = Collector(load_config(), dry_run=args.dry_run)
    if modo in ("comentarios", "ambos"):
        c.comentarios_facebook()
        c.comentarios_instagram()
        c.comentarios_youtube()
        c.comentarios_x()
    if modo in ("curtidas", "ambos"):
        c.curtidas()
    c.save_estado()

    resultado = {
        "wake": bool(c.novos),
        "modo": modo,
        "gerado_em": datetime.now(timezone.utc).isoformat(),
        "novos": c.novos,
        "nao_verificado": c.nao_verificado,
        "log": c.log,
    }
    (BASE / "resumo.txt").write_text(resumo_texto(resultado), encoding="utf-8")
    print(json.dumps(resultado, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
