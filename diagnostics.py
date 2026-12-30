"""Export only match counters and closed vocabularies. No free-form log text."""
import games
import math
import re

_COUNTS = set("""
gap25 gap33 gap40 gap50 crc_mode fallback_frame sim_rtt_ms charged_over watch_scans watch_fallback copied_pages protocol seat ra hold delay frame fps rollbacks maximum checks rtt jitter empty errors
waits elapsed_s game_fps probes_received jitter_sd_ms packet_gap_pct input_packets
mean_depth corrections wait_frames wait_ms skipped present_failures audio_empty
audio_errors write_gaps pauses moves final_gap display_max_ms render_n render_max_ms deadline_over video_checked video_diff confirmed
""".split())
_TRIPLES = ('display_interval_ms','render_ms','ping_ms_p50_p95_p99', 'lead_estimate_frames', 'interval_ms',
            'local_input_ms', 'local_present_ms')
_STATES = set("""
starting connecting finished ok interrupted port family address expired invite
protocol hsf2j.zip hsf2.zip desync rom game initial speed dip build profile retry
timeout used cancel route unknown options local process_exit emulator input_gap remote_close local_cancel
""".split())
_REASONS = {'completed','desync','local_cancel','timeout','remote_close','error','process_exit','input_gap','emulator'}


def _number(x):
    return type(x) in (float, int) and -1e15 < x < 1e15 and math.isfinite(x)


def _metrics(src, fields, triples=(), histogram=None):
    result = {k: src[k] for k in fields if k in src and
              (src[k] is None or _number(src[k]))}
    for k in triples:
        v = src.get(k)
        if type(v) is list and len(v) in (0, 3) and all(map(_number, v)):
            result[k] = list(v)
    hist = src.get(histogram)
    if histogram and type(hist) is dict:
        result[histogram] = {i: hist[i] for i in range(9)
                             if i in hist and type(hist[i]) is int and 0 <= hist[i] <= 10**9}
    return result


def summary(src):
    src = src.copy()
    out = _metrics(src, _COUNTS, _TRIPLES, 'depth_counts')
    for k in ('desync', 'disconnected', 'guest', 'borderless'):
        if type(src.get(k)) is bool:
            out[k] = src[k]
    for k, allowed in [('build',('alpha.4-rc1','alpha.5')),('storage',('watch','full')),
                       ('fallback_reason',('none','layout','allocation','query','address','reset','unknown')),('family', (4, 6, 'IPv4', 'IPv6')), ('game', games.GAMES),
                       ('mode', ('local',)), ('state', _STATES), ('reason', _REASONS)]:
        v = src.get(k)
        if type(v) in (str, int) and v in allowed:
            out[k] = v
    token = src.get('match_id')
    if type(token) is str and re.fullmatch('[0-9a-f]{24}', token):
        out['match_id'] = token
    if type(src.get('preflight')) is dict:
        out['preflight'] = _metrics(src['preflight'], ('ms','jitter','loss','grade','recommended'))
    if type(src.get('peers')) is list:
        out['peers'] = []
        for p in src['peers'][:2]:
            if type(p) is not dict:
                continue
            row = _metrics(p, ('role','ra','frames','fps','checks','rollbacks','maximum','waits'),
                           ('interval','pings'), 'depth')
            if type(p.get('cadence')) is dict:
                m=p['cadence']
                row['cadence']=_metrics(m,('presented','max_ms','above25','above40','checks',
                    'frames','settled_above25','settled_max_ms','deepest','rb5plus','corrections','wait_ms','empty','ra'),('interval_ms',))
                row['cadence'].update(_metrics(m,_COUNTS, _TRIPLES,'depth_counts'))
                for key,values in [('storage',('watch','full')),('build',('alpha.4-rc1','alpha.5')),('fallback_reason',('none','layout','allocation','query','address','reset','unknown'))]:
                    if type(m.get(key)) is str and m[key] in values:row['cadence'][key]=m[key]
                if type(m.get('hidden')) is bool:row['cadence']['hidden']=m['hidden']
                if type(m.get('reason')) is str and m.get('reason') in _REASONS:row['cadence']['reason']=m['reason']
            if type(p.get('audio')) is dict:
                row['audio'] = _metrics(p['audio'], ('predicted','submitted','preconvert',
                                                    'writes','write_gaps','empty','errors'))
            if p.get('error'):
                row['error'] = 'error'
            out['peers'].append(row)
    return out
