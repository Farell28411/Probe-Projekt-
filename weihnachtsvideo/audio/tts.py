"""Spricht audio/script.json mit freien Piper-Stimmen (Thorsten, Kerstin: CC0; Eva, Ramona, Karlsson: M-AILABS) ein.
Erzeugt je Zeile mehrere Takes und behält den, den die Spracherkennung am besten versteht.
Aufruf: tts.py <modellordner> <ausgabeordner> [teil/anzahl] [script.json]"""
import json,sys,os,re,difflib,numpy as np,soundfile as sf,sherpa_onnx
from scipy.signal import resample_poly
from piper import PiperVoice,SynthesisConfig
mdl,out=sys.argv[1:3]; part,parts=map(int,(sys.argv[3] if len(sys.argv)>3 else '0/1').split('/')); os.makedirs(out,exist_ok=True)
V={'daniel':'thorsten-medium','victoria':'kerstin-low','nicola':'eva_k-x_low','motsi':'ramona-low','llambi':'karlsson-low','jorge':'thorsten_emotional-medium'}
SPK={'jorge':0}; PITCH={'jorge':1.11}   # Sprecher-Nummer (0 = vergnügt), Tonhöhe
d=mdl+'/asr/sherpa-onnx-whisper-small/small-'
R=sherpa_onnx.OfflineRecognizer.from_whisper(encoder=d+'encoder.int8.onnx',decoder=d+'decoder.int8.onnx',tokens=d+'tokens.txt',language='de',num_threads=1)
norm=lambda s:re.sub(r'[^a-zäöüß ]','',s.lower().replace('-',' ').replace('é','e').replace('á','a')).strip()
def hear(x,sr):
    if sr!=16000: x=resample_poly(x,16000,sr).astype(np.float32)
    s=R.create_stream(); s.accept_waveform(16000,np.concatenate([x,np.zeros(8000,np.float32)])); R.decode_stream(s); return s.result.text
S=json.load(open(os.path.dirname(os.path.abspath(__file__))+'/'+(sys.argv[4] if len(sys.argv)>4 else 'script.json'))); T={}
for i,l in enumerate(S):
    if i%parts!=part: continue
    w=l['who']
    if w not in T: f=f'{mdl}/dl_{V[w]}/vits-piper-de_DE-{V[w]}/de_DE-{V[w]}.onnx'; T[w]=PiperVoice.load(f,config_path=f+'.json')
    txt=l['text'] if isinstance(l['text'],list) else [l['text']]; ref=l.get('ref',txt); best=(-1,)
    for k in range(6 if len(txt)>1 else 4):
        cs=list(T[w].synthesize(txt[k%len(txt)],syn_config=SynthesisConfig(speaker_id=SPK.get(w),length_scale=[1.0,1.05,1.1][k//2]*PITCH.get(w,1),noise_scale=.65,noise_w_scale=.75)))
        sr=cs[0].sample_rate; x=np.concatenate([a for c in cs for a in (c.audio_float_array,np.zeros(int(sr*.14),np.float32))])
        if w in PITCH: x=resample_poly(x,100,int(round(100*PITCH[w]))).astype(np.float32)
        nz=np.where(np.abs(x)>.01)[0]; x=x[max(0,nz[0]-400):nz[-1]+1500]; x=x/np.abs(x).max()*.9
        h=hear(x,sr); q=max(difflib.SequenceMatcher(None,norm(h),norm(r)).ratio() for r in ref)
        if q>best[0]: best=(q,x,sr,h,txt[k%len(txt)])
        if q>.985: break
    sf.write(f"{out}/{l['id']}.wav",best[1],best[2]); print(f"{l['id']:4} {best[0]:.2f} {len(best[1])/best[2]:.2f}s | {best[3].strip()} | {best[4] if len(txt)>1 else ''}",flush=True)
