# FINAL VALIDATION manifest (every untouched class, 500/class): field_extra photos that were NEVER encoded, so never trained on and never used to pick a variant
import glob, numpy as np, pandas as pd
from pathlib import Path
fe = sorted(glob.glob("/kaggle/input/**/field_extra_rows.csv", recursive=True))
assert fe, "field_extra_rows.csv not found"
FE = pd.read_csv(fe[0]); FEDIR = Path(fe[0]).parent / "field_extra"
mr = sorted(glob.glob("/kaggle/input/**/m4_rows.csv", recursive=True))
assert mr, "m4_rows.csv not found (needed to know which photos were encoded)"
MR = pd.read_csv(mr[0])
print("field_extra rows", len(FE), "| already-encoded rows", len(MR), flush=True)
used = set(str(p).split("field_extra/")[-1] for p in MR.path.astype(str))
print("encoded paths recorded", len(used), flush=True)
idx = {}
for p in FEDIR.rglob("*"):
    if p.is_file():
        rel = p.relative_to(FEDIR).as_posix()
        idx.setdefault(rel, p)
        pr = [x for x in rel.split("/") if x]
        if len(pr) >= 2: idx.setdefault("/".join(pr[-2:]), p)
        idx.setdefault(pr[-1], p)
def resolve(rp):
    rp = str(rp).replace("\\", "/")
    cands = [rp, rp.lstrip("./"), "field_extra/" + rp]
    if "field_extra/" in rp: cands.append(rp.split("field_extra/", 1)[1])
    parts_ = [x for x in rp.split("/") if x]
    if len(parts_) >= 2: cands.append("/".join(parts_[-2:]))
    if parts_: cands.append(parts_[-1])
    for c in cands:
        if c in idx: return str(idx[c]), c
    return None, None
FE["cls2"] = FE.cls.replace({"_unmapped_leafcurlvirus": "Tomato___Yellow_leaf_curl_virus"})
FE = FE[~FE.cls2.str.startswith("_")]
# crop-complete: keep every mapped model class present in the untouched pool (no crop filter)
res = [resolve(r.path) for r in FE.itertuples()]
rows = [dict(path=p, rel=rel, source="field_val", folder=r.cls, label=r.cls2) for r, (p, rel) in zip(FE.itertuples(), res) if p]
print("resolved", len(rows), "of", len(FE), flush=True)
held = [r for r in rows if r["rel"] not in used]
print("never encoded:", len(held), dict(pd.Series([r["label"] for r in held]).value_counts()), flush=True)
rng = np.random.RandomState(2026); by = {}
for i, r in enumerate(held): by.setdefault(r["label"], []).append(i)
per = 500; keep = []
for lab, ids in by.items():
    ids = np.array(ids); rng.shuffle(ids); keep += list(ids[:per])
crows = [held[i] for i in sorted(keep)]
crows = [crows[i] for i in rng.permutation(len(crows))]
vc = dict(pd.Series([r["label"] for r in crows]).value_counts())
print("FINAL VALIDATION manifest:", len(crows), "classes", len(vc), vc, flush=True)
print("classes with <100 held photos:", {k: int(v) for k, v in dict(pd.Series([r["label"] for r in held]).value_counts()).items() if v < 100}, flush=True)
assert len(crows) >= 900, len(crows)
assert not (set(r["rel"] for r in crows) & used), "held-out overlaps the encoded pool"
print("manifest frozen: none of these photos were ever encoded, trained on, or used for selection", flush=True)
