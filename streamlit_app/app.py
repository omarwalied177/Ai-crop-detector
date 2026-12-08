"""AI Crop Doctor - Streamlit front end (draft 2).
Look and strings come from web/ (css/styles.css palette, js/i18n.js EN/AR text).
Predictions: FastAPI service (azure/main.py) when API_URL is set, else a labelled demo mode.
Grad-CAM: not produced by the current model bundle, so a labelled placeholder is shown."""
import os, re, json, hashlib, pathlib
import streamlit as st

HERE = pathlib.Path(__file__).parent
API_URL = os.environ.get("API_URL", "https://cropdoctor-api.happyflower-321b24d3.francecentral.azurecontainerapps.io").rstrip("/")
THRESHOLD = 0.70
st.set_page_config(page_title="AI Crop Doctor", page_icon="🌿", layout="centered")

import sys
sys.path.insert(0, str(HERE))
from advice import advice_for, CONSULT


@st.cache_data
def load_i18n():
    src = (HERE / "i18n.js").read_text(encoding="utf-8")
    a = src.index("ar: {")
    out = {}
    for lang, block in (("en", src[:a]), ("ar", src[a:])):
        out[lang] = dict(re.findall(r'\b(\w+)\s*:\s*"((?:[^"\\]|\\.)*)"', block))
    return out
T = load_i18n()

# All classes the final model supports (balanced-sampling run, final-omar v7, squash head added 8 December 2026):
# 12 crops, 12 disease heads, 56 disease classes. Source: class_lists.json of the deployed weights.
DIAGNOSED = {
    "Apple": ["Apple scab", "Black rot", "Mosaic virus", "Rust", "Healthy"],
    "Blueberry": ["Anthracnose", "Botrytis blight", "Mummy berry", "Rust", "Scorch", "Healthy"],
    "Cherry": ["Leaf spot", "Powdery mildew", "Healthy"],
    "Corn (maize)": ["Gray leaf spot", "Common rust", "Northern leaf blight", "Smut", "Healthy"],
    "Grape": ["Black rot", "Downy mildew", "Leaf spot", "Leafroll disease", "Healthy"],
    "Peach": ["Brown rot", "Leaf curl", "Scab", "Healthy"],
    "Potato": ["Early blight", "Late blight", "Healthy"],
    "Raspberry": ["Fire blight", "Gray mold", "Leaf spot", "Yellow rust", "Healthy"],
    "Soybean": ["Bacterial blight", "Brown spot", "Downy mildew", "Frog eye leaf spot", "Mosaic", "Rust", "Healthy"],
    "Squash": ["Powdery mildew", "Healthy"],
    "Strawberry": ["Anthracnose", "Leaf scorch", "Healthy"],
    "Tomato": ["Bacterial spot", "Early blight", "Late blight", "Leaf mold", "Mosaic virus", "Septoria leaf spot", "Yellow leaf curl virus", "Healthy"],
}
RECOGNIZED = []
LABELS = ["Tomato - Early blight", "Corn - Common rust", "Potato - Late blight", "Apple - Healthy"]


def icon(name, size=18):
    P = {
     "leaf": '<path d="M9 23c0-10 6-15 16-15 0 11-6 16-16 16m0 0 9-9"/>',
     "bolt": '<path d="M13 2 4 14h7l-1 8 9-12h-7z"/>',
     "flask": '<path d="M9 3h6M10 3v6L4.5 19a2 2 0 0 0 1.8 3h11.4a2 2 0 0 0 1.8-3L14 9V3"/><path d="M7.5 15h9"/>',
     "globe": '<circle cx="12" cy="12" r="10"/><path d="M2 12h20M12 2a15.3 15.3 0 0 1 4 10 15.3 15.3 0 0 1-4 10 15.3 15.3 0 0 1-4-10 15.3 15.3 0 0 1 4-10z"/>',
     "image": '<rect x="3" y="3" width="18" height="18" rx="2"/><circle cx="8.5" cy="8.5" r="1.5"/><path d="m21 15-5-5L5 21"/>',
    }
    vb = "0 0 32 32" if name == "leaf" else "0 0 24 24"
    return (f'<svg width="{size}" height="{size}" viewBox="{vb}" fill="none" stroke="currentColor" stroke-width="2" '
            f'stroke-linecap="round" stroke-linejoin="round" style="vertical-align:-3px;flex-shrink:0">{P[name]}</svg>')

top = st.columns([6, 2, 2])
ar = top[1].toggle("العربية", value=False)
dark = top[2].toggle("داكن" if ar else "Dark", value=False)
L = T["ar" if ar else "en"]
def t(k, **kw):
    v = L.get(k) or T["en"].get(k, k)
    return v.replace("{mb}", str(kw.get("mb", 10)))

V = dict(paper="#0c1812", surface="#132a1e", ink="#ecfdf5", muted="#86efac", line="#22523b", tint="#1c3e2d") if dark else \
    dict(paper="#f4f8f5", surface="#ffffff", ink="#064e3b", muted="#4b6b5b", line="#bbf7d0", tint="#ecfdf5")
direction = "rtl" if ar else "ltr"

st.markdown(f"""
<style>
@import url('https://fonts.googleapis.com/css2?family=IBM+Plex+Sans+Arabic:wght@400;500;600;700&family=Readex+Pro:wght@400;500;600;700&display=swap');
:root{{--paper:{V['paper']};--surface:{V['surface']};--ink:{V['ink']};--muted:{V['muted']};--line:{V['line']};--tint:{V['tint']};--leaf:#16a34a;--leaf-deep:#15803d;}}
html,body,.stApp,[class*="css"],p,span,div,label{{font-family:"IBM Plex Sans Arabic","IBM Plex Sans",system-ui,sans-serif;}}
.stApp{{background:var(--paper);color:var(--ink);}}
.block-container{{max-width:920px;padding-top:1rem !important;padding-bottom:3rem;direction:{direction};}}
#MainMenu,footer,header[data-testid="stHeader"]{{visibility:hidden;height:0;}}
.stMarkdown,.stMarkdown p,label,[data-testid="stToggle"] p{{color:var(--ink);}}
.brandrow{{display:flex;align-items:center;gap:12px;border-bottom:1px solid var(--line);padding:6px 0 14px;margin-bottom:22px}}
.logo{{width:32px;height:32px;border-radius:8px;background:var(--leaf-deep);display:grid;place-items:center;color:#fff;font-size:1.1rem}}
.brand-name{{font-family:"Readex Pro",sans-serif;font-weight:700;font-size:1.25rem;color:var(--ink)}}
.brand-badge{{background:var(--tint);border:1px solid var(--line);color:var(--leaf-deep);font-weight:600;font-size:.72rem;padding:4px 10px;border-radius:999px}}
h1.hero{{font-family:"Readex Pro","IBM Plex Sans Arabic",sans-serif;font-weight:700;font-size:2.5rem;line-height:1.2;color:var(--ink);margin:8px 0 14px}}
p.lede{{font-size:1.05rem;line-height:1.7;color:var(--muted);max-width:640px}}
.pills{{display:flex;flex-wrap:wrap;gap:10px;margin:18px 0 26px}}
.pill{{background:var(--surface);border:1px solid var(--line);border-radius:999px;padding:7px 14px;font-weight:600;font-size:.85rem;color:var(--ink)}}
.steps{{display:inline-flex;gap:26px;background:var(--surface);border:1px solid var(--line);border-radius:999px;padding:8px 14px;margin-bottom:18px}}
.step{{display:flex;align-items:center;gap:8px;font-weight:600;font-size:.9rem;color:var(--muted)}}
.dot{{width:28px;height:28px;border-radius:50%;border:1.5px solid var(--line);display:grid;place-items:center;font-size:.8rem}}
.step.cur{{color:var(--ink)}} .step.cur .dot{{background:var(--leaf);border-color:var(--leaf);color:#fff}}
.dz-top{{text-align:center;margin-top:6px}}
.dz-icon{{color:var(--leaf-deep);width:68px;height:68px;border-radius:50%;background:var(--tint);display:grid;place-items:center;margin:0 auto 6px;font-size:1.9rem}}
.dz-title{{font-family:"Readex Pro","IBM Plex Sans Arabic",sans-serif;font-weight:700;font-size:1.35rem;color:var(--ink);margin:0}}
.dz-hint{{text-align:center;color:var(--muted);font-size:.85rem;margin:6px 0 10px}}
[data-testid="stFileUploaderDropzone"]{{align-items:center !important;justify-content:center !important;background:var(--surface);border:2px dashed var(--line);border-radius:18px;padding:22px;flex-direction:column;justify-content:center;gap:6px}}
[data-testid="stFileUploaderDropzoneInstructions"]{{display:none}}
[data-testid="stFileUploaderDropzone"] button{{font-size:0;background:linear-gradient(135deg,#16a34a,#15803d);border:none;border-radius:12px;padding:.8rem 2rem;box-shadow:0 4px 14px rgba(21,128,61,.3)}}
[data-testid="stFileUploaderDropzone"] button *{{display:none}}
[data-testid="stFileUploaderDropzone"] button::after{{content:"{t('btn_choose')}";font-size:1.05rem;font-weight:700;color:#fff}}
.stButton>button{{background:linear-gradient(135deg,#16a34a,#15803d);color:#fff;border:none;border-radius:12px;font-weight:700}}
.card{{background:var(--surface);border:1.5px solid var(--line);border-radius:18px;padding:16px 20px;box-shadow:0 4px 16px rgba(6,78,59,.08)}}
h3.sec{{font-family:"Readex Pro","IBM Plex Sans Arabic",sans-serif;font-weight:700;color:var(--ink);margin:30px 0 12px}}
.grid{{display:grid;grid-template-columns:repeat(auto-fit,minmax(190px,1fr));gap:12px}}
.tip,.how{{background:var(--surface);border:1px solid var(--line);border-radius:18px;padding:14px 16px;font-size:.88rem;color:var(--muted)}}
.tip b,.how b{{display:block;color:var(--ink);font-size:.95rem;margin-bottom:3px}}
.num{{width:30px;height:30px;border-radius:50%;border:2px solid var(--leaf);display:grid;place-items:center;font-weight:700;color:var(--leaf);margin-bottom:8px}}
.res-title{{font-family:"Readex Pro",sans-serif;font-weight:700;font-size:1.5rem;color:var(--ink)}}
.bar{{height:10px;background:var(--tint);border-radius:999px;overflow:hidden;margin:4px 0 12px}}
.bar>div{{height:100%;background:linear-gradient(90deg,#22c55e,#15803d)}}
.warn,.demo{{background:#fef3c7;border:1.5px solid #f59e0b;color:#78350f;border-radius:12px;padding:10px 14px;font-weight:600;font-size:.88rem;margin-bottom:10px}}
.cls{{display:flex;flex-wrap:wrap;gap:6px;margin-top:6px}}
.chip{{background:var(--tint);border:1px solid var(--line);border-radius:999px;padding:3px 10px;font-size:.8rem;color:var(--ink)}}
.chip.muted{{opacity:.7}}
.unsure{{background:#fee2e2;border:2px solid #dc2626;color:#991b1b;border-radius:14px;padding:14px 18px;font-weight:700;font-size:1rem;margin-bottom:10px}}
.prog{{background:var(--surface);border:1.5px solid var(--line);border-radius:18px;padding:18px 20px;box-shadow:0 4px 16px rgba(6,78,59,.08)}}
.prog-t{{display:flex;align-items:center;gap:10px;font-weight:700;font-size:1.05rem;color:var(--ink);margin-bottom:12px}}
.prog-t svg{{animation:pulse 1.2s ease-in-out infinite}}
@keyframes pulse{{0%,100%{{transform:scale(1)}}50%{{transform:scale(1.25)}}}}
.prog-bar{{height:18px;background:var(--tint);border-radius:999px;overflow:hidden;border:1px solid var(--line)}}
.prog-bar>div{{height:100%;border-radius:999px;background:repeating-linear-gradient(45deg,#22c55e 0 12px,#16a34a 12px 24px);background-size:34px 34px;animation:stripes 1s linear infinite;transition:width .4s ease}}
@keyframes stripes{{to{{background-position:34px 0}}}}
.prog-s{{display:flex;justify-content:space-between;margin-top:8px;font-size:.8rem;color:var(--muted);font-weight:600}}
.prog-s .on{{color:var(--leaf-deep)}}
.prog-n{{margin-top:10px;font-size:.82rem;color:var(--muted)}}
.adv{{background:var(--surface);border:1.5px solid var(--line);border-left:6px solid var(--leaf);border-radius:18px;padding:18px 22px;box-shadow:0 4px 16px rgba(6,78,59,.08);margin-top:12px}}
.adv-h{{display:flex;align-items:center;gap:10px;font-family:"Readex Pro",sans-serif;font-weight:700;font-size:1.15rem;color:var(--leaf-deep);margin-bottom:10px}}
.adv-h span.ic{{width:34px;height:34px;border-radius:50%;background:var(--tint);display:grid;place-items:center}}
.adv ul{{list-style:none;margin:0 0 12px;padding:0}}
.adv li{{position:relative;padding:8px 0 8px 30px;border-bottom:1px solid var(--line);color:var(--ink);font-size:.95rem;line-height:1.5}}
.adv li:last-child{{border-bottom:none}}
.adv li::before{{content:"\\2713";position:absolute;left:0;top:8px;width:22px;height:22px;border-radius:50%;background:var(--leaf);color:#fff;font-size:.8rem;font-weight:700;display:grid;place-items:center}}
.adv-src{{display:inline-block;background:var(--tint);border:1px solid var(--line);border-radius:999px;padding:4px 12px;font-size:.78rem;margin-bottom:10px}}
.adv-src a{{color:var(--leaf-deep);font-weight:600;text-decoration:none}}
.consult{{background:#fef3c7;border:1.5px solid #f59e0b;color:#78350f;border-radius:12px;padding:10px 14px;font-size:.85rem;font-weight:600;line-height:1.5}}
[class*="st-key-th_"] img{{border-radius:12px;transition:transform .18s ease,box-shadow .18s ease;cursor:pointer;border:2px solid var(--line)}}
[class*="st-key-th_"] img:hover{{transform:translateY(-3px) scale(1.04);box-shadow:0 8px 20px rgba(6,78,59,.25);border-color:var(--leaf)}}
.stButton>button:hover{{filter:brightness(1.08);transform:translateY(-1px)}}
[class*="st-key-s_"] button{{background:#334155;color:#fff;border:none}}
[class*="st-key-s_"] button p{{color:#fff}}
[class*="st-key-s_"] button:hover{{background:linear-gradient(135deg,#22c55e,#16a34a);color:#fff}}
.notes{{background:var(--surface);border:1.5px solid var(--line);border-radius:14px;padding:10px 16px;margin-bottom:12px;font-size:.88rem;color:var(--ink);font-weight:600;line-height:1.7}}
.st-key-cancel_photo button{{background:#fff;color:#b91c1c;border:2px solid #dc2626}}
.gc{{border:1.5px dashed var(--line);border-radius:12px;padding:12px;color:var(--muted);font-size:.85rem;margin-top:10px}}
</style>
""", unsafe_allow_html=True)

st.markdown(f'<div class="brandrow"><span class="logo">{icon("leaf",20)}</span><span class="brand-name">{t("app_name")}</span>'
            f'<span class="brand-badge">{t("hero_badge")}</span></div>'
            f'<h1 class="hero">{t("hero_title")}</h1><p class="lede">{t("hero_sub")}</p>'
            f'<div class="pills"><span class="pill">{icon("leaf")} {"١٢ محصولًا" if ar else "12 crops"}</span><span class="pill">{icon("bolt")} Instant AI Analysis</span>'
            f'<span class="pill">{icon("flask")} Explainable (Grad-CAM planned)</span><span class="pill">{icon("globe")} English &amp; العربية</span></div>',
            unsafe_allow_html=True)

import threading, time as _time
_RESULTS = {}   # sha256 of photo bytes -> raw API json (shared across sessions, in memory)

def _call_api_raw(data: bytes, name: str):
    import requests
    last = None
    for _ in range(8):
        try:
            r = requests.post(f"{API_URL}/api/predict", files={"file": (name, data)}, timeout=180)
            r.raise_for_status()
            return r.json()
        except Exception as e:
            last = e; _time.sleep(15)
    raise last

def _progress_html(el):
    pct = min(95, 95 * (1 - 2.718 ** (-el / 22)))
    if el < 4: msg, cur = "Uploading your photo...", 0
    elif el < 25: msg, cur = "Analysing the leaf...", 1
    else: msg, cur = "The model server was asleep and is waking up. This can take a few minutes. Please keep this page open.", 1
    st_ = "".join(f'<span class="{"on" if i <= cur else ""}">{n}</span>' for i, n in enumerate(["1. Upload", "2. Analyse", "3. Result"]))
    return (f'<div class="prog"><div class="prog-t">{icon("leaf",22)} {msg}</div>'
            f'<div class="prog-bar"><div style="width:{pct:.0f}%"></div></div>'
            f'<div class="prog-s">{st_}</div></div>')

def predict(data: bytes, name: str):
    if API_URL:
        key = hashlib.sha256(data).hexdigest()
        if key not in _RESULTS:
            box = {}
            def work():
                try: box["r"] = _call_api_raw(data, name)
                except Exception as e: box["e"] = e
            th = threading.Thread(target=work, daemon=True); th.start()
            ph = st.empty(); t0 = _time.time()
            while th.is_alive():
                ph.markdown(_progress_html(_time.time() - t0), unsafe_allow_html=True)
                _time.sleep(0.4)
            ph.empty()
            if "e" in box:
                raise box["e"]
            _RESULTS[key] = box["r"]
        raw = _RESULTS[key]
        preds = raw.get("predictions") or raw.get("top3") or raw.get("results")
        return [(p.get("label"), float(p.get("confidence", 0))) for p in preds[:3]], False
    h = int(hashlib.sha256(data).hexdigest(), 16)
    a = LABELS[h % 4]; rest = [l for l in LABELS if l != a]
    return [], True

steps_ph = st.empty()
dz_ph = st.empty()
st.session_state.setdefault("upk", 0)
photo = st.file_uploader("photo", type=["jpg", "jpeg", "png", "webp"], label_visibility="collapsed", key=f"up_{st.session_state['upk']}")
if photo:
    # photo is loaded: hide the upload box; only a Cancel button is offered
    st.markdown('<style>[data-testid="stFileUploader"]{display:none}</style>', unsafe_allow_html=True)
else:
    dz_ph.markdown(f'<div class="dz-top"><div class="dz-icon">{icon("leaf",34)}</div><p class="dz-title">{t("dz_title")}</p></div>'
                   f'<p class="dz-hint">{t("dz_hint", mb=10)}</p>', unsafe_allow_html=True)

@st.dialog("Remove this photo?")
def confirm_remove(next_sample=None):
    st.write("You are about to remove the photo you uploaded." + (" The sample photo will be analysed instead." if next_sample else " You can upload another one afterwards."))
    c_yes, c_no = st.columns(2)
    if c_yes.button("Yes, remove it", use_container_width=True, key="dlg_yes"):
        st.session_state["upk"] += 1
        st.session_state.pop("sample", None)
        if next_sample:
            st.session_state["sample"] = next_sample
            st.session_state["scroll_up"] = True
        st.rerun()
    if c_no.button("Keep it", use_container_width=True, key="dlg_no"):
        st.rerun()

if photo:
    if st.button("Cancel photo", key="cancel_photo", use_container_width=True):
        confirm_remove()
cur = 3 if (photo or st.session_state.get("sample")) else 1
steps = "".join(f'<span class="step {"cur" if i == cur else ""}"><span class="dot">{i}</span>{t(k)}</span>'
                for i, k in [(1, "step_photo"), (2, "step_analyse"), (3, "step_result")])
steps_ph.markdown(f'<div class="steps">{steps}</div>', unsafe_allow_html=True)

import base64
def load_sample(key):
    jpg = HERE / "samples" / f"{key}.jpg"
    if jpg.exists():
        return jpg.read_bytes()
    return base64.b64decode((HERE / "samples" / f"{key}.b64").read_text())
SAMPLES = json.loads((HERE / "samples" / "samples.json").read_text()) if (HERE / "samples" / "samples.json").exists() else {}
chosen = None
if photo:
    st.session_state.pop("sample", None)
elif st.session_state.get("sample") in SAMPLES:
    chosen = st.session_state["sample"]

st.markdown('<div id="result-anchor"></div>', unsafe_allow_html=True)
if photo or chosen:
    data = photo.getvalue() if photo else load_sample(chosen)
    c1, c2 = st.columns(2)
    c1.image(data, use_container_width=True)
    preds, demo = predict(data, photo.name if photo else chosen + ".jpg")
    with c2:
        if demo:
            st.markdown('<div class="demo">No model is connected to this draft, so no diagnosis is shown. Set API_URL to the FastAPI service to get real predictions.</div>', unsafe_allow_html=True)
            st.markdown('<div class="card"><div class="gc" style="margin:0">Grad-CAM: not available for the current model (frozen CLIP + DINOv2 features, no CNN gradient path). No heatmap is being faked.</div></div>', unsafe_allow_html=True)
        else:
            if preds[0][1] < THRESHOLD:
                st.markdown('<div class="unsure">Not sure, please retake this photo: one leaf, natural light, plain background.</div>', unsafe_allow_html=True)
            else:
                name = preds[0][0].replace("___", " - ").replace("_", " ")
                st.markdown(f'<div class="card"><div class="res-title">{name}</div></div>', unsafe_allow_html=True)
            if preds[0][1] >= THRESHOLD:
                adv = advice_for(preds[0][0])
                if adv:
                    bullets, src_name, src_url = adv
                    ah = f'<div class="adv"><div class="adv-h"><span class="ic">{icon("leaf",18)}</span>What you can do</div><ul>' + "".join(f"<li>{b}</li>" for b in bullets) + "</ul>"
                    if src_url:
                        ah += f'<div class="adv-src">Source: <a href="{src_url}" target="_blank">{src_name}</a></div>'
                    ah += f'<div class="consult">&#9888; {CONSULT}</div></div>'
                    st.markdown(ah, unsafe_allow_html=True)
                else:
                    st.markdown(f'<div class="adv"><div class="adv-h"><span class="ic">{icon("leaf",18)}</span>What you can do</div>No sourced advice is listed yet for this condition.<div class="consult" style="margin-top:10px">&#9888; {CONSULT}</div></div>', unsafe_allow_html=True)

st.markdown(f'<h3 class="sec">{icon("image",22)} Try a sample photo</h3>'
            '<div class="notes"><div>&#9888; The model can make mistakes. Do not rely on a single result.</div>'
            '<div>&#10003; Lab images are preferred: one leaf, natural light, plain background.</div></div>', unsafe_allow_html=True)
cols = st.columns(6)
for i, (k, m) in enumerate(SAMPLES.items()):
    name = m["label"].replace("___", " - ").replace("_", " ").replace("(maize)", "").replace("  ", " ").strip()
    with cols[i % 6]:
        with st.container(key="th_" + k):
            st.image(load_sample(k), use_container_width=True)
        if st.button(name, key="s_" + k, use_container_width=True, help="True label: " + m["label"].replace("___", " - ").replace("_", " ")):
            if photo:
                confirm_remove(k)
            else:
                st.session_state["sample"] = k
                st.session_state["scroll_up"] = True
                st.rerun()
if st.session_state.pop("scroll_up", False):
    try:
        import streamlit.components.v1 as components
        components.html("<script>const d=window.parent.document.getElementById('result-anchor');if(d){d.scrollIntoView({behavior:'smooth',block:'start'});}</script>", height=0)
    except Exception:
        pass  # scrolling is only a convenience

st.markdown(f'<h3 class="sec">{t("tips_title")}</h3><div class="grid">'
            + "".join(f'<div class="tip"><b>{t(a)}</b>{t(b)}</div>' for a, b in
                      [("tip_single_title", "tip_1"), ("tip_light_title", "tip_2"), ("tip_focus_title", "tip_3"), ("tip_bg_title", "tip_4")])
            + '</div>', unsafe_allow_html=True)
st.markdown(f'<h3 class="sec">{t("how_title")}</h3><div class="grid">'
            + "".join(f'<div class="how"><div class="num">{i}</div><b>{t(a)}</b>{t(b)}</div>' for i, (a, b) in
                      enumerate([("how_1_t", "how_1_d"), ("how_2_t", "how_2_d"), ("how_3_t", "how_3_d")], 1))
            + '</div>', unsafe_allow_html=True)

chips = "".join(f'<div style="margin-top:10px"><b>{c}</b><div class="cls">' + "".join(f'<span class="chip">{d}</span>' for d in ds) + '</div></div>' for c, ds in DIAGNOSED.items())
rec = "".join(f'<span class="chip muted">{c}</span>' for c in RECOGNIZED)
rec_block = f'<div style="margin-top:14px"><b>Crop recognized, no disease head</b><div class="cls">{rec}</div></div>' if RECOGNIZED else ""
st.markdown('<h3 class="sec">Supported classes</h3><div class="card">The model covers 12 crops and 56 disease classes. Conditions per crop:'
            f'{chips}{rec_block}'
            '<p style="color:var(--muted);font-size:.8rem;margin-top:12px">Source: class list of the deployed final model (12 crops, 12 disease heads, 56 classes). Weak classes with few training photos may show a low-confidence warning.</p></div>', unsafe_allow_html=True)
