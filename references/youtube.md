# YouTube deliverables

All of these go into the footage folder next to the final mp4.

## Description (YouTube_description.txt)

- Two or three title options; a short story paragraph; the facts viewers ask about (fuel used,
  prices with the date, rental cost); preparation done to the car.
- **Chapters**: `python timeline.py film/<name>.mlt` lists where each block and insert starts;
  first chapter must be 0:00, at least 10 s apart. Shift them after every rebuild (a fix that adds
  a few seconds moves every later chapter).
- Credits: music titles from YouTube Audio Library; map attribution if a route map is used
  ("Sentinel-2 cloudless 2016 © EOX IT Services GmbH (contains modified Copernicus Sentinel data,
  CC BY 4.0), roads © OpenStreetMap contributors, routing OSRM").
- A film with a Higgs voice track or voice-over: "Voice: AI clone of the author's voice, Boson AI's
  Higgs Audio" as its own line near the end, before the map and music credits (the licence asks for a
  visible credit). Not as the first line: the user does not want viewers to see "AI" first (15.11.2026).
- Referral links the user gives (e.g. a Tesla referral link) go in the description
  and on the end card.

## Related videos (spin-offs, discussions, cut-down films) -- user rule 16.11.2026

A video made from the same trip or footage as a main film points to that film three ways:
- **In the picture**: a 4 s card right after the title card with the main film's own thumbnail (the uk one
  the channel shows) on its blurred copy, "Уся історія цієї поїздки: фільм" above, "посилання в описі та в
  підказці вгорі" below; an EDL "photo" item with empty captions (example: helm2-video/abc/make_cover_card.py). Save the
  card at 3840x2160: render_photo only shrinks, so a 1920x1080 card ended up at half size in the frame.
- **YouTube card** (Studio, by hand: the API cannot set cards) at the same second, to the main film.
- **Description**: the main film's link as the first line ("Уся поїздка: <link>"), in every language.
The main film also gets an end-screen tile or card back to the related video once it is out.

## End screen

The last 20 s (the "end" EDL item): road footage with music, thank-you text at the top, middle and
bottom free for the end-screen tiles the user adds in YouTube Studio.

**Cross-links in every film (user rule 25.11.2026).** Film A ("Дизель чи електро") got 1.7k views from
recommendations in 38 h but only 33 from suggested videos and 0 subscribers: viewers did not move on to other
films. So every film's upload package (with description and thumbnail) includes a short list for the user to set
by hand in Studio (the API cannot): 2-4 **cards**, each at a chapter time where the talk touches another film's
topic, naming that film; and the **end screen**: Subscribe + one specific next film + "Best for viewer". Link from
a Polish-language film only to films that have a Polish track. A film not yet public cannot be linked: name a
stand-in and the date to swap it. The channel map is in C:/Users/vstoo/Videos/Crosslinks_2511.md.

## Thumbnail

- Pick candidate frames from the clips (the car in good light, the place that defines the story,
  the user's face); export full-size tone-mapped PNGs with libplacebo and show them as a sheet.
- Take the frame from the **source clip**, not from the finished film: `ffmpeg -init_hw_device vulkan -ss T -i <clip>.MOV -frames:v 1 -vf "libplacebo=tonemapping=bt.2390:colorspace=bt709:color_primaries=bt709:color_trc=bt709:format=rgb24" f.png`. Frames grabbed from the HLG film came out about half as bright (mean 65 vs 157 of 255) and the user found the thumbnails too dark in Studio (16.11.2026); pass `--shade 0.45` so the dark bands behind the text do not darken the picture again (the text has a black outline anyway).
- `python make_thumb.py <frame.png> <out.jpg> "HEADLINE!" "second line" --plate x0,y0,x1,y1`:
  1280x720 JPEG, big yellow Segoe UI Black headline with black outline, white second line, top of
  the frame darkened so the text reads; plates blurred.
  Text must not cover the face: with the face high in the frame, pass `--bottom` so the second line sits
  at the bottom edge (user 14.11.2026: under the headline it covered the forehead).
- Studio A/B test (Test & compare, up to 3 thumbnails; it compares watch time share, not clicks):
  Helm 1 (14.11.2026) "all performed well", i.e. no clear winner: the user's face + "1255 КМ ЗА ДЕНЬ"
  41 %, "ПІСЛЯ ГАРАНТІЇ" car shot 32 %, "192 000 КМ" car shot 25 %. Offer the face + one big number
  as one of the variants and run the test on every film.
- The user prefers the untouched frame; offer AI enhancement (Gemini) only as an option. If used,
  the key is in the GEMINI_API_KEY user environment variable (never in files or chat).
- Prompts for the user's own Gemini (Nano Banana) thumbnails (C-HR/OBD, 22.11.2026): describe each
  attached photo by its content, not by its number; do not attach an old thumbnail as a "layout
  reference" (Gemini copies its empty shapes); never ask for another smile, expression or head turn,
  because Gemini then redraws the face and it stops being the user: say "cut the man out of this photo
  and paste him unchanged". Keep the product real too ("do not redraw the connector/adapter").

## Subtitles (Ukrainian, Polish, English)

1. `python make_subs.py <final.mp4> <out_dir> [lang]` transcribes the finished film and writes a first-pass
   `film.<lang>.srt` (cue <= 2 lines of ~42 chars, <= 6 s, split at pauses and sentence ends).
2. Correct it by hand: names (Yaris, Orlen, Tesla, LTFT, Torque, place names), numbers and units,
   words WhisperX misheard; compare doubtful places with the audio.
3. Translate cue by cue into `.pl.srt` and `.en.srt` keeping the exact cue numbers and times;
   keep units and numbers, translate meaning not words, keep lines short.
4. **On-screen texts.** Cards, the title, the end card and captions stay in the film's language, and
   under a card there is no voice, so a dubbed or foreign viewer gets nothing (the user's note on the
   Mercedes film). After the speech subtitles and after every rebuild:
   `python onscreen_subs.py <project.py> list` prints each text with its film time and the ones with no
   translation; write them into `<project>/subs/onscreen.json` (`{"<text>": {"en": ..., "pl": ...}}`,
   one entry per line of text), then `python onscreen_subs.py <project.py> write <footage>/<Name> en pl`.
   Captions burnt into a clip (burn_in.py, voice-over clips) come from `onscreen()` in project.py,
   `[(clip, from_s, to_s, [lines])]` at the clip's own seconds; the script maps them through every cut.
   Over speech they are cues of their own in [brackets], overlapping the speech cue; the speech-only files
   are kept as `subs/<Name>.<lang>.speech.srt` and are what a rerun starts from. The dub is not affected:
   dub.py speaks its manifest, not these files. Check a few cue edges against frames of the film.
5. Upload them with `yt_upload.py` (next section), together with the translated titles and
   descriptions, so foreign viewers see the video in their language.

## Upload (scripts/yt_upload.py)

YouTube Data API v3 through the user's own Google Cloud project (set up 2026-11-11). Free: uploads
have their own bucket of 100 a day; captions cost 400 and thumbnails 50 of the 10 000 daily units.

- Login per channel: `--channel main` (default, VS EV studies, UC2P3WgLXv9c6D2aOdd1KwhQ); other
  channels get their own name (`pl`, `ua`) the first time the user wants them:
  `python yt_upload.py auth --channel pl` opens the browser, the user picks the channel, the script
  prints the real channel name. Google's account picker shows old brand-account names, so always
  check that printed name. The app is in Testing mode: Google asks to log in again about every 7 days;
  the script reopens the browser by itself.
- Secrets stay in `%USERPROFILE%\.youtube\` (client_secret.json, token_<channel>.json), never in the
  repo, the footage folder or chat.
- **The script never deletes.** The OAuth scope needed for captions (youtube.force-ssl) would allow
  deleting; the `NoDelete` wrapper refuses every delete method. Keep it that way: the user asked.
- Always `--dry-run` first: it checks every file and prints what would go up, without touching YouTube.
- Upload as private (default) or `--publish-at`; the user makes it public after a look in Studio.
  Scheduling through the API works on this project: Yaris S2 (cbCOnD_jt9E), uploaded with `--publish-at`,
  went public on time on 2026-11-12 with no lock. (Videos from an unaudited API project can be locked
  private; if that ever happens, publish in Studio by hand.)

```
python yt_upload.py upload <footage>/<Name>_HLG.mp4 --title "..." --desc <footage>/YouTube_description.txt \
    --thumb <footage>/thumbnail.jpg --lang uk --tags "Toyota,Yaris,..." \
    --sub uk=<Name>.uk.srt --sub pl=<Name>.pl.srt --sub en=<Name>.en.srt \
    --loc pl="Tytul|desc.pl.txt" --loc en="Title|desc.en.txt" --dry-run
python yt_upload.py captions <VIDEO_ID> --sub pl=<Name>.pl.srt     # add later / another language
python yt_upload.py thumb <VIDEO_ID> thumb2.jpg
python yt_upload.py loc <VIDEO_ID> --loc en="Title|desc.en.txt"
python yt_upload.py tracks [<VIDEO_ID> ...] [--last 10]               # read only: duplicate subtitle languages
```

YouTube adds its own automatic subtitles minutes after an upload, also for each dubbed audio track
(GLC Short, 14.11.2026: a Polish auto track next to ours; Yaris S2: en auto next to our en-US). Studio then
shows that language twice. The API cannot remove them (yt_upload never deletes), so a day after uploading,
before the video goes public, run `tracks` on the new videos and tell the user which auto tracks to
unpublish in Studio -> Subtitles. The auto track in the video's own audio language is normal; `tracks`
does not flag it. `captions` now replaces our existing track in a language instead of adding a second one.
Quota: `tracks` costs about 51 units per video, shared with uploads and the comment jobs; run `--dry-run`
first, which prints the cost (a real run of 30 videos twice used up a whole day's quota on 14.11.2026).

Description files: a `--desc`/`--loc` value ending in .txt/.md is always read as a file and the script
stops if it is missing (12.11.2026 a git-bash `/c/...` path was not found and went up as the EN
description of the Mercedes film; `/c/...` is now turned into `C:/...`). Check `--dry-run` output for it.
Language `en` is sent as `en-US` for titles and subtitles: Studio uses English (United States), and a
plain `en` shows up as a second, generic English (user, 13.11.2026). On the Mercedes film it was a
subtitle track `en` next to `en-US` and Studio would not delete it; removed 14.11 with a one-off
`_raw_service().captions().delete` after the user asked (the NoDelete guard itself stays).

The upload writes `<video>.youtube.json` with the video id next to the mp4. Not possible through
the API: own dubbed audio tracks and end-screen tiles; tell the user to add them in Studio
(Languages > Add audio track; End screen).

## Pinned comment (scripts/yt_comment.py)

Every film and every Short gets the channel's own comment, which the user pins (the API cannot pin).
Shorts: first line the film link ("Повне відео ...: https://youtu.be/..."), second a question to the
viewers; films: a question, then a subscribe line (the subscribe ask goes on films, not on Shorts:
a Short keeps one call to action, the outro). The texts live in
`%USERPROFILE%/Videos/YouTube_comments/comments.json` (`video` id, or `mp4` whose .youtube.json gives
the id); add each new film and Short there when it is uploaded. The Windows task "YouTube pinned
comments" runs `run_comments.cmd` daily at 17:20: it posts a comment once the video is public (50 units),
never twice, never edits or deletes, and rewrites `checklist.md` for the user's phone. The film link in a
Short's description and comment must be the film that is actually public (a re-uploaded film gets a new id).

## After publishing (scripts/yt_stats.py)

A week after a film goes public (Analytics lags 2-3 days behind Studio):
`python yt_stats.py <VIDEO_ID>` prints views, how many still watch at 0:30 / 1:00 / 2:00 / 5:00 ...
(with YouTube's comparison to similar videos, 0.5 = average), the biggest drops in film time, where the
viewers came from, their search terms and countries. Run `timeline.py film/<name>.mlt <mm:ss>` for each
drop and tell the user in a short paragraph what was on screen there and what to do differently next
time; the three numbers that matter to them: still watching at 1:00 (aim 65 %+), the biggest drop,
the search terms. Video ids: the `<video>.youtube.json` that the upload wrote, or the channel feed
`https://www.youtube.com/feeds/videos.xml?channel_id=UC2P3WgLXv9c6D2aOdd1KwhQ` (last 15, with views,
no quota). Revenue needs another OAuth scope (yt-analytics-monetary.readonly), not granted yet.

## Auto-dubbing

YouTube dubs Ukrainian videos automatically only into English (as of 2026); dubs cannot be edited,
only previewed, unpublished or deleted. Set the video language to Ukrainian, turn on manual
publishing of dubs, listen before publishing. Polish needs subtitles or an own uploaded audio track (references/dubbing.md).
