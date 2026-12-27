"""TTS por tela (voz avocado_v2:vdc_31875_pt_br) + pads + narracao completa + duracoes.json.
Uso: python3 make_audio_videos_2026-12-17.py vertical|youtube"""
import subprocess, os, json, sys
from concurrent.futures import ThreadPoolExecutor

JOBS = {
    "vertical": ("/home/hatch/workspace/video-emprego-brasil-67-2026-12-17-narracao.txt",
                 "/home/hatch/workspace/video-slides-67-2026-12-17/audio"),
    "youtube": ("/home/hatch/workspace/video-emprego-youtube-67-2026-12-17-narracao.txt",
                "/home/hatch/workspace/video-slides-youtube-67-2026-12-17/audio"),
}
PAD = 0.5  # silencio apos cada parte (tempo de leitura)

def dur(path):
    out = subprocess.check_output(["ffprobe", "-v", "error", "-show_entries",
                                   "format=duration", "-of", "csv=p=0", path])
    return float(out)

def synth(args):
    i, text, aud = args
    out = f"{aud}/parte{i}.mp3"
    if os.path.exists(out) and os.path.getsize(out) > 10000:
        print(i, "ja existe", flush=True); return
    r = subprocess.run(["/opt/hatch/bin/tts", "speak", "--voice", "avocado_v2:vdc_31875_pt_br",
                        "--language", "pt_BR", "--output", out, "--text-stdin"],
                       input=text.encode(), capture_output=True)
    print(i, r.returncode, r.stdout.decode()[:200], r.stderr.decode()[:200], flush=True)
    if r.returncode != 0:
        raise SystemExit(f"TTS falhou na parte {i}: {r.stderr.decode()} {r.stdout.decode()}")

def main(kind):
    txt, aud = JOBS[kind]
    os.makedirs(aud, exist_ok=True)
    lines = [l.strip() for l in open(txt) if l.strip()]
    with ThreadPoolExecutor(max_workers=3) as ex:
        list(ex.map(synth, [(i + 1, l, aud) for i, l in enumerate(lines)]))
    durs = []
    for i in range(1, len(lines) + 1):
        # pad: parte + PAD de silencio, wav 24k mono (mesmo formato de 15/12)
        pad = PAD
        if i in (2, 3, 4):  # telas de lista: minimo 14s de leitura (como 15/12)
            pad = max(PAD, 14.0 - dur(f"{aud}/parte{i}.mp3"))
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", f"{aud}/parte{i}.mp3",
                        "-af", f"apad=pad_dur={pad}", "-ar", "24000", "-ac", "1",
                        f"{aud}/pad{i}.wav"], check=True)
        durs.append(round(dur(f"{aud}/pad{i}.wav"), 2))
    with open(f"{aud}/list.txt", "w") as fh:
        for i in range(1, len(lines) + 1):
            fh.write(f"file 'pad{i}.wav'\n")
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0",
                    "-i", f"{aud}/list.txt", "-c", "copy",
                    f"{aud}/narracao-completa.wav"], check=True)
    json.dump(durs, open(f"{aud}/duracoes.json", "w"))
    print(kind, "partes", len(lines), "duracoes", durs, "total", round(sum(durs), 1))

if __name__ == "__main__":
    main(sys.argv[1])
