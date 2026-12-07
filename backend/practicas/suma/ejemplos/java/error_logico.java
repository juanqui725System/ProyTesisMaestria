import java.util.Scanner;

public class Main {
    public static void main(String[] args) {
        Scanner entrada = new Scanner(System.in);
        int n = entrada.nextInt();
        long suma = 0;
        for (int i = 0; i < n; i++) {
            suma += entrada.nextInt();
        }
        System.out.println(suma + 1);
    }
}
