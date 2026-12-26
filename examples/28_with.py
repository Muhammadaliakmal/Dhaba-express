with open("menu.txt", "w") as file:
    file.write("chai\n")
    file.write("naan\n")

print("Closed?", file.closed)

with open("menu.txt") as file:
    for line in file:
        print(line.strip())
