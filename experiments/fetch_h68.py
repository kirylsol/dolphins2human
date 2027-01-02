"""Fetch just H68's columns from Mustun et al. (2026), OpenWhistle S01, CC BY 4.0.

Writes a reduced labels.csv and f0.csv outside the repo. Requires pyarrow.
No audio or images. Only session names are needed from the test split.
"""

import csv
import io
import json
import sys
import time
import urllib.request
from pathlib import Path
from tempfile import TemporaryFile

import pyarrow.parquet as pq

REPO = "dolphinteam/OpenWhistle-Classification-Finetuning"
REV = "1026daf811f1f134d98a977e0cdd1e1129692497"
TIMES = ["onset", "offset", "duration"]
TRACK = ["f0_time", "f0_hz", "f0_conf"]


def fetch(url, size, start, length):
    end = start + length - 1
    if not (0 <= start <= end < size and length <= 2_000_000):
        raise ValueError("unexpected column range")
    request = urllib.request.Request(url, headers={"Range": f"bytes={start}-{end}"})
    for wait in (15, 60, 300, 0):
        try:
            with urllib.request.urlopen(request, timeout=60) as f:
                if f.status != 206 or f.headers.get("Content-Range") != f"bytes {start}-{end}/{size}":
                    raise ValueError("server did not honor byte range")
                data = f.read(length + 1)
                if len(data) != length:
                    raise IOError("short range")
                return data
        except OSError as error:
            if not wait:
                raise
            print(f"{error}, retry in {wait}s", file=sys.stderr)
            time.sleep(wait)


def shard(path, size, split):
    url = f"https://huggingface.co/datasets/{REPO}/resolve/{REV}/{path}"
    tail = fetch(url, size, size - 8, 8)
    length = int.from_bytes(tail[:4], "little")
    footer = fetch(url, size, size - 8 - length, length) + tail
    meta = pq.read_metadata(io.BytesIO(footer))
    wanted = ["name"] if split == "test" else ["label", "name", *TIMES, *TRACK]
    # Keep offsets intact in a temporary sparse file. One range per row group
    # spans small scalar/track columns between the two large binary fields.
    with TemporaryFile() as f:
        f.write(b"PAR1")
        f.seek(size - len(footer))
        f.write(footer)
        for i in range(meta.num_row_groups):
            group = meta.row_group(i)
            columns = {c.path_in_schema.split(".")[0]: c for c in
                       (group.column(j) for j in range(group.num_columns))}
            first, last = columns[wanted[0]], columns[wanted[-1]]
            start = first.dictionary_page_offset
            n = last.dictionary_page_offset + last.total_compressed_size - start
            f.seek(start)
            f.write(fetch(url, size, start, n))
        pf = pq.ParquetFile(f)
        features = json.loads(pf.schema_arrow.metadata[b"huggingface"])["info"]["features"]
        return pf.read(columns=wanted).to_pylist(), features["label"]["names"]


def main(folder):
    if folder.resolve().is_relative_to(Path(__file__).resolve().parents[1]):
        raise ValueError("choose a new input folder outside the repo")
    url = f"https://huggingface.co/api/datasets/{REPO}/tree/{REV}/unbalanced"
    with urllib.request.urlopen(url, timeout=60) as f:
        sizes = {item["path"]: item["size"] for item in json.load(f)}
    folder.mkdir(parents=True)
    with (folder / "labels.csv").open("x", newline="") as l, (folder / "f0.csv").open("x", newline="") as f:
        labels, tracks = csv.writer(l), csv.writer(f)
        labels.writerow(["split", "index", "name", "label_name", *TIMES])
        tracks.writerow(["split", "index", "frame", *TRACK])
        for split, count in (("train", 6), ("validation", 2), ("test", 2)):
            idx = 0
            for i in range(count):
                path = f"unbalanced/{split}-{i:05d}-of-{count:05d}.parquet"
                print(path, flush=True)
                rows, names = shard(path, sizes[path], split)
                for row in rows:
                    label = names[row["label"]] if split != "test" else ""
                    labels.writerow([split, idx, row["name"], label, *(row.get(k) for k in TIMES)])
                    if split != "test":
                        for j, t in enumerate(zip(*(row[k] for k in TRACK), strict=True)):
                            tracks.writerow([split, idx, j, *t])
                    idx += 1


if __name__ == "__main__":
    main(Path(sys.argv[1]))
