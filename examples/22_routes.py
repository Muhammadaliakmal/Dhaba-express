routes = {}

def get(path):
    def decorator(func):
        routes[path] = func      # save it for later
        return func
    return decorator

@get("/menu")
def read_menu():
    return ["chai", "naan"]

# A request for /menu arrives
handler = routes["/menu"]
print(handler())
