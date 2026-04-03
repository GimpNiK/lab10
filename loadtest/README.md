## HTTP бенчмарки (FastAPI vs Gin)

Цель: сравнить время ответа на одинаковом эндпоинте:
- FastAPI: `GET http://localhost:8000/api/echo?msg=test`
- Gin: `GET http://localhost:8081/api/echo?msg=test`

Скрипт: `http_bench.ps1`

Перед запуском:
1. Запустите Gin (Go): `go run ./main.go` в папке `go/`
2. Запустите FastAPI: `python -m uvicorn app.main:app --port 8000` в папке `python/`

Примечание:
- Скрипт сначала пытается использовать `wrk`, если он установлен.
- Иначе пробует `ab`.
- Если ни `wrk`, ни `ab` нет, скрипт использует Python fallback: `http_fallback_bench.py` (async/httpx).

## Память (RSS/VMS)

Чтобы сравнить потребление памяти под нагрузкой:
1. Запустите оба сервиса (как в разделе “Перед запуском”).
2. Определите PID процессов `FastAPI` и `Gin` (например, в `Диспетчере задач`).
3. Во время прогона `http_bench.ps1` запустите:
   `python scripts/monitor_memory.py --pids <PID_FASTAPI>,<PID_GIN> --interval 0.5 --duration <D> --out memory.csv`

Где `<D>` — длительность нагрузки (например, `10` для `wrk -d10s`).

Скрипт сохранит CSV с выборками `rss_mb`/`vms_mb`. Дальше можно вручную построить график или сравнить среднее/максимум.

