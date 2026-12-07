# FINAL VALIDATION score - scored exactly once on untouched, never-encoded photos
import glob, os, re, json
from pathlib import Path
import numpy as np, pandas as pd, torch
from torch import nn
pd.set_option("display.width", 250); pd.set_option("display.max_columns", 80)
def make_head(d, k, c): return nn.Sequential(nn.Dropout(c["in_drop"]), nn.Linear(d, c["hidden"]), nn.GELU(), nn.Dropout(c["drop2"]), nn.Linear(c["hidden"], k))
def load_ck(p):
    ck = torch.load(p, map_location="cpu", weights_only=False)
    h = make_head(int(ck["D"]), int(ck["K"]), ck["cfg"]); h.load_state_dict(ck["state"]); h.eval()
    return dict(m=h, mu=ck["mu"].float().numpy(), sd=ck["sd"].float().numpy(), names=list(ck["classes"]))
norm = lambda s: re.sub(r"[^a-z0-9]", "", str(s).lower())
def head_file(d, crop):
    want = norm(crop.replace("_(maize)", "maize").replace("_(including_sour)", "includingsour"))
    fs = [p for p in Path(d).glob("*.pt") if norm(p.stem) == want]
    assert fs, (crop, want, sorted(p.name for p in Path(d).glob("*.pt")))
    return str(fs[0])
M3 = sorted(glob.glob("/kaggle/input/**/heads_m3_candidate", recursive=True))[0]
M4 = sorted(glob.glob("/kaggle/input/**/heads_m4", recursive=True))[0]
ADOPTED = {"Potato", "Squash"}   # gate verdict Dec 7 2026: Potato 0.0, Squash 0.0 adopted; Tomato -0.107 rejected
vf = sorted(glob.glob("/kaggle/input/**/val_feats.npy", recursive=True))[0]
V = np.load(vf); R = pd.read_csv(os.path.join(os.path.dirname(vf), "val_rows.csv"))
keep = (R.ok != False).values; V = V[keep]; R = R[keep].reset_index(drop=True)
R["crop"] = R.label.str.split("___").str[0]
print("FINAL VALIDATION set:", V.shape[0], "photos |", R.label.nunique(), "classes", flush=True)
print(dict(R.label.value_counts()), flush=True)
@torch.inference_mode()
def probs_of(ck, feats):
    m = ck["m"]; o = []
    mu = torch.tensor(ck["mu"], dtype=torch.float32); sd = torch.tensor(ck["sd"], dtype=torch.float32)
    for s in range(0, len(feats), 512):
        x = (torch.tensor(feats[s:s + 512].astype(np.float32)) - mu) / sd
        o.append(torch.softmax(m(x).mean(1), 1).numpy())
    return np.concatenate(o)
recs, miss = [], 0
for crop, sub in R.groupby("crop"):
    old = load_ck(head_file(M3, crop))
    new = load_ck(head_file(M4, crop)) if crop in ADOPTED else old
    idx = np.where(R.crop.values == crop)[0]
    for tag, ck in (("old", old), ("new", new)):
        nm = ck["names"]; y = R.label.values[idx]
        ok_rows = np.isin(y, nm); miss += int((~ok_rows).sum()) if tag == "old" else 0
        mk = idx[ok_rows]; Pr = probs_of(ck, V[mk]); top = Pr.argmax(1)
        for j, i in enumerate(mk):
            recs.append(dict(i=int(i), crop=crop, true=R.label.values[i], pred=nm[top[j]], conf=float(Pr[j, top[j]]), ok=bool(nm[top[j]] == R.label.values[i]), tag=tag))
D = pd.DataFrame(recs)
O = D[D.tag == "old"].set_index("i"); N = D[D.tag == "new"].set_index("i")
J = O[["crop", "true", "ok", "conf"]].rename(columns={"ok": "ok_old", "conf": "conf_old"}).join(N[["ok", "conf", "pred"]].rename(columns={"ok": "ok_new", "conf": "conf_new", "pred": "pred_new"}))
print("\nrows not scoreable against their head's class list:", miss, flush=True)
print("\n==== FINAL VALIDATION (untouched, never encoded, never used for any choice) ====", flush=True)
print("photos %d | deployed v9 heads: %d correct = %.4f | new heads: %d correct = %.4f | delta %+.4f" % (len(J), J.ok_old.sum(), J.ok_old.mean(), J.ok_new.sum(), J.ok_new.mean(), J.ok_new.mean() - J.ok_old.mean()), flush=True)
print("\nper crop:"); c = J.groupby("crop").ok_old.agg(["size", "sum", "mean"]); c["new_sum"] = J.groupby("crop").ok_new.sum(); c["new_mean"] = J.groupby("crop").ok_new.mean(); c["d"] = (c.new_mean - c["mean"]).round(4); print(c.round(4).to_string(), flush=True)
print("\nper class:"); pc = J.groupby("true").ok_old.agg(["size", "sum", "mean"]); pc["new_sum"] = J.groupby("true").ok_new.sum(); pc["new_mean"] = J.groupby("true").ok_new.mean(); pc["d"] = (pc.new_mean - pc["mean"]).round(4); print(pc.round(4).sort_values("new_mean").to_string(), flush=True)
print("\nchanged verdicts (new right / old wrong):", int((~J.ok_old & J.ok_new).sum()), "| (old right / new wrong):", int((J.ok_old & ~J.ok_new).sum()), flush=True)
J.to_csv("/kaggle/working/val_preds.csv")
print("saved val_preds.csv", flush=True)
