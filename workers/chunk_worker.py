from mq import dequeue

while True:
    task = dequeue()
    if not task:
        continue
    if task["type"] != "PARSE_CHUNK":
        continue

    cid = task["payload"]["chunk_id"]
    ...
