import asyncio
import json
import logging
import signal
import redis.asyncio as aioredis

import config

# 로깅 설정
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s"
)
logger = logging.getLogger("worker")

class Worker:
    def __init__(self):
        self.redis: aioredis.Redis | None = None
        self.is_running = True

    async def connect_redis(self):
        """Redis 서버 연결 및 연결 상태 체크"""
        self.redis = aioredis.Redis(
            host=config.REDIS_HOST,
            port=config.REDIS_PORT,
            db=config.REDIS_DB,
            password=config.REDIS_PASSWORD,
            decode_responses=True
        )
        await self.redis.ping()
        logger.info("Worker connected to Redis.")

    async def process_task(self, task_data: dict):
        """실제 비즈니스 로직 처리 (3초 대기 시뮬레이션)"""
        task_type = task_data.get("task_type")
        payload = task_data.get("payload")
        logger.info(f"Processing task '{task_type}' with payload: {payload}")
        
        # 3초 대기 (무거운 작업 시뮬레이션)
        await asyncio.sleep(3)
        
        logger.info(f"Task '{task_type}' completed successfully.")

    async def start(self):
        """무한 루프 돌며 BRPOP으로 작업 수신 및 처리"""
        await self.connect_redis()
        logger.info(f"Worker started. Monitoring queue: '{config.QUEUE_NAME}'")
        
        while self.is_running:
            try:
                # BRPOP을 사용하여 Redis List 좌측(LPOP 대용)의 데이터를 차단 대기(Blocking Pop)하며 수집
                # timeout=1 설정으로 1초마다 루프 탈출 신호(is_running) 확인 가능
                result = await self.redis.brpop(config.QUEUE_NAME, timeout=1)
                
                if result:
                    # BRPOP 반환 형식: (key, value)
                    _, value = result
                    task_data = json.loads(value)
                    await self.process_task(task_data)
                    
            except asyncio.CancelledError:
                logger.info("Worker loop cancelled.")
                break
            except Exception as e:
                logger.error(f"Error occurred during task processing: {e}")
                # 에러 발생 시 커넥션 유실 등을 대비해 1초 대기 후 재시도
                await asyncio.sleep(1)

    async def shutdown(self):
        """리소스 정리 및 Redis 커넥션 종료"""
        logger.info("Stopping worker gracefully...")
        self.is_running = False
        if self.redis:
            await self.redis.aclose()
            logger.info("Worker Redis connection closed.")

async def main():
    worker = Worker()
    
    # Graceful Shutdown 신호 처리 등록
    loop = asyncio.get_running_loop()
    
    def handle_exit_signal():
        logger.info("Signal received. Initiating graceful shutdown...")
        worker.is_running = False
        
    for sig in (signal.SIGINT, signal.SIGTERM):
        try:
            loop.add_signal_handler(sig, handle_exit_signal)
        except NotImplementedError:
            # signal handler가 지원되지 않는 OS 예외 처리 (예: Windows 일부 환경)
            pass

    try:
        await worker.start()
    finally:
        await worker.shutdown()

if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        pass
