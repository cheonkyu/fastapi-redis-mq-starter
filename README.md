# FastAPI + Redis Async MQ Starter

Redis List(`RPUSH` / `BRPOP`)를 활용한 단순하고 직관적인 비동기 메시지 큐(Message Queue) 프로젝트 템플릿입니다. Celery 등 무거운 서드파티 라이브러리 없이 `redis-py` 공식 라이브러리만을 사용하여 경량 비동기 큐를 직접 구현하였습니다.

## 프로젝트 구조

```text
.
├── config.py           # Redis 및 큐 전반 설정 관리
├── main.py             # FastAPI API 서버 (작업 등록 엔드포인트 `/tasks`)
├── worker.py           # 백그라운드 비동기 워커 (BRPOP Polling 및 작업 처리)
├── docker-compose.yml  # Redis 실행 환경 구성
└── pyproject.toml      # 파이썬 의존성 선언
```

## 실행 방법

### 1. Redis 실행 (Docker Compose)
Redis 서버를 Docker 컨테이너로 백그라운드에서 실행합니다.
```bash
docker compose up -d
```

### 2. 가상환경 활성화 및 의존성 설치
```bash
# 가상환경 활성화 (macOS/Linux)
source .venv/bin/activate

# 의존성 패키지 설치
pip install .
```

### 3. FastAPI API 서버 실행
API 서버를 실행하여 클라이언트로부터 비동기 작업을 접수할 수 있도록 대기합니다.
```bash
uvicorn main:app --reload --port 8000
```

### 4. 워커(Worker) 프로세스 실행
별도의 터미널 탭에서 워커를 실행하여 큐에 들어오는 작업을 실시간으로 꺼내서 처리합니다.
```bash
python worker.py
```

## API 사용법

### 작업 요청 생성 (`POST /tasks`)
클라이언트에서 비동기로 처리할 무거운 작업을 등록합니다.

```bash
curl -X POST "http://localhost:8000/tasks" \
     -H "Content-Type: application/json" \
     -d '{
       "task_type": "video_encoding",
       "payload": {
         "video_id": 12345,
         "format": "mp4",
         "resolution": "1080p"
       }
     }'
```

**응답 예시 (HTTP 202 Accepted):**
```json
{
  "status": "accepted",
  "message": "Task queued successfully",
  "queue": "tasks_queue"
}
```

워커의 콘솔 로그에 아래와 같이 비동기 작업이 3초 동안 시뮬레이션되어 완료되는 것을 확인할 수 있습니다:
```text
2026-06-27 11:15:00,123 - worker - INFO - Processing task 'video_encoding' with payload: {'video_id': 12345, 'format': 'mp4', 'resolution': '1080p'}
2026-06-27 11:15:03,125 - worker - INFO - Task 'video_encoding' completed successfully.
```
