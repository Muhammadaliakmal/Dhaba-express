import asyncio, httpx2

URL = "https://api.open-meteo.com/v1/forecast"

async def weather(client, city, lat, lon):
    params = {"latitude": lat, "longitude": lon,
              "current": "temperature_2m"}
    r = await client.get(URL, params=params)
    r.raise_for_status()
    return city, r.json()["current"]["temperature_2m"]

async def main():
    async with httpx2.AsyncClient(timeout=10) as client:
        print(await asyncio.gather(
            weather(client, "Karachi", 24.86, 67.01),
            weather(client, "Lahore", 31.55, 74.34)))

asyncio.run(main())
