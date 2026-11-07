# S83 Travel Times Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking. Wdrożenie natywne oraz plan zaakceptowane przez użytkownika 05.11.2026.

**Goal:** Porównać planowy czas tych samych podróży w baseline A/M/T, z nową linią i ze wzmocnieniem dawców, bez zmiany zamrożonego S6.

**Architecture:** Osobny pakiet journeys zawiera importer, wejściowy graf pieszy, routing z wieloma etykietami oraz uruchomienie i raport porównań. Czas wyszukiwania to sekundy od początku czasu odniesienia UTC, a dni usług i godziny prezentowane są zgodnie z Europe/Warsaw. Oryginalne parsery i DES nie zmieniają zachowania.

**Tech Stack:** Python >=3.14, istniejące pandas/numpy/PyYAML, standardowe zipfile/hashlib/heapq/datetime, pytest i Ruff. Bez nowych zależności.

**Spec:** [Zatwierdzony projekt](../specs/2026-11-05-s83-travel-times-design.md).

## Global Constraints

- Historyczne 06/08/14.10.2026, A/M/T i komplet dat usług przecinających horyzont; brak danych blokuje wynik pełny.
- Trzy relacje, oba kierunki, start co 5 min od 07:00 włącznie do 19:00 wyłącznie, 2592 zapytania na wariant, horyzont 120 min.
- Marsz 1,3 m/s; początek/koniec po 1000 m, przesiadka 600 m, suma 2000 m; do 2 przesiadek, bufory 30/60 s.
- Identyczne punkty, graf i ograniczenia wariantów; pierwsza oferta co 15 min/frequent, tolerancja budżetu 5%.
- Nie commitować data/, nie zmieniać TEMAT.md, nie zmieniać S6-v1; wspólna gałąź feature/75-new-line-audit i roboczy PR #81.
- Publiczne kontrakty mają polskie docstringi Google; konfiguracja progów w configs/config.yaml; bez fizycznego zawijania akapitów Markdown.

## Review Focus

- Późniejsza etykieta z mniejszym marszem/przesiadkami musi przetrwać, jeżeli umożliwia jedyną podróż; test w zadaniu 3.
- Poprzednia data usług z 31:00 oraz zmiana czasu nie mogą znikać lub przesuwać przejazdu; test w zadaniu 1.
- Zakaz przesiadki/pickup/dropoff i różne słupki o tej samej nazwie nie mogą umożliwiać teleportacji; testy w zadaniach 1-3.
- Zepsuty graf lub niepełne źródło nie mogą udawać prawidłowego braku połączenia; test w zadaniu 4.
- Dodanie nowej linii do identycznego baseline nie może pogorszyć najlepszego planowego przyjazdu; niezależny przegląd małej sieci i test w zadaniach 3-4.

## Pliki i kontrakty między zadaniami

- src/krakbus/journeys/models.py: niemutowalne StopTime(stop_id, arrival_s, departure_s, pickup, dropoff), Trip(trip_id, route_id, service_date, stops), Timetable(trips, stops, transfer_rules, sources), WalkLink(from_node, to_node, distance_m), Leg, Journey i Limits. Czasy to skończone liczby sekund, odległości metry; brak połączenia ma osobny status, nie czas zastępczy.
- src/krakbus/journeys/gtfs.py: load_feed(path: Path, namespace: str, start: datetime, end: datetime) -> Timetable. Odczyt jednej jawnie wybranej wersji, bez samodzielnego wybierania nowszego pliku i bez pobierania z sieci.
- src/krakbus/journeys/walking.py: WalkingNetwork(links, nodes), distances(origin: str, limit_m: float) -> dict[str, float]. Skierowany graf jawnych wejść i połączeń, bez automatycznych skrótów przestrzennych.
- src/krakbus/journeys/router.py: earliest_journey(timetable: Timetable, walking: WalkingNetwork, origin: str, destination: str, departure_s: float, limits: Limits) -> Journey. Limitowane etykiety wraz ze stanem przesiadki i historią, bez darmowego pozostania w autobusie po block_id.
- src/krakbus/journeys/inputs.py: freeze_inputs(protocol_path: Path, output: Path) -> dict oraz validate_inputs(path: Path) -> dict. Tożsamość obejmuje dane, daty, protokół, kod i punkty; brakujące źródło daje błąd.
- src/krakbus/journeys/runner.py: run_comparison(inputs: Path, output: Path, resume: bool = False) -> dict. Zamrożone plany A z S6 jako baza; tylko dodatki wariantu, wspólne M/T, bez modelu losowego.
- src/krakbus/journeys/report.py: summarize(results: pd.DataFrame) -> pd.DataFrame i write_report(output: Path) -> None; oddzielne relacje i stany osiągalności.
- src/krakbus/journeys/cli.py i pyproject.toml: komenda compare-journeys, tryby freeze/run/report; progi w configs/config.yaml w sekcji journeys.
- tools/journeys/: odtwarzalne sondy archiwów i audyt przygotowania grafu; surowe źródła poza Gitem.
- tests/journeys/: małe syntetyczne ZIP i grafy; bez wymogu Internetu i pełnych lokalnych danych w testach jednostkowych.

### Task 1: Kontrakt i importer intermodalny

- [x] Napisać tests/journeys/test_gtfs.py: kalendarz + usunięcie/dodanie usługi; 31:00 poprzedniego dnia wpada w horyzont; stop_sequence 2 przed 10; pickup_type=1 i drop_off_type=1 zachowane; tramwaj 900 przyjęty; identyczne stop_id w A i T pozostają różne; niepoprawna chronologia i brakujący klucz odrzucone; czas usług przy zmianie czasu wynika z punktu odniesienia GTFS, nie z naiwnego dodawania dat lokalnych.
- [x] Uruchomić uv run pytest tests/journeys/test_gtfs.py -q; potwierdzić brak implementacji/importu jako przyczynę niepowodzenia.
- [x] Wprowadzić models.py oraz load_feed w gtfs.py. Użyć istniejącego active_services do rozpoznania kalendarza, ale nie zmieniać jego kontraktu. Obliczać punkt odniesienia dnia usług jako lokalne południe minus 12 godzin czasu rzeczywistego; wybierać wszystkie aktywne daty z czasami przecinającymi horyzont. Zachować jawną przestrzeń nazw i service_date. Braki agency_timezone i nieobsługiwane frequencies odrzucać zamiast wymyślać kursy.
- [x] Uruchomić testy importera, testy istniejących kalendarzy oraz Ruff dla zmienionych plików; porównać liczby kursów pobranych T z rozpoznaniem źródeł.
- [x] Zaktualizować dziennik i M5; commit (feat) dodaj import rozkladow do porownania podrozy.

### Task 2: Graf dojść i ograniczenia

- [x] Napisać tests/journeys/test_walking.py: skierowanie, dozwolone połączenie między poziomami tylko przez jawną krawędź, brak skrótu przy bliskich współrzędnych, ujemny/NaN dystans odrzucony, limit 600 m przyjęty a 600,1 m odrzucony.
- [x] Uruchomić testy i potwierdzić niepowodzenie przed implementacją.
- [x] Wprowadzić walking.py z Dijkstrą po jawnych metrach; rozdzielić węzły wejść, słupków i dojść, bez scalenia po nazwie. Wprowadzić Limits i walidację progów. Wprowadzić konfigurację journeys z wartościami projektu.
- [x] Uruchomić testy i sprawdzić sumy dystansów na małym grafie z niezależnie policzonymi ścieżkami.
- [x] Dziennik, M5 i commit (feat) dodaj kontrolowane dojscia do porownania podrozy.

### Task 3: Najwcześniejszy przyjazd z ograniczeniami

- [x] Napisać tests/journeys/test_router.py: przesiadka dokładnie na granicy bufora i spóźniona o 1 s; do 3 przejazdów; pickup/dropoff i transfer_type=3; minimum transfers.txt większe niż 60 s; brak bezpłatnej przesiadki po block_id; dojście bez przejazdu; horyzont 120 min; deterministyczny remis i suma marsz+czekanie+jazda.
- [x] Dodać przypadek, w którym wcześniejszy stan zużywa 1900 m, późniejszy 100 m i tylko późniejszy może skończyć przy limicie 2000 m; późniejsza etykieta ma pozostać. Dodać analogiczny limit liczby przejazdów.
- [x] Potwierdzić niepowodzenie testów, następnie zaimplementować earliest_journey. Stan obejmuje węzeł, czas, wykorzystany marsz, liczbę przejazdów i informacje o poprzednim kursie/słupku niezbędne do reguł transfers. Dominacja tylko przy zgodnym stanie istotnym dla przyszłych przesiadek. Oczekiwanie zawiera bufory; pobyt w pojeździe obejmuje postoje wewnątrz kursu.
- [x] Porównać wyniki małych grafów z niezależnym wyliczeniem dopuszczalnych kombinacji kursów i dojść, w tym z dodatkowym kursem niepogarszającym wyniku.
- [x] Dziennik, M5 i commit (feat) dodaj planowe wyszukiwanie podrozy z przesiadkami.

### Task 4: Zamrożenie źródeł i runner sparowanych wariantów

- [x] Napisać tests/journeys/test_inputs.py i test_runner.py: brak M/T/dnia, niezmapowany słupek i SHA mismatch blokują run; uszkodzony graf nie daje statusu no_connection; zmiana bufora wymaga nowej tożsamości; wznowienie nie zmienia zgodnych plików; identyczne zapytania i oryginalne kursy we wszystkich wariantach.
- [x] Potwierdzić czerwone testy, wprowadzić freeze_inputs/validate_inputs i run_comparison. Kolejność dat usług wynika z importera. Dla A użyć zapisanych planów S6 zamiast przebudowy po późniejszym GTFS, a dla M/T jawnie wybranych wersji. Przecięcie ofert sprawdzić przed zamrożeniem. Bez automatycznego usuwania pozornych duplikatów.
- [x] Zapisać dokładnie 2592 zapytania na wariant główny. Planować podróże bez ograniczenia jazdy do 19:00, ale do deadline start+7200 s. Dodatki nie wymuszają skorzystania z nowej linii.
- [x] Sprawdzić budżet jako sumę długości dodatkowych bloków/3600; przy różnicy >5% oznaczyć nieporównywalność budżetu, nie dopasowywać na podstawie wyniku podróży.
- [x] Uruchomić testy runnera, dziennik/M5, commit (feat) dodaj zamrozenie i sparowane porownanie podrozy.

### Task 5: Raport i CLI

- [x] Napisać tests/journeys/test_report.py: osobne obustronne/jednostronne braki; brak zer zastępczych; delta 0,5 s uznana za remis a 2 s za zmianę; relacja główna oddzielna od kontroli; spójne jednostki minut i sekund.
- [x] Potwierdzić czerwone testy, wprowadzić summarize/write_report oraz CLI freeze/run/report. Raport zawiera pochodzenie wejść, wersję geometrii, budżet, parametry i ograniczenia #82; bez Monte Carlo CI dla deterministycznej siatki.
- [x] Uruchomić testy; wykresy bez numerów issues, zapisać dane figur i sprawdzić ich czytelność.
- [x] Dziennik/M5, commit (feat) dodaj raport czasu podrozy S83.

### Task 6: Komplet historycznych źródeł, punkty i dojścia

Normalizacja ofert: przygotowano dziewięć rzeczywistych JSON z zachowaniem planów, flag, wspólnych M/T i budżetu. Dodatkowa definicja 17840 ma jawne pochodzenie i rolę hipotetyczną. [Wyniki i ograniczenia](../../audits/S83_NORMALIZACJA_OFERT.md). Późniejszy odbiór grafu i wynik pełnego porównania opisano w [raporcie](../../audits/S83_WYNIKI.md).

Postęp 06.11: historyczne OSM dla wszystkich trzech dni, wstępny audyt topologii i mapa obiektów są zapisane w [audycie dojść](../../audits/S83_DOJSCIA_I_PUNKTY.md). To przygotowanie wejść, bez zatwierdzenia pełnego grafu. Po zalogowaniu do Mobility Database pozyskano i zweryfikowano T06 oraz M z 13.10 dla 14.10; sześć kombinacji T/M przeszło wspólny import 07:00-21:00. Normalizacja A, przecięcie A/M i graf pieszy nadal otwarte.

- [x] Uzupełnić T dla 06.10 i M dla wszystkich wymaganych dat usług. Zapisać sondę, URL, datę, SHA i wynik walidacji; brak dostępu pozostawić jawnie otwarty, bez zastępowania dat lub operatora. Ta praca może poprzedzać implementację innych zadań.
- [x] Sprawdzić dokładny punkt kampusu i wejście Areny na źródłowych mapach; zapisać współrzędne przed wynikami. Kontrole wykorzystują Przybyszewskiego 351-01 i Plac 7426. Zweryfikować dojścia do wszystkich potencjalnie używanych słupków i transferów, w tym Dworca 17840/82; nie ograniczyć baseline przez brak pokrycia grafu poza korytarzem.
- [x] Zamrozić źródła i protokół; przeprowadzić mały realny smoke bez deklarowania pełnych wyników przy brakach. Obejrzeć reprezentatywne ścieżki na mapie i ręcznie sprawdzić składniki czasu.
- [x] Dziennik/M5 oraz commit dokumentujący zamrożenie dopiero po rzeczywistym uzyskaniu kompletu; danych nie commitować.

### Task 7: Pełny wynik i odbiór na wspólnym PR

- [x] Uruchomić pełną siatkę główną dopiero po zadaniu 6; sprawdzić ścieżki, monotoniczność względem dodanej oferty, liczbę zapytań i sumy składników. Następnie zaplanowane wrażliwości ofert 10/20 min. Profile frequent/139/124 nie zmieniają wspólnego planu; nie mnożyć identycznych wyników planowych przez etykiety DES.
- [x] Zapisać raport, figury i ograniczenia; nie interpretować siatki jako popytu. Wznowić i potwierdzić niezmienione zgodne partycje.
- [x] Uruchomić uv run pytest, uv run ruff check src tests, uv run ruff format --check src oraz zmienione testy; poprawić rzeczywiste usterki bez formatowania innych testów.
- [ ] Odbiór kodu przez świeżego recenzenta, korekty i wymagane regresje. Aktualizacja dziennika, M5 i opisu roboczego PR #81; nie oznaczać PR gotowym, dopóki pozostaje uzgodnione #84.

## Przegląd własny planu

Pokryto wymagania projektu: źródła/aliasy/daty w 1 i 6; dojścia w 2 i 6; wieloetykietowe połączenia w 3; sparowanie/budżet/manifesty w 4; metryki i ograniczenia w 5; realne zamrożenie, wyniki i wznowienie w 6-7. Kontrakty używają wspólnych Trip, Timetable, WalkingNetwork, Limits i Journey. Dodatkowe informacje w stanie routingu są konieczne przy regułach zależnych od poprzedniego kursu i nie mogą zostać utracone przez zbyt agresywną dominację.
