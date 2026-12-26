import asyncio, time

async def order(item):
    await asyncio.sleep(2)
    return f"{item} ready"

async def main():
    start = time.perf_counter()
    await order("Chai")
    await order("Paratha")
    print(f"{time.perf_counter() - start:.0f} seconds")

    start = time.perf_counter()
    print(await asyncio.gather(
        order("Chai"), order("Paratha")))
    print(f"{time.perf_counter() - start:.0f} seconds")

asyncio.run(main())    # 4 seconds, then 2 seconds
