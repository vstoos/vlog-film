---
name: vlog-film
description: Edit the user's own amateur footage (vlogs, reviews, trips; built on car videos: phone HLG talking-head clips recorded while driving, dash-cam road footage, photos, OBD/Torque screen recordings) into a finished HDR (HLG 10-bit) YouTube film with a teaser, jump cuts on speech, road inserts under music, captions, route map, licence-plate blurring, levelled voice, chapters, thumbnail, subtitles in several languages, dubbed audio tracks in the user's cloned voice, vertical Shorts, and the upload to the YouTube channel (video, thumbnail, subtitles, translated titles; "завантаж на ютуб", "upload the subtitles"). Use this whenever the user wants to edit, cut, assemble or finish a video from footage they shot ("змонтуй відео з поїздки", "make a YouTube video from this folder", "add this clip/photo to the film", "fix the cut at 12:22", "the fragment at 9:15 is too quiet"), for review rounds on a film built this way, and for its YouTube description, chapters, thumbnail, subtitles and dubbing ("озвуч англійською моїм голосом", "dub this into Polish", "there is a pop at 4:25 in the dub"), even when the user does not say "skill" or "montage".
---

# Vlog film

Turn a folder of the user's footage into a finished YouTube film, then iterate on it with the
user's notes until they are happy. The pipeline was built on "Yaris farewell" (24 min, Ukrainian
speech, iPhone + Sony dash-cam); `references/example_yaris.py` is that film's complete project
file, the best guide to what a finished edit looks like.
Car and trip films are where it was built, not a limit: for other amateur footage (a home vlog, an
event, a hobby) keep the method (transcripts, cuts on speech, inserts, captions, review rounds) and
swap what does not apply (dash-cam road inserts become any b-roll, no route map, no plate blur).

## Before you start

- **Setup.** `<skill>/config.json` holds the machine's paths (ffmpeg, melt, Python with WhisperX,
  plate model, music folder, encoder, speech language). If it is missing, or a script fails for a
  missing tool, run `python <skill>/setup/setup.py` (check only) and show the user what is missing;
  with their OK run `python <skill>/setup/setup.py --install`. Run every script below with the
  Python from config.json (`"python"`), because that is where WhisperX and torch are installed.
- **The machine.** Built on an RTX 3090, also runs on an RTX 3060 Laptop; weaker or non-NVIDIA
  hardware works with slower machine jobs (README, "Weaker hardware"). On a new machine check what is
  there (`nvidia-smi`, `ffmpeg -encoders`, Vulkan in `ffmpeg -init_hw_device vulkan`, RAM, CPU cores)
  and adapt instead of stopping: no CUDA -> WhisperX on "cpu" with compute_type "int8" (model
  "medium" if large-v3 is too slow), small VRAM -> "int8_float16" and a smaller batch_size; no NVENC
  -> "hevc_encoder": "libx265" in config.json (hevc_amf / hevc_qsv need a branch in
  vfconfig.hevc_args()). Dubbing in the user's voice (Higgs, 9.3 GB of weights, tested on 24 GB) does not fit a
  6-8 GB card: say so, offer subtitles and YouTube auto-dubbing instead. Tell the user what will be slow and roughly how slow before a long job.
- **The user.** If `<skill>/user.md` exists, read it: it says who the user is, which language to
  answer in, and their standing preferences. Without it: answer in the user's language, keep
  replies short, name film times as mm:ss for anything they should look at.
- In the commands below `$K` is `<skill>/scripts` and `python` is the configured Python.

## Project layout

Footage stays where the user put it; the final mp4, the YouTube description, thumbnail and
subtitles go there too, because that is where the user looks. Working files go in a project folder
(for example `C:/Data/<name>-video/`):

```
<name>-video/
  project.py        paths, EDL, HOOK, music, framing, make_stills()   (copy references/project_template.py)
  transcripts/      <clip>.json from transcribe_all.py
  film/             rendered inserts, <clip>_blur.mov, <name>.mlt, <name>.mp4
  film_check/       contact sheets, test wavs, check frames (scratch)
  edit_notes.md     the user's review notes and what was done about each
  subs/, thumbnail/, route/
```

## Workflow

### 1. Inventory

1. `python $K/scan_meta.py <footage> film_check/meta.json`: time, duration, GPS of every file.
   Sorted by time this is the story order.
2. Look before deciding: `python $K/contact_sheet.py <out.png> 6 <clips...>` for clips, a tiled sheet
   for photos; view the images yourself. Note portrait clips (rotation -90/90), clips that show
   licence plates, the dash-cam files, screen recordings. Tesla dash-cam / Sentry events from the
   trip dates: references/teslacam.md (finding the incident, colour via `teslacam_grade.py`).
3. `python $K/transcribe_all.py <footage> transcripts`: word-timed WhisperX transcript of every
   talking clip (resumable, language from config). Read them all; they are the story's raw material.
4. Footage scattered over several folders or drives, or a shot from another trip ("the Ionity in
   Brno from 2024", "where did I say the diesel cost 900 PLN"): if config.json has `"media_search"`,
   search the archive by a text query; see references/media_search.md. About 3 min per query: batch them.

### 2. Story and EDL

Propose the structure to the user in a few lines before building: the teaser, the parts, which
photos, maps or stills illustrate which talk. Typical shape:

**What the channel's numbers say (YouTube Analytics, 2026-11-11).** Focused 6-14 min videos that answer
one owner's question (12 V error, which used Model 3, LFP on the motorway) keep 44-49 % of the video and
58-68 % of viewers at 1:00; the long trip films (24-45 min) keep 16-23 % and lose 40-57 % in the first
minute, which is where they lose most against similar videos. Search brings people with a question
("tesla model 3 lfp", "michelin pilot alpin 5"), so the films are not short of interest; they hide the
answer. The user films unscripted and will not shoot for viewers, so these are editing rules:

- **Name the question in the first 10 s**: the teaser opens with the challenge or question the film
  answers (with its number: "1650 km in one calendar day"), then 2-4 phrases of how it goes, and ends on
  the open question or a promise ("the numbers at the end"). Mood shots and greetings come after.
- **From the teaser straight to the point**: the title card is 5-7 s at most, and the first talk after it
  starts with the trip, not "привіт, довго не бачилися": keep one greeting phrase at most, drop the
  channel and name introduction (analytics review, 2026-11-12).
- **Order by the question, not the clock**: what answers the question stays, talk that only fills the
  drive goes, even when it was said in that order on the day.
- **Aim for 10-15 min** for a new film (the user's own wish too); a long trip can become 2-3 films, one
  question each, rather than one 25-45 min film. Road inserts 3-5 s between talk, longer only where the
  road is the story.
- **Title and chapters in the viewer's search words** with the number ("Tesla Model 3 LFP: real winter
  range"), not the trip's name.
- After publishing, `yt_stats.py` (references/youtube.md, "After publishing") shows whether it worked.
- **Retention review before the big build**: dump the planned film as text (each EDL item with its approximate
  film time and the spoken words of every range from the transcripts) and have a second reader judge it
  against these rules (Diesel 2026-11-16: hook, greetings, repeats, tangents, the open loop, the ending).
  Log the proposals in edit_notes.md and let the user pick; a full and a tight cut side by side (below)
  lets them compare.

- **Teaser (HOOK)**: 4-6 short, strong phrases from across the trip, each a complete thought; the first
  one names the challenge or question (see above).
- **Title card** on road footage, then talk blocks separated by 4-10 s road inserts under music.
- Inserts where the talk refers to something: the receipt when fuel is mentioned, the inspection
  stand when the inspection is, a route map at the start of each leg.
- **Every trip film gets an animated route map per day (or per leg), plan first, then the report**
  (user, Diesel 2026-11-15, a standing rule): phase 1 the plan before departure (Google time and km; for an
  EV the plan = Google time + the planner's charging time with a buffer, charger pins); phase 2 the real
  drive, leg by leg, with a pin at every stop (times, length, why we stopped, which charger was there, even
  when the car did not need it) and a legs table growing row by row, ending on the day's total next to the
  plan. Numbers from trip_stats.md; ask the user for a plan that was not saved. Template:
  `references/example_make_route_days.py`; show it over the voice in two halves (below).
- **Every trip film also gets an animated card per leg** (user, Return 2025, 2026-11-21: "Так має бути
  завжди. Мені супер подобається, як це виглядає"): the leg drawn on the satellite map while the km and the
  average speed count up, plus time, Wh/km and battery % from -> to, a short note on what slowed the leg,
  about 8 s, Ukrainian then Polish. Place each card at the end of its leg, before the charger or arrival
  talk. Average speed = km / driving time (drive start -> end from the logger), stops not counted.
  Template: `references/example_leg_cards.py` (uses the route engine of the Novigrad film,
  C:/Data/novigrad-video/route/make_route.py, for the backdrop, fonts and colours).
- **Clock in the corner for time-critical trips** (user, 21.11.2026: a one-day 1500-km challenge, a train
  to catch, a race against the diesel): a small clock shows the real time of day of every talking clip
  and stop, from the file's creation time (scan_meta.py; iPhone files carry local time), so the viewer
  feels the real scale of the day: start at the first charger, then the time at each stop to the end.
  Small, in a top corner on the free side of the face, out of the caption band; it may tick through a
  road insert from its own clock time. Not for ordinary films. How: burn_in spec
  `"clock": {"start": "<the clip's creation time from meta.json, ISO with offset>", "ranges": [[a, b], ...]}`
  (scripts/clock_overlay.py; check frame: `python $K/clock_overlay.py <clip> <iso> <second> <out.png>`). It sits
  in the top corner on the free side of the face, steps past a ScanMyTesla/screenshot panel standing there, and
  hides under full-frame b-roll (maps). Give only the clip's ranges of the main film: a teaser range or a call
  recorded hours later and shown out of order (a subscribe line) must not show a wrong time. Return 2025:
  tools/burn_specs.py builds the ranges from the EDL (CLOCK) minus the HOOK ranges.
- **ScanMyTesla on charging stops** (user, 21.11.2026: "бомба-петарда! компактно і інформативно"): not the
  phone recording itself but our own panel drawn from its values, sped up over the stop's talk from plug-in to
  unplug, 80 % opaque beside the face. Two columns, uk + pl labels; the column at the frame edge full height
  (power, ≈ % = (energy − buffer)/(full − buffer), energy, full · buffer (5 % floored to tenths), battery inlet,
  cells min–max, voltage · current, coolant flow, max power), the inner one only the top (ScanMyTesla, stators,
  imbalance, "Підігрів батареї F + R кВт" with red frames while the stators heat at standstill). Hide what is zero
  while parked. Where the OBD adapter dropped (readings frozen >= 20 s): grey held values, "сигнал відсутній", no %.
  Template: C:/Data/return2025-video/tools/smt_ocr.py (digit templates, no OCR library), smt_read.py, smt_panel.py
  (ffv1 with alpha, left/right layouts), smt_cut.py (which clips, how fast). Recordings are named by their END time.
- **Detours on the map** (user, 21.11.2026): when the talk explains a detour or a route choice, show the
  usual route and the one driven side by side on the map, with the km of each and the difference.
  Example: C:/Data/return2025-video/route/detour_map.py (OSRM between public places, a local Sentinel-2
  backdrop at zoom 11, the usual route grey, the driven one amber, km and "+N км" on the right, uk then pl,
  18 s, HLG; burnt as full-frame b-roll over the talk about the detour).
- **Trip numbers** (charge captions, battery % on route legs, summary card): collect and check them
  first, in the project's trip_stats.md, as `references/trip_stats.md` describes.
- **Creative touches** (user, 17.11.2026: "давай креативні речі в навичку"), all in the burn_in spec of
  the talking clip, so they stay in sync with every cut:
  - *Punch-in on stressed words*: `"zoom": [[start, end], ...]` enlarges the picture 1.15x around the
    speaker's face, eased in and out in 0.35 s (`[s, e, 1.25, 0]`: a hard cut zoom). Use it on the
    punchline of a thought, a surprising number or a verdict ("на 40 хвилин довше", "ніж в стані
    сп'яніння", "а не автомобіля"), 0.8-5 s from the first stressed word to the end of the phrase; about
    one per minute of talk, never twice in a row, never under a b-roll or map (it zooms the face only;
    captions stay put). Diesel-cro short: 9 punch-ins in 12:45.
  - *Picture-in-picture*: a landscape b-roll with `{"pip": [x, y, w] or "auto"}` starts full frame and
    shrinks into a box beside the speaker (white edge), then grows back. For a moment where both matter
    at once: his reaction and what he talks about, or a call to action over the road (below).
  - Ideas still to try when a film calls for them: a word-timed key-phrase caption (one or two words,
    large) on a punch-in; a short whoosh under a PiP move; a split screen Mercedes vs Tesla for the same
    number. Ask the user before a new effect becomes a rule.
- **Subscribe call** (user, 17.11.2026, long films only): never ask the user to record or add a
  scripted "subscribe" line. Two tools instead:
  1. *His own call*, where the footage has one: search the transcripts for "підпис" / "subskryb" /
     "дзвіночок" (examples: "Більшість глядачів ... не підписані на мій канал, тому, будь ласка,
     підпишіться" diesel-cro IMG_7967 186 s; "Хто хоче не прогавити, підпишіться, натисніть дзвіночок"
     mercedes IMG_8005 88.7 s). Keep that line in the talk, and burn a road insert (an HLG road piece
     rendered by filmkit, e.g. `film/road03_*.mov`; a raw SDR dash-cam file looks flat) or a stats card
     over it as landscape b-roll, with `"subscribe": [[s_word, bell_word]]` in the burn_in spec: the
     cursor clicks the button on the word "підпишіться" and the bell on "дзвіночок" (one second alone:
     the bell follows 1.1 s later). Prefer a call that gives a reason ("most viewers are not subscribed")
     over a list ("підписуйтесь, ставте лайки"). Let the road *shrink into a box beside him* rather than
     cover him (user, 17.11.2026): the b-roll item gets `{"pip": "auto", "shrink": 1.5, "grow": 0.35}`, so
     the call opens on the road full frame (no flash of the face at the cut), the road shrinks into an
     800-px box at the top on the free side of his face, the banner plays beside him, and the box grows
     back to full frame right at the end of the range, cutting into the next road insert. Start the b-roll
     0.5 s before the range and give the road piece 1-2 s to spare (a piece that ends early shows the face).
  2. *No spoken call*: the banner alone on one road insert or stats card, `{"subscribe": 1.0}` at the
     end of the EDL item, in the second half of the film after a strong moment, not in the first minute (this is the later call; the early one is the quiet banner at about 0:45).
  Two calls per film (user 28.11): a quiet banner alone at about 0:45 (no road insert, no voice), and later the usual one over a road insert or the user's own spoken invite. The banner: red pill "ПІДПИСАТИСЯ / Subskrybuj" (SECOND_LANG) slides in at the
  lower right above the caption band, a cursor clicks it, it turns grey "ВИ ПІДПИСАНІ / Subskrybujesz",
  the bell rings; about 4.6 s; colours at HLG graphics white. The banner is always bilingual (user,
  21.11.2026: in Return 2025 v3 the Polish line was there but at 30 pt the user missed it; since then it is
  40 pt white under the 46-pt Ukrainian word): burn_in gets the language from the spec's "lang" (burn_specs
  adds "lang": "pl"); a banner cached in film/subscribe_<langs>_<bell>.mov is reused, so delete it after
  changing subscribe.py, and check the frame. Check a frame: the banner must not cover
  a caption or the face. Shorts keep their one call to action (the outro), no banner.
- **On-screen texts in Ukrainian and Polish** (user, 17.11.2026, a standing rule for long films: the
  audience is Ukrainian and Polish, English viewers are few, so no English on screen). Set
  `SECOND_LANG = "pl"` in project.py and put the translations in `<project>/subs/onscreen.json`
  (`{"<text>": {"pl": ...}}`, the same file onscreen_subs.py reads; or `CAPTION_TR` in project.py).
  filmkit then shows every card, title, end card and caption in both: a title alone gets the Polish as
  its second, smaller line; a title with a subtitle shows the Ukrainian pair first and the Polish pair
  after it, crossfading half way, so give such an insert 6 s or more (filmkit warns below `ALT_MIN`).
  burn_in.py does the same with spec `"lang": "pl", "onscreen": "<project>/subs/onscreen.json"`.
  filmkit prints every on-screen text that has no translation. Place and stop names go in their local
  Latin spelling in both languages (Gdańsk, Katowice Airport, Starogard), on maps too; route-map pins
  take the Polish comment as `sub2` (`references/example_make_route.py`). The `.pl.srt` then gets no
  on-screen cues (they are on screen already); other subtitle languages still do.
- **Pictures over the voice** (b-roll, phone screenshots, captions while the speaker goes on talking):
  burn them into the talking clip with `burn_in.py`, before filmkit (it shows a talking clip only while
  it talks). A portrait picture (screenshot, vertical clip, portrait photo) stands at full frame height
  flush against the frame edge on the free side of the speaker's face (found by face detection; never set in
  from the edge, it would creep onto the face), so the face stays in view; the
  phone's clock and buttons fill the top and bottom anyway. A landscape picture covers the frame.
- **Talk without the face on screen** (the camera shows the road, the charger, the car, not the speaker):
  cut the sound and the picture apart. Jump cuts on the speech go in the audio only; the picture is a
  separate pick of the moments that show something: the charger screen with kW and %, plugging in the
  connector, the price, the view ahead. Leave out what says nothing: getting in or out of the car, the
  camera pointing at the floor or the seat, walking to the charger, fumbling with the phone. A
  jump-cut picture of a face-less shot looks like a glitch; a picture chosen for meaning does not.
  How, today (filmkit has no item for it): pick the kept speech ranges from the transcript (the same
  GAP_CUT/PAD rules), concatenate their audio with ffmpeg; choose picture pieces from a contact sheet of
  the clip (and other clips of the same place) adding up to the same length, concatenate them; mux both
  into `film/<clip>_split.mov`, point CLIP_SRC at it and put it in the EDL as one `"keep"` talk range.
  Check the result by ear and eye: no word cut at a joint, and the picture matches what is said
  ("37 kW" on screen when the voice says 37 kW, as near as the footage allows).
- **Route maps over the voice, in two halves** (Diesel 2026-11-16): a map block under music shows every
  stop before the story reaches it and costs ~20 s of silence. Cut the rendered map in two HLG pieces
  (ffmpeg `-ss/-t`, `tpad=stop_mode=clone` to hold the last frame, the SDR->HLG chain of filmkit's
  render_anim) and burn them as b-roll over talk that says the same: the plan panel (Google time, Tesla
  charge pins) where the speaker talks about planning, the drawn route with stops, leg table and total
  where he sums the day up. Mark those talk ranges `"keep"` so jump cuts do not skip map frames, and give
  the finished table 4-5 s on screen.
- **Hook pictures and open loops**: burn the film's question as a caption over the first shot, so it is
  on screen from frame 1; when the talk opens with the reason for the trip (an accident, a breakdown),
  put 2-3 s of the evidence over the words (damage photos: crop off bystanders, blur the plate). Plant
  the payoff early as a caption where the speaker touches on it ("Через рік - той самий шлях Теслою за
  одну добу. Скільки годин? В кінці") and keep the number for the end card.
- **Two cuts to compare** (a full one and a tight one): one `v3_common.py` holding the EDL with a
  `SHORT` switch, and `project_long.py` / `project_short.py` that set SHORT and FILM_NAME and `exec()` it.
  Give each its own OUT (`film_long/`, `film_short/`: inserts are named by position and would overwrite
  each other) and point CLIP_SRC of every rotated clip at the shared `film/` copies, or filmkit renders
  the `_land` copies again.
- Road inserts should show what the story needs at that point (the slip road into the petrol
  station before "we stopped", the airport car park before the scene at the airport), not just any
  motorway: look at a contact sheet of the road clip around the right moment.
- **End card**: 20 s on road footage, text at the top, the middle free for YouTube end-screen tiles;
  a referral link here if the user has one.

Write `project.py` from `references/project_template.py`; the EDL item kinds, captions, music keys
and per-clip options are documented there. Talk ranges come from the transcript times.

### 3. Build and render

```
python $K/blur_plates.py <footage> <project>/film [--faces] IMG_0089 ...   # plates; --faces: people too
python $K/kid_faces.py <project>/project.py > film_check/kid/faces.txt   # a child behind the driver?
python $K/kid_sticker.py kid.json                                  # animated smiley -> film/<clip>_kid.mov
python $K/burn_in.py film/IMG_0089_kid.mov film/IMG_0089_over.mov spec.json   # pictures over speech, if any
python $K/filmkit.py <project>/project.py                        # renders inserts, writes film/<name>.mlt
python $K/render_final.py <project>/film <name> <footage>/<Name>_HLG.mp4   # long: run in background
```

Renders and encodes run on NVENC and do not need the card to themselves: start them next to WhisperX or
dubbing (references/lessons.md, "An encode does not take a card"). Before a heavy GPU job (render, WhisperX, dubbing) run `nvidia-smi`: card numbers change between
sessions and differ between tools, and other jobs may hold a card (references/lessons.md, "GPUs and
hardware encoders"). `filmkit.py --no-media` only rewrites the .mlt (seconds). The render prints loudness, duration,
codec/HDR tags and a green-frame count: expect about -14 LUFS, Main 10, arib-std-b67, bt2020, 0 green.

### 4. Verify before telling the user it is done

Listen with WhisperX instead of trusting the EDL: for every new or changed cut, cut the same seconds
out of the *finished* mp4 and transcribe them (`python $K/transcribe_window.py <wav> <offset>`).
First-pass transcripts are often wrong about where a phrase ends, especially with numbers, so cuts
made from them chop the end off ("не 144, а 147" lost "а 147"). Also measure loudness of
neighbouring sections (`ffmpeg -ss A -t N -i film.mp4 -af ebur128 -f null -`) and look at a frame of
every new insert. The other traps and their fixes: references/lessons.md.

**Whole-film listen before the user's first review** (user, 21.11.2026, Return 2025: "Дуже файно сесія
сама це знаходить і виправляє"). After the first build, and after any rebuild that moved many cuts,
WhisperX the whole finished film and compare it with the source transcripts at every joint; fix what you
find and rebuild before sending the film. Look for:
- a word or half a word cut off at a joint, a phrase that stops mid-thought;
- the last words of a talk block covered by the next insert's music (numbers above all: "14 %",
  "14 градусів"); the music must start after the last word (filmkit `MUSIC_LEAD` 0.3 s, not 1.2);
- leftover hesitations ("е-е", "м-м"), false starts, repeats and long thinking pauses inside a range;
- a word missing from the clip transcript, so filmkit cut it as a pause.
Tools: `python $K/check_cuts.py <project.py> [<film.mp4>]` (in/out points inside a word, and with the film
its words 3 s either side of every joint -> film_check/joints.txt, film_words.txt) and
`python $K/check_fades.py <project.py> <film.mp4>` (what is heard where the music enters or leaves ->
film_check/fades.txt). Report what was found and fixed in edit_notes.md, so the user's review starts from
a clean cut.
Also run `python $K/edge_check.py <project.py>` (GPU, a few minutes). check_cuts trusts the long-file
transcript's word times, but WhisperX squeezes numbers: "за 177 [кілометрів]", "о 9:[43]", "з 1% [двісті..]".
In Pula 2023 v3 four such cuts reached the user. edge_check hears every range edge again in a short window,
as cut and with 1.5 s more, and lists the text heard at several edges for each flag. Most flags are false,
again because of bad word times. A real one changes the heard text at +0.3 s (end) / -0.3 s (start). Choose
the new edge by sense and mark it `"exact"`, since the whole-word widening uses the same wrong times.

### 5. Review rounds

The user watches and sends notes with film times. For each note:

1. `python $K/timeline.py film/<name>.mlt 12:22` names the clip and source second.
2. Check the source (transcribe a window, measure loudness, look at frames). Tell the user what is
   actually there, quoting the original words; their memory sometimes differs from the recording.
3. Change the EDL and log it in `edit_notes.md` (film time, clip and seconds, what was said, change).

While the user is still watching, collect notes and do not rebuild: one build at the end saves long
renders. When they say to build, rebuild once, verify every changed spot as in step 4, update chapters.

### 6. Deliverables

references/youtube.md: description with chapters (`timeline.py`), thumbnail (`make_thumb.py`),
subtitles (`make_subs.py` on the finished film, hand-corrected, then translated cue by cue, plus the on-screen texts translated as their own cues with `onscreen_subs.py`), YouTube
auto-dubbing, and the upload itself: `yt_upload.py` puts the video, thumbnail, subtitles and translated
titles on the channel (private, never deletes anything; `--dry-run` first). The user can watch renders on a phone through `python $K/media_server.py --port 8765
<footage> <project>/film` (LAN / VPN only; read-only; also at github.com/vstoos/media-server).

### 7. Dubbed audio tracks

Default since 22.11.2026 (user): every long film and every Short gets our EN and PL dubs (music bed kept at
the original level, as the `_music` tracks, or Content ID holds the track), and every film pl/en thumbnails,
ready before publishing. Without them YouTube's own automatic dubbing publishes an AI "your voice" EN track
("Review your dubbed voice" in Studio > Languages) and nothing in PL. Tell the user which files to add in Studio.
RULE (user 22.11.2026): do not publish without our dubs. Upload private WITHOUT publishAt (or keep a far
date) until the user confirms the EN/PL tracks are added in Studio; only then set the publish date, at least
24 h after the tracks were added: YouTube's review can reject a track (Helm 2 PL twice), and the user
checks Studio > Languages the next day before the video goes out. For Shorts
the Related video should also be set before publishing (preferred, not a hard stop: the pinned comment carries
the film link anyway).

For a language the user wants heard, not read: `references/dubbing.md`. The voice is Higgs TTS 3
(default since 06.11.2026) with the user's saved reference **in that language** (`C:/Data/voices`, pass
`-`); every film description with a Higgs track credits "Boson AI's Higgs Audio". The subtitles go through
`dub.py gen`, `dub_check.py` catches the model's glitches take by take, `dub_regen.py` replaces what
failed, and `dub.py mix` builds the track and prints what to listen to. Fix pronunciation in `say.json`.
Voice-over for silent footage (dash-cam clips) takes the same route in Ukrainian, written as subtitles.
Do not call a dub clean from the checks alone: the user's ear is the last step. When the user adds tracks in Studio, give them `handoff_links.py` output every time: listen and download
links for each track and the video's Studio pages.

### 8. Shorts

A Short is a 9:16 cut of one strong passage (30-60 s), pointing to its long video. Build it as a small
landscape film first, then reframe it:

```
<project>/shorts/s1/project.py   talk ranges only (CLIP_SRC to the film's landscape/_over copies), no card, no end
python $K/filmkit.py <project>/shorts/s1/project.py
python $K/render_final.py <project>/shorts/s1/film s1 <project>/shorts/s1/s1_land.mp4
python $K/make_short.py <project>/shorts/s1/short.json     # -> <footage>/shorts/<name>.mp4, 1080x1920 HLG
```

`make_short.py` crops a 608-px window around the face of each shot (a new shot at a scene change or a
face jump), shows a shot without a face whole over a blurred fill, puts pictures (the screenshot the talk
mentions) over the whole frame, face included (the user: a small box half over the face looks worse; `"box"` as 4th item keeps the old box), and burns word-timed captions; `"music": [file, offset]` lays a quiet bed under the voice (14 LU down, fades in and out). The first run writes
`short.words.json` next to the spec: fix names and numbers there and run again. Look at frames of every
shot before sending it. Plan the batch in the project's shorts_plan.md: which long video each one points to.
Every Short gives the viewer a reason to open the long video: `"outro": "Вся поїздка:\nпосилання над назвою"`
(two lines, `\n` in the JSON: like the hook, a line over ~22 characters runs off the 1080 width)
puts that line at the top for the last seconds (`outro_len`, default 3 s; the Related-video link shows above
the title in the Shorts player), and the dub texts end with the same line in each language. Set Related
video, the first description line and a pinned comment with the film link as well.

Related video (22.11.2026): the API cannot set a Short's Related video, and the user found it empty on
many Shorts. After every Short upload tell the user, in a list, which Short id gets which film as Related
video (Studio > Details > Related video, also in the Studio phone app); a not-yet-public film can be set
only after it goes public, so say on which date.

Choosing and cutting (Helm batch, 2026-11-09):
- Two people in the frame (user 22.11.2026, Lyriq): the 9:16 crop follows whoever is talking; do not hold
  on the user's face while they only listen. Cut a new shot at each speaker turn (word timings, checked
  against mouth movement in the frames; frame overrides per turn in short.json), no switch faster than ~1.5 s. When the talk describes what someone does ("you need not hold the wheel"), crop to
  that action (the driver's hands off the wheel), not to the speaker.
- One complete thought, 30-60 s; ranges from word timings (`transcripts/<clip>.json`, words `w/s/e`),
  not segment ends. A hook (2 short lines, `hook_len: 0` keeps it on) says what the Short is about, so
  the talk can start mid-story. Skip false starts and repeats with several ranges of one clip.
- CLIP_SRC to the film's upright copies *without* burnt-in captions (`_land`): a 608-px crop cuts a
  landscape caption in half. Show a still the talk mentions as a `pictures` entry instead.
- Skip clips filmed on the car screen with the navigation map near home (privacy), even for one line.
- In `short.words.json` fix brand names (WhisperX: "Pizarro" = P Zero) and add units the viewer needs
  ("4 700" -> "4 700 PLN").
- Hook lines up to about 22 characters: longer ones run off the 1080 width.
- A different track per Short (`music`), so a batch does not sound the same; a melodic guitar track goes lower (`"music_lufs": -33`), it competes with the voice.
- A fact the talk leaves out ("the glass has since been replaced") goes in `"notes"`: small white lines under the hook.
- A word missing from the clip transcript is cut as a pause by filmkit ("саме сколи, дрібні"): when the user hears a word gone, transcribe the source window and add the word to `transcripts/<clip>.json`.
- Listen to the end: a range ending on a number can lose it ("4 700" became "4 тисячі"). End the range
  just before the next word, and cut a silent tail with `"until"`.
- Phone copy for the user: tone-map to SDR h264 (libplacebo bt.2390) and keep it under the messenger limit.

What the numbers say (YouTube Studio, LG battery Short S1, 2026-11-12: 1 400 views, 83 % non-subscribers,
but 48 % swiped away, and the curve fell from ~110 % to ~60 % at 0:04-0:08):
- The hook asks, it does not list specs. "Model 3: батарея E5D / LG M48, 74,5 кВтг" lost half the feed;
  write the question the Short answers ("Що стало з батареєю Tesla після 192 000 км?").
- Do not give the answer in the first seconds: S1 said "Деградація невелика... 12 %" at 0:01-0:05 and the
  viewers left right there. Open with the tension or the surprising part (S1: "never 250 kW", "slower than
  Panasonic"), keep the number or the verdict for the second half.
- Pictures over the face in the first 10 s for 2-3 s at most, then back to the face; S1 covered the face
  with the battery-test screenshot 0:05-0:10 while the talk was only numbers.
- Every Short ends with the outro line to the long video (above); S1 had none and brought 1 subscriber.
- Already published or scheduled-for-today Shorts are not rebuilt for these rules (the user, 12.11);
  apply them to the Shorts still in the plan.

## Privacy

Plates: the user does not blur ordinary traffic (Poland; the floating box spoils road shots).
Blur a plate only where the clip shows that driver's possible violation or a near miss, so the film
cannot feed a complaint against a person; road inserts go in as is via CLIP_SRC in the project.
Blur the faces of staff, passers-by and children
(`blur_plates.py --faces`; check the frames, reflections in car paint can fool it). The user's own child in
the back seat of a talking clip gets an animated smiley instead of a blur (user, Helm and Diesel films:
"лице сина закриваємо смайликом, але щоб моє лице не закривало"): `kid_faces.py` lists second faces in
every used range, then look at strips of the frame edges (a turned head or a cap escapes the detector),
put the places in a spec for `kid_sticker.py` (a bit larger than the face, clear of the driver's face box,
moving keys for a peek), point CLIP_SRC at `_kid.mov`, and burn later b-roll and captions into the `_kid`
copy, never into `_land`. Check a frame of every clip. A clip with the family small in the distance that
a sticker cannot cover reliably is left out. Start route maps at a public place, never at the
user's home; do not put other people's faces (children above all) on thumbnails unless asked.

## Reference files

- `references/project_template.py`: annotated project file to copy; EDL syntax.
- `references/example_yaris.py`: the finished Yaris film, all features in use.
- `references/lessons.md`: HDR, audio, cutting and framing traps, with the fixes that worked.
- `references/teslacam.md`: Tesla dash-cam / Sentry clips (HW3): finding the incident in a saved
  event, and the colour correction (`scripts/teslacam_grade.py`).
- `references/media_search.md`: optional text search over the whole footage archive (what is seen
  and what was said), and how to use its hits.
- `references/youtube.md`: description, chapters, thumbnail, subtitles, dubbing, end screen.
- `references/dubbing.md`: own audio tracks in the user's cloned voice, and automatic glitch checks.
- `references/trip_stats.md`: trip numbers (car screen, logger, charger apps, tariff): which source
  wins, the project's trip_stats.md, charge captions with the whole stop time, route legs, summary
  card, conclusion, how to report them.
- `references/example_make_route_days.py`: day maps with the plan phase and a stop-by-stop report (Diesel).
- `references/example_leg_cards.py`: animated card per leg, km and average speed counting up (Return 2025).
- `references/example_make_route.py`: animated route map (Sentinel-2 tiles + OSRM roads) from the
  Yaris film; adapt its constants (bounds, cities, pins, legs) for a new trip.
