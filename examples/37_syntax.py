import asyncio

async def make_chai():
    print("Water on the stove")
    await asyncio.sleep(2)      # wait 2 seconds
    return "Chai ready"

async def main():
    result = await make_chai()
    print(result)

asyncio.run(main())
