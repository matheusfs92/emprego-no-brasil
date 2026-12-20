"""Monta o vertical 1080x1920: slides nativos (make_video_slides_2026-12-17.py),
um segmento por tela com a duracao de audio/duracoes.json, + narracao completa."""
import subprocess, json, os
OUT = "/home/hatch/workspace/video-slides-67-2026-12-17"
SEG = f"{OUT}/segments"; os.makedirs(SEG, exist_ok=True)
DUR = json.load(open(f"{OUT}/audio/duracoes.json"))
for i, d in enumerate(DUR, 1):
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-loop", "1", "-framerate", "5", "-t", f"{d:.3f}",
                    "-i", f"{OUT}/slide{i}.png", "-vf", "fps=5,format=yuv420p",
                    "-c:v", "libx264", "-preset", "ultrafast", "-crf", "20", "-r", "5",
                    f"{SEG}/seg{i}.mp4"], check=True)
    print(i, d, flush=True)
with open(f"{SEG}/list.txt", "w") as fh:
    for i in range(1, len(DUR) + 1):
        fh.write(f"file 'seg{i}.mp4'\n")
subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0",
                "-i", f"{SEG}/list.txt", "-i", f"{OUT}/audio/narracao-completa.wav",
                "-map", "0:v", "-map", "1:a", "-c:v", "copy",
                "-c:a", "aac", "-b:a", "160k", "-shortest",
                "/home/hatch/workspace/atualizacao-67-2026-12-17/video-vertical-2026-12-17.mp4"], check=True)
print("done", len(DUR), "slides", round(sum(DUR), 1), "s")
