# M5 — Scenariusze „co by było, gdyby”

**Najpóźniej:** 12.12.2026  
**Tor:** M  
**Wymaga:** M4 (korytarz + postęp city); parametry per linia z rejestru N w miarę dostępności

## Cel

Odpowiedzi na pytania badawcze z `TEMAT.md` przez kontrolowane eksperymenty: 3 scenariusze oparte na danych + 2 warunkowe, z replikacjami i CI. **S2/S3 także w wariancie sieciowym** (`scope=city` lub duży subset), nie tylko korytarz.

## Stan realizacji (05.11.2026)

Ukończono #27 (runner i CRN), #28 (metryki i sparowane CI Monte Carlo) oraz #29 (S1: zapas ×0,5/×1/×1,5, sześć linii, trzy dni, N=30). Wyniki i ograniczenia: [WYNIKI_M5.md](../results/WYNIKI_M5.md); użycie i aktualizacja: [SCENARIUSZE.md](../model/SCENARIUSZE.md). Ukończono także #30: S2 na korytarzu i 27 liniach, po 30 replikacji na trzy dni, z mapami, zasięgiem i czasem wygasania. Ukończono #31: S3 dla 179 na korytarzu i 27 liniach, osobne plany, przebudowa obiegów, kontrola jej wpływu i N=30 na trzy dni. Ukończono S4/S5 (#32): 179, oba kierunki, dwa osobne modele, cztery dni, N=30/dzień, 480 par i 2160 realizacji, z CI, kosztem i kontrolami chronologii. Skan #33 ukończono warunkowo w C4: N=30, 21600 realizacji, CI i granice empirycznego wygaszenia; nie potwierdzono uniwersalnego progu. Ukończono także #34: pojedyncze źródła, 54000 par, N=30, rozkłady kaskad, skrzyżowany bootstrap i opisowy ogon ze skończoną pojemnością. Analizę #35 wykonano na korytarzu i 179: 2520 zaplanowanych przebiegów, 1077 kompletnych i 1443 poza jawną domeną modelu, z metrykami/CI dla kompletnych wariantów i częstością odrzuceń. Nie wykazano realistycznego progu. Materiał spotkania łączy #33-#35; [Synteza efektów, kosztów i ograniczeń](../results/M5_SYNTEZA.md) zamyka część opisową, bez wspólnego rankingu odrębnych modeli. S1 zmienia efektywny zapas w modelu i nie tworzy wykonalnego nowego rozkładu.

## Wejście

- Model korytarza + dostępny rejestr city (nawet niepełny — wtedy subset)
- Configi bazowe z M3/M4/N

## Wyjście

- `configs/scenarios/*.yaml`
- Tabele efektów (metryka × scenariusz × CI)
- Jedno zdanie „do opowiedzenia” na prezentację
- Krótki rozdział wrażliwości dla scenariuszy warunkowych

## Scenariusze

### Oparte na danych (główne)

| ID | Scenariusz | Dźwignia w modelu | Wskaźniki |
|----|------------|-------------------|-----------|
| S1 | Zapas na pętli | skaluj `L` (np. ×0.5, ×1.0, ×1.5) lub +/− stała | pochłonięte opóźnienie, rozrzut wzdłuż trasy, przenoszenie |
| S2 | Zakłócenie na korytarzu **i** hotspot city | skok / podwyższone `u` na odcinkach wspólnych przez T minut | macierz kontagionu, czas powrotu do normy |
| S3 | Częstotliwość (korytarz + wybrana linia/sieć) | usuń/dodaj kursy w łańcuchach (spójnie z block_id) | rozrzut, czas oczekiwania W |

### Warunkowe (efekt = założenie)

| ID | Scenariusz | Założenie | Wskaźniki |
|----|------------|-----------|-----------|
| S4 | Przytrzymywanie | holding według odstępu, limit 0/30/60/120 s | W z przyjazdów, rozrzut i koszt czasu pojazdu |
| S5 | Priorytet / pas | skala podpisanego eta razy 1/0,75/0,5 na dwóch odcinkach 179 | W, rozrzut, czas jazdy i częstość minimum |

Dla S4/S5: siatka 2–3 wartości założenia + wykres wrażliwości.

## Kolejność

### A. Infrastruktura eksperymentów

- [x] YAML scenariusza: nazwa, seed bazowy, N replikacji, override parametrów, linie, dzień typowy
- [x] Runner: N runów, wspólne losowe strumienie do porównań (CRN jeśli możliwe)
- [x] Agregacja → parquet wyników + tabela summary
- [x] N = 30 minimum; cel 50–100 jeśli wydajność pozwala

### B. Metryki

- [x] Opóźnienie: mediana, p90
- [x] Rozrzut / σ_e (slope jeśli liczony)
- [x] Pochłonięte opóźnienie na pętli
- [x] Kontagion (korelacje / macierz między liniami na korytarzu)
- [x] Oczekiwany czas oczekiwania: W = E[h]/2 * (1 + CV_h²)
- [x] CI (bootstrap lub percentyle z replikacji)

### C. Uruchomienia

- [x] S1 na korytarzu: `m5-s1-v1`, N=30 na każdy z trzech dni; [wyniki i ograniczenia](../results/WYNIKI_M5.md)
- [x] S2 na korytarzu: `m5-s2-corridor-v1`, N=30 na każdy z trzech dni
- [x] S3 na korytarzu: `m5-s3-corridor-v1`, cztery warianty, N=30 na trzy dni
- [x] S2 na dużym subsecie 27 linii z indywidualnymi parametrami M4: `m5-s2-network27-v1`, N=30 na trzy dni; ograniczenia `u.spatial=independent` i ucięcia obiegów opisano w wynikach
- [x] S3 na podzbiorze 27 linii: `m5-s3-network27-v1`, N=30 na trzy dni; interwencja na 179, zasoby i kontrola przebudowy opisane w wynikach
- [x] S4/S5 z wrażliwością na 179, oba kierunki, osobne konteksty reference/candidate, cztery dni i N=30; [wyniki i ograniczenia](../results/WYNIKI_M5.md#s4s5---holding-i-selektywny-priorytet-na-179-32)
- [x] Baseline = model bazowy bez interwencji (te same seed’y)

### E. Analizy złożoności (decyzja 9 B, A)

Pełny skan #33: [wyniki C4](../results/M5_33_PELNY_C4.md), [protokół](../experiments/M5_33_PELNY_C4.md). Ukończono city/network27, trzy źródła, osiem rzeczywistych rezerw, pięć amplitud i N=30/dzień, z CI, jednoczesnymi pasmami sąsiednich różnic, granicami empirycznymi i kontrolą SHA/wznowienia. Najszybsza zmiana występuje na odcinku 0,25-0,5; nie jest to uniwersalny punkt krytyczny. Kontrola m=1 normalizuje przerwy, więc nie określamy bezpieczeństwa rzeczywistej oferty ZTP.

Historia decyzji pozostaje dostępna: [audyt doboru linii](../audits/M5_DOBOR_LINII.md), [pierwotny protokół](../experiments/M5_33_PROTOKOL.md), [bramka historycznej chronologii](../results/M5_33_SMOKE.md), [baseline C1](../results/M5_33_BASELINE_CHRONO.md), [rzeczywiste plany C2](../results/M5_33_ROZKLAD_C2.md), [diagnostyczny C3](../results/M5_33_STALE_ZRODLA.md). Historyczny algebraiczny mnożnik zapasu pozostaje wstrzymany; jego wyników nie mieszamy z C4. Modele nie były ponownie kalibrowane ani promowane.

Nie są to dodatkowe interwencje, tylko pomiar zachowania zbiorowego modelu; liczone obok S1–S5 z tymi samymi replikacjami i CI.

- [x] **Skan progu (#33, rozszerzenie S1/S2):** C4 N=30 dla city/network27, rezerwa 0,25-2 i A=0/60/120/300/600 s, wspólne losowania i źródła, własny baseline każdej rezerwy. Wyznaczono krzywe/CI, przedział najszybszej zmiany oraz empiryczne granice wygaszenia lub >2; brak podstaw do uniwersalnego progu i klasyfikacji rzeczywistego ZTP jest jawnym wynikiem. [Wyniki](../results/M5_33_PELNY_C4.md).
- [x] **Kaskady (#34):** po 100 losowych kursów/odcinków na panel i dzień, city/network27, trzy dni i N=30, rezerwy 0,25/1/2, 54000 par A=300/A=0. Rozkłady kursów i linii, CCDF log-log/semi-log, opisowy geometryczny odpowiednik wykładniczego z pojemnością łańcucha i skrzyżowany bootstrap. [Protokół](../experiments/M5_34_PROTOKOL.md), [wyniki i ograniczenia](../results/M5_34_KASKADY.md). Brak wsparcia dopasowania przy większej rezerwie jest jawnym wynikiem.
- [x] **Zbijanie się (#35, filar A):** chronologiczny SimPy, korytarz i 179, oba gamma_scope, siatka 0-0.5, N=30/dzień na trzech dniach; CV_h, bliskie pary, ograniczony czas do pierwszej pary, sparowane CI i udział przekroczeń domeny. Brak realistycznego progu jest jawnym wynikiem, a średnie nieważnych wariantów pozostają NaN. [Protokół z rewizjami](../experiments/M5_35_PROTOKOL.md), [wyniki i ograniczenia](../results/M5_35_ZBIJANIE.md).
- [x] Wykresy zasięgu vs rezerwa z CI i mapy m*A (#33).
- [x] Wykresy rozkładu kaskad log-log i semi-log z referencją geometryczną/H (#34).
- [x] Wykresy CV_h vs gamma i częstości przekroczenia domeny (#35), z CI wyłącznie kompletnych wariantów.

### D. Narracja

- [x] Materiał na kolejne spotkanie: trzy wyniki #33-#35, wybrane wykresy, pokaz Mareya GIF i jawne ograniczenia. [Zbiór punktów i ilustracji](../materialy/PUNKTY_DO_SPOTKANIA.md). Uzupełniono o syntezę kosztów i interwencji; dokument pozostaje zbiorem punktów do późniejszego wyboru, nie konspektem wystąpienia.

- [x] [Synteza M5](../results/M5_SYNTEZA.md): definicja historycznego resetu 83,6%, efekty i koszty częstotliwości/holdingu/priorytetu oraz rezerwy, CI i odrębne konteksty. Zamiast nieuzasadnionego „najlepsza interwencja” podano kompromisy: np. holding60 w reference obniża agregat sigma_e 179 opisowo o 12,44%, kosztem 1,9647 h dodatkowego postoju dziennie i +30,586 s mediany czasu kursu. Nie jest to procentowy CI, wspólny ranking ani rekomendacja wdrożenia.
- [x] Oddzielić scenariusze oparte na danych S1-S3 od jawnie warunkowych założeń S4-S5; wszystkie CI pozostają warunkowe na modelu

## Definition of Done

- Pięć scenariuszy policzonych z CI (korytarz).
- S2 (preferowane też S3) ma wariant na szerszej / pełnej sieci.
- Tabele + jedno zdanie prezentacyjne.
- Scenariusze warunkowe opisane jako warunkowe.
- Analizy złożoności z sekcji E policzone: próg przejścia, rozkład kaskad, zbijanie vs γ.

## Pułapki

- Zmiana częstotliwości bez przebudowy łańcuchów = niespójne block_id (także w łańcuchach międzyliniowych).
- Scenariusze w korytarzu z linią spoza scope w łańcuchu: warunek brzegowy z rozkładu empirycznego, nie z obserwacji konkretnego dnia (inaczej scenariusz „wie”, co się stało).
- Jedna replikacja = nie wyniki.
- Nie sprzedawać S4/S5 jako „empirycznie zmierzone efekty priorytetu”.

### Rewizja C2 - fizyczna rezerwa (#33)

- [x] Materializacja rzeczywistych przerw w stałych obiegach, osobna kontrola normalizacji i audyt 24 planów z kosztem czasu oraz zmianą godzin oferty. [Protokół C2](../experiments/M5_33_ROZKLAD_C2.md), [wyniki](../results/M5_33_ROZKLAD_C2.md).
- [x] Sparowany smoke C2: 288 logicznych realizacji, N=1/dzień, jawna dawka, wspólny horyzont losowań i kontrola chronologii. [Protokół](../experiments/M5_33_C2_SMOKE.md), [wyniki](../results/M5_33_C2_SMOKE.md).
- [x] C3: osobna analiza stałych źródeł i przyrostów tła, 864 logiczne realizacje, N=3/dzień, identyczna dawka między mnożnikami i zgodność kontroli z C2. [Protokół](../experiments/M5_33_STALE_ZRODLA.md), [wyniki](../results/M5_33_STALE_ZRODLA.md).
- [x] Docelowy skan #33 C4: N=30, pięć amplitud, 21600 logicznych realizacji, 712800 wierszy metryk, sparowana niepewność, granice empiryczne i wznowienie. [Wyniki](../results/M5_33_PELNY_C4.md). Zakres obliczeniowy gotowy do PR; issue na GitHubie pozostaje otwarte do scalenia PR. Globalne mnożniki nadal zmieniają ofertę o wiele godzin.

### Ukończenie #34 - pojedyncze źródła

[Pełne wyniki](../results/M5_34_KASKADY.md): 108000 logicznych realizacji, 162000 rekordów trzech progów, SHA i wznowienie. 729 testów zaliczonych. Przy ćwierci rezerwy kaskady rosną, ale około 80% ogona city dochodzi do granicy historii. Przy m=1/2 brakuje wsparcia dopasowania ogona. Nie wnioskujemy o prawie potęgowym ani rzeczywistym ryzyku ruchu. Zakres gotowy do PR; issue na GitHubie nie zmieniano. #35 pozostaje otwarte.

### Ukończenie analizy #35 - zakres ważności interakcji

[Pełne wyniki](../results/M5_35_ZBIJANIE.md): na 179 scope=route gamma=0.01 zwiększa CV_h 0,194->0,221 i udział bliskich par 0,028%->0,225%. Korytarz przy 0.01 ma po 2/90 przekroczenia domeny w obu scope; od 0.05 odrzucenia dominują. Nie liczymy średnich z wybranych poprawnych replikacji nieważnego wariantu i nie ogłaszamy krytycznej gamma. Bank i modele pozostają zamrożone; 742 testy regresji, dodatkowe kontrole chronologii, SHA i wznowienia. #35 na GitHubie pozostaje otwarte do scalenia przyszłego PR. Finalny pokaz jest z Pythona, bez rozszerzenia Unity i bez wykonania #75.

- [x] Uzupełniono ocenę odstępów o obserwacje GPS z dziesięciu zwykłych dób końcowego TEST. Zachowano próg jednej czwartej mediany rozkładowej. W porównaniu z rozkładem uwzględniono grupy z pełnym pokryciem przyjazdów. [Wyniki według linii i doby](../benchmarks/final-v1/gps-headways-daily.csv).
- [x] Sprawdzono, czy krótkie odstępy utrzymywały się na kolejnych wspólnych przystankach. [Wyniki utrzymywania się odstępów według linii i doby](../benchmarks/final-v1/gps-headway-persistence-daily.csv).
- [x] Porównano sprzężenie wyłączone i dwa słabe ustawienia dodatnie na tych samych grupach przyjazdów co GPS. [Plan porównania](../superpowers/plans/2026-11-22-des-krotkie-odstepy.md), [wyniki przebiegów](../benchmarks/final-v1/des-gps-headway-replications.csv).

### Synteza efektów i kosztów - 05.11.2026

Ukończono opisową syntezę istniejących analiz: [M5_SYNTEZA.md](../results/M5_SYNTEZA.md), z odnośnikami do szczegółowych wyników i lokalnych tabel. Historyczne S1-S3 pozostają rozpoznawalne jako starsze konteksty; algebraiczny zapas nie stanowi wykonalnej interwencji, a C4 i nowsze modele chronologiczne mają własne ograniczenia. Nie łączymy modeli ani zakresów w ranking. Zakończenie tej checklisty oznacza opis wykonanych analiz i ich kompromisów, nie usunięcie ograniczeń jakości predykcji, pełną walidację city-wide ani realizację nowej linii. Następny odrębny eksperyment to S6 (#75), z własnym projektem przed obliczeniem efektów.

## S6 - kandydaci nowej linii, audyt 05.11.2026

- [x] Audyt uzgodnionych kandydatów: Bronowice Małe przez Miasteczko AGH do Areny i z przedłużeniem do Czyżyn Dworca. [Przebiegi, czasy, pokrycie i ograniczenia](../audits/S6_MIASTECZKO_ARENA.md). Wariant do Areny ma ciągłe fragmenty dawców 199/124, lecz brak dobrych obserwacji pierwszego odcinka i zmiany historycznej trasy 124 wymagają decyzji w projekcie. Przedłużenie obejmuje odcinki z wyłącznie nocnym wsparciem, więc nie jest gotowym planem dziennym.
- [x] Przyjąć konkretny przebieg obu kierunków i terminale, godziny, wspólny kontekst modelu i budżet oraz sposób przeniesienia parametrów; [protokół](../experiments/M5_S6_PROTOKOL.md) zapisany przed wynikami.
- [x] Wykonać plany modelowe i trzy warianty porównania, zachowując oryginalne obiegi, N=30/dzień, niepewność i bilans zasobów. [Wyniki](../results/M5_S6_NOWA_LINIA.md). Nie zamykano #75; wynik modelu nie jest oceną popytu lub formalnym zatwierdzeniem linii.

- [x] Wybór użytkownika po kontroli terminali: Przybyszewskiego - Miasteczko AGH - Arena, po 21 przystanków/kierunek, dawcy 139/124.
- [x] Przyjąć [projekt S6](../superpowers/specs/2026-11-05-s6-agh-arena-design.md), następnie wdrożyć i zweryfikować plany, smoke oraz pełne porównanie. Ustawienia 7-19, 15 min i wrażliwość 10/20 min zaakceptowano 05.11.2026.

- [x] Akceptacja projektu S6 przez użytkownika 05.11.2026: 7-19, podstawowy odstęp 15 min, wrażliwość 10/20 min, kontrola kosztów i modeli. [Plan implementacji](../superpowers/plans/2026-11-05-s6-agh-arena.md) zrealizowano; kod i pełny eksperyment odebrane zgodnie z poniższymi punktami.

- [x] Implementacja S6: profile, rozkłady i obiegi osobnej floty, budżetowe wzmocnienie dawców, wspólne losowania i metryki relacji. [Protokół](../experiments/M5_S6_PROTOKOL.md). Regresje przeglądu, pełne testy oraz końcowe uruchomienia i raport odebrane w osobnych punktach poniżej.
- [x] Ukończyć zgodny smoke po przeglądzie, full N=30/dzień, wznowienie i [końcowy raport S6](../results/M5_S6_NOWA_LINIA.md): 1170 realizacji, 807 testów, 580 plików partycji zachowanych po wznowieniu.

## S6 - dalsze rozwinięcia przyjęte do planu

[Uzgodniony zakres](../experiments/S6_ROZWINIECIA.md) zachowuje wykonane S6-v1 i oddziela następne zadania.

- [ ] [#82](https://github.com/Kapek432/Symulacja-sieci-autobusowej-Krakowa/issues/82): audyt przebiegu ulicznego, skrętów i terminali obu kierunków. [Raport danych i mapy](../audits/S6_ULICE_I_TERMINALE.md) gotowe; przyjęcie korekty ronda, pojemność postoju i pełna kontrola ograniczeń pozostają otwarte. Tunel i masę na Warszawskiej użytkownik zaakceptował dla projektu 05.11.2026.
- [x] [#83](https://github.com/Kapek432/Symulacja-sieci-autobusowej-Krakowa/issues/83): porównanie czasu tych samych podróży z autobusami, tramwajami, dojściami i przesiadkami, bez modelu liczby pasażerów i zapełnienia. [Wyniki i odbiór](../audits/S83_WYNIKI.md).
- [ ] [#84](https://github.com/Kapek432/Symulacja-sieci-autobusowej-Krakowa/issues/84): odtwarzalny eksport i pokaz w Unity, z oznaczeniem hipotetycznego charakteru oraz raportem porównania.

- [x] #82: audyt dostępnych danych, geometria obu kierunków, jawne konflikty i braki potwierdzenia oraz osobny kandydat korekty ronda. Nie oznacza zatwierdzenia operacyjnego linii.

- [x] #82: uzupełniono źródłowe potwierdzenie trasy 124 przez tunel i lokalną kontrolę topologii poprawki ronda; wykryto konflikt słupka Dworzec Główny Wschód 82/02. Wyjaśnienie konfliktu i dopuszczenie operacyjne pozostają otwarte.

- [x] #82: użytkownik zaakceptował przejazd tunelem i masę na Warszawskiej dla rozpatrywanego S6; podstawa i zakres decyzji zapisane w audycie.

- [x] #82: rozszerzono porównanie geometrii na wszystkie 20 relacji via-way (80 par), zachowano screen słupka 01 i zestawiono obecność na przerwach dla ofert co 10/15/20 min. Rekomendowany eksport s6-street-v2-audit z poprawką ronda gotowy do przeglądu; potwierdzenia operacyjne i historyczny konflikt słupka nadal otwarte.

- [x] #83: pierwsze rozpoznanie archiwów T - 08 i 14.10 pokryte sprawdzonymi plikami ZIP i kalendarzami. [Stan danych](../audits/S83_ZRODLA_ROZKLADOW.md); komplet T dla 06.10, historyczny M, dojścia i protokół nadal otwarte.

- [x] #83: ścisły importer A/M/T z przestrzeniami nazw, kalendarzami, datami usług i jawną polityką obsługi typu 3. Testy syntetyczne i rzeczywiste T przeszły; brakujące historyczne źródła i reszta porównania nadal otwarte.

- [x] #83: skierowany graf jawnych dojść i zweryfikowane limity z konfiguracji; rzeczywiste pokrycie piesze nadal do pozyskania i sprawdzenia.

- [x] #83: planowy router wieloetykietowy z limitami marszu/przesiadek, flagami i regułami GTFS, rozbiciem czasu oraz niezależnym sprawdzeniem małej sieci. Pełny przebieg nadal czeka na komplet źródeł i graf rzeczywisty.

- [x] #83: manifest zamrożenia, kontrola zachowania planów A i importów M/T, siatka 2592 zapytań, jawne full/smoke, rachunek budżetu i integralne wznowienie. Sprawdzone na syntetycznych danych, nie na pełnym historycznym Krakowie.

- [x] #83: CLI i raport sparowanych czasów, braków połączeń i składników wraz z CSV, SHA i oznaczeniem smoke; bez pełnych historycznych wyników dla Krakowa.

- [x] #83: po przeglądzie wzmocniono pochodzenie planów przez przypięty snapshot, zachowanie reguł transfers i flag oryginalnych kursów/dawców, walidację kalendarzy oraz rozstrzyganie remisów tras.

- [x] #83: odnaleziono i zaimportowano historyczne M dla 06/08/14.10; ostateczny wybór wersji dla 14.10, T06 i rzeczywiste dojścia pozostają otwarte.

- [x] #83: pobrano OSM dla 06/08/14.10 i dodano wstępny audyt topologii oraz mapę obiektów; [stan dojść i punktów](../audits/S83_DOJSCIA_I_PUNKTY.md). Graf kandydacki nie jest gotowym wejściem; pełne przyłączenia, pokrycie i T06 pozostają otwarte.

- [x] #83: pozyskano brakujące T06 i wybrano właściwsze M z 13.10 dla 14.10. CRC, SHA, kalendarze i jednolity import T/M dla wszystkich trzech dni sprawdzone; normalizacja A/M/T i rzeczywisty graf pieszy nadal otwarte.

- [x] #83: przygotowano dziewięć rzeczywistych ofert A/M/T z przypiętych planów S6, źródłowymi flagami, kontrolą przecięcia i budżetu oraz jawną dodatkową definicją 17840. [Audyt normalizacji](../audits/S83_NORMALIZACJA_OFERT.md); pełny graf i wynik podróży nadal otwarte.

- [x] #83: sprawdzono pokrycie wycinków OSM względem trzech ofert i ustalono kandydatów przy punktach kontrolnych. [Audyt dojść](../audits/S83_DOJSCIA_I_PUNKTY.md).

- [x] #83: wyznaczono słupki potencjalnych podróży i kafelki do rozszerzenia OSM. [Audyt dojść](../audits/S83_DOJSCIA_I_PUNKTY.md).

- [x] #83: zweryfikowano komplet kafelków OSM dla trzech dni i przygotowano listę kandydatów przyłączeń. Sprawdzenie przebiegu łączników pozostaje otwarte. [Audyt dojść](../audits/S83_DOJSCIA_I_PUNKTY.md).

- [x] #83: wykonano próbę Studio - Arena dla 06.10. Wykryto brak dojścia od Studio do słupków w próbnym grafie. Odbiór grafu i porównanie czasów pozostają otwarte.

- [x] #83: rozszerzono próbę na trzy daty i wszystkie relacje. Odtworzono 162 trasy, a 35 przyłączeń użytych w dojściach zestawiono do sprawdzenia.

- [x] #83: policzono pełną siatkę godzin na grafie próbnym dla 10, 15 i 20 min. Sprawdzono sparowanie i zestawiono budżety. [Wyniki](../audits/S83_DOJSCIA_I_PUNKTY.md#wynik-porównania-częstotliwości-na-grafie-próbnym).

## Uzupełnienie przeliczeń - 12.11.2026

- [x] Ukończona nowa ocena przestrzenna sześciu linii i porównanie z lokalnym fitem na identycznych ziarnach.
- [x] Ponowione pełne N=30 dla zapasów, kaskad i interakcji, z nową referencją skalarną, kontrolą chronologii i niezmiennością panelu 27 linii.
- [x] Nowe agregaty, koszty, raporty i figury, z zachowaniem jawnych odrzuceń poza domeną.

[Wyniki ponowionych eksperymentów](../results/PONOWIONE_EKSPERYMENTY_DES.md). Końcowe zamrożenie danych i stabilność ciężkiego ogona pozostają osobnymi zadaniami.
