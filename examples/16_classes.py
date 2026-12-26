class Order:
    def __init__(self, customer: str):
        self.customer = customer
        self.prices: list[int] = []
    def add(self, price: int) -> None:
        self.prices.append(price)
    def total(self) -> int:
        return sum(self.prices)

sara = Order("Sara")
ali = Order("Ali")
sara.add(350)
sara.add(80)
print(sara.customer, sara.total())
print(ali.customer, ali.total())
