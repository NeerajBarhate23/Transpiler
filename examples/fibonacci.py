n = 10
a = 0
b = 1
print("Fibonacci Series:")
i = 0
while i < n:
    print(a)
    temp = a
    a = b
    b = temp + b
    i = i + 1
