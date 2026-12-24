"""Encode every prompt once with the text encoder (8 GB) and save the embeddings, so it never has to share memory with the image model."""
import sys, time, torch
sys.path.insert(0, sys.argv[1])
from transformers import Qwen3ForCausalLM, Qwen2TokenizerFast
import diffusers, inspect
from diffusers import Flux2KleinPipeline
W = sys.argv[2]; out = sys.argv[3]; jobs = __import__(sys.argv[4]).JOBS if len(sys.argv) > 4 else None
if jobs is None:
    import prompts
    jobs = {("front_" + r): prompts.front(r) for r in prompts.RIDERS}
t = time.time()
tok = Qwen2TokenizerFast.from_pretrained(W + "/tokenizer")
te = Qwen3ForCausalLM.from_pretrained(W + "/text_encoder", dtype=torch.bfloat16, low_cpu_mem_usage=True).eval()
print("loaded %.0fs" % (time.time() - t), flush=True)
pipe = Flux2KleinPipeline(scheduler=None, vae=None, text_encoder=te, tokenizer=tok, transformer=None, is_distilled=True)
res = {}
with torch.no_grad():
    for k, p in jobs.items():
        t = time.time(); e = pipe.encode_prompt(prompt=p, device="cpu")
        res[k] = e[0].to(torch.bfloat16).clone(); print(k, tuple(res[k].shape), "%.1fs" % (time.time() - t), flush=True)
torch.save(res, out)
