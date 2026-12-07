# M4 retrain (1/5): load the v9 recipe state + the new field-photo features
import os, re, json, glob, math, random, time
from pathlib import Path
import numpy as np, pandas as pd, torch
from torch import nn
from torch.nn import functional as F
pd.set_option("display.width", 250); pd.set_option("display.max_columns", 80)
SEED = 7; random.seed(SEED); np.random.seed(SEED); torch.manual_seed(SEED)
W = Path(glob.glob("/kaggle/input/**/balsample/config.json", recursive=True)[0]).parent
CFG = json.loads((W / "config.json").read_text()); CL = json.loads((W / "class_lists.json").read_text())
def make_head(d, k, c): return nn.Sequential(nn.Dropout(c["in_drop"]), nn.Linear(d, c["hidden"]), nn.GELU(), nn.Dropout(c["drop2"]), nn.Linear(c["hidden"], k))
def load_ck(p, names):
    ck = torch.load(p, map_location="cpu", weights_only=False); h = make_head(int(ck["D"]), int(ck["K"]), ck["cfg"]); h.load_state_dict(ck["state"]); h.eval()
    return dict(m=h, mu=ck["mu"].float().numpy(), sd=ck["sd"].float().numpy(), names=list(names))
base = {c: load_ck(W / "heads" / fn, CL["diseases"][c]) for c, fn in CFG["heads"].items()}
heads = dict(base)
v9 = sorted(glob.glob("/kaggle/input/**/heads_m3_candidate", recursive=True))
print("v9 head dir:", v9, flush=True)
if v9:
    for p in sorted(Path(v9[0]).glob("*.pt")):
        for c in base:
            fn = c.replace("_(maize)", "maize").replace("_(including_sour)", "includingsour").lower() + ".pt"
            if fn == p.name:
                ck = torch.load(p, map_location="cpu", weights_only=False)
                h = make_head(int(ck["D"]), int(ck["K"]), ck["cfg"]); h.load_state_dict(ck["state"]); h.eval()
                heads[c] = dict(m=h, mu=ck["mu"].float().numpy(), sd=ck["sd"].float().numpy(), names=list(ck["classes"]))
print("deployed heads:", {c: len(heads[c]["names"]) for c in sorted(heads)}, flush=True)
tok = lambda s: re.sub(r"[^a-z0-9]", "", str(s).lower())
def load_set(pat, rows):
    f = glob.glob("/kaggle/input/**/" + pat, recursive=True)[0]
    return np.load(f), pd.read_csv(os.path.join(os.path.dirname(f), rows))
X, E = load_set("fresh_feats.npy", "fresh_rows.csv")
Xp, Ep = load_set("fresh_ps_feats.npy", "fresh_ps_rows.csv")
A, P = load_set("pd_feats.npy", "pd_rows.csv")
print("PW", X.shape, "PS", Xp.shape, "PD", A.shape, P.split.value_counts().to_dict())
NEW_LABELS = {"apple black rot":"Apple___Black_rot","apple rust":"Apple___Rust","apple mosaic virus":"Apple___Mosaic_virus",
 "corn northern leaf blight":"Corn_(maize)___Northern_leaf_blight","corn smut":"Corn_(maize)___Smut","corn leaf":"Corn_(maize)___healthy",
 "tomato bacterial leaf spot":"Tomato___Bacterial_spot","tomato leaf mold":"Tomato___Leaf_mold","tomato mosaic virus":"Tomato___Mosaic_virus",
 "tomato septoria leaf spot":"Tomato___Septoria_leaf_spot","tomato yellow leaf curl virus":"Tomato___Yellow_leaf_curl_virus",
 "potato leaf":"Potato___healthy","squash leaf":"Squash___healthy","squash powdery mildew":"Squash___Powdery_mildew"}
CROPS = {"apple":"Apple","blueberry":"Blueberry","cherry":"Cherry_(including_sour)","corn":"Corn_(maize)","grape":"Grape","peach":"Peach","potato":"Potato","raspberry":"Raspberry","soybean":"Soybean","squash":"Squash","strawberry":"Strawberry","tomato":"Tomato"}
HEAD_NAMES = {c: list(CL["diseases"][c]) for c in CFG["heads"]}
def pw_map(lab):
    t = tok(lab); key = None
    for k in CROPS:
        if t.startswith(k) and (key is None or len(k) > len(key)): key = k
    if key is None: return None, None
    crop = CROPS[key]; dis = t[len(key):]
    if lab in NEW_LABELS: return crop, NEW_LABELS[lab]
    if crop in HEAD_NAMES:
        hl = [n.split("___")[-1] for n in HEAD_NAMES[crop]]; hlt = [tok(x) for x in hl]
        if dis in ("leaf","healthy","","plant","leaves"):
            if "healthy" in hl: return crop, crop + "___healthy"
        else:
            for i in sorted(range(len(hl)), key=lambda i: -len(hlt[i])):
                if dis and (dis in hlt[i] or hlt[i] in dis): return crop, crop + "___" + hl[i]
    return crop, None
pm = [pw_map(l) for l in E.label]; E["crop"] = [i[0] for i in pm]; E["cls"] = [i[1] for i in pm]
pm = [pw_map(l) for l in Ep.label]; Ep["crop"] = [i[0] for i in pm]; Ep["cls"] = [i[1] for i in pm]
print("PW mapped:", int(E.cls.notna().sum()), "of", len(E), "| PS mapped:", int(Ep.cls.notna().sum()), "of", len(Ep))
def load_np(tag):
    f = sorted(glob.glob("/kaggle/input/**/" + tag + "_feats.npy", recursive=True))
    r = sorted(glob.glob("/kaggle/input/**/" + tag + "_rows.csv", recursive=True))
    assert f and r, (tag, sorted(os.listdir("/kaggle/input")))
    print(" ", tag, f[0], flush=True)
    return np.load(f[0]), pd.read_csv(r[0])
V, R = load_np("pvps5")
keep = (R.ok != False).values; V = V[keep]; R = R[keep].reset_index(drop=True)
R["cls"] = R["label"]; R["crop"] = R.cls.str.split("___").str[0]
print("replay", V.shape, dict(R.source.value_counts()), flush=True)
print("INPUT INVENTORY:", flush=True)
print("  top:", sorted(os.listdir("/kaggle/input")), flush=True)
for pat in ("*_feats.npy", "*_rows.csv"):
    print("  ", pat, sorted(glob.glob("/kaggle/input/**/" + pat, recursive=True))[:20], flush=True)
mf = sorted(glob.glob("/kaggle/input/**/m4_feats.npy", recursive=True))
if mf:
    M = np.load(mf[0]); MR = pd.read_csv(os.path.join(os.path.dirname(mf[0]), "m4_rows.csv"))
    keep = (MR.ok != False).values; M = M[keep]; MR = MR[keep].reset_index(drop=True)
    MR["cls"] = MR["label"]; MR["crop"] = MR.cls.str.split("___").str[0]
    print("field feats", M.shape, dict(MR.source.value_counts()), flush=True)
    print(dict(MR[MR.source == "field"].cls.value_counts()), flush=True)
else:
    M = np.zeros((0, 2, 3968), dtype=np.float32); MR = pd.DataFrame(columns=["cls", "crop", "source", "label"])
    print("NO m4_feats.npy attached - field pool empty", flush=True)

cf = sorted(glob.glob("/kaggle/input/**/ccmt_feats.npy", recursive=True))
if cf:
    C = np.load(cf[0]); CR = pd.read_csv(os.path.join(os.path.dirname(cf[0]), "ccmt_rows.csv"))
    keep = (CR.ok != False).values; C = C[keep]; CR = CR[keep].reset_index(drop=True)
    CR["cls"] = CR["label"]; CR["crop"] = CR.cls.str.split("___").str[0]
    print("ccmt feats", C.shape, dict(CR.cls.value_counts()), flush=True)
    M = np.concatenate([M, C]); MR = pd.concat([MR, CR], ignore_index=True)
    print("field+ccmt pool", M.shape, dict(MR.source.value_counts()), flush=True)
else:
    print("NO ccmt_feats.npy attached - field pool unchanged", flush=True)
