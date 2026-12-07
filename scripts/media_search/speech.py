"""Index what was said: the WhisperX transcripts of film projects (config "media_projects", glob patterns of
project.py files; each project's transcripts/*.json) with EmbeddingGemma 2, text only.
-> <media_search>/speech.db table speech(path, t0, t1, text, emb), chunks of about 25 s. Rebuilds from scratch
(fast). A transcript is matched to its source clip by the project's FOOT / SRC folder, else by file name in
inventory.json (run inventory.py first)."""
import glob, json, os, re, sqlite3
from pathlib import Path
import numpy as np
import torch
from ms_common import BASE, PROJECTS, TEXT_REPO, device

if not PROJECTS:
    raise SystemExit('config "media_projects" is empty: add glob patterns of project.py files, '
                     'e.g. ["C:/Data/*/project.py"]')
inv = json.load(open(BASE / "inventory.json", encoding="utf-8")) if (BASE / "inventory.json").exists() else []
by_name = {}
for it in inv:
    by_name.setdefault(os.path.basename(it["path"]).lower(), []).append(it["path"])
    for c in it.get("copies", []):
        by_name.setdefault(os.path.basename(c).lower(), []).append(c)

projects = sorted({p for pat in PROJECTS for p in glob.glob(os.path.expanduser(pat))})


def src_of(pp):
    txt = open(pp, encoding="utf-8", errors="replace").read()
    m = re.search(r'^FOOT\s*=\s*"([^"]+)"', txt, re.M) or re.search(r'^SRC\s*=\s*"([^"]+)"', txt, re.M)
    return m.group(1) if m else None


def resolve(src, clip):
    if src:
        p = os.path.join(src, clip)
        if os.path.exists(p):
            return os.path.normpath(p)
    cands = by_name.get(clip.lower(), [])
    if src:
        tail = Path(src).name.lower()
        for c in cands:
            if tail in c.lower():
                return c
    return cands[0] if len(cands) == 1 else None


chunks, miss, seen = [], 0, set()
for pp in projects:
    proj = Path(pp).parent
    src = src_of(pp)
    for tj in glob.glob(str(proj / "transcripts" / "*.json")):
        try:
            j = json.load(open(tj, encoding="utf-8"))
        except ValueError:
            continue
        clip = j.get("clip") or Path(tj).stem + ".MOV"
        path = resolve(src, clip)
        if not path:
            miss += 1; continue
        if path in seen:
            continue
        seen.add(path)
        cur, t0, t1 = [], None, None
        for s in j.get("segments", []):
            if t0 is None:
                t0 = s["start"]
            cur.append(s["text"].strip()); t1 = s["end"]
            if t1 - t0 >= 25:
                chunks.append((path, t0, t1, " ".join(cur))); cur, t0 = [], None
        if cur:
            chunks.append((path, t0, t1, " ".join(cur)))
print(len(projects), "projects,", len(seen), "clips,", len(chunks), "chunks,", miss, "transcripts without a source file")
if not chunks:
    raise SystemExit("nothing to index")

from sentence_transformers import SentenceTransformer
dev = device(min_free_gb=3)
m = SentenceTransformer(TEXT_REPO, device=dev,
                        model_kwargs={"torch_dtype": torch.bfloat16 if dev != "cpu" else torch.float32},
                        config_kwargs={"vision_config": None, "audio_config": None})
E = m.encode([c[3] for c in chunks], prompt_name="Document", normalize_embeddings=True, batch_size=32,
             show_progress_bar=False)
db = sqlite3.connect(BASE / "speech.db")
db.executescript("drop table if exists speech; create table speech(path text, t0 real, t1 real, text text, emb blob);")
db.executemany("insert into speech values(?,?,?,?,?)",
               [(p, a, b, t, e.astype(np.float16).tobytes()) for (p, a, b, t), e in zip(chunks, E)])
db.commit()
print("speech.db written:", BASE / "speech.db")
