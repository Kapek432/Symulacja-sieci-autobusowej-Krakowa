# M5 #33 - C3: stałe kursy źródłowe i przyrosty tła

> **Wyniki historyczne DES - trwa przeliczenie.** Liczby z symulacji w tym raporcie powstały przed ujednoliceniem czekania na początku kursu i ponownym dopasowaniem. Nie są jeszcze oceną nowego modelu. Części oparte wyłącznie na GPS lub rozkładzie pozostają niezależne od tej poprawki. [Zakres i stan przeliczeń](PRZELICZENIE_STARTOW_DES.md).

## Zakres i znaczenie

[Protokół C3](../experiments/M5_33_STALE_ZRODLA.md) zamraża źródła na kluczach kontroli C2 m=1 oraz zachowuje przyrosty tła na tych samych zdarzeniach. Zmienia się rzeczywista rezerwa przez przesuwanie kursów w zachowanych obiegach. To kontrolowana analiza pochłaniania, w której szok podróżuje z kursem, a przyrosty nie zależą od jego nowej godziny. Nie opisuje tej samej przeszkody drogowej trwającej stale 07:00-07:30.

Zakres: trzy dni 06/08/14.10.2026, city i network27, trzy odcinki kotwic 194/494/179, osiem mnożników i A=0/300 s. Trzy pierwsze replikacje z zamrożonej listy N=30 przy bazie 408: 54 jednostki dnia/replikacji/zakresu/źródła i 864 logiczne realizacje. Gamma=0 i minimum jazdy 1 s, bez refitu. N=3/dzień służy diagnostyce; nie stanowi pełnego skanu #33 ani podstawy naukowego CI.

## Wynik kontroli

Ukończono 864 logiczne realizacje w 54 jednostkach. Wszystkie spełniają minimum jazdy 1 s, minimum obrotu i brak nakładań kursów. Dodatni szok nie daje ujemnego przyrostu; poza źródłami i ich potomkami w wybranym grafie efekt jest zerowy z tolerancją 1 mikrosekundy. Kontrole A=0 i mianownik oryginalnej kohorty są zgodne. Klucze źródeł oraz dawka nominalna i po ograniczeniu minimum jazdy pozostają identyczne między mnożnikami w każdej parze.

SHA wszystkich 64 partycji i kodu sprawdzone. Kontrolne 619038 zdarzeń obu zakresów zgadzają się dokładnie z C2 (maksymalna różnica 0 s). Dodatkowo wszystkie 1188 wierszy metryk m=1 pierwszej replikacji, trzech dni i trzech źródeł są zgodne z C2 w tolerancji 1 mikrosekundy. Wznowienie pozostawiło bez zmiany mtime 297 plików partycji.

Pełna regresja: 713 testów zaliczonych (158,30 s), Ruff i formatowanie produkcji oraz zmienionych testów bez uwag. Siedem nowych testów obejmuje zamrożenie wymuszeń i źródeł mimo przesunięcia czasu, zachowanie wejściowego Noise i kohorty, odmowę błędnych kluczy/jazd/amplitudy, pusty zbiór ekspozycji i nominalny szok całkowicie pochłonięty przez ograniczenie minimum jazdy. Run SHA-256: `cb64620f4f4b15c153d8eb35fdc8ed4c534105712a9c6652f640b81dd61cfd0e`.

## Wynik opisowy przy A=300 s

W city średni zasięg przy progu >=30 s, z równą wagą trzech dni i trzech replikacji każdego dnia: dla kotwicy 194 wynosi 67,78 kursu przy m=0,25, 9,11 przy m=1 i 8,44 przy m=2; dla 494 odpowiednio 53,11, 10,89 i 10,00; dla 179 odpowiednio 102,44, 14,00 i 13,33. Kotwica nazywa odcinek, nie ogranicza szoku wyłącznie do tej linii. Zbiór źródłowych kursów i dawka są stałe w porównaniach mnożników.

Przy m=0,25 zasięg jest wrażliwy na losowanie: zakresy dziewięciu realizacji city to 24-108 kursów dla 194, 22-124 dla 494 i 88-117 dla 179. To rozrzut opisowy, nie CI. Wykresy pokazują dni osobno, średnią trzech replikacji i pas min-max tych trzech realizacji; nie łączymy go z niepewnością estymacji.

Przejście m=1 -> m=2 daje małą dodatkową zmianę zasięgu: w city średnio -0,67 kursu dla 194, -0,89 dla 494 i -0,67 dla 179. W każdej z dziewięciu sparowanych realizacji danego źródła zmiana mieści się od -2 do 0 dla 194 i 179 oraz od -3 do 0 dla 494. W network27 średnie zmiany wynoszą odpowiednio -0,22, -0,78 i -0,67 kursu. Te liczby nie są dowodem monotoniczności wszystkich komórek ani oszacowaniem progu.

Interpretacja: w tym warunkowym wariancie przycięcie rezerwy do ćwierci nasila propagację, natomiast podwojenie względem kontroli daje niewielką dodatkową korzyść przy A=300 s. Wcześniejszy [audyt C2](M5_33_ROZKLAD_C2.md) pokazał jednocześnie wielogodzinne przesunięcia oferty i około 3056-3058 dodatkowych godzin obiegów dziennie przy m=2 względem kontroli m=1. Nie wybieramy więc m=2 jako zalecenia dla rozkładu ani nie ogłaszamy m=1 optymalnym rozwiązaniem. Wynik jest warunkowy względem zamrożonych parametrów, minimum jazdy, źródeł i tła.

Do zamknięcia #33 pozostają pełne N=30, szersza zamrożona siatka amplitud oraz sparowana niepewność i jawna definicja poszukiwanego progu. Nie wykonano nowego dopasowania ani promocji modelu. Analiza infrastrukturalna C2 i kontrolowana C3 odpowiadają na inne pytania, dlatego ich krzywych nie łączymy jako jednego eksperymentu.

## Co izolujemy

Dla kontroli m=1 wyznaczamy przyrosty drift*t/60 + efekt dnia + u + eta. W każdym wariancie korygujemy technicznie eta o różnicę przyrostów kontroli i nowego planu. Zachowujemy delta i pole u; sprawdzamy zgodność przyrostów przed i po ograniczeniu minimum jazdy. Ta korekta zamraża wymuszenia, nie jest kalibracją rozkładu eta na nowo.

Te same klucze trip_id/stop_sequence dostają nominalne +300 s w każdym planie, także po wyjściu z okna 07:00-07:30. Zapisujemy oba czasy: odjazd kontroli i nowego planu. Zasięg liczymy wobec własnego baseline bez szoku, na oryginalnej kohorcie przyjazdów [07:00,23:00). Nie utożsamiamy opóźnień wobec nowego planu z poprawą rzeczywistych godzin obsługi. [Koszt i przesunięcia rozkładów C2](M5_33_ROZKLAD_C2.md) nadal obowiązują.

Przyrost szoku może być ograniczony przez minimum jazdy, dlatego raportujemy oddzielnie dawkę nominalną i sumę faktycznych przyrostów po ograniczeniu. Obie muszą być stałe między mnożnikami w danej parze. Bank calib na uciętych poprzednikach pozostaje wspólnym rozkładem reszt wobec nowego planu, co jest założeniem C3.

## Odtworzenie

Katalog: `data/processed/scenarios/m5-fixed-source-c3-v1`. Wejścia obejmują plany, modele, bank calib, protokoły oraz zapisane zdarzenia referencyjne C2. Dziewięć partycji forcing przechowuje przyrosty kontroli i delta każdej replikacji dnia. Wyniki obejmują metryki, chronologię i ekspozycje; pełne zdarzenia zapisujemy tylko dla m=1, pierwszego dnia/replikacji i źródła 194 w obu zakresach.

```bash
uv run -m krakbus.scenarios.fixed_source_runner --design docs/experiments/M5_33_PROTOKOL.yaml --output data/processed/scenarios/m5-fixed-source-c3-v1
# Wznowienie wymaga identycznego kodu, protokołów, referencji i źródeł:
uv run -m krakbus.scenarios.fixed_source_runner --design docs/experiments/M5_33_PROTOKOL.yaml --output data/processed/scenarios/m5-fixed-source-c3-v1 --resume
```

Implementacja: [fixed_source.py](../../src/krakbus/scenarios/fixed_source.py), [fixed_source_runner.py](../../src/krakbus/scenarios/fixed_source_runner.py). Poprzednia analiza infrastrukturalna: [C2 smoke](M5_33_C2_SMOKE.md). Obie odpowiadają na różne pytania i pozostają osobnymi kontekstami wyników.

Pliki zbiorcze: `checks.json`, `chronology.csv`, `metrics.parquet`, `exposure.parquet` (z dep_s nowego planu i control_dep_s kontroli), `impact.csv`, `summary.csv` oraz wykresy `city_active_per_day-fixed-source.png` i `network27-fixed-source.png`. Skrypty `verify_c3.py`, `generate_plots.py` i logi zachowano w katalogu wyników. Wykresy obejrzano; dane pozostają poza Gitem.
