# M4 retrain (2/5): pools = PW train + PD train + field photos (tomato/potato) + replay (capped per class)
RETRAIN = ["Tomato", "Potato", "Squash"]
MIN_NEW = 40; REPLAY_CAP_MULT = 1.0; FIELD_CAP = 1500
rng = np.random.RandomState(SEED)
E["split_m3"] = ""
for cls, idx in E[E.cls.notna()].groupby("cls").groups.items():
    idx = np.array(list(idx)); rng.shuffle(idx)
    ntr = int(round(0.6 * len(idx)))
    E.loc[E.index[idx[:ntr]], "split_m3"] = "train"; E.loc[E.index[idx[ntr:]], "split_m3"] = "heldout"
print("PW heldout:", int((E.split_m3 == "heldout").sum()), "| PW train:", int((E.split_m3 == "train").sum()), flush=True)
PD_MAP = {'Apple Scab Leaf':'Apple___Apple_scab','Apple leaf':'Apple___healthy','Blueberry leaf':'Blueberry___healthy','Cherry leaf':'Cherry_(including_sour)___healthy',
 'Corn Gray leaf spot':'Corn_(maize)___Cercospora_leaf_spot Gray_leaf_spot','Corn rust leaf':'Corn_(maize)___Common_rust_','Peach leaf':'Peach___healthy',
 'Potato leaf':'Potato___healthy','Potato leaf early blight':'Potato___Early_blight','Potato leaf late blight':'Potato___Late_blight',
 'Raspberry leaf':'Raspberry___healthy','Soyabean leaf':'Soybean___healthy','Soybean leaf':'Soybean___healthy','Squash Powdery mildew leaf':'Squash___Powdery_mildew',
 'Strawberry leaf':'Strawberry___healthy','grape leaf':'Grape___healthy','grape leaf black rot':'Grape___Black_rot',
 'Tomato Early blight leaf':'Tomato___Early_blight','Tomato leaf late blight':'Tomato___Late_blight','Tomato leaf':'Tomato___healthy'}
PDM = {tok(k): v for k, v in PD_MAP.items()}
P["cls"] = [PDM.get(tok(f)) for f in P.folder]; P["crop"] = P.cls.str.split("___").str[0]
print("PD train mapped:", int(((P.split != "test") & P.cls.notna()).sum()), "of", int((P.split != "test").sum()), flush=True)
tr_rows, skipped = [], []
for c in RETRAIN:
    ei = np.where((E.split_m3 == "train") & (E.crop == c) & E.cls.notna().values)[0]
    pi = np.where((P.split != "test") & (P.crop == c) & P.cls.notna().values)[0]
    vi = np.where(R.crop.values == c)[0]
    fi = np.where(np.isin(MR.source.values, ["field", "ccmt"]) & (MR.crop.values == c))[0]
    cnt = pd.Series(R.cls.values[vi]).value_counts()
    keep_cls = set(E.cls.values[ei]) | set(P.cls.values[pi]) | set(cnt[cnt >= MIN_NEW].index)
    old_names = set(heads[c]["names"]) if c in heads else set()
    missing = [n for n in sorted(old_names) if n not in keep_cls]
    if missing:
        skipped.append((c, missing)); print("SKIP", c, "- old classes with no training rows:", missing, flush=True); continue
    classes = sorted(keep_cls)
    sel, caps = [], []
    for cls in classes:
        ri = vi[R.cls.values[vi] == cls]
        n_old = int((E.cls.values[ei] == cls).sum() + (P.cls.values[pi] == cls).sum())
        cap = max(60, int(REPLAY_CAP_MULT * n_old))
        if len(ri) > cap:
            ri = rng.choice(ri, cap, replace=False); caps.append((cls.split("___")[-1], int(len(vi[R.cls.values[vi] == cls])), cap))
        sel.append(ri)
    vi2 = np.concatenate(sel).astype(int) if sel else np.array([], int)
    fi = fi[np.isin(MR.cls.values[fi], classes)]
    capf = {"Tomato": 4200}.get(c, FIELD_CAP)
    if len(fi) > capf: fi = rng.choice(fi, capf, replace=False)
    tr_rows.append((c, classes, ei, pi, vi2, fi))
    print(c, len(classes), "classes | PW", len(ei), "| PD", len(pi), "| field", len(fi), "| replay", len(vi2), "of", len(vi), flush=True)
    print("   field by class:", dict(pd.Series(MR.cls.values[fi]).value_counts()), "| replay capped:", caps, flush=True)
print("skipped:", [s[0] for s in skipped], flush=True)
