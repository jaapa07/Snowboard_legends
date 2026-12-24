"""pck.py a.pck [b.pck] : sizes of what is inside a Godot 4 package, by group; with two, what changed"""
import struct, sys, re, collections
def ls(p):
    f = open(p, 'rb'); assert f.read(4) == b'GDPC'; v, ma, mi, pa, fl = struct.unpack('<5I', f.read(20)); base, = struct.unpack('<Q', f.read(8)); f.read(64); n, = struct.unpack('<I', f.read(4)); o = {}
    for _ in range(n):
        l, = struct.unpack('<I', f.read(4)); s = f.read(l).rstrip(b'\0').decode(); off, sz = struct.unpack('<QQ', f.read(16)); f.read(20); o[re.sub(r'-[0-9a-f]{32}', '', s)] = sz
    return o
a = ls(sys.argv[1]); print(len(a), 'files', round(sum(a.values())/1e6, 1), 'MB')
if len(sys.argv) > 2:
    b = ls(sys.argv[2]); d = {k: a.get(k, 0) - b.get(k, 0) for k in set(a) | set(b)}; print('other package', round(sum(b.values())/1e6, 1), 'MB; difference', round(sum(d.values())/1e6, 1))
    for k, x in sorted(d.items(), key=lambda t: -abs(t[1]))[:45]: print('%+7.2f MB  now %.2f  %s' % (x/1e6, a.get(k, 0)/1e6, k))
else:
    for k, x in sorted(a.items(), key=lambda t: -t[1])[:60]: print('%.2f MB %s' % (x/1e6, k))
