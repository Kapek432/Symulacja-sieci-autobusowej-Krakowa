# Rozkłady opóźnień w końcowym TEST

Czy model odtwarza także duże spóźnienia i przyjazdy przed czasem? Błąd średniej prognozy względem GPS nie odpowiada na to pytanie: uśrednianie wielu losowań zmniejsza rozrzut. Dlatego na tych samych przyjazdach co w [głównej ocenie TEST](FINAL_TEST_MODELI.md) porównaliśmy rozkłady pojedynczych realizacji sześciu modeli z GPS.

## Dane i sposób porównania

Zwykłe doby to 7, 8, 9, 13 i 14 listopada 2026 r. (524 511 przyjazdów GPS, dwie doby robocze i trzy weekendowe). Osobno oceniamy 10-12 listopada jako doby nietypowe. Wszystkie modele korzystają z identycznego wsparcia GPS w danej dobie; brak obserwacji nie jest zerowym opóźnieniem. Symulujemy pełną sieć i pełne obiegi. Parametry, wybór modelu i seedy 60101-60130 pozostają zgodne z zamrożeniem przed TEST, bez ponownego dopasowania.

Dla modelu łączymy opóźnienia wszystkich ocenialnych przyjazdów z 30 realizacji w danej dobie, nadając równą wagę każdej parze przyjazd/realizacja. GPS zawiera jedną wartość opóźnienia na oceniany przyjazd. Trzydzieści losowań nie oznacza trzydziestokrotnie większej liczby niezależnych obserwacji rzeczywistości. Oddzielnie zapisujemy rozkład średniej prognozy na przyjazd (`mean_forecast`), który służy innemu pytaniu i nie zastępuje rozkładu realizacji (`predictive`).

Tabela i wykres pokazują średnie statystyk dobowych, z równą wagą pięciu dni. P90/P99 oznaczają tutaj średnią dobowych percentyli bezwzględnego odchylenia od rozkładu, a nie percentyl po połączeniu całego miesiąca. Mediana dotyczy podpisanego opóźnienia: wynik ujemny oznacza przyjazd przed czasem. Progi są ścisłe: >300 s, >600 s oraz <-60 s.

## Cała sieć - zwykłe doby

![Duże odchylenia i przekroczenia progów](../figures/final-v1/test-delay-distributions.png)

| Wariant | Mediana opóźnienia [s] | P90 bezwzględne [s] | P99 bezwzględne [s] | Spóźnienie >5 min [%] | Spóźnienie >10 min [%] | Przed czasem >1 min [%] |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| GPS | 82,0 | 303,2 | 772,2 | 10,0 | 2,2 | 0,8 |
| Rozkład | 0,0 | 0,0 | 0,0 | 0,0 | 0,0 | 0,0 |
| AR | 180,1 | 583,5 | 1440,7 | 29,7 | 9,1 | 2,5 |
| Empiryczny | 9,8 | 406,6 | 1358,2 | 9,5 | 3,7 | 30,7 |
| Pełny DES | 108,7 | 438,4 | 861,0 | 19,7 | 4,0 | 12,4 |
| DES bez wspólnych zakłóceń | 99,6 | 375,2 | 732,6 | 15,2 | 2,2 | 7,8 |
| DES bez przekazywania między kursami | 96,7 | 389,9 | 715,3 | 16,2 | 2,2 | 12,9 |

Pełny DES ma P90 bezwzględnego odchylenia 438.4 s wobec 303.2 s w GPS oraz P99 861.0 s wobec 772.2 s. Odsetek spóźnień ponad 10 minut wynosi 4.0% wobec 2.2%. To ocena zgodności rozkładu; mniejsza modelowa wartość nie oznacza automatycznie lepszego dopasowania. Rozkład jazdy ma z definicji zerowe odchylenie względem siebie i jest tu punktem odniesienia, nie modelem losowego rozrzutu.

Wyraźną rozbieżnością są przyjazdy ponad minutę przed planem: pełny DES daje 12.4%, a GPS 0.8%. Model nie odtwarza więc dobrze asymetrii między spóźnieniami a przyjazdami przed czasem. Mierzony jest czas przyjazdu; z tej tabeli nie wynika, czy autobus odjechał z przystanku przed planem. Model czeka do planowej godziny odjazdu na początku każdego kursu, bez dodatkowego czekania na przystankach pośrednich.

## Dni robocze, weekendy i doby nietypowe

Wynik całej sieci zależy od dnia, dlatego poniżej rozdzielamy grupy. Każdy wiersz pozostaje średnią statystyk dobowych; liczba dni jest podana obok wyniku. Do trzech dób nietypowych należą dni wokół 11 listopada, ocenione oddzielnie od zwykłego TEST.

| Grupa | Doby | Wariant | P90 bezwzględne [s] | P99 bezwzględne [s] | Spóźnienie >10 min [%] | Przed czasem >1 min [%] |
| --- | ---: | --- | ---: | ---: | ---: | ---: |
| Zwykłe robocze | 2 | GPS | 367,0 | 960,0 | 3,5 | 0,8 |
| Zwykłe robocze | 2 | Pełny DES | 440,9 | 839,2 | 3,9 | 11,7 |
| Weekendy | 3 | GPS | 260,7 | 647,0 | 1,4 | 0,8 |
| Weekendy | 3 | Pełny DES | 436,7 | 875,6 | 4,0 | 12,9 |
| Nietypowe | 3 | GPS | 391,3 | 1023,5 | 4,8 | 0,8 |
| Nietypowe | 3 | Pełny DES | 441,8 | 855,2 | 4,0 | 11,8 |

Dla porównania P90 bezwzględnego odchylenia średniej prognozy pełnego DES na zwykłych dobach wynosi 360.4 s, a mieszaniny realizacji 438.4 s. Ta różnica wynika z definicji: średnia 30 prognoz wygładza losowy rozrzut. Sama poprawa błędu średniej prognozy nie potwierdza więc dopasowania rozkładu.

## Znaczenie wariantów i ograniczenia

Pełny DES uwzględnia losowe czasy jazdy, wspólne zakłócenia i przekazywanie opóźnienia między kursami pojazdu. Wariant `no_u` wyłącza wspólne zakłócenia odcinków, zachowując pozostałe składniki, w tym efekt doby. Wariant `no_chains` wyłącza przekazywanie między kursami. AR rekurencyjnie korzysta z własnej wcześniejszej prognozy opóźnienia; model empiryczny losuje zmiany z banku CALIB. Żaden wariant nie wykorzystuje ocenianego GPS do prognozowania.

Porównania dni roboczych (2), weekendów (3) i dni nietypowych (3) są w tabelach źródłowych; tak małe grupy nie uzasadniają wniosków o stabilności sezonowej. Wiersze linii zawierają liczbę dni i przyjazdów, ponieważ pokrycie GPS jest nierówne. Wyniki odnoszą się do obserwowanych przyjazdów autobusów i nie dowodzą reprezentatywności wszystkich kursów. Nie obcięto skrajnych realizacji. Pełne statystyki pojedynczych realizacji według linii pozostają w lokalnych niezmiennych partycjach; publiczna tabela realizacji obejmuje agregaty całej sieci. Rozkład marginalny nie opisuje jeszcze współzależności opóźnień na wspólnych odcinkach ani niepewności dopasowanych parametrów.

## Odtwarzalność

Każda z ośmiu dób przechodzi kontrolę zgodności liczebności, MAE, RMSE i obciążenia ze wszystkimi liniami, sześcioma modelami i 30 seedami głównego TEST, również dla średniej prognozy. Tolerancja wynosi 0,000001 s. Publikacja odmawia pracy z brakującą lub uszkodzoną partycją.

Uruchomienie: `uv run python tools/calibration/run_final_distributions.py --jobs 2`, następnie `uv run python tools/reports/publish_final_distributions.py`. Niezmienne wyniki lokalne: `data/processed/final-v1/comparison-distributions-test-v2`. Manifest i sumy kontrolne publikacji: [distributions-sources.json](../benchmarks/final-v1/distributions-sources.json).

W tabeli różnic wartości dodatnie oznaczają większą statystykę modelu niż GPS. Różnice kolumn z odsetkami są w punktach procentowych; różnice czasów pozostają w sekundach.

[Tabele dobowe](../benchmarks/final-v1/distributions-daily.csv), [grupy dni i linie](../benchmarks/final-v1/distributions-summary.csv), [cała sieć](../benchmarks/final-v1/distributions-wholecity.csv), [różnice model minus GPS](../benchmarks/final-v1/distributions-gaps.csv), [pojedyncze realizacje całej sieci](../benchmarks/final-v1/distributions-replications.csv), [kontrola zgodności TEST](../benchmarks/final-v1/distributions-reproduction.csv), [pokrycie GPS](../benchmarks/final-v1/distributions-coverage.csv).
