# Audyt doboru linii do kolejnych analiz M5

Audyt wykonany 31.10.2026, bez nowych fitów, symulacji ani odczytu efektów interwencji. Celem jest dobór danych i przypadków do #33, #34, #35 oraz ewentualnego rozszerzenia S4/S5. Wyniki opisują zapisane rozkłady i obserwacje, nie aktualną ofertę ZTP. Nie zamykają żadnego z tych issues.

## Wniosek wykonawczy

Do #33/#34 rekomendujemy historycznie spójny zakres 27 linii z indywidualnymi modelami, z jawnym ograniczeniem zasięgu; głównym przypadkiem przejść między liniami jest para 194/494. Linia 179 pozostaje kontrolą propagacji wewnątrz linii. Pełne city wymaga jawnego zaakceptowania parametrów grupowych lub dalszej kalibracji; podzbiór 27 linii nie spełnia sam przez się celu city z #33. Przed eksperymentem trzeba rozstrzygnąć ten zakres i zamrozić protokół, a nie dobrać go według efektów.

Do porównania S4/S5 proponujemy panel 179, 304, 183 i 123. Zapewnia różne długości kursów, częstotliwości i zapasy. To lista kandydatów, nie zatwierdzone miejsca kontroli lub odcinki priorytetu. Wybór punktów, ich wsparcie i zgodność silnika wymagają osobnego audytu. Do #35 można porównać 304 z 123; 502 jest dodatkowym częstszym przypadkiem wymagającym kontroli słabszego pokrycia obserwacjami.

## Źródła i zgodność modeli

Zweryfikowano SHA wszystkich plików pięciu migawek: historyczny calib M3, wejścia oceny M4, rejestr batch-017 oraz nowsze calib/valid dla 179. Produkcyjny loader scenariusza S2-network27 potwierdził zgodność kalibracyjnej tożsamości modelu, zamrożenia LOO i banku brzegowego. Każdy lokalny model sprawdzono względem hashy warstwy globalnej i grupowej. Plik coverage ma osobny SHA; jego liczby dobrych przyjazdów calib odtworzono dokładnie z kanonicznego normalize, dla wszystkich 160 identyfikatorów linii.

Historyczne źródło obejmuje pięć dni calib (05/07/09/12/13.10) i trzy valid (06/08/14.10). Nowsze źródła zawierają 11 dni calib i cztery valid (06/08/14/26.10), lecz deklarowany zakres eksperymentu i dopasowany kandydat obejmują tylko 179. Zawartość pełnej sieci i raw pozostałych linii pozwala przygotować nowe wejścia bez ponownego pobierania tych dni; nie stanowi gotowej walidacji ani zgody na obejście zakresu loadera.

Rejestr batch-017 ma 27 modeli lokalnych, pozostałe 133 identyfikatory korzystają z grup: 122 regular, 9 frequent, 2 pooled. W historycznych dniach valid aktywne są 154/155/154 linie. Lokalne modele obejmują 50,36% wszystkich dobrych przyjazdów calib; nie oznacza to pokrycia połowy linii ani połowy doby. Nie oceniano tu poprawności predykcyjnej tych modeli na nowo. Pochodzenie route i liczebność nie dowodzą jakości dopasowania poza próbą.

Wszystkie historyczne modele używają gamma=0 i min_travel_s=None. Nowsze konteksty 179 mają minimum jazdy 1 s, a candidate inne parametry lokalne i szersze dane treningowe. Nie łączymy ich bezpośrednio w jeden porównawczy eksperyment z pozostałymi liniami. Rozszerzenie S4/S5 wymaga wspólnego, jawnie opisanego wariantu chronologicznego oraz sprawdzenia baseline/kalibracji; dodanie minimum do starszych modeli jest zmianą założenia, a nie neutralnym przełączeniem silnika.

## Pokrycie i zasady pomiaru

Pokrycie to liczba kanonicznych dobrych przyjazdów podzielona przez wszystkie planowe wizyty linii w danym dniu. Kursy z niejednoznacznym pojazdem odrzuca produkcyjny normalize. Minimum w zestawieniu pochodzi z trzech historycznych dni valid; dodatkowo zapisano minimum z czterech nowszych dni. Nie wyznaczano CI dla kompletnego opisu tych konkretnych zapisów, ani nie ekstrapolowano go na inne dni.

Częstotliwość opisuje mediana dodatnich odstępów rozkładowych na początku dominującego pełnego wzorca, osobno dla kierunków i dni, następnie mediana tych podsumowań. Okno rozkładowych startów wynosi [05:00,23:00). To nie jest wspólny odstęp wszystkich wariantów trasy na dowolnym przystanku. Zapisano udział dominującego wzorca i remisy; wybór punktu kontroli nadal wymaga lokalnego pomiaru. Rozkładowy zapas to czas od terminalnego przyjazdu poprzednika do pierwszego odjazdu następcy w tym samym bloku; nie jest równy dopasowanemu minimum obrotu.

Heurystyczny ekran gotowości wymaga lokalnego modelu, aktywności we wszystkich trzech dniach valid, co najmniej dwóch kierunków w oknie i minimum 30 dobrych przyjazdów na kierunek/dzień. Przechodzi 26 z 27 linii lokalnych. Nie przechodzi nocna 608, bez dziennej ekspozycji; nie jest to dowód błędu jej modelu. Sam próg 30 nie oznacza odpowiedniej jakości na każdym przystanku. Siedem linii lokalnych ma minimum pokrycia poniżej 50%: 128, 132, 163, 192, 199, 502 i 608.

## Kandydaci i kontrasty

- **179**: odstęp 10.00 min, mediana czasu kursu 38.00 min, mediana zapasu 16.00 min, minimum pokrycia 85.73% (cztery nowsze dni: 85.73%). Uzasadnienie: punkt odniesienia, krótki odstęp i brak przejść do innych linii w sprawdzonych blokach.
- **304**: odstęp 10.00 min, mediana czasu kursu 48.00 min, mediana zapasu 19.00 min, minimum pokrycia 80.37% (cztery nowsze dni: 80.37%). Uzasadnienie: podobny odstęp jak 179, dłuższy kurs i większy rozkładowy zapas.
- **183**: odstęp 15.00 min, mediana czasu kursu 29.00 min, mediana zapasu 11.00 min, minimum pokrycia 80.41% (cztery nowsze dni: 70.46%). Uzasadnienie: rzadszy i krótszy kurs, mniejszy zapas.
- **123**: odstęp 20.00 min, mediana czasu kursu 51.00 min, mediana zapasu 18.00 min, minimum pokrycia 70.62% (cztery nowsze dni: 70.62%). Uzasadnienie: rzadszy i dłuższy kurs.
- **194**: odstęp 19.00 min, mediana czasu kursu 50.00 min, mediana zapasu 14.00 min, minimum pokrycia 69.48% (cztery nowsze dni: 57.31%). Uzasadnienie: główny przypadek połączonych obiegów z 494.
- **494**: odstęp 19.25 min, mediana czasu kursu 48.00 min, mediana zapasu 17.00 min, minimum pokrycia 77.98% (cztery nowsze dni: 61.37%). Uzasadnienie: druga strona pary 194/494.
- **169**: odstęp 36.00 min, mediana czasu kursu 53.00 min, mediana zapasu 30.00 min, minimum pokrycia 90.97% (cztery nowsze dni: 90.52%). Uzasadnienie: przypadek utraconej propagacji do 469 poza zakresem 27 linii.
- **502**: odstęp 8.00 min, mediana czasu kursu 33.00 min, mediana zapasu 16.00 min, minimum pokrycia 48.04% (cztery nowsze dni: 48.04%). Uzasadnienie: częstsza linia, ale słabsze pokrycie.
- **704**: odstęp 3.00 min, mediana czasu kursu 15.50 min, mediana zapasu 0.00 min, minimum pokrycia 56.95% (cztery nowsze dni: 56.95%). Uzasadnienie: przypadek specjalny: częste odjazdy i zerowa mediana zapasu.

704 nie należy traktować jak zwykłej linii porównawczej: około 51,6% jej wejść do kolejnego kursu ma rozkładowy zapas mniejszy od dopasowanego minimum obrotu, przy medianie zapasu 0 s. Potrzebna jest inspekcja terminali, zgodności bloków i wykonalności chronologicznej. Żaden kandydat nie został wybrany na podstawie wielkości efektu scenariusza.

## Przejścia i granice kaskad

W trzech historycznych dniach valid są 1171 skierowane przejścia między różnymi liniami według GTFS. Po ograniczeniu obu końców do 27 linii pozostaje 291 (24,85%). Sama para 194/494 ma 279, czyli 95,88% zachowanych przejść. Pozostałe to m.in. przejścia 139 -> 608 i 174 -> 608. Liczba przejść nie jest liczbą dotkniętych kursów ani prognozą kaskady; jeden blok może mieć ich wiele.

169 ma 81 wejść z 469 i 93 wyjścia do 469; usunięcie 469 przecina te ścieżki. Model 469 pochodzi z group:regular, nie z indywidualnego fitu. Włączenie go jest możliwe jako jawnie warunkowe rozszerzenie zakresu. Dla 194 i 494 maksymalnie dwie inne linie występują później w jednym rzeczywistym łańcuchu rozkładowym; nie wolno wyznaczać zasięgu przez dowolne łączenie krawędzi zagregowanego grafu linii. Taka ścieżka mogłaby łączyć różne pojazdy i czasy.

Dla 179 w sprawdzonych dniach nie ma innych linii później w bloku. Jedno źródło może nadal dosięgnąć następnych kursów 179. Przy gamma=0 i niezależnym przestrzennie bazowym u nie ma mechanizmu, który przeniesie indywidualne opóźnienie do autobusu innego bloku tylko dlatego, że oba jadą tą samą ulicą. Szok u na wspólnym odcinku może natomiast bezpośrednio dotknąć wiele linii: to wspólna ekspozycja, którą należy oddzielić od pośredniej propagacji przez następców.

W #33 należy zatem osobno zapisać: jednostkę źródła (pojedynczy kurs albo wspólny odcinek/okno), bezpośrednio eksponowane kursy, pośrednich następców, pełny mianownik zasięgu i zakres modelu. Nie obiecujemy istnienia ostrego progu; brak skoku jest poprawnym wynikiem. Do porównania różnych źródeł używamy rozkładu siły zaburzenia i jawnej strukturalnej osiągalności, nie dobieramy źródła po największej kaskadzie.

## Artefakty i odtworzenie

```bash
uv run docs/audits/scenario_line_audit.py --output data/processed/scenarios/m5-line-audit-20261031-v3
```

Katalog zawiera route-summary.csv (160 linii), route-days.csv, direction-days.csv, cross-route-transitions.csv oraz sources.json. Skrypt nie zmienia danych wejściowych ani modeli. sources.json zapisuje SHA skryptu, pięciu manifestów, coverage i fingerprinty produkcyjnego loadera. CSV są lokalne, ignorowane przez Git; nie commitujemy danych. To audyt migawkowy, nie automatyczna aktualizacja po przyszłych danych.

Zweryfikowano integralność wejść, brak duplikatów kluczy obserwacji/planu, obecność obserwacji w rozkładzie, pokrycie [0,1], dokładną zgodność sum dobrych przyjazdów calib z coverage M4, zgodność lokalnych warstw modeli i działanie produkcyjnego loadera scenariuszy. Ruff oraz format skryptu i produkcji sprawdzone. Nie wykonywano ponownie regresji silnika, ponieważ kod src i testy nie zostały zmienione; nie prowadzono fitów, interwencji ani oceny skuteczności.

## Następny krok

Przygotować protokół #33: najpierw para 194/494 i 179 jako kontrast strukturalny, potem wiele źródeł w ustalonym zakresie sieci. Przed obliczeniami rozstrzygnąć, czy spełniamy city przez modele grupowe, czy raportujemy etap podzbioru i osobno planujemy city. Rozszerzenie S4/S5 na panel 179/304/183/123 jest oddzielnym eksperymentem, po ujednoliceniu chronologii i audycie lokalnych punktów. Nie ma potrzeby ponownej implementacji podstaw S4/S5.

### SHA źródeł

- `legacy_training`: `1405ee98407ee2165efeb33ac2df14c5386dbc78b2bc472c52738a1d0dd5fed9`; `data/processed/calib/m3-a-corridor-v2`.
- `legacy_evaluation`: `5ac134f53fa349e584dc2983774532e904a6c8ebfebb6027ddf8114f710df6ba`; `data/processed/validation/m4-evaluation-inputs-v1`.
- `registry`: `6804a220a712dee4261f3b268056075dab28ea50a7a693c4998bf7f43efc7954`; `data/processed/validation/m4-scaleout-v2/registries/batch-017`.
- `new_training`: `71a99bdc705911f43b5b10859bd44c61395a8d32b0667537d315c1d3b9092aae`; `data/processed/recalibration179-20261027/calib/179-chronological-20261027-v1`.
- `new_evaluation`: `4016a6d765696a1c9c99cbf8f9f549c461dea2b18e360edc03f23ffc165034fa`; `data/processed/recalibration179-20261027/validation`.
- `coverage`: `5c793b1402bffd056b2c786ea60afb13099a51deb0f2c7f52aeca7be8bffcd54`; `data/processed/validation/m4-scaleout-v2/coverage.csv`.
