n = int(input())
numeros = list(map(int, input().split())) if n > 0 else []
print(sum(numeros) + 1)
