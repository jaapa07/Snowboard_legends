#!/usr/bin/env python3
"""Real recorded instruments for tools/gen_audio.py: fetches a small selection of CC0 sample libraries and turns it
into a compact, tuned cache in source_art/audio_samples/ (gitignored: raw samples are not redistributed here).

    python3 tools/audio_samples.py fetch [--work DIR]    # partial git clones at pinned commits -> cache + index.json
    python3 tools/audio_samples.py check                 # pitch / level report of the cache

All four libraries ship a CC0 1.0 licence file (see ASSET_LICENSES.md). Only the listed files are downloaded.
Without the cache gen_audio.py prints a warning and falls back to its own synthesis.
"""
import json
import os
import re
import subprocess
import sys
import zlib

import numpy as np

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
CACHE = os.path.join(ROOT, "source_art", "audio_samples")
SR = 44100
REPOS = {
    "vsco": ("https://github.com/sgossner/vsco-2-ce", "440300901dfe9275fd84e0b7763af1f8443ae62e"),
    "vdrums": ("https://github.com/sfzinstruments/virtuosity_drums", "9f04cf9a734527edfbb0a4eee1f674e45bbf71bc"),
    "basses": ("https://github.com/sfzinstruments/karoryfer.black-and-blue-basses", "6e7d674cdb41be7a54dbccb15472401ad01099b9"),
    "guitars": ("https://github.com/sfzinstruments/karoryfer.black-and-green-guitars", "b3b3249d37dc977a1a297bd2dc053e6d9b6b805c"),
}
THIRDS = r"(?:c|eb|gb|a)"
# instrument -> (repo, folder, file regex [named groups: note | num, v, rr], octave of the names vs MIDI C4=60 names,
#                max seconds kept). Pitches are verified (and fine-tuned) by measurement when the cache is built.
TONAL = {
    "violins": ("vsco", "Strings/Violin Section/susVib", r"susVib_(?P<note>[A-G]#?\d)_v2", 1, 6.0),
    "violins_spic": ("vsco", "Strings/Violin Section/Spic", r"Spic_(?P<note>[A-G]#?\d)_v2_rr(?P<rr>\d)", 1, 1.2),
    "violins_pizz": ("vsco", "Strings/Violin Section/Pizz", r"Pizz_(?P<note>[A-G]#?\d)_v2_rr(?P<rr>\d)", 1, 1.6),
    "cellos": ("vsco", "Strings/Cello Section/susvib", r"susvib_(?P<note>[A-G]#?\d)_v3_1", 1, 6.0),
    "cellos_spic": ("vsco", "Strings/Cello Section/spic", r"spic_(?P<note>[A-G]#?\d)_v2_RR(?P<rr>\d)", 1, 1.2),
    "harp": ("vsco", "Strings/Harp", r"KSHarp_(?P<note>[A-G]#?\d)_m[fp]", 1, 4.0),
    "trumpet": ("vsco", "Brass/Trumpet/sus", r"sus_(?P<note>[A-G]#?\d)_v3", 1, 5.0),
    "trumpet_stac": ("vsco", "Brass/Trumpet/stac", r"stac_(?P<note>[A-G]#?\d)_v3_rr(?P<rr>[12])", 1, 1.2),
    "trombone": ("vsco", "Brass/Tenor Trombone/sus", r"sus_(?P<note>[A-G]#?\d)_v2", 1, 5.0),
    "horn": ("vsco", "Brass/F Horn/sus", r"sus_(?P<note>[A-G]#?\d)_v[23]_1", 1, 5.0),
    "flute": ("vsco", "Woodwinds/Flute/susvib", r"susvib_(?P<note>[A-G]#?\d)_v1_1", 1, 5.0),
    "flute_stac": ("vsco", "Woodwinds/Flute/stac", r"stac_(?P<note>[A-G]#?\d)_v2_rr(?P<rr>[12])", 1, 1.0),
    "clarinet": ("vsco", "Woodwinds/Clarinet/susLong", r"susLong_(?P<note>[A-G]#?\d)_v2_rr1", 1, 5.0),
    "marimba": ("vsco", "Percussion/Marimba", r"Outrigger_(?P<note>[A-G]#?\d)_loud", 1, 2.5),
    "glock": ("vsco", "Percussion/Glock", r"glock_medium_(?P<note>[A-G]#?\d)", 1, 3.0),
    "xylo": ("vsco", "Percussion/Xylo", r"Xylo_Medium_(?P<note>[A-G]#?\d)_ff", 1, 1.5),
    "piano": ("vsco", "Keys/Upright Piano", r"Player_dyn2_rr1_(?P<num>\d+)", 0, 5.0),
    "upright_bass": ("vsco", "Strings/Solo Contrabass/Pizz", r"Pizz_(?P<note>[A-G]#?\d)_v1_rr(?P<rr>\d)", 1, 2.5),
    "bass": ("basses", "Samples/darkblack/reg", r"darkblack_(?P<note>%s\d)_mf_rr(?P<rr>[12])" % THIRDS, 0, 3.0),
    "bass_pick": ("basses", "Samples/babyblue/reg", r"babyblue_(?P<note>%s\d)_f_rr(?P<rr>[12])" % THIRDS, 0, 3.0),
    "guitar": ("guitars", "Samples/green/ord", r"twang_(?P<note>%s\d)_mf_rr(?P<rr>[12])" % THIRDS, 0, 4.0),
    "guitar_hard": ("guitars", "Samples/black/ord", r"twang_(?P<note>%s\d)_f_rr(?P<rr>[12])" % THIRDS, 0, 4.0),
    "guitar_mute": ("guitars", "Samples/green/stac", r"staccato_(?P<note>%s\d)_rr(?P<rr>[12])" % THIRDS, 0, 0.8),
}
# drums: one hit = several microphones mixed (relative dB); layer name -> [(mic, dB)]
MICS = {"kick": [("kickmic", 0), ("oh", -4), ("room", -8)], "snare": [("snaremic", 0), ("oh", 0), ("room", -8)],
        "hh": [("oh", 0)], "crash": [("oh", 0)], "ride": [("oh", 0)], "htom": [("oh", 0), ("mid", 0)], "ltom": [("oh", 0), ("mid", 0)]}
DRUM_HITS = {
    "kick": ("kick", ["kick_snoff_vl4_rr%d" % i for i in (1, 2, 3, 4)], 1.0),
    "kick_soft": ("kick", ["kick_snoff_vl3_rr%d" % i for i in (1, 2, 3)], 1.0),
    "snare": ("snare", ["snare_center_vl%d" % i for i in (33, 34, 35, 36)], 1.0),
    "snare_mid": ("snare", ["snare_center_vl%d" % i for i in (23, 24, 25)], 1.0),
    "snare_soft": ("snare", ["snare_center_vl%d" % i for i in (9, 11, 13)], 0.8),
    "rimshot": ("snare", ["snare_rimshot_vl%d" % i for i in (10, 11, 12)], 1.0),
    "rim": ("snare", ["snare_crossstick_vl%d" % i for i in (12, 14, 16)], 0.6),
    "hat": ("hh", ["hh_closed_vl3_rr%d" % i for i in (1, 2, 3, 4)], 0.5),
    "hat_soft": ("hh", ["hh_closed_vl2_rr%d" % i for i in (1, 2, 3, 4)], 0.5),
    "ohat": ("hh", ["hh_half_vl3_rr%d" % i for i in (1, 2, 3)], 1.0),
    "crash": ("crash", ["crash_crash_vl3_rr%d" % i for i in (1, 2, 3)], 3.0),
    "ride": ("ride", ["ride_ride_vl2_rr%d" % i for i in (1, 2, 3)], 1.6),
    "tom_hi": ("htom", ["htom_center_vl%d" % i for i in (14, 16)], 1.2),
    "tom_lo": ("ltom", ["ltom_center_vl%d" % i for i in (14, 16)], 1.4),
}
V1 = "VSCO 1 Percussion/"
PERC = {
    "shaker": ([V1 + "varWood/maraca%d.wav" % i for i in (1, 2, 3, 4)], 0.4),
    "cabasa": ([V1 + "varMetal/various/cabasa_%d.wav" % i for i in (1, 2, 3, 4)], 0.5),
    "tamb": ([V1 + "varWood/tambourine_%s.wav" % s for s in ("down_2", "down_3", "down_4")], 0.6),
    "wood": ([V1 + "varWood/wood_click_%s.wav" % s for s in ("f", "f2", "mp")], 0.5),
    "claves": ([V1 + "varWood/claves_mf.wav", V1 + "varWood/claves_mf_2.wav"], 0.5),
    "clank": ([V1 + "varMetal/various/brake_%s.wav" % s for s in ("mf_1", "mp")], 1.0),
    "sleigh": ([V1 + "varMetal/various/sleighbell1_hit_%s.wav" % s for s in ("1", "2", "3")], 0.8),
    "cowbell": ([V1 + "varMetal/various/cowbell_mf_%d.wav" % s for s in (1, 2)], 0.6),
    "agogo": ([V1 + "varMetal/various/agogoBell3_f_%d.wav" % s for s in (1, 2)], 1.0),
    "chimes": ([V1 + "varMetal/various/windchimes_%s.wav" % s for s in ("asc1", "desc1", "fastAsc1")], 4.0),
    "belltree": ([V1 + "varMetal/various/bell_tree_scrape%d.wav" % s for s in (1, 2)], 4.0),
    "swell": ([V1 + "varMetal/Cymbals/susp/susp_hit_softmall_roll2_cresc.wav", V1 + "varMetal/Cymbals/susp/susp_hit_woodmall_roll_cresc.wav"], 12.0),
    "scrape": ([V1 + "varMetal/Cymbals/susp/susp_FX_scrape_%d.wav" % s for s in (1, 2, 3)], 2.0),
    "flexatone": ([V1 + "varMetal/various/flexatone_fast.wav", V1 + "varMetal/various/flexatone_slap1.wav"], 2.0),
    "vibraslap": ([V1 + "varWood/vibraslap%d.wav" % s for s in (1, 2)], 2.0),
    "ratchet": ([V1 + "varWood/ratchet1.wav", V1 + "varWood/ratchet2.wav"], 1.5),
    "slapstick": ([V1 + "varWood/slapstick%d.wav" % s for s in (1, 2, 3)], 0.6),
    "bigdrum": (["Percussion/BDrumNewhit_v%d_rr1_Sum.wav" % v for v in (5, 6, 7)], 3.0),
    "timpani": (["Percussion/Timpani/Timpani%d_Hit_v3_rr1_Sum.wav" % v for v in (1, 2, 3)], 3.0),
    "anvil": (["Percussion/Anvil_Hit1_v%d_Sum.wav" % v for v in (1, 2)], 1.5),
}
PC = {"C": 0, "D": 2, "E": 4, "F": 5, "G": 7, "A": 9, "B": 11}


def note_midi(s):
    s = s[0].upper() + s[1:]
    acc = {"#": 1, "b": -1}.get(s[1], 0)
    return 12 * (int(s[-1]) + 1) + PC[s[0]] + acc


def git(d, *a, **k):
    return subprocess.run(["git", "-C", d, *a], check=True, capture_output=True, text=True, **k).stdout


def clone(work, name):
    url, rev = REPOS[name]
    d = os.path.join(work, name)
    if not os.path.isdir(os.path.join(d, ".git")):
        subprocess.run(["git", "clone", "-q", "--depth", "1", "--filter=blob:none", "--no-checkout", url, d], check=True)
    if git(d, "rev-parse", "HEAD").strip() != rev:
        git(d, "fetch", "-q", "--depth", "1", "--filter=blob:none", "origin", rev)
    return d, rev


def decode(path):
    raw = subprocess.run(["ffmpeg", "-loglevel", "error", "-i", path, "-f", "f32le", "-ac", "2", "-ar", str(SR), "-"],
                         capture_output=True, check=True).stdout
    return np.frombuffer(raw, np.float32).reshape(-1, 2).astype(float)


def measure_midi(x, guess):
    """Fundamental near `guess` (any octave error within +-1 octave is resolved) by harmonic-sum search; float MIDI."""
    m = x.mean(1)
    a = int(0.12 * SR)
    seg = m[a:a + int(0.6 * SR)] if len(m) > int(0.35 * SR) else m
    seg = seg * np.hanning(len(seg))
    nfft = 1 << 18
    S = np.abs(np.fft.rfft(seg, nfft)) ** 0.5
    best = (-1.0, guess)
    for oct_ in (-12, 0, 12):
        for c in np.arange(-0.6, 0.61, 0.02):
            f = 440 * 2 ** ((guess + oct_ + c - 69) / 12)
            sc = sum((0.85 ** h) * (S[int(round(f * (h + 1) * nfft / SR))] - S[int(round(f * (h + 0.5) * nfft / SR))])
                     for h in range(6) if f * (h + 1.5) < 18000)
            if sc > best[0]:
                best = (sc, guess + oct_ + c)
    return best[1]


def trim(x, maxs):
    a = np.abs(x).max(1)
    on = np.nonzero(a > a.max() * 0.03)[0][0]
    on = max(0, on - int(0.002 * SR))
    x = x[on:on + int(maxs * SR)].copy()
    k = min(len(x) // 4, int(0.05 * SR))
    x[-k:] *= np.linspace(1, 0, k)[:, None]
    x[:44] *= np.linspace(0, 1, 44)[:, None]
    return x


def save(rel, x):
    p = os.path.join(CACHE, rel)
    os.makedirs(os.path.dirname(p), exist_ok=True)
    x = np.clip(x / max(1e-9, np.abs(x).max()) * 0.95, -1, 1)
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "f32le", "-ar", str(SR), "-ac", "2", "-i", "-", "-c:a", "flac",
                    "-sample_fmt", "s16", "-fflags", "+bitexact", "-flags:a", "+bitexact", p],
                   input=x.astype("<f4").tobytes(), check=True)


def fetch(work):
    os.makedirs(work, exist_ok=True)
    want = {k: [] for k in REPOS}
    dirs = {k: clone(work, k) for k in REPOS}
    tree = {k: git(d, "-c", "core.quotepath=off", "ls-tree", "-r", "--name-only", "HEAD").splitlines() for k, (d, _) in dirs.items()}
    tonal = []
    for inst, (repo, folder, rx, octv, maxs) in TONAL.items():
        for f in tree[repo]:
            m = re.search(rx, os.path.basename(f)) if os.path.dirname(f) == folder else None
            if m:
                g = m.groupdict()
                midi = note_midi(g["note"]) + 12 * octv if g.get("note") else int(g["num"]) * 2 + 21
                tonal.append((inst, repo, f, midi, int(g.get("rr") or 1), maxs))
                want[repo].append(f)
    drums = []
    for name, (folder, hits, maxs) in DRUM_HITS.items():
        for i, h in enumerate(hits):
            srcs = [("Samples/%s/%s/%s_%s.flac" % (mic, folder, mic, h), db) for mic, db in MICS[folder]]
            drums.append((name, i, srcs, maxs))
            want["vdrums"] += [s for s, _ in srcs]
    for files, _ in PERC.values():
        want["vsco"] += files
    for k, fs in want.items():
        miss = sorted(set(fs) - set(tree[k]))
        if miss:
            sys.exit("missing in %s: %s" % (k, miss[:5]))
        d = dirs[k][0]
        need = [f for f in sorted(set(fs)) if not os.path.exists(os.path.join(d, f))]
        print(k, len(set(fs)), "files,", len(need), "to download", flush=True)
        if need:
            subprocess.run(["git", "-C", d, "checkout", "HEAD", "--pathspec-from-file=-", "--pathspec-file-nul"],
                           input="\0".join(":(literal)" + f for f in need).encode(), check=True, capture_output=True)
    index = {"repos": {k: {"url": REPOS[k][0], "commit": dirs[k][1]} for k in REPOS}, "tonal": {}, "hits": {}}
    for inst, repo, f, midi, rr, maxs in tonal:
        x = trim(decode(os.path.join(dirs[repo][0], f)), maxs)
        got = measure_midi(x, midi)
        rel = "%s/%03d_%d.flac" % (inst, midi, rr if inst != "horn" else zlib.crc32(f.encode()) % 1000)
        save(rel, x)
        index["tonal"].setdefault(inst, []).append({"file": rel, "name_midi": midi, "midi": round(float(got), 2), "src": repo + ":" + f})
    for name, i, srcs, maxs in drums:
        xs = [(decode(os.path.join(dirs["vdrums"][0], s)), db) for s, db in srcs]
        n = max(len(x) for x, _ in xs)
        y = np.zeros((n, 2))
        for x, db in xs:
            y[:len(x)] += x * 10 ** (db / 20)
        rel = "drums/%s_%d.flac" % (name, i)
        save(rel, trim(y, maxs))
        index["hits"].setdefault(name, []).append({"file": rel, "src": ["vdrums:" + s for s, _ in srcs]})
    for name, (files, maxs) in PERC.items():
        for i, f in enumerate(files):
            rel = "perc/%s_%d.flac" % (name, i)
            save(rel, trim(decode(os.path.join(dirs["vsco"][0], f)), maxs))
            index["hits"].setdefault(name, []).append({"file": rel, "src": ["vsco:" + f]})
    settle(index)
    with open(os.path.join(CACHE, "index.json"), "w") as fh:
        json.dump(index, fh, indent=1)
    with open(os.path.join(CACHE, ".gitignore"), "w") as fh:
        fh.write("# raw CC0 samples are re-downloaded by tools/audio_samples.py; only the index (sources, commits) is versioned\n*\n!.gitignore\n!index.json\n")
    print("cache ready:", sum(len(v) for v in index["tonal"].values()), "notes,", sum(len(v) for v in index["hits"].values()), "hits")


def settle(index):
    """Octave naming differs per library: the measured median decides it; single-note octave errors are folded back and
    the fine tuning is limited to +-0.3 semitone (short noisy staccatos measure unreliably)."""
    for v in index["tonal"].values():
        o = 12 * round(float(np.median([e["midi"] - e["name_midi"] for e in v])) / 12)
        for e in v:
            c = (e["midi"] - e["name_midi"] + 6) % 12 - 6
            e["midi"] = round(e["name_midi"] + o + (c if abs(c) <= 0.3 else 0.0), 2)


def check():
    ix = json.load(open(os.path.join(CACHE, "index.json")))
    for k, v in ix["tonal"].items():
        print("%-13s n=%2d  names %d..%d  measured-name: %s" % (k, len(v), min(e["name_midi"] for e in v), max(e["name_midi"] for e in v),
                                                             " ".join("%+.1f" % (e["midi"] - e["name_midi"]) for e in v)))


# ============================================================================ runtime (used by gen_audio.py)
class Bank:
    """Lazy sample bank: note(inst, midi, n_gate, rng) -> stereo array, hit(name, rng) -> stereo array."""

    def __init__(self):
        p = os.path.join(CACHE, "index.json")
        self.ok = os.path.exists(p)
        self.ix = json.load(open(p)) if self.ok else {"tonal": {}, "hits": {}}
        if self.ok:
            some = next(iter(self.ix["hits"].values()))[0]["file"]
            self.ok = os.path.exists(os.path.join(CACHE, some))
        self.mem = {}

    def load(self, rel):
        if rel not in self.mem:
            self.mem[rel] = decode(os.path.join(CACHE, rel))
        return self.mem[rel]

    def hit(self, name, k=0):
        e = self.ix["hits"][name]
        return self.load(e[k % len(e)]["file"])

    def raw(self, inst, midi, k=0):
        """Nearest recorded note resampled (cubic) to the exact pitch."""
        es = self.ix["tonal"][inst]
        # prefer pitching samples down a little rather than up (keeps attacks natural)
        d = lambda e: abs(e["midi"] - midi + 0.3)
        best = min(d(e) for e in es)
        near = [e for e in es if d(e) < best + 0.6]
        e = near[k % len(near)]
        x = self.load(e["file"])
        r = 2 ** ((midi - e["midi"]) / 12)
        n = int((len(x) - 4) / r)
        p = 1 + np.arange(n) * r
        i = p.astype(int)
        i = np.minimum(i, len(x) - 3)
        t = (p - i)[:, None]
        a, b, c, d_ = x[i - 1], x[i], x[i + 1], x[i + 2]
        return b + 0.5 * t * (c - a + t * (2 * a - 5 * b + 4 * c - d_ + t * (3 * (b - c) + d_ - a)))


if __name__ == "__main__":
    if "check" in sys.argv:
        check()
    elif "fetch" in sys.argv:
        w = sys.argv[sys.argv.index("--work") + 1] if "--work" in sys.argv else os.path.join("/tmp", "sbl_audio_src")
        fetch(w)
    else:
        print(__doc__)
