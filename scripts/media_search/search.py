"""Search the archive: python search.py "запит" [--k 24] [--html out.html] [--path SUBSTR]
Run it with the media Python (<media_search>/.venv); index built by inventory.py + indexer.py (+ speech.py).
Ranks segments by the Clipstral video embedding, shows the best frame time inside the segment,
one result per file (the best segment). Writes a self-contained HTML page (thumbs inlined)."""
import base64, html, sqlite3, sys, time
from pathlib import Path
import numpy as np
import torch

from ms_common import BASE, TEXT_REPO, VISION_REPO, device
a = sys.argv[1:]
query = a[0]
K = int(a[a.index("--k") + 1]) if "--k" in a else 24
OUT = a[a.index("--html") + 1] if "--html" in a else str(BASE / "last_search.html")
PATHF = a[a.index("--path") + 1].lower() if "--path" in a else None

from transformers import AutoModel, AutoTokenizer
dev = device(min_free_gb=3)
dt = torch.bfloat16 if dev != "cpu" else torch.float32
REPO = VISION_REPO
model = AutoModel.from_pretrained(REPO, trust_remote_code=True, dtype=dt).eval().to(dev)
tok = AutoTokenizer.from_pretrained(REPO, trust_remote_code=True)
with torch.inference_mode():
    t = tok([query], padding=True, return_tensors="pt")
    q = model.get_text_features(t.input_ids.to(dev), t.attention_mask.to(dev)).float().cpu().numpy()[0]

if not (BASE / "index.db").exists():
    raise SystemExit(f"no index yet in {BASE}: run inventory.py, then control.py start")
db = sqlite3.connect(f"file:{BASE / 'index.db'}?mode=ro", uri=True, timeout=30)
rows = db.execute("select s.id, s.file_id, s.t0, s.t1, s.thumb, s.emb, f.path, f.created, f.kind "
                  "from segs s join files f on f.id = s.file_id").fetchall()
if PATHF:
    rows = [r for r in rows if PATHF in r[6].lower()]
E = np.frombuffer(b"".join(r[5] for r in rows), dtype=np.float16).reshape(len(rows), -1).astype(np.float32)
sc = E @ q
best = {}
for i in np.argsort(-sc):
    fid = rows[i][1]
    if fid not in best:
        best[fid] = i
    if len(best) >= K:
        break
res = []
for fid, i in best.items():
    sid, _, t0, t1, thumb, _, path, created, kind = rows[i]
    fr = db.execute("select t, emb from frames where seg_id=?", (sid,)).fetchall()
    tt = t0
    if fr and kind == "video":
        fe = np.frombuffer(b"".join(x[1] for x in fr), dtype=np.float16).reshape(len(fr), -1).astype(np.float32)
        tt = fr[int(np.argmax(fe @ q))][0]
    res.append(dict(score=float(sc[i]), path=path, t=tt, created=created, thumb=thumb, kind=kind))


def mmss(s):
    return f"{int(s // 60)}:{int(s % 60):02d}"


for r in res:
    print(f"{r['score']:.3f}  {r['path']}" + (f"  @ {mmss(r['t'])}" if r["kind"] == "video" else ""))

# ---- what was said (existing transcripts, EmbeddingGemma 2)
speech = []
if (BASE / "speech.db").exists():
    from sentence_transformers import SentenceTransformer
    gm = SentenceTransformer(TEXT_REPO, device=dev, model_kwargs={"torch_dtype": dt},
                             config_kwargs={"vision_config": None, "audio_config": None})
    gq = gm.encode(query, prompt_name="SearchQuery", normalize_embeddings=True)
    sdb = sqlite3.connect(BASE / "speech.db")
    srows = sdb.execute("select path, t0, t1, text, emb from speech").fetchall()
    if PATHF:
        srows = [r for r in srows if PATHF in r[0].lower()]
    if srows:
        SE = np.frombuffer(b"".join(r[4] for r in srows), dtype=np.float16).reshape(len(srows), -1).astype(np.float32)
        ss = SE @ gq
        for i in np.argsort(-ss)[:10]:
            p, t0, t1, txt, _ = srows[i]
            speech.append(dict(score=float(ss[i]), path=p, t=t0, text=txt))
print("\nсказане:")
for s in speech:
    print(f"{s['score']:.3f}  {s['path']} @ {int(s['t'] // 60)}:{int(s['t'] % 60):02d}  {s['text'][:90]}")

said = "".join(f'<li><b>{html.escape(Path(s["path"]).name)} @ {int(s["t"] // 60)}:{int(s["t"] % 60):02d}</b> '
               f'<small>{html.escape(str(Path(s["path"]).parent))}</small><br>{html.escape(s["text"])}</li>'
               for s in speech)
cards = []
for r in res:
    try:
        b64 = base64.b64encode(open(r["thumb"], "rb").read()).decode()
    except OSError:
        b64 = ""
    when = (r["created"] or "")[:10]
    at = f" @ {mmss(r['t'])}" if r["kind"] == "video" else ""
    cards.append(f'<div class="c"><img src="data:image/jpeg;base64,{b64}"><div class="m"><b>{html.escape(Path(r["path"]).name)}{at}</b>'
                 f'<br>{html.escape(str(Path(r["path"]).parent))}<br>{when} &middot; {r["score"]:.3f}</div></div>')
page = f"""<!doctype html><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Пошук: {html.escape(query)}</title>
<style>:root{{color-scheme:light dark}}body{{font:14px system-ui,sans-serif;margin:16px;background:Canvas;color:CanvasText}}
.g{{display:grid;grid-template-columns:repeat(auto-fill,minmax(260px,1fr));gap:12px}}
.c img{{width:100%;border-radius:6px;display:block}}.m{{font-size:12px;margin-top:4px;word-break:break-all}}</style>
<h2>{html.escape(query)}</h2><p>{len(rows)} фрагментів у базі, {time.strftime('%d.%m.%Y %H:%M')}</p><h3>Що видно</h3><div class="g">{''.join(cards)}</div>
<h3>Що сказано (транскрипти {len(speech) and 'готових проєктів' or '- немає'})</h3><ol>{said}</ol>"""
open(OUT, "w", encoding="utf-8").write(page)
print("html:", OUT)
