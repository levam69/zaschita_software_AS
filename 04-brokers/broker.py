import asyncio
import json
import os
from contextlib import asynccontextmanager

from aiokafka import AIOKafkaConsumer, AIOKafkaProducer

TOPICS = ("orders", "notifications", "errors")
KAFKA = os.getenv("KAFKA_BOOTSTRAP_SERVERS", "localhost:9093")
BACKEND = "kafka"


@asynccontextmanager
async def producer():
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
