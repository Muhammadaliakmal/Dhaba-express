import asyncio, time

def old_report():         # a normal, slow function
    time.sleep(2)

async def wrong():
    old_report()          # everyone waits

async def right():
    await asyncio.to_thread(old_report)

async def timed(job):
    start = time.perf_counter()
    await asyncio.gather(job(), job())
    took = time.perf_counter() - start
    print(f"{job.__name__}: {took:.0f} seconds")

asyncio.run(timed(wrong))    # 4 seconds
asyncio.run(timed(right))    # 2 seconds
