"""Recover portable packet caches from the exact approved sibling film in a compact canvas copy."""
from pathlib import Path
from verify import digest, need, packet_digest, require_tools, run


def materialize(approved, dest, manifest):
    require_tools()
    approved=Path(approved).resolve();dest=Path(dest).resolve();dest.mkdir(parents=True,exist_ok=True)
    need(approved.is_file(),f'The compact canvas copy needs the approved sibling film: {approved.name}. Use the standalone export when you move it.')
    need(digest(approved)==manifest['approved_source']['sha256'],'The sibling film does not match the approved 2:00 master. Supply the original with --approved.')
    clips=dest/'assets/master_cache/2560';last=dest/'assets/master_cache/title_default';clips.mkdir(parents=True,exist_ok=True);last.mkdir(parents=True,exist_ok=True)
    def ff(*args):run(['ffmpeg','-nostdin','-v','error','-y',*args])
    ff('-i',approved,'-map','0:v:0','-c','copy','-f','segment','-segment_times','55,102,112.416667',
       '-segment_time_delta','0.000010','-reset_timestamps','1','-segment_format_options','video_track_timescale=24000:avoid_negative_ts=disabled',dest/'slice_%02d.mp4')
    for i,name in enumerate(('S1','S2','S3','S4')):
        f=dest/f'slice_{i:02}.mp4';p=last/'S4_2560.mp4' if i==3 else clips/f'{name}.mp4'
        ff('-i',f,'-map','0:v:0','-c','copy','-avoid_negative_ts','disabled','-video_track_timescale','24000','-movflags','+faststart',p)
        f.unlink()
    ff('-i',approved,'-map','0:a:0','-c','copy','-movflags','+faststart',dest/'assets/approved_motion_audio.m4a')
    return dest


def restored_assets(temp, manifest):
    names=[(f'assets/master_cache/2560/S{i}.mp4',manifest['segments'][f'S{i}'],'v:0') for i in range(1,4)]
    names.extend([('assets/master_cache/title_default/S4_2560.mp4',manifest['approved_title'],'v:0'),
                  ('assets/approved_motion_audio.m4a',manifest['audio'],'a:0')])
    result={}
    for rel,record,stream in names:
        p=temp/rel
        need(packet_digest(p,stream)==record['packet_sha256'],f'The restored packets for {p.name} do not match the approved film')
        result[Path(rel)]=p
    return result
