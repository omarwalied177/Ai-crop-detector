# Milestone 2 — Kaggle notebooks (model development)

These notebooks are the model development work behind this milestone (run on the team Kaggle account mohamedmohamed778):

1. **Crop classifier (Stage 1, 14 crops)** — frozen CLIP ViT-L/14@336 + DINOv2-large features, 99.99% crop-identification accuracy on the PlantVillage test split (this stage names the crop only, not the disease).
   https://www.kaggle.com/code/mohamedmohamed778/clip-crop-class

2. **Crop router + per-crop disease heads (Stage 2)** — 12-crop router with specialist disease heads per crop.
   https://www.kaggle.com/code/mohamedmohamed778/one-step-befor-final

3. **Full final run with imbalance handling (the long run)** — Stage 3 rerun comparing 4 class-balance recipes (balanced sampling, class weights, none, previous v6); the run the deployed encoders and LoRA adapter come from (balanced sampling, 53-class training pool, 12 crops). The deployed bundle has 12 disease heads and 56 classes after the December head retrains.
   https://www.kaggle.com/code/mohamedmohamed778/final-omar
