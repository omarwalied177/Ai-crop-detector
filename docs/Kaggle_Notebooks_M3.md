# Milestone 3 — Kaggle notebook (final)

Final Stage 3 notebook (run on the team Kaggle account mohamedmohamed778):

1. **Final — tomato head expansion** — expands the Tomato disease head from 3 to 6 classes, resuming from the completed multicrop bundle; robustness/calibration stage.
   https://www.kaggle.com/code/mohamedmohamed778/final
---

## December 2026 head expansion (Potato retrain, live since 7 December 2026)

The Potato head was retrained on field photos and the new head went live on 7 December 2026. The recipe is in [`notebooks/head-expansion-retrain/`](../notebooks/head-expansion-retrain/MANIFEST.md):

- `retrain_m4/` - the five retrain cells in run order (`step1_load_v9_state_and_field_feats.py`, `step2_build_pools.py`, `step3_train_heads.py`, `step4_before_after_per_class.py`, `step5_gate_and_exact_accuracy.py`) plus `encode_field_feats_3968d.py`, the 3968-d field-photo feature encoder.
- `validation/` - the three final-validation cells (`step1_untouched_manifest_500_per_class.py`, `step2_encode_untouched_3968d.py`, `step3_score_once_val_preds.py`).

These `.py` files are the notebook cells, one file per cell, in run order. They are not a hand-written script. The authoritative notebooks are on Kaggle:

| Run | Notebook |
|---|---|
| Head-expansion retrain (v18) | https://www.kaggle.com/code/omarwalied2005/notebookf81dce8262 |
| Final validation scoring (v1) | https://www.kaggle.com/code/omarwalied2005/notebookc5a930cb5c |
| Untouched-photo encoding (fork, v3) | https://www.kaggle.com/code/omarwalied2005/fork-of-notebook4272c25391 |
| Untouched-photo manifest | https://www.kaggle.com/code/omarwalied2005/notebook4272c25391 |

Result: on 1,500 untouched Potato photos the deployed v9 head scored 87.40% and the new head 99.07%. `MANIFEST.md` in the same folder records the inputs, the log lines and the gate rule.
