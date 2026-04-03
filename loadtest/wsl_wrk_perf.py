import argparse
import json
import re
import subprocess
from datetime import datetime, timezone
from pathlib import Path


def to_wsl_path(p: Path) -> str:
    s = str(p.resolve())
    if len(s) >= 2 and s[1] == ":":
        drive = s[0].lower()
        rest = s[2:].lstrip("\\/").replace("\\", "/")
        return f"/mnt/{drive}/{rest}"
    return s


def run_wsl_bash(script: str, timeout_s: int) -> subprocess.CompletedProcess:
    return subprocess.run(
        ["wsl", "-e", "bash", "-lc", script],
        text=True,
        capture_output=True,
        timeout=timeout_s,
    )


def parse_wrk_output(text: str) -> dict:
    out = {}
    m = re.search(r"Requests/sec:\s+([0-9.]+)", text)
    if m:
        out["requests_per_sec"] = float(m.group(1))

    m = re.search(r"(\d+)\s+requests in\s+([0-9.]+)s", text)
    if m:
        out["requests"] = int(m.group(1))
        out["duration_reported_s"] = float(m.group(2))

    m = re.search(
        r"Socket errors:\s+connect\s+(\d+),\s+read\s+(\d+),\s+write\s+(\d+),\s+timeout\s+(\d+)",
        text,
    )
    if m:
        out["socket_errors"] = {
            "connect": int(m.group(1)),
            "read": int(m.group(2)),
            "write": int(m.group(3)),
            "timeout": int(m.group(4)),
        }

    dist = {}
    for pm in re.finditer(r"(?m)^\s*(\d{2})%\s+([0-9.]+)(us|ms)\s*$", text):
        p = int(pm.group(1))
        val = float(pm.group(2))
        unit = pm.group(3)
        dist[str(p)] = val / 1000.0 if unit == "us" else val
    if dist:
        out["latency_ms_percentiles"] = dist

    return out


def main():
    ap = argparse.ArgumentParser(description="Run wrk load tests from WSL and save output.")
    ap.add_argument("--duration", default="10s")
    ap.add_argument("--threads", type=int, default=4)
    ap.add_argument("--connections", type=int, default=50)
    ap.add_argument("--timeout", default="2s")
    ap.add_argument("--msg", default="wsl_wrk_test")
    ap.add_argument("--fastapi-port", type=int, default=8000)
    ap.add_argument("--gin-port", type=int, default=8081)
    ap.add_argument("--fastapi-path", default="/api/echo")
    ap.add_argument("--gin-path", default="/api/echo")
    ap.add_argument("--out-dir", default=None)
    args = ap.parse_args()

    repo_root = Path(__file__).resolve().parents[1]
    results_dir = Path(args.out_dir) if args.out_dir else (repo_root / "loadtest" / "results")
    results_dir.mkdir(parents=True, exist_ok=True)
    repo_root_wsl = to_wsl_path(repo_root)

    nameserver_ip = None
    try:
        cp = run_wsl_bash(
            f"cd '{repo_root_wsl}' && awk '/^nameserver /{{print $2; exit}}' /etc/resolv.conf",
            timeout_s=10,
        )
        ns = cp.stdout.strip()
        if ns:
            nameserver_ip = ns
    except Exception:
        nameserver_ip = None

    candidates = ["localhost", "127.0.0.1"]
    if nameserver_ip:
        candidates = [nameserver_ip, "localhost", "127.0.0.1"]

    ts = datetime.now(timezone.utc).strftime("%Y%m%d-%H%M%S")
    summary = {
        "timestamp_utc": ts,
        "duration": args.duration,
        "threads": args.threads,
        "connections": args.connections,
        "wrk_socket_timeout": args.timeout,
        "msg": args.msg,
        "candidates_tested": candidates,
        "results": {"fastapi": [], "gin": []},
    }

    def make_url(host: str, port: int, path: str) -> str:
        return f"http://{host}:{port}{path}?msg={args.msg}"

    for host in candidates:
        for service_name, port, path in [
            ("fastapi", args.fastapi_port, args.fastapi_path),
            ("gin", args.gin_port, args.gin_path),
        ]:
            url = make_url(host, port, path)
            out_file = results_dir / f"wrk_{service_name}_{host}_{ts}.txt"
            out_file_wsl = to_wsl_path(out_file)

            cmd = (
                f"cd '{repo_root_wsl}' && "
                f"wrk -t{args.threads} -c{args.connections} -d{args.duration} "
                f"--latency --timeout {args.timeout} "
                f"'{url}' > '{out_file_wsl}' 2>&1"
            )

            parsed = {}
            try:
                cp = run_wsl_bash(cmd, timeout_s=90)
                text = out_file.read_text(encoding="utf-8", errors="replace")
                parsed = parse_wrk_output(text)
                if cp.returncode != 0:
                    parsed["returncode"] = cp.returncode
            except Exception as e:
                parsed["error"] = str(e)

            parsed.update({"host": host, "url": url, "out_file": str(out_file)})
            summary["results"][service_name].append(parsed)

    summary_path = results_dir / f"wsl_wrk_summary_{ts}.json"
    summary_path.write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")
    print(str(summary_path))


if __name__ == "__main__":
    main()

