"""Shared settings for the footage search (optional part of the skill, see references/media_search.md).

config.json keys (all optional except media_search):
  media_search    folder for the index: index.db, speech.db, thumbs/, inventory.json, .venv (default ~/media-search)
  media_roots     folders to index, in order of preference: of two copies (same name and size) the one under
                  the earlier root is kept (default: [~/Videos])
  media_skip_dirs extra folder names to skip (lower case), added to the built-in list
  media_projects  glob patterns of film project.py files whose transcripts/ go into speech.db
                  (default: none, then speech.py has nothing to do)
"""
import os
import sys
from pathlib import Path

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import vfconfig  # noqa: E402

BASE = Path(os.path.expanduser(vfconfig.get("media_search") or "~/media-search"))
BASE.mkdir(parents=True, exist_ok=True)
ROOTS = vfconfig.get("media_roots") or [os.path.expanduser("~/Videos")]
if isinstance(ROOTS, str):
    ROOTS = [r for r in ROOTS.split(";") if r]
SKIP_DIRS = {"$recycle.bin", "system volume information", "film_check", ".venv", "node_modules", "subs",
             "thumbs", "__pycache__"} | {d.lower() for d in (vfconfig.get("media_skip_dirs") or [])}
PROJECTS = vfconfig.get("media_projects") or []
if isinstance(PROJECTS, str):
    PROJECTS = [p for p in PROJECTS.split(";") if p]
FFMPEG, FFPROBE, MELT = vfconfig.FFMPEG, vfconfig.FFPROBE, vfconfig.MELT
PAUSE, STOP = BASE / "PAUSE", BASE / "STOP"
VISION_REPO = "mistralai/Mistral-Multimodal-Embed-1B"   # Apache-2.0, ~3 GB on the GPU
TEXT_REPO = "google/embeddinggemma-2"                   # Apache-2.0, speech transcripts


def device(min_free_gb=4):
    """CUDA card with the most free memory (or config "gpu"); CPU when there is none (slow but works)."""
    import torch
    if not torch.cuda.is_available():
        return "cpu"
    return "cuda:%d" % vfconfig.cuda_index(min_free_gb=min_free_gb)


def media_python():
    return str(BASE / ".venv" / ("Scripts/python.exe" if os.name == "nt" else "bin/python"))
