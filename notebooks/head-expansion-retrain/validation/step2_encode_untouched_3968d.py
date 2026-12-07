# FINAL VALIDATION feats: same 3968-d recipe (CLIP-L 336 + DINOv2-L LoRA 224 + SigLIP 384, 2 views)
import time, torch, glob
from pathlib import Path
W = Path(glob.glob("/kaggle/input/**/balsample/config.json", recursive=True)[0]).parent
print("weights dir", W, flush=True)
from torch import nn
from torch.nn import functional as F
from PIL import Image, ImageOps
from transformers import AutoModel, CLIPVisionModel, SiglipVisionModel
from huggingface_hub import hf_hub_download
T0 = time.time()
CLIP_NAME = "openai/clip-vit-large-patch14-336"; DINO_NAME = "facebook/dinov2-large"; SIG_NAME = "google/siglip-so400m-patch14-384"
CLIP_MEAN = [0.48145466, 0.4578275, 0.40821073]; CLIP_STD = [0.26862954, 0.26130258, 0.27577711]
DINO_MEAN = [0.485, 0.456, 0.406]; DINO_STD = [0.229, 0.224, 0.225]
dev = torch.device("cuda" if torch.cuda.is_available() else "cpu"); print("device", dev, flush=True)
class LoRALinear(nn.Module):
    def __init__(self, base, r, alpha):
        super().__init__(); self.base = base; self.scale = alpha / r
        self.A = nn.Parameter(torch.zeros(r, base.in_features)); self.B = nn.Parameter(torch.zeros(base.out_features, r))
    def forward(self, x): return self.base(x) + (x @ self.A.t().to(x.dtype)) @ self.B.t().to(x.dtype) * self.scale
def inject_lora(m, r=8, alpha=16):
    n = 0
    for layer in m.encoder.layer:
        for nm, mod in list(layer.named_modules()):
            last = nm.split(".")[-1]
            if isinstance(mod, nn.Linear) and last in ("query", "value", "q_proj", "v_proj") and "attention" in nm:
                parent = layer; parts_ = nm.split(".")
                for p in parts_[:-1]: parent = getattr(parent, p)
                setattr(parent, parts_[-1], LoRALinear(mod, r, alpha)); n += 1
    assert n == len(m.encoder.layer) * 2, n
    return m
clip = CLIPVisionModel.from_pretrained(CLIP_NAME, torch_dtype=torch.float32).eval().to(dev)
csd = torch.load(hf_hub_download(CLIP_NAME, "pytorch_model.bin"), map_location="cpu"); proj = csd["visual_projection.weight"].float().to(dev); del csd
dino = inject_lora(AutoModel.from_pretrained(DINO_NAME, torch_dtype=torch.float32).eval())
sd = torch.load(W / "dinov2_lora_state.pt", map_location="cpu")
if isinstance(sd, dict) and "state" in sd: sd = sd["state"]
res = dino.load_state_dict(sd, strict=False)
lk = [k for k in sd if k.endswith(".A") or k.endswith(".B")]
assert len(lk) == 96 and not [k for k in res.missing_keys if k.endswith(".A") or k.endswith(".B")]
dino = dino.to(dev)
sig = SiglipVisionModel.from_pretrained(SIG_NAME, torch_dtype=torch.float32).eval().to(dev)
print("models loaded", round(time.time() - T0), "s", flush=True)
def _t(img, size, mean, std):
    a = np.asarray(img.resize((size, size), Image.Resampling.BICUBIC)).copy()
    x = torch.from_numpy(a).permute(2, 0, 1).float() / 255
    return (x - torch.tensor(mean).view(3, 1, 1)) / torch.tensor(std).view(3, 1, 1)
class DS(torch.utils.data.Dataset):
    def __len__(self): return len(crows)
    def __getitem__(self, i):
        try:
            with Image.open(crows[i]["path"]) as im: rgb = ImageOps.exif_transpose(im).convert("RGB")
            return _t(rgb, 336, CLIP_MEAN, CLIP_STD), _t(rgb, 224, DINO_MEAN, DINO_STD), _t(rgb, 384, [.5] * 3, [.5] * 3), 1
        except Exception:
            return torch.zeros(3, 336, 336), torch.zeros(3, 224, 224), torch.zeros(3, 384, 384), 0
with Image.open(crows[0]["path"]) as _im: _im.convert("RGB")
print("preload ok", crows[0]["path"], flush=True)
dl = torch.utils.data.DataLoader(DS(), batch_size=8, num_workers=4)
out = np.zeros((len(crows), 2, 3968), dtype=np.float32); ok = np.zeros(len(crows), dtype=bool); off = 0
with torch.inference_mode():
    for bi, (xc, xd, xs, good) in enumerate(dl):
        xc, xd, xs = xc.to(dev), xd.to(dev), xs.to(dev); views = []
        for fl in (False, True):
            f = (lambda t: torch.flip(t, [3])) if fl else (lambda t: t)
            c = F.normalize(F.linear(clip(pixel_values=f(xc)).pooler_output, proj), dim=-1)
            t = dino(pixel_values=f(xd)).last_hidden_state; d = torch.cat([t[:, 0], t[:, 1:].mean(1)], -1)
            s = F.normalize(sig(pixel_values=f(xs)).pooler_output, dim=-1)
            views.append(torch.cat([c, d, s], -1))
        v = torch.stack(views, 1).cpu().numpy(); n = len(v); out[off:off + n] = v; ok[off:off + n] = good.numpy().astype(bool); off += n
        if bi % 100 == 0: print("batch", bi, off, "/", len(crows), round(time.time() - T0), "s", flush=True)
        if bi % 50 == 49:
            np.save("/kaggle/working/valfeats_partial.npy", out[:off])
            pd.DataFrame(crows[:off]).assign(ok=ok[:off]).to_csv("/kaggle/working/val_rows_partial.csv", index=False)
            print("partial saved", off, flush=True)
np.save("/kaggle/working/val_feats.npy", out)
df = pd.DataFrame(crows); df["ok"] = ok; df.to_csv("/kaggle/working/val_rows.csv", index=False)
print("saved", out.shape, "bad images", int((~ok).sum()), round(time.time() - T0), "s", flush=True)
print("WARN bad images:", int((~ok).sum()), "of", len(ok), flush=True)

