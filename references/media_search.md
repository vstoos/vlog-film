# Finding footage in the archive (media search, optional)

When the footage for a film is not all in one folder, or a story needs a shot from another trip, do not scroll
through folders by hand. If config.json has `"media_search"` and the index there is built, search the whole
archive by a text query in Ukrainian, Polish or English. It also finds finished films by their duration
(index.db `files.dur`), which helps to dub an old film from its master.

The index holds two kinds of result:
- **What is seen.** A Clipstral (mistralai/Mistral-Multimodal-Embed-1B, Apache-2.0) embedding of every photo,
  and of every video in 30 s segments (60 s for clips over 10 min). Each video hit also gives the best moment
  inside the segment. For TeslaCam, only the front camera is indexed.
- **What was said.** `speech.db` holds the WhisperX transcripts of film projects (`transcripts/*.json`), in
  chunks of about 25 s, embedded with EmbeddingGemma 2 (Apache-2.0). Footage that was never in a film has no
  speech entry: search its own transcripts.

The scripts are in `$K/media_search/`. Run them with the media Python, `<media_search>/.venv`.
`control.py` runs with any Python.

## Query

```
set PYTHONIOENCODING=utf-8 & set HF_HUB_OFFLINE=1
<media_search>/.venv/Scripts/python.exe $K/media_search/search.py "заправка дизелем на автобані" --k 24 --path "2508_from cro" --html <project>/film_check/search_fuel.html
```

- `--k` sets how many files to show. Each file appears once, with its best segment.
- `--path` filters by a part of the path (case does not matter): a trip folder, a drive letter, `teslacam`.
- `--html` is the output page, with thumbnails, what is seen and what was said. Always pass one inside the
  project: the default `last_search.html` is shared by every session.
- The printout lists the score, the path and `@ m:ss` for video. Then come the speech hits, with the text.

One query takes about 3 minutes on the user's machine, because it loads both models and the whole index (about
3 GB of GPU memory). Plan the queries, run them together in the background, and do not loop over dozens of them.

## Using the hits

- A score is only a ranking, not a proof. Before putting a hit into the EDL, look at a contact sheet of the clip
  around `@ m:ss` (`contact_sheet.py`).
- Derived files are indexed too: finished films (`*_HLG.mp4`), dub previews, phone copies, shorts. Take the
  original source clip; a hit in a finished film tells you which source clip to look for.
- Speech hits are the fastest way to find "where did I say X" across several trips. The time is the start of
  the chunk, so transcribe a window there (`transcribe_window.py`) before cutting.

## Building and updating the index

All settings live in config.json; only `media_search` is required:

| key | meaning |
|---|---|
| `media_search` | folder for index.db, speech.db, thumbs/, inventory.json and the media .venv |
| `media_roots` | folders to index, in order of preference. Of two copies (same name and size), the one under the earlier root is kept. Put the archive disk first |
| `media_skip_dirs` | extra folder names to skip |
| `media_projects` | glob patterns of film `project.py` files whose transcripts go into speech.db, e.g. `["C:/Data/*/project.py"]` |
| `media_workers_per_disk` | frame-reading threads per disk (default 2; more makes the CPU busy) |

1. Install: `python setup/setup.py --install --with-media-search`. It creates `<media_search>/.venv` (torch,
   transformers, sentence-transformers, about 5 GB). The models (about 3 GB) download on the first run.
2. `python $K/media_search/inventory.py` lists the files (read-only, minutes).
3. `python $K/media_search/control.py start` runs the indexer in the background. On the user's archive (22k
   files, 700 h of video) it took about a day, mostly reading the disks. It is resumable: after new footage,
   run inventory.py again, then start; files already indexed are skipped.
4. `<media python> $K/media_search/speech.py` rebuilds speech.db from the transcripts (fast).

Get the user's OK before starting the indexer, because it holds a GPU and reads every disk for hours.
`control.py pause` moves the model off the GPU (about 0.3 GB stays), and `control.py stop` frees everything.
The indexer also pauses by itself while a film render (melt) runs. Pause it before Higgs, WhisperX or a render
on the same card.
