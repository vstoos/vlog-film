"""List every video and photo under the configured roots (config "media_roots"). Read-only.
-> <media_search>/inventory.json. Of two files with the same name and size the one under the earlier root is
kept and the others are listed as its "copies". Run again to pick up new footage, then run indexer.py."""
import json, os
from collections import defaultdict
from ms_common import BASE, ROOTS, SKIP_DIRS

VEXT = {".mov", ".mp4", ".m4v", ".mts", ".avi", ".mkv"}
PEXT = {".jpg", ".jpeg", ".heic", ".png", ".dng"}

items = []
for rank, root in enumerate(ROOTS):
    if not os.path.exists(root):
        print("missing", root); continue
    for dp, dns, fns in os.walk(root):
        dns[:] = [d for d in dns if d.lower() not in SKIP_DIRS and not d.startswith(".")]
        for f in fns:
            ext = os.path.splitext(f)[1].lower()
            if ext in VEXT or ext in PEXT:
                p = os.path.join(dp, f)
                try:
                    st = os.stat(p)
                except OSError:
                    continue
                if st.st_size < 20_000:
                    continue
                items.append(dict(path=p, kind="video" if ext in VEXT else "photo", size=st.st_size,
                                  mtime=st.st_mtime, root=rank))
items.sort(key=lambda x: x["root"])
seen, uniq, dups = {}, [], 0
for it in items:
    k = (os.path.basename(it["path"]).lower(), it["size"])
    if k in seen:
        seen[k].setdefault("copies", []).append(it["path"]); dups += 1
    else:
        seen[k] = it; uniq.append(it)
json.dump(uniq, open(BASE / "inventory.json", "w", encoding="utf-8"), ensure_ascii=False)
agg = defaultdict(lambda: [0, 0, 0, 0])
for it in uniq:
    a = agg[ROOTS[it.pop("root")]]
    if it["kind"] == "video": a[0] += 1; a[1] += it["size"]
    else: a[2] += 1; a[3] += it["size"]
for k, (nv, sv, np_, sp) in agg.items():
    print(f"{k:28} video {nv:6} {sv/1e9:8.1f} GB   photo {np_:6} {sp/1e9:6.1f} GB")
print("unique", len(uniq), "duplicates skipped", dups, "->", BASE / "inventory.json")
