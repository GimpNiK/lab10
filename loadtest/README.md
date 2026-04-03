## Performance Testing (FastAPI vs Gin)

This folder contains scripts for the lab tasks:
- compare response speed under load;
- prepare performance test artifacts;
- compare memory usage during load.

### Endpoints under test
- FastAPI: `GET /api/echo?msg=test` (default port `8000`)
- Gin: `GET /api/echo?msg=test` (default port `8081`)

## 1) Windows load test (`wrk/ab`) - `http_bench.ps1`

Script: `http_bench.ps1`

It tries tools in this order:
1. `wrk` (preferred)
2. `ab` (ApacheBench)
3. Python fallback (`http_fallback_bench.py`) if neither `wrk` nor `ab` is available

### Run
```powershell
powershell -File .\loadtest\http_bench.ps1
```

Custom params:
```powershell
powershell -File .\loadtest\http_bench.ps1 -Duration 15s -Threads 8 -Connections 100 -Requests 30000 -Concurrency 200
```

Results are saved to: `loadtest/results/`

## 2) WSL load test (`wrk`) - `bench_fastapi_vs_gin.sh`

Script: `bench_fastapi_vs_gin.sh`

### Run inside WSL
```bash
cd /mnt/c/Users/ПК/Desktop/lab10/loadtest
chmod +x bench_fastapi_vs_gin.sh
./bench_fastapi_vs_gin.sh
```

With custom params:
```bash
HOST=localhost DURATION=20s THREADS=8 CONNECTIONS=100 ./bench_fastapi_vs_gin.sh
```

## 3) Structured WSL benchmark output - `wsl_wrk_perf.py`

Script runs `wrk` from WSL and writes:
- raw outputs for each host/service pair;
- summary JSON.

### Run
```powershell
cd .\loadtest
python wsl_wrk_perf.py --duration 10s --threads 4 --connections 50
```

## 4) Memory sampling during load

Script: `python/scripts/monitor_memory.py`

### Run (example)
```powershell
python .\python\scripts\monitor_memory.py --pids 1234,5678 --interval 0.5 --duration 20 --out .\loadtest\results\memory_samples.csv
```

Then compare RSS/VMS values between FastAPI and Gin.

