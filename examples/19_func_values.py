def greet():
    print("Salam!")

say = greet          # no brackets: only a new name
say()                # brackets: now it runs

def run_twice(func):
    func()
    func()

run_twice(greet)     # we give the function away
