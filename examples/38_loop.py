import asyncio

async def cook(dish, seconds):
    print("Start", dish)
    await asyncio.sleep(seconds)
    print("Ready", dish)

async def main():
    await asyncio.gather(
        cook("chai", 2),
        cook("naan", 1),
    )

asyncio.run(main())
