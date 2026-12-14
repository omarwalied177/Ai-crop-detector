# Data

The images are not in this repository. Download them before running anything in
`notebooks/`.

`data/raw/PlantVillage-Dataset/` used to hold a copy of the PlantVillage dataset
project's own tooling (its download script, a Keras loader and an upload helper).
It was third-party code with no license file in it, nothing in this repository
imported it, and sitting at a `data/raw` path it read as if the images shipped
with the project. It was removed on 14 December 2026.

## Where to get the data

| Dataset | Source | Used for |
|---|---|---|
| PlantVillage, 54,306 images, 38 classes, 14 crops | https://huggingface.co/datasets/mohanty/PlantVillage | Training and the lab test split |
| PlantDoc | https://github.com/pratikkayal/PlantDoc-Dataset | Field photos, training and test |
| PlantSeg | https://www.kaggle.com/datasets/weitianqi/plantseg (non-commercial licence) | Unseen-source field test |

PlantWild is the field set used for the December evaluation; the scored counts and
per-class results are in [`reports/final_model_results.md`](../reports/final_model_results.md).

## How the notebooks expect it

- `notebooks/1_PlantVillage_Full_Pipeline.ipynb` pulls PlantVillage straight from the
  Hugging Face hub (`load_dataset("mohanty/PlantVillage", "color")`) and writes its
  working copy to a local folder it names in the first cells. Change that folder if you
  want it somewhere else.
- `notebooks/2_Model_Development_Evaluation.ipynb` reads the preprocessing output from
  Kaggle input paths (`/kaggle/input/...`), so it is written to run on Kaggle with the
  datasets attached rather than from a local checkout.
- `azure/` and `streamlit_app/` read nothing from this folder. The deployed API downloads
  its weights from Hugging Face, so the live app does not need any of this.

## Why the images are not committed

They are several gigabytes, the licences differ by source (PlantSeg is non-commercial
only), and a source submission should carry code and links rather than a redistributed
dataset.
