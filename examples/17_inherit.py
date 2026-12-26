class Order:
    def __init__(self, price: int):
        self.price = price

    def total(self) -> int:
        return self.price

class DeliveryOrder(Order):
    def total(self) -> int:
        return super().total() + 150    # the fee

print(Order(500).total())
print(DeliveryOrder(500).total())
