def place_order(dish, **options):
    print(dish, options)

place_order("karahi", spicy=True, table=4)

# Two stars in the call open the dictionary
saved = {"spicy": False, "table": 7}
place_order("biryani", **saved)
