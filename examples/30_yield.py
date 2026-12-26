def tandoor(count):
    for n in range(1, count + 1):
        print("Baking", n)
        yield f"Naan {n}"

for naan in tandoor(3):
    print("  Serving", naan)
