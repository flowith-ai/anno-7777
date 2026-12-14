"""Post-encode QC: inspect each video presentation timestamp and compare the entire score."""
import argparse, hashlib, json, re, subprocess, sys
from pathlib import Path
import numpy as np


def capture(c):return subprocess.check_output(c)


def audio(p):
    sr=24000
    args=['ffmpeg','-nostdin','-hide_banner','-v','error','-i',str(p),'-map','0:a:0','-ar',str(sr),'-ac','2','-f','f32le','-']
    return np.frombuffer(capture(args),dtype='<f4').reshape(-1,2).astype('float64')


def qc(master,score):
    a=Path(master);s=Path(score)
    meta=json.loads(capture(['ffprobe','-v','error','-show_streams','-show_format','-of','json',str(a)]))
    vi,au=(next(x for x in meta['streams'] if x['codec_type']==k) for k in ['video','audio'])
    assert (vi['codec_name'],vi['width'],vi['height'],vi['r_frame_rate'],vi['color_space'])==('h264',2560,1072,'24/1','bt709')
    assert (au['codec_name'],au['sample_rate'],au['channels'])==('aac','48000',2)
    # Decoding, rather than counting container packets, also catches truncated B-frames.
    ts=json.loads(capture(['ffprobe','-v','error','-select_streams','v:0','-show_frames','-show_entries','frame=best_effort_timestamp,duration,pkt_duration','-of','json',str(a)]))['frames']
    assert len(ts)==2880, f'Only {len(ts)} pictures decoded'
    pts=np.asarray([int(q['best_effort_timestamp']) for q in ts],dtype='i8')
    assert vi['time_base']=='1/24000' and (pts==np.arange(2880)*1000).all(), 'non-24fps spacing'
    r=audio(s);m=audio(a);n=min(len(r),len(m)); n0=24000; lags=[]; rs=[]; levels=[]
    for i in range(0,n,n0):
        x=r[i:min(i+n0,n)];y=m[i:min(i+n0,n)];
        e=(x*x).sum();g=(y*y).sum();
        if min(e,g)>0.001:
            rs.append(float(np.sum(x*y)/np.sqrt(e*g)));levels.append(float(10*np.log10(g/e)))
    locs=[24000*3,24000*25,24000*90,24000*61,24000*84,24000*117];
    for p in locs:
        r0=r[p:p+2048,0];m0=m[p-256:p+2048+256,0];lags.append(int(np.argmax(np.correlate(m0,r0,mode='valid'))-256))
    # AAC may pad a final partial access unit. Content before padding must align to the original.
    assert abs(len(m)-len(r))<.05*24000, (len(m),len(r))
    assert min(rs)>.91 and float(np.median(rs))>.993 and max(map(abs,lags))<=4, (min(rs),np.median(rs),lags)
    e=subprocess.run(['ffmpeg','-nostdin','-hide_banner','-i',str(a),'-map','0:a:0','-af','ebur128=peak=true','-f','null','-'],stdout=subprocess.DEVNULL,stderr=subprocess.PIPE,text=True,check=True).stderr.rsplit('Summary:',1)[-1]
    lu=re.search(r'I:\s*(-?[0-9.]+) LUFS',e);pk=re.search(r'Peak:\s*(-?[0-9.]+) dBFS',e)
    with a.open('rb') as f: checksum=hashlib.file_digest(f,'sha256').hexdigest()
    return {'file':a.name,'size_bytes':a.stat().st_size,'sha256':checksum,
            'duration_seconds':float(meta['format']['duration']), 'canvas_movie':{'width':2560,'height':1072,'fps':24,'decoded_frames':len(ts),'codec':'H.264','color': 'BT.709 limited','presentation_timestamps':'All 2880 evenly spaced; start at 0.'},
            'score':{'file':s.name,'codec':'AAC stereo 48 kHz','source_decoded_seconds':len(r)/24000,'aac_decoded_seconds':len(m)/24000,'score_packet_duration':float(au['duration']),
                     'whole_track_correlation_median':round(float(np.median(rs)),6),'whole_track_correlation_minimum':round(min(rs),6),'correlation_windows':len(rs),'matched_fraction':round(n/len(r),8),
                     'sample_offset_checks_24_kHz':lags,'median_gain_dB':round(float(np.median(levels)),4),'integrated_LUFS':float(lu.group(1)) if lu else None,'true_peak_dBTP':float(pk.group(1)) if pk else None}}


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('master');p.add_argument('score');p.add_argument('--write',type=Path);a=p.parse_args()
    result=qc(a.master,a.score); out=json.dumps(result,indent=2,ensure_ascii=False)+'\n'
    if a.write:a.write.write_text(out)
    print(out,end='')
