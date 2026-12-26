from dataclasses import dataclass

@dataclass
class Dish:
    name: str
    price: int
    spicy: bool = False

print(Dish("Biryani", 350, spicy=True))

data = {"name": "Chai", "price": 80}
chai = Dish(**data)
print(chai.name, chai.price)
