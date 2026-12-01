# S83 - uruchamianie porównania planowych podróży

Porównanie obejmuje trzy daty historyczne oraz oferty co 10, 15 i 20 min. [Wyniki](../audits/ARENA_PODROZE_WYNIKI.md) · [Audyt grafu](../audits/ARENA_PODROZE_DOJSCIA_I_PUNKTY.md) · [Źródła](../audits/ARENA_PODROZE_ZRODLA_ROZKLADOW.md). Projekt i plan opisują zakres zaakceptowany przed implementacją.

## Polecenia

```bash
uv run compare-journeys freeze --protocol /sciezka/do/protocol.yaml --output data/processed/scenarios/s83-inputs-v1
uv run compare-journeys run --inputs data/processed/scenarios/s83-inputs-v1 --output data/processed/scenarios/s83-comparison-v1
uv run compare-journeys run --inputs data/processed/scenarios/s83-inputs-v1 --output data/processed/scenarios/s83-comparison-v1 --resume
uv run compare-journeys report --output data/processed/scenarios/s83-comparison-v1
```

Ścieżka protocol.yaml powyżej jest miejscem na rzeczywiście przygotowany plik, nie istniejącym zamrożeniem. Polecenie freeze wymaga nowego katalogu; nie nadpisuje wcześniejszej wersji. Zmiana źródła, punktu, limitu, kodu lub konfiguracji wymaga nowego zamrożenia i katalogu wyników. Run odrzuca uszkodzoną partycję i nie nadpisuje plików bez manifestu. Zgodne resume pozostawia bajty i czas modyfikacji partycji bez zmian. Report sprawdza SHA wyników i parametry zapisane przy obliczeniach, bez zmiany tolerancji remisu na podstawie późniejszej konfiguracji.

## Format przygotowanych wejść

Protocol to YAML schema=s83-inputs-v1. Wymagane pola: mode (full albo jawny smoke), days (daty ISO), limits (kontrakt Limits), points (id -> node/lat/lon), relations (id/origin/destination/role), window_s, step_s, walking (ścieżka do JSON grafu wspólnego lub mapa dat do osobnych JSON), audits oraz źródłowe sources i datasets według dnia. Źródła A/M/T są jawnymi ścieżkami historycznych ZIP; trzy warianty datasets to baseline/new_line/strengthening. Wszystkie względne ścieżki odnoszą się do katalogu protokołu, nie do katalogu terminala.

Audits musi jawnie potwierdzać points, walking, overlap i historical. To deklaracje przeprowadzonych audytów, a nie zastępstwo fizycznego sprawdzenia grafu i dat. Nie należy ustawiać ich na true dla brakujących danych. Pełny tryb wymaga dodatkowo s6_run zgodnego z konfiguracją oraz plan_sources dnia/wariantu z oryginalnymi plikami trips i stops Parquet S6. Snapshot planów S6 ma osobny przypięty SHA w konfiguracji; każdy Parquet musi zgadzać się z jego listą plików, dniem i odstępem. Analysis_kind=primary wymaga headway_s=900, a sensitivity jawnie wskazuje inny zapisany odstęp. Dodatkowe warianty wymagają także oryginalnego lineage Parquet. Program porównuje czasy, listy słupków i linie A z tymi planami; wcześniejsze daty usług przecinające okno zapytań uzupełnia się niezmienioną ofertą GTFS. M/T muszą odpowiadać sprawdzonemu importowi swoich ZIP.

Pośredni JSON rozkładu ma trips (trip_id, route_id, service_date i stops), stops (słownik kontraktów Stop), transfer_rules (lista TransferRule) i blocks (dodatkowy block_key -> lista dodatkowych trip_id). Każda obsługa StopTime ma stop_id, arrival_s/departure_s jako sekundy epoki UTC oraz jawne pickup/dropoff. Przykładowy kontrakt realizuje fixture w tests/journeys/test_inputs.py, wyłącznie na danych syntetycznych. Przygotowanie właściwych planów A i ich flag, połączeń M/T oraz grafu jest osobnym etapem; nie tworzymy pełnych danych, przemianowując syntetyczny przykład.

JSON grafu ma nodes (unikalne identyfikatory) i links (from_node, to_node, distance_m). Krawędź jest skierowana; przejście w dwie strony wymaga obu krawędzi. Identyczny tekst nazwy, bliskie współrzędne lub parent_station nie tworzą dojścia. Parent_station służy wyłącznie do dziedziczenia reguł przesiadek. Wszystkie słupki muszą mieć reprezentację w grafie, a rzeczywista dostępność dojść wymaga audytu. Graf z jawnym routing_ready=false jest odrzucany w trybie full.

Polityka allow_driver_request=True jawnie dopuszcza obsługę typu 3 po zgłoszeniu kierowcy, bez modelowanego dodatkowego czasu. Bez tej polityki importer odmawia jej przyjęcia; obsługa telefoniczna typu 2 i nieprzekształcone frequencies nie są obsługiwane. Wybór polityki należy do zamrożenia. Pojedynczy plik GTFS można sprawdzić przez krakbus.journeys.gtfs.load_feed; dla wielu zapytań należy wielokrotnie używać JourneyRouter zamiast tworzyć indeks od nowa.

## Pliki wynikowe

Run tworzy Parquet dla każdej daty i wariantu oraz run.json z tożsamością wejść, źródłowym manifestem, protokołem, budżetem i SHA partycji. Query_id jest wspólny między wariantami. Total_s pozostaje pusty przy no_connection; nie ma zastępczego zera ani 120 minut. Legs_json zapisuje dojścia, oczekiwania i przejazdy wraz z kursami i słupkami. Wsiadanie i wysiadanie są ograniczone flagami oraz regułami transfers.txt.

Report tworzy summary.csv, report.md, input-manifest.json, report-sources.json oraz wykresy całkowitego czasu i składników. Wartości każdego wykresu pozostają w osobnym CSV. Składniki porównuje się na tym samym zbiorze zapytań osiągalnych we wszystkich trzech ofertach, bez zer dla brakujących połączeń. Delta to wariant minus baseline; wartość ujemna oznacza skrócenie czasu. Relacje główna i kontrolne są oddzielone; nie ma prognozy popytu ani Monte Carlo CI z deterministycznej siatki godzin.

Odtwarzalny syntetyczny smoke jest oznaczony mode=smoke. Nie jest wynikiem dla Krakowa, nawet gdy ma te same daty i nazwy wariantów. Raport zachowuje to oznaczenie w tekście i wykresach. Rzeczywisty pełny wynik wymaga mode=full i kompletu zaakceptowanych źródeł oraz dojść.

## Doprecyzowanie wariantów S6

Frequent/139/124 w eksperymencie S6 są wariantami parametrów losowych opóźnień DES, a nie różnymi rozkładami. Plan S6 powstaje wcześniej, z tych samych median planowych dawców. Dlatego porównanie czysto planowe nie mnoży identycznego rozkładu przez trzy etykiety modelu i nie prezentuje tego jako dodatkowej wrażliwości czasu podróży. Analiza planowa rozróżnia rzeczywiste oferty co 10/15/20 min; analiza parametrów opóźnień wymaga osobnego rozszerzenia losowego, jak zapisano w projekcie.

## Kontrole pochodzenia i obsługi pasażerów

Sam zgodny run.json nie wystarcza do przyjęcia dowolnego planu. Freeze sprawdza przypięty snapshot i SHA każdego użytego Parquet. Oryginalne kursy A zachowują flagi pickup/dropoff ze wskazanego historycznego ZIP; dodatkowe kursy wzmocnienia dziedziczą je po dawcy wskazanym w lineage. Nowa hipotetyczna linia wymaga jawnego new_line_flag_policy=regular_intermediate: pierwszy słupek tylko do wsiadania, ostatni tylko do wysiadania, pośrednie w obu rolach. Nie zmienia to ograniczeń istniejących kursów. Reguły transfers baseline muszą odpowiadać sumie reguł A/M/T. Nieznane service_id, błędne daty, flagi dni tygodnia i wyjątki kalendarza powodują błąd zamiast cichego pominięcia kursów.

## Przygotowanie ofert z rzeczywistych planów S6

Przed freeze można odtworzyć adaptację zapisanych planów i wskazanych archiwów:

```bash
uv run python tools/journeys/prepare_offers.py --spec configs/journeys/arena_sources.yaml --output data/processed/scenarios/s83-prepared-offers-nowa-wersja
```

Polecenie sprawdza przypięty snapshot i wejściowe SHA, zachowuje oryginalne kursy i reguły, uzupełnia flagi z właściwych źródeł, dodaje wspólne M/T i zapisuje trzy warianty dnia wraz z budżetem. Nie zatwierdza grafu i nie jest pełnym freeze. [Audyt normalizacji, wyniki liczników i ograniczenia](../audits/ARENA_PODROZE_NORMALIZACJA_OFERT.md).

Pełny protokół musi przenieść także additional_stop_sources z manifestu przygotowania. Każdy wpis wskazuje path, sha256, namespace=A, stop_ids (identyfikatory bez prefiksu) i purpose=hypothetical_definition. W S6 dotyczy to historycznej definicji 17840 z A12, potrzebnej hipotetycznej linii także na 06/08.10. Wykorzystanie definicji nie oznacza aktywnej obsługi tego słupka w źródłowym rozkładzie wcześniejszego dnia. Freeze odrzuca nieudokumentowane dodatkowe definicje.

## Wykonany przebieg historyczny

Wersja `platforms-v10` znajduje się lokalnie w `data/processed/scenarios/s83-walk-tiles-20261106-v1/`. Pliki `protocol-900.yaml`, `protocol-600.yaml` i `protocol-1200.yaml` odsyłają do przypiętych ofert oraz trzech audytowanych grafów w odpowiedniej wersji. Katalogi `frozen-*` i `run-*` zawierają zamrożenia, wyniki oraz manifesty. Do ponownego przeliczenia należy użyć nowych katalogów wyjściowych albo wznowić zachowany przebieg. Surowe ZIP, grafy, partycje i duże figury są przechowywane poza Gitem.
