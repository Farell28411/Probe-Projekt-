"""Erfundene Besetzung. Jede Figur ist frei gestaltet, keine reale Person ist Vorlage."""
import sys, os, numpy as np
from multiprocessing import Pool
import figuren as fg
C = {
 # Moderation
 'mila':   (dict(f=True, h=1.73, kleid='robe', haar='bob', schmuck=True, gesicht=dict(laecheln=.8, wange=1.1)), dict(haut='8c5f48', haar='15100e', iris='3b2413', lippen='a0202e', stoff='7d0f2a')),
 'jonas':  (dict(h=1.86, kleid='anzug', haar='scheitel', bart=True, gesicht=dict(laecheln=.7)), dict(haut='e2ab8b', haar='8e3d14', iris='3d6b52', lippen='b56c5c', stoff='0f4a34', revers='07231a', fliege='c9a13b', hose='0a1f19')),
 # Jury
 'valentin': (dict(h=1.80, kleid='frack', haar='tolle', federn=True, fuelle=.92, gesicht=dict(laecheln=1., brille=True, brillen_r=.0285, braue=-.8, nase=1.2, laenge=.012)), dict(haut='d99b78', haar='0f8f96', iris='2f6fa0', lippen='c25a6a', stoff='e0457b', revers='f2b632', hemd='fff1c9', fliege='16a3a0', hose='5b2a8a', brille='f2b632', braue='0b5f66')),
 'rosalie': (dict(f=True, h=1.68, fuelle=1.14, kleid='robe', haar='locken', schmuck=True, gesicht=dict(laecheln=1., wange=1.18, kiefer=.96)), dict(haut='eab596', haar='b5441a', iris='4f7a3a', lippen='c8283a', stoff='d98a1e')),
 'konrad': (dict(h=1.84, kleid='anzug', haar='scheitel', gesicht=dict(laecheln=-.5, brille=True, brillen_r=.0225, braue=1.1, brauendicke=1.5, auge=.78, kiefer=1.14, laenge=.010, nase=1.15)), dict(haut='dca588', haar='5d6168', iris='5a7180', lippen='a86a5e', stoff='1c2a44', revers='0b1120', fliege='0b1120', hose='1b1c21', brille='2a2a2e', braue='43464c')),
}
for i, (hr, ha, hf) in enumerate((('scheitel','e0ab8c','2a1a10'), ('kurz','8a5636','0f0b0a'), ('scheitel','efc4a6','a57a3c'))):
    C[f'tm{i}'] = (dict(h=1.82+.02*i, kleid='frack', haar=hr, fuelle=.92, gesicht=dict(laecheln=1., braue=-.9)), dict(haut=ha, haar=hf, iris='4a3524', lippen='b06a5c', stoff='f3eee2', revers='c9a13b', fliege='b3122a', hose='14151b', hemd='ffffff'))
for i, (hr, ha, hf) in enumerate((('dutt','f0c3a5','c79a4a'), ('zopf','a86f4a','1a100c'), ('dutt','e3ad8c','5a2a14'))):
    C[f'tf{i}'] = (dict(f=True, h=1.70, kleid='tanz', haar=hr, fuelle=.92, schmuck=True, stern=True, gesicht=dict(laecheln=1., braue=-.9)), dict(haut=ha, haar=hf, iris='3a5a78', lippen='c01830', stoff='c4122f'))
pu = np.random.default_rng(3)
for i in range(14):
    f = i % 2 == 0; hr = (['bob','lang','locken','zopf','lang','dutt','bob'] if f else ['kurz','scheitel','kurz','tolle','scheitel','kurz','scheitel'])[i//2]
    C[f'p{i}'] = (dict(f=f, h=(1.67 if f else 1.79)+pu.uniform(-.05,.05), fuelle=pu.uniform(.95,1.22), kleid=['pulli','anzug','hemd','pulli'][(i//2) % 4], fliege=i % 4 == 3, haar=hr, bart=(not f and i % 6 == 1), gesicht=dict(braue=-.7, laecheln=pu.uniform(.6,1.1), kiefer=pu.uniform(.88,1.1), nase=pu.uniform(.85,1.2), wange=pu.uniform(.95,1.15), brille=i in (3,8,11))), None)
if __name__ == '__main__':
    ziel = sys.argv[1]; os.makedirs(ziel, exist_ok=True); namen = sys.argv[2:] or list(C)
    def bau(a):
        i, n = a; r = fg.figur(C[n][0], i, n[0] == 'p' and n[1:].isdigit()); np.savez(f'{ziel}/{n}.npz', **r); return n, len(r['v'])
    with Pool(4) as p: print(p.map(bau, list(enumerate(namen)), 1))
