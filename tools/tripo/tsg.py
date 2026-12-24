"""TripoSG (MIT) image -> mesh on the CPU. usage: tsg.py <weights> <steps> <seed> <res> in_sq.png:out.npz ..."""
import sys, os, time, numpy as np, torch, torch.nn.functional as F
sys.path.insert(0, os.environ.get("TRIPOSG_CODE", "triposg"))
import diffusers.models.normalization as dn
if not hasattr(dn, "LayerNorm"): dn.LayerNorm = torch.nn.LayerNorm   # dropped from newer diffusers (was an alias)
from PIL import Image
from transformers import Dinov2Model, BitImageProcessor
from triposg.models.transformers import TripoSGDiTModel
from triposg.models.autoencoders import TripoSGVAEModel
from triposg.schedulers import RectifiedFlowScheduler
from skimage import measure
W, steps, seed, res = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]), int(sys.argv[4]); jobs = [a.split(":") for a in sys.argv[5:]]
torch.set_num_threads(int(os.environ.get("T", "4"))); bf = torch.bfloat16; t0 = time.time()
dino = Dinov2Model.from_pretrained(W + "/image_encoder_dinov2", dtype=bf).eval(); fe = BitImageProcessor.from_pretrained(W + "/feature_extractor_dinov2")
dit = TripoSGDiTModel.from_pretrained(W + "/transformer", torch_dtype=bf, low_cpu_mem_usage=True).eval()
vae = TripoSGVAEModel.from_pretrained(W + "/vae", torch_dtype=torch.float32).eval()
sch = RectifiedFlowScheduler.from_pretrained(W + "/scheduler")
print("loaded %.0fs" % (time.time() - t0), flush=True)
B = 1.005; G = float(os.environ.get("CFG", "7.0"))
@torch.no_grad()
def shape(img):
    px = fe(img, return_tensors="pt").pixel_values.to(bf); e = dino(px).last_hidden_state
    e = torch.cat([torch.zeros_like(e), e]); sch.set_timesteps(steps); x = torch.randn(1, 2048, dit.config.in_channels, generator=torch.Generator().manual_seed(seed))
    for i, t in enumerate(sch.timesteps):
        s = time.time(); v = dit(torch.cat([x, x]).to(bf), t.expand(2), encoder_hidden_states=e, return_dict=False)[0].float()
        v = v[:1] + G * (v[1:] - v[:1]); x = sch.step(v, t, x, return_dict=False)[0]
        if i in (0, steps // 2, steps - 1): print("  step %d %.1fs" % (i, time.time() - s), flush=True)
    return x
@torch.no_grad()
def field(x):
    """Signed logits on a grid, refined only next to the surface (positive inside)."""
    cache = {}
    with torch.autocast("cpu", dtype=bf):
        z = vae.post_quant(x)
        def q(p):
            out = []
            for c in p.split(60000):
                l, cache["kv"] = vae.decoder(z, vae.embedder(c[None].float()).float(), cache.get("kv")); out.append(l[0, :, 0].float())
            return torch.cat(out)
        n = 128; ax = torch.linspace(-B, B, n + 1); g = q(torch.stack(torch.meshgrid(ax, ax, ax, indexing="ij"), -1).view(-1, 3)).view(n + 1, n + 1, n + 1)
        while n < res:
            n *= 2; s = (g > 0).float()[None, None]
            edge = (F.max_pool3d(s, 3, 1, 1) - (-F.max_pool3d(-s, 3, 1, 1)))
            up = F.interpolate(g[None, None], size=(n + 1,) * 3, mode="trilinear", align_corners=True)[0, 0]
            near = F.interpolate(F.max_pool3d(edge, 3, 1, 1), size=(n + 1,) * 3, mode="trilinear", align_corners=True)[0, 0] > 0
            idx = near.nonzero(); print("  refine %d: %d points" % (n, len(idx)), flush=True)
            up[idx[:, 0], idx[:, 1], idx[:, 2]] = q(idx.float() * (2 * B / n) - B); g = up
    return g, n
for src, out in jobs:
    t = time.time(); x = shape(Image.open(src).convert("RGB")); a = time.time() - t
    g, n = field(x); v, f, _, _ = measure.marching_cubes(g.numpy(), 0.0); v = v * (2 * B / n) - B
    np.savez(out, v=v.astype(np.float32), f=f.astype(np.int32), latent=x.numpy()); print("ok %s shape %.0fs total %.0fs verts %d faces %d box %s %s" % (os.path.basename(out), a, time.time() - t, len(v), len(f), v.min(0).round(2), v.max(0).round(2)), flush=True)
