"""Talk ends under the music lead-in and talk starts under the music tail, transcribed from the finished film.

usage: python check_fades.py <project.py> <film.mp4>   -> <project>/film_check/fades.txt
Each line: END (the last 5 s of a talk block before an insert) or START (the first 5 s after one), the clip, when the
music enters or leaves, and what WhisperX hears there. Compare with the transcript: a last word missing or misheard
("36." for "36 %") means the music covers it. Made for Return2025 (21.11.2026: "фейд-аут музикою перекривав, що я
кажу в кінці"); filmkit's MUSIC_LEAD is 0.3 s since then.
"""
import os
import re
import subprocess
import sys

K = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, K)
import filmkit  # noqa: E402
import timeline  # noqa: E402
import vfconfig as vf  # noqa: E402

filmkit.configure(sys.argv[1])
PROJ = os.path.dirname(os.path.abspath(sys.argv[1]))
MLT = os.path.join(filmkit.OUT, filmkit.FILM_NAME + ".mlt")


def sec(t):
    h, m, s = t.split(":")
    return int(h) * 3600 + int(m) * 60 + float(s)


def music_spans():
    mlt = open(MLT, encoding="utf-8").read()
    pl = mlt[mlt.index("A1 music"):]
    pl = pl[:pl.index("</playlist>")]
    pos, out = 0.0, []
    for m in re.finditer(r'<blank length="([^"]+)"/>|<entry producer="music_\w+" in="([^"]+)" out="([^"]+)"', pl):
        if m.group(1):
            pos += sec(m.group(1))
        else:
            d = sec(m.group(3)) - sec(m.group(2)) + 1.0 / filmkit.FPS
            out.append((pos, pos + d))
            pos += d
    return out


def main():
    ents, _ = timeline.entries(MLT)
    talk = [(p, p + o - i, prod) for p, prod, i, o in ents if not re.match(r"(road|card|anim|clip|photo|end)\d", prod)]
    wins = []
    for a, b in music_spans():
        wins += [("END  ", t[2], max(0, t[1] - 5), t[1] + 0.3, a) for t in talk if a - 0.3 < t[1] < a + 3]
        wins += [("START", t[2], t[0] - 0.2, t[0] + 5, b) for t in talk if b - 3 < t[0] < b + 0.3]
    vf.torch_dlls()
    import whisperx
    gpu = vf.cuda_index()
    model = whisperx.load_model(vf.WHISPER_MODEL, "cuda", device_index=gpu, compute_type=vf.whisper_compute(gpu), language=vf.LANGUAGE)
    wav = os.path.join(PROJ, "film_check", "fw.wav")
    out = []
    for kind, prod, a, b, edge in wins:
        subprocess.run([vf.FFMPEG, "-v", "error", "-y", "-ss", "%.2f" % a, "-t", "%.2f" % (b - a), "-i", sys.argv[2],
                        "-vn", "-ac", "1", "-ar", "16000", wav], check=True)
        r = model.transcribe(whisperx.load_audio(wav), batch_size=8, language=vf.LANGUAGE)
        out.append("%s %s %-14s music %s | %s" % (kind, timeline.fmt(a), prod[:20], timeline.fmt(edge),
                                                  " ".join(s["text"].strip() for s in r["segments"])))
        print(out[-1], flush=True)
    with open(os.path.join(PROJ, "film_check", "fades.txt"), "w", encoding="utf-8") as f:
        f.write("\n".join(out) + "\n")


if __name__ == "__main__":
    main()
