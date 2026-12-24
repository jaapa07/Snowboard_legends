"""Image jobs with FLUX.2 klein 4B on the CPU. jobs file: one json per line {out, emb, key, w, h, seed, refs:[png], steps}"""
import sys, json, time, os, torch
from PIL import Image
from diffusers import Flux2KleinPipeline, Flux2Transformer2DModel, AutoencoderKLFlux2, FlowMatchEulerDiscreteScheduler
W = sys.argv[1]; jobs = [json.loads(l) for l in open(sys.argv[2]) if l.strip()]
torch.set_num_threads(int(os.environ.get("T", "4")))
t = time.time()
tr = Flux2Transformer2DModel.from_pretrained(W + "/transformer", torch_dtype=torch.bfloat16, low_cpu_mem_usage=True).eval()
vae = AutoencoderKLFlux2.from_pretrained(W + "/vae", torch_dtype=torch.bfloat16).eval()
sch = FlowMatchEulerDiscreteScheduler.from_pretrained(W + "/scheduler")
pipe = Flux2KleinPipeline(scheduler=sch, vae=vae, text_encoder=None, tokenizer=None, transformer=tr, is_distilled=True)
pipe.set_progress_bar_config(disable=True)
print("loaded %.0fs" % (time.time() - t), flush=True)
E = {}
for j in jobs:
    if os.path.exists(j["out"]) and not j.get("force"):
        print("skip", j["out"], flush=True); continue
    if j["emb"] not in E: E[j["emb"]] = torch.load(j["emb"])
    t = time.time()
    kw = {}
    if j.get("refs"): kw["image"] = [Image.open(p).convert("RGB") for p in j["refs"]]
    with torch.no_grad():
        im = pipe(prompt_embeds=E[j["emb"]][j["key"]], height=j["h"], width=j["w"], num_inference_steps=j.get("steps", 4), guidance_scale=1.0,
                  generator=torch.Generator("cpu").manual_seed(j.get("seed", 1)), **kw).images[0]
    im.save(j["out"]); print("ok %s %.0fs" % (os.path.basename(j["out"]), time.time() - t), flush=True)
