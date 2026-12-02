import asyncio
from collections import deque
from contextlib import asynccontextmanager

from broker import BACKEND, TOPICS, consume
from fastapi import FastAPI, HTTPException, Request

received = {topic: deque(maxlen=1000) for topic in TOPICS}


async def process(topic, payload):
    await asyncio.sleep(1)
    received[topic].append(payload)


@asynccontextmanager
async def lifespan(app):
    async with consume(process) as reader:
        app.state.reader = reader
        yield


app = FastAPI(title="Consumer Service", lifespan=lifespan)


@app.get("/health")
async def health():
    if app.state.reader is not None and app.state.reader.done():
        raise HTTPException(503, "Kafka consumer stopped")
    return {"status": "healthy", "broker": BACKEND}


@app.get("/orders/")
@app.get("/notifications/")
@app.get("/errors/")
async def messages(request: Request):
    topic = request.url.path.strip("/")
    result = list(received[topic])
    return {topic: result, "count": len(result)}
