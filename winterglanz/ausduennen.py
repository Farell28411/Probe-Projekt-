"""Verringert die Netzdichte der Figuren und uebertraegt die Knochengewichte. python ausduennen.py quelle ziel"""
import sys, os, numpy as np, fast_simplification as fs
from scipy.spatial import cKDTree
from multiprocessing import Pool
Q, Z = sys.argv[1:3]; os.makedirs(Z, exist_ok=True)
def lauf(n):
    r = dict(np.load(f'{Q}/{n}')); k = .28 if n[0] == 'p' else (.33 if n[0] == 't' else .55); V, F, W, M = [], [], [], []; o = 0
    for m in range(len(r['mats'])):
        f = r['f'][r['m'] == m]; u, i = np.unique(f, return_inverse=True); f = i.reshape(-1, 3); v = r['v'][u]
        if len(f) > 400 and str(r['mats'][m]) not in ('mund',):
            v2, f2 = fs.simplify(v.astype(np.float32), f.astype(np.int32), target_reduction=1-k, agg=3); w = r['w'][u][cKDTree(v).query(v2)[1]]
        else: v2, f2, w = v, f, r['w'][u]
        V.append(v2); F.append(f2+o); W.append(w); M.append(np.full(len(f2), m)); o += len(v2)
    r.update(v=np.concatenate(V).astype(np.float32), f=np.concatenate(F).astype(np.int32), w=np.concatenate(W).astype(np.float32), m=np.concatenate(M).astype(np.int32)); np.savez(f'{Z}/{n}', **r); return n, o
if __name__ == '__main__':
    with Pool(4) as p: print(p.map(lauf, sorted(f for f in os.listdir(Q) if f.endswith('.npz')), 1))
