def read_price(text):
    try:
        price = int(text)
    except ValueError:
        print("Not a number:", text)
        return None
    else:
        return price
    finally:
        print("Checked", text)

print(read_price("350"))
print(read_price("free"))
