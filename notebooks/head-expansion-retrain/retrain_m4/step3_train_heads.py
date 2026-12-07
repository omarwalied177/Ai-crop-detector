# M4 retrain (3/5): same head recipe as v9; val = 15% of the pool, excluded from training
def train_head(c, classes, ei, pi, vi, fi):
    cfg = dict(in_drop=.2, hidden=1024, drop2=.3)
    F_ph = np.concatenate([X[ei], A[pi], M[fi], V[vi]], 0).astype(np.float32)
    L_ph = np.concatenate([E.cls.values[ei], P.cls.values[pi], MR.cls.values[fi], R.cls.values[vi]])
    N = len(L_ph)
    vi = rng.choice(N, max(1, int(0.15 * N)), replace=False); ti = np.setdiff1d(np.arange(N), vi)
    feats = F_ph[ti].reshape(-1, 3968); labels = np.repeat(L_ph[ti], 2)
    y = np.array([classes.index(l) for l in labels])
    mu, sd = feats.mean(0), feats.std(0) + 1e-6
    VX = torch.tensor((F_ph[vi].mean(1) - mu) / sd); VY = torch.tensor([classes.index(l) for l in L_ph[vi]])
    TX = torch.tensor((feats - mu) / sd); TY = torch.tensor(y)
    cnt = np.bincount(TY.numpy(), minlength=len(classes)).astype(float)
    sw = torch.tensor(1.0 / np.maximum(cnt, 1))[TY]
    sampler = torch.utils.data.WeightedRandomSampler(sw, 40 * 256, replacement=True)
    dl = torch.utils.data.DataLoader(torch.utils.data.TensorDataset(TX, TY), batch_size=256, sampler=sampler)
    h = make_head(3968, len(classes), cfg); opt = torch.optim.AdamW(h.parameters(), lr=1e-3, weight_decay=1e-2)
    best, bestf, bad = None, -1, 0
    for ep in range(50):
        h.train()
        for xb, yb in dl:
            opt.zero_grad(); F.cross_entropy(h(xb), yb, label_smoothing=.05).backward(); opt.step()
        h.eval()
        with torch.inference_mode():
            pred = h(VX).argmax(1).numpy(); vt = VY.numpy()
            f1 = float(np.mean([2 * ((pred == k) & (vt == k)).sum() / max(1, (pred == k).sum() + (vt == k).sum()) for k in range(len(classes))]))
        if f1 > bestf: bestf, best, bad = f1, {k: v.clone() for k, v in h.state_dict().items()}, 0
        else:
            bad += 1
            if bad >= 12: break
    return dict(D=3968, K=len(classes), cfg=cfg, classes=classes, mu=torch.tensor(mu), sd=torch.tensor(sd), state=best), bestf, ep + 1
new_heads, train_log = {}, []
for c, classes, ei, pi, vi, fi in tr_rows:
    t0 = time.time(); ck, f1, eps = train_head(c, classes, ei, pi, vi, fi)
    new_heads[c] = ck; train_log.append((c, len(classes), round(f1, 4), eps, round(time.time() - t0, 1)))
    print("trained", c, len(classes), "classes | val macroF1", round(f1, 4), "| epochs", eps, "| s", round(time.time() - t0, 1), flush=True)
