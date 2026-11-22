# Końcowe zamrożenie danych - final-v1

## Zakres końcowej oceny po imporcie listopadowym

Końcowy TEST obejmuje 10 zwykłych dób (7-9 i 13-19 listopada 2026 r.) oraz trzy osobno oceniane doby nietypowe (10-12 listopada). Po otrzymaniu danych z 15-20 listopada oceniliśmy ich kompletność na podstawie pokrycia i dostępności rozkładów, przed obliczeniem błędów modeli. Do TEST weszło pięć dób: 15 listopada jako dzień weekendowy oraz 16-19 listopada jako dni robocze. Dobę 20 listopada pominięto z powodu luki 36 min i braku pełnego pokrycia nocnego. Szczegóły kwalifikacji i sumy kontrolne są w [manifeście rozszerzenia](../benchmarks/final-v1/test-extension-coverage.json).

Doby CALIB i SELECT, dopasowane parametry, wybrany wariant, seedy i wcześniej użyte wersje GTFS utrzymano bez zmian. Nowe doby przeliczono tym samym protokołem, a wyniki zbiorcze, wykresy i przedziały ponownie wyznaczono z całego TEST. Wcześniejsze partie użyto po kontroli tożsamości wersji danych, modeli i protokołu. Rozkłady dla nowych dat pochodzą z uzupełnionego archiwum GTFS. Do symulacji scenariuszy wchodzą zwykłe doby po audycie rozkładów.

Surowy import jest w `data/raw_A/imports/2026-11-15-20`, a kwalifikacja i odtworzone zdarzenia w `data/processed/test-extension-2026-11-21`. Obliczenia rozszerzonego TEST są w `data/processed/final-v1-extended-test`. [Plan i polecenia przeliczenia](../superpowers/plans/2026-11-21-rozszerzony-test.md), [aktualne wyniki](../results/FINAL_WYNIKI.md), [odtworzenie publikacji i archiwum](ODTWARZANIE_FINAL.md).

## Pierwotna migawka i historia obliczeń

Poniższy zapis dotyczy pierwotnego podziału do 14 listopada, zachowanego w `data/processed/final-v1`. Polecenia uruchamiane na tym katalogu odwołują się do pierwotnych artefaktów. Bieżące raporty pod odnośnikami zawierają rozszerzoną ocenę.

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
- [ ] Końcowe dopasowania, wybór konfiguracji, test i scenariusze. Ukończono wspólne 2x256, diagnostykę, kontrolę interakcji i grupy 2x96. Zamrożono warstwy oraz prognozy przestrzenne 20x30. Ukończono lokalne 2x64 dla 155 kwalifikujących się linii, w tym kontrolowane ponowienie dwóch nieudanych punktów startowych. Ukończono porównanie SELECT, zamrożono wybrany model i oceniono wszystkie osiem dób TEST. Pozostają końcowe scenariusze i pozostałe diagnostyki wskazane w planie.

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

## Warstwy i prognozy przed fitami lokalnymi

Kontrola interakcji nie przekroczyła zamrożonego progu istotnej poprawy celu: najlepszy wariant poprawił go o 1,06%, przy progu 2%. Bazowy model pozostaje przy gamma=0 i bez dodatkowego blokowania. Nie jest to dowód braku rzeczywistych interakcji; wynik dotyczy tej warunkowej kontroli na CALIB.

Oba restarty grup ukończyły po 96 prób. Wybrano seed 40202 według minimum celu treningowego. Warstwy wspólna i grupowa są utrwalone w [rejestrze przestrzennym](../../configs/final/v1/spatial/snapshot.json), SHA `5400241fb464bcb848b771a21b59165e7935478306227b5acd0dc767ff439737`. Rejestr zawiera także sześć wspólnie dopasowanych warstw linii korytarza; nie oznacza to wykonania 155 planowanych fitów lokalnych. [Źródła i wybór warstw](../benchmarks/final-v1/shared-layers.json).

Model przestrzenny uczyły linie 124/144/169/173/174/179. Linie 123/138/139/194/494/704 pozostają wyłączone z jego uczenia, również z banku danych końców kursów. Prognozy tych sześciu linii powstają wyłącznie z zamrożonych parametrów, rozkładu GTFS i banku CALIB. Nie odczytujemy ich przyszłych opóźnień GPS do generowania prognoz.

[Polityka prognoz](../../configs/final/v1/spatial-evaluation.yaml) obejmuje 20 przyszłych dób: zwykłe i nietypowe dni SELECT oraz TEST. Każda doba ma 30 replikacji, z seedami 60101-60130 rozłącznymi z oceną celu treningowego. Seed dnia zależy także od daty, więc te same numery replikacji wyznaczają osobne strumienie dla różnych dób. Użyjemy ich również w porównaniu modeli, aby zachować parowanie. Wygenerowanie trajektorii TEST nie jest odczytem wyniku testu; ocenę względem GPS wykonamy dopiero po zamrożeniu konfiguracji.

Narzędzie `tools/calibration/run_final_spatial.py` zapisuje niezmienne części dzienne w `spatial-parts`, a następnie łączy zdarzenia strumieniowo w standardowy artefakt `spatial-loo/predictions`. Wznowienie sprawdza modele, seedy, bank i pochodzenie dnia; nie powtarza gotowych dni ani nie przyjmuje zmienionych części. Wszystkie replikacje muszą się udać. Nie usuwamy niekorzystnych przebiegów. Pliki wynikowe pozostają pod `data/processed/final-v1`.

Uruchomienie prognoz: `uv run python tools/calibration/run_final_spatial.py --phase predict`. Dopiero po ich ukończeniu oraz rzeczywistym commicie modeli polecenie `uv run python tools/calibration/run_final_spatial.py --phase seal --model-commit <pełny-SHA>` tworzy `loo_freeze.yaml`, sprawdzając zawartość warstw w Git. Do tego czasu lokalne fity linii chronionych pozostają zablokowane. Stan przygotowania i generowania jest zapisywany w `spatial-progress.json`, a log bieżącego uruchomienia w `/tmp/krakbus-final-spatial.log`.

Prognozy ukończono i związano z commitem modeli `2d4e57a5773104e9392e09dcb9673d23827950a8`. Artefakt ma SHA `62566cc5665098e7e5eab895aac59d6f517cd915ec87054974671820cfa3a36a` oraz 12 438 720 wierszy symulacji obejmujących replikacje. Liczba ta nie jest liczbą niezależnych obserwacji GPS. [Potwierdzenie zamrożenia](../../configs/final/v1/spatial/loo_freeze.yaml), [podsumowanie i pochodzenie](../benchmarks/final-v1/spatial-freeze.json). Nie obliczono błędów wobec przyszłego GPS.

## Lokalne dopasowania po zamrożeniu przestrzennym

Osobna migawka `local-training`, SHA `af1719090c61d266cc7b6c094f2dc39ac7687eebf66c74f41f716b18bd26e5e7`, przywraca 8510 końców kursów chronionych linii z tych samych 19 dób CALIB. Są dopuszczone do modeli lokalnych po zamrożeniu niezależnych prognoz. Wejścia modelu przestrzennego pozostają bez zmian. Przygotowanie sprawdza identyczność wszystkich innych plików oraz to, że usunięcie przywróconych wierszy odtwarza dokładnie poprzedni bank. Nie dopisujemy nowych dni ani zdarzeń do treningu.

Kolejka korzysta z istniejącego `krakbus.calib.batch` w zamrożonym workerze, z jednym procesem replikacji na partię. Każda kwalifikująca się linia ma dwa restarty po 64 próby, seedy 40301/40302. Raporty muszą mieć identyczną funkcję celu, właściwe warstwy, pełną historię i zgodny wynik modelu. Dopiero wtedy wybieramy minimum celu CALIB; remis rozstrzyga niższy seed. Niepełny lub nieudany restart nie jest pomijany przy publikacji wyniku linii.

Najpierw wykonujemy pomiar na 179. Po obu restartach kolejka dzieli pozostałe 154 linie na partie po trzy i uruchamia co najwyżej dwie partie naraz. Limit uwzględnia szczytowy RSS drugiego restartu, zapas 1,5x, minimum 2,8 GiB na proces i połowę fizycznego RAM. Gdy pomiar jest niedostępny, pozostaje jedna partia. Odczytany RAM tego komputera to 16 GiB. Pomiar używa `resource.getrusage`, bez zmiany silnika i losowań.

Uruchomienie: `uv run python tools/calibration/run_final_locals.py --jobs 2 --memory-gib 16`. Wznowienie weryfikuje i pomija gotowe raporty. Stan jest w `data/processed/final-v1/local-fits/progress.json`, pomiar w `resources.json`, a logi w podkatalogach partii. 179 ukończyła oba restarty po 64 próby; wybrano model z seeda 40302. Pomiar RSS wyniósł 1,585 GiB, więc ruszyły dwie partie równolegle. Licznik `accepted_routes` obejmuje linie z oboma ukończonymi restartami i poprawnym wyborem; aktualizuje się po rozliczeniu całej partii, a nie po pojedynczej próbie. Po wszystkich partiach powstanie rejestr oraz pokrycie. Ewentualne nieudane linie pozostaną jawnie oznaczone `needs_retry`, a cała seria nie zostanie przedstawiona jako kompletna.

## Modele odniesienia i propagacja GPS

Polecenie `uv run python tools/calibration/run_final_baselines.py` odtwarza migawkę `data/processed/final-v1/baselines`. Zawiera parametry i reszty AR, empiryczne przyrosty opóźnień oraz pule początków kursów z 19 dób CALIB. Do modelu i lokalnych pul zastosowano próg 30 obserwacji, z przejściem do szerszych grup przy małej próbie.

Tabela `gps-propagation-daily.parquet` zawiera liczbę par kolejnych kursów i liczbę odjazdów opóźnionych o co najmniej 120 s w przedziałach przerwy i opóźnienia poprzednika. Raportuje również wariant wymagający zgodności identyfikatora pojazdu i wariant z wyłączeniem 704 po obu stronach pary. W CALIB zgodność pojazdu spełnia 91 356 par, a po wyłączeniu 704 pozostaje 88 447.

Przygotowano liczenie MAE, RMSE i średniego błędu ze znakiem w sekundach dla średniej prognozy na zdarzenie oraz osobno dla każdej replikacji. Sprawdzono rozkład, AR i model empiryczny na 5311 wspólnych przyjazdach jednej doby CALIB linii 179. Końcowe porównanie z DES nadal czeka na ukończenie dopasowań lokalnych.

[Analiza propagacji GPS](../results/FINAL_PROPAGACJA_GPS.md) pokazuje odsetki i liczebności po przedziałach planowanej przerwy oraz opóźnienia poprzednika, dla wszystkich linii i po wyłączeniu 704.

Polecenie `uv run python tools/calibration/check_final_comparison.py` sprawdza porównanie rozkładu, AR, modelu empirycznego i trzech wariantów DES na jednej dobie CALIB. Domyślnie liczy 30 replikacji dla 5 października i raportuje linię 179. DES symuluje całą sieć tego dnia, z warstwami utrwalonymi przed fitami lokalnymi. Wszystkie warianty są oceniane na tych samych przyjazdach linii 179. Wynik techniczny jest zapisywany w `data/processed/final-v1/comparison-calib-smoke`, osobno dla średniej prognozy i każdego przebiegu. Wyniki SELECT i TEST powstaną po złożeniu rejestru lokalnego.

### Uruchomienie porównania na SELECT

Polecenie `uv run python tools/calibration/run_final_selection.py` bierze 9 zwykłych dób SELECT z niezmiennego podziału i rejestr ukończonych fitów lokalnych. Każda doba jest osobną partycją. Wznowienie sprawdza sumy wejść i istniejących wyników przed pominięciem gotowych dni. Skrypt czyta po jednej replikacji, używa wspólnego zbioru poprawnych przyjazdów dla sześciu wariantów i jawnie rozlicza linie aktywne w GTFS bez ocenialnego GPS. Kontrola zgodności kluczy, przystanków i czasu rozkładowego przeszła dla wszystkich 9 dób SELECT. Próba techniczna całej sieci używa opcji `--calib-day 2026-10-05` i zapisuje do osobnego katalogu.

Do porównania konfiguracji DES użyjemy średniej z dobowych RMSE średniej prognozy. W obrębie doby każde sparowane zdarzenie ma tę samą wagę, a każda doba ma równą wagę w rankingu. Przy równej wartości RMSE porównamy średni dobowy MAE. Pełny DES i DES bez wspólnego pola zakłóceń są kandydatami do wyboru konfiguracji. Rozcięcie obiegów mierzy wkład mechanizmu propagacji, a rozkład, AR i model empiryczny są punktami odniesienia. W przypadku dokładnego remisu obu metryk zachowamy pełny DES. Osobne tabele pokazują błędy pojedynczych realizacji. Konfigurację zapiszemy po SELECT przed obliczeniem metryk TEST.

### Przygotowanie scenariuszy z rozkładu

Polecenie `uv run python tools/calibration/audit_final_scenarios.py` sprawdza 17 dób (9 SELECT, 5 zwykłych TEST i 3 nietypowe TEST). Dla każdej zwykłej doby TEST wszystkie sześć historycznie zdefiniowanych odcinków ma ekspozycję w oknie 16:30-17:00. Przykładowo Muzeum Narodowe -> Jubilat ma 35 bezpośrednio eksponowanych kursów w dwa badane dni robocze i 21 w trzy dni weekendowe. Dla 301 w oknie 15:00-19:00 kwalifikuje się od 8 do 24 kursów zależnie od dnia. Przesunięcia o 2, 5 i 8 min nie powodują ujemnych przerw w obiegach ani przesunięć kursów innych linii w sprawdzonych dobach.

Dla rezerwy z Os. Podwawelskiego wszystkie trzy rozważane linie (124, 300, 708) mają ofertę kierunkową i przejazdy przez odcinek Muzeum Narodowe -> Jubilat na każdej sprawdzonej dobie. To kontrola dostępności oferty w rozkładzie. Faktyczną możliwość wysłania autobusu w odpowiednią lukę dla reakcji 2, 5 i 10 min zweryfikują przebiegi DES z informacją dostępną w chwili decyzji. Audyt zachowuje liczebności dzienne w `data/processed/final-v1/scenario-gtfs-audit`.

Polecenie `uv run python tools/calibration/prepare_final_arena.py` przygotowało 240 wierszy profili czasów planowych 139/124 z 19 dób CALIB. Sprawdzono 15 zestawień odstępu i doby dla nowej linii na pięciu zwykłych dobach TEST. Przy minimalnym obrocie planowym 6 min koszty zajęcia pojazdów wyniosły 118,25 pojazdogodziny dla odjazdów co 10 min, 82,39 dla 15 min i 69,95 dla 20 min. Wzmocnienie 139/124 mieści się w tolerancji 5% w każdej sprawdzonej konfiguracji; największa różnica wyniosła 4,49%. Koszt zostanie sprawdzony ponownie po uwzględnieniu właściwych parametrów obrotu z gotowego rejestru. Profile i koszty są w `data/processed/final-v1/scenario-arena-gtfs`. [Sumy kontrolne i wyniki przygotowania](../benchmarks/final-v1/selection-and-scenario-preparation.json).

### Ponowienie dopasowań 290 i 608

Pierwsza seria lokalna rozliczyła wszystkie 155 kwalifikujących się linii i zaakceptowała 153 modele. Linie 290 i 608 zatrzymały się przy ocenie początkowego modelu grupowego, przed optymalizacją. W symulacji startowe opóźnienia następnego kursu miały zerową zmienność, więc cecha korelacji między końcem poprzednika a startem następnego kursu była nieokreślona.

Dla obu linii przyjęto jeden jawny punkt początkowy z `loop.delta_mean_s=60` i `loop.delta_sd_s=60` (sekundy). Pozostałe wartości początkowe pochodzą z grupy. Na tym samym celu CALIB uzyskano skończone odległości 2,6556 dla 290 i 3,8296 dla 608. Oba zmienione parametry pozostają dopasowywane w ramach dotychczasowych granic. Próby z nieokreśloną korelacją są zapisywane jako nieudane w budżecie badania.

Polecenie `uv run python tools/calibration/retry_final_locals.py` uruchamia dwa restarty po 64 próby dla każdej linii, z tymi samymi seedami 40301/40302. [Decyzja i tożsamość punktu startowego](../benchmarks/final-v1/local-retry-decision.json). Wyniki są w `local-retry-v1`. Po obu pełnych restartach i sprawdzeniu zgodności celu skrypt łączy zwycięskie modele z 153 wcześniej zaakceptowanymi. Powstaje nowy rejestr `local-retry-v1/registry`, a `local-fits/progress.json` wskazuje jego ścieżkę. Skrypt SELECT pobiera aktualny rejestr z tego pliku.

Ponowienie obu linii ukończono 17 listopada o 22:27. W rejestrze zaakceptowano wszystkie 155 modeli lokalnych. [Wybrane restarty i SHA rejestru](../benchmarks/final-v1/local-fit-completion.json). Wznowienie fity lokalne wskazuje status `complete`, pustą listę błędów oraz rejestr `local-retry-v1/registry`. Uruchomiono porównanie SELECT poleceniem `uv run python tools/calibration/run_final_selection.py`; log jest w `/tmp/krakbus-final-selection.log`, a ukończone doby w `comparison-selection/partitions`.

### Ukończony wybór na SELECT

Porównanie ukończono 17 listopada o 23:04. Dziewięć zwykłych dób SELECT obejmuje 1 249 259 wspólnych przyjazdów. Średni dobowy RMSE średniej prognozy wyniósł 273,94 s dla AR, 293,63 s dla pełnego DES, 295,80 s dla DES bez wspólnych zakłóceń, 298,63 s po rozcięciu obiegów, 346,23 s dla modelu empirycznego i 357,57 s dla rozkładu. MAE pełnego DES wyniósł 185,45 s, a AR 190,90 s. Każda doba miała równą wagę po obliczeniu miar na zdarzeniach tej doby. [Ranking](../benchmarks/final-v1/selection-ranking.csv).

Zgodnie z zapisanym kryterium wybrano pełny DES spośród dwóch kandydatów DES. Wybór warstw i 155 modeli lokalnych utrwalono wraz z seedami oraz manifestami dobowymi w `data/processed/final-v1/selected-model`, SHA `f5baa77e7f160d2d9a6b39a1ca4699e8f62867cf410b8093eaba7110df0a7189`. [Decyzja przed TEST](../../configs/final/v1/selected-model.yaml) i [maszynowe potwierdzenie](../benchmarks/final-v1/selection-complete.json). AR uzyskał najniższy RMSE wśród wszystkich porównanych modeli. Ocena zamrożonego wyboru na TEST została ukończona; wynik znajduje się poniżej.

### Wykonanie TEST

Polecenie `uv run python tools/calibration/run_final_test.py` weryfikuje migawkę wybranego modelu, decyzję SELECT, parametry modeli odniesienia, kod oceny i rozłączność dat przed odczytem opóźnień TEST. Korzysta z kopii warstw i 155 modeli lokalnych utrwalonej w `selected-model/models`. Ocenia pięć zwykłych i trzy nietypowe doby TEST, z seedami 60101-60130. Zachowuje sześć porównywanych wariantów, a znacznik `selected_des` wskazuje pełny DES wybrany wcześniej na SELECT.

Wyniki każdej doby trafiają do niezmiennej partycji `data/processed/final-v1/comparison-test/partitions/YYYY-MM-DD`. Wznowienie sprawdza tożsamość źródeł, kodu i już ukończonych wyników. Bieżący stan jest w `comparison-test/progress.json`, a log uruchomienia w `/tmp/krakbus-final-test.log`.

Podsumowanie zachowuje grupy zwykłych dni roboczych, weekendów, dni nietypowych i wszystkich zwykłych dób. Główną miarą pozostaje średnia dobowych RMSE średniej prognozy po 30 replikacjach. Osobne wyniki replikacji są zapisane w partycjach dobowych.

Po wszystkich ośmiu dobach polecenie `uv run python tools/reports/publish_final_test.py` weryfikuje wspólne liczebności i kompletność replikacji, a następnie zapisuje `docs/results/FINAL_TEST_MODELI.md`, tabele w `docs/benchmarks/final-v1` i wykres w `docs/figures/final-v1`. Zliczenie najniższych RMSE na liniach używa wspólnej próby zwykłych dób i uwzględnia remisy. Dla bieżącego obliczenia uruchomiono publikację po uzyskaniu kompletu wyników; jej stan jest w `comparison-test/report-progress.json`. Układ raportu i wykres sprawdzono na kontrolnych danych CALIB.


### Ukończony TEST

Ocena TEST zakończyła się 17 listopada o 23:49. Wszystkie osiem partycji oraz podsumowanie przeszły kontrolę sum i zgodności prób. Pięć zwykłych dób zawiera 524 511 przyjazdów GPS, a trzy nietypowe 345 485. [Pełny opis, tabele i wykres](../results/FINAL_TEST_MODELI.md).

Dla zwykłych dób średni dobowy RMSE średniej prognozy wynosi 205,12 s dla wybranego pełnego DES, 209,76 s dla rozkładu i 231,36 s dla AR. MAE pełnego DES jest wyższy od rozkładu (136,58 vs 132,79 s). W dni robocze pełny DES ma niższy RMSE i MAE od rozkładu, a w weekendy obie miary są wyższe. Wariant z rozciętymi obiegami osiągnął najniższy RMSE zwykłego TEST, 192,39 s; jest to wynik ablacji mechanizmu obiegów przy wcześniej dopasowanych parametrach. Pełny DES zachowuje status wariantu wybranego na SELECT przed otwarciem TEST.

Raport i wykres sprawdzono po wygenerowaniu. Poprawiono formatowanie liczb w skrypcie publikacji, które usuwało przecinki z tekstu i zamieniało kropki kończące zdania na przecinki. Ponowna publikacja zachowała wyniki obliczeń; plik `test-complete.json` zawiera aktualne sumy raportu, figury i skryptu publikacji.

## Końcowe scenariusze zakłóceń i przerw

Oba przebiegi korzystają z niezmiennej decyzji `configs/final/v1/selected-model.yaml` i pełnego rejestru `data/processed/final-v1/selected-model/models`. Obejmują pięć zwykłych dób TEST oraz po 30 sparowanych seedów na dobę. Nie dopasowują parametrów. Wyniki zapisują osobno dla doby i seeda; ponowne wykonanie tego samego polecenia wznawia wyłącznie zgodne, zweryfikowane partie.

```bash
uv run python tools/calibration/run_final_disruptions.py
uv run python tools/calibration/run_final_buffer_301.py
```

Stan znajduje się odpowiednio w `data/processed/final-v1/scenario-disruptions/progress.json` i `data/processed/final-v1/scenario-buffer-301/progress.json`. Licznik `completed_pairs` oznacza liczbę ukończonych par doba/seed z planowanych 150; każda zawiera 18 interwencji zakłóceń albo cztery warianty przerwy. Manifest `run.json` przypina model, źródła, podział, reguły i kod.

Publikacja odmawia działania przy brakujących wynikach. Po ukończeniu:

```bash
uv run python tools/reports/publish_final_disruptions.py
uv run python tools/reports/publish_final_buffer_301.py
```

Raporty docelowe: `docs/results/FINAL_ZAKLOCENIA.md` i `docs/results/FINAL_PRZERWY_301.md`; wykresy i tabele trafiają do podkatalogów `final-v1`. Raport zakłóceń rozdziela kursy bezpośrednie i kolejne, a raport 301 odróżnia punktualność względem przesuniętego planu od faktycznej zmiany godziny przyjazdu. Samego uruchomienia nie traktujemy jako ukończenia eksperymentu.

Końcowe wyniki 301 są [opublikowane i zweryfikowane](../results/FINAL_PRZERWY_301.md): 150 par doba/seed, cztery warianty, komplet 600 przebiegów. Dodanie przerw nie poprawiło uzyskanej średniej punktualności; przy +5 min rzeczywisty przyjazd nastąpił średnio o 276,0 s później. Zakłócenia w sześciu lokalizacjach pozostają osobnym, trwającym przebiegiem.

## Końcowy eksperyment autobusu rezerwowego

`uv run python tools/calibration/run_final_reserve_bus.py` uruchamia pięć zwykłych dób TEST i po 30 seedów, z kontrolą bez rezerwy oraz dwiema regułami wyboru linii przy reakcji 2/5/10 min. Pełny DES i incydent Muzeum Narodowe -> Jubilat są wspólne dla wszystkich decyzji. Status i niezmienne partie znajdują się w `data/processed/final-v1/scenario-reserve-bus`. `completed_pairs` liczy 150 par doba/seed, każda zawiera dziewięć ocen decyzji.

Po ukończeniu `uv run python tools/reports/publish_final_reserve_bus.py` zapisuje `docs/results/FINAL_AUTOBUS_REZERWOWY.md`, wykres oraz tabele `reserve-bus-*` w katalogu końcowych benchmarków. Publikacja sprawdza wszystkie partycje i siatkę 1350 ocen. Reguły korzystają z informacji do 17:00; pełna przyszłość jest wykorzystywana dopiero do oceny. Zakres to dodatkowy odjazd z Os. Podwawelskiego, przy założeniu dostępnego jednego autobusu, bez ruchu nowego pojazdu po całej trasie i bez modelu liczby pasażerów.

Końcowe [wyniki rezerwy](../results/FINAL_AUTOBUS_REZERWOWY.md) są ukończone i sprawdzone: 150 symulacji incydentu, komplet 1350 ocen. Wyniki obu reguł są zbliżone. Raport oddziela wpływ na największą przerwę od średniego czasu do odjazdu i zachowuje ograniczenie do oferty trzech linii na jednym terminalu.

## Końcowy eksperyment linii do Areny

Adapter korzysta z wybranego pełnego DES i niezmiennych profili `scenario-arena-gtfs`. Porównuje 13 wariantów na dobę/seed: baseline, nową linię co 10/15/20 min z parametrami frequent/139/124 oraz wzmocnienie istniejących 139/124 przy zbliżonej zajętości pojazdów. Dozwolony błąd dopasowania planowego budżetu wynosi 5%. Zaplanowane 360 s obrotu spełnia minima końcowych modeli dawców.

```bash
uv run python tools/calibration/run_final_arena.py --mode smoke
uv run python tools/calibration/run_final_arena.py --mode full --smoke-reference data/processed/final-v1/scenario-arena-smoke
```

Smoke obejmuje wszystkie pięć zwykłych dób TEST i pierwszy seed; full obejmuje te same doby i 30 seedów, łącznie 1950 wariantów przebiegów. Full wymaga zgodnych modeli, źródeł, ustawień, kodu i wszystkich dziennych partycji smoke. Każda symulacja sprawdza chronologię oraz niezmienność trajektorii oryginalnych kursów względem kontroli. Wspólne losowania zachowanych zdarzeń są identyczne między ofertami.

Postęp: `data/processed/final-v1/scenario-arena-smoke/progress.json` i `scenario-arena-full/progress.json`. Po ukończeniu `checks.json` zawiera listę zweryfikowanych partycji oraz największą różnicę trajektorii oryginałów. Oceniane są bezpośrednie relacje między określonymi słupkami, z oknem 07:00-19:00; nie zastępują one historycznego porównania podróży Studio-Arena z dojściami i przesiadkami.

Końcowe [zakłócenia sześciu lokalizacji](../results/FINAL_ZAKLOCENIA.md) są ukończone i zweryfikowane: 150 par doba/seed i komplet 2700 interwencji. Wykres przedstawia średnie, wyniki poszczególnych dób i przedziały z losowania całych dób. Wyższa dawka może zmienić kolejność średnich skutków lokalizacji; wnioski pozostają ograniczone do zamrożonego modelu i pięciu dób TEST.

Próba techniczna Areny jest [zaliczona](../benchmarks/final-v1/arena-smoke-complete.json): 65 przebiegów, 0 s różnicy trajektorii oryginałów, brak naruszeń i maksymalna różnica planowego budżetu 4,4891%. Pełna seria wystartowała po tej kontroli. `uv run python tools/reports/publish_final_arena.py` wymaga całej serii full, odrzuca brakujące dni, seedy lub warianty, a brak bezpośredniej oferty zachowuje jako brak miary.

Docelowy raport Areny to `docs/results/FINAL_LINIA_ARENA.md`, a wykres `docs/figures/final-v1/arena-direct-wait.png`. Tabele `arena-direct-*` zawierają miary relacji i pokrycie okna, a `arena-resources-*` koszt oraz dodatkową flotę. Pliki mają powstać dopiero po ukończeniu pełnej serii; wykresy użyte do kontroli układu na smoke nie są jej wynikami.

Pełna [seria Areny](../results/FINAL_LINIA_ARENA.md) jest ukończona i zweryfikowana: 150 par doba/seed, 1950 przebiegów, 23 400 wierszy miar, identyczne trajektorie oryginalnych kursów i brak naruszeń chronologii. Raport zawiera wyłącznie właściwe wyniki full. Kontrola nie zastępuje odświeżenia paczek Unity ani historycznego porównania podróży z przesiadkami.

## Ocena przenoszenia na linie wyłączone z kalibracji

```bash
uv run python tools/calibration/score_final_spatial.py
uv run python tools/reports/publish_final_spatial.py
```

Ukończona ocena znajduje się w `data/processed/final-v1/comparison-spatial-test`, a [raport](../results/FINAL_TRANSFER_LINII.md) zawiera wynik transferu grupowego, istniejących parametrów indywidualnych i rozkładu. Prognozy przestrzenne pozostają niezmienione. Dla lokalnych modeli zastosowano ten sam bank CALIB i zakres sześciu linii, a nie pełnosieciowe obiegi. Bank nie zawiera żadnej z sześciu linii kontrolnych. Osiem dobowych partycji przechowuje oddzielnie błąd średniej prognozy i błędy poszczególnych replikacji oraz pokrycie GPS.

Zwykłe doby: 64 696 przyjazdów; nietypowe: 39 394. Wszystkie warianty i seedy mają identyczne przyjazdy w danej dobie. Pierwszy seed transferu został odtworzony dla każdej doby z dokładnością 1e-6 s. Wynik ma zakres sześciu linii wyłączonych jednocześnie z treningu wspólnych warstw, nie pełnego przeglądu każdej linii miasta.

## Diagnostyka dopasowania

`uv run python tools/reports/final_fit_diagnostics.py` odczytuje zamrożone historie prób i wybrany rejestr. [Raport](../results/FINAL_DIAGNOSTYKA_DOPASOWANIA.md) rozlicza 310 restartów, późną poprawę celu, osiem parametrów każdej linii i odległość od granic w odpowiedniej skali. To ocena ograniczeń obecnego dopasowania; nie uruchamia kolejnych prób. Tabele mają prefiks `fit-*` w końcowych benchmarkach.

## Rankingi podatności

`uv run python tools/reports/final_disruption_rankings.py` sprawdza historyczną wersję wzoru, wyznacza wskaźniki z zamrożonego GTFS i zapisuje oddzielną migawkę `diagnostics-rankings-plan`, a następnie zestawia je ze skutkami DES. [Raport](../results/FINAL_RANKINGI_PODATNOSCI.md) zachowuje braki dla stałego rankingu. Jest to retrospektywne sprawdzenie wcześniejszych, stałych wzorów, nie nowy eksperyment z liczbowymi prognozami zamrożonymi przed końcowym TEST.

## Stabilność Monte Carlo i ogony opóźnień

```bash
uv run python tools/calibration/run_final_mc.py
uv run python tools/reports/publish_final_mc.py
```

Ukończono [diagnostykę](../results/FINAL_STABILNOSC_MC.md) 3090 przebiegów w `data/processed/final-v1/diagnostics-mc`. Z góry wybrano pierwsze poniedziałek, sobotę i niedzielę w CALIB oraz linie korytarza, 195/301/610 i największy liczebnie fallback CALIB z co najmniej trzema dniami. Oryginalne 30 seedów porównano z 1000 dodatkowymi, rozłącznymi seedami 71001-72000. Zakres to 10 celowo wybranych linii, nie pełna ocena całego miasta.

Checkpointy co 10 seedów są niezmienne i umożliwiają wznowienie przy identycznych źródłach i kodzie. Każdy zawiera sumę prognoz oraz statystyki wszystkich losowań; nie obcina się skrajności. Publikacja weryfikuje wszystkie 315 partycji i odróżnia szum eta, czas przejazdu, opóźnienie przyjazdu oraz błąd Monte Carlo średniej prognozy. Główny TEST i wybrane parametry pozostają niezmienione.
