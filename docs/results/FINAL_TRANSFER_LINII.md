# Czy model przenosi się na linie bez indywidualnej kalibracji?

Sprawdziliśmy sześć linii: 123, 138, 139, 194, 494, 704. Warstwy globalną i grupową wyuczono po wyłączeniu wszystkich sześciu jednocześnie. Ich prognozy zamrożono przed dopasowaniem modeli indywidualnych. Porównanie pokazuje, jak taki transfer wypada względem parametrów dopasowanych do danych każdej linii oraz samych godzin z rozkładu.

Oba warianty DES mają te same warstwy wspólne, seedy, oceniane przyjazdy i treningowy bank opóźnień poprzedników. Dla modeli indywidualnych ponownie wykonano prognozy na tym samym zakresie sześciu linii i z tymi samymi warunkami brzegowymi. Pełnosieciowa ocena całych obiegów jest osobnym eksperymentem. Tutaj poprzednik spoza wybranego zakresu otrzymuje opóźnienie z zamrożonego banku CALIB, bez użycia przyszłego GPS.

Nie zmienialiśmy zamrożonych prognoz ani parametrów po TEST. Dla każdej doby odtworzono pierwszy seed modelu transferowanego i sprawdzono zgodność z prognozą do 0,000001 s. Zwykłe doby TEST to 2026-11-07, 2026-11-08, 2026-11-09, 2026-11-13, 2026-11-14, 2026-11-15, 2026-11-16, 2026-11-17, 2026-11-18, 2026-11-19; nietypowe: 2026-11-10, 2026-11-11, 2026-11-12.

## Główny wynik

Dla każdego przyjazdu uśredniamy 30 prognoz, a potem liczymy błąd tej średniej względem GPS. W dobie zdarzenia mają równe wagi, a podane poniżej RMSE i MAE uśredniają doby z równymi wagami. RMSE pojedynczych losowych przebiegów jest zapisany osobno w artefakcie obliczeń.

| Grupa dni | Wariant | RMSE [s] | MAE [s] | Doby | Przyjazdy GPS |
| --- | --- | ---: | ---: | ---: | ---: |
| Zwykły TEST | Parametry indywidualne | 242,3 | 172,0 | 10 | 139095 |
| Zwykły TEST | Rozkład | 260,8 | 170,8 | 10 | 139095 |
| Zwykły TEST | Transfer grupowy | 250,3 | 183,8 | 10 | 139095 |
| Nietypowe dni | Parametry indywidualne | 250,3 | 176,6 | 3 | 39394 |
| Nietypowe dni | Rozkład | 270,2 | 169,7 | 3 | 39394 |
| Nietypowe dni | Transfer grupowy | 267,1 | 194,3 | 3 | 39394 |
| Dni robocze | Parametry indywidualne | 260,2 | 180,0 | 6 | 97451 |
| Dni robocze | Rozkład | 315,3 | 207,4 | 6 | 97451 |
| Dni robocze | Transfer grupowy | 261,5 | 187,7 | 6 | 97451 |
| Weekend | Parametry indywidualne | 215,5 | 160,1 | 4 | 41644 |
| Weekend | Rozkład | 179,0 | 116,1 | 4 | 41644 |
| Weekend | Transfer grupowy | 233,6 | 178,0 | 4 | 41644 |

W tym zbiorze kontrolnym na zwykłych dobach najniższy średni dobowy RMSE średniej prognozy mają parametry indywidualne, a najniższy MAE ma rozkład (170,8 s wobec 172,0 s dla parametrów indywidualnych). Parametry indywidualne dają średni dobowy RMSE 242,3 s, a transfer grupowy 250,3 s. Średnia poprawa po dopasowaniu indywidualnym jest więc niewielka i zależy od linii oraz rodzaju dnia.

## Wyniki poszczególnych linii

Wykres i tabela łączą wszystkie oceniane przyjazdy danej linii ze zwykłych dób TEST. To inna agregacja niż średnia z dobowych RMSE w tabeli głównej. Każdy wariant ma identyczne przyjazdy GPS. Brak GPS nie jest błędem zerowym; pokrycie aktywnych linii zapisano osobno.

![RMSE linii przy tych samych warunkach brzegowych](../figures/final-v1/spatial-comparison.png)

| Linia | Doby z GPS | Przyjazdy GPS | Rozkład RMSE [s] | Transfer RMSE [s] | Indywidualne RMSE [s] |
| --- | ---: | ---: | ---: | ---: | ---: |
| 123 | 10 | 18673 | 245,9 | 255,4 | 218,9 |
| 138 | 10 | 23365 | 228,8 | 192,6 | 219,5 |
| 139 | 10 | 30822 | 281,5 | 271,6 | 250,2 |
| 194 | 10 | 27900 | 340,4 | 287,1 | 262,9 |
| 494 | 6 | 17435 | 395,6 | 318,9 | 308,3 |
| 704 | 10 | 20900 | 221,8 | 191,4 | 243,7 |

Parametry indywidualne mają niższy RMSE od transferu na 4 z 6 linii w tej agregacji. Poprawiają wynik na liniach 123, 139, 194, 494; wyższy błąd mają na liniach 138, 704. Indywidualne dopasowanie nie gwarantuje mniejszego błędu średniej prognozy przyjazdu.

## Zmienność między dniami

Różnica RMSE parametrów indywidualnych względem transferu grupowego wynosi -8,0 s. Wartość ujemna oznacza mniejszy błąd modeli indywidualnych. Empiryczny 95% przedział z losowania całych sparowanych dób wynosi od -18,2 do 1,3 s. Przedział opisuje zmienność między ocenianymi dobami.

Przedział obejmuje zero, więc ta próba nie rozstrzyga jednolitej przewagi modeli indywidualnych nad transferem grupowym.

Podział linii na grupy pochodzi z treningu. Sześć wyłączonych linii to ustalony zbiór kontrolny; nie oceniliśmy w ten sposób każdej linii miasta. Wynik dotyczy transferu przy tym doborze danych, kalendarzu i regule warunków brzegowych.

[Pełne miary dobowe](../benchmarks/final-v1/spatial-daily-line.csv), [podsumowanie](../benchmarks/final-v1/spatial-summary.csv), [pokrycie GPS](../benchmarks/final-v1/spatial-coverage.csv), [sparowane różnice i przedziały](../benchmarks/final-v1/spatial-paired-differences.csv).
