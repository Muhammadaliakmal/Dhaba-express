import asyncio, time

async def cook(stoves, n):
    async with stoves:         # wait for a free stove
        await asyncio.sleep(1)

async def main():
    stoves = asyncio.Semaphore(2)
    start = time.perf_counter()
    await asyncio.gather(
        *[cook(stoves, n) for n in range(6)])
    took = time.perf_counter() - start
    print(f"{took:.0f} seconds")

asyncio.run(main())
