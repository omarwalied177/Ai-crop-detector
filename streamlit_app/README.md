# AI Crop Doctor - Streamlit app (UI demo)

Streamlit front end that copies the look and the EN/AR text of `web/`.

- Run: `pip install -r requirements.txt && streamlit run app.py`
- Live: https://ai-crop-doctor-omar.streamlit.app/ (connected to the Azure API, so it
  returns real diagnoses)
- Predictions: set `API_URL` to the FastAPI service (`azure/main.py`, `POST
  /api/predict`). Without it the app shows no diagnosis. It never invents one.
- Grad-CAM: not available for the current model (frozen CLIP, DINOv2 and SigLIP
  features with trained heads), shown as a labelled placeholder.
- `samples/`: 11 PlantVillage lab photos (spMohanty/PlantVillage-Dataset) across 5 of
  the 12 crops (apple, corn, grape, potato, tomato), used by the "Try a sample photo"
  button. Demo only, not a test set; there is no squash sample.
- The `DIAGNOSED` list in `app.py` covers all 12 crops and matches `class_lists.json` of
  the deployed model, which has a disease head for every one of the 12 crops.
