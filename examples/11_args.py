def total(*prices):
    print("I received:", prices)
    return sum(prices)

print(total(80, 40))
print(total(80, 40, 350, 1200))

# A star in the call opens the list
bill = [100, 200, 300]
print(total(*bill))
