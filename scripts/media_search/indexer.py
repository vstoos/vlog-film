"""Index the archive with Clipstral. Resumable: files already in the DB are skipped.
Usage: python indexer.py [--limit N] [--only SUBSTR]
DB: <media_search>/index.db ; thumbs: <media_search>/thumbs/<file_id>/<seg>.jpg (config "media_search")
Videos -> segments (30 s, 60 s for clips > 10 min, whole clip if < 45 s), 8 frames each at 224 px
          -> one video embedding per segment + one image embedding per frame.
Photos -> one image embedding. TeslaCam: front camera only. Source files are only read.
Pause / stop / start: control.py (PAUSE moves the model to RAM; STOP exits after the current file);
it also pauses by itself while a film render (melt) runs."""
import io, json, os, queue, re, sqlite3, subprocess, sys, threading, time
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import numpy as np
import torch
from PIL import Image

from ms_common import BASE, FFMPEG as FF, FFPROBE as FP, MELT, PAUSE, STOP, VISION_REPO, device
import vfconfig  # on sys.path through ms_common
THUMBS = BASE / "thumbs"
NF = 8
args = sys.argv[1:]
LIMIT = int(args[args.index("--limit") + 1]) if "--limit" in args else None
ONLY = args[args.index("--only") + 1].lower() if "--only" in args else None

db = sqlite3.connect(BASE / "index.db", check_same_thread=False)
db.executescript("""
create table if not exists files(id integer primary key, path text unique, kind text, size int, mtime real,
  dur real, width int, height int, created text, lat real, lon real, status text);
create table if not exists segs(id integer primary key, file_id int, t0 real, t1 real, thumb text, emb blob);
create table if not exists frames(seg_id int, t real, emb blob);
create index if not exists segs_file on segs(file_id);
create index if not exists frames_seg on frames(seg_id);
""")
lock = threading.Lock()


def probe(p):
    r = subprocess.run([FP, "-v", "error", "-print_format", "json", "-show_format", "-show_streams", p],
                       capture_output=True, text=True, encoding="utf-8", errors="replace")
    try:
        j = json.loads(r.stdout)
    except Exception:
        return None
    fmt = j.get("format", {})
    tags = {k.lower(): v for k, v in fmt.get("tags", {}).items()}
    vs = next((s for s in j.get("streams", []) if s.get("codec_type") == "video"), {})
    created = tags.get("com.apple.quicktime.creationdate") or tags.get("creation_time")
    lat = lon = None
    m = re.match(r"([+-]\d+\.\d+)([+-]\d+\.\d+)", tags.get("com.apple.quicktime.location.iso6709", "") or tags.get("location", ""))
    if m:
        lat, lon = float(m.group(1)), float(m.group(2))
    return dict(dur=float(fmt.get("duration") or 0), width=vs.get("width"), height=vs.get("height"),
                created=created, lat=lat, lon=lon)


def grab(p, t):
    r = subprocess.run([FF, "-v", "error", "-ss", f"{t:.2f}", "-i", p, "-frames:v", "1", "-vf", "scale=448:-2",
                        "-f", "image2pipe", "-vcodec", "mjpeg", "-q:v", "4", "-"], capture_output=True)
    if not r.stdout:
        return None
    try:
        return Image.open(io.BytesIO(r.stdout)).convert("RGB")
    except Exception:
        return None


BUSY = os.path.basename(MELT).lower()  # auto-pause while a film render runs
_pstate = {"on": False}


def render_running():
    try:
        cmd = ["tasklist", "/FO", "CSV", "/NH"] if os.name == "nt" else ["ps", "-A", "-o", "comm="]
        out = subprocess.run(cmd, capture_output=True, text=True).stdout.lower()
    except Exception:
        return False
    if os.name == "nt":
        return f'"{BUSY}"' in out
    return any(os.path.basename(line.strip()) == BUSY for line in out.splitlines())


_render = {"t": 0.0, "on": False}
_rlock = threading.Lock()


def render_cached():
    with _rlock:
        if time.time() - _render["t"] > 30:
            _render.update(t=time.time(), on=render_running())
        return _render["on"]


def wait_if_paused(gpu=False):
    """Block while PAUSE exists or a render runs. gpu=True (main thread only): also move the model
    to system RAM during the pause so the card is free, and back to the GPU on resume.
    Returns the seconds spent paused."""
    slept = 0.0
    while True:
        why = "PAUSE file" if PAUSE.exists() else ("render (melt.exe) running" if render_cached() else None)
        if not why or STOP.exists():
            if _pstate["on"]:
                _pstate["on"] = False
                print(time.strftime("%H:%M"), "resumed", flush=True)
            if gpu:
                gpu_load()
            return slept
        if not _pstate["on"]:
            _pstate.update(on=True, why=why)
            print(time.strftime("%H:%M"), "paused:", why, flush=True)
        if gpu:
            gpu_unload()
        time.sleep(10); slept += 10


def plan_segments(d):
    if d <= 45:
        return [(0.0, d)]
    L = 60.0 if d > 600 else 30.0
    n = max(1, round(d / L))
    step = d / n
    return [(i * step, (i + 1) * step) for i in range(n)]


def extract(item):
    """CPU/disk side: returns (item, meta, [(t0,t1,[frames],[times])]) or None."""
    p = item["path"]
    if item["kind"] == "photo":
        try:
            im = Image.open(p).convert("RGB")
        except Exception:
            im = grab(p, 0)
        if im is None:
            return item, None, []
        im.thumbnail((448, 448))
        meta = dict(dur=0, width=im.width, height=im.height, created=None, lat=None, lon=None)
        try:
            ex = Image.open(p).getexif()
            meta["created"] = ex.get(306)
        except Exception:
            pass
        return item, meta, [(0, 0, [im], [0])]
    meta = probe(p)
    if not meta or meta["dur"] <= 0.5:
        return item, meta, []
    segs = []
    for t0, t1 in plan_segments(meta["dur"]):
        wait_if_paused()
        ts = [t0 + (t1 - t0) * (i + 0.5) / NF for i in range(NF)]
        ims = [grab(p, t) for t in ts]
        keep = [(im, t) for im, t in zip(ims, ts) if im is not None]
        if keep:
            segs.append((t0, t1, [k[0] for k in keep], [k[1] for k in keep]))
    return item, meta, segs


# ---- model
from transformers import AutoImageProcessor, AutoModel
dev = device()
dt = torch.bfloat16 if dev != "cpu" else torch.float32
REPO = VISION_REPO
model = AutoModel.from_pretrained(REPO, trust_remote_code=True, dtype=dt).eval().to(dev)
iproc = AutoImageProcessor.from_pretrained(REPO, trust_remote_code=True, size=224)


_gpu = {"on": True}


def gpu_unload():
    if _gpu["on"] and dev != "cpu":
        model.to("cpu"); torch.cuda.empty_cache(); _gpu["on"] = False
        print(time.strftime("%H:%M"), f"model moved to RAM, GPU memory held now {torch.cuda.memory_reserved(dev)/2**20:.0f} MB "
              "(plus ~0.3-0.5 GB CUDA context; use stop to free everything)", flush=True)


def gpu_load():
    if not _gpu["on"]:
        model.to(dev); _gpu["on"] = True
        print(time.strftime("%H:%M"), "model back on the GPU", flush=True)


@torch.inference_mode()
def embed(segs):
    out = []
    for t0, t1, ims, ts in segs:
        pv = iproc(ims)["pixel_values"]
        fe = model.get_image_features([x.to(dev, dt) for x in pv]).float().cpu().numpy()
        if len(ims) >= 4:
            ve = model.get_video_features([torch.stack(pv).to(dev, dt)]).float().cpu().numpy()[0]
        else:
            ve = fe.mean(0); ve /= np.linalg.norm(ve)
        out.append((fe, ve))
    return out


def store(item, meta, segs, embs):
    with lock:
        cur = db.execute("insert or replace into files(path,kind,size,mtime,dur,width,height,created,lat,lon,status) "
                         "values(?,?,?,?,?,?,?,?,?,?,?)",
                         (item["path"], item["kind"], item["size"], item["mtime"], (meta or {}).get("dur"),
                          (meta or {}).get("width"), (meta or {}).get("height"), (meta or {}).get("created"),
                          (meta or {}).get("lat"), (meta or {}).get("lon"), "ok" if segs else "empty"))
        fid = cur.lastrowid
        (THUMBS / str(fid)).mkdir(parents=True, exist_ok=True)
        for k, ((t0, t1, ims, ts), (fe, ve)) in enumerate(zip(segs, embs)):
            th = ims[len(ims) // 2].copy(); th.thumbnail((320, 320))
            tp = THUMBS / str(fid) / f"{k:04d}.jpg"
            th.save(tp, quality=70)
            sid = db.execute("insert into segs(file_id,t0,t1,thumb,emb) values(?,?,?,?,?)",
                             (fid, t0, t1, str(tp), ve.astype(np.float16).tobytes())).lastrowid
            db.executemany("insert into frames(seg_id,t,emb) values(?,?,?)",
                           [(sid, t, e.astype(np.float16).tobytes()) for t, e in zip(ts, fe)])
        db.commit()


def main():
    if not (BASE / "inventory.json").exists():
        raise SystemExit("no inventory.json yet: run inventory.py first")
    inv = json.load(open(BASE / "inventory.json", encoding="utf-8"))
    done = {r[0] for r in db.execute("select path from files")}
    todo = []
    for it in inv:
        pl = it["path"].lower()
        if it["path"] in done:
            continue
        if ONLY and ONLY not in pl:
            continue
        if "teslacam" in pl and it["kind"] == "video" and "front" not in os.path.basename(pl):
            continue
        todo.append(it)
    if LIMIT:
        todo = todo[:LIMIT]
    print(f"{len(todo)} files to index", flush=True)
    # one small pool per drive so a slow USB disk does not starve the others
    by_drive = defaultdict(list)
    for it in todo:
        by_drive[os.path.splitdrive(it["path"])[0].upper() or "/".join(it["path"].split("/")[:2])].append(it)
    q = queue.Queue(maxsize=32)

    def worker(src):
        while True:
            wait_if_paused()
            try:
                it = src.get_nowait()
            except queue.Empty:
                return
            try:
                q.put(extract(it))
            except Exception as e:
                print("ERR extract", it["path"], repr(e)[:200], flush=True)
                q.put((it, None, []))

    threads = []
    for v in by_drive.values():
        src = queue.Queue()
        for it in v:
            src.put(it)
        for _ in range(int(vfconfig.get("media_workers_per_disk") or 2)):
            threads.append(threading.Thread(target=worker, args=(src,), daemon=True))
    for th in threads:
        th.start()
    n, nseg, t0, paused_s = 0, 0, time.time(), 0.0
    while n < len(todo):
        if STOP.exists():
            print(f"STOP file found: stopped after {n} files; run control.py start to continue", flush=True)
            db.commit(); os._exit(0)
        while True:   # poll so a pause is noticed (and VRAM freed) even while the queue is empty
            paused_s += wait_if_paused(gpu=True)
            if STOP.exists():
                break
            try:
                item, meta, segs = q.get(timeout=5)
                break
            except queue.Empty:
                continue
        if STOP.exists():
            continue
        try:
            embs = embed(segs) if segs else []
            store(item, meta, segs, embs)
        except Exception as e:
            print("ERR", item["path"], repr(e)[:200], flush=True)
        n += 1; nseg += len(segs)
        if n % 50 == 0 or n == len(todo):
            el = time.time() - t0 - paused_s
            print(f"{n}/{len(todo)} files, {nseg} segs, {el/60:.1f} min, eta {el/n*(len(todo)-n)/3600:.1f} h", flush=True)
    print("done", flush=True)


if __name__ == "__main__":
    main()
