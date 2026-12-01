# Rozkłady opóźnień w końcowym TEST

Czy model odtwarza także duże spóźnienia i przyjazdy przed czasem? Błąd średniej prognozy względem GPS nie odpowiada na to pytanie: uśrednianie wielu losowań zmniejsza rozrzut. Dlatego na tych samych przyjazdach co w [głównej ocenie TEST](FINAL_TEST_MODELI.md) porównaliśmy rozkłady pojedynczych realizacji sześciu modeli z GPS.

## Dane i sposób porównania

Zwykłe doby TEST (2026-11-07, 2026-11-08, 2026-11-09, 2026-11-13, 2026-11-14, 2026-11-15, 2026-11-16, 2026-11-17, 2026-11-18, 2026-11-19) obejmują 1 157 284 przyjazdów GPS w 6 dobach roboczych i 4 weekendowych. Osobno oceniamy 10-12 listopada jako doby nietypowe. Wszystkie modele korzystają z identycznego wsparcia GPS w danej dobie; brak obserwacji nie jest zerowym opóźnieniem. Symulujemy pełną sieć i pełne obiegi. Parametry, wybór modelu i seedy 60101-60130 pozostają zgodne z zamrożeniem przed TEST, bez ponownego dopasowania.

Dla modelu łączymy opóźnienia wszystkich ocenialnych przyjazdów z 30 realizacji w danej dobie, nadając równą wagę każdej parze przyjazd/realizacja. GPS zawiera jedną wartość opóźnienia na oceniany przyjazd. Trzydzieści losowań nie oznacza trzydziestokrotnie większej liczby niezależnych obserwacji rzeczywistości. Oddzielnie zapisujemy rozkład średniej prognozy na przyjazd (`mean_forecast`), który służy innemu pytaniu i nie zastępuje rozkładu realizacji (`predictive`).

Tabela i wykres pokazują średnie statystyk dobowych, z równą wagą zwykłych dób. P90/P99 oznaczają tutaj średnią dobowych percentyli bezwzględnego odchylenia od rozkładu, a nie percentyl po połączeniu całego miesiąca. Mediana dotyczy podpisanego opóźnienia: wynik ujemny oznacza przyjazd przed czasem. Progi są ścisłe: >300 s, >600 s oraz <-60 s.

## Cała sieć - zwykłe doby

![Duże odchylenia i przekroczenia progów](../figures/final-v1/test-delay-distributions.png)

| Wariant | Mediana opóźnienia [s] | P90 bezwzględne [s] | P99 bezwzględne [s] | Spóźnienie >5 min [%] | Spóźnienie >10 min [%] | Przed czasem >1 min [%] |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| GPS | 95,4 | 388,7 | 964,5 | 14,2 | 4,5 | 0,8 |
| Rozkład | 0,0 | 0,0 | 0,0 | 0,0 | 0,0 | 0,0 |
| AR | 179,5 | 583,6 | 1441,2 | 29,6 | 9,1 | 2,5 |
| Empiryczny | 10,5 | 407,1 | 1355,1 | 9,5 | 3,7 | 30,5 |
| Pełny DES | 110,4 | 441,3 | 855,9 | 20,0 | 4,0 | 12,2 |
| DES bez wspólnych zakłóceń | 101,1 | 378,3 | 730,6 | 15,5 | 2,3 | 7,6 |
| DES bez przekazywania między kursami | 98,3 | 393,8 | 721,0 | 16,6 | 2,3 | 12,7 |

Pełny DES ma P90 bezwzględnego odchylenia 441.3 s wobec 388.7 s w GPS oraz P99 855.9 s wobec 964.5 s. Odsetek spóźnień ponad 10 minut wynosi 4.0% wobec 4.5%. To ocena zgodności rozkładu; mniejsza modelowa wartość nie oznacza automatycznie lepszego dopasowania. Rozkład jazdy ma z definicji zerowe odchylenie względem siebie i jest tu punktem odniesienia, nie modelem losowego rozrzutu.

Wyraźną rozbieżnością są przyjazdy ponad minutę przed planem: pełny DES daje 12.2%, a GPS 0.8%. Model nie odtwarza więc dobrze asymetrii między spóźnieniami a przyjazdami przed czasem. Mierzony jest czas przyjazdu; z tej tabeli nie wynika, czy autobus odjechał z przystanku przed planem. Model czeka do planowej godziny odjazdu na początku każdego kursu, bez dodatkowego czekania na przystankach pośrednich.

## Dni robocze, weekendy i doby nietypowe

Wynik całej sieci zależy od dnia, dlatego poniżej rozdzielamy grupy. Każdy wiersz pozostaje średnią statystyk dobowych; liczba dni jest podana obok wyniku. Do trzech dób nietypowych należą dni wokół 11 listopada, ocenione oddzielnie od zwykłego TEST.

| Grupa | Doby | Wariant | P90 bezwzględne [s] | P99 bezwzględne [s] | Spóźnienie >10 min [%] | Przed czasem >1 min [%] |
| --- | ---: | --- | ---: | ---: | ---: | ---: |
| Zwykłe robocze | 6 | GPS | 484,8 | 1208,0 | 6,7 | 0,7 |
| Zwykłe robocze | 6 | Pełny DES | 442,7 | 844,6 | 4,0 | 12,0 |
| Weekendy | 4 | GPS | 244,5 | 599,2 | 1,2 | 0,9 |
| Weekendy | 4 | Pełny DES | 439,2 | 872,9 | 4,0 | 12,5 |
| Nietypowe | 3 | GPS | 391,3 | 1023,5 | 4,8 | 0,8 |
| Nietypowe | 3 | Pełny DES | 441,8 | 855,2 | 4,0 | 11,8 |

Dla porównania P90 bezwzględnego odchylenia średniej prognozy pełnego DES na zwykłych dobach wynosi 364.4 s, a mieszaniny realizacji 441.3 s. Ta różnica wynika z definicji: średnia 30 prognoz wygładza losowy rozrzut. Sama poprawa błędu średniej prognozy nie potwierdza więc dopasowania rozkładu.

## Znaczenie wariantów i ograniczenia

Pełny DES uwzględnia losowe czasy jazdy, wspólne zakłócenia i przekazywanie opóźnienia między kursami pojazdu. Wariant `no_u` wyłącza wspólne zakłócenia odcinków, zachowując pozostałe składniki, w tym efekt doby. Wariant `no_chains` wyłącza przekazywanie między kursami. AR rekurencyjnie korzysta z własnej wcześniejszej prognozy opóźnienia; model empiryczny losuje zmiany z banku CALIB. Żaden wariant nie wykorzystuje ocenianego GPS do prognozowania.

Wyniki według rodzaju dnia są w tabelach źródłowych. Do oceny stabilności sezonowej potrzeba dłuższego okresu obserwacji. Wiersze linii zawierają liczbę dni i przyjazdów, ponieważ pokrycie GPS jest nierówne. Wyniki odnoszą się do obserwowanych przyjazdów autobusów i nie dowodzą reprezentatywności wszystkich kursów. Nie obcięto skrajnych realizacji. Pełne statystyki pojedynczych realizacji według linii pozostają w lokalnych niezmiennych partycjach; publiczna tabela realizacji obejmuje agregaty całej sieci. Rozkład marginalny nie opisuje jeszcze współzależności opóźnień na wspólnych odcinkach ani niepewności dopasowanych parametrów.

## Odtwarzalność

Każda doba przechodzi kontrolę zgodności liczebności, MAE, RMSE i obciążenia ze wszystkimi liniami, sześcioma modelami i 30 seedami głównego TEST, również dla średniej prognozy. Tolerancja wynosi 0,000001 s. Publikacja odmawia pracy z brakującą lub uszkodzoną partycją.

[Odtworzenie publikacji końcowej](../../README.md#odtworzenie-końcowych-wyników). Manifest i sumy kontrolne publikacji: [distributions-sources.json](../benchmarks/final-v1/distributions-sources.json).

W tabeli różnic wartości dodatnie oznaczają większą statystykę modelu niż GPS. Różnice kolumn z odsetkami są w punktach procentowych; różnice czasów pozostają w sekundach.

[Tabele dobowe](../benchmarks/final-v1/distributions-daily.csv), [grupy dni i linie](../benchmarks/final-v1/distributions-summary.csv), [cała sieć](../benchmarks/final-v1/distributions-wholecity.csv), [różnice model minus GPS](../benchmarks/final-v1/distributions-gaps.csv), [pojedyncze realizacje całej sieci](../benchmarks/final-v1/distributions-replications.csv), [kontrola zgodności TEST](../benchmarks/final-v1/distributions-reproduction.csv), [pokrycie GPS](../benchmarks/final-v1/distributions-coverage.csv).
