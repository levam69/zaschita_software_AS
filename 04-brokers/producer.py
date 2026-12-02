import asyncio
import logging
from contextlib import asynccontextmanager

from aio_pika.exceptions import AMQPException
from aiokafka.errors import KafkaError
from broker import BACKEND, producer
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field


class Order(BaseModel):
    order_id: int = Field(gt=0)
    user_id: int = Field(gt=0)
    product: str = Field(min_length=1)
    quantity: int = Field(gt=0)


class Notification(BaseModel):
    user_id: int = Field(gt=0)
    message: str = Field(min_length=1)


class ErrorMessage(BaseModel):
    source: str = Field(min_length=1)
    message: str = Field(min_length=1)


@asynccontextmanager
async def lifespan(app):
    async with producer() as publish:
        app.state.publish = publish
        yield


app = FastAPI(title="Producer Service", lifespan=lifespan)


async def send(topic, payload, description):
    try:
        await asyncio.wait_for(app.state.publish(topic, payload.model_dump()), 5)
    except (KafkaError, AMQPException, OSError, asyncio.TimeoutError) as exc:
        logging.getLogger(__name__).warning("Publish failed: %s", exc)
        raise HTTPException(503, "Broker unavailable or publish timed out") from exc
    return {"status": "success", "message": f"{description} sent to {BACKEND}"}


@app.post("/orders/")
async def create_order(order: Order):
    return await send("orders", order, f"Order {order.order_id}")


@app.post("/notify/")
async def notify(notification: Notification):
    return await send("notifications", notification, "Notification")


@app.post("/errors/")
async def report_error(error: ErrorMessage):
    return await send("errors", error, "Error")


@app.get("/health")
async def health():
    return {"status": "healthy", "broker": BACKEND}
