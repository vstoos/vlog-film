"""Links the user needs to add dub tracks in Studio: listen, download, and the video's Studio pages.

The user listens on the phone through media_server.py and downloads the .wav to add it in YouTube Studio ->
Languages. A plain link to a .wav often opens the player instead of saving it, so each file gets a
"?dl=1" download link too (user, 07.12.2026: "add this to the skill, it is awkward to ask every time").

usage: python handoff_links.py [--video VIDEO_ID ...] FILE [FILE ...]
config.json: "media_url" (how the phone reaches the server, e.g. http://100.79.4.57:8765) and
"media_config" (the server's config.json with its folders; default media_server's own folders)."""
import argparse
import json
import os
import re
import urllib.parse

import vfconfig as cfg


def folders():
    """[(key, path)] the media server serves, from its config.json."""
    p = cfg.get("media_config") or os.path.join(os.path.dirname(os.path.abspath(__file__)), "media_server_config.json")
    try:
        conf = json.load(open(p, encoding="utf-8"))
    except (OSError, ValueError):
        return []
    out, seen = [], set()
    for f in conf.get("folders", []):
        path = os.path.abspath(os.path.expanduser(f["path"]))
        # the same URL key as media_server.py: the "key", else the folder name, made URL-safe and unique
        key = re.sub(r"[^A-Za-z0-9_-]+", "-", f.get("key") or os.path.basename(path)).strip("-").lower() or "root"
        while key in seen:
            key += "-"
        seen.add(key)
        out.append((key, os.path.normcase(path), re.compile(f["only"], re.I) if f.get("only") else None))
    return out


def file_url(base, path):
    """(listen, download) URLs for a local file, or None when no served folder holds it."""
    full = os.path.normcase(os.path.abspath(path))
    best = None
    for key, root, only in folders():
        if only and not only.search(os.path.basename(path)):
            continue          # the server hides this file in that folder
        if full.startswith(root + os.sep) and (best is None or len(root) > len(best[1])):
            best = (key, root)
    if best is None:
        return None
    rel = os.path.relpath(os.path.abspath(path), best[1]).replace(os.sep, "/")
    q = urllib.parse.quote(rel)
    return "%s/%s/play/%s" % (base, best[0], q), "%s/%s/file/%s?dl=1" % (base, best[0], q)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--video", action="append", default=[], help="YouTube video id (repeatable)")
    ap.add_argument("files", nargs="*")
    a = ap.parse_args()
    base = (cfg.get("media_url") or "http://localhost:8765").rstrip("/")
    for v in a.video:
        print("Studio, languages (add the dub tracks): https://studio.youtube.com/video/%s/translations" % v)
        print("Studio, details (related video, end screen): https://studio.youtube.com/video/%s/edit" % v)
    for f in a.files:
        u = file_url(base, f)
        if u is None:
            print("%s: not in a folder the media server serves (add it to its config.json)" % f)
            continue
        print("%s\n  listen:   %s\n  download: %s" % (os.path.basename(f), u[0], u[1]))


if __name__ == "__main__":
    main()
