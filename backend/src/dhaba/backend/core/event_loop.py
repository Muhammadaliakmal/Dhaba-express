"""Uvicorn loop factory compatible with psycopg on Windows."""

from asyncio import SelectorEventLoop


def selector_loop() -> SelectorEventLoop:
    return SelectorEventLoop()
