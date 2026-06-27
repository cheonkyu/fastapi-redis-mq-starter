from contextlib import asynccontextmanager
from fastapi import FastAPI, HTTPException, Depends
from pydantic import BaseModel, Field
import redis.asyncio as aioredis
import json
import logging
from typing import Any, Dict

import config

# 로깅 설정
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("api")

# Lifespan: FastAPI 앱 시작/종료 시 Redis 연결 생명주기 관리
@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup: Redis 클라이언트 초기화 및 연결 테스트
    app.state.redis = aioredis.Redis(
        host=config.REDIS_HOST,
        port=config.REDIS_PORT,
        db=config.REDIS_DB,
        password=config.REDIS_PASSWORD,
        decode_responses=True
    )
    try:
        await app.state.redis.ping()
        logger.info("Connected to Redis successfully.")
        yield
    finally:
        # Shutdown: Redis 연결 안전하게 종료
        await app.state.redis.aclose()
        logger.info("Redis connection closed.")

app = FastAPI(
    title="FastAPI Redis MQ Boilerplate",
    description="Redis를 활용한 비동기 작업 큐 템플릿",
    version="1.0.0",
    lifespan=lifespan
)

# Redis 의존성 주입을 위한 의존성 함수
async def get_redis() -> aioredis.Redis:
    return app.state.redis

# 요청 데이터 검증 스키마
class TaskRequest(BaseModel):
    task_type: str = Field(..., description="수행할 작업의 유형", example="send_email")
    payload: Dict[str, Any] = Field(
        default_factory=dict, 
        description="작업 처리에 필요한 매개변수",
        example={"to": "user@example.com", "subject": "Hello"}
    )

@app.post("/tasks", status_code=202)
async def create_task(task: TaskRequest, redis: aioredis.Redis = Depends(get_redis)):
    """
    작업 데이터를 수신하여 Redis Queue에 적재(RPUSH)하고 즉시 응답을 반환합니다.
    """
    task_data = {
        "task_type": task.task_type,
        "payload": task.payload
    }
    
    # JSON 문자열로 변환하여 Redis List 우측에 Push (RPUSH)
    await redis.rpush(config.QUEUE_NAME, json.dumps(task_data))
    logger.info(f"Task pushed to queue '{config.QUEUE_NAME}': {task_data}")
    
    return {
        "status": "accepted",
        "message": "Task queued successfully",
        "queue": config.QUEUE_NAME
    }
