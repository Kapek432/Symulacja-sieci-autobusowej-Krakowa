# M3 — projekt kalibracji i pierwszy etap implementacji

Data: 18.10.2026. Status: zaakceptowany do realizacji; etap A wdrożony 18.10.2026. Split zamrożony, przygotowane wejścia i S; etap B ma lokalny pilot Optuny 179 z baseline i wznowieniem. Wspólna kalibracja korytarza i pozostałe etapy M3 pozostają otwarte.

Podstawa: [M3](../../milestones/M3_kalibracja.md), decyzje 2–9 z [planu](../../PLAN_REALIZACJI.md). Celem M3 jest powtarzalna kalibracja 179, wspólnych zakłóceń na korytarzu oraz API pod kolejne linie, z oddzielną walidacją. Unity jest osobnym torem Bartka.

## Stan wejścia

- M2 jest zakończone. `sim.run.simulate()` uruchamia przebieg bez zapisu, `sim.fast` obsługuje gamma=0, a SimPy jest referencją i silnikiem dla gamma>0.
- Parametry w `configs/sim.yaml` są robocze. Nie istnieją jeszcze `src/krakbus/calib/` ani `configs/days_split.yaml`.
- Lokalny rejestr zawiera osiem pełnych dni roboczych, dwa pełne weekendowe, dzień z luką oraz dzień provisional. Stan danych opisuje manifest `dd5a166abd0e2966`; ta wartość jest wynikiem inspekcji, nie zatwierdzoną migawką kalibracji.
- `days_split_proposal.yaml` obejmuje także weekend. Do M3 obowiązuje filtr pełnych dni roboczych, więc nie kopiujemy propozycji bez sprawdzenia.
- Obserwacje mają flagi `arr_good`/`dep_good` i wielokrotne epizody postoju. Symulacja ma jeden wiersz na przystanek kursu, inne `vehicle_id` (klucz bloku) i nie ma flag jakości obserwacji. Łańcuchy obserwowane są osobnym artefaktem.

## Sposób realizacji

Realizujemy M3 etapami, zachowując pełny zakres kamienia. Pierwszy przeglądalny wynik to **A: przygotowanie danych i wektor statystyk S**. Dopiero po jego testach uruchamiamy optymalizację. Nie nazywamy samego dopasowania 179 ukończeniem M3.

Rekomendowany silnik optymalizacji: Optuna ze stanem badania zapisywanym lokalnie i możliwością wznowienia. ABC-SMC odrzucamy na start ze względu na koszt i konieczność dodatkowych decyzji o aproksymacji posterioru. Wynik Optuny jest dopasowaniem, a rozrzut trialów nie jest przedziałem ufności parametrów.

Kolejność:

1. **A — split, migawka i wspólne statystyki.** Komenda przygotowania danych, testy syntetyczne i sprawdzenie pokrycia na 179 oraz korytarzu.
2. **B — objective i fit pilota.** Skale/wagi z calib, ustalone seedy replikacji, `calibrate-route --route 179`, punkt odniesienia z obecnego configu i ten sam job na 169.
3. **B2 — korytarz i warstwy parametrów.** Wspólne u dla 179/169/174/173/144/124, następnie global/group/route i `calibrate-batch`.
4. **E — interakcje i gamma.** Analiza postoju względem odstępu, warianty route/stop i blokowanie w SimPy, gamma=0 vs gamma>0. Nie dodajemy interakcji do fast w sposób niejawny.
5. **C/F — wrażliwość i zamrożenie prognoz.** Morris, Sobol na uzasadnionym podzbiorze parametrów, prognozy leave-line-out zanim rozpocznie się dopasowanie linii walidacyjnych. Etapy D (cache i wydajność API) są częścią B/B2.

## A1. Split i migawka

Na obecnych danych istniejąca funkcja `propose_split` zastosowana wyłącznie do pełnych dni roboczych daje:

- calib: **05, 07, 09, 12, 13.10.2026**;
- valid: **06, 08, 14.10.2026**;
- weekend 10–11.10 poza zakresem tego fitu; 04.10 gap i 15.10 provisional nie wchodzą do fitu.

To propozycja wykorzystująca tylko daty, statusy i pokolenia rozkładu. Nie zmieniamy podziału na podstawie jakości dopasowania. Pokolenie 20261010 ma obecnie tylko jeden pełny dzień roboczy (12.10), więc nie da się zapewnić osobnego dnia valid w każdej warstwie; ograniczenie zapisujemy w raporcie. Dane były już eksplorowane w M1, więc obecnego hold-outu nie opisujemy jako nigdy wcześniej nieoglądanego.

`prepare-calibration` ma najpierw wyświetlić propozycję i pokrycie. Jawny tryb zamrożenia tworzy `configs/days_split.yaml` dopiero przy rozpoczęciu przygotowania pierwszego fitu. Plik zachowuje kompatybilne klucze `calib`, `valid`, `excluded` oraz dodaje wersję schematu, czas UTC, hash manifestu przy zamrożeniu i per-day odciski wejść. Dnia provisional nie wpisujemy na stałe do excluded.

Kwalifikacja M3 wymaga jednocześnie roli i statusu complete oraz dnia roboczego bez wykluczenia specjalnego. W ramach istniejącej wersji splitu nowy pełny dzień spoza zamrożonego calib może wejść tylko do valid; rozszerzenie calib wymaga nowej wersji opisanej poniżej. Pełne weekendy nadal są odfiltrowane z tej kalibracji.

Migawka lokalnego eksperymentu w `data/processed/calib/<experiment_id>/` zawiera listę dni, hash configu splitu, fingerprinty manifestu oraz SHA-256 plików events/chains użytych dni. Każdy późniejszy artefakt wskazuje tę migawkę. Próba użycia zmienionych źródeł dnia calib pod identyfikatorem starej migawki powoduje błąd i wymaga nowej migawki; sam stary eksperyment nadal korzysta ze swoich utrwalonych danych. Dodanie nowego dnia valid nie unieważnia samo w sobie danych calib. Nie wystarczy porównywać całego bieżącego hasha manifestu z hashem zamrożenia.

### Aktualizacja po dopływie nowych dni

Zamrożenie dotyczy konkretnej wersji eksperymentu, nie całego projektu na zawsze. Przygotowanie ma obsługiwać dwa niezależne scenariusze:

1. **Odświeżenie walidacji bez ponownego fitu.** Po `build-events` komenda przygotowania wykrywa nowe pełne dni robocze i dni, które przeszły z provisional do complete. Domyślnie są kandydatami valid; istniejąca lista calib i jej przygotowane dane pozostają bez zmian. Raport pokazuje dodane, nadal niepełne i wykluczone dni oraz nowe pokolenia GTFS. Uruchomienie walidacji tworzy nowy wynik z jawną listą faktycznie użytych dni, zamiast nadpisania starego raportu.
2. **Rozszerzenie kalibracji.** Osobny jawny tryb tworzy nową wersję splitu z identyfikatorem rodzica i nowy experiment_id. Użytkownik wskazuje dodatkowe dni, a komenda weryfikuje status, dzień roboczy, wykluczenia i pokolenie GTFS. Przed zapisem pokazuje różnicę calib/valid oraz pokrycie warstw; zwykłe ponowienie nie zmienia przypisań. Oryginalne dni hold-out pozostają valid. Dni, które wykorzystano już do oceny modelu, nie są automatycznie przenoszone do calib; taki nowy projekt badania wymaga odrębnego hold-outu i jawnej informacji o utracie niezależności wcześniejszej walidacji.

Wersje splitu zapisujemy jako niezmienne pliki `configs/calib/splits/<split_id>.yaml`. `configs/days_split.yaml` pozostaje pełną, kompatybilną kopią aktualnie wybranej wersji dla istniejącego pipeline'u; przełączenie aktywnej wersji jest jawne. Eksperyment zawsze wskazuje konkretny split_id i własny snapshot, a nie tylko ten aktywny plik. Poprzednia wersja może być odtworzona po identyfikatorze.

Snapshot zawiera także utrwalone dane przygotowane do objective (zdarzenia, pary porównania, kontekst rozkładu i warunki brzegowe), a nie wyłącznie ścieżki do aktualnych `events/`. Dzięki temu późniejsze przeliczenie pipeline'u nie podmienia wejść starego eksperymentu. Wznowienie sprawdza sumy kontrolne snapshotu i korzysta z niego; przygotowanie na zmienionych źródłach tworzy nowy snapshot. Kopie i wyniki pozostają w ignorowanym `data/processed/calib/`.

Nowa kalibracja przelicza wsparcie, S, skale i wagi dla własnego zbioru calib. Nie przejmuje po cichu skal ani trialów starej wersji. Ewentualny warm start używa poprzednich parametrów jako jawnego punktu startowego, ocenianego ponownie na nowych danych. Nie wymaga to zmiany kodu ani ręcznego przenoszenia dat między wieloma plikami. Docelowa instrukcja ma zawierać obie procedury oraz wariant dry-run aktualizacji.

Zamrożonego splitu nie nadpisujemy zwykłym ponowieniem komendy. Brak wymaganych plików lub brak dni calib/valid jest błędem, a nie powodem cichego skracania listy. Statystyki przygotowania etapu A liczymy tylko na calib; valid służy na tym etapie do kontroli dat i dostępności.

## A2. Wspólna reprezentacja obs i sim

Powstaje pakiet `src/krakbus/calib/`, z konfiguracją progów i wag w sekcji `calibration` pliku `configs/config.yaml`. Wykorzystujemy istniejące loadery, manifest i sieć dnia; nie powielamy parsera GTFS.

- Kontekst dnia dostarcza rozkład, kierunek, kolejne przystanki, czasy i planowe relacje bloków.
- Klucz dopasowania obs/sim to dzień, kurs i pozycja przystanku, nie `vehicle_id`.
- Obserwacje wybieramy osobno dla przyjazdu i odjazdu przy użyciu `arr_good`/`dep_good`. Przy powtarzających się epizodach bierzemy pierwszy poprawny przyjazd i ostatni poprawny odjazd, zgodnie z istniejącą definicją łańcuchów. Kursy przypisane do wielu pojazdów raportujemy jako niejednoznaczne i pomijamy w parowanych statystykach.
- Symulację oceniamy na zamrożonym wsparciu porównania z obserwacji calib. Nie filtrujemy za każdym razem symulowanych opóźnień tak, aby trudne dla modelu wiersze znikały z objective.
- Przyrosty łączymy wyłącznie pomiędzy sąsiednimi pozycjami w rozkładzie, nie pomiędzy dowolnymi dwoma kolejnymi dostępnymi raportami.
- Łańcuchy obserwowane i planowe muszą być rozróżnione. Do bezpośredniego porównania resetu używamy par z potwierdzonym `follows_block`, z poprawnymi końcami i tym samym obserwowanym pojazdem. Odrzucone pary, w tym zmiany pojazdu i niezgodności bloków, trafiają do raportu pokrycia.

Statystyki mają stabilne identyfikatory, liczbę par i jednostkę. `NaN` wskutek pustego wsparcia lub zerowej wariancji nie staje się zerem. Zestaw aktywnych cech ustalamy na podstawie calib przed optymalizacją; kandydat nie może poprawić wyniku przez utratę cech.

## A3. Wektor S i oddzielenie walidacji

Funkcja wspólna dla obu źródeł przyjmuje zdarzenia, kontekst rozkładu i łańcuchów oraz opcjonalny filtr linii. Zwraca wartości i pokrycie, bez zależności od Optuny.

Rodziny statystyk:

1. **Przyrost opóźnienia odcinka:** arrival_delay na następnym przystanku minus departure_delay na poprzednim. Kwantyle 0,1/0,5/0,9/0,95, według linii i planowej pory dnia. Pory z istniejącego configu symulacji; czas GTFS po północy obsługiwany konsekwentnie, bez zmiany daty obsługi.
2. **Pętla:** różnica opóźnienia końca kursu i odjazdu następnego w przedziałach planowego zapasu oraz udział odjazdów mieszczących się w ustalonej tolerancji punktualności. Granice przedziałów, tolerancja i minimalne liczebności jawne w configu; nie dobieramy ich na valid.
3. **Łańcuch:** korelacja opóźnienia końca kursu z opóźnieniem początku następnego na porównywalnych parach. Par, których wartość obserwowana jest bezpośrednio użyta jako warunek brzegowy, nie zaliczamy jako niezależnego potwierdzenia modelu.
4. **Wspólne u:** na korytarzu, residualne przyrosty po odjęciu mediany linia × skierowany odcinek × pora w ocenianym zbiorze. Agregacja linia × odcinek × okno zgodne z u; pary wyłącznie różnych linii na tym samym odcinku. Korelacja liczona osobno dla dnia, potem średnia po dniach z dostatecznym wsparciem. Nie estymujemy u z jednej linii 179.

Obs i sim przechodzą tę samą funkcję liczenia S. Do objective nie wchodzą slope ani pełny dobowy wzór sigma_e, dobowy wzór korelacji między liniami i korelacje na liniach spoza korytarza — pozostają dla M4. Etap A ma jawnie raportować liczbę dni i par każdej cechy; przy pięciu dniach calib nie udajemy dużej próby niezależnych dni.

W etapie B skale s_k szacujemy wyłącznie z calib (resampling całych dni, z dolną granicą skali w configu). Wagi sumują się w obrębie rodzin, aby rodzina z większą liczbą cech nie dominowała samą licznością. Objective ma ustalone klucze i postać sumy ważonych bezwzględnych różnic standaryzowanych. Brak wymaganej cechy po stronie sim daje jawnie niepoprawną ocenę, nie mniejszą sumę po pozostałych cechach.

## Dalszy fit i niezależność wyników

Na 179 najpierw stroimy parametry lokalne: dryf, eta i pętlę, z u/efektem dnia jawnie ustalonym jako roboczy kontekst. Nie publikujemy tego jako identyfikacji globalnego u. Parametry u i efekt dnia dopasowujemy na wielu dniach korytarza, a potem zapisujemy warstwę globalną. Zakresy parametrów i budżet trialów zapisujemy przed uruchomieniem każdego badania.

Objective korzysta z ustalonego zestawu seedów; porównanie wariantów używa tych samych replikacji. Sieć i wsparcie dnia są ładowane raz na job, bez powtarzania pełnego GTFS w każdym trialu. Artefakty zawierają config, daty, migawkę, seedy, kod i identyfikator badania. Rozszerzenie budżetu nie nadpisuje po cichu wcześniejszych wyników.

Leave-line-out: 194, 494, 139, 138, 123 i porównawczo 704 nie uczestniczą w estymacji grup/global ani doborze parametrów na podstawie ich wyników. Ich prognozy muszą zostać zamrożone przed batchami fitującymi te linie. Niepewność dopasowania i wrażliwość wymagają osobnej oceny; dobre S na calib nie zastępuje M4.

## Testy i kryteria pierwszego etapu A

- Zamrożenie jest powtarzalne i chroni przed zmianą ról; nowe dni nie trafiają do calib.
- Aktualizacja valid oraz przejście provisional → complete nie zmieniają starego calib. Rozszerzenie fitu tworzy potomną wersję splitu i nowy eksperyment; pierwotny hold-out pozostaje niezależny.
- Stary eksperyment działa na własnym snapshotcie także po zmianie aktywnego splitu i przeliczeniu źródłowych plików. Ponowienie aktualizacji nie tworzy duplikatów dat; dry-run niczego nie zapisuje.
- Weekend, special, gap, provisional, brak pliku i zmiana SHA dnia są obsłużone jawnie. Dodanie dnia valid nie blokuje starego calib.
- Dla syntetyki znane są dokładne przyrosty, reset i pary łańcucha; brak środkowego przystanku nie tworzy fałszywego odcinka.
- Znane dodatnie/zerowe wspólne zaburzenie korytarza oraz zerowa wariancja sprawdzają statystykę u i jej brak na pojedynczej linii.
- Ta sama tabela po obu stronach daje identyczny S; zmiana kolejności wierszy nie zmienia wyniku. Wsparcie nie zależy od wartości kandydata.
- Job działa na 179 i co najmniej na 169 bez zmiany kodu. Na rzeczywistych danych raportuje pokrycie i ograniczenia zamiast tylko liczby końcowej.
- Testy projektu i lint przechodzą. Dokumentacja zawiera komendy odtworzenia, wpis dziennika i aktualne checklisty. Dane pozostają poza Git.

## Poza pierwszym etapem A

Optymalizacja, fitted global/group/route, analiza interakcji, SALib i prognozy leave-line-out są kolejnymi etapami tego samego M3. Modele 3D, serwer MCP, import miasta i poprawki wizualizacji nie należą do M3.
