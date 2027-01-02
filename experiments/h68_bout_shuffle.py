"""H68: within-type, within-minute control for H3o B. See h68-bout-shuffle-plan.md.

python3 -I experiments/h68_bout_shuffle.py INPUT
INPUT is the reduced S01 export from fetch_h68.py or the full H3o export.
"""

from __future__ import annotations

import csv
import hashlib
import sys
from collections import Counter, defaultdict
from datetime import datetime
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from h3_bout_repetition import FAR, dtw_batch, make_pairs

DRAWS = 4999
HASHES = {
    # labels.csv and f0.csv, respectively. Reject the wrong split or revision.
    ("955416d75d2cfa4a2c4b2b977728dd9920736f7c8473d4f26bd3308af516bd89",
     "13465fe18aaf5c89c8dc346ed3e6889d298459ed770a09b6e76002a167616bef"),
    ("55fd5fe38b15d9573840b370601c6c4456a0ad0ffc32f6f5b14f70f628feaafa",
     "0b4cf15fe25432582b505ef7a6386d3f6d9af58f02cf4a48f48bc64ca643b3cb"),
}


def day(name):
    if name == "13-11-19-1221":  # as in H28
        return "2019-11-13"
    return datetime.strptime(name[4:15], "%d_%b_%Y").date().isoformat()


def outside_test_days(sessions):
    if any(len({r["split"] for r in rows}) != 1 for rows in sessions.values()):
        raise ValueError("session in multiple splits")
    split = {s: rows[0]["split"] for s, rows in sessions.items()}
    test_days = {day(s) for s in sessions if split[s] == "test"}
    for part in ("test", "train", "validation"):
        names = [s for s in sessions if split[s] == part]
        keep = [s for s in names if day(s) not in test_days]
        for label, group in (("all", names), ("outside test dates", keep)):
            print(part, label, len({day(s) for s in group}), "days,", len(group), "sessions,",
                  sum(len(sessions[s]) for s in group), "labels")
    return {s: rows for s, rows in sessions.items() if day(s) not in test_days}


def load(folder):
    files = [folder / f for f in ("labels.csv", "f0.csv")]
    if tuple(hashlib.sha256(f.read_bytes()).hexdigest() for f in files) not in HASHES:
        raise ValueError("unexpected S01 inputs, see H68 in experiments/README.md")
    sessions = defaultdict(list)
    with files[0].open(newline="") as f:
        for r in csv.DictReader(f):
            sessions[r["name"]].append(r)
    kept = outside_test_days(sessions)
    tracks = {(r["split"], r["index"]): [] for rows in kept.values() for r in rows
              if r["label_name"].startswith("SW_")}
    with files[1].open(newline="") as f:
        for r in csv.DictReader(f):
            key = r["split"], r["index"]
            if key in tracks and float(r["f0_conf"]) >= .1 and float(r["f0_hz"]) > 0:
                tracks[key].append((float(r["f0_time"]), float(r["f0_hz"])))
    return kept, tracks


def distances(shapes):
    """H3o shape term, in chunks to bound the DTW working set."""
    x = np.asarray(shapes)
    x = x - x.mean(axis=1, keepdims=True)
    dist = np.zeros((len(x), len(x)))
    i, j = np.triu_indices(len(x), 1)
    for start in range(0, len(i), 2000):
        a, b = i[start:start + 2000], j[start:start + 2000]
        dist[a, b] = dtw_batch(x[a], x[b])
    return dist + dist.T


def shuffle(onsets, rng, draws=DRAWS):
    """Row zero is observed. Each subsequent row maps time slots to shape indices."""
    minute = np.floor(onsets / 60)
    p = np.tile(np.arange(len(onsets)), (draws + 1, 1))
    for block in np.unique(minute):
        slots = np.flatnonzero(minute == block)
        if len(slots) > 1:
            p[1:, slots] = rng.permuted(p[1:, slots], axis=1)
    return p


def movable(onsets, i, j):
    """Can the unordered pair change? Swapping just the two has no effect."""
    minute = np.floor(onsets / 60)
    return np.count_nonzero((minute == minute[i]) | (minute == minute[j])) > 2


def score_session(rows, tracks, rng, counts):
    by_type = defaultdict(list)
    for r in sorted(rows, key=lambda x: (float(x["onset"]), int(x["index"]))):
        label = r["label_name"]
        if not label.startswith("SW_"):
            counts["NSW"] += 1
            continue
        frames = tracks[r["split"], r["index"]]
        if float(r["duration"]) < .05 or len(frames) < 5:
            counts["abstain"] += 1
            continue
        t, hz = np.asarray(frames).T
        shape = np.interp(np.linspace(t[0], t[-1], 30), t, np.log(hz))
        by_type[label].append((float(r["onset"]), float(r["offset"]), float(r["duration"]), shape))

    groups = []
    for label, events in sorted(by_type.items()):
        onset, offset, duration, shapes = zip(*events)
        onset = np.asarray(onset)
        near, far = make_pairs(onset, np.asarray(offset), FAR)
        valid = [i for i in range(len(events)) if near[i] >= 0 and len(far[i])]
        counts["retained"] += len(events)
        counts["no near"] += int((near < 0).sum())
        counts["near but no far"] += int((near >= 0).sum()) - len(valid)
        if valid:
            groups.append((label, onset, duration, shapes, near, far, valid))
    n = sum(len(g[-1]) for g in groups)
    span = np.ptp([float(r["onset"]) for r in rows])
    if n < 10 or span < 600:
        counts["anchors in excluded sessions"] += n
        reason = "both" if n < 10 and span < 600 else "span" if span < 600 else "anchors"
        counts["sessions excluded for " + reason] += 1
        return n, span, None

    scores, composite = [], []
    for label, onset, duration, shapes, near, far, valid in groups:
        counts[label] += len(valid)
        dist = distances(shapes)
        p = shuffle(onset, rng)
        logd = np.log(duration)
        for i in valid:
            j, k = near[i], far[i]
            counts["movable"] += int(movable(onset, i, j))
            dn = dist[p[:, i], p[:, j]]
            df = dist[p[:, i, None], p[:, k]]
            scores.append(dn - np.median(df, axis=1))
            counts["negative anchors"] += int(scores[-1][0] < 0)
            cost = dist[i] + .15 * np.abs(logd[i] - logd)
            composite.append(cost[j] - np.median(cost[k]))
    return n, span, (np.median(scores, axis=0), np.median(composite))


def by_day(stats):
    groups = defaultdict(list)
    for name, value in stats.items():
        groups[day(name)].append(value)
    return np.array([np.median(groups[d], axis=0) for d in sorted(groups)])


def verdict(days, fraction, low, high, p):
    if days < 10:
        return "inconclusive (abstain)"
    if fraction >= .7 and high < 0 and p <= .025:
        return "supported"
    if low > -.01:
        return "failed (0.01 target)"
    return "inconclusive"


def main(folder):
    sessions, tracks = load(folder)
    rng, boot = [np.random.default_rng(s) for s in np.random.SeedSequence(68).spawn(2)]
    scores, composite, anchors = {}, {}, {}
    counts = Counter()
    print(len(sessions), "sessions on", len({day(s) for s in sessions}), "distinct non-test days")
    print("session split labels span_s anchors shape_delta null_median with_duration")
    for s, rows in sorted(sessions.items()):
        n, span, result = score_session(rows, tracks, rng, counts)
        print(s, rows[0]["split"], len(rows), f"{span:.1f}", n, end=" ")
        if result is None:
            print("excluded")
            continue
        anchors[s] = n
        scores[s], composite[s] = result
        print(f"{scores[s][0]:+.6f} {np.median(scores[s][1:]):+.6f} {composite[s]:+.6f}")
    print(dict(counts))
    for part in ("train", "validation"):
        group = [s for s in scores if sessions[s][0]["split"] == part]
        print(part, "qualified", len({day(s) for s in group}), "days,", len(group), "sessions,",
              sum(anchors[s] for s in group), "anchors")
    if not scores:
        print("inconclusive (no qualifying sessions)")
        return
    daily = by_day(scores)
    pooled = np.median(daily, axis=0)
    obs, null = pooled[0], pooled[1:]
    tail = int(np.count_nonzero(null <= obs))
    p = (1 + tail) / (DRAWS + 1)
    neg = sum(int(v[0] < 0) for v in scores.values())
    ci = np.percentile(np.median(boot.choice(daily[:, 0], (10000, len(daily))), axis=1), [2.5, 97.5])
    print(f"{sum(anchors.values())} anchors, {neg}/{len(scores)} negative sessions, {len(daily)} days")
    print(int((daily[:, 0] < 0).sum()), "negative days")
    print(f"observed {obs:+.6f}, day CI [{ci[0]:+.6f}, {ci[1]:+.6f}], with duration {np.median(by_day(composite)):+.6f}")
    print(f"null median {np.median(null):+.6f}, tail {tail}/{DRAWS}, p={p:.4f}")
    if len(daily) > 1:
        loo = [np.median(np.delete(daily[:, 0], i)) for i in range(len(daily))]
        largest = max(anchors, key=anchors.get)
        rest = by_day({s: v[0] for s, v in scores.items() if s != largest})
        print(f"omit one day {min(loo):+.6f} to {max(loo):+.6f}, omit {largest} {np.median(rest):+.6f}")
    print(verdict(len(daily), neg / len(scores), *ci, p))


if __name__ == "__main__":
    main(Path(sys.argv[1]))
