def total_bill(price: float, qty: int = 1) -> float:
    return price * qty

print(total_bill(80, 2))
print(total_bill(80))

# Wrong type, but Python does not stop you
print(total_bill("80", 2))
