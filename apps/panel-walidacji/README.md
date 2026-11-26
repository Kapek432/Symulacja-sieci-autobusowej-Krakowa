# Panel walidacji modeli

Lokalny widok wyników końcowego TEST dla krakowskiej sieci autobusowej. Można porównać sześć modeli względem GPS dla całej sieci albo pojedynczej linii. Panel pokazuje MAE, RMSE, różnicę RMSE względem rozkładu, liczbę obserwacji i przebieg błędu w kolejnych dobach.

## Uruchomienie

Wymagany Node.js 24 lub nowszy. Przy pierwszym uruchomieniu z katalogu głównego repozytorium zainstaluj zależności aplikacji.

```bash
npm --prefix apps/panel-walidacji ci
```

Na pokaz uruchom poniższe polecenie. Panel otworzy się pod [http://localhost:5180/](http://localhost:5180/). Po instalacji zależności działa bez internetu i bez danych z katalogu `data/`.

```bash
npm --prefix apps/panel-walidacji run dev -- --open
```

Przykładowy pokaz zaczyna się od całej sieci i zwykłych dób. Następnie wybierz linię 179, przełącz na weekendy i wybierz 14 listopada. Zmień miarę na wykresie z RMSE na MAE albo rozwiń dokładne wartości dla każdej doby. Doby nietypowe (10-12 listopada) można obejrzeć osobno.

## Źródło i kontrola wyników

[Dane panelu](../../docs/benchmarks/final-v1/test-panel.json) zawierają tylko liczebności oraz sumy błędów w rozbiciu na linie, warianty i doby. Powstają razem z [raportem TEST](../../docs/results/FINAL_TEST_MODELI.md) podczas publikowania rozszerzonego zamrożonego TEST z zapisanych wyników. Dla całej sieci każda doba waży tyle samo. Dla wybranej linii każdy przyjazd ma równą wagę.

```bash
npm --prefix apps/panel-walidacji test
npm --prefix apps/panel-walidacji run build
```

Testy porównują wyniki panelu z opublikowanymi metrykami całej sieci i poszczególnych linii.
