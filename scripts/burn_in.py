"""Burn pictures and captions into a talking clip at its own seconds, so every cut keeps them in sync.

filmkit shows the talking clip only while it talks: what must appear over the speech (b-roll, a phone
screenshot, a caption) goes into the clip's picture. A portrait picture (phone screenshot, vertical clip,
portrait photo) stands at full frame height flush against the frame edge on the free side of the
speaker's face, which stays in view; a landscape
one covers the frame.

usage: python burn_in.py <clip.mov> <out.mov> <spec.json>
spec: {"broll": [[second, length, picture, second in the picture, speed?, {options}?], ...],
                                             # options {"pip": [x, y, w] or "auto", "shrink": 1.2, "grow": 0}:
                                             # a landscape picture starts full frame, shrinks into a w-wide 16:9
                                             # box (white edge) after `shrink` s, so the speaker shows beside it,
                                             # and grows back to full frame `grow` s before its end; "auto" puts a
                                             # 800-px box at the top on the free side of the face;
                                             # {"opacity": 0.8}: the frame shows through the picture
                                             # (ScanMyTesla panels, user 18.11.2026);
                                             # {"side": "left"/"right"}: a portrait picture on that edge instead of
                                             # the free side of the face (no face, a screen to keep in view)
       "zoom": [[start, end, factor?], ...],  # punch-in on the speaker's face for an emphasised phrase
                                             # (default 1.15, eased in and out in 0.35 s; [s, e, f, 0]: hard cut)
       "captions": [[second, length, title, subtitle, "top"?], ...],   # "top": band at the top
       "mute": [[start, end], ...],          # a tongue click or knock in a pause: silenced, picture untouched
       "arrows": [[[t, x, y], ...], ...],    # an arrow whose tip follows these points (track() makes them);
                                             # {"keys": [...], "side": "left"}: the arrow comes from the upper left
       "subscribe": [at, ...],              # the animated subscribe banner (subscribe.py) on the speaker's own
                                             # call: at = clip second of the word "subscribe" (the cursor clicks the
                                             # button on it), or [that second, second of the word "bell"]
       "clock": {"start": "<creation time, ISO with offset>", "ranges": [[a, b]]?, "side": "auto"?},
                                             # time of day in a top corner (clock_overlay.py)
       "lang": "pl", "onscreen": "<project>/subs/onscreen.json"}   # optional: captions in a second language
Second language: each caption text found in "onscreen" ({"text": {"pl": ...}}) or in "tr" ({"text": "..."})
is shown in that language too: a title alone with its translation as the second line, a title with a
subtitle in turn (the film's language first, then the translation), as filmkit does.
From a project script: import burn_in; burn_in.burn(clip, out, broll, captions).
"""
import json
import subprocess
import sys

import numpy as np

import vfconfig as vf

W, H = 1920, 1080
FADE = 0.3          # a portrait picture fades in and out; one right after another replaces it without a blink
HLG_TAGS = ["-color_primaries", "bt2020", "-color_trc", "arib-std-b67", "-colorspace", "bt2020nc"]
SDR_TO_HLG = ("setparams=color_trc=bt709:color_primaries=bt709:colorspace=bt709:range=tv,format=yuv444p,"
              "libplacebo=colorspace=bt2020nc:color_primaries=bt2020:color_trc=arib-std-b67:range=tv:format=yuv420p10le,")
IMAGE = (".png", ".jpg", ".jpeg", ".heic")


def is_image(pic):
    return pic.lower().endswith(IMAGE)


def size(pic):
    """Displayed width and height: a phone clip's rotation tag swaps them."""
    st = json.loads(subprocess.run([vf.FFPROBE, "-v", "error", "-select_streams", "v:0", "-show_entries",
                                    "stream=width,height:stream_side_data=rotation", "-of", "json", pic],
                                   capture_output=True, text=True).stdout)["streams"][0]
    rot = next((abs(int(d["rotation"])) for d in st.get("side_data_list", []) if "rotation" in d), 0)
    return (st["height"], st["width"]) if rot in (90, 270) else (st["width"], st["height"])


def portrait(pic):
    w, h = size(pic)
    return h > w


def face_box(clip, t0, n, samples=3):
    """Left and right edge (px of a 1920 frame) of the speaker's face over [t0, t0+n]: the union of the
    largest face in a few frames. None when no face is found."""
    det, box = None, None
    for t in np.linspace(t0 + 0.2, t0 + n - 0.2, samples):
        raw = subprocess.run([vf.FFMPEG, "-v", "error", "-ss", "%.2f" % t, "-i", clip, "-frames:v", "1",
                              "-vf", "scale=640:360", "-f", "rawvideo", "-pix_fmt", "bgr24", "-"],
                             capture_output=True).stdout
        if len(raw) < 640 * 360 * 3:
            continue
        import cv2
        det = det or cv2.FaceDetectorYN.create(vf.FACE_MODEL, "", (640, 360), 0.6, 0.3, 50)
        _, fs = det.detect(np.frombuffer(raw, np.uint8).reshape(360, 640, 3))
        if fs is None:
            continue
        f = max(fs, key=lambda f: f[2] * f[3])
        a, b = f[0] * 3, (f[0] + f[2]) * 3
        box = (min(box[0], a), max(box[1], b)) if box else (a, b)
    return box


def face_center(clip, t0, n, samples=3):
    """Centre (x, y, px of a 1920x1080 frame) of the speaker's face over [t0, t0+n], or the frame centre."""
    det, pts = None, []
    for t in np.linspace(t0 + 0.1, t0 + max(n, 0.3) - 0.1, samples):
        raw = subprocess.run([vf.FFMPEG, "-v", "error", "-ss", "%.2f" % t, "-i", clip, "-frames:v", "1",
                              "-vf", "scale=640:360", "-f", "rawvideo", "-pix_fmt", "bgr24", "-"],
                             capture_output=True).stdout
        if len(raw) < 640 * 360 * 3:
            continue
        import cv2
        det = det or cv2.FaceDetectorYN.create(vf.FACE_MODEL, "", (640, 360), 0.6, 0.3, 50)
        _, fs = det.detect(np.frombuffer(raw, np.uint8).reshape(360, 640, 3))
        if fs is not None:
            f = max(fs, key=lambda f: f[2] * f[3])
            pts.append(((f[0] + f[2] / 2) * 3, (f[1] + f[3] / 2) * 3))
    return tuple(np.median(np.array(pts), axis=0)) if pts else (W / 2, H / 2)


def ease(a, d):
    """ffmpeg expression: 0 before second a, 1 after a+d, smoothstep between (d=0: a hard step)."""
    if d <= 0:
        return "gte(t,%s)" % a
    u = "clip((t-%s)/%s,0,1)" % (round(a, 3), d)
    return "(%s*%s*(3-2*%s))" % (u, u, u)


PLACEBO = "colorspace=bt2020nc:color_primaries=bt2020:color_trc=arib-std-b67:range=tv"
ZOOM, ZOOM_EASE = 1.15, 0.35


def zoom_filter(clip, zooms, prev, out):
    """Punch-ins on the face (user 2026-11-17: "on the words we stress, enlarge my face a little, as other
    bloggers do"): the base picture scaled by `factor` around the face between start and end, eased."""
    terms, cx, cy = [], [], []
    for z in zooms:
        a, b = z[0], z[1]
        f = z[2] if len(z) > 2 else ZOOM
        d = z[3] if len(z) > 3 else ZOOM_EASE
        x, y = face_center(clip, a, b - a)
        terms.append("%s*(%s-%s)" % (f - 1, ease(a, d), ease(b - d, d)))
        cx.append((a, b, x)); cy.append((a, b, y))
    z = "(1+%s)" % "+".join(terms)
    def pick(vals, mid):
        e = str(mid)
        for a, b, v in reversed(vals):
            e = "if(between(t,%s,%s),%s,%s)" % (a - 0.5, b + 0.5, round(v, 1), e)
        return e
    return ("[{p}]libplacebo=w={W}:h={H}:crop_w='iw/{z}':crop_h='ih/{z}':"
            "crop_x='clip({cx}-cw/2,0,iw-cw)':crop_y='clip({cy}-ch/2,0,ih-ch)':{pl}:format=yuv444p10le[{o}];").format(
        p=prev, W=W, H=H, z=z, cx=pick(cx, W / 2), cy=pick(cy, H / 2), pl=PLACEBO, o=out)


def pip_filter(clip, k, s, n, opt):
    """Picture k (landscape) shown full frame, shrinking into a box beside the speaker and growing back."""
    box, shrink, grow, move = opt.get("pip"), opt.get("shrink", 1.2), opt.get("grow", 0.0), opt.get("move", 0.6)
    if box == "auto" or box is None:
        fc = face_box(clip, s + shrink, max(0.5, n - shrink - grow))
        bw = 800
        left = not fc or fc[0] >= W - fc[1]
        box = [60 if left else W - 60 - bw, 70, bw]
    x, y, bw = box
    bh = round(bw * 9 / 16)
    p = "(%s-%s)" % (ease(s + shrink, move), ease(s + n - grow - move, move))
    lerp = lambda full, small: "(%s+(%s)*%s)" % (full, small - full, p)
    e = 14   # px of edge on the full-size picture: about 6 px around the 800-px box; cropped off at full size
    q = "(1-%s)" % p
    return ("[b{k}]pad=iw+{e2}:ih+{e2}:{e}:{e}:color=0xBFBFBF,"
            "libplacebo=w={W}:h={H}:crop_x='{e}*{q}':crop_y='{e}*{q}':crop_w='iw-{e2}*{q}':crop_h='ih-{e2}*{q}':"
            "pos_x='{px}':pos_y='{py}':pos_w='{pw}':pos_h='{ph}':fillcolor=black@0:{pl}:format=yuva444p10le[c{k}];").format(
        k=k, W=W, H=H, e=e, e2=2 * e, q=q, px=lerp(0, x), py=lerp(0, y), pw=lerp(W, bw), ph=lerp(H, bh), pl=PLACEBO)


def side_x(clip, t0, n, pic_w):
    """Left edge for a portrait picture pic_w wide: flush against the frame edge on the wider free side of
    the face (user 2026-11-12: a picture set in from the edge covered part of the face), so it keeps as far
    from the face as it can. Without a face: the left edge."""
    box = face_box(clip, t0, n)
    if not box:
        return 0
    left, right = box[0], W - box[1]      # room left of the face, right of it
    return 0 if left >= right else W - pic_w


def pic_input(k, t0, n, pic, at, speed=1.0, fades=(True, True)):
    """Input args and filter for picture k shown from t0 for n seconds. A clip plays from `at` at `speed`;
    an SDR photo wider than the frame pans from top to bottom; a portrait picture is scaled to the full
    frame height and fades in and out (fades: (in, out)), to stand beside the face (see burn())."""
    if is_image(pic):
        args = ["-loop", "1", "-framerate", "30", "-t", str(n), "-i", pic]
    else:
        args = ["-ss", str(at), "-t", str(n / speed), "-i", pic]
    if portrait(pic):
        pre = "" if is_image(pic) else "setpts=PTS/%s," % speed
        pre += "scale=-2:%d:flags=lanczos," % H + (SDR_TO_HLG if is_image(pic) else "") + "format=yuva444p10le,"
        if fades[0]:
            pre += "fade=t=in:st=0:d=%s:alpha=1," % FADE
        if fades[1]:
            pre += "fade=t=out:st=%s:d=%s:alpha=1," % (n - FADE, FADE)
        return args, "[%d:v]%sfps=30,setsar=1,setpts=PTS-STARTPTS+%s/TB[b%d];" % (k, pre, t0, k)
    if is_image(pic):
        pre = "scale=%d:-2,crop=%d:%d:0:'(ih-%d)*t/%s'," % (W, W, H, H, n) + SDR_TO_HLG
    else:
        pre = "setpts=PTS/%s,scale=%d:%d," % (speed, W, H)
    return args, "[%d:v]%sfps=30,setsar=1,format=yuv444p10le,setpts=PTS-STARTPTS+%s/TB[b%d];" % (k, pre, t0, k)


def overlay(prev, k, t0, n, out, x=0):
    return "[%s][b%d]overlay=x=%d:y=0:format=yuv444p10:eof_action=pass:repeatlast=0:enable='between(t,%s,%s)'[%s];" % (
        prev, k, x, t0, t0 + n, out)


def text_file(folder, name, text):
    path = "%s/cap_%s.txt" % (folder, name)
    with open(path, "w", encoding="utf-8") as f:
        f.write(text)
    return path.replace(":", "\\:")


def caption(folder, name, t0, n, title, sub, where="bottom", white="0xBFBFBF", tr=None):
    """Band, title and subtitle between t0 and t0+n, on the absolute time of the stream. where="top" puts
    the band at the top of the frame, for a picture whose subject sits low (an arrow pointing there).
    tr: {text: translation}; a title alone gets its translation as the second line, a title with a
    subtitle switches to the translated pair half way."""
    tr = tr or {}
    t_tr, s_tr = tr.get(title, ""), tr.get(sub, "") if sub else ""
    if not sub and t_tr:
        pairs, spans = [(title, t_tr)], [(t0, t0 + n)]
    elif t_tr or s_tr:
        m = t0 + n / 2
        pairs, spans = [(title, sub), (t_tr or title, s_tr or sub)], [(t0, m + 0.2), (m - 0.2, t0 + n)]
        if n < 6:
            print("  caption at %.1f s: %.1f s is short for two languages in turn" % (t0, n))
    else:
        pairs, spans = [(title, sub)], [(t0, t0 + n)]
    band, yt, ys = ("0", "30", "120") if where == "top" else ("ih-230", "h-200", "h-110")
    out = "drawbox=x=0:y={band}:w=iw:h=230:color=black@0.6:t=fill:enable='between(t,{a},{b})',".format(
        band=band, a=t0, b=t0 + n)
    for k, ((tt, ss), (a, b)) in enumerate(zip(pairs, spans)):
        r1 = 0.5 if a == t0 else 0.4         # the crossfade between languages is quicker
        r2 = 0.5 if b == t0 + n else 0.4
        alpha = "if(lt(t,{a}),0,if(lt(t,{b}),(t-{a})/{r1},if(lt(t,{c}),1,if(lt(t,{d}),({d}-t)/{r2},0))))".format(
            a=round(a, 3), b=round(a + r1, 3), c=round(b - r2, 3), d=round(b, 3), r1=r1, r2=r2)
        en = "between(t,%s,%s)" % (round(a, 3), round(b, 3))
        out += ("drawtext=fontfile='{fb}':textfile='{tt}':expansion=none:fontsize=60:fontcolor={w}:alpha='{al}':"
                "x=(w-text_w)/2:y={yt}:shadowcolor=black@0.6:shadowx=2:shadowy=2:enable='{en}',").format(
            en=en, fb=vf.ff_font(vf.FONT_BOLD), tt=text_file(folder, "%st%d" % (name, k), tt), w=white, al=alpha, yt=yt)
        if ss:
            out += ("drawtext=fontfile='{fb}':textfile='{ts}':expansion=none:fontsize=46:fontcolor={w}:alpha='{al}':"
                    "x=(w-text_w)/2:y={ys}:shadowcolor=black@0.6:shadowx=2:shadowy=2:enable='{en}',").format(
                en=en, fb=vf.ff_font(vf.FONT_BOLD), ts=text_file(folder, "%ss%d" % (name, k), ss), w=white, al=alpha, ys=ys)
    return out


def translations(spec):
    """{text: translation} from spec "lang" + "onscreen" (the project's subs/onscreen.json) and spec "tr"."""
    out, lang = {}, spec.get("lang")
    if lang and spec.get("onscreen"):
        for k, v in json.load(open(spec["onscreen"], encoding="utf-8")).items():
            if isinstance(v, dict) and v.get(lang):
                out[k] = v[lang]
    out.update(spec.get("tr", {}))
    return out


def plan(clip, broll):
    """(fades, x) for each b-roll item: portrait ones go beside the face; one that starts where another
    portrait one ends replaces it without fading."""
    port = [(s, s + n) for s, n, pic, *_ in broll if portrait(pic)]   # (options dicts ride in *_)
    out = []
    for s, n, pic, *rest in broll:
        if not portrait(pic):
            out.append(((True, True), 0))
            continue
        w, h = size(pic)
        pw = round(w * H / h)
        fades = (not any(abs(e - s) < 0.5 for _, e in port), not any(abs(b - s - n) < 0.5 for b, _ in port))
        side = next((o.get("side") for o in rest if isinstance(o, dict)), None)   # {"side": "left"/"right"}
        out.append((fades, 0 if side == "left" else W - pw if side == "right" else side_x(clip, s, n, pw)))
    return out


def track(pic, at, n, x, y, speed=1.0, step=0.1, t0=0.0):
    """Follow the point (x, y) (px of a 1920x1080 frame) through `pic` from second `at`, for n seconds of
    film played at `speed`: Lucas-Kanade flow on features around the point, median move per frame.
    Returns keyframes [(t0 + film second, x, y), ...] every `step` s, for arrows=[...] in burn()."""
    import cv2
    w, h = 960, 540
    raw = subprocess.run([vf.FFMPEG, "-v", "error", "-ss", str(at), "-t", str(n * speed), "-i", pic, "-vf",
                          "fps=30,scale=%d:%d" % (w, h), "-f", "rawvideo", "-pix_fmt", "gray", "-"],
                         capture_output=True).stdout
    frames = np.frombuffer(raw, np.uint8)[:len(raw) // (w * h) * w * h].reshape(-1, h, w)
    px, py = x / 2, y / 2
    pos = [(px, py)]
    for a, b in zip(frames[:-1], frames[1:]):
        mask = np.zeros_like(a)
        cv2.circle(mask, (int(px), int(py)), 40, 255, -1)
        pts = cv2.goodFeaturesToTrack(a, 40, 0.01, 4, mask=mask)
        if pts is not None:
            nxt, ok, _ = cv2.calcOpticalFlowPyrLK(a, b, pts, None, winSize=(31, 31), maxLevel=3)
            d = (nxt - pts)[ok.ravel() == 1].reshape(-1, 2)
            if len(d):
                px, py = px + float(np.median(d[:, 0])), py + float(np.median(d[:, 1]))
        pos.append((px, py))
    keys = []
    for k in range(int(n / step) + 1):
        i = min(len(pos) - 1, int(round(k * step * speed * 30)))
        keys.append((round(t0 + k * step, 3), round(pos[i][0] * 2, 1), round(pos[i][1] * 2, 1)))
    return keys


ARROW = 180   # px, tip at the bottom left: the arrow comes in from the upper right


def arrow_png(path, side="right"):
    """A yellow arrow with a dark outline on transparency, pointing to its bottom-left corner (coming in
    from the upper right); side="left": mirrored, coming in from the upper left to its bottom-right corner."""
    from PIL import Image, ImageDraw
    s = 4   # drawn large, then scaled down: smooth edges
    im = Image.new("RGBA", (ARROW * s, ARROW * s), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    a = ARROW * s
    head = [(0, a), (0.18 * a, 0.52 * a), (0.48 * a, 0.82 * a)]          # tip at (0, a)
    shaft = [(0.24 * a, 0.70 * a), (a * 0.96, 0.02 * a)]
    for width, colour in ((22 * s, (20, 20, 20, 230)), (12 * s, (255, 214, 0, 255))):
        d.line(shaft, fill=colour, width=width)
        d.polygon(head, fill=colour, outline=colour, width=width // 3 if colour[0] == 20 else 0)
    im = im.resize((ARROW, ARROW), Image.LANCZOS)
    (im.transpose(Image.FLIP_LEFT_RIGHT) if side == "left" else im).save(path)
    return path


def lerp_expr(keys, i):
    """ffmpeg expression of coordinate i (1 x, 2 y) of keyframes [(t, x, y), ...], linear between them."""
    e = "%s" % keys[-1][i]
    for (ta, *pa), (tb, *pb) in reversed(list(zip(keys[:-1], keys[1:]))):
        e = "if(lt(t,%s),%s+(%s)*(t-%s)/%s,%s)" % (tb, pa[i - 1], pb[i - 1] - pa[i - 1], ta, max(tb - ta, 1e-3), e)
    return e


def muted(clip, out_wav, mute, floor=0.03, ramp=0.005):
    """The clip's sound with each (start, end) of `mute` (clip seconds) brought down to `floor`, with
    `ramp` s edges: a tongue click or a knock in a pause, without cutting the picture (timing stays)."""
    import soundfile as sf
    subprocess.run([vf.FFMPEG, "-v", "error", "-y", "-i", clip, "-vn", out_wav], check=True)
    x, sr = sf.read(out_wav, dtype="float32")
    t = np.arange(len(x)) / sr
    g = np.ones(len(x), np.float32)
    for a, b in mute:
        d = np.maximum(a - t, t - b)                  # < 0 inside, distance outside
        g = np.minimum(g, np.clip(floor + (1 - floor) * d / ramp, floor, 1))
    sf.write(out_wav, x * (g[:, None] if x.ndim > 1 else g), sr)
    return out_wav


def burn(clip, out, broll=(), captions=(), start=None, length=None, mute=(), arrows=(), tr=None,
         subscribe=(), lang=None, zoom=(), clock=None):
    """Write `out`: `clip` with the b-roll and captions burnt in at its own seconds, sound copied (or with
    the `mute` moments silenced, see muted()). arrows: keyframe lists from track(), an arrow whose tip
    follows them (fading in and out). start/length render only that window (a test); the items keep
    their clip times."""
    folder = out.replace("\\", "/").rsplit("/", 1)[0]
    cut = ["-ss", str(start), "-t", str(length)] if start is not None else []
    inputs, graph, prev = [*cut, "-i", clip], ["[0:v]format=yuv444p10le,setpts=PTS-STARTPTS+%s/TB[v0];" % (start or 0)], "v0"
    i = 0
    if zoom:
        graph.append(zoom_filter(clip, zoom, prev, "vz"))
        prev = "vz"
    for (s, n, pic, at, *rest), (fades, x) in zip(broll, plan(clip, broll)):
        if start is not None and not (start - n < s < start + length):
            continue
        opt = rest.pop() if rest and isinstance(rest[-1], dict) else {}
        i += 1   # input number: only the pictures inside the window are inputs
        args, f = pic_input(i, s, n, pic, at, *rest, fades=fades)
        inputs += args
        if "opacity" in opt:   # {"opacity": 0.8}: the picture lets the frame show through (alpha * opacity)
            f = f[:-len("[b%d];" % i)] + ",format=yuva444p10le,lut=a='val*%s'[b%d];" % (opt["opacity"], i)
        graph.append(f)
        if "pip" in opt:
            graph.append(pip_filter(clip, i, s, n, opt))
            graph.append(overlay(prev, i, s, n, "v%d" % i, x).replace("[b%d]" % i, "[c%d]" % i, 1))
        else:
            graph.append(overlay(prev, i, s, n, "v%d" % i, x))
        prev = "v%d" % i
    for k, arrow in enumerate(arrows):
        # a keyframe list from track(), or {"keys": [...], "side": "left"} for an arrow from the upper left
        keys, side = (arrow["keys"], arrow.get("side", "right")) if isinstance(arrow, dict) else (arrow, "right")
        a, b = keys[0][0], keys[-1][0]
        if start is not None and not (start < b and a < start + length):
            continue
        i += 1
        inputs += ["-loop", "1", "-framerate", "30", "-t", str(b - a), "-i", arrow_png("%s_arrow%d.png" % (out, k), side)]
        graph.append("[%d:v]format=yuva444p10le,fade=t=in:st=0:d=0.3:alpha=1,fade=t=out:st=%s:d=0.3:alpha=1,"
                     "setpts=PTS-STARTPTS+%s/TB[b%d];" % (i, max(0, b - a - 0.3), a, i))
        graph.append("[%s][b%d]overlay=x='%s-%d':y='%s-%d':format=yuv444p10:eof_action=pass:repeatlast=0:"
                     "enable='between(t,%s,%s)'[v%d];" % (prev, i, lerp_expr(keys, 1), ARROW if side == "left" else 0,
                                                           lerp_expr(keys, 2), ARROW, a, b, i))
        prev = "v%d" % i
    for at in subscribe:
        import subscribe as sb
        s, bell = sb.timing(at)
        if start is not None and not (start - sb.length(bell) < s < start + length):
            continue
        i += 1
        inputs += ["-i", sb.banner(folder, lang, bell=bell)]
        graph.append(sb.graph(i, s, prev, "v%d" % i, bell))
        prev = "v%d" % i
    clk = ""
    if clock:   # the time of day in a top corner (clock_overlay.py), under the captions, over the pictures
        import clock_overlay as co
        side = clock.get("side", "auto")
        if side == "auto":
            if clock.get("ranges"):
                rs = clock["ranges"]
            elif start is not None:
                rs = [[start, start + length]]
            else:
                dur = float(subprocess.run([vf.FFPROBE, "-v", "error", "-show_entries", "format=duration", "-of",
                                            "csv=p=0", clip], capture_output=True, text=True).stdout.strip() or 8)
                rs = [[0.0, dur]]
            box = face_box(clip, rs[0][0], rs[-1][1] - rs[0][0], samples=7)
            side = "left" if box and box[0] > W - box[1] else "right"
        panels, full = [], []
        for (s, n, pic, *rest), (fades, x) in zip(broll, plan(clip, broll)):
            if portrait(pic):
                w_, h_ = size(pic)
                panels.append((s, s + n, x, round(w_ * H / h_)))
            elif not (rest and isinstance(rest[-1], dict) and "pip" in rest[-1]):
                full.append((s, s + n))      # a full-frame picture (map, road): no clock over it
        rs = clock.get("ranges") or [[0.0, 1e6]]
        for a, b in full:
            rs = [r for x, y in rs for r in ([x, min(y, a)], [max(x, b), y]) if r[1] - r[0] > 0.05]
        clk = co.chain(side, co.epoch_local(clock["start"]), vf.ff_font(vf.FONT_BOLD), panels, rs)
    tail = "[%s]" % prev + clk + "".join(caption(folder, "b%d" % k, *c, tr=tr) for k, c in enumerate(captions))
    graph.append(tail + "setpts=PTS-STARTPTS,format=yuv420p10le[out]")
    script = out + "_filter.txt"
    with open(script, "w", encoding="utf-8") as f:
        f.write("\n".join(graph))
    audio = ["-map", "0:a:0", "-c:a", "copy"]
    if mute:
        inputs += [*cut, "-i", muted(clip, out + "_audio.wav", mute)]
        audio = ["-map", "%d:a:0" % (i + 1), "-c:a", "aac", "-b:a", "256k"]
    subprocess.run([vf.FFMPEG, "-v", "error", "-stats", "-y", "-init_hw_device", "vulkan", *inputs,
                    "-filter_complex_script", script, "-map", "[out]", *audio,
                    *vf.hevc_args(), *HLG_TAGS, out], check=True)


if __name__ == "__main__":
    spec = json.load(open(sys.argv[3], encoding="utf-8"))
    burn(sys.argv[1], sys.argv[2], spec.get("broll", []), spec.get("captions", []), mute=spec.get("mute", []),
         arrows=spec.get("arrows", []), tr=translations(spec), subscribe=spec.get("subscribe", []),
         lang=spec.get("lang"), zoom=spec.get("zoom", []), clock=spec.get("clock"))
