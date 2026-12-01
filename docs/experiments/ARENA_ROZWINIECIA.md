# S6 - rozwinięcia nowej linii

Stan: 05.11.2026. Użytkownik dodał wszystkie trzy rozwinięcia: kontrolę wykonalności ulicznej, porównanie podróży i pokaz w Unity. W porównaniu pasażerskim wybrał czas podróży bez modelu liczby pasażerów i zapełnienia. To uzgodniony zakres i backlog; szczegółowy projekt implementacji oraz protokół porównania powstaną przed kodem i wynikami nowych analiz.

Bazowy S6 ma osobny [raport](../results/ARENA_NOWA_LINIA.md), [protokół](ARENA_PROTOKOL.md) i [PR #81](https://github.com/Kapek432/Symulacja-sieci-autobusowej-Krakowa/pull/81). Poniższe zadania rozszerzają projekt; nie zmieniają kryteriów odbioru bazowego eksperymentu ani jego zamrożonych wyników. Zachowujemy trasę Przybyszewskiego - Miasteczko Studenckie AGH - TAURON Arena Kraków (pętla przy al. Pokoju), dopóki audyt nie wykaże potrzeby korekty.

## 1. Audyt ulic i terminali

Zadanie: [#82](https://github.com/Kapek432/Symulacja-sieci-autobusowej-Krakowa/issues/82).

- [x] Odtworzyć przebieg po ulicach w obu kierunkach, w tym połączenie fragmentów 139/124 na Placu Inwalidów.
- [x] Przeprowadzić kontrolę dostępnych źródeł kierunkowości, dostępu i skrętów, z jawnym konfliktem słupków Dworca i zakresem niepewności.
- [x] Zestawić źródłowe dojazdy, manewry, identyfikację stanowisk i planowe zapotrzebowanie na postój na obu końcach; fizyczna pojemność pozostaje niepotwierdzona.
- [x] Zapisać mapę, geometrię i tabelę dowodów z datami źródeł oraz stanami potwierdzone / konflikt / brak potwierdzenia.

Wyjściem jest audyt z jawnymi lukami, a nie formalna zgoda na uruchomienie linii. Historyczna obecność odcinka w GTFS lub brak tagu zakazu w OSM nie zastępują kontroli konkretnego manewru. Korekta przebiegu tworzy nową wersję wariantu, bez nadpisania S6-v1.

## 2. Porównanie czasu podróży

Zadanie: [#83](https://github.com/Kapek432/Symulacja-sieci-autobusowej-Krakowa/issues/83).

- [ ] Ustalić przed wynikami wspólne punkty początku i celu, oba kierunki i chwile rozpoczęcia podróży; to kontrolowane przypadki, nie empiryczny popyt.
- [ ] Pozyskać i zamrozić spójne czasowo rozkłady autobusów i tramwajów oraz dane dojść.
- [ ] Porównać obecną ofertę, ofertę z nową linią oraz wzmocnienie 139/124 dla tych samych podróży i kosztu nowej oferty.
- [ ] Uwzględnić dojście do przystanku, oczekiwanie, przejazdy, dojścia i oczekiwanie przy przesiadkach oraz dojście końcowe.
- [ ] Zdefiniować regułę wyboru połączenia i ograniczenia przesiadek/dojść, raportując również brak połączenia.
- [ ] Zapisać całkowity czas podróży i jego składniki, liczbę przesiadek oraz udział kontrolowanych przypadków szybszych i wolniejszych.

Sprawdzone lokalne archiwum używane przez S6, GTFS_KRK_A_20261012_123022.zip, zawiera w routes.txt 162 linie route_type=3. Nie zapewnia ono tramwajowej oferty odniesienia. Pierwszy krok to audyt dostępności rozkładów zgodnych z badanymi dniami; późniejszego rozkładu nie łączymy z historycznym S6 jako tej samej sieci. Ewentualny nowy okres wymaga nowej wersji wszystkich wariantów.

Podstawą będzie porównanie planowe; wariant losowy wymaga osobnego uzasadnienia parametrów tramwajów. Brak modelu tramwajowego nie oznacza pewnej punktualności. Czasy przesiadek wynikają z konkretnych połączeń i dojść, zamiast sumowania wskaźników W. Nie prognozujemy liczby pasażerów, zapełnienia, przychodów ani opłacalności.

## 3. Pokaz nowej linii w Unity

Zadanie: [#84](https://github.com/Kapek432/Symulacja-sieci-autobusowej-Krakowa/issues/84). Powiązania: istniejące zadania [#36](https://github.com/Kapek432/Symulacja-sieci-autobusowej-Krakowa/issues/36) i [#41](https://github.com/Kapek432/Symulacja-sieci-autobusowej-Krakowa/issues/41).

- [x] Odtworzyć i wyeksportować trajektorie wybranej replikacji S6 z potwierdzonymi źródłami, modelem, dniem, seed i SHA.
- [x] Dodać wariant do istniejącego przełączania scenariuszy; zachować dotychczasowe sceny i kontrakt danych.
- [x] Pokazać oba kierunki, przystanki, postoje i tabor na geometrii wynikającej z audytu, z jawnymi oznaczeniami odcinków niepotwierdzonych.
- [x] Sprawdzić pokrycie całego nowego korytarza terenem, ortofotomapą i warstwami miasta oraz zgodność współrzędnych i wysokości.
- [x] Stale oznaczać linię jako hipotetyczną; udostępnić sterowanie czasem, pauzę, wybór pojazdu i oznaczenia opóźnień.
- [x] Sprawdzić zmianę i ponowne wczytanie scenariusza, eksport Pythona, testy Unity i wygląd w poprawnie wskazanym projekcie edytora; zapisać instrukcję i zrzuty.

[Instrukcja i weryfikacja sceny](../unity/UNITY_ARENA.md).

S6-v1 zapisuje statystyki realizacji, więc eksport wymaga odtworzenia zdarzeń i sprawdzenia ich zgodności, a nie wczytania nieistniejącego pełnego pliku pozycji. Loader Unity już ma metadane model_variant, scenario_pair_id i scenario_name; rozwinięcie powinno wykorzystać istniejącą obsługę scenariuszy. Python pozostaje silnikiem, Unity odtwarza eksport.

## Kolejność i odbiór

1. Audyt ulic i terminali #82 oraz rozpoznanie źródeł danych #83. Rozpoznanie danych nie wymaga czekania na cały audyt ulic.
2. Zamknięcie szczegółowego projektu i protokołu porównania podróży, następnie implementacja i wyniki #83 na uzgodnionej geometrii.
3. Eksport i pokaz #84 na tej samej wersji trasy. Pokaz ruchu może powstać przed wynikami podróży; po ich uzyskaniu materiał pokazu odsyła do raportu #83.

Każde zadanie ma osobne kryteria odbioru i będzie rozliczane osobno. Wszystkie trzy issues są przypisane do Kapek432, bez terminów wykonania. Surowe dane i duże artefakty pozostają poza Gitem; nowe źródła lub korekta przebiegu otrzymują własną wersję. Ukończenie obecnego planowania nie oznacza wykonania tych trzech rozwinięć.

## Wynik pierwszego audytu #82

[Raport ulic i terminali](../audits/ARENA_ULICE_I_KONCOWKI.md) zawiera geometrię obu kierunków, mapy, konflikt kształtu na rondzie Pilotów/Ułanów i osobnego kandydata poprawy. Przy Arenie plan co 15 min zwiększa szczyt obecności na przerwach z 2 do 3 pojazdów, przy niepotwierdzonej pojemności postoju. Zachowano S6-v1; źródłowe eksporty nie są zatwierdzeniem operacyjnym. Dla #83/#84 trzeba jawnie wybrać wersję geometrii i zachować ograniczenia opisane w raporcie.

Audyt #82: uzupełniono wszystkie 20 relacji via-way dla geometrii 14.10, zachowano screen użytkownika ze słupkiem 01 i porównano postoje ofert co 10/15/20 min. Dostępny eksport s6-street-v2-audit zawiera poprawkę ronda; nie zmienia S6-v1. Wyniki porównania danych są gotowe do przeglądu, a kwestie operacyjne pozostają jawnie niepotwierdzone zgodnie z raportem.

## Wspólna gałąź i PR

Decyzja użytkownika z 05.11.2026: bazowy S6 oraz dalsze prace #82/#83/#84 zbieramy na gałęzi feature/75-new-line-audit w istniejącym PR #81. Nie tworzymy osobnego PR dla audytu #82. PR pozostaje roboczy w trakcie prac; końcowy opis, walidację i gotowość do scalenia aktualizujemy po zakończeniu uzgodnionego zakresu. Zamrożone wyniki S6-v1 nadal zachowują odrębną tożsamość od późniejszych wariantów.

## Rozpoznanie źródeł #83

Użytkownik wybrał zachowanie 06/08/14.10 i uzupełnianie archiwów. [Rozpoznanie źródeł](../audits/ARENA_PODROZE_ZRODLA_ROZKLADOW.md): pobrano i sprawdzono dwa historyczne zestawy T dla 08 i 14.10, po 25 linii i 3710 aktywnych kursów w odpowiednich dniach. Brakuje potwierdzonego T dla 06.10 i historycznego M; porównanie całej oferty jeszcze nie może być uruchomione. Bez mieszania z listopadowymi danymi i bez zmiany S6-v1.
