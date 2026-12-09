# Backlog

## blur_plates.py fails on iPhone Live Photo clips

- What: `python scripts/blur_plates.py <footage> <film> IMG_0097` (a 2 s Live Photo movie,
  1920x1440, hevc + pcm audio + 3 data streams) ends with hevc_nvenc "Could not open encoder before
  EOF"; the mask written for it is 1.73 s long while the clip is 1.97 s.
- Where: scripts/blur_plates.py, process(): frame size / rotation handling and the final overlay pass.
- How found: testing the published scripts on 2026-10-31; normal clips (IMG_0115, IMG_0096) work.
- How bad: low. Live Photo movies are rarely used as inserts, and photos can be used instead
  (the still HEIC of the same moment).

## render_final.py uses NVENC only, not hevc_qsv / hevc_amf / hevc_videotoolbox

- What: since 2026-11-07 the melt render follows config "hevc_encoder" for hevc_nvenc (tested: Main 10,
  HLG tags, SSIM 0.995 to libx265, about 3x faster); any other value still renders with libx265.
- Where: scripts/render_final.py main().
- How bad: low. Only matters on a machine without an NVIDIA card.

## filmkit.py cannot put b-roll or captions over speech

- What: the talking clip is shown only while it talks, so a picture over the voice has no EDL item.
- Where: scripts/filmkit.py. Workaround, now in the skill: scripts/burn_in.py burns them into the talk clip at
  source seconds before filmkit, which keeps them in sync through every cut (portrait pictures beside the
  face, 2026-11-07). Left: an EDL item kind in filmkit, so no extra file and no second encode of the clip.
- How found: Mercedes GLC review, 2026-11-01.
- How bad: low now. The second encode costs about 9 min on a 45-min clip.

## blur_plates.py floods a long selfie clip with false boxes

- What: CONF 0.15 gave boxes on 61759 of 80270 frames of IMG_8099, some 20% of the frame, on hands, shirt, ground,
  signs; on car interiors (IMG_8097) they are huge. Rotated clips also run detection twice (about 10 fps).
- Where: scripts/blur_plates.py detect() and the check frames, which sample every 243 s and miss all of this.
  Fix that worked: C:/Data/mercedes-video/clean_mask.py, keep boxes of plate size that live over 2 s.
- How found: mask statistics and a sheet of the frames with the largest mask.
- How bad: high. The check frames looked clean while the clip had big blurred patches.

## filmkit.py silently drops a word that sticks out of the range

- What: islands() keeps only words lying wholly inside [a, b]. When WhisperX stretches a word over a cough or merges
  a re-read into it ("електромобільність" 4.69-6.59 over a cough; "автобані" 1972.0-1974.6 swallowing the second
  "вимкнули на автобані"), a cut placed in the right silence drops the whole word with no warning.
- Where: scripts/filmkit.py islands(), line ~320. Workaround used: corrected the word times in the transcript
  (backup transcripts/IMG_8099_whisper.json). Better: clip a word that crosses the range edge to the edge and use
  the envelope, or print a warning naming the dropped word.
- How found: Mercedes build 2 came out 52 s short instead of 22 s; the diff of the .mlt entries showed it.
- How bad: high. The film loses words where the editor deliberately cut, and only an entry diff reveals it.

## filmkit.py clipped the start of a phrase that begins with a 20 ms word (fixed)

- What: islands() took prev_e from words with w[1] <= s + 0.02, which includes the first word itself when WhisperX
  gives it 20 ms ("В"[1252.93-1252.95]). lo_lim then landed after that word and cut "В мо(їй)".
- Where: scripts/filmkit.py islands(). Fixed 2026-11-03: neighbours must start before s / end after e.
- How found: Mercedes build 3, 4:54 heard back as "І те, що цього не було". The fix moved 3 more starts earlier
  in the same film (0:45 "В результаті", 10:27 "В порівнянні", 27:44 "в магнітолі"): they had been clipped too.
- How bad: medium, now fixed. Films built before the fix may have clipped one-letter words at phrase starts.

## filmkit.py trips on negative roll and upside-down clips

- What: zoom_for fails on a negative roll; rotated() treats rotation -180 as portrait.
- Where: scripts/filmkit.py. Workaround: positive roll, PORTRAIT_BAND 0.0 for those clips.
- How found: Mercedes GLC review, 2026-11-01.
- How bad: low.

## Second line of cards is hard to read

- What: FONT_LIGHT on the cards, title and end card is thin and fades on road footage; "чесно про плюси" and the
  referral line are barely readable at phone size.
- Where: scripts/filmkit.py, card and caption text.
- How found: frames of the finished Mercedes film, 2026-11-01. Bold on a darker band read well in overlays.py.
- How bad: medium.
- Status: fixed 2026-11-03 in filmkit.py (bold 50 px, stronger shadow on cards; captions bold on a black@0.6 band).
  Checked on frames of Mercedes build 2 (title, card, end card with referral line): readable. Can be closed.

## filmkit.py has no exact cut point inside a phrase

- What: islands() moves a range end to the next word's start - 0.05 s and a range start to the previous word's
  end + 0.05 s (plus the envelope), and project files complete sentences unless the end is in HARD_ENDS. A cut
  that removes one word from the middle of a phrase therefore does not land where the EDL says.
- Where: scripts/filmkit.py islands(); the sentence completion in the project file (_finish_sentences).
- How found: Mercedes GLC film, 32:42, removing "достали" took 6 listening samples (2026-11-05). Workaround in
  use: a marker word in the transcript plus a HARD_ENDS entry (references/lessons.md, "Cutting speech").
- Better: an EDL flag for an exact edge, e.g. r("44:14.44!", ...), that skips the word snapping and the
  sentence completion for that edge.
- How bad: medium. Every mid-phrase word cut needs transcript surgery today.

## dub_check.py does not flag a word the model dropped when recognition misses it too

- What: "Sarny. Here is why I drive slowly in the forest." (Ukrainian): all 4 Higgs takes dropped the
  one-word sentence "Сарни.", WhisperX heard only the rest, and the takes scored 0.82-0.94 with no
  `missing` flag. Found only by transcribing the finished voice track.
- Where: scripts/dub_check.py, the word match / `missing` logic (a leading short word seems to be skipped).
- How found: TeslaCam compilation, 2026-11-07, C:/Data/teslacam-video (line s13b, takes dub/takes/026_*).
- Workaround: put one-word sentences inside a longer sentence (written in references/dubbing.md).
- How bad: medium. A missing word at a line's start ships unnoticed unless someone listens.

## The finished-track click check lives only in the TeslaCam project

- What: C:/Data/teslacam-video/tc_audio_check.py checks a finished voice track: level after every line
  end, jumps there, and clicks as 8 kHz steps. It caught the radio click (30 of 37 line ends on the old
  load()) where per-take checks did not. dub.py mix has no such step.
- Better: move it into scripts/ (reading the line positions mix already knows) and run it at the end of mix.
- How bad: low-medium.

## blur_plates.py: the mask video can drift off the plates on variable-rate footage

- What: the mask is written as a constant-rate video and laid over the clip by ffmpeg overlay, which
  pairs frames by timestamp. On Tesla dash-cam clips (variable rate, r_frame_rate like 272500000/7546337)
  the mask drifted: a BMW plate at the A1 toll plaza stayed half readable although every check frame
  (drawn from the detection pass) showed the box in place.
- Where: scripts/blur_plates.py, process(): the ffv1 mask + overlay graph.
- How found: TeslaCam compilation, 2026-11-07. Fixed there in C:/Data/teslacam-video/tc_blur.py by
  compositing in Python frame by frame (decode again, blur under the mask, pipe to the encoder).
- How bad: high for any variable-rate source (privacy); iPhone clips looked right so far.
- Note: the check frames come from the detection pass, so they cannot show this; check the output file.
- Also on an iPhone clip (19.11.2026, FSD crash film, IMG_9087: portrait, rotation -90, 30 fps, handheld,
  plates close up): the blur sat beside the plate on several frames, and a sharp Manitoba plate at 6.5-8.5 s
  got no box at all (missed detection). Worked around with hand-blurred stills; not fixed.

## Tesla dash-cam telemetry (SEI) is not in the skill yet

- **What:** Tesla clips from 2025 on carry one protobuf per frame in an H.264 SEI (user data unregistered):
  4 speed m/s, 5 accelerator, 6 steering deg, 7/8 blinkers, 9 brake, 10 autopilot state, 11/12 lat/lon,
  14/15/16 acceleration. On the TeslaCam film it found hard braking minutes before the save that the
  30-second review around each honk missed (6 new candidate scenes).
- **Where:** prototypes in C:/Data/teslacam-video: tc_sei.py (decoder), tc_sei_scan.py (all front clips to
  json), tc_sei_find.py (deceleration over 3.5 m/s2 in 0.5 s, steering jumps; skips 1 s at clip edges,
  where smoothing fakes a speed drop), tc_triage.py, tc_look.py (sheets; -ss must go before -i or
  drawtext's frame count includes the skipped seconds).
- **How bad:** medium. Without it a TeslaCam review sees only the seconds around each save.
- **Cut-ins without braking, and pre-2025 clips (no telemetry):** a vehicle detector over the front camera
  finds them: torchvision fasterrcnn_mobilenet_v3_large_fpn (COCO, 74 MB from download.pytorch.org) at
  4 fps, about 2.5 s per one-minute clip with three workers on the 3090; then a car that is close (box
  bottom below 620 of 960) and moves from outside the lane ahead into it within 3 s
  (tc_veh_scan.py, tc_veh_find.py in C:/Data/teslacam-video). The plate detector as a stand-in finds
  daytime cut-ins but nothing at night (headlight glare hides plates). Drop boxes wider than 700 px:
  the bonnet and glare come out as frame-wide "cars".

## dub.py clean() mutes a quiet last word of a dubbed line

- What: the speech gate in clean() (floor -17 dB under the take's p95, hf -14 dB) treats a softly spoken
  last word as a pause and drops it 45 dB, then load() trims it off as silence. The word is in the take
  and dub_check heard it, so no flag warns. Yaris Polish dub, 1:38: "...w dalekich podróżach" came out
  as "...w dalekich" (take out_full/takes/013_2.wav, 6.0 s; after load() 4.50 s; with clean() off 5.88 s,
  with denoise() off 5.24 s, so denoise() makes it worse but clean() does the cutting).
- Where: scripts/dub.py clean() and load() (load passes nothing about the checked word end).
- Fix idea: pass CHECKS[f]["end"] (the aligned end of the last word) into clean() and keep the gate open
  up to it, e.g. the last 1 s before that end; then compare a whole film's voice.wav word count against
  the chosen takes' "heard" text to catch any other dropped word.
- How found: the user heard it in a 2:30 test mix on 2026-11-07; WhisperX on voice.wav and on the take.
- How bad: high. Words vanish from the dub silently, and only listening finds them.
- Fixed 2026-11-08: clean(word_end=...) holds the gate open from the last speech island to the checked
  end; 013_2 now loads at 5.82 s. All 1557 Higgs takes of the Yaris PL/EN dubs checked (loaded length
  vs checked end): none loses a word.

## Dubs checked before 08.11.2026 may have numbers cut off line ends

- What: dub_check.py compare() read heard counts like 1000 / 1011 / 1600 as clock times, so drop_tail()
  cut the number and following words off as a run-on, with no flag. Fixed in dub_check.py on 08.11.2026.
- Where: dub tracks made earlier: the Yaris film (out_full), the TeslaCam film (C:/Data/teslacam-video), any
  other. Mercedes PL/EN were rechecked and remixed.
- How found: the user heard "ponad..." with no "tysiąc kilometrów" at 7:04 of the Mercedes PL dub.
- Fix for an old dub: references/dubbing.md (drop those checks.json entries, run dub_check.py, remix).
- How bad: medium-high for published dubs; only listening finds it.

## dub.py mix with a time window crashes in since()

- What: `dub.py mix <film> <out> 240 275` fails with IndexError in since() (talk[i - 1], index 352 of 350):
  the talk/insert arrays cover only the window, while place() asks about cues outside it.
- Where: scripts/dub.py mix(), the since()/until() closures (around line 460).
- How found: test mix of 4:00-4:35 of the Mercedes PL dub, 08.11.2026. Workaround: mix the whole film into a
  copy of the out dir (manifest.json, checks.json, say.json).
- How bad: low; a full mix takes about 5 min.

## blur_plates.py takes a car's instrument display for a plate

- What: on IMG_8024 (Mercedes GLC cabin at a rest area) it put a box over the middle of the instrument cluster
  (the trip computer) for whole seconds, and smeared wide strips across panning shots (IMG_8028/8029).
- Where: scripts/blur_plates.py detect() (CONF 0.15, HOLD 12).
- How found: frames of the Mercedes film, 08.11.2026. Workaround: C:/Data/mercedes-video, film/IMG_8024_part.mov,
  the blurred clip only in the seconds where the window shows the outside (overlay with enable=between()).
- How bad: medium: blurs the very thing a car film shows; easy to miss without checking frames.

## render_final.py puts a relative output path inside the film folder

- What: `render_final.py <film> s1 s1_land.mp4` (the form SKILL.md section 8 shows) copies the result to
  `<film>/s1_land.mp4`, not next to project.py, so make_short.py then fails with "could not convert string to
  float: ''" (ffprobe on a missing file).
- Where: scripts/render_final.py (the copy step), SKILL.md section 8 commands.
- How found: Yaris Short S1, 09.11.2026. Workaround: pass an absolute path or move the file.
- How bad: low; also the phone copy must stay under 30 MB to reach Remote Control (3.6 Mb/s h264 for ~55 s).

## dub.py load() cut the end off a line's last word

- What: load() cut every take at the checked end of the last word + 0.15 s, and WhisperX puts that end
  0.3-0.5 s early on some words: "at low speed" (Helm S4 EN 0:36) and "petrol stations" (S5 EN) lost
  their endings, with no flag.
- Where: scripts/dub.py load().
- How found: the user heard both on 10.11.2026; RMS of the takes showed speech 0.35 s past the cut.
- Fixed 10.11.2026: the cut waits for 100 ms under -30 dB of the take's peak, at most 0.45 s more (a longer
  run is the model running on). Older dubs: remix; `C:/Data/helm2-video/tools/tail_gain.py <dub_dir>`
  lists the lines the old cut chopped.
- How bad: medium-high for published dubs; only listening finds it.

## render_final.py green-frame check counts green foliage
- What: "green samples: 69 of 3390" on Helm 2 build 3, but every flagged frame was normal: trees behind the side
  window, a green charger screen. The check (U+V average < 1000 on a 64x36 frame) cannot tell real green from
  melt's garbled frames.
- Where: scripts/render_final.py, the "green frames" block (around line 61).
- How found: Helm 2 build 3, 11.11.2026; frames at 0:40, 1:27, 2:15, 2:35, 3:59, 8:38, 23:31 looked fine.
- How bad: low, but a false alarm costs a frame check each render. Idea: flag only near-flat frames (low
  U/V spread, signalstats UDIF/VDIF or YHIGH-YLOW) or long runs.

## Upload checklist misses ads and dub-track language
- What: after the GLC v12 upload (13.11.2026) the user had to turn ads on by hand in Studio, and in Studio
  uploaded the EN dub onto the Polish track by mistake (fixed it themselves). Both happen in Studio; the
  Data API cannot set monetization or audio tracks, so the skill never mentions them.
- Where: SKILL.md, the YouTube upload section (yt_upload.py usage).
- How found: user report, 13.11.2026.
- How bad: medium: a film without ads loses its first-day revenue; a wrong dub track goes unnoticed.
  Idea: end every upload with a short Studio checklist for the user: Monetization on, each audio track
  dragged onto the right language (file names say .pl / .en), then play 5 s of each track in the player.

## The wait-for-a-free-3090 loop cannot see a hardware video render
- What: `higgs_run.sh` waits for the 3090 before starting Higgs, judging "free" from
  `memory.used < 1500` MiB and `utilization.gpu < 15`. Those two numbers cannot see an
  NVENC encode: hardware encoding runs on the encoder block, not the shaders, so a 4K
  export sits at near-zero compute utilisation and holds only ~1-2 GB. Measured on
  14.11.2026: a 4K hevc_nvenc render showed `utilization.encoder` 100% while
  `utilization.gpu` read 7%. So the loop can declare the card free and start a dub on top
  of a running export.
- Where: `C:\Data\voice-lab\higgs_run.sh`, the `while [ $free -lt 2 ]` loop (same shape in
  the other run_higgs scripts).
- How found: while adding video/speech workload reporting to the slot manager
  (`C:\Data\llm-slot-manager`, branch media-workloads, 14.11.2026). The loop itself is
  otherwise RIGHT -- Higgs does need the card, so waiting for it is correct behaviour, and
  an earlier draft of that work wrongly called the whole loop counterproductive.
- How bad: low-to-medium, and intermittent by nature -- it only bites when a render and a
  dub are queued close together, which is exactly what happens on a finishing day. The
  failure is not loud: the encode slows or the dub's allocation fails, rather than anything
  saying why.
- Idea: add `utilization.encoder` and `utilization.decoder` to the same
  `--query-gpu` call the loop already makes (they cost nothing there) and require both to
  be 0. Do NOT switch to `nvidia-smi dmon` or `encodersessions` for this: they are
  streaming monitors that do not terminate, and they wake the idle 3090 from ~13 W to
  ~113 W. Better still, once the slot manager grows a headroom endpoint (its own BACKLOG
  has the entry), replace the loop with one curl against it.
- Not in scope: nothing about `gpu_memory_utilization` or the KV cache size. The ~20.4 GiB
  the deploy profile reserves is not to be trimmed -- that question was raised and closed
  on 14.11.2026.

## STT scripts do not report how much audio they transcribed
- What: the slot manager (`C:\Data\llm-slot-manager`) wants the minutes of audio WhisperX processed per run, to show
  "N minutes transcribed" and the avoided cost (OpenAI Whisper $0.006/min). It sees only the pid, and a WhisperX command
  line names a folder, not a media file. Proposed shape (the slot manager's): `C:\Data\vlog-film\.stt\<pid>.json`
  `{"pid", "script", "started", "updated", "audio_seconds", "clips", "done"}`, written at the first clip, updated per clip,
  "done": true at the end, NOT deleted on exit (the slot manager prunes). audio_seconds = len(audio) / 16000 after
  whisperx.load_audio. Best as one helper in vfconfig.py called from each site.
- Where: transcribe_all.py:40, transcribe_window.py, make_subs.py:31, make_short.py:133, dub_check.py:144, dub.py
  (each calls whisperx.load_audio).
- How found: request from the Slot manager session, 14.11.2026 ("V.Stus has asked me to request a change").
- How bad: low. The dashboard works without it (shows GPU seconds instead). Do it when no dub/render is running:
  these scripts are in use by the Helm 2 work.

## Build TeslaCam films from the user's own notes (teslacam-viewer)

- What: the user now marks moments in TeslaCam footage with the viewer at C:/Data/teslacam-viewer
  (github.com/vstoos/teslacam-viewer, private). Notes go to C:/Data/teslacam-viewer/notes.json; the
  ones with `"film": true` are meant for the film, and their text is the user's own account of what
  happened. The skill should read them instead of guessing scenes: each note gives the event folder,
  the minute file (`clip`) and second in it (`clip_t`), the car's clock time (`wall`) and the camera
  that showed it (`cam`). Format: README.md of that repo.
- Where: no code yet. The TeslaCam project (C:/Data/teslacam-video, tc_scenes.py) holds scenes as
  (folder, window around the save time); a reader would turn each film note into such a window
  (for example 8 s before to 4 s after) and write the commentary from the note's text.
- How found: the user's request, 14.11.2026: the commentary in draft 2 described some scenes wrongly
  because the scenes were picked by detectors, not by the person who was there.
- How bad: medium. Needed before the next TeslaCam build; the user is reselecting scenes with the viewer now.

## filmkit cannot cut sound and picture of a talk range apart

- What: for talk where the face is not on screen (charging, the road), the user wants jump cuts on the
  speech in the audio only, and the picture picked separately for meaning (charger screen, plugging in),
  without getting into the car and other empty moments (user rule, 15.11.2026, now in SKILL.md).
  filmkit cuts audio and video of a talk range together, so today it is done by hand: concat the speech
  audio, concat chosen picture pieces, mux to film/<clip>_split.mov, put it in as a "keep" range.
- Where: scripts/filmkit.py, the "talk" item. Idea: an option on a talk range, e.g.
  (clip, a, b, {"picture": [(clip, from_s, len_s), ...]}) where filmkit cuts the audio as usual and
  fills the kept length with the listed picture pieces (stretching or trimming the last one).
- How found: user request, 15.11.2026 (Helm 2 review).
- How bad: medium: every film has charging stops filmed this way; by hand it is about 15 min per scene.

## dub_check misses a dropped last word or two, and ranks the full take below the cut one
- What: Helm 2 EN dub 4:22, "I started charging through elo.city": two takes ended at "through" (2 of 10 words
  missing, under the max(2, 30%)=3 threshold, so no "missing" flag, score 0.9); the complete take was heard as
  "EloCity" and compare() counted that as 2 missing + 1 extra, score 0.857. take_rank picked a cut take. Same
  pattern at PL 13:06 ("najtaniej" lost) and EN 1:22 ("kilometres" lost). The user heard it; the checks said clean.
- Where: scripts/dub_check.py compare() and the flag rules (around line 155); scripts/dub.py take_rank().
- Idea: (1) flag "tail" when the last 1-2 wanted words are not in the heard text (Higgs stopping early is the
  common failure, and it is the end of the sentence that matters most); (2) in compare(), also match with spaces
  and dots removed, so "EloCity" = "elo city" = "elo.city"; (3) same for spelling variants (kilometers/kilometres,
  Przemysl/Pshemishl from say.json): compare against both text and say, keep the better.
- How found: user listening to the Helm 2 EN dub, 15.11.2026.
- How bad: medium: lost words in a dub are exactly what the checks exist for, and the user finds them by ear.

## burn_in.py: two runs at once in the same folder swap their captions
- What: caption() writes its text files as <folder>/b0, b1 ... (scripts/burn_in.py:253, name "b%d"), shared by
  every burn_in run whose output is in that folder. Two runs in parallel overwrite each other's text.
- How found: diesel_cro 16.11.2026, IMG_8021 and IMG_8057 burnt in parallel into film/: IMG_8021_over.mov got
  the Brno caption of IMG_8057. Re-running alone fixed it.
- Fix: name the files after the output ("<out stem>_b%d"), as arrow_png already does.
- How bad: low, but silent: the wrong caption is only seen on a check frame.

## transcribe_all.py runs out of GPU memory when the 3090 is shared or on the 6 GB card
- What: transcribe_all.py hardcodes compute_type "float16" and batch_size 16. On 18.11.2026 the 3090 had
  17-23 GB taken by other sessions, so WhisperX died with "CUDA failed with error out of memory" after
  7 clips; on the RTX 3060 Laptop (6 GB, nothing else on it) float16/batch 16 and int8_float16/batch 4
  also failed. int8_float16 + batch_size 1 on the 3060 finished (one more OOM, then a resume pass).
  transcribe_window.py (float16, batch 8) also OOMs on the 3060 on a 28 s window; int8_float16 + batch 1 works.
  The coordinator's rule (gpu_queue.md) sends windows to the 3060, so this matters for every review round.
  The README's "Weaker hardware" advice cannot be applied without editing the script.
- Where: transcribe_all.py:29 (compute_type) and :41 (batch_size); same pattern likely in
  transcribe_window.py and make_subs.py.
- Fix idea: read "whisper_compute_type" and "whisper_batch" from config/env (VF_...), and on an OOM
  free the cache, halve the batch and retry the clip instead of exiting.
- How found: Lyriq project (C:/Data/lyriq-video), 18.11.2026; workaround was a scratch copy of the script.
- How bad: medium. The script is resumable, but each crash costs a model reload and a manual restart.

## VF_GPU means a different card in dub_check.py than in transcribe_all.py
- What: vfconfig.cuda_index() returns VF_GPU as is, but only transcribe_all.py (line 13) and
  encode_slots() set CUDA_DEVICE_ORDER=PCI_BUS_ID. dub_check.py (and other WhisperX users that do not
  set it) run in CUDA's default FASTEST_FIRST order, where 0 = RTX 3090 and 1 = RTX 3060 - the reverse
  of nvidia-smi. So `VF_GPU=1 dub_check.py` (meant: 3090) loads large-v3 on the 6 GB 3060 and dies with
  "CUDA failed with error out of memory" after ~190 takes, while gpu_slot holds the 3090 idle.
- Fix idea: set os.environ.setdefault("CUDA_DEVICE_ORDER", "PCI_BUS_ID") at import of vfconfig.py, so
  every script agrees with nvidia-smi numbering.
- How found: C-HR UA dub (D:/Data/chr-ua-video/dub_pl), 19.11.2026; VF_GPU=0 worked.
- How bad: medium. Silent wrong-card use, OOM crashes, and other sessions' jobs on the 3060 get hit.

## rotation -180 iPhone clip comes out upside down (PORTRAIT_BAND 0.0 workaround)

- What: IMG_9085 (FSD crash film, 19.11.2026), 1920x1080 with display matrix rotation=-180. With the
  documented workaround PORTRAIT_BAND {"clip": 0.0}, render_portrait() made a _land.mov that is upside
  down (screen text and the car on the display upside down). The user saw it on v1 at ~3:55-4:30.
- Where: scripts/filmkit.py rotated() / render_portrait(): a 180 rotation needs no crop or band, only
  hflip,vflip (or nothing, if ffmpeg autorotate already did it - it evidently did not here).
- Workaround used: film/IMG_9085_upright.mov = _land.mov with hflip,vflip, set in CLIP_SRC.
- How bad: medium. Silent, and it reaches the viewer unless someone watches the whole film.
- Update (same day): it is per clip, not a fixed filmkit rule. IMG_9080 (also rotation -180) is stored
  upside down and plain ffmpeg autorotate makes it upright; IMG_9085 is stored upright with a wrong -180
  tag (phone pointed down at the screen). Check one frame of every rotated clip; the Lyriq film used the
  same PORTRAIT_BAND 0.0 workaround and should be checked the same way.

## dub_check misses background noise in Higgs takes (C-HR UA dub, 20.11.2026) (fixed 21.11: "noise" flag in dub_check.py)
What: Higgs sometimes renders a take with background babble, thumps or a "radio station" voice under
clean speech. dub_check.py only compares ASR text, so these takes pass with score 1.0 and no flags; the
user heard five of them (4:27, 5:04, 14:53, 15:16, 15:58 in CHR_dub_uk).
How found: the 10th-percentile frame level (50 ms RMS) of the bad takes was -34..-44 dB against a
median of -49.5 dB for all 1356 takes; every reported spot was such a take.
Fix idea: in dub_check.py add a "noise" flag when that floor is above -45 dB (one-off script used:
C:/Data/chr-ua-video... D:/Data/chr-ua-video/dub_pl/chk/floor_all.py). Severity: medium, every Higgs dub.

## dub.py mix ducks the film's music under the talk: YouTube removes the dub track
- What: `bed()` (scripts/dub.py ~line 385) ducks the whole original track 28 dB under the talk, music included, and
  `insert_gain()` rescales the inserts; the final linear loudnorm moves everything again. YouTube (21.11.2026) removed
  the Helm 2 EN/PL dub tracks: "different copyright content than the original audio track". Under the talk the music
  was about 14 dB quieter than in the film (the music lead/tail overlaps at every insert), in the inserts +1.3 dB.
- Workaround used: C:/Data/helm2-video/tools/rebed.py. It renders the music track alone from the .mlt (melt, V track
  hide="both"), fits it to the film with a 1 s local gain (the film's loudnorm is not linear), and rebuilds
  new = dub/L + film*(g_new - g_old) + M*(1 - g_new). The music then matches the film within 0.6 dB and the inserts within 0.1 dB.
  There is no loudnorm afterwards, so the dubs come out at -16..-19 LUFS.
- Fix: in mix(), take a music stem (from the .mlt or project MUSIC) at full film level under the talk, keep the inserts
  at 0 dB, and skip the final loudness gain (or apply it to the voice only).
- Also affected: every Short dub made by make_short + dub.py mix (L-series, A1-A3) if the Short has music under the talk.
- 21.11 (user): YouTube approved the rebuilt Helm 2 EN dub (music kept at the film level), so the rebed fix is confirmed. The L-series Short dubs are still the old ducked mixes.
- Severity: high. A dub track with this bed is removed after upload.
- 22.11 (Novigrad film): rebed.py measures the music lag but never applies it. The melt music stem ran 240 samples (5 ms) off
  the film, the global music gain came out negative (-0.42) and the local fit nan. It also crashed in proj() when the film length
  is not a multiple of 0.1 s (IndexError, boolean mask 3840 samples short). Fixed in a copy, C:/Data/novigrad-video/tools/rebed.py
  (np.roll by -lag, then refit G; pad the mask): music then matched the film within 0.2 dB under talk and 0.1 dB in inserts.
  The fix in mix() should align the stem the same way. Severity: high for any film where the stem is off by a few ms.

- make_short.py words() runs WhisperX large-v3 float16 on the 3060 Laptop (6 GB) and dies with "CUDA failed with
  error out of memory" (Lyriq Shorts, 21.11.2026, 3 of 3 runs). Workaround used: build <spec>.words.json from the
  clip transcripts through the Short's .mlt (timeline.entries) before running make_short. Fix: fall back to
  int8_float16 / smaller batch on small cards, or build words from transcripts by default. Medium.

## dub.py mix: preview.mp4 fails on an H.264 source (22.11.2026, OBD UA dub)
- Where: scripts/dub.py mix(), the last ffmpeg call (about line 536): `-c:v copy -tag:v hvc1` is hard-coded.
- What: with an H.264 film (a yt-dlp download of an old video, D:/Data/obd-ua-video/src/obd_ru.mkv) ffmpeg stops:
  "Tag hvc1 incompatible with output codec id 27 (avc1)", so mix() raises after dub.wav is already written.
- Impact: low. dub.wav is fine; only the preview mp4 and the final "done" line are missing, and the traceback
  looks like a failed mix. Fix: set the tag only when the source codec is hevc (ffprobe), or drop -tag:v for h264.

## Pinned-comment job hangs forever when the token has expired (found 23.11.2026)

- What: `yt_upload.service()` (scripts/yt_upload.py:170) reacts to `invalid_grant` by opening a browser login and waiting. Inside the unattended Task Scheduler job "YouTube pinned comments" (C:\Data\vlog-film\scripts\yt_comment.py) nobody answers, so the run never ends; every later daily run fails (LastTaskResult 1) while the first one is still alive.
- How we know: run.log ends at 18.11 17:20 "Token refresh failed ... logging in again."; two yt_comment.py processes from 18.11 17:20:01 still alive on 23.11; 7 public videos from 18-22.11 got no channel comment.
- Fix idea: a `--no-login` / non-interactive flag for scheduled jobs that exits with an error (and a line in checklist.md for the user) instead of opening the browser; Task Scheduler "stop task if runs longer than 1 hour".
- How bad: high for the channel: comments silently stop for days whenever the 7-day Testing-mode token expires.

## 2026-11-23 (Lyriq dubs)

- **gpu_slot runs `bash` as WSL bash.** `gpu_slot.py run 3090 "<job>" -- bash script.sh` started WSL's bash
  (C:/Windows/System32/bash.exe comes first on the Windows PATH), so a Git-bash dub script failed at once.
  Workaround: pass Git bash's full path, `GB="$(cygpath -m "$(which bash)")"; gpu_slot.py run ... -- "$GB" script.sh`.
  Fix: document it in references/dubbing.md, or make gpu_slot resolve `bash` to Git bash. Low severity, costs a retry.
- **Zero-shot Higgs voices (no reference, `build_prompt(text)`, a synthetic voice for a second speaker) are
  often flagged noise by dub_check**: Lyriq Vova lines, 1/3 to 1/2 of takes, even with a clean -76 dB
  reference built from the chosen zero-shot sample; 2 regen rounds left 5 (en) / 8 (pl) of 37 sentences
  without a clean take. Tool: D:/Data/lyriq-video/dub/tools/zero_shot.py (needs a __main__ guard: vLLM spawn
  re-imports it). Worth checking whether the flags are real noise or a dub_check threshold tuned on the
  user's own voice. Medium: the second-speaker path is not in dubbing.md yet.

## dub_check.py does not flag a take that drops the sentence's last words (23.11.2026, diesel-cro)
- Where: scripts/dub_check.py (the "missing" flag / score threshold).
- How we know: diesel-cro EN sentence at 9:07 ("...as there's a hundred kilowatt Orlen charger."): takes 086_0 and 086_1
  were heard as ending at "a hundred" / "100 kilowatt" (last two words gone), score 0.83/0.84, flags [] -- passed as clean,
  the mix used one, and the user heard "charger" cut off.
- Fix idea: flag "missing" when the last 1-2 words of the expected text are not in "heard", regardless of the overall score.
- How bad: medium; a cut-off sentence end reaches the user and only their ear catches it.

## dub_check noise window limit too lax (23.11.2026)
- scripts/dub_check.py NOISE_WINDOW = -33 dBFS: Helm L10 PL takes with a 2 s-window floor of -37..-44 dBFS passed as clean, the user heard wind/handling noise and clicks under the voice. A -46 limit (helm2-video/tools/prune_floor.py) caught them; most clean takes sit at -50..-62. Consider lowering NOISE_WINDOW to about -46 (check false positives on old dubs first). Medium: every dub so far may carry such takes.

## Dub bed ducks copyrighted background that is not the film's music (24.11.2026, diesel-cro RNzxHT2SEAM)
- What: after the rebed fix (music at film level) YouTube still removed the EN/PL tracks: "different copyright content
  than the original audio track". The music matched within 1 dB; the remaining difference was the film's own non-voice
  sound under the talk, 28 dB down in the dub (dub.py bed `--bed original`). At the Orlen petrol stations (IMG_8060,
  IMG_8069) that background is tonal like music (HPSS harmonic share ~0.48, chroma peak 4.2-4.7, as the score itself),
  most likely the station radio.
- Workaround: C:/Data/diesel-cro-video/tools/keep_bed.py keeps film - music - demucs vocals at the film level in given
  windows (or the whole film), so only the original voice is ducked. Result: YouTube accepted the EN v2 track (Audio: Published, 24.11), PL v2 processing.
- Fix idea: in mix(), duck only the demucs vocals, keep the rest of the film at its level; or at least flag clips with
  tonal non-voice background (petrol stations, shops, radio in the car) before the mix.
- How bad: high; the track is removed after upload and the film may have to move its date.

## 24.11.2026 - two Helm Shorts uploaded with audio language en-US
L10 DmEiPXuwKSk and L11 g2SMtWmpM0Q had snippet.defaultAudioLanguage "en-US" (metadata uk). YouTube then
labeled the Ukrainian voice "English (original)", auto-dubbed it into ~20 languages from the EN subtitles,
and left no Ukrainian track; our EN track could not be added. Fixed by the coordinator (defaultAudioLanguage
-> uk). Cause not traced: check how the shorts3 batch was uploaded (yt_upload.py --lang / audio language)
so new uploads always send defaultAudioLanguage = the spoken language. Severity: medium (mislabels the
original for all viewers). Found by the user in Studio Languages.
Likely cause (Helm session, 24.11): not the upload. upload_l_shorts.py passes --lang uk and yt_upload.py sets
defaultLanguage and defaultAudioLanguage from it. On 23.11 exactly these two videos got a description edit
(Higgs credit line) from a one-off script whose videos.update snippet kept title/description/categoryId/tags/
defaultLanguage but NOT defaultAudioLanguage; videos.update replaces the whole snippet, so the omitted field was
reset. The script is fixed (keeps defaultAudioLanguage). Rule for any snippet update: copy defaultAudioLanguage
too, as yt_upload.do_locs does.
- **keep_bed.py crashes on a window that starts at 0** (C:/Data/diesel-cro-video/tools/keep_bed.py:58,
  `w[i - ramp:i] = np.linspace(...)` with i < ramp gives an empty slice). Lyriq 24.11: ran it with 0.55-928.4 instead
  of 0-929. Fix: clamp the ramp slices to [0, n]. Also: it writes peaks to 0 dBFS (no limiter); Lyriq needed an
  alimiter at -1 dBFS afterwards. Low severity.

## 24.11.2026 - keep_bed.py crashes on a window that starts at 0 s
C:/Data/diesel-cro-video/tools/keep_bed.py: a window beginning at 0.0 s breaks its fade-in ramp (Lyriq film run
crashed; worked with 0.55-928.4 s). Fix the ramp for a window at the file start, then move keep_bed into the
skill scripts so mix() keeps the whole non-voice bed by default. Severity: low (workaround: start at ~0.5 s).

## dub_check drop_tail() cuts real last words, and PL numbers keep the nominative after prepositions (26.11.2026, return2025)
- drop_tail (scripts/dub_check.py:79): when the last word is a name or a number WhisperX mishears ("Wien Stadlau" ->
  "Winsta Blau", "per kilometer"), the text without it scores the same, so the word is cut as a run-on and "heard"
  is the cut text: no flag. The user heard EN 6:17 "Stadlau", 6:36 "Supercharger", 8:33 "per kilometer" missing; the
  words were in the takes (raw WhisperX). Workaround: C:/Data/return2025-video/dubfix/cut_tails.py + fix_tails.py
  (re-hear takes whose end is 0.4 s+ before the file end) and verify_voice.py (last word of every sentence in voice.wav).
  Fix idea: never drop a tail that holds the text's last wanted word in the full-take hearing.
- PL say: num2words gives the nominative after do/z/przy/w ("do sto procent", "z cztery procent", "w dwa tysiące
  dwadzieścia pięć roku"); the user hears it. Fixed by hand in dub_pl/manifest.json (dubfix/pl_cases.py). Fix idea: a
  case pass for PL numbers after prepositions in dub.speakable, or a list to review before gen.
- How bad: high for both: only the user's ear finds them today.

## yt_upload --dry-run does not catch "<" / ">" in descriptions (29.11.2026, Return2025)
- scripts/yt_upload.py: YouTube rejects a description with "<" or ">" (HTTP 400 invalidDescription) at the
  start of the upload; the dry-run said "all files found". Seen with "Ostrava 3 -> 95 %" in all three
  description files. Fix: in check/dry-run, reject or replace < and > in --desc and every --loc description
  (and titles). Low severity: nothing goes up, the run just fails after auth.

## speakable_uk(): numbers come out in the wrong case and clock times are not handled (found 30.11.2026, Pula 2023 UA dub)
- Where: scripts/dub.py speakable_uk() (~line 107).
- What: num2words(lang="uk") gives the nominative cardinal and the unit is fixed: "42%" -> "сорок два відсотків",
  "54 км" -> "п'ятдесят чотири кілометрів", "з 38%" -> "з тридцять вісім відсотків"; "6:52" / "22.10" are read as
  two bare numbers; "Вт·год/км", "кВт", "км/год" inside a phrase are left as symbols.
- Workaround used: a second subtitle file for the dub with every number written out by hand in the right case
  (D:/pula2023-dub/film.uk.dub.srt, built by D:/pula2023-dub/tools/uk_text.py, DUB dict); brand names via say.json.
- Fix idea: agreement of the unit with the number (1 / 2-4 / 5+), clock times as ordinals ("о шостій п'ятнадцять"),
  kW / Wh/km words; cases after prepositions still need a human, so keep a "dub text" column.
- Severity: medium; every Ukrainian dub of a film with numbers.

## filmkit jump cuts drop real words where WhisperX squeezed the word times (2026-11-30, Pula 2023 v2)
- What: filmkit cuts every pause > GAP_CUT (0.7 s) inside a talk range on the transcript's word times
  (filmkit.py ~404-419). WhisperX often squeezes numbers and fast words into a few ms and leaves the real speech
  as a "pause", so the jump cut removes it. check_cuts.py does not see it (it only checks range edges).
- Evidence: Pula 2023 v2, heard in the finished film: "192 км [за годину 29]", "там до [88 чи 87 відсотків]"
  -> "до 80", "[2]31 кілометр" -> "31", "Різниця [між] Better Road Planner", "трасу, [там були] повільні".
  Tools that found them: D:/pula2023-video/film_check/gaps.py (RMS voice inside every cut-out piece) +
  gaps_tr.py (WhisperX on each voiced piece) + rehear_film.py (WhisperX on the film at those joints).
- Fix idea: before a gap cut, check the source audio level in the gap (voice within ~14 dB of the clip's speech
  level for > 0.25 s = do not cut, or re-align that window); and make check_cuts.py report voiced cut-outs.
- Severity: high; numbers are the point of these films and they are what gets lost.
- Update 2026-11-30 (Pula 2023 v3): the same squeeze also breaks range EDGES (00:40, 02:58, 05:21 cut a word).
  Partly addressed: scripts/edge_check.py re-hears every edge, and SKILL.md step 4 now says to run it. Still
  open: the gap cuts inside ranges (above), and auto-choosing the edge (word times stay unreliable, so the
  check flags and lists text, a human/Claude chooses).

## 03.12.2026 - English subtitles must go to en-US, the upload helper sends "en"
What: user rule (3.12): English subtitles go to "English (United States)" (en-US), never plain "en".
scripts/yt_upload.py cmd_upload/do_captions upload whatever key --sub gives (usually "en"), and do_captions
treats en and en-US as one base language, so a later en-US upload only replaces the "en" track.
Result on 3.12: S3 v6 GfiO-aPczco and A1 v2 lsoUtbwN-yI got a separate "English" row next to "English (United
States)" in Studio Languages; the user deleted the extra row by hand.
Fix idea: in cmd_upload, when --loc has en-US (or by default), map --sub en=... to en-US. Severity: low, manual
clean-up each upload.

## 3.12.2026 - keep_bed for films may carry the same music fragments as A1v2 had
- What: C:/Data/diesel-cro-video/tools/keep_bed.py (used for Helm 2 PL, 24.11) builds bedx = film - M - vocals, with vocals = demucs of the finished film (music included). On A1v2 (Short) the same idea left music bits in antiphase under the talk, heard by the user as "turning a radio dial" (fixed in C:/Data/helm2-video/tools/rebed_short.py by separating the music-free land track).
- How we know: A1v2 old bed correlated -0.2..-0.5 with the music, 7-15 dB louder than the clean bed.
- Severity: medium. Helm 2 PL is accepted on YouTube; nobody has complained, but it is worth a listen. A fix for films needs a music-free stem of the film's audio (render without music) before demucs.

## 3.12.2026 - dub_check misses a loud tail after the last word (Higgs "burp", second voice)
- What: C:/Data/vlog-film/scripts/dub_check.py passed A1v2 EN takes 002_0 ("...tickets back.") and 005_0 ("A detour in Warsaw.") with no flags, though both end in a sound after the last word at -20 dB that keeps rising to the file end. The user heard it as a "burp" and a female voice saying something like "sorrow". dub.py take_rank then preferred them as the shortest clean takes.
- How to find: WhisperX the take; energy (50 ms frames) after the last word's end. Clean takes fall to -50..-60 dB; bad ones stay above about -30 dB or rise at the end (script: scratchpad tails.py of the 3.12 session; logic is about 10 lines).
- Fix idea: a 'tail' flag in dub_check when the energy after the last aligned word stays within ~25 dB of the voice for more than 150 ms, except where the last word is a number (alignment of digits fails).
- Severity: high for every Higgs dub, since the user caught it by ear after the checks had passed.

- **yt_upload cannot declare synthetic content.** (06.12.2026, Return2025 K1v2) A Short with a Higgs line in the user's voice
  needs "altered or synthetic content: yes"; yt_upload.py (status block near line 334) never sets status.containsSyntheticMedia,
  so it is a manual Studio step. Add a --synthetic flag. Low severity.

- **dub take choice can prefer a cut-off take.** (06.12.2026, Return2025 K1v2 PL) Sentence "Tak, 2:44 czy 2:43, dojechaliśmy do
  domu." : takes 001_1/001_2 stopped after "druga 43" (no "dojechaliśmy do domu", flags []) and scored 0.842, the full take 001_0
  scored 0.818 (clock read back as "2.44"), so mix chose a cut take; the pipeline reported "0 flags". Caught only by WhisperX on the
  final track. Fix idea: dub_check should flag a take whose heard text misses the last words of the sentence ("truncated"), and
  score should weight the sentence's ending. Medium: a whole clause silently missing from a published dub.

## 6.12.2026 - footage search in the distribution (done 6.12, follow-ups left)

- Done 6.12 (user: "так, зроби"): scripts/media_search/ (inventory, indexer, speech, search, control, ms_common), the
  settings come from config.json (media_search, media_roots, media_skip_dirs, media_projects, media_workers_per_disk),
  the GPU is picked by free memory (vfconfig.cuda_index), `setup.py --install --with-media-search` creates the venv,
  setup/requirements_media.txt, references/media_search.md, README. Both models are Apache-2.0.
  Tested on 3 clips in a scratch index: index, search, auto-pause during a melt render, pause/resume.
- Left:
  - setup.py --with-media-search has not been tried on a clean machine (venv install of ~5 GB).
  - The user's live copy D:\media-search still runs its own scripts. Switching it to the skill's copy needs
    "media_roots": ["G:\\", "F:\\", "E:\\", "C:\Users\vstoo\Videos"] (old preference order) and
    "media_projects" set in config.json first.
  - The model repo changed on HF on 6.12. The weights are the same, the code is new, and the embeddings match
    (cos 0.9999999). With HF_HUB_OFFLINE=1 an incomplete new snapshot fails with "Can't load image processor".
    The fix is to run once online.
- How bad: low.

## Try Cohere Transcribe 2.0 as a WhisperX alternative (idea, 07.12.2026)
- What: Cohere released Transcribe 2.0 (open, Apache 2.0, also a Nano size) on 07.12.2026.
- The first version (cohere-transcribe-03-2026) had 14 languages: Polish and English yes, NO Ukrainian. It also had no word timestamps.
- Our pipeline needs word timings: cuts, captions, transcribe_window, Shorts words.json.
- So first check the 2.0 model card for Ukrainian and timestamps.
- If it has neither, it can still help in one place: dub_check on EN/PL takes, which compares text only.
- Test: the same 20 takes plus one film window, scored against WhisperX large-v3 (WER, and names and numbers).
- Severity: low, an improvement only. WhisperX works.

## Speaker separation for two-voice films (idea, user 08.12.2026)
- What: in films with two speakers (Lyriq, with Vova), which voice speaks each line is marked by hand (D:/Data/lyriq-video/sc_mini/subs/vova_windows.json).
- WhisperX already ships speaker diarization (pyannote, `whisperx.diarize`). It is not used in the skill's scripts (grep: no "diariz").
- It needs a Hugging Face token and accepting the pyannote model terms. The user does that themselves; the token is never printed or committed.
- Test: diarize the SC mini-film and compare with vova_windows.json.
- The Cohere v1 model has no diarization. A community fine-tune (syvai/cohere-transcribe-diarize) claims it, untested on UA.
- Severity: medium. It saves manual work on every two-voice dub.

- dub.py gen joins a cue that ends with a closing quote (`."`) with the next cue into one sentence, even when the next
  cue is another speaker's: Lyriq Super Cruise mini-film EN, `Ah, "Front camera blocked. Clean windshield."` + Vova's
  next line became one user-voice line (8.12.2026, worked around by dropping the quotes in the srt). Sentence-end test
  should accept `."` / `!"` / `?"`. Medium: silently loses a second speaker in two-voice dubs.
  Fixed 09.12.2026: sentences() also ends a sentence at a closing quote or bracket after the end mark.
