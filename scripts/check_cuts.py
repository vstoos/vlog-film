"""Whole-film check for chopped words at every joint (run before the user's first review, and after every rebuild).

usage: python check_cuts.py <project.py>              source check: every talk entry of <OUT>/<FILM_NAME>.mlt whose
                                                        in/out point falls inside a word of its clip (project TRANSCRIPTS)
       python check_cuts.py <project.py> <film.mp4>   also WhisperX the finished film -> <project>/film_check/
                                                        film_words.txt (every phrase with its film time) and joints.txt
                                                        (the words 3 s either side of each talk joint, '|' at the joint)
A chopped word shows in joints.txt as a word cut by '|' or a phrase that ends mid-sentence; listen there.
Made for Return2025 (19.11.2026: "обрізає мене на півслова"), generalised for every project.
"""
import json
import os
import subprocess
import sys

K = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, K)
import filmkit  # noqa: E402
import timeline  # noqa: E402

filmkit.configure(sys.argv[1])
PROJ = os.path.dirname(os.path.abspath(sys.argv[1]))
CHECK = os.path.join(PROJ, "film_check")
os.makedirs(CHECK, exist_ok=True)
ents, total = timeline.entries(os.path.join(filmkit.OUT, filmkit.FILM_NAME + ".mlt"))
names = sorted((f[:-5] for f in os.listdir(filmkit.TRANSCRIPTS) if f.endswith(".json")), key=len, reverse=True)
_words = {}


def clip_of(prod):
    """The transcript name a producer belongs to (longest match: IMG_2138h before IMG_2138)."""
    return next((c for c in names if prod.startswith(c)), None)


def ws(clip):
    if clip not in _words:
        d = json.load(open(os.path.join(filmkit.TRANSCRIPTS, clip + ".json"), encoding="utf-8"))
        _words[clip] = [w for s in d["segments"] for w in s["words"] if w.get("s") is not None]
    return _words[clip]


def main():
    bad, joints = [], []
    for pos, prod, i, o in ents:
        clip = clip_of(prod)
        if not clip:
            continue
        joints.append(pos)
        for w in ws(clip):
            txt = w.get("w", w.get("word", ""))
            if w["s"] + 0.04 < i < w["e"] - 0.04:
                bad.append("%s %s in %.2f cuts into '%s' [%.2f-%.2f]" % (timeline.fmt(pos), clip, i, txt, w["s"], w["e"]))
            if w["s"] + 0.04 < o < w["e"] - 0.04:
                bad.append("%s %s out %.2f cuts into '%s' [%.2f-%.2f]"
                           % (timeline.fmt(pos + o - i), clip, o, txt, w["s"], w["e"]))
    print("source check: %d entries, %d chopped" % (len(ents), len(bad)))
    print("\n".join(bad))
    if len(sys.argv) < 3:
        return
    import vfconfig as vf
    vf.torch_dlls()
    import whisperx
    wav = os.path.join(CHECK, "film.wav")
    subprocess.run([vf.FFMPEG, "-v", "error", "-y", "-i", sys.argv[2], "-vn", "-ac", "1", "-ar", "16000", wav], check=True)
    gpu = vf.cuda_index()
    model = whisperx.load_model(vf.WHISPER_MODEL, "cuda", device_index=gpu, compute_type=vf.whisper_compute(gpu), language=vf.LANGUAGE)
    am, meta = whisperx.load_align_model(language_code=vf.LANGUAGE, device="cuda:%d" % gpu)
    audio = whisperx.load_audio(wav)
    res = whisperx.align(model.transcribe(audio, batch_size=8, language=vf.LANGUAGE)["segments"], am, meta, audio,
                         "cuda:%d" % gpu)
    fw = [(w["start"], w["end"], w["word"]) for s in res["segments"] for w in s["words"] if "start" in w]
    with open(os.path.join(CHECK, "film_words.txt"), "w", encoding="utf-8") as f:
        for s in res["segments"]:
            f.write("%s %s\n" % (timeline.fmt(s["start"]), s["text"].strip()))
    with open(os.path.join(CHECK, "joints.txt"), "w", encoding="utf-8") as f:
        for j in joints:
            near = [w for w in fw if j - 3 < w[0] < j + 3]
            f.write("%s | %s\n" % (timeline.fmt(j), " ".join(
                ("|" if a < j <= b or (k and near[k - 1][1] < j <= a) else "") + t for k, (a, b, t) in enumerate(near))))
    print("wrote film_check/film_words.txt, joints.txt")


if __name__ == "__main__":
    main()
