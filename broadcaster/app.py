import asyncio
import json
import logging
import os
import signal
import socket
import sys
import aiohttp
import nats

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s %(message)s",
    stream=sys.stdout,
)
logger = logging.getLogger("broadcaster")

NATS_URL = os.environ["NATS_URL"]
NATS_SUBJECT = os.environ["NATS_SUBJECT"]
NATS_QUEUE_GROUP = os.environ["NATS_QUEUE_GROUP"]
EXTERNAL_URL = os.environ.get("EXTERNAL_URL", "")
BOT_USER = os.environ["BOT_USER"]
BROADCAST_ENABLED = os.environ.get("BROADCAST_ENABLED", "true").strip().lower() in (
    "true",
    "1",
    "yes",
)
POD_NAME = os.environ.get("HOSTNAME", socket.gethostname())


def format_generic_payload(event_data):
    event_type = event_data.get("event", "updated")
    todo = event_data.get("todo", {})
    todo_id = todo.get("id", "?")
    content = todo.get("content", "")
    done = todo.get("done", False)

    if event_type == "created":
        text = f"A todo was created: {content} (id={todo_id}, done={done})"
    else:
        text = f"A todo was updated: {content} (id={todo_id}, done={done})"

    return {"user": BOT_USER, "message": text}


async def run():
    stop_event = asyncio.Event()
    loop = asyncio.get_running_loop()
    for sig in (signal.SIGINT, signal.SIGTERM):
        try:
            loop.add_signal_handler(sig, stop_event.set)
        except NotImplementedError:
            pass

    timeout = aiohttp.ClientTimeout(total=5)
    async with aiohttp.ClientSession(timeout=timeout) as session:
        nc = None
        while not stop_event.is_set():
            try:
                nc = await nats.connect(
                    NATS_URL,
                    reconnect_time_wait=2,
                    max_reconnect_attempts=-1,
                )
                logger.info(
                    "[%s] Connected to NATS at %s",
                    POD_NAME,
                    NATS_URL,
                )
                break
            except Exception as e:
                logger.warning(
                    "[%s] Waiting for NATS (%s): %s",
                    POD_NAME,
                    NATS_URL,
                    e,
                )
                await asyncio.sleep(2)

        if nc is None:
            return

        async def message_handler(msg):
            raw = msg.data.decode("utf-8", errors="replace")
            try:
                event_data = json.loads(raw)
            except Exception as e:
                logger.warning("[%s] Invalid JSON from NATS: %s (%s)", POD_NAME, raw, e)
                return

            payload = format_generic_payload(event_data)
            if not BROADCAST_ENABLED:
                logger.info(
                    "[%s] [STAGING - LOG ONLY] Would broadcast payload: %s (EXTERNAL_URL skipped)",
                    POD_NAME,
                    json.dumps(payload),
                )
                return

            try:
                async with session.post(
                    EXTERNAL_URL,
                    json=payload,
                    headers={"Content-Type": "application/json"},
                ) as resp:
                    status = resp.status
                    logger.info(
                        "[%s] Forwarded event to %s | status=%d | payload=%s",
                        POD_NAME,
                        EXTERNAL_URL,
                        status,
                        json.dumps(payload),
                    )
            except Exception as e:
                logger.error(
                    "[%s] Failed to POST to %s | payload=%s | error=%s",
                    POD_NAME,
                    EXTERNAL_URL,
                    json.dumps(payload),
                    e,
                )

        await nc.subscribe(NATS_SUBJECT, queue=NATS_QUEUE_GROUP, cb=message_handler)
        if BROADCAST_ENABLED:
            logger.info(
                "[%s] Subscribed to subject=%s queue=%s -> forwarding to %s (BROADCAST_ENABLED=true)",
                POD_NAME,
                NATS_SUBJECT,
                NATS_QUEUE_GROUP,
                EXTERNAL_URL,
            )
        else:
            logger.info(
                "[%s] Subscribed to subject=%s queue=%s -> LOG-ONLY mode (BROADCAST_ENABLED=false)",
                POD_NAME,
                NATS_SUBJECT,
                NATS_QUEUE_GROUP,
            )

        await stop_event.wait()
        await nc.drain()


if __name__ == "__main__":
    asyncio.run(run())
