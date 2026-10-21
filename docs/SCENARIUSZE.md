# Eksperymenty M5

`run-scenarios` porównuje baseline z interwencjami na wspólnych seedach. Parametry pochodzą z jawnego zamrożonego rejestru, a rozkład z konkretnego dnia usługi GTFS. Obserwacje ocenianego dnia nie sterują przebiegiem; poprzednik spoza zakresu korzysta z empirycznego banku calib.

## Uruchomienie S1

Konfiguracja `configs/scenarios/s1-layover.yaml` wskazuje migawkę `m3-a-corridor-v2`, rejestr po fitach M4 `m4-scaleout-v2/registries/batch-017`, sześć linii korytarza i trzy dni valid. Wymagane artefakty są lokalne i ignorowane przez Git. Brak plików wymaga odtworzenia ich według dokumentacji M3/M4; klon repozytorium sam ich nie zawiera.

```bash
uv run run-scenarios --scenario configs/scenarios/s1-layover.yaml --output data/processed/scenarios/m5-s1-v1 --stage audit
uv run run-scenarios --scenario configs/scenarios/s1-layover.yaml --output data/processed/scenarios/m5-s1-v1 --stage all
```

Wznowienie identycznego eksperymentu wymaga `--resume`. Runner sprawdza konfigurację, hashe danych/modeli/kodu i biblioteki. Kompletna partycja obejmuje dzień, replikację i wszystkie warianty. Uszkodzone pliki są odrzucane; przerwany zapis bez manifestu partycji jest zachowywany pod nazwą techniczną i obliczany ponownie. Nie uruchamiać równocześnie dwóch procesów piszących do tego samego katalogu.

```bash
uv run run-scenarios --scenario configs/scenarios/s1-layover.yaml --output data/processed/scenarios/m5-s1-v1 --stage all --resume
```

Smoke przygotowujemy jako osobny YAML z `smoke: true`, `replications: 2` i inną nazwą oraz katalogiem wyjściowym. Nie jest to pełny wynik badawczy. Pełny eksperyment wymaga minimum 30 replikacji. Zmiana silnika, dni, modeli albo konfiguracji wymaga nowego katalogu.

## Metryki i raport bez ponownej symulacji

```bash
uv run run-scenarios --scenario configs/scenarios/s1-layover.yaml --output data/processed/scenarios/m5-s1-v1 --stage metrics
uv run run-scenarios --scenario configs/scenarios/s1-layover.yaml --output data/processed/scenarios/m5-s1-v1 --stage report
```

Etapy te odczytują kompletne partycje zdarzeń i plany. Nie wymagają ponownego wywołania silnika. `analysis.json` wskazuje bieżącą wersję metryk w `analyses/metrics-<hash>/`; zapisane analizy mają własne manifesty. HTML i PNG trafiają do `reports/metrics-<hash>/`. Zmiana kodu raportowania może utworzyć nową analizę, zachowując zdarzenia i stare wyniki. Protokół raportowania musi odpowiadać protokołowi symulacji.

## Definicje i ograniczenia

- Efekt = scenariusz minus baseline. Dla opóźnienia, sigma_e i oczekiwania wartość ujemna oznacza obniżenie miary; dla pochłaniania dodatnia oznacza większą redukcję opóźnienia między końcem a następnym startem.
- Mediana i p90 dotyczą opóźnień zdarzeń w ustalonym oknie czasu rozkładowego. `sigma_e` to odchylenie standardowe błędu odstępu między sąsiadami rozkładowymi zgodnie z definicją M4, z filtrem odstępów i osobnymi przedziałami pozycji na trasie.
- Czas oczekiwania `W = E[h²]/(2E[h])` wykorzystuje odstępy rzeczywistych przyjazdów w grupach linia/kierunek/przystanek, także po wyprzedzaniu. Oba końce odstępu muszą być we wspólnym oknie analizy. Jest to przybliżenie dla losowo przychodzących pasażerów, bez ograniczeń pojemności i bez planowania przyjścia według rozkładu. Połączenie odstępów grup oznacza ważenie długością objętych odstępów, nie popytem pasażerskim. Nie uwzględniamy oczekiwania przed pierwszym i po ostatnim przyjeździe okna.
- Metryki pętli obejmują pełną dobę usługi (pozostałe miary korzystają z ustawionego okna analizy). Pochłanianie na pętli = opóźnienie końca poprzednika minus opóźnienie odjazdu następnego kursu. Korelacja przenoszenia używa par prawdziwych poprzedników GTFS obecnych w zakresie; przejścia spoza zakresu mają diagnostykę zapasu, lecz nie są traktowane jako pełne symulowane pary.
- Miara zależności linii to korelacja średnich reszt przyrostów opóźnienia w oknach na wspólnych skierowanych odcinkach. Centrowanie jest wykonywane osobno dla realizacji i linii/odcinka. Nie jest to estymacja przyczynowego kierunku kontagionu.
- Najpierw liczymy miary dnia/replikacji/wariantu, następnie równo ważymy dni w replikacji. Bootstrap losuje całe sparowane replikacje. CI Monte Carlo opisuje niepewność średniego efektu symulacji warunkowo na modelu i wybranych dniach; nie obejmuje niepewności fitu ani reprezentatywności dni. Brak danych lub zerowa wariancja korelacji ma jawny status. Brak choćby jednego wymaganego dnia nie jest usuwany przez zmianę wag.

S1 skaluje efektywny zapas na kwalifikowanych przejściach do kursów wskazanych linii. Mnożnik 1 jest kontrolą tożsamości. Brak poprzednika, niefinitywna lub ujemna przerwa pozostają bez zmian. Nie przebudowujemy rozkładu ani obiegów. Sekundy zmienionego zapasu nie są kosztem floty i nie dowodzą wykonalności operacyjnej.

CRN jest dokładne dla S1: te same tablice szumu i te same losowania banku. Dla nadpisań liczbowych parametrów zachowujemy bazowe losowania istniejącego `draw_noise`; zrealizowane wartości zmieniają się wraz ze skalą lub korelacją. Nadpisania drift/eta/loop dotyczą też rozstrzygniętych warstw per linia, wspólne parametry pozostają globalne. Zmiana topologii, rozkładu, `eta.df` i struktury okien nie jest obsługiwana. Fast wymaga gamma=0; dodatnie gamma wymaga SimPy.

## Nowe dane i nowa kalibracja

Nowe dni można najpierw ocenić przez mechanizm refresh M4 bez zmiany modelu. Sam napływ danych nie uruchamia fitu i nie nadpisuje wcześniejszego podziału calib/valid.

Nowa kalibracja oznacza nową tożsamość treningu, rejestr i walidację. Kopiujemy YAML scenariusza, wskazujemy zgodną nową migawkę/rejestr/dni oraz nowy katalog i ponawiamy baseline i interwencje razem. Nie porównujemy baseline starego modelu ze scenariuszem nowego. Dotychczasowy runner, metryki i konfiguracje interwencji pozostają do ponownego użycia.
