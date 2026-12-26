from typing import Annotated, get_type_hints

def order(qty: Annotated[int, "from 1 to 10"]):
    return qty

# How a library reads the extra information
hints = get_type_hints(order, include_extras=True)
print(hints["qty"].__metadata__)
