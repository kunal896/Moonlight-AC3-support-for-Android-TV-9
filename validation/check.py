"""Bench the tagged native encoder with 5 ms PCM input, both transports, and channel isolation."""
import ctypes as c
import json
from pathlib import Path
import subprocess as sp
import numpy as np
root = Path(__file__).resolve().parent
output = root.parent / 'testing-kit'
rate = 48000
slots = ['Front left','Front right','Center','Subwoofer','Surround left','Surround right']
duration = 3
# Silence before and after each label permits isolation measurements away from codec transients.
pcm = np.zeros((rate*duration*len(slots),6),dtype='<i2')
for k,name in enumerate(slots):
    middle = k*rate*duration + rate//2
    if k == 3:
        t=np.arange(rate*2)/rate
        y=np.sin(2*np.pi*55*t)*np.minimum(1,np.minimum(t,2-t)*12)*3500
    else:
        speech=sp.check_output(['ffmpeg','-v','error','-f','lavfi','-i',
            f'flite=text={name}:voice=slt','-ar',str(rate),'-ac','1','-f','s16le','-'])
        y=np.frombuffer(speech,dtype='<i2').astype(float)
        y*=5500/max(1,abs(y).max())
        t=np.arange(rate//2)/rate
        y=np.concatenate((y,np.zeros(rate//12),np.sin(2*np.pi*710*t)*np.sin(np.pi*t*2)**2*3500))
    pcm[middle:middle+len(y),k]=y
def run(args,data=None):
    return sp.run(['ffmpeg','-y','-v','error',*args],input=data,stdout=sp.PIPE,check=True).stdout
run(['-f','s16le','-ar','48000','-ch_layout','5.1','-i','pipe:0','-c:a','pcm_s16le',str(output/'Windows-speaker-check.wav')],pcm.tobytes())
enc=c.CDLL(str(root/'libptenc.so'))
def bind(name,rest,args):
    fn=getattr(enc,'ptenc_'+name); fn.argtypes=args;fn.restype=rest;return fn
ptr=c.c_void_p;num=c.c_int
create=bind('create',ptr,[num,num,num,num,num,c.c_char_p,c.c_size_t])
encode=bind('encode',num,[ptr,ptr,num,ptr,num]);maximum=bind('max_output',num,[ptr,num])
destroy=bind('destroy',None,[ptr])
raw=None
for iec in (0,1):
    err=c.create_string_buffer(256); handle=create(0,rate,6,448000,iec,err,len(err));assert handle,err.value
    pieces=[]
    for start in range(0,len(pcm),240):
        chunk=pcm[start:start+240]; limit=maximum(handle,len(chunk));out=c.create_string_buffer(max(1,limit))
        n=encode(handle,chunk.ctypes.data,len(chunk),out,limit);assert 0<=n<=limit,n
        pieces.append(out.raw[:n])
    destroy(handle); data=b''.join(pieces)
    if not iec:
        raw=data
        (root/'labels.ac3').write_bytes(raw)
    else:
        assert len(data)%6144==0
        unpacked=[]
        for i in range(0,len(data),6144):
            burst=data[i:i+6144];header=np.frombuffer(burst[:8],dtype='<u2')
            assert tuple(header[:2])==(0xf872,0x4e1f) and header[2]&255==1 and header[3]==1792*8
            unpacked.append(np.frombuffer(burst[8:8+1792],dtype='<u2').byteswap().tobytes())
            assert not any(burst[8+1792:])
        assert b''.join(unpacked)==raw
    decoded=run(['-f','spdif' if iec else 'ac3','-i','pipe:0','-f','s16le','-c:a','pcm_s16le','pipe:1'],data)
    audio=np.frombuffer(decoded,dtype='<i2').reshape(-1,6).astype(float)
    for ch,name in enumerate(slots):
        slot=audio[rate*duration*ch+rate//3:rate*duration*(ch+1)-rate//3]
        rms=np.mean(slot**2,axis=0)**0.5
        other=np.delete(rms,ch).max()
        assert np.argmax(rms)==ch and rms[ch]>100 and other < rms[ch]*0.02,(name,rms)
        print(('IEC' if iec else 'raw'),name,'active RMS',round(rms[ch],1),'max other',round(other,2))
filters=[]
for i,name in enumerate(slots):
    filters.append("drawtext=fontfile=/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf:text='%s':fontcolor=white:fontsize=56:x=(w-tw)/2:y=(h-th)/2:enable='between(t,%d,%d)'"%(name,duration*i,duration*(i+1)))
run(['-f','lavfi','-i','color=c=0x182631:s=960x540:r=25:d=18','-i',str(root/'labels.ac3'),'-vf',','.join(filters),'-c:v','libx264','-pix_fmt','yuv420p','-preset','veryfast','-c:a','copy',str(output/'Plex-optical-reference.mkv')])
