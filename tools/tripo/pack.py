"""work/<rid>/lo.npz + marks -> source_art/tripo/<rid>.npz (what the rider builder reads)"""
import sys, json, numpy as np
rid, out = sys.argv[1], sys.argv[2]; D = "work/%s/" % rid; d = np.load(D + "lo.npz"); M = json.load(open(D + "marks.json")); M.pop("cam", None); M.pop("ball", None)
np.savez_compressed(out, v=d["v"], f=d["f"], n=d["n"], seg=d["seg"], fi=d["fi"], uv=d["uv"], marks=np.array(json.dumps(M)))
