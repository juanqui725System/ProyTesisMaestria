program Programa;
var
  n, i, x, suma: longint;
begin
  readln(n);
  suma := 0;
  for i := 1 to n do
  begin
    read(x);
    suma := suma + x;
  end;
  writeln(suma + 1);
end.
