# M4 retrain (5/5): gate verdict, then exact per-photo accuracy on the 3,921 and on the 4,203
outc = Path("/kaggle/working/heads_m4"); outc.mkdir(exist_ok=True)
adopted, rejected = [], []
for c, classes, ei, pi, vi, fi in tr_rows:
    sub = BA[(BA["set"].str.startswith(c + "|")) & (BA["set"].str.contains("pd_test|pw_heldout", regex=True))]
    oldc = list(heads[c]["names"]) if c in heads else []
    worst = 0.0
    for n in oldc:
        s = sub[sub.cls == n]
        if len(s) and s["n"].sum() >= 5:
            worst = min(worst, float((s["new"] * s["n"]).sum() / s["n"].sum() - (s["old"] * s["n"]).sum() / s["n"].sum()))
    fn = c.replace("_(maize)", "maize").replace("_(including_sour)", "includingsour").lower() + ".pt"
    torch.save(new_heads[c], outc / fn)
    (adopted if worst >= -0.02 else rejected).append((c, round(worst, 4)))
print("ADOPTED:", adopted, "\nREJECTED (a class lost >2 pts):", rejected, flush=True)
deploy = dict(heads)
for c in dict(adopted): deploy[c] = new_heads[c]
print("heads used below:", sorted(deploy), flush=True)

@torch.inference_mode()
def probs_of(ck, feats):
    if "m" in ck: m = ck["m"]
    else:
        m = make_head(3968, len(ck["classes"]), ck["cfg"]); m.load_state_dict(ck["state"])
    m.eval()
    mu = np.asarray(ck["mu"].numpy() if torch.is_tensor(ck["mu"]) else ck["mu"]); sd = np.asarray(ck["sd"].numpy() if torch.is_tensor(ck["sd"]) else ck["sd"])
    o = []
    for s in range(0, len(feats), 512):
        x = (torch.tensor(feats[s:s+512].astype(np.float32)) - torch.tensor(mu, dtype=torch.float32)) / torch.tensor(sd, dtype=torch.float32)
        o.append(torch.softmax(m(x).mean(1), 1).numpy())
    return np.concatenate(o)
ps_cls = Ep.label.map(lambda l: pw_map(l)[1]).values; ps_crop = Ep.label.map(lambda l: pw_map(l)[0]).values
ps_ok = np.array([isinstance(x, str) for x in ps_cls])
he = np.where((E.split_m3 == "heldout") & E.cls.notna().values)[0]
te = np.where((P.split == "test") & P.cls.notna().values)[0]
psi = np.where(ps_ok)[0]
blocks = [("pw", X[he], E.cls.values[he], E.crop.values[he], E.path.values[he]),
          ("pd", A[te], P.cls.values[te], P.crop.values[te], P.path.values[te]),
          ("ps", Xp[psi], np.array(ps_cls)[psi], np.array(ps_crop)[psi], Ep.path.values[psi])]
def score(mset):
    recs = []; miss = {}
    for (src, f, y, cr, pth) in blocks:
        for c in sorted(set(cr)):
            hk = mset.get(c)
            if hk is None:
                miss[(src, c, "no head")] = miss.get((src, c, "no head"), 0) + int((cr == c).sum()); continue
            nm = hk["names"] if "names" in hk else hk["classes"]
            mk = np.where((cr == c) & np.isin(y, nm))[0]
            for i in np.where(cr == c)[0]:
                if i not in set(mk.tolist()): miss[(src, c, "class not in head")] = miss.get((src, c, "class not in head"), 0) + 1
            if len(mk) == 0: continue
            Pr = probs_of(hk, f[mk]); top = Pr.argmax(1)
            for j, i in enumerate(mk):
                recs.append(dict(src=src, path=pth[i], crop=c, true=y[i], pred=nm[top[j]], conf=float(Pr[j, top[j]])))
    df = pd.DataFrame(recs); df["ok"] = df.true == df.pred
    return df, miss
R_old, m_old = score(heads); R_new, m_new = score(deploy)
def summ(df, tag):
    n3 = df[df.crop != "Squash"]
    print("%s | 3,921-set: %d/%d = %.4f | 4,203-set: %d/%d = %.4f" % (tag, n3.ok.sum(), len(n3), n3.ok.mean(), df.ok.sum(), len(df), df.ok.mean()), flush=True)
summ(R_old, "OLD deployed v9"); summ(R_new, "NEW")
print("\nunscored rows old:", m_old, "\nunscored rows new:", m_new, flush=True)
o = R_old.groupby(["src", "crop"]).ok.agg(["size", "mean"]); n = R_new.groupby(["src", "crop"]).ok.agg(["size", "mean"])
C = o.join(n, lsuffix="_old", rsuffix="_new", how="outer"); C["d"] = (C["mean_new"] - C["mean_old"]).round(4)
print("\nper source/crop (exact per photo):"); print(C.round(4).to_string(), flush=True)
print("\nNEW per-class accuracy (n>=10), worst 15:"); pc = R_new.groupby("true").ok.agg(["size", "mean"]); print(pc[pc["size"] >= 10].sort_values("mean").head(15).round(3).to_string(), flush=True)
print("\nNEW errors by class:"); g = R_new.groupby("crop").ok.agg(["size", "sum"]); g["acc"] = g["sum"] / g["size"]; g["err"] = g["size"] - g["sum"]; print(g.sort_values("err", ascending=False).round(3).to_string(), flush=True)
R_new.to_csv("/kaggle/working/m4_eval_preds_new.csv", index=False); R_old.to_csv("/kaggle/working/m4_eval_preds_old.csv", index=False)
print("saved", flush=True)
