from contextlib import contextmanager

@contextmanager
def kitchen(name):
    print("Open", name)
    try:
        yield name            # your block runs here
    finally:
        print("Close", name)

with kitchen("Main") as k:
    print("Cooking in", k)
