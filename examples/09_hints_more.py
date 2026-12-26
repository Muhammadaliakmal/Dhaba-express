tags: list[str] = ["breakfast", "hot"]
menu: dict[str, int] = {"chai": 80, "naan": 40}

def greet(name: str, city: str | None = None) -> str:
    if city is None:
        return f"Salam, {name}!"
    return f"Salam, {name} from {city}!"

print(menu["chai"])
print(greet("Sara"))
print(greet("Ali", "Karachi"))
