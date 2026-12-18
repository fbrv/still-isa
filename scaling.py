"""Idealized costs in local task times. No actual parallel execution."""
import csv
import sys


def costs(n, workers, latency):
    """Equal chunks on a power-of-two number of workers."""
    if (workers < 1 or workers & (workers - 1) or n < workers
            or n % workers or latency < 0):
        raise ValueError("need equal nonempty chunks, power-of-two workers, latency >= 0")
    chunk = n // workers
    levels = workers.bit_length() - 1
    return {
        "chain": n,
        "map": chunk,
        "reduce": chunk - 1 + levels * (latency + 1),
        "messages": workers - 1,
    }


if __name__ == '__main__':
    out = csv.writer(sys.stdout, lineterminator='\n')
    out.writerow(['mode', 'inputs', 'workers', 'latency', 'chain', 'map',
                  'reduce', 'messages', 'reduce_speedup'])
    for mode in ('fixed', 'growing'):
        for latency in (0, 32, 256):
            for power in range(17):
                workers = 2 ** power
                n = 65536 if mode == 'fixed' else 1024 * workers
                row = costs(n, workers, latency)
                out.writerow([mode, n, workers, latency, *row.values(),
                              round((n - 1) / row['reduce'], 3)])
