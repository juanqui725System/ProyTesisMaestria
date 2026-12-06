#include <iostream>

int main() {
    int n = 0;
    std::cin >> n;
    long long suma = 0;
    // Error intencional: el ciclo omite el último número.
    for (int i = 0; i < n - 1; i++) {
        int x;
        std::cin >> x;
        suma += x;
    }
    std::cout << suma << std::endl;
    return 0;
}
