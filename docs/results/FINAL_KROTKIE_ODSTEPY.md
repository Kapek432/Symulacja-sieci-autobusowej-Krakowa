# Krótkie odstępy w GPS i dodatkowe porównanie sprzężenia DES

Analiza dotyczy 10 zwykłych dób TEST: 7-9 i 13-19 listopada 2026 r. Jest dodatkową diagnostyką po analizie TEST. Nie zmienia modelu wybranego wcześniej na SELECT, w którym gamma=0. Główna ocena przyjazdów używa 30 realizacji, a opisane tu porównanie sprzężenia po 10 realizacji dla każdej doby i wartości gamma.

## Próba GPS i definicja

Dla linii, kierunku i przystanku pośredniego wydzielamy dwugodzinne grupy planowych przyjazdów między 07:00 a 19:00. Główna próba wymaga co najmniej pięciu planowych przyjazdów i dobrego pomiaru GPS dla każdego z nich. Krótki odstęp jest mniejszy od jednej czwartej mediany dodatnich odstępów rozkładowych danej grupy. Pary tego samego pojazdu są pomijane. Kolejność w GPS wynika z czasów przyjazdu.

Warunki spełniają grupy z 61 spośród 161 linii obecnych w rozkładach. Obejmują około 38% planowych przyjazdów w grupach spełniających warunek liczby kursów. Krótkie odstępy wystąpiły w **676 ze 184 190 par GPS (0,37%)**, na 35 liniach. Dla tej samej próby rozkład nie przewidywał odstępów poniżej progu. Na 179 było to 61 z 7572 par (0,81%). To wynik warunkowy względem kompletności obserwacji, nie oszacowanie częstości dla całej sieci.

Spośród tych 676 przypadków 466 można było ocenić na następnym wspólnym przystanku; **408 (87,6%)** nadal spełniało kryterium. Na dwóch kolejnych przystankach było to **275 z 333 (82,6%)**. Te same dwa kursy mogą tworzyć kilka obserwacji na różnych przystankach. Liczebności nie oznaczają liczby niezależnych par pojazdów ani incydentów. [Wyniki dobowe według linii](../benchmarks/final-v1/gps-headways-daily.csv), [utrzymywanie się odstępów](../benchmarks/final-v1/gps-headway-persistence-daily.csv).

## Porównanie sprzężenia

Wykonano 300 prób: 10 dób x 10 seedów x gamma=0/0,001/0,01, ze wspólnymi losowaniami i sprzężeniem w obrębie tej samej linii i kierunku. Dla gamma=0 i 0,001 ukończono po 100 przebiegów; przy gamma=0,01 ukończono 96, a cztery przekroczyły techniczną granicę 24 godzin opóźnienia. Nie liczymy pełnej oceny tego wariantu tylko z ukończonych realizacji.

Dla całej dostępnej próby udział krótkich odstępów zmienia się z 0,252% przy gamma=0 do 0,261% przy gamma=0,001, wobec 0,367% w GPS. Utrzymanie na następnym przystanku zmienia się z 76,60% do 77,10%, wobec 87,55% w GPS. Średni dobowy RMSE prognozy z 10 realizacji wzrasta z 240,59 do 240,89 s. Na 179 oba warianty nadal odtwarzają krótkie odstępy znacznie rzadziej niż GPS. Mała poprawa tych miar nie potwierdza realistycznego modelu zbijania ani przewagi na niezależnych danych. [Próby i statusy](../benchmarks/final-v1/des-gps-headway-replications.csv), [RMSE dobowe](../benchmarks/final-v1/des-gps-headway-rmse.csv).

## Odtwarzanie i otwarte ustalenie przeglądu

Analizę GPS wykonuje [analyze_gps_headways.py](../../tools/reports/analyze_gps_headways.py), a porównanie DES [compare_des_gps_headways.py](../../tools/reports/compare_des_gps_headways.py). Oba przyjmują lokalny katalog zamrożonych wejść jako pierwszy argument; szczegóły argumentów podaje `uv run python tools/reports/analyze_gps_headways.py --help` oraz `uv run python tools/reports/compare_des_gps_headways.py --help`. Wyniki wejściowe pozostają poza Git. Główne polecenie `reproduce_final.py --phase report` nie uruchamia tej dodatkowej analizy.

Przegląd PR #102 wykazał lukę w kontroli wznawiania: tożsamość eksperymentu przypina dwa skrypty i historyczny manifest TEST, ale nie bieżący kod silnika oraz normalizacji. Wznowienie po zmianie tego kodu może połączyć stare i nowe partycje. Przed ponownym obliczeniem lub wznowieniem należy dodać i sprawdzać fingerprint kodu produkcyjnego. To ustalenie nie jest dowodem zmieszania opublikowanych prób; bez lokalnych wejść nie odtworzono ich obliczeń. Obecny przegląd dokumentacji sprawdza zapisane agregaty, nie zastępuje tej kontroli pochodzenia.

[Końcowe wyniki](FINAL_WYNIKI.md), [audyt selekcji pomiarów na październikowych danych](../data/POKRYCIE_STATUSU_1.md). Ten ostatni audyt ma inny okres i inne mianowniki; jego pokrycia 52,05% nie przenosimy na powyższą próbę.
