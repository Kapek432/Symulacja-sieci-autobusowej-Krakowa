# M6 — Cały Kraków + Unity

**Najpóźniej:** 20.12.2026  
**Tory:** N + U + M  
**Wymaga:** M4–M5, tor N blisko 100% coverage, tor U fazy 1–3 ([U_unity_mcp.md](U_unity_mcp.md), [N_siec_krakow.md](N_siec_krakow.md))

## Cel

**Produkt końcowy modelu:** symulacja **całej autobusowej sieci Krakowa** z **kalibracją per linia** + pokaz Unity (replay, rzeczywistość ‖ symulacja) + spięte wizualizacje. Bez redukcji do parametrów wyłącznie zbiorczych i bez ucinania Unity.

## Checklist produktowa

### A. Sieć city-wide (tor N — obowiązkowe)

- [x] `scope=city`: pełna doba, wszystkie aktywne linie
- [x] Rejestr parametrów per `route_id`: 158 jawnych statusów, w tym 146 dopasowań indywidualnych i 12 linii z parametrami grupowymi (patrz [N](N_siec_krakow.md))
- [x] Raport coverage + metryki per linia (obs vs sim)
- [x] Walidacja sieciowa na pięciu odłożonych dniach, osobno od historycznej oceny przestrzennej leave-line-out
- [x] Sprawdzenie korelacji wspólnego `u` na czterech parach linii współdzielących odcinki
- [x] [Rozpoznanie linii z największym spóźnieniem w GPS](../results/RANKING_OPOZNIEN_GPS.md), z kontrolą jakości, pokrycia i narastania opóźnienia na trasie.
- [x] [Pilotaż interwencji na 301](../results/PILOT_301.md), na trzech dobach rozłącznych z rankingiem, z kosztem obiegów i diagnostyką odjazdów przed czasem.
- [x] [Ocena początków kursów na wspólnej próbie GPS/DES](../results/STARTY_301.md), opcjonalne czekanie i ponowne interwencje w oryginalnych obiegach.
- [x] [Porównanie modeli przyjazdów na 151 liniach](../results/POROWNANIE_MODELI_CALEJ_SIECI.md) na wspólnych obserwacjach GPS, z raportem według linii i aktualizacją sprawozdania.

Wynik (07.11.2026, #24 i #25): rozszerzony rejestr objął całą dobę 06.11 i poprawił dopasowanie treningowe. Na odłożonych dniach zwiększył średni błąd przyjazdu z 319,4 s do 324,1 s, dlatego ma status kandydata. Wyeksportowano zdarzenia przystankowe oraz osobny replay wariantu chronologicznego z kompletem 10 292 kursów. Szczegóły w [dzienniku](../DZIENNIK.md#2026-11-07---kalibracja-i-walidacja-całej-sieci-autobusowej-m6-24-i-25).

### B. Unity MCP — pokaz

- [x] Replay dnia z przewijaniem, pauzą i przyspieszeniem sprawdzony w `BusReplayCity`; osobne okna do szybszego ładowania
- [x] Porównanie GPS i DES całej sieci w osobnej scenie `BusReplayComparisonCity`
- [x] [Instrukcja uruchomienia scen DES i porównawczej](../unity/UNITY_CITY.md#des-i-porównanie-gps-z-des-dla-całego-miasta)
- [x] [Audyt liczników GPS i DES dla doby 06.11.2026](../results/M6_AUDYT_LICZNIKOW.md) (#86): raporty GPS, trajektorie, filtr terenu, postoje i czasy na wspólnych kursach.
- [ ] Budynki w bbox (korytarz lub centrum) — po działającym replayu
- [ ] Opcjonalnie: przełączanie `run_id` scenariusza

Szczegóły: [U_unity_mcp.md](U_unity_mcp.md).

### C. Wizualizacje podstawowe

- [x] [Mapa podatności sieci na zakłócenia](../results/M6_MAPA_ZAKLOCEN.md) (#87), ranking sześciu odcinków z niepewnością i osobny pokaz sparowanych wariantów w Unity.
- [ ] Mapa sieci (city lub gęsty subset) — kolor opóźnienia
- [ ] Marey obs vs sim (pilot + 1–2 inne linie)
- [ ] Heatmapa kontagionu (korytarz; opcjonalnie hotspoty city)
- [ ] Krzywa pochłaniania na pętli
- [ ] pydeck jako lekki 3D obok Unity

### D. Materiał pod M7

- [ ] `data/processed/figures/` / `docs/figures/` — finalne assety
- [ ] 5–8 figurek must-have + 1 ścieżka demo Unity
- [ ] Jedno zdanie wyniku sieciowego (opóźnienie / kontagion / efekt pętli)

## Definition of Done

- Cała aktywna sieć autobusowa jeździ w DES z parametrami per linia.
- Unity demo odtwarzalne z README.
- Wizualizacje jako pliki na dysku.
- Brak ukrytego „zostawiliśmy pół miasta na parametry globalne bez rekordu per line”.

## Pułapki

- Perf: downsampluj eksport do Unity, nie model.
- Linie `low_n`: jawny pooling w coverage, nadal w sim.
- Po 20.12 tylko poprawki pod M7 — nie nowe epiki sieci.

## Przygotowanie spotkania — 24.10.2026

- [x] Materiał na spotkanie 24.10: jeden wykres PNG/PDF Bazowy vs +120 s dla 179 z kontrolą SHA i pełnym dopasowaniem przyjazdów; częściowy zakres #36, [konspekt i ograniczenia](../meetings/2026-10-30/KONSPEKT.md). Nie zastępuje finalnych 5–8 figur ani walidacji sieciowej.

## Materiał wynikowy po pierwszym spotkaniu - przygotowanie 02.11.2026

- [x] Częściowy zakres #36: [materiał #33-#35](../materialy/PUNKTY_DO_SPOTKANIA.md), wykres rezerwy, rozkłady kaskad, CV_h/gamma i częstość wyjścia poza domenę, statyczny i animowany Marey 179. Wybrane małe assety w docs/figures/m5, pełne dane poza Gitem. Nie oznacza ukończenia finalnego zestawu M6, walidacji city-wide ani rozszerzenia Unity z #41.

## Rozwinięcia nowej linii S6

Przyjęto [osobny zakres S6](../experiments/S6_ROZWINIECIA.md): audyt ulic i terminali #82, porównanie kontrolowanych podróży bez modelu popytu #83 oraz pokaz Unity #84. Są to kolejne zadania projektu; zachowujemy rozdział od ukończonego eksperymentu S6-v1 i od pełnego city-wide. Odbiór pokazu opiera się na tej samej uzgodnionej geometrii i jawnej identyfikacji hipotetycznego wariantu.

## Korekta reguły startu i nowe dopasowanie - 11.11.2026

Dotychczasowe wyniki i zaznaczone wyżej zadania dokumentują wcześniejszy wariant DES. Nowy punkt operacyjny wymaga osobnego odbioru; [szczegółowy zakres i stan](../results/PRZELICZENIE_STARTOW_DES.md).

- [x] Ujednolicić czekanie na początku każdego kursu w silnikach, z jawnym wariantem historycznym i testami korzeni, następców oraz granic zakresu.
- [x] Sporządzić inwentarz zależnych raportów, wykresów, protokołów i scen Unity.
- [x] Zamrozić nowe wejścia i kod, zakończyć 128 prób wspólnego fitu korytarza. Najlepszy pozostał punkt startowy; brak poprawy celu w tym budżecie.
- [x] Powtórzyć kontrolę interakcji, fit grup (2 x 96 prób) i prognozy leave-line-out przed kalibracją chronionych linii.
- [x] Po korekcie reguły startu ponownie dopasować model i przeliczyć ocenę na pięciu odłożonych dobach.
- [x] Ponownie dopasować pozostałe linie i opublikować spójny rejestr z coverage: 148 dopasowań, 99,94% poprawnych przyjazdów treningowych, bez nieudanych fitów.
- [x] Ocenić nowy rejestr na tych samych pięciu odłożonych dobach i odtworzyć walidację korytarza; opublikować nowe porównanie modeli oraz tabele i figury.
- [x] Ponowić walidację, aktywne scenariusze i eksporty do Unity; zastąpić historyczne liczby w materiale na spotkanie i sprawozdaniu.

- [x] Przeliczyć korelacje, przenoszenie między kursami, sześć lokalizacji, trzy dawki, autobus rezerwowy i 301; opublikować aktualne agregaty, figury i ograniczenie skrajnych losowań.
- [x] Opublikować pełny rejestr nowych parametrów i odświeżyć lokalne eksporty miejskie oraz oba pokazy 179.
- [x] Dokończyć pełny DES nowej linii i ocenę między liniami; zweryfikować nowe paczki w Play i ponownie sprawdzić liczniki.
- [ ] Przed końcowym przyjęciem kalibracji ocenić stabilność względem skrajnych losowań t-Studenta ujawnionych na 301.
- [x] Dopasować parametry 301 z minimum df=5 w dwóch restartach po 64 próby.
- [x] Zakończyć [ocenę stabilności 301](../results/PILOT_OGONA_301.md): trzy późniejsze doby, po 30 ziaren i 1000 dodatkowych ziaren dla 6 listopada, z kontrolą pełnych obiegów i publikacją parametrów, metryk oraz ograniczeń. Parametry przyjęto w aktualnej analizie linii 301.
- [x] Przeliczyć [interwencje z zapasem na 301](../results/PRZELICZENIE_301.md) z przyjętymi parametrami i zastąpić nimi wyniki w materiale spotkania oraz sprawozdaniu, prezentując jeden model.

## Uzupełnienie przeliczeń - 12.11.2026

- [x] Ukończona nowa ocena przestrzenna sześciu linii i porównanie z lokalnym fitem na identycznych ziarnach.
- [x] Ponowione pełne N=30 dla zapasów, kaskad i interakcji, z nową referencją skalarną, kontrolą chronologii i niezmiennością panelu 27 linii.
- [x] Nowe agregaty, koszty, raporty i figury, z zachowaniem jawnych odrzuceń poza domeną.

[Wyniki ponowionych eksperymentów](../results/PONOWIONE_EKSPERYMENTY_DES.md). Końcowe zamrożenie danych i stabilność ciężkiego ogona pozostają osobnymi zadaniami.
