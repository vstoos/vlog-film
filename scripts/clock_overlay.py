"""A small clock in a top corner showing the real time of day of a talking clip (user, 21.11.2026: time-critical
trips such as a one-day 1500-km challenge; see SKILL.md "Clock in the corner").

The time is the clip's recording start (scan_meta.py / the file's creation time, iPhone files carry local time with
their offset) plus the clip second, so every cut keeps it right. Used by burn_in.py through the spec key
    "clock": {"start": "2025-08-22T08:24:40+0200",     # the clip's creation time (local, with offset)
              "ranges": [[a, b], ...],                  # optional: only these clip seconds (e.g. not a range moved
                                                        # out of order, like a subscribe call recorded later)
              "side": "auto" | "left" | "right"}        # default auto: the free side of the face
A portrait b-roll (ScanMyTesla panel, screenshot) standing on that side pushes the clock just past its inner edge.

usage (check frame): python clock_overlay.py <clip.mov> <start iso> <second> <out.png>
"""
import datetime as _dt
import os
import subprocess
import sys

SIZE, MARGIN, Y = 54, 36, 34
WHITE = "0xBFBFBF"          # graphics white in HLG, as the captions


def epoch_local(iso):
    """Seconds to add to the clip's pts so that drawtext's gmtime prints the local wall-clock time."""
    t = _dt.datetime.strptime(iso.replace("Z", "+0000"), "%Y-%m-%dT%H:%M:%S%z")
    return int(t.replace(tzinfo=_dt.timezone.utc).timestamp())   # wall time read as if it were UTC


def _text(epoch):
    # ffmpeg drawtext cannot take ':' inside the strftime format, so hours and minutes are two expansions
    return r"%%{pts\:gmtime\:%d\:%%H}\:%%{pts\:gmtime\:%d\:%%M}" % (epoch, epoch)


def drawtext(font, epoch, x, enable=None):
    en = (":enable='%s'" % enable) if enable else ""
    return ("drawtext=fontfile='%s':text='%s':fontsize=%d:fontcolor=%s:x=%s:y=%d:box=1:boxcolor=black@0.45:"
            "boxborderw=14%s," % (font, _text(epoch), SIZE, WHITE, x, Y, en))


def chain(clip_side, epoch, font, panels=(), ranges=None, frame_w=1920):
    """Filter chain text (ends with ','). clip_side: 'left' or 'right' (where the clock goes); panels: list of
    (t0, t1, x, w) portrait pictures (x = left edge) that may stand on that side."""
    base_x = str(MARGIN) if clip_side == "left" else "w-text_w-%d" % MARGIN
    own = [(a, b, x, w) for a, b, x, w in panels if (x == 0) == (clip_side == "left")]
    def shifted(x, w):
        return str(x + w + MARGIN) if clip_side == "left" else "%d-text_w-%d" % (x, MARGIN)
    win = "+".join("between(t,%s,%s)" % (a, b) for a, b in ranges) if ranges else None
    out, busy = "", "+".join("between(t,%s,%s)" % (a, b) for a, b, _, _ in own) if own else None
    if busy:
        cond = "not(%s)" % busy
        out += drawtext(font, epoch, base_x, "%s*(%s)" % (cond, win) if win else cond)
        for a, b, x, w in own:
            c = "between(t,%s,%s)" % (a, b)
            out += drawtext(font, epoch, shifted(x, w), "%s*(%s)" % (c, win) if win else c)
    else:
        out += drawtext(font, epoch, base_x, win)
    return out


if __name__ == "__main__":
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    import vfconfig as vf
    clip, iso, t, out = sys.argv[1:5]
    f = chain("right", epoch_local(iso), vf.ff_font(vf.FONT_BOLD))
    subprocess.run([vf.FFMPEG, "-v", "error", "-y", "-ss", t, "-copyts", "-i", clip, "-vf", f.rstrip(","),
                    "-frames:v", "1", out], check=True)
