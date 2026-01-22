print("Loop Test")
for i in range(10):
    if i == 5:
        print("Breaking at 5")
        break
    if i % 2 == 0:
        continue
    print(i)
