def polite(func):
    def wrapper():
        print("Welcome!")
        func()                  # the gift
        print("Thank you!")
    return wrapper              # no brackets

@polite
def serve():
    print("Here is your chai")

serve()
