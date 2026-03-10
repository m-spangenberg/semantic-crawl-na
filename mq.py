import redis
import json
import os

REDIS_URL = os.getenv("REDIS_URL", "redis://localhost:6379/0")

r = redis.Redis.from_url(REDIS_URL, decode_responses=True)

QUEUE = "na_pipeline_tasks"


def enqueue(task_type, payload):
    """
    Places a task onto the queue.
    """
    msg = json.dumps({
        "type": task_type,
        "payload": payload
    })
    r.lpush(QUEUE, msg)


def dequeue(block=True, timeout=10):
    """
    Retrieves a task from the queue.
    """
    if block:
        res = r.brpop(QUEUE, timeout=timeout)
        if res:
            return json.loads(res[1])
        return None
    else:
        res = r.rpop(QUEUE)
        if res:
            return json.loads(res)
        return None


def queue_size():
    """
    Returns the current size of the queue.
    """
    return r.llen(QUEUE)
