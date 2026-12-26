import time
from functools import wraps

def timer(func):
    @wraps(func)
    def wrapper(*args, **kwargs):
        start = time.perf_counter()
        result = func(*args, **kwargs)
        took = time.perf_counter() - start
        print(f"{func.__name__} took {took:.1f}s")
        return result
    return wrapper

@timer
def cook(dish):
    time.sleep(1)
    return f"{dish} ready"

print(cook("Biryani"))    # cook took 1.0s
