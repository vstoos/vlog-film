"""Control the background indexer: python control.py pause|resume|stop|start|status

pause   PAUSE file: the indexer idles and moves its model to system RAM (the GPU keeps ~0.3 GB), disks idle
resume  removes PAUSE; the model goes back to the GPU in seconds
stop    STOP file: finishes the current file and exits (frees the GPU fully)
start   removes PAUSE/STOP and runs indexer.py in the background with the media Python;
        files already in index.db are skipped. Log: <media_search>/index_run.log
status  last lines of the log, PAUSE/STOP state
Runs with any Python 3.10+ (standard library only)."""
import os
import subprocess
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from ms_common import BASE, PAUSE, STOP, media_python  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
cmd = sys.argv[1] if len(sys.argv) > 1 else "status"
LOG, ERR = BASE / "index_run.log", BASE / "index_err.log"

if cmd == "pause":
    PAUSE.touch(); print("Paused: the model leaves the GPU within ~15 s (~0.3 GB CUDA context stays).")
elif cmd == "resume":
    PAUSE.unlink(missing_ok=True); print("Resumed.")
elif cmd == "stop":
    STOP.touch(); print("Will stop after the current file and free the GPU.")
elif cmd == "start":
    PAUSE.unlink(missing_ok=True); STOP.unlink(missing_ok=True)
    py = media_python()
    if not os.path.exists(py):
        raise SystemExit("no media Python at %s: run setup/setup.py --install --with-media-search" % py)
    env = dict(os.environ, PYTHONIOENCODING="utf-8")
    kw = {"creationflags": 0x08000000 | 0x00000200} if os.name == "nt" else {"start_new_session": True}
    subprocess.Popen([py, os.path.join(HERE, "indexer.py")], cwd=HERE, env=env,
                     stdout=open(LOG, "w", encoding="utf-8"), stderr=open(ERR, "w", encoding="utf-8"), **kw)
    print("Started in the background; log:", LOG)
elif cmd == "status":
    if LOG.exists():
        print("".join(open(LOG, encoding="utf-8", errors="replace").readlines()[-3:]).rstrip())
    else:
        print("no log yet")
    for f in (PAUSE, STOP):
        if f.exists():
            print(f.name, "file present")
else:
    raise SystemExit(__doc__)
