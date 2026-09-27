# Ahmad/Darimi English local snapshot

Pinned source: gurgutan/sunnah_ar_en_dataset at `a498ab95ef469a0573b7c8255882cfc90aeb5c3d`. The original dataset card is retained unchanged. Its MIT declaration is attributed to the dataset publisher; it is not an independent statement about every underlying translation.

The source has 1,374 Ahmad rows (1,359 bilingual) and 3,406 Darimi rows (**all English fields empty**). Darimi routing works; missing source English caused the earlier zero. `source-diagnostics.json` preserves counts and actual field repr/type samples.

Accepted full-record Arabic mappings: Ahmad **1337**, Darimi **0**. This is partial coverage. Matching indicates textual correspondence, not authenticity grading. Source Arabic, original English body, narrator (separate), source UID and revision are stored with every accepted row, so offline build verification does not depend on a website.

Normal builds read only these files and the pinned local Arabic core. They never run the acquisition script. Reproduce maintainer acquisition from verified cached originals:

```sh
python tools/acquire_gurgutan_ahmad_darimi.py \
  --dataset-file /path/to/sunnah_ar_en_dataset.jsonl.gz \
  --dataset-card-file /path/to/DATASET_CARD.md
```

Both cached inputs are SHA-256 checked before use. Omit both file options only for explicit maintainer network acquisition. Source bytes, card, diagnostics, accepted translations and local core inputs are locked in `manifest.json`.
