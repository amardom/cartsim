"""Domain-independent campaign IO and Monte Carlo helpers.

No simulation/study imports. IO and bootstrap behavior retain their previous
implementations. Campaign locking is POSIX-only and imports fcntl on use.
"""
import contextlib
import csv
import hashlib
import json
import math
import os
import random
import statistics

def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

def atomic_json(path,value):
    temporary=path.with_suffix('.tmp')
    with temporary.open('w') as stream:
        json.dump(value,stream,indent=2,allow_nan=False);stream.write('\n')
        stream.flush();os.fsync(stream.fileno())
    temporary.replace(path)

@contextlib.contextmanager
def coordinator_lock(out):
    import fcntl
    with (out/'.campaign.lock').open('a') as stream:
        try:fcntl.flock(stream,fcntl.LOCK_EX|fcntl.LOCK_NB)
        except BlockingIOError:raise ValueError('Campaign already has an active coordinator')
        try:yield
        finally:fcntl.flock(stream,fcntl.LOCK_UN)

def write_csv(path, rows):
    with path.open("w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=rows[0]); writer.writeheader(); writer.writerows(rows)

def bootstrap_mean_ci(values, seed=12345, repetitions=4000):
    if len(values) < 2 or not all(math.isfinite(v) for v in values):
        raise ValueError("Need at least two finite independent seed-level values")
    rng = random.Random(seed)
    means = sorted(statistics.fmean(rng.choices(values, k=len(values)))
                   for _ in range(repetitions))
    return means[int(.025 * repetitions)], means[int(.975 * repetitions)]

