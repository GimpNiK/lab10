import argparse
import csv
import datetime as dt
import time

import psutil


def parse_pids(value: str):
    parts = [p.strip() for p in value.split(",") if p.strip()]
    return [int(p) for p in parts]


def main():
    parser = argparse.ArgumentParser(description="Sample RSS/VMS memory for one or more PIDs.")
    parser.add_argument("--pids", required=True, help="Comma-separated PIDs, e.g. 1234,5678")
    parser.add_argument("--interval", type=float, default=0.5, help="Sample interval seconds")
    parser.add_argument("--duration", type=float, default=10.0, help="Total sampling duration seconds")
    parser.add_argument("--out", default="memory_samples.csv", help="Output CSV file path")
    args = parser.parse_args()

    pids = parse_pids(args.pids)
    procs = {}
    for pid in pids:
        procs[pid] = psutil.Process(pid)

    start = time.time()
    end = start + args.duration

    with open(args.out, "w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(["timestamp", "pid", "rss_mb", "vms_mb"])

        while time.time() < end:
            ts = dt.datetime.now(dt.timezone.utc).isoformat()
            for pid, proc in procs.items():
                if not proc.is_running():
                    continue
                mem = proc.memory_info()
                rss_mb = mem.rss / (1024 * 1024)
                vms_mb = getattr(mem, "vms", 0) / (1024 * 1024)
                writer.writerow([ts, pid, f"{rss_mb:.3f}", f"{vms_mb:.3f}"])

            time.sleep(args.interval)

    print(f"Saved: {args.out}")


if __name__ == "__main__":
    main()

