#!/usr/bin/env python3
"""H67 gold-gate preparation: frozen stratified sample, segment export,
detector proposals (separate), scorer for H60's event metrics, synthetic
validation.
Phases: sample | proposals | score GOLD_JSON PROPOSALS_JSON MANIFEST_JSON |
        synthetic
Env: H67_SHARDS (comma parquet paths) H67_DIR (output, outside repo)
     H67_MODEL H67_WEIGHTS (top4_over.safetensors) for proposals.
No annotation claims; no pseudo-label hypothesis scoring."""
import os, sys, io, json, math, hashlib, random, collections
try:
    import numpy as np
except ImportError:  # the coverage check below needs only the standard library
    np = None

SEED = 67
TYPES = ['NSW_1','NSW_2','NSW_3','SW_Dana','SW_Luna','SW_Nana','SW_Neo',
         'SW_Nikita','SW_Shy','SW_Yosefa','unknown']
GATE = dict(recall=0.90, recall_overlap=0.80, precision=0.90,
            type_acc=0.85, onset_mae_s=0.050, low_snr_recall=0.70)
STRATA = ('mid', 'overlap', 'quiet')
NOT_CHECKED = ['two hours of audio in total',
    '30 minutes each of confirmed overlap-dense and quiet audio',
    'primary result on 2021+ segments only',
    'independence from development audio']
SR, NFFT, HOP, ROWS = 48000, 2048, 512, 160

def to_48k(x, sr):
    """Resample from the true source rate, so 48000 in the WAV header is true."""
    from scipy.signal import resample_poly
    g = math.gcd(SR, int(sr))
    return resample_poly(x, SR//g, int(sr)//g).astype('float32')

def spec_image(x48):
    """Spectrogram image plus the axis the viewer needs.
    Every STFT frame keeps its own column and every frequency bin lands in one
    of ROWS rows. Column c is centered on its frame center, so the image spans
    t_start..t_end (outer edges of the first and last column), which is slightly
    inside 0..duration. Rows span 0..fmax to within one 23 Hz bin."""
    from scipy.signal import spectrogram
    f, t, S = spectrogram(x48, SR, nperseg=NFFT, noverlap=NFFT-HOP)
    edges = np.linspace(0, len(f), ROWS+1).round().astype(int)
    db = np.maximum.reduceat(10*np.log10(S + 1e-12), edges[:-1], axis=0)
    lo, up = np.quantile(db, [0.05, 0.995])
    px = np.clip((db-lo)/(up-lo+1e-9)*255, 0, 255).astype('uint8')
    half = HOP/SR/2
    return dict(w=db.shape[1], h=ROWS, fmax=SR//2, duration=len(x48)/SR,
        t_start=float(t[0]-half), t_end=float(t[-1]+half),
        px=px[::-1].ravel().tolist())

def load_segments(paths):
    import pyarrow.parquet as pq, soundfile as sf
    segs = []
    for p in paths:
        t = pq.read_table(p)
        shard = os.path.basename(p)
        for i, r in enumerate(t.to_pylist()):
            x, sr = sf.read(io.BytesIO(r['audio']['bytes']),
                            dtype='float32', always_2d=False)
            if x.ndim > 1: x = x.mean(1)
            # density proxy: RMS + spectral flux on 2048-FFT frames
            rms = float(np.sqrt(np.mean(x**2)) + 1e-12)
            fr = np.abs(np.fft.rfft(
                x[:len(x)//2048*2048].reshape(-1, 2048) *
                np.hanning(2048), axis=1))
            flux = float(np.mean(np.maximum(np.diff(fr, axis=0), 0)))
            segs.append(dict(shard=shard, row=i, year=int(r['year']),
                hydrophone=r['hydrophone'], duration=float(r['duration']),
                start_time=float(r['start_time']), sr=int(sr),
                rms=rms, flux=flux, proxy=float(np.log10(rms) +
                np.log10(flux + 1e-12)), _x=x))
    return segs

def sample():
    paths = os.environ['H67_SHARDS'].split(',')
    out = os.environ['H67_DIR']; os.makedirs(out + '/segments', exist_ok=True)
    segs = load_segments(paths)
    for s in segs:
        s['sha'] = hashlib.sha256(
            np.round(s['_x'][:48000], 4).tobytes()).hexdigest()[:12]
    qs = np.quantile([s['proxy'] for s in segs], [0.25, 0.75])
    for s in segs:
        s['stratum'] = ('quiet' if s['proxy'] <= qs[0] else
                        'overlap' if s['proxy'] >= qs[1] else 'mid')
        s['leakage_risk'] = s['year'] <= 2020
    rng = random.Random(SEED)
    pools = collections.defaultdict(list)
    for s in segs: pools[(s['stratum'], s['year'], s['hydrophone'])].append(s)
    for v in pools.values(): rng.shuffle(v)
    quotas = {'overlap': 32*60, 'quiet': 32*60, 'mid': 56*60}  # 2.0 h
    picked, reserve = [], []
    # round-robin across year x hydrophone within stratum for balance
    for stratum, quota in quotas.items():
        keys = sorted(k for k in pools if k[0] == stratum)
        got, idx = 0.0, collections.Counter()
        while got < quota:
            progressed = False
            for k in keys:
                if idx[k] < len(pools[k]) and got < quota:
                    s = pools[k][idx[k]]; idx[k] += 1
                    if s['leakage_risk'] and sum(
                            p['duration'] for p in picked
                            if p['leakage_risk']) > 0.15*132*60:
                        reserve.append(s); continue
                    picked.append(s); got += s['duration']; progressed = True
            if not progressed: break
        for k in keys: reserve.extend(pools[k][idx[k]:idx[k]+5])
    rng.shuffle(picked)  # annotation order blind to stratum
    import soundfile as sf
    manifest = []
    for n, s in enumerate(picked):
        sid = f"gold-{n:03d}"
        x48 = to_48k(s['_x'], s['sr'])
        sf.write(f"{out}/segments/{sid}.wav", x48, SR, subtype='PCM_16')
        with open(f"{out}/segments/{sid}.spec.json", 'w') as fh:
            json.dump(spec_image(x48), fh)
        manifest.append(dict(id=sid, shard=s['shard'], row=s['row'],
            year=s['year'], hydrophone=s['hydrophone'],
            duration=round(s['duration'], 3), stratum_proxy=s['stratum'],
            leakage_risk=s['leakage_risk'], sha=s['sha'],
            wav=f"segments/{sid}.wav", spec=f"segments/{sid}.spec.json"))
    meta = dict(seed=SEED, shards=[os.path.basename(p) for p in paths],
        n_segments=len(manifest),
        total_s=round(sum(m['duration'] for m in manifest), 1),
        by_stratum={k: round(sum(m['duration'] for m in manifest
                    if m['stratum_proxy'] == k), 1) for k in quotas},
        by_year=dict(collections.Counter(m['year'] for m in manifest)),
        by_hydrophone=dict(collections.Counter(
            m['hydrophone'] for m in manifest)),
        leakage_s=round(sum(m['duration'] for m in manifest
                        if m['leakage_risk']), 1),
        reserve=[dict(shard=s['shard'], row=s['row'], year=s['year'],
                 hydrophone=s['hydrophone'], stratum_proxy=s['stratum'],
                 duration=round(s['duration'], 3)) for s in reserve[:60]],
        segments=manifest)
    json.dump(meta, open(out + '/manifest.json', 'w'), indent=1)
    print(json.dumps({k: v for k, v in meta.items()
                      if k not in ('segments', 'reserve')}, indent=1))

def proposals():
    """H66 top4_over detector, 1 s windows hop 0.25, thr 0.5, merged.
    Written separately; never shown in blind annotation mode."""
    import soundfile as sf, torch, torch.nn as nn
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    from h66_finetune_background import Trunk, Top, TYPES as T10, BG
    out = os.environ['H67_DIR']
    man = json.load(open(out + '/manifest.json'))
    trunk = Trunk(); top = Top(trunk.m, 8)
    from safetensors.torch import load_file
    top.load_state_dict(load_file(os.environ['H67_WEIGHTS'])); top.eval()
    props = []
    for m in man['segments']:
        x, sr = sf.read(f"{out}/{m['wav']}", dtype='float32')
        from scipy.signal import resample_poly
        from fractions import Fraction
        f = Fraction(44100, sr).limit_denominator(1000)
        x = resample_poly(x, f.numerator, f.denominator).astype('float32')
        wins, starts = [], []
        for st in np.arange(0, max(len(x)/44100 - 1.0, 0.01), 0.25):
            wins.append(x[int(st*44100):int((st+1)*44100)]); starts.append(st)
        P = []
        for i in range(0, len(wins), 64):
            _, h8, fl = trunk.batch(wins[i:i+64])
            with torch.no_grad():
                P.append(torch.softmax(top(torch.from_numpy(h8.astype('float32')),
                             torch.from_numpy(fl)),1).numpy())
        P = np.concatenate(P); pw = 1 - P[:, BG]
        det = pw >= 0.5
        i = 0
        while i < len(det):
            if not det[i]: i += 1; continue
            j = i
            while j + 1 < len(det) and det[j+1]: j += 1
            k = i + int(np.argmax(pw[i:j+1]))
            props.append(dict(segment=m['id'], onset=round(float(starts[i]), 3),
                offset=round(float(starts[j] + 1.0), 3),
                type=T10[int(np.argmax(P[k, :10]))],
                confidence=round(float(pw[k]), 4),
                stratum_proxy=m['stratum_proxy']))
            i = j + 1
        print(m['id'], len(props), flush=True)
    json.dump(props, open(out + '/proposals.json', 'w'), indent=1)
    print('proposals', len(props), 'per hour',
          round(len(props) / (man['total_s']/3600), 1))

def manifest_id(man):
    """Identifies the sample; manifestId() in h67-annotate.html gives the same."""
    rows = [[s.get(k) for k in ('id', 'shard', 'row', 'sha')]
            for s in man['segments']]
    return hashlib.sha256(json.dumps(rows, separators=(',', ':'),
                                     ensure_ascii=False).encode()).hexdigest()

def is_number(v):
    return (isinstance(v, (int, float)) and not isinstance(v, bool)
            and math.isfinite(v))

def input_problems(gold, props, man):
    """Reasons why the three files cannot be scored together (empty if none)."""
    ids = [s['id'] for s in man['segments']]
    out = coverage_problems(gold, ids)
    if out: return out
    rows = {(s.get('shard'), s.get('row')) for s in man['segments']}
    if not len(ids) == len(set(ids)) == len(rows) == man.get('n_segments'):
        out.append('manifest has repeated segments or not the declared number')
    if gold.get('manifest') != manifest_id(man) or gold.get('sample') != ids:
        out.append('gold was made with a different manifest')
    # proposals() ends its last window inside the audio, and the viewer clips
    # to it, so 10 ms only has to cover rounding
    end = {s['id']: s['duration'] + 0.01 for s in man['segments']}
    for name, events in (('gold', gold['marks']), ('proposal', props)):
        bad = sum(not (e.get('segment') in end and is_number(e.get('onset'))
                       and is_number(e.get('offset')) and
                       0 <= e['onset'] < e['offset'] <= end[e['segment']])
                  for e in events)
        if bad: out.append(f'{bad} {name} events outside the sample or their segment')
    bad = sum(not isinstance(m.get('uncertain', False), bool) for m in gold['marks'])
    if bad: out.append(f'{bad} gold events with an uncertain value not true or false')
    return out

def coverage_problems(gold, segments):
    """Reasons why gold is not a complete review of the sample (empty if it is).
    gold: h67-annotate.html export with 'reviews' and 'marks'. A mark-only list
    from the earlier tool cannot show which segments were reviewed."""
    if not isinstance(gold, dict) or 'reviews' not in gold or 'marks' not in gold:
        return ['gold has no review records (mark-only export)']
    if not segments: return ['no sample manifest to check coverage against']
    out, seen = [], collections.Counter(r.get('segment') for r in gold['reviews'])
    def add(what, ids):
        ids = sorted(set(map(str, ids)))
        if ids: out.append(f"{len(ids)} {what}: {', '.join(ids[:5])}" +
                           (', ...' if len(ids) > 5 else ''))
    add('sample segments not reviewed', set(segments) - set(seen))
    add('segments reviewed more than once', [k for k in seen if seen[k] > 1])
    add('reviews without a confirmed stratum', [r.get('segment')
        for r in gold['reviews'] if r.get('stratum') not in STRATA])
    add('reviews without an annotator', [r.get('segment')
        for r in gold['reviews'] if not r.get('annotator')])
    add('segments outside the sample', (set(seen) |
        {m['segment'] for m in gold['marks']}) - set(segments))
    return out

def score(gold, props, man):
    """Event metrics of H60. A pass does not cover NOT_CHECKED.
    gold: adjudicated export (see coverage_problems);
    marks and props: dicts segment,onset,offset,type[,snr,uncertain].
    man: the sample manifest. The stratum is the one confirmed in the segment's
    review. Uncertain gold excluded, counted.
    status is pass, fail or incomplete; incomplete never passes."""
    problems = input_problems(gold, props, man)
    if problems:  # marks alone cannot tell a miss from an unreviewed segment
        return dict(status='incomplete', problems=problems,
                    gate={'pass': False}, not_checked=NOT_CHECKED)
    n_marks = len(gold['marks'])
    strata = {r['segment']: r['stratum'] for r in gold['reviews']}
    gold = [dict(g, stratum=strata[g['segment']]) for g in gold['marks']
            if not g.get('uncertain')]
    pairs = []
    for gi, g in enumerate(gold):
        for pi, p in enumerate(props):
            if g['segment'] == p['segment'] and \
               abs(g['onset'] - p['onset']) <= 0.25 and \
               min(g['offset'], p['offset']) > max(g['onset'], p['onset']):
                pairs.append((abs(g['onset'] - p['onset']), gi, pi))
    mg, mp = set(), set()
    for d, gi, pi in sorted(pairs):
        if gi not in mg and pi not in mp: mg.add(gi); mp.add(pi)
    def rec(idxs): return (sum(i in mg for i in idxs) / len(idxs)
                           if idxs else None)
    ov = [i for i, g in enumerate(gold) if g.get('stratum') == 'overlap']
    sig = [i for i in mg if gold[i]['type'].startswith('SW_')]
    # matched proposal per gold
    match = {}
    for d, gi, pi in sorted(pairs):
        if gi in mg and pi in mp and gi not in match and \
           pi not in match.values(): match[gi] = pi
    r = dict(n_gold=len(gold), n_uncertain=n_marks-len(gold), n_props=len(props), n_matched=len(mg),
        recall=rec(range(len(gold))), recall_overlap=rec(ov),
        precision=(len(mp)/len(props) if props else None),
        type_acc=(float(np.mean([props[match[i]]['type'] == gold[i]['type']
                  for i in sig])) if sig else None),
        onset_mae_s=(float(np.mean([abs(gold[i]['onset'] -
                     props[match[i]]['onset']) for i in match]))
                     if match else None))
    n_missing = sum(not is_number(g.get('snr')) for g in gold)
    if n_missing:
        problems.append(f'{n_missing} of {len(gold)} gold events have no numeric SNR')
    elif len(gold) < 9:
        problems.append('fewer than 9 gold events: no SNR terciles')
    else:
        snr = [g['snr'] for g in gold]
        q = np.quantile(snr, [1/3, 2/3])
        r['snr_recall'] = [rec([i for i in range(len(gold))
            if (snr[i] <= q[0] if b == 0 else
                q[0] < snr[i] <= q[1] if b == 1 else snr[i] > q[1])])
            for b in range(3)]
        # H60: below 0.70, restrict to high SNR or model detection
        r['low_snr_recall_ok'] = r['snr_recall'][0] >= GATE['low_snr_recall']
    r['gate'] = dict(
        recall=r['recall'] is not None and r['recall'] >= GATE['recall'],
        recall_overlap=r['recall_overlap'] is not None and
            r['recall_overlap'] >= GATE['recall_overlap'],
        precision=r['precision'] is not None and
            r['precision'] >= GATE['precision'],
        type_acc=r['type_acc'] is not None and
            r['type_acc'] >= GATE['type_acc'],
        onset_mae=r['onset_mae_s'] is not None and
            r['onset_mae_s'] <= GATE['onset_mae_s'])
    r['gate']['pass'] = all(r['gate'].values()) and not problems
    r['status'] = ('incomplete' if problems else
                   'pass' if r['gate']['pass'] else 'fail')
    r['problems'] = problems
    r['not_checked'] = NOT_CHECKED
    return r

def synthetic():
    marks, props = [], []
    segments = ['s-overlap', 's-mid', 's-quiet']
    for i in range(200):
        on = float(i * 3); typ = TYPES[i % 10]
        seg = 's-overlap' if i < 60 else 's-mid'
        marks.append(dict(segment=seg, onset=on, offset=on+0.8, type=typ,
            snr=float(i % 30)))
        if i % 20 != 0:  # 95% recall
            props.append(dict(segment=seg, onset=on+0.03, offset=on+0.83,
                type=typ if i % 25 else 'SW_Neo', confidence=0.9))
    props += [dict(segment='s-mid', onset=1000+i*3, offset=1000.8+i*3,
              type='SW_Neo', confidence=0.6) for i in range(5)]
    # s-quiet is reviewed and has no whistles
    reviews = [dict(segment=s, stratum=s[2:], annotator='synthetic')
               for s in segments]
    man = dict(n_segments=3, segments=[dict(id=s, shard='synthetic', row=i,
               duration=1100.0) for i, s in enumerate(segments)])
    gold = dict(manifest=manifest_id(man), sample=segments, reviews=reviews,
                marks=marks)
    r = score(gold, props, man)
    print(json.dumps(r, indent=1, default=float))
    assert abs(r['recall'] - 0.95) < 1e-9 and r['status'] == 'pass'
    assert score(gold, props[:50], man)['status'] == 'fail'
    for bad in (marks, dict(gold, reviews=reviews[:2]), dict(
            gold, marks=[dict(m, snr=None) for m in marks])):
        b = score(bad, props, man)
        assert b['status'] == 'incomplete' and not b['gate']['pass']
    print('synthetic PASS')

if __name__ == '__main__':
    phase = sys.argv[1]
    if phase == 'sample': sample()
    elif phase == 'proposals': proposals()
    elif phase == 'synthetic': synthetic()
    elif phase == 'score':
        if len(sys.argv) != 5:
            sys.exit('usage: score GOLD_JSON PROPOSALS_JSON MANIFEST_JSON')
        gold, props, man = (json.load(open(p)) for p in sys.argv[2:5])
        r = score(gold, props, man)
        print(json.dumps(r, indent=1, default=float))
        if r['status'] == 'incomplete': sys.exit(2)
