# Hipotetyczna linia przez Miasteczko AGH i Arenę

Stan 12.11.2026: pełny eksperyment operacyjny przeliczono po ponownym dopasowaniu DES i dodaniu czekania na początku każdego kursu. Trasa, dni, częstotliwości i sposób porównania kosztów pozostały takie same. [Nowy protokół z przypiętymi źródłami](../../configs/experiments/scheduled-start-v2/new-line.yaml) · [Agregaty i tożsamość źródeł](../benchmarks/scheduled-refit-new-line.json).

Linia łączy Przybyszewskiego, Miasteczko Studenckie AGH i Arenę przy al. Pokoju, po 21 przystanków w obu kierunkach, z odcinków 139 i 124. Jest to hipotetyczna oferta. [Przebieg i ograniczenia uliczne](../audits/ARENA_ULICE_I_KONCOWKI.md) pozostają oddzielne od wyników symulacji.

## Zakres porównania

Oceniliśmy 6, 8 i 14 października 2026 r., po 30 sparowanych powtórzeń na dobę. Każda jednostka dzień-powtórzenie obejmuje dotychczasową ofertę, trzy wzmocnienia 139/124 i dziewięć wariantów nowej linii: częstotliwości 10, 15 i 20 min oraz trzy zestawy pożyczonych parametrów. Łącznie to 1170 logicznych realizacji. Model nowej linii korzysta z parametrów grupy częstych linii; osobno sprawdzamy przeniesienie całych lokalnych zestawów 139 i 124. Nowa linia nie ma własnych obserwacji ani dopasowania.

Obiegi nowych autobusów są osobne. Przy braku interakcji między pojazdami dodanie oferty powinno zachować trajektorie oryginalnych kursów. Maksymalna różnica wyniosła 0 s, co potwierdza tę kontrolę wykonania. Nie jest to dowód korzystnego wpływu nowej linii na pozostały ruch. Wszystkie partycje przeszły kontrolę sum. Dwie krawędzie trasy powrotnej mają plan tylko z 13 października w danych treningowych, co ogranicza pokrycie źródeł.

## Koszt oferty

Koszt liczymy od pierwszego odjazdu do ostatniego przyjazdu bloku, razem z przerwami między kursami. Nie obejmuje dojazdu z zajezdni, powrotu ani rezerwy poza blokiem. Wyniki planowego kosztu są takie same jak we wcześniejszej wersji.

| Odjazdy nowej linii | Kursy nowej linii | Bloki nowej linii | Dodatkowe pojazdogodziny nowej linii [h/dobę] | Dodatkowe pojazdogodziny wzmocnienia 139/124 [h/dobę] |
| --- | ---: | ---: | ---: | ---: |
| Co 10 min | 144 | 10 | 118,25 | 117,43 |
| Co 15 min | 96 | 7 | 82,39 | 82,86 |
| Co 20 min | 72 | 6 | 69,95 | 71,06 |

Wszystkie dziewięć par planów spełniło tolerancję kosztu 5%. Liczba bloków pochodzi z algorytmu zachłannego i nie dowodzi minimalnej możliwej floty. Dobór wzmocnień wykonano przed odczytaniem skutków DES.

![Koszt dodatkowej oferty](../figures/arena-service/scheduled-start-v2/koszt-oferty.png)

## Regularność bezpośredniej relacji

Poniżej pokazujemy nową linię co 15 min z parametrami grupy częstych linii. Najpierw uśredniamy powtórzenia w dobie, potem równo ważymy trzy doby. Wskaźnik W = sum(h²)/(2 sum(h)) opisuje oczekiwanie przy równomiernym pojawianiu się pasażerów w pokryciu pełnych odstępów. Nie obejmuje końców całego okna 7:00-19:00 i nie jest czasem podróży od drzwi do drzwi.

| Relacja | Średnia liczba odjazdów w oknie | W [min] | CV odstępów | Pokrycie pełnych odstępów [h] |
| --- | ---: | ---: | ---: | ---: |
| Miasteczko AGH -> Arena | 48,0 | 7,726 | 0,1550 | 11,810 |
| Arena -> Miasteczko AGH | 48,0 | 7,519 | 0,0361 | 11,753 |

Obowiązująca oferta autobusowa nie ma bezpośredniego kursu łączącego obie końcówki tych relacji. W tej mierze brak bezpośredniej oferty pozostaje brakiem wyniku, a nie zerowym oczekiwaniem. Alternatywy z tramwajem, dojściami i przesiadkami oceniamy osobno w [porównaniu planowych podróży](../audits/ARENA_PODROZE_WYNIKI.md), które nie zależy od tej zmiany DES.

![Oczekiwanie przy trzech częstotliwościach i trzech przenoszonych zestawach parametrów](../figures/arena-service/scheduled-start-v2/oczekiwanie-nowej-linii.png)

## Wspólne fragmenty tras

Na odcinkach obsługiwanych już przez 139 lub 124 porównujemy spadek W względem dotychczasowej oferty. Tabela dotyczy taktu 15 min i parametrów grupy częstych linii. Przedziały 95% powstały z 1000 losowań całych sparowanych powtórzeń, z równymi wagami dób. Opisują losowość symulacji przy ustalonych dniach i modelach, bez niepewności transferu parametrów.

| Relacja | Nowa linia: spadek W [s] | Wzmocnienie: spadek W [s] |
| --- | ---: | ---: |
| Miasteczko AGH -> Plac Inwalidów | 76,1 [73,9; 78,4] | 40,6 [39,5; 41,9] |
| Plac Inwalidów -> Arena | 223,3 [221,2; 225,3] | 88,8 [87,4; 90,1] |
| Arena -> Plac Inwalidów | 242,7 [241,8; 243,6] | 88,7 [87,6; 89,7] |
| Plac Inwalidów -> Miasteczko AGH | 114,5 [111,3; 117,3] | 78,7 [77,1; 80,3] |

![Spadek wskaźnika oczekiwania na wspólnych fragmentach tras](../figures/arena-service/scheduled-start-v2/wspolne-relacje.png)

Nowa linia dała większy oszacowany spadek W na tych czterech relacjach. Wzmocnienie zapewnia też dodatkową ofertę poza nimi, dlatego ten wynik nie stanowi porównania korzyści całej sieci ani opłacalności. Różnica dwóch skutków względem kontroli nie jest tu osobno testowanym kontrastem między interwencjami.

## Wrażliwość na przenoszone parametry

Dla nowej linii co 15 min średnie opóźnienie względem jej własnego planu wyniosło 185,2 s przy parametrach grupy częstych linii, 195,3 s przy zestawie 124 i 235,9 s przy zestawie 139. Średni czas kursu wyniósł odpowiednio 43,23, 43,29 i 45,49 min. To predykcje zależne od pożyczonego modelu, a nie pomiary nieistniejącej linii. Bez popytu, pojemności, wyboru trasy i modelu korków nie wyznaczamy liczby pasażerów ani zatwierdzenia operacyjnego.

## Odtworzenie

Artefakt: data/processed/scheduled-start-refit-v1/new-line-full-v1, SHA run.json: `5538d168fbd9ec794b72c2424e9c24be0eb6002ccf3956e2c681976d2a313f11`. Poprzedza go zgodny smoke w new-line-smoke-v1. Kod tego przebiegu zachowano w new-line-runtime. Późniejsze poprawki zabezpieczeń wersji wejść i początkowego postoju nie zmieniają tych wyników; [kontrola 45 migawek](../benchmarks/scheduled-refit-initial-dwell.json) potwierdziła zerowy planowy postój początkowy we wszystkich użytych sieciach.

```bash
PYTHONPATH=data/processed/scheduled-start-refit-v1/new-line-runtime/src uv run python -m krakbus.scenarios.new_line_report --output data/processed/scheduled-start-refit-v1/new-line-full-v1
uv run python tools/reports/publish_scheduled_new_line.py
```

Pełne agregaty: [oferta według relacji](../benchmarks/scheduled-refit-new-line-absolute.csv), [sparowane różnice](../benchmarks/scheduled-refit-new-line-pairs.csv), [statystyki linii](../benchmarks/scheduled-refit-new-line-routes.csv). [Uruchomienie aktualnego pokazu Unity](../unity/UNITY_ARENA.md).
