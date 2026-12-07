int n = int.Parse(Console.ReadLine());
long suma = 0;
if (n > 0)
{
    foreach (var texto in Console.ReadLine().Split(' ', StringSplitOptions.RemoveEmptyEntries))
        suma += long.Parse(texto);
}
Console.WriteLine(suma + 1);
