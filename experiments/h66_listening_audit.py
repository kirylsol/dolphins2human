"""Recount the H66 listening decisions and optionally check H67 row reuse."""

import argparse
import csv
import hashlib
import json
from collections import Counter
from pathlib import Path

# Original reviewer decisions in proposal rank order. Spaces separate tens.
# S single, M multiple, Y heard but count unclear, N none heard, U unsure.
NEON = (
    "MMMMNNMSMN SNNNNNSMNM NNMMNNMMNS NNSMNSMNNN NNNNNNNNSN NSMMNMNMMN NNNNNNNSNS MNSMNMNSNN MNMSMMSNNM MSNUNMNNNM",
    "MMMMNNNSMN NNNNSNSMNN NNSMNNNMNS MNMMMSNNNN NNNNSNNNSN NSYMNMNMMN SMSNNNNNNN MNNMNMNNNM MNMNMMNNNN MSSNNMNSSM",
    "SMMMNNNSMM NNNNNNNMNM NNSMNNMMNS NNMMMSMMNN NNNMNNNNNN NMNMNMNMMN NMNMNNNSNN MSSMNMNMNN MNSNMMNNNM NNNNNMNNNM",
)
ASTRA = "MMMMMUMSMS YNNNNNMMMM NNMMNUMMSM UNMMMSMSUM UNNNNNNUYN NSMMNSUMMN NMNNNUNSSN MMMMUMNNNN MNMYMSSUSM MUNSMMMNMM"

# Rank, zero-based row in train-00000, year and 44.1 kHz sample bounds.
ALERTS = Path(__file__).with_name("h66-listening-alerts.csv")
RATE = 44_100
DEVELOPMENT_ROWS = 86
MANIFEST_SHA256 = "ca99c5a8809aae7474168640229efcc3dc98fe91e7e7233befcf937c446f0b63"


def presence(code):
    return "Y" if code in "SMY" else code


def majority(votes):
    """Collapse presence before counting agreement on one versus several."""
    if votes.count("N") >= 2:
        return "N"
    if sum(presence(v) == "Y" for v in votes) < 2:
        return "U"
    for code in "SM":
        if votes.count(code) >= 2:
            return code
    return "Y"


def reviews():
    orders = [s.replace(" ", "") for s in (*NEON, ASTRA)]
    if any(len(s) != 100 or set(s) - set("SMYNU") for s in orders):
        raise ValueError("Expected four complete reviews of 100 intervals")
    return orders


def load_alerts(path=ALERTS):
    """Read the alert index and check it against the published ranking rule."""
    with path.open(newline="") as f:
        alerts = [{k: int(v) for k, v in r.items()} for r in csv.DictReader(f)]
    keys = [hashlib.sha256(f"H66-audit-v1/{a['row']}/{a['start_sample']}/{a['end_sample']}"
                           .encode()).hexdigest() for a in alerts]
    if [a["rank"] for a in alerts] != list(range(1, 101)) or keys != sorted(set(keys)):
        raise ValueError("Alert index does not follow the H66-audit-v1 ranking")
    if any(not 0 <= a["row"] < DEVELOPMENT_ROWS or a["start_sample"] >= a["end_sample"]
           for a in alerts):
        raise ValueError("Alert outside the development slice or without duration")
    if len({(a["row"], a["year"]) for a in alerts}) != len({a["row"] for a in alerts}):
        raise ValueError("A recording segment has more than one year")
    return alerts


def segment_report(alerts):
    """Where the alerts came from and how much one segment moves agreement."""
    *neon, astra = reviews()
    agreed, sizes, disputed = Counter(), Counter(), []
    for alert, *votes, other in zip(alerts, *neon, astra, strict=True):
        sizes[alert["row"]] += 1
        agreed[alert["row"]] += presence(majority(votes)) == presence(other)
        if votes == ["N"] * 3 and presence(other) == "Y":
            disputed.append(alert)
    total, n = sum(agreed.values()), len(alerts)
    # Unsure answers stay in the denominator.
    left_out = [100 * (total - agreed[r]) / (n - sizes[r]) for r in sizes]
    seconds = sum(a["end_sample"] - a["start_sample"] for a in alerts) / RATE
    print(f"Alerts {n}  segments {len(sizes)}  seconds {seconds:.1f}")
    print("Alerts by year", dict(sorted(Counter(a["year"] for a in alerts).items())))
    print(f"Agreement {total} of {n}  one segment left out "
          f"{min(left_out):.1f}% to {max(left_out):.1f}%")
    print("Disputed alerts", len(disputed), " segments", len({a["row"] for a in disputed}),
          " years", *sorted({a["year"] for a in disputed}))


def recount():
    orders = reviews()
    pairs, counts = Counter(), Counter()
    qualified = Counter()
    disputes = []
    for rank, (*neon, astra) in enumerate(zip(*orders, strict=True), 1):
        vote = majority(neon)
        # Keep disagreements between the two qualifying reviewers unresolved.
        a, _, c = map(presence, neon)
        qualified[a if a == c else "U", presence(astra)] += 1
        counts[vote] += 1
        pairs[presence(vote), presence(astra)] += 1
        if neon == ["N"] * 3 and presence(astra) == "Y":
            disputes.append(rank)
    print("Neon majority", dict(sorted(counts.items())))
    print("Astra", dict(sorted(Counter(orders[-1]).items())))
    for code in "YNU":
        print("Neon", code, "vs Astra Y N U", *(pairs[code, a] for a in "YNU"))
    print("All Neon N, Astra Y", *disputes)
    for code in "YNU":
        print("A/C", code, "vs Astra Y N U", *(qualified[code, a] for a in "YNU"))


def development(row):
    return row["shard"] == "train-00000.parquet" and 0 <= row["row"] < DEVELOPMENT_ROWS


def check_manifest(path, alerts, digest=MANIFEST_SHA256):
    raw = path.read_bytes()
    if hashlib.sha256(raw).hexdigest() != digest:
        raise ValueError("Expected the original H67 labeling-toolkit-v1 manifest")
    manifest = json.loads(raw)
    sample = manifest["segments"]
    all_rows = sample + manifest["reserve"]
    if len({(r["shard"], r["row"]) for r in all_rows}) != len(all_rows):
        raise ValueError("Duplicate segment in sample or reserve")
    reused = [r for r in sample if development(r)]
    heard = {a["row"]: a["year"] for a in alerts}
    if any(heard.get(r["row"], r["year"]) != r["year"] for r in all_rows if development(r)):
        raise ValueError("Alert index and H67 manifest disagree on a year")
    late = [r for r in sample if r["year"] >= 2021]
    remaining = [r for r in late if not development(r)]
    reserve = [r for r in manifest["reserve"] if r["year"] >= 2021 and not development(r)]

    def report(name, rows):
        seconds = sum(r["duration"] for r in rows)
        print(f"{name}  {len(rows)} rows  {seconds:.1f} s")

    report("Original", sample)
    report("Development", reused)
    report("With selected audio", [r for r in reused if r["row"] in heard])
    report("2021+", late)
    report("2021+ outside development rows", remaining)
    report("Additional reserve under same filters", reserve)
    report("2021+ outside entire first shard",
           [r for r in late if r["shard"] != "train-00000.parquet"])


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--manifest", type=Path, help="H67 manifest.json outside the checkout")
    args = parser.parse_args()
    alerts = load_alerts()
    recount()
    segment_report(alerts)
    if args.manifest:
        check_manifest(args.manifest, alerts)
