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
- Если ни `wrk`, ни `ab` нет, скрипт завершится с сообщением.

