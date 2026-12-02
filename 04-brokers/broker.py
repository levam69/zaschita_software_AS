import asyncio
import json
import os
from contextlib import asynccontextmanager

from aio_pika import DeliveryMode, Message, connect_robust
from aiokafka import AIOKafkaConsumer, AIOKafkaProducer

TOPICS = ("orders", "notifications", "errors")
KAFKA = os.getenv("KAFKA_BOOTSTRAP_SERVERS", "localhost:9093")
RABBIT = os.getenv("RABBITMQ_URL", "amqp://lab:lab-local-only@127.0.0.1/")
BACKEND = os.getenv("BROKER", "kafka")

if BACKEND not in {"kafka", "rabbitmq"}:
    raise ValueError("BROKER must be kafka or rabbitmq")


@asynccontextmanager
async def producer():
    if BACKEND == "rabbitmq":
        async with await connect_robust(RABBIT) as connection:
            channel = await connection.channel()
            for topic in TOPICS:
                await channel.declare_queue(topic, durable=True)

            async def publish(topic, payload):
                body = json.dumps(payload).encode()
                await channel.default_exchange.publish(
                    Message(body, delivery_mode=DeliveryMode.PERSISTENT),
                    routing_key=topic,
                    mandatory=True,
                )

            yield publish
        return

    client = AIOKafkaProducer(bootstrap_servers=KAFKA, enable_idempotence=True)
    try:
        await client.start()

        async def publish(topic, payload):
            await client.send_and_wait(topic, json.dumps(payload).encode())

        yield publish
    finally:
        await client.stop()


@asynccontextmanager
async def consume(process):
    if BACKEND == "rabbitmq":
        async with await connect_robust(RABBIT) as connection:
            channel = await connection.channel()
            await channel.set_qos(prefetch_count=16)
            for topic in TOPICS:
                queue = await channel.declare_queue(topic, durable=True)

                async def receive(message, topic=topic):
                    async with message.process(requeue=True):
                        await process(topic, json.loads(message.body))

                await queue.consume(receive)
            yield
        return

    client = AIOKafkaConsumer(
        *TOPICS,
        bootstrap_servers=KAFKA,
        group_id="lab4-consumer",
        auto_offset_reset="earliest",
        enable_auto_commit=False,
    )

    async def read_batches():
        while True:
            batch = await client.getmany(timeout_ms=1000, max_records=16)
            tasks = [
                asyncio.create_task(process(m.topic, json.loads(m.value)))
                for messages in batch.values()
                for m in messages
            ]
            if tasks:
                try:
                    await asyncio.gather(*tasks)
                    await client.commit()
                finally:
                    for task in tasks:
                        task.cancel()
                    await asyncio.gather(*tasks, return_exceptions=True)

    try:
        await client.start()
        reader = asyncio.create_task(read_batches())
        try:
            yield reader
        finally:
            reader.cancel()
            await asyncio.gather(reader, return_exceptions=True)
    finally:
        await client.stop()
