class OutOfStock(Exception):
    def __init__(self, item: str):
        self.item = item
        super().__init__(f"{item} is finished")

stock = {"Biryani": 0, "Chai": 20}

def order(item: str) -> str:
    if stock[item] == 0:
        raise OutOfStock(item)
    return f"{item} is on the way"

try:
    order("Biryani")
except OutOfStock as error:
    print("Sorry!", error)
