# M4 retrain (4/5): before/after per class on PD test + PW heldout (untouched) + PlantSeg
@torch.inference_mode()
def acc_on(ck, feats, ytrue, names):
    if "m" in ck: m = ck["m"]
    else:
        m = make_head(3968, len(ck["classes"]), ck["cfg"]); m.load_state_dict(ck["state"])
    m.eval()
    mu = ck["mu"]; sd = ck["sd"]
    mu = mu.numpy() if torch.is_tensor(mu) else np.asarray(mu)
    sd = sd.numpy() if torch.is_tensor(sd) else np.asarray(sd)
    outs = []
    for s in range(0, len(feats), 512):
        x = (torch.tensor(feats[s:s+512].astype(np.float32)) - torch.tensor(mu, dtype=torch.float32)) / torch.tensor(sd, dtype=torch.float32)
        outs.append(m(x).mean(1).argmax(1).numpy())
    return np.array(names)[np.concatenate(outs)] == ytrue
def evsets(c, classes):
    out = []
    te = np.where((P.split == "test") & (P.crop == c) & P.cls.isin(classes).values)[0]
    if len(te): out.append(("pd_test", A[te], P.cls.values[te]))
    he = np.where((E.split_m3 == "heldout") & (E.crop == c) & (E.cls.isin(classes)).values)[0]
    if len(he): out.append(("pw_heldout", X[he], E.cls.values[he]))
    ps_cls = Ep.label.map(lambda l: pw_map(l)[1]).values; ps_crop = Ep.label.map(lambda l: pw_map(l)[0]).values
    psi = np.where((ps_crop == c) & np.isin(ps_cls, classes))[0]
    if len(psi): out.append(("plantseg", Xp[psi], np.array(ps_cls)[psi]))
    return out
reports = []
for c, classes, ei, pi, vi, fi in tr_rows:
    for sname, f, yt in evsets(c, classes):
        oldok = acc_on(heads[c], f, yt, heads[c]["names"]) if c in heads else np.zeros(len(yt), bool)
        newok = acc_on(new_heads[c], f, yt, classes)
        for cls in sorted(set(yt)):
            mm = yt == cls
            if mm.sum() >= 3:
                reports.append(dict(set=c + "|" + sname, cls=cls, n=int(mm.sum()), old=round(float(oldok[mm].mean()), 3), new=round(float(newok[mm].mean()), 3)))
BA = pd.DataFrame(reports); BA.to_csv("/kaggle/working/m4_before_after.csv", index=False); print(BA.to_string())
