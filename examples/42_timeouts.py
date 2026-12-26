import asyncio

async def deliver(rider, seconds):
    try:
        async with asyncio.timeout(2):
            await asyncio.sleep(seconds)
            return f"{rider} delivered"
    except TimeoutError:
        return f"{rider} is too late"

async def main():
    print(await deliver("Ali", 1))
    print(await deliver("Bilal", 5))

asyncio.run(main())
