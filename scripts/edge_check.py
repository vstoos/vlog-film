"""Edge re-hear check (v3 review 30.11: 00:40, 02:58, 05:21 cut a word because the long-file transcript put a
number's end too early). For every edge of every talk range, WhisperX hears the audio twice in a short window:
as cut, and with 1.5 s more past the edge. If the longer window has a word that begins before the edge (within
0.35 s after it) and is missing or shorter in the cut one, the edge cuts speech: it is flagged with a proposed
new edge (end of that word + 0.1 s, or start - 0.1 s for a start edge).
usage: python edge_check.py <project.py> [lang] [clip ... | clip:start|end:sec ...]
   -> <project>/film_check/edge_check.json + printout. Triage: an edge is real when the heard text changes
   at +0.3 s (end) / -0.3 s (start) in the ladder; most other flags come from bad word times."""
import json, os, re, runpy, subprocess, sys
sys.stdout.reconfigure(encoding="utf-8")
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import vfconfig as vf
vf.torch_dlls()
import whisperx
import os
PROJ = sys.argv.pop(1).replace("\\", "/")
P = os.path.dirname(PROJ)
LANG = sys.argv[1] if len(sys.argv) > 1 else vf.LANG if hasattr(vf, "LANG") else "uk"
ONLY = set(x for x in sys.argv[2:] if ":" not in x)
TEST = [(x.split(":")[0], x.split(":")[1], float(x.split(":")[2])) for x in sys.argv[2:] if ":" in x]
EXT, CTX, SLACK = 1.5, 4.0, 0.35

g = runpy.run_path(PROJ)
SRCMAP = g.get("CLIP_SRC", {})
src_of = lambda c: SRCMAP.get(c) or next((g["SRC"] + "/" + c + e for e in (".MOV", ".mov", ".MP4", ".mp4") if os.path.exists(g["SRC"] + "/" + c + e)), g["SRC"] + "/" + c + ".MOV")
os.makedirs(P + "/film_check/gaps", exist_ok=True)
ranges = [r[:3] for r in g.get("HOOK", [])] + [r[:3] for it in g["EDL"] if it[0] == "talk" for r in it[1]]
edges = []
for i, (c, a, b) in enumerate(ranges):
    if ONLY and c not in ONLY:
        continue
    prev = ranges[i - 1] if i else None
    nxt = ranges[i + 1] if i + 1 < len(ranges) else None
    if not (prev and prev[0] == c and abs(prev[2] - a) < 0.02):
        edges.append((c, "start", a))
    if not (nxt and nxt[0] == c and abs(nxt[1] - b) < 0.02):
        edges.append((c, "end", b))
edges = TEST or sorted(set(edges))

gpu = vf.cuda_index()
model = whisperx.load_model(vf.WHISPER_MODEL, "cuda", device_index=gpu, compute_type=vf.whisper_compute(gpu), language=LANG)
am, meta = whisperx.load_align_model(language_code=LANG, device="cuda:%d" % gpu)


def hear(c, a, b):
    a = max(0.0, a)
    wav = P + "/film_check/gaps/edge.wav"
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", "%.3f" % a, "-t", "%.3f" % (b - a), "-i", src_of(c),
                    "-vn", "-ac", "1", "-ar", "16000", wav], check=True)
    au = whisperx.load_audio(wav)
    segs = model.transcribe(au, batch_size=8, language=LANG)["segments"]
    if not segs:
        return []
    al = whisperx.align(segs, am, meta, au, "cuda:%d" % gpu)
    return [(re.sub(r"[^\w%]", "", w["word"].lower()), w["start"] + a, w["end"] + a)
            for s in al["segments"] for w in s["words"] if "start" in w]


out = []
for c, kind, t in edges:
    if kind == "end":
        cut, ext = hear(c, t - CTX, t), hear(c, t - CTX, t + EXT)
        have = [w[0] for w in cut]
        inn = [w for w in ext if w[1] < t + SLACK]
        bad = len(inn) > len(have) or bool(inn and have and inn[-1][0] != have[-1])
        prop = round(inn[-1][2] + 0.1, 2) if bad else None
    else:
        cut, ext = hear(c, t, t + CTX), hear(c, t - EXT, t + CTX)
        have = [w[0] for w in cut]
        pre = [w for w in ext if w[2] > t - SLACK and (not cut or w[1] < cut[0][1] - 0.05)]
        bad = bool(pre)
        prop = round(min(w[1] for w in pre) - 0.1, 2) if bad else None
    ladder = []
    if bad:                                    # word times are unreliable: hear the text at several edges instead
        for d in ((-0.6, -0.3, 0.3, 0.6, 1.0, 1.5, 2.0) if kind == "end" else (-1.5, -1.0, -0.6, -0.3, 0.3)):
            ws = hear(c, t - CTX, t + d) if kind == "end" else hear(c, t + d, t + CTX)
            ladder.append("%+.1f: %s" % (d, " ".join(w[0] for w in (ws[-6:] if kind == "end" else ws[:6]))))
    rec = {"clip": c, "edge": kind, "t": t, "flag": bad, "ladder": ladder,
           "propose": prop, "cut": " ".join(have), "ext": " ".join("%s[%.2f-%.2f]" % w for w in ext)}
    out.append(rec)
    if bad:
        print("FLAG %s %s %.2f\n   cut: %s\n   ext: %s\n   %s" % (c, kind, t, rec["cut"], rec["ext"],
              "\n   ".join(ladder)), flush=True)
json.dump(out, open(P + "/film_check/edge_check.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print("edges %d, flagged %d" % (len(out), sum(r["flag"] for r in out)))
