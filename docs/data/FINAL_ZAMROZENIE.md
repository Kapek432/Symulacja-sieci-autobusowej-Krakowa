# Końcowe zamrożenie danych - final-v1

Decyzja użytkownika z 16 listopada 2026 r.: zbiór jest zamknięty, bez kolejnych dostaw dni. Surowe dane skopiowano do niezmiennej migawki `data/processed/final-v1/raw-inputs`; dotychczasowe katalogi robocze i modele pozostają nienaruszone. Zdarzenia i powiązania kursów przetworzono od początku w osobnym katalogu.

## Źródła i kompletność

- 11 912 plików loggera i archiwów GTFS, 3 923 987 727 bajtów. Każdy plik ma SHA-256; kopia nie używa hardlinków do zmienialnych źródeł.
- Najpóźniejszy odczyt VehiclePositions to 15 listopada 22:58:46 UTC, czyli 23:58:46 lokalnie. Do pełnej obsługi doby 15 listopada potrzeba danych do 04:00 dnia następnego, więc tej doby nie zaliczono do końcowego testu.
- Ponownie przetworzono 43 doby: 33 kompletne zwykłe, 7 oznaczonych jako nietypowe, 3 wykluczone. Doba 23 października nie spełnia progu jakości, 4 października jest poza zakresem i ma braki, a 15 listopada pozostaje niepełna.

[Maszynowy opis i sumy kontrolne](../benchmarks/final-v1/data-freeze.json), [rejestr wszystkich dób z przyczynami kwalifikacji](../benchmarks/final-v1/day-cohorts.csv), [zamrożony podział](../../configs/final/v1/split.yaml).

## Podział przyjęty przed scoringiem

| Rola | Okno kalendarzowe | Zwykłe dni robocze | Zwykłe dni weekendowe | Dni nietypowe, osobna kohorta |
| --- | --- | ---: | ---: | ---: |
| CALIB | 05-25.10 | 14 | 5 | 1 |
| SELECT | 26.10-06.11 | 9 | 0 | 3 |
| TEST | 07-14.11 | 2 | 3 | 3 |

Daty w oknach nie są automatycznie przyjętymi dniami; kwalifikacja uwzględnia luki, liczbę zdarzeń, dostępność rozkładu i pełne okno nocne. Dni nietypowe są oddzielone od zwykłej kalibracji i ocen. Statusy `check` z rejestru dni specjalnych pozostają w tej osobnej kohorcie; nie przeniesiono ich do zwykłych dni na podstawie błędów modelu.

Główny test zwykłych dni to 7, 8, 9, 13 i 14 listopada. Test nietypowy obejmuje oddzielnie 10, 11 i 12 listopada. Wybór powstał wyłącznie z dat i jakości, przed oceną końcowego modelu.

Dwa zwykłe dni robocze ograniczają ocenę generalizacji. Zgodnie z decyzją o zamknięciu źródeł nie oczekujemy na proponowane wcześniej pięć takich dni i nie uzupełniamy próby dniami rozwojowymi. Wyniki trzeba pokazać osobno według doby i typu dnia. Przedziały z losowań modelu nie zastępują niepewności między dniami. SELECT nie zawiera zwykłych weekendów; ich wyniki testowe nie mogą służyć późniejszemu wyborowi modelu.

## Stan wykonania

- [x] Niezmienna kopia źródeł i sumy kontrolne.
- [x] Ponowne przetworzenie zdarzeń oraz rejestru jakości.
- [x] Zamrożony podział i osobne dni nietypowe.
- [x] Osobna konfiguracja CLI; brak dziedziczenia ról ze starego podziału.
- [x] Wejścia kalibracji wszystkich linii z wyłączeniem chronionych linii z banku warunków brzegowych. Usunięto 8510 takich rekordów; training zawiera wyłącznie 19 dób CALIB i puste `valid`.
- [ ] Końcowe dopasowania, wybór konfiguracji, test i scenariusze. Ukończono oba restarty po 256 prób i ponowną diagnostykę. Trwa kontrola interakcji; jej bieżący stan jest w `data/processed/final-v1/refinement-256/fit-progress.json`, a log w `refinement-256/interactions.log`. Grupy, prognozy przestrzenne i fity lokalne nie są jeszcze gotowe.

Do danych kalibracyjnych trafiły obserwacje 162 linii. To liczba przed kwalifikacją do indywidualnego fitu, a nie liczba zakończonych dopasowań.

## Kwalifikacja do fitów lokalnych

Przed fitami lokalnymi przyjęto co najmniej 200 poprawnych przyjazdów w co najmniej trzech różnych dobach CALIB. Próg trzech dób ogranicza dopasowanie na pojedynczym dniu; nie stanowi dowodu identyfikowalności ośmiu parametrów. Liczymy tylko skończone wartości kanonicznego opóźnienia przyjazdu. Kwalifikacja nie odczytuje SELECT ani TEST.

Warunki spełnia 155 ze 162 linii treningowych. Linie 434, 476, 609, 903, 915, 918 i 948 mają mniej niż 200 poprawnych przyjazdów, więc zachowają model grupowy. Do indywidualnego fitu kwalifikują się także 301, 195, 610 oraz wszystkie sześć linii chronionych przestrzennie. Ich fity lokalne wolno uruchomić dopiero po zamrożeniu modelu i prognoz bez ich udziału w uczeniu warstw wspólnych.

[Pokrycie każdej linii](../benchmarks/final-v1/route-coverage.csv) i [maszynowy plan fitów](../benchmarks/final-v1/local-fit-plan.json) zawierają liczebności oraz przyjęte progi i budżety. Status planu opisuje stan przy jego utworzeniu; bieżące wykonanie ma osobne artefakty.

Niezmienny plan lokalny jest w `data/processed/final-v1/route-plan`, SHA `7e787f9a81d086a58d90171cca7d45ef8cca16fed7e0ab1c60d6b7dd87faa185`. Obejmuje dwa restarty po 64 próby, z seedami 40301 i 40302, dla każdej kwalifikującej się linii, również sześciu linii korytarza po zamrożeniu warstw wspólnych. Wygrywa minimum celu treningowego po ukończeniu obu restartów. To zaplanowane 19 840 prób lokalnych; kwalifikacja nie oznacza ich wykonania. Odtworzenie: `uv run python tools/calibration/prepare_final_routes.py`.

## Odtworzenie przygotowania

```bash
uv run python tools/calibration/run_final_freeze.py --phase sources
uv run build-events --config configs/final/v1/observations.yaml
uv run python tools/calibration/run_final_freeze.py --phase split
uv run python tools/calibration/run_final_freeze.py --phase training
```

Istniejące migawki są sprawdzane, a zmiana zamrożonych decyzji lub źródeł wymaga nowej wersji. Polecenie `--phase corridor` rozpoczyna dwa restarty po 128 prób w zamrożonym workerze, dopiero po przygotowaniu wejść treningowych. Nie jest poleceniem ukończenia całej hierarchii modeli.

Po ukończeniu obu restartów polecenie `uv run python tools/calibration/run_final_freeze.py --phase layers` wybiera minimum celu treningowego, uruchamia kontrolę interakcji, a następnie dopasowanie grup. Używa tego samego zamrożonego kodu oraz osobnej migawki konfiguracji, modelu i identyfikatorów wejść. Gotowe raporty są weryfikowane i pomijane przy wznowieniu. Raport z innej konfiguracji jest odrzucany. Jeśli kontrola interakcji wskazuje konieczność wspólnego refitu, etap grup nie rusza; ten przypadek wymaga rozstrzygnięcia i przeliczenia przed zamrożeniem modeli. Polecenie nie wykonuje oceny SELECT ani TEST i nie publikuje jeszcze rejestru końcowego.

## Diagnostyka wspólnego fitu i rozszerzenie budżetu

Oba początkowe restarty ukończyły po 128 prób. Cel treningowy wyniósł 3,9111 i 3,5849; drugi wynik był lepszy również na dodatkowych seedach treningowych. Te wartości są bezwymiarową funkcją celu, a nie błędem przyjazdu w sekundach. [Ukończona seria 128 prób](../benchmarks/final-v1/corridor-fit-128.json), [diagnostyka i ustawienia](../benchmarks/final-v1/corridor-stability-128.json).

W ostatnich 16 próbach drugiego restartu cel poprawił się o 2,81%, powyżej progu 2%. Diagnostyka wskazała też rozrzut parametrów wspólnych między restartami, ale nie zmianę rankingu na dodatkowych seedach, stratę cech ani pogorszenie względem modelu początkowego. Nie traktujemy tej serii jako dowodu zbieżności ani identyfikowalności parametrów.

Przed odczytem wyników TEST przyjęto jedno rozszerzenie obu restartów: dodatkowe 128 prób, do łącznego budżetu 256 na restart. Zachowujemy ten sam CALIB, cel, granice, kod i seedy; nie uruchamiamy nowych losowań od początku. Kopie zakończonych badań są kontynuowane w `refinement-256`, a pierwotne katalogi 128 pozostają niezmienione. Zatrzymano zależną kolejkę pierwszej kontroli interakcji przed fitami grup; jej wyniki robocze zachowano.

Wykonanie: `uv run python tools/calibration/refine_final_corridor.py --phase all`. Po obu pełnych rozszerzeniach nastąpi ponowna diagnostyka. Utrzymana późna poprawa, zmiana rankingu na dodatkowych seedach lub niepoprawna ocena zatrzymają kolejkę do rozstrzygnięcia, bez automatycznego zwiększania budżetu po raz kolejny. Sam rozrzut parametrów będzie jawnie raportowany jako ograniczenie; nie jest przedziałem ufności ani oceną błędu predykcji. Po pozytywnej kontroli ruszą kontrola interakcji i grupy dla wybranego rozszerzonego modelu.

Oba rozszerzone restarty ukończyły po 256 prób, z celem treningowym 3,5605 i 3,4521. Wybrano ponownie seed 40102. W ostatnich 16 próbach nie było poprawy; ranking pozostał taki sam na dodatkowych seedach CALIB. Pozostaje sygnał rozrzutu parametrów wspólnych, więc wynik jest operacyjnym kandydatem do oceny, a nie dowodem jednoznacznego wyznaczenia parametrów. [Wybór po 256 próbach](../benchmarks/final-v1/corridor-fit-256.json), [pełna diagnostyka](../benchmarks/final-v1/corridor-stability-256.json). SELECT i TEST pozostają niewykorzystane.

Pierwsze uruchomienie interakcji po rozszerzeniu zatrzymało się przed próbami z powodu różnicy między ścieżką dowiązania `refinement-256/worker` a kanoniczną ścieżką zamrożonego kodu. Launchery rozwiązują teraz dowiązanie przed ustawieniem `cwd` i `PYTHONPATH`; nie zmieniono kodu workera ani ukończonych fitów. Kolejkę wznowiono przez `uv run python tools/calibration/refine_final_corridor.py --phase layers`, bez ponownej kalibracji i diagnostyki.

Narzędzie `tools/calibration/freeze_final_layers.py --root data/processed/final-v1/refinement-256` przygotowano do zamrożenia warstw po ukończeniu obu grup po 96 prób. Sprawdza historie, pochodzenie wybranego modelu i konfigurację; wykonuje się w zamrożonym workerze. Samo zamrożenie warstw nie zastępuje prognoz przestrzennych ani końcowej oceny SELECT/TEST.

Kontrola wznowienia pipeline'u nie przebudowała żadnego dnia i zachowała identyczny manifest `55b4a5c7292cd3a2`. Automatyczne bramki porównują roboczy podział i każdy treningowy plik zdarzeń oraz powiązań kursów z zamrożonymi SHA; kontrolują także ewentualną istniejącą migawkę treningową. Konfiguracje restartów są kopiowane do niezmiennej migawki również przy protokole spoza repozytorium.
