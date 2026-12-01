# S83 - normalizacja rzeczywistych ofert A/M/T

Stan: 06.11.2026. Przygotowano trzy warianty ofert dla 06/08/14.10.2026 przy odstępie 15 min. Są to dane wejściowe, nie wyniki podróży. Full_comparison_ready=false: rzeczywiste dojścia i punkty nadal nie są zatwierdzone.

## Zgodność autobusów A z planami S6

Sprawdzono osiem lokalnych wersji A i wybrano archiwa zgodne z zapisanymi planami: 06.10 - GTFS_KRK_A_20261006_080916.zip; 08.10 - GTFS_KRK_A_20261008_081112.zip; 14.10 - GTFS_KRK_A_20261012_123022.zip. Ścieżki i SHA są jawnie przypięte w configs/journeys/arena_sources.yaml. Oryginalnych planów S6 nie przebudowano.

- 06.10: 10279 kursów A i 218758 obsług.
- 08.10: 10287 kursów A i 219010 obsług.
- 14.10: 10279 kursów A i 218738 obsług.

Zbiory aktywnych trip_id wskazanych archiwów odpowiadają zbiorom planów dnia, bez brakujących lub nadmiarowych kursów. Dla wszystkich 656506 obsług sprawdzono trip_id/stop_sequence, słupek, przyjazd i odjazd: zero braków i zero różnic. Flagi pickup/dropoff uzupełniono z tych archiwów. Wzmocnienia dziedziczą flagi źródłowego dawcy określonego w przypiętym lineage. M/T pozostają identyczne we wszystkich wariantach; identyfikatory nie są scalane po nazwach.

## Jawna dodatkowa definicja Dworca

Zapisana hipotetyczna linia S6 odwiedza stop_id=17840 (Dworzec Główny Wschód, kod 461-82, 50.068480, 19.949430). W lokalnych archiwach A z 04/06/08.10 nie ma jego definicji; jest obecna od wydania 12.10. W źródłach M z 05/08/13.10 również jej nie znaleziono. Nie wolno na tej podstawie twierdzić, że kursy bazowe obsługiwały słupek 82 w dniach 06/08.10.

Dla zachowania odtwarzalności hipotetycznej linii wykorzystano wyłącznie definicję tego słupka z przypiętego A12 jako additional_stop_sources z purpose=hypothetical_definition. Nie importuje to późniejszej oferty. Definicja jest wspólna dla wszystkich trzech wariantów; oryginalne kursy i ich flagi się nie zmieniają. Na 14.10 odpowiada też definicji w źródłowym A dnia. Nie podmieniono ID na 01/02 i nie rozstrzygnięto ograniczeń operacyjnych z [audytu ulic](ARENA_ULICE_I_KONCOWKI.md). Dostępność przyłączenia do grafu pieszych pozostaje do sprawdzenia.

Freeze odrzuca dodatkowe słupki bez jawnego źródła. Sprawdza SHA pomocniczego ZIP, dokładne definicje stops.txt oraz zgodność wspólnego słownika słupków ze źródłami podstawowymi i dodatkowymi. Sama definicja słupka nie dowodzi aktywności kursów w dacie porównania.

## Przygotowane oferty i kontrola przecięcia

- 2026-10-06: baseline 15549 kursów; nowa linia 15645 (+96, 7 bloków); wzmocnienie 15618 (+69, 9 bloków). Zajęte pojazdogodziny dodatków: nowa linia 82.391667, wzmocnienie 82.858333; zgodność budżetu w tolerancji 5%: tak. Wspólne numery linii A/M: 0; dokładne kandydaty kopii sekwencji: 0.
- 2026-10-08: baseline 15557 kursów; nowa linia 15653 (+96, 7 bloków); wzmocnienie 15626 (+69, 9 bloków). Zajęte pojazdogodziny dodatków: nowa linia 82.391667, wzmocnienie 82.858333; zgodność budżetu w tolerancji 5%: tak. Wspólne numery linii A/M: 0; dokładne kandydaty kopii sekwencji: 0.
- 2026-10-14: baseline 15549 kursów; nowa linia 15645 (+96, 7 bloków); wzmocnienie 15618 (+69, 9 bloków). Zajęte pojazdogodziny dodatków: nowa linia 82.391667, wzmocnienie 82.858333; zgodność budżetu w tolerancji 5%: tak. Wspólne numery linii A/M: 0; dokładne kandydaty kopii sekwencji: 0.

Dokładny kandydat kopii oznacza taką samą pełną sekwencję źródłowych ID słupków bez prefiksu, współrzędnych, czasów i flag A/M. To pomoc audytowa, bez automatycznego usuwania kursów. Wspólna nazwa przystanku lub bliskość punktów nie jest kryterium kopii. Brak wspólnych numerów oraz dokładnych kopii pozwala zachować oba zestawy w bieżącym odniesieniu; nie jest ogólnym algorytmem rozpoznawania dowolnych podobnych ofert.

Liczby baseline obejmują cały zapisany plan A dnia oraz M/T przecinające 07:00-21:00 Europe/Warsaw. Sąsiednie daty usług A są zachowywane, jeżeli przecinają ten horyzont. Kursy nie są obcinane w połowie do okna zapytań. Nie należy porównywać tych liczników z liczbą wszystkich aktywnych kursów doby M/T.

## Odtwarzanie i ograniczenia

```bash
uv run python tools/journeys/prepare_offers.py --spec configs/journeys/arena_sources.yaml --output data/processed/scenarios/s83-prepared-offers-nowa-wersja
uv run python tools/journeys/prepare_offers.py --spec configs/journeys/arena_sources.yaml --headway-s 600 --output data/processed/scenarios/s83-prepared-offers-600-nowa-wersja
```

Każdy katalog wyjściowy musi być nowy. Narzędzie sprawdza SHA run.json, snapshotu planów S6, wszystkich Parquet (w tym lineage) i archiwów. Powstaje dziewięć JSON rozkładów oraz manifest.json z pochodzeniem, SHA, licznikami, budżetami i kandydatami przecięcia. Zapisane pliki są odczytywane kontraktem konsumenta i porównywane z obiektami przed zapisem. Wszystkie oryginalne realizacje muszą pozostać identyczne między wariantami. Domyślny odstęp wynosi 900 s; zero jest odrzucane. Polecenie 600 s pokazuje obsługiwany sposób przygotowania wrażliwości, nie potwierdza jeszcze jej wykonania.

Rzeczywisty ukończony zestaw znajduje się poza Gitem w data/processed/scenarios/s83-prepared-offers-20261106-v2. Wcześniejsza próba v1 zatrzymała się na brakującej definicji 17840 i nie ma manifestu ukończenia. Nie jest kompletem wejść. Sondy porównania A są zapisane w s83-normalization-recon-20261106-v1.

Przed pełnym porównaniem trzeba zamrozić zweryfikowany graf i punkty, uwzględnić wszystkie additional_stop_sources oraz source/plan paths przygotowania w protokole i przeprowadzić kontrolę reprezentatywnych podróży. Nie ustawiono audits.walking=true i nie wykonano pełnej siatki wyników. [Stan dojść](ARENA_PODROZE_DOJSCIA_I_PUNKTY.md).

Kontrola ukończonego manifestu potwierdziła wszystkie 59 SHA plików. SHA-256 manifestu przygotowania: 238dff457e4f29ccb76e3aeb3ff1a47011e379c6cffc4941ef486ce1a188a252.
