"""Download a pinned model revision with curl (resumable) and check every big file against the published sha256."""
import json, os, subprocess, sys, hashlib, urllib.request
from concurrent.futures import ThreadPoolExecutor
repo, sha, dest, skip = sys.argv[1], sys.argv[2], sys.argv[3], [s for s in sys.argv[4].split(",") if s]
j = json.loads(subprocess.check_output(["curl", "-sf", "-m", "60", "https://huggingface.co/api/models/%s/revision/%s?blobs=true" % (repo, sha)]))
files = [s for s in j["siblings"] if not any(s["rfilename"].startswith(k) for k in skip)]
def one(s):
    n = s["rfilename"]; out = os.path.join(dest, n); os.makedirs(os.path.dirname(out) or ".", exist_ok=True)
    want = (s.get("lfs") or {}).get("sha256"); size = s.get("size") or 0
    if not (os.path.exists(out) and os.path.getsize(out) == size):
        r = subprocess.run(["curl", "-sfL", "--retry", "8", "--retry-all-errors", "-C", "-", "-o", out, "https://huggingface.co/%s/resolve/%s/%s" % (repo, sha, n)])
        if r.returncode: return "FAIL %s rc %d" % (n, r.returncode)
    if want:
        h = hashlib.sha256()
        with open(out, "rb") as f:
            for b in iter(lambda: f.read(1 << 22), b""): h.update(b)
        if h.hexdigest() != want: return "BAD SHA %s" % n
    return "ok %s %.1f MB" % (n, size / 1e6)
with ThreadPoolExecutor(3) as ex:
    for r in ex.map(one, sorted(files, key=lambda s: s.get("size") or 0)): print(r, flush=True)
