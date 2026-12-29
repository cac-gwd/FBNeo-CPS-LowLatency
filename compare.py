"""Read paired, post-match diagnostic JSONs. No network access, no raw data in output."""
from games import GAMES
from diagnostics import _REASONS
import csv, json, math, re, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
def number(value):
    if type(value) not in (int, float) or not -1e12 < value < 1e12 or not math.isfinite(value):
        raise ValueError()
    return value

def row(d):
    if d.get('game') not in GAMES or d.get('protocol') not in (4,5) or (d['protocol']==4 and d['game']!='hsf2j') or type(d['guest']) is not bool:
        raise ValueError()
    if not re.fullmatch('[0-9a-f]{24}', d['match_id']) or d['family'] not in (4,6):
        raise ValueError()
    if d['seat'] not in (1,2) or d['delay'] not in range(4) or d['hold'] not in range(4):
        raise ValueError()
    if type(d['desync']) is not bool or d['reason'] not in _REASONS:
        raise ValueError()
    r = dict(game=d['game'],protocol=d['protocol'],match_id=d['match_id'], role='guest' if d['guest'] else 'host', end=d['reason'], desync=int(d['desync']))
    r['borderless']=int(d['borderless']) if type(d.get('borderless')) is bool else ''
    from diagnostics import summary
    clean=summary(d)
    for key in ('build','storage','fallback_reason'):r[key]=clean.get(key,'')
    r['video_diff_pct']=round(100*number(d['video_diff'])/number(d['video_checked']),3) if d.get('video_checked') and d.get('video_diff') is not None else ''
    for key in ('gap25','gap33','gap40','gap50','crc_mode','watch_scans','watch_fallback','fallback_frame','sim_rtt_ms','ra','display_max_ms','render_n','render_max_ms','deadline_over','video_checked','video_diff','confirmed','moves','pauses','final_gap','seat','family','delay','hold','frame','elapsed_s','game_fps','checks','jitter_sd_ms',
                'packet_gap_pct','rollbacks','mean_depth','maximum','wait_frames','wait_ms',
                'skipped','present_failures','audio_empty','audio_errors','write_gaps'):
        r[key] = number(d[key]) if d.get(key) is not None else ''
    if not r['frame'] or not r['elapsed_s'] or r['elapsed_s']<=0:
        raise ValueError()
    r['rollbacks_per_min'] = round(60*number(d['rollbacks'])/r['elapsed_s'], 2)
    for k in ('display_interval_ms','render_ms','ping_ms_p50_p95_p99','interval_ms','local_input_ms','local_present_ms','lead_estimate_frames'):
        t=d.get(k,[])
        if type(t) is not list or len(t) not in (0,3):
            raise ValueError()
        for j,q in enumerate(('p50','p95','p99')):
            r[k.split('_p50')[0]+'_'+q] = number(t[j]) if t else ''
    for depth in range(1,9):
        r['depth_'+str(depth)] = number(d['depth_counts'].get(str(depth),0))
    return r

def paired(data):
    sessions={}
    for d in data:
        r=row(d)
        sessions.setdefault(r['match_id'],[]).append(r)
    if not sessions:raise ValueError()
    for pair in sessions.values():
        if len(pair)!=2 or {r['seat'] for r in pair}!={1,2} or {r['role'] for r in pair}!={'host','guest'}:
            raise ValueError()
        if len({(r['family'],r['delay'],r['game'],r['protocol']) for r in pair})!=1:raise ValueError()
    return sorted([r for pair in sessions.values() for r in pair],key=lambda r:(r['delay'],r['match_id'],r['seat']))

def main():
    files=list((ROOT/'04-Logs').glob('*.json'))
    if len(files)>64 or any(f.is_symlink() or f.stat().st_size>65536 for f in files):
        raise ValueError()
    result=paired(json.loads(f.read_text(encoding='utf-8-sig')) for f in files)
    for i in range(1,10000):
        dest=ROOT/('comparison-%04d.csv'%i)
        if not dest.exists():break
    with dest.open('x',encoding='utf-8-sig',newline='') as stream:
        w=csv.DictWriter(stream,fieldnames=list(result[0]))
        w.writeheader()
        w.writerows(result)
    print('保存しました / Saved',dest.name,len(result)//2,'matches')
    if any(r['desync'] or not r['checks'] or r['end'] in ('timeout','error') for r in result):
        print('同期・切断理由を確認してください / Check desync, checks and end columns')
    for r in result:
        print(r['game'],r['role'],r['storage'] or '-',r['fallback_reason'] or '-', 'RA',r['ra'], 'gap>25ms',r['gap25'])

if __name__=='__main__':
    try:main()
    except (OSError,KeyError,TypeError,ValueError,RecursionError,OverflowError):
        print('04-Logs に対戦後のホストとゲストのJSONを各試合1組ずつ入れてください。重複や未接続の記録は対象外です。')
        sys.exit(1)
