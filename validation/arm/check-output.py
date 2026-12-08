from pathlib import Path
import subprocess
import numpy as np
root=Path(__file__).resolve().parent
for abi in ['arm','aarch64']:
    raw=(root/f'{abi}-0.audio').read_bytes()
    bursts=(root/f'{abi}-1.audio').read_bytes()
    assert len(bursts)==562*6144 and len(raw)==562*1792
    for n in range(562):
        s=bursts[6144*n:6144*(n+1)]
        assert s[:4]==bytes.fromhex('72f81f4e')
        assert int.from_bytes(s[4:6],'little')&255==1
        assert int.from_bytes(s[6:8],'little')==1792*8
        assert np.frombuffer(s[8:1800],dtype='<u2').byteswap().tobytes()==raw[n*1792:(n+1)*1792]
        assert not any(s[1800:])
    for fmt,data in [('ac3',raw),('spdif',bursts)]:
        codec=subprocess.run(['ffprobe','-v','error','-f',fmt,'-i','pipe:0','-show_entries','stream=codec_name,channels,channel_layout,bit_rate,sample_rate','-of','compact'],input=data,stdout=subprocess.PIPE,check=True).stdout.decode().strip()
        samples=subprocess.run(['ffmpeg','-v','error','-f',fmt,'-i','pipe:0','-f','s16le','-'],input=data,stdout=subprocess.PIPE,check=True).stdout
        audio=np.frombuffer(samples,dtype='<i2').reshape(-1,6).astype(float)
        assert len(audio)==562*1536
        print(abi,fmt,codec, 'frames=562')
        for i,label in enumerate(['FL','FR','C','LFE','SL','SR']):
            slot=audio[(3*i)*48000+16000:(3*i+3)*48000-16000]
            rms=np.sqrt(np.mean(slot*slot,axis=0));other=np.delete(rms,i).max()
            assert rms[i]>100 and other<0.02*rms[i]
            print(f'  {label}: active RMS {rms[i]:.1f}, max other RMS {other:.2f}')
