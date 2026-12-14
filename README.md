# AI Crop Doctor - Multi-Crop Plant Disease Diagnosis System

[![CI](https://github.com/omarwalied177/Ai-crop-detector/actions/workflows/ci.yml/badge.svg)](https://github.com/omarwalied177/Ai-crop-detector/actions/workflows/ci.yml)
[![Python 3.11](https://img.shields.io/badge/python-3.11-blue.svg)](https://www.python.org/)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.110+-009688.svg)](https://fastapi.tiangolo.com)
[![PyTorch](https://img.shields.io/badge/PyTorch-2.2+-ee4c2c.svg)](https://pytorch.org/)

AI Crop Doctor names the crop and the likely disease from a single leaf photo. A crop
router picks one of 12 crops, then that crop's disease head names the condition.
Features come from three frozen vision encoders; only the small heads and a LoRA
adapter are trained.

---

## Team

Team 36, DEPI AI & Data Science graduation project. Each member owned one project milestone.

| | Member | Milestone | GitHub |
|---|---|---|---|
| <a href="https://github.com/omarwalied177"><img src="https://avatars.githubusercontent.com/u/113600083?v=4" width="48" alt="omarwalied177"></a> | Omar Walied Mohamed (Team Leader, presenter) | 3 | [@omarwalied177](https://github.com/omarwalied177) |
| <a href="https://github.com/Yousefeid1"><img src="https://avatars.githubusercontent.com/u/185840742?v=4" width="48" alt="Yousefeid1"></a> | Youseef Eid Abdelmogy | 1 | [@Yousefeid1](https://github.com/Yousefeid1) |
| <a href="https://github.com/Mohamed7787"><img src="https://avatars.githubusercontent.com/u/57488514?v=4" width="48" alt="Mohamed7787"></a> | Mohamed Mohamed Abdelhameed | 2 | [@Mohamed7787](https://github.com/Mohamed7787) |
| <a href="https://github.com/Boodyy74"><img src="https://avatars.githubusercontent.com/u/167620484?v=4" width="48" alt="Boodyy74"></a> | Abdelrahman Yasser Mohamed | 4 | [@Boodyy74](https://github.com/Boodyy74) |
| <a href="https://github.com/abdelrhmana7med"><img src="https://avatars.githubusercontent.com/u/356396168?v=4" width="48" alt="abdelrhmana7med"></a> | Abdelrahman Ahmed Mohamed | 1 | [@abdelrhmana7med](https://github.com/abdelrhmana7med) |
| <a href="https://github.com/2monem"><img src="https://avatars.githubusercontent.com/u/134233959?v=4" width="48" alt="2monem"></a> | Abdelmonem Mohamed Abdelmonem | 5 | [@2monem](https://github.com/2monem) |

---

## Live demo

https://ai-crop-doctor-omar.streamlit.app/ (the first request after idle can take a few minutes).

Screenshots of the live app:

![Home screen: one leaf photo in, the most likely condition and what to do about it](docs/screenshots/app-home-2026-12.svg)

![Result for a tomato late blight sample photo, with the sourced advice card](docs/screenshots/app-result.svg)

![Not sure state: the app asks for a better photo instead of guessing](docs/screenshots/app-not-sure-2026-12.svg)

---

## Final model (upgraded heads live since 4 December 2026; Potato heads updated 7 December 2026; Corn and Squash heads updated 8 December 2026)

| | |
|---|---|
| Encoders | CLIP ViT-L/14-336, DINOv2-Large with LoRA (r=8, alpha=16, on query and value), SigLIP-so400m-384. Frozen, apart from the LoRA adapter on DINOv2. |
| Heads | 12-crop router plus one disease head for every one of the 12 crops: 12 heads, 56 disease classes. |
| Training pool | 53 crop+disease classes across 12 crops. |
| Class balance | Sampling balanced by class, source and image group (the `balsample` variant). |
| Weights | Private Hugging Face repo `omarwalied/ai-crop-doctor-weights-v3` (v2 is the previous model, and the older `omarwalied/ai-crop-doctor-weights` is the one before that), about 199 MB: `router.pt`, 12 head checkpoints, `dinov2_lora_state.pt`, `config.json`, `class_lists.json`. |

Development-set results (measured on 3,921 untouched photos across all 12 crops, with the v9 heads on 4 December 2026; the Potato head changed on 7 December, see the next section). The upgraded heads are 83.4% correct when the app answers every photo, against 64.0% for the earlier model on the same photos. The live threshold is 0.70:

| Answer threshold | Photos answered | Correct when answered |
|---|---|---|
| 0.60 | 84.9% | 88.8% |
| **0.70 (live)** | **77.4%** | **91.1%** |
| 0.80 | 68.5% | 93.2% |
| 0.90 | 52.7% | 95.1% |

The honest claim is 91.1% correct on the 77.4% of photos the app answers, and "Not sure" on the other 22.6%. It is not 91% on every photo: answering all of them, the heads are 83.4% correct. On this development set Tomato holds the most errors (81.0% correct at 0.70 on 536 answered photos). On the 2,848 photos of diseases the earlier model already knew, the upgraded heads score 88.1% against 86.5%. A held-out field evaluation on PlantWild was completed on 8 December 2026; the numbers and the per-class detail are in [`reports/final_model_results.md`](reports/final_model_results.md). Held-out scores for the new tomato head: PlantWild 67.7%, PlantDoc 70.4%, PlantSeg 90.2%; potato: 83.3%, 45.5%, 74.2%. The live API was also checked after the upgrade on 5 sample photos (tomato late blight, tomato early blight, tomato healthy, corn common rust, grape black rot), all correct.

### Potato heads (live since 7 December 2026)

The Potato head was retrained on field photos and deployed on 7 December 2026. It was scored once, after the heads were frozen, on 1,500 untouched Potato photos (500 each of Early blight, Late blight and healthy) that were never encoded, never trained on and never used to choose anything:

| | Deployed v9 head | New head | Change |
|---|---|---|---|
| All 1,500 photos | 87.40% | 99.07% | +11.67 points |
| Late blight (500) | 64.0% | 99.0% | +35.0 |
| healthy (500) | 99.4% | 100.0% | +0.6 |
| Early blight (500) | 98.8% | 98.2% | -0.6, which is 3 photos and noise |

All of the gain is late blight, which was the weakest Potato class: 180 photos the old head got wrong are right now, and 5 it got right are wrong. Whole-model on the development set: 83.55% on 3,921 photos and 84.04% on 4,203, because no other crop's head changed.

What this does not claim: these are unseen photos from the same sources the head was trained on, not a new distribution. The other crops' heads were not touched, so their earlier numbers still stand.

Rollback: the v9 Potato head is kept at `old_versions/potato_v9.pt` inside `omarwalied/ai-crop-doctor-weights-v3`, and setting the Container App's `WEIGHTS_REPO` back to `omarwalied/ai-crop-doctor-weights-v2` returns the whole model to the previous state.

### Corn heads (live since 8 December 2026)

The Corn head was retrained on field photos and deployed on 8 December 2026. It was
scored once, after the head was frozen, on 473 untouched Corn field photos (223 gray leaf
spot, 250 healthy) that the head never trained on and that were not used to choose
anything:

| | Deployed head | New head | Change |
|---|---|---|---|
| All 473 photos | 73.57% | 99.37% | +25.80 points |
| Gray leaf spot (223) | 52.0% | 99.6% | +47.5 |
| healthy (250) | 92.8% | 99.2% | +6.4 |

124 photos the old head got wrong are right now, and 2 it got right are wrong; 106 of the
124 are gray leaf spot. On the 450 held-out PlantWild Corn photos, which cover all five
Corn classes, the new head is 83.1% against 82.2%.

The gate it did not pass, and why it shipped: the retrain rule was that no class may lose
more than 2 points against the head it replaces. On the 473 field photos every class
gained. On a four-photo gray leaf spot cell inside the plant-disease test set one photo
flipped, which reads as a 25-point drop for that cell and -2.22 for the worst class, so
the rule as written rejected the head. The field measurement above is 473 photos and that
cell is 4. Omar took the decision to ship with both numbers in front of him.

What this does not claim: the field set is gray leaf spot and healthy only, from one
season and one field source. It says nothing about common rust, Northern leaf blight or
smut in the field, and the 473 photos are unseen photos from the same sources, not a new
distribution.

Rollback and provenance: the head that shipped before is kept at
`old_versions/cornmaize_v9.pt` inside `omarwalied/ai-crop-doctor-weights-v3` (16,312,429
bytes, sha256 `c45f5f69e7fbb24edfba733a915306f0b51649155873a99a503238cd01d2e8e9`). The
deployed head is `heads/cornmaize.pt` in the same repo, 16,312,465 bytes, sha256
`96e00202f46f9ff11e86b9d23adbddcc31132f06c5dd6025d45a4a5672001018`, and that is the file
that was measured. The retrain cells are in the
[`corn-head-train-and-gate`](https://www.kaggle.com/code/omarwalied2005/corn-head-train-and-gate)
notebook, and [`notebooks/head-expansion-retrain/MANIFEST.md`](notebooks/head-expansion-retrain/MANIFEST.md)
documents the method the head expansion follows.

### What the app does not cover

The router knows 12 crops and all 12 have a disease head in the deployed weights:
`config.json` lists heads for Tomato, Apple, Corn, Grape, Potato, Blueberry, Cherry, Peach,
Raspberry, Soybean, Strawberry and Squash, and the 56 disease classes in `class_lists.json`
are those 12 crops. Squash joined on 8 December 2026 with two classes, powdery mildew and
healthy, so a Squash photo now gets a diagnosis instead of only the crop name. Everything
outside the 12 is outside the model: 1,855 of the PlantWild test photos belong to 49 crops
with no head at all, and a basil or citrus leaf is not one of the 12, so the router has to
pick one of them and the app either answers "not sure" or names the wrong crop's disease.

Held-out test accuracy of the earlier balanced-sampling model (before the heads upgrade):

| Test set | Accuracy |
|---|---|
| PlantVillage (lab backgrounds) | 99.2% |
| PlantDoc (natural backgrounds) | 86.9% |
| PlantSeg unseen (field photos) | 85.6% |

Scores are on the images each test set holds for the classes the model supports, so
the scored count is smaller than the raw set size.

Reading these numbers:

- These notes describe the earlier model. Three other class-balance recipes (class weights, no balancing, the earlier v6 run)
  landed within about 1.5 points on every set. The gap between them is noise, so
  balanced sampling was kept mainly because it was best on the unseen field set.
- Potato late blight moved most: 75% for the earlier balanced-sampling model against
  71% for the control, on 14 test photos. The 82% figure belongs to the class-weights
  experiment, which was not deployed. A gap of 4 to 11 points on 14 photos is one or two
  images, so none of this is a proven improvement.
- The field test sets are small. One photo moves a class score by several points, so
  read 86-87% as an estimate. The model has not yet been tested on a fresh set of
  photos that nobody tuned on.
- Weakest classes: blueberry rust 61%, grape leaf spot 64%, potato late blight 75%,
  cherry leaf spot 76%, grape downy mildew 77%. Several small classes have under 80
  training photos and are candidates for a "not supported" label.

Details and provenance: [`reports/final_model_results.md`](reports/final_model_results.md).

---

## Deviations from the project proposal

The original proposal (Milestone 1 scope, October 2026) described a PlantVillage-only,
38-class, 14-crop classifier built from fine-tuned ImageNet CNNs. The built system
differs on purpose, because PlantVillage's lab photos did not carry over to field photos.

| Proposal | What was built |
|---|---|
| PlantVillage only, 38 classes, 14 crops | PlantVillage plus PlantDoc and PlantSeg for training and testing (PlantWild as an exploratory benchmark in earlier runs): 53 crop+disease classes across 12 crops, 12 disease heads. 56 disease classes are live; the two beyond that pool are Squash's, added by a separate retrain on 8 December rather than drawn from PlantVillage, PlantDoc or PlantSeg. The 7 classes with under 80 training photos are candidates for "not supported". |
| Fine-tuned ResNet, EfficientNet, MobileNetV3, ConvNeXt | Milestone 2 used MobileNetV3Large (98.6% lab benchmark). The final model uses frozen CLIP, DINOv2 (with LoRA) and SigLIP encoders with a crop router and per-crop heads. |
| Grad-CAM heatmaps in the UI | Not produced: the encoders are frozen, so there is no useful gradient path to the input. An occlusion-heatmap notebook cell was written as a possible substitute; it has not been run, measured, or connected to the app. |
| Temperature scaling, ECE, reliability diagrams | Not done. Fixed confidence thresholds are used instead (0.35 crop, 0.70 disease). |
| ONNX export, INT8 quantization, CPU benchmark | Not done. The service runs the PyTorch model on CPU. |
| Azure ML registry plus Container Apps | Azure Container Apps only. Weights are kept in a private Hugging Face repo. |
| MLflow registry, DVC, full CI | Planned. CI compiles the API and runs a health probe only. |
| Drift monitoring (PSI/KS), Azure Monitor alerts, retraining triggers | Planned. `/api/feedback` writes to the service log only. |
| Background-robustness tests (corner mask, background replacement) | Not run on the final model. Field validation on PlantDoc and PlantSeg is reported above. |

---

## How it works

```
leaf photo
   │
   ▼
CLIP-L/336 + DINOv2-L (LoRA) + SigLIP-384   frozen encoders
   │
   ▼
crop router (12 crops)
   │
   ▼
disease head of that crop (12 heads)
   │
   ▼
most likely condition, or "not sure" (the API returns the top three ranked)
```

- Crop confidence below 0.35: the photo is reported as not diagnosed instead of
  running a disease head on a guess.
- Top disease confidence below 0.70: the answer is flagged `uncertain`.
- Grad-CAM is not produced: the encoders are frozen, so there is no useful gradient
  path to the input.

---

## Milestones and notebooks

Project files for each milestone are in the team Google Drive folder "AI Crop Doctor" (Milestone 1 to 5). Kaggle notebooks (team account `mohamedmohamed778`):

| Milestone | Notebook | Link |
|---|---|---|
| 2 | Crop classifier (14 crops, frozen CLIP + DINOv2) | https://www.kaggle.com/code/mohamedmohamed778/clip-crop-class |
| 2 | Crop router + disease heads | https://www.kaggle.com/code/mohamedmohamed778/one-step-befor-final |
| 2 | Full final run with imbalance handling (source of the earlier model) | https://www.kaggle.com/code/mohamedmohamed778/final-omar |
| 3 | Final: Tomato head expansion | https://www.kaggle.com/code/mohamedmohamed778/final |

The final presentation is in `docs/`. The Streamlit demo lists all 12 crops and 56 disease classes the live model supports.

## Repository layout

```
.
├── .github/workflows/         ci.yml (compile the API, run the health probe)
├── azure/                     the FastAPI service that is deployed
│   ├── main.py                API: /api/health, /api/predict, /api/feedback
│   ├── requirements.txt
│   ├── Dockerfile
│   ├── deploy_azure.sh        Azure Container Apps deployment script
│   ├── DEPLOY.md              Step-by-step deployment guide
│   └── .env.example
├── streamlit_app/             the live demo, calls the Azure API
│   ├── app.py, advice.py
│   ├── i18n.js
│   ├── samples/               11 PlantVillage sample photos (.b64) and samples.json
│   └── requirements.txt
├── notebooks/                 milestone notebooks, plus head-expansion-retrain/ cell files
├── data/raw/README.md         where to download the datasets (images are not committed)
├── LICENSE                    MIT
├── docs/
│   ├── AI_Crop_Doctor_Final_Presentation.pptx   Final graduation presentation
│   ├── Kaggle_Notebooks_M2.md                   Milestone 2 Kaggle notebook links
│   ├── Kaggle_Notebooks_M3.md                   Milestone 3 Kaggle notebook links
│   └── screenshots/                             app screenshots
└── reports/
    ├── m2_final_report.json
    ├── test_classification_report.csv
    ├── test_per_crop_metrics.csv
    └── final_model_results.md
```

---

## API

### `GET /api/health`
Readiness, whether weights are loaded, and the list of supported crops.

### `POST /api/predict`
Multipart form upload, field `file` (JPEG, PNG or WebP, up to 10 MB). Optional field
`known_crop`.

```json
{
  "request_id": "7f8b91cd-4011-4b2a-892f-bfae0dc8b3b1",
  "model_version": "final-omar-v7-balanced_sampling",
  "latency_ms": 780,
  "uncertain": false,
  "predicted_crop": "Tomato",
  "crop_confidence": 0.9854,
  "routed_crop": "Tomato",
  "predictions": [
    {"class_id": 1, "label": "Tomato___Late_blight", "confidence": 0.8924},
    {"class_id": 0, "label": "Tomato___Early_blight", "confidence": 0.0811},
    {"class_id": 2, "label": "Tomato___healthy", "confidence": 0.0265}
  ],
  "status": "ok",
  "note": null,
  "preprocess": {
    "input": {"width": 1200, "height": 1600, "mode": "RGB"},
    "steps": [
      {"id": "decode", "label": "RGB decode and EXIF orientation", "detail": "1200x1600 RGB"},
      {"id": "clip_resize", "label": "CLIP bicubic resize", "detail": "336x336"}
    ]
  },
  "gradcam": null
}
```

### `POST /api/feedback`
Accepts a "was this correct?" payload. It is written to the service log only.

---

## Run locally

```bash
git clone https://github.com/omarwalied177/Ai-crop-detector.git
cd Ai-crop-detector

python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate

pip install torch --index-url https://download.pytorch.org/whl/cpu
pip install -r azure/requirements.txt

python -m uvicorn azure.main:app --host 127.0.0.1 --port 8000
```

Open http://127.0.0.1:8000. Without model weights the service starts in demo mode
(deterministic dummy predictions) so the UI and the API contract can be tested.

Model files are not in the repository. Download the weights from the private Hugging
Face repo `omarwalied/ai-crop-doctor-weights-v3`, the same weights the live service
runs, and point `MODEL_DIR` at them. See [`azure/DEPLOY.md`](azure/DEPLOY.md).

---

## Deployment status

| Target | State |
|---|---|
| Streamlit demo | Live at https://ai-crop-doctor-omar.streamlit.app/, connected to the Azure API. |
| Azure Container Apps | Live (France Central), scale to zero, 2 vCPU / 4 GiB, CPU only. About 25 to 30 s per photo when warm; the first request after idle can take a few minutes. |
| Hugging Face Space | Not possible on the free plan: Gradio and Docker Spaces need a paid plan. |

The Azure service serves the heads from `omarwalied/ai-crop-doctor-weights-v3` (56 disease classes, answer threshold 0.70; model version string `final-omar-v7-balanced_sampling`). The previous weights stay in `omarwalied/ai-crop-doctor-weights-v2`; setting the Container App's `WEIGHTS_REPO` back to `...-v2` returns the service to the model as it was before 7 December. The service downloads the weights repo when the container starts, so a change in the repo takes effect at the next restart, not immediately.

---

## Model history: why the older documents mention two model families

- **Milestone 2 (October 2026):** MobileNetV3Large, 38 classes, 98.6% on a held-out
  PlantVillage-style split at 128x128. This was a lab benchmark built to satisfy the
  milestone, not field performance, and it is kept in the Drive milestone folder.
- **Milestones 3-5 (October-November 2026):** the frozen-encoder design, first with
  CLIP + DINOv2 only. The Milestone 5 deck reports that run: PlantWild 85.1%,
  PlantDoc 80.6%, PlantVillage 99.6%.
- **Final (28 November 2026):** the same design with SigLIP added and a LoRA adapter
  on DINOv2, trained with balanced sampling. This is the model in the table above and
  the one the deployment targets.

The earlier numbers were not wrong for the model they measured. They are simply older.
