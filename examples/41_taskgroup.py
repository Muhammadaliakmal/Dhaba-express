import asyncio

async def cook(dish, seconds):
    await asyncio.sleep(seconds)
    return f"{dish} ready"

async def main():
    async with asyncio.TaskGroup() as tg:
        chai = tg.create_task(cook("Chai", 1))
        naan = tg.create_task(cook("Naan", 2))

    # Both are finished here
    print(chai.result())
    print(naan.result())

asyncio.run(main())
