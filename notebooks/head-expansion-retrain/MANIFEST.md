# Recipe: Potato heads (heads_m4) + the untouched-photo validation

Everything here is the code that actually ran on Kaggle under `omarwalied2005`.
Files are the exact cell sources that were pasted into each notebook, in run order.

## 1. Deployed baseline (v9) - the heads the new ones are compared against

| item | value |
|---|---|
| notebook | `omarwalied2005/notebook45665b194d` |
| output dir | `/kaggle/working/heads_m3_candidate` (`*.pt`, one per crop) |
| mount path from another notebook | `/kaggle/input/notebook45665b194d/heads_m3_candidate` |

## 2. Field-photo features (3968-d), needed by the retrain

| item | value |
|---|---|
| notebook | `omarwalied2005/notebooka0111f704e`, version 6, scriptVersionId 378283573 |
| accelerator | CPU, 4,369.2 s |
| cell source | `retrain_m4/encode_field_feats_3968d.py` |
| log line | `saved (5384, 2, 3968) bad images 0` |
| outputs | `/kaggle/working/m4_feats.npy`, `/kaggle/working/m4_rows.csv` |
| dataset input | `balsample` (located at runtime via `/kaggle/input/**/balsample/config.json`) |

Recipe in that script: CLIP-L 336 + DINOv2-L LoRA 224 + SigLIP 384, 2 views, concatenated to 3968-d per photo.

## 3. Retrain + gate - produced the Potato heads

| item | value |
|---|---|
| notebook | `omarwalied2005/notebookf81dce8262` |
| version | 18 (latest of 18), run successful |
| scriptVersionId | not shown on the version page; identify the run by version 18 + the log URL below |
| accelerator | CPU |
| log | `https://www.kaggle.com/code/omarwalied2005/notebookf81dce8262/log` |
| version page | `https://www.kaggle.com/code/omarwalied2005/notebookf81dce8262/versions` |
| inputs mounted | `notebook45665b194d` (heads_m3_candidate = v9 state), `notebooka0111f704e` (m4_feats.npy + m4_rows.csv), `notebooka021153269` (fresh_feats.npy), `notebook0de43806ca` (fresh_ps_feats.npy), `notebookb09b01b6dd` (pd_feats.npy), `notebookc2538842a9` (pvps5_feats.npy), and `mohamedmohamed778/final-omar` (pv_pd_multicrop prediction CSVs) |
| resolved paths seen in the run log | v9 heads `/kaggle/input/notebooks/omarwalied2005/notebook45665b194d/heads_m3_candidate`; field feats `/kaggle/input/notebooks/omarwalied2005/notebooka0111f704e/m4_feats.npy` |
| log line confirming the field pool was present | `NO ccmt_feats.npy attached - field pool unchanged` (and no `NO m4_feats.npy attached`) |

Cells, in order (each cell is one file here):

1. `retrain_m4/step1_load_v9_state_and_field_feats.py` - loads the v9 state from
   `/kaggle/input/**/heads_m3_candidate/*.pt` and the new field features from
   `/kaggle/input/**/m4_feats.npy` + `/kaggle/input/**/m4_rows.csv`.
   If `m4_feats.npy` is not attached it prints `NO m4_feats.npy attached - field pool empty`
   and the run is not the field retrain.
2. `retrain_m4/step2_build_pools.py` - pools = PlantWild train + PlantDoc train + field photos + replay.
3. `retrain_m4/step3_train_heads.py` - same head recipe as v9; val = 15% of the pool, excluded from training.
4. `retrain_m4/step4_before_after_per_class.py` - per-class before/after on PD test + PW heldout + PlantSeg.
5. `retrain_m4/step5_gate_and_exact_accuracy.py` - gate verdict, then exact per-photo accuracy on the
   3,921 and the 4,203 eval photos.

Outputs of that run:

| path | what |
|---|---|
| `/kaggle/working/heads_m4/potato.pt` | ADOPTED Potato heads - this is the deployed candidate |
| `/kaggle/working/heads_m4/squash.pt` | ADOPTED Squash heads |
| `/kaggle/working/heads_m4/tomato.pt` | REJECTED (-0.107 on the gate). Do not deploy. |
| `/kaggle/working/m4_before_after.csv` | per-class before/after table used in the report |
| `/kaggle/working/m4_eval_preds_old.csv` | per-photo predictions, deployed heads |
| `/kaggle/working/m4_eval_preds_new.csv` | per-photo predictions, new heads |

Gate rule in step 5: a crop is ADOPTED only if no class loses more than 2 points.
Log line: `ADOPTED: [('Potato', 0.0), ('Squash', 0.0)]` / `REJECTED (a class lost >2 pts): [('Tomato', -0.107)]`.

Mount rule that matters for reproduction: a Kaggle notebook input mounts at that
notebook's NEWEST version, regardless of a version URL or a pinned default. So
`notebooka0111f704e` had to be at v6 for `m4_feats.npy` to appear; once it moved to
v15 (CCMT features) the field pool could no longer be mounted from a new run.

## 4. Final validation on untouched photos (Potato, 1,500 photos)

### 4a. Manifest - pick untouched photos only

| item | value |
|---|---|
| notebook | `omarwalied2005/notebook4272c25391` (and its fork) |
| cell source | `validation/step1_untouched_manifest_500_per_class.py` |
| inputs | `/kaggle/input/**/field_extra_rows.csv`, `/kaggle/input/**/m4_rows.csv` |
| rule | photos that appear in `field_extra_rows.csv` but NOT in `m4_rows.csv` (never encoded), 500 per class, seed `RandomState(2026)` |
| log line | `FINAL VALIDATION manifest: 1500 classes 3` |

### 4b. Encode those 1,500 photos

| item | value |
|---|---|
| notebook | `omarwalied2005/fork-of-notebook4272c25391`, version 3 |
| accelerator | CPU, 36,591 s |
| cell source | `validation/step2_encode_untouched_3968d.py` (same 3968-d recipe as step 2) |
| outputs | `/kaggle/working/val_feats.npy`, `/kaggle/working/val_rows.csv` |
| log line | `saved (1500, 2, 3968) bad images 0` |

### 4c. Score - run exactly once

| item | value |
|---|---|
| notebook | `omarwalied2005/notebookc5a930cb5c`, version 1 |
| accelerator | CPU, 22 s |
| cell source | `validation/step3_score_once_val_preds.py` |
| inputs | `/kaggle/input/**/val_feats.npy`, `/kaggle/input/**/heads_m3_candidate`, `/kaggle/input/**/heads_m4` |
| output | `/kaggle/working/val_preds.csv` |
| log line | `photos 1500 | deployed v9 heads: 1311 correct = 0.8740 | new heads: 1486 correct = 0.9907` |

## Result this produced

| heads | correct / 1,500 | accuracy |
|---|---|---|
| deployed v9 (`heads_m3_candidate`) | 1,311 | 87.40% |
| new (`heads_m4` Potato, m3 for the rest) | 1,486 | 99.07% |

Per class (deployed -> new): Late blight 64.0% -> 99.0%, healthy 99.4% -> 100.0%,
Early blight 98.8% -> 98.2%. 180 verdicts fixed, 5 broken.

Caveats that belong with these numbers: Potato only; the gain is field late blight;
the validation photos come from the same field sources as the training photos (different
photos, not a new distribution); nothing was deployed.

## Reproducing from Kaggle directly

If Kaggle access is available, pull the notebooks rather than the cells:

```
kaggle kernels pull omarwalied2005/notebookf81dce8262 -p retrain
kaggle kernels pull omarwalied2005/notebookc5a930cb5c -p score
kaggle kernels pull omarwalied2005/fork-of-notebook4272c25391 -p valencode
kaggle kernels pull omarwalied2005/notebook4272c25391 -p valmanifest
kaggle kernels pull omarwalied2005/notebook45665b194d -p deployed
kaggle kernels pull omarwalied2005/notebooka0111f704e -p fieldfeats
```

The pulled `.ipynb` is the authoritative source; the `.py` files here are the same
code, one file per cell, in run order.
