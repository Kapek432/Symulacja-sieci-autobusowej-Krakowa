# Czy model przenosi się na linie bez indywidualnej kalibracji?

Sprawdziliśmy sześć linii: 123, 138, 139, 194, 494, 704. Warstwy globalną i grupową wyuczono po wyłączeniu wszystkich sześciu jednocześnie. Ich prognozy zamrożono przed dopasowaniem modeli indywidualnych. Porównanie pokazuje, jak taki transfer wypada względem parametrów dopasowanych do danych każdej linii oraz samych godzin z rozkładu.

Oba warianty DES mają te same warstwy wspólne, seedy, oceniane przyjazdy i treningowy bank opóźnień poprzedników. Dla modeli indywidualnych ponownie wykonano prognozy na tym samym zakresie sześciu linii i z tymi samymi warunkami brzegowymi. Pełnosieciowa ocena całych obiegów jest osobnym eksperymentem. Tutaj poprzednik spoza wybranego zakresu otrzymuje opóźnienie z zamrożonego banku CALIB, bez użycia przyszłego GPS.

Nie zmienialiśmy zamrożonych prognoz ani parametrów po TEST. Dla każdej doby odtworzono pierwszy seed modelu transferowanego i sprawdzono zgodność z prognozą do 0,000001 s. Zwykłe doby TEST to 2026-11-07, 2026-11-08, 2026-11-09, 2026-11-13, 2026-11-14; nietypowe: 2026-11-10, 2026-11-11, 2026-11-12.

## Główny wynik

Dla każdego przyjazdu uśredniamy 30 prognoz, a potem liczymy błąd tej średniej względem GPS. W dobie zdarzenia mają równe wagi, a podane poniżej RMSE i MAE uśredniają doby z równymi wagami. RMSE pojedynczych losowych przebiegów jest zapisany osobno w artefakcie obliczeń.

| Grupa dni | Wariant | RMSE [s] | MAE [s] | Doby | Przyjazdy GPS |
| --- | --- | ---: | ---: | ---: | ---: |
| Zwykły TEST | Parametry indywidualne | 218,5 | 158,7 | 5 | 64696 |
| Zwykły TEST | Rozkład | 201,0 | 134,0 | 5 | 64696 |
| Zwykły TEST | Transfer grupowy | 222,0 | 168,9 | 5 | 64696 |
| Nietypowe dni | Parametry indywidualne | 250,3 | 176,6 | 3 | 39394 |
| Nietypowe dni | Rozkład | 270,2 | 169,7 | 3 | 39394 |
| Nietypowe dni | Transfer grupowy | 267,1 | 194,3 | 3 | 39394 |
| Dni robocze | Parametry indywidualne | 227,8 | 162,4 | 2 | 32876 |
| Dni robocze | Rozkład | 220,7 | 148,6 | 2 | 32876 |
| Dni robocze | Transfer grupowy | 219,0 | 168,1 | 2 | 32876 |
| Weekend | Parametry indywidualne | 212,2 | 156,3 | 3 | 31820 |
| Weekend | Rozkład | 187,9 | 124,2 | 3 | 31820 |
| Weekend | Transfer grupowy | 224,1 | 169,4 | 3 | 31820 |

W tym zbiorze kontrolnym na zwykłych dobach najniższy łączny błąd średniej prognozy ma rozkład. Parametry indywidualne dają średni dobowy RMSE 218,5 s, a transfer grupowy 222,0 s. Średnia poprawa po dopasowaniu indywidualnym jest więc niewielka i zależy od linii oraz rodzaju dnia.

## Wyniki poszczególnych linii

Wykres i tabela łączą wszystkie oceniane przyjazdy danej linii ze zwykłych dób TEST. To inna agregacja niż średnia z dobowych RMSE w tabeli głównej. Każdy wariant ma identyczne przyjazdy GPS. Brak GPS nie jest błędem zerowym; pokrycie aktywnych linii zapisano osobno.

![RMSE linii przy tych samych warunkach brzegowych](../figures/final-v1/spatial-comparison.png)

| Linia | Doby z GPS | Przyjazdy GPS | Rozkład RMSE [s] | Transfer RMSE [s] | Indywidualne RMSE [s] |
| --- | ---: | ---: | ---: | ---: | ---: |
| 123 | 5 | 7807 | 210,3 | 258,5 | 212,2 |
| 138 | 5 | 10821 | 200,7 | 179,7 | 198,0 |
| 139 | 5 | 14714 | 237,9 | 267,2 | 229,3 |
| 194 | 5 | 13928 | 204,9 | 213,7 | 221,2 |
| 494 | 2 | 6273 | 216,0 | 223,7 | 221,1 |
| 704 | 5 | 11153 | 168,4 | 168,3 | 233,5 |

Parametry indywidualne mają niższy RMSE od transferu na 3 z 6 linii w tej agregacji. Poprawiają wynik na liniach 123, 139, 494; wyższy błąd mają na liniach 138, 194, 704. Indywidualne dopasowanie nie gwarantuje mniejszego błędu średniej prognozy przyjazdu.

## Zmienność między dniami

Różnica RMSE parametrów indywidualnych względem transferu grupowego wynosi -3,6 s. Wartość ujemna oznacza mniejszy błąd modeli indywidualnych. Empiryczny 95% przedział z losowania całych sparowanych dób wynosi od -16,3 do 7,9 s. Przy pięciu dobach, w tym tylko dwóch roboczych, jest to opis tej próby, a nie ocena stabilności sezonowej.

Przedział obejmuje zero, więc ta próba nie rozstrzyga jednolitej przewagi modeli indywidualnych nad transferem grupowym.

Podział linii na grupy pochodzi z treningu. Sześć wyłączonych linii to ustalony zbiór kontrolny; nie oceniliśmy w ten sposób każdej linii miasta. Wynik dotyczy transferu przy tym doborze danych, kalendarzu i regule warunków brzegowych.

[Pełne miary dobowe](../benchmarks/final-v1/spatial-daily-line.csv), [podsumowanie](../benchmarks/final-v1/spatial-summary.csv), [pokrycie GPS](../benchmarks/final-v1/spatial-coverage.csv), [sparowane różnice i przedziały](../benchmarks/final-v1/spatial-paired-differences.csv).
