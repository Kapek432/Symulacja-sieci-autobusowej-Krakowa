# Plan realizacji: propagacja opóźnień w sieci autobusowej Krakowa

Aktualizacja: 18.10.2026.

Dokument roboczy zespołu (3 osoby). Opis tematu dla prowadzącego jest w `TEMAT.md` i tu go nie dublujemy ani nie redagujemy.

**Cel oddania:** pełny zakres z `TEMAT.md` (model, kalibracja, walidacja, scenariusze, viz) **oraz docelowo DES całej autobusowej sieci Krakowa z gęstą kalibracją per linia** (nie tylko parametry zbiorcze), plus Unity MCP — **najpóźniej 31.12.2026**. Nic z zakresu nie jest ścieżką ucieczki.

**Relacja do `TEMAT.md`:** TEMAT traktuje rozbudowaną sieć i Unity jako zakres zaawansowany („jeśli wystarczy czasu”), a plan podnosi je do celu oddania. Zobowiązaniem wobec prowadzącego pozostaje MVP z sekcji 4 TEMAT (pilot, korytarz, linie walidacyjne spoza kalibracji, ablacje, baseline'y, 5 scenariuszy, viz lekka) — dlatego jest ono jawnym kryterium Done w M4/M5, niezależnie od postępu toru N. „Parametry zbiorcze” z TEMAT to w tym planie warstwa globalna/grupowa hierarchii kalibracji (global → grupa linii → linia); kalibracja per linia jest warstwą nad nią, nie zamiast niej.

**Gęstość pracy:** świadomie wyższa niż przy samym korytarzu — więcej równoległych torów i wcześniejszy scale-out (graf całego miasta od M2, pipeline kalibracji wieloliniowej od M3). Kto ma czas, bierze kolejne odblokowane zadanie.

**Organizacja pracy:** bez sztywnego podziału ról i bez bramek decyzyjnych. Statusy: **Done / In progress / Blocked** (Blocked zawsze z powodem). Każdy tor ma jedną **osobę odpowiedzialną**: pilnuje, że tor się rusza, aktualizuje checklistę i zgłasza Blocked. Nie oznacza to, że robi wszystko sama.

| Tor | Osoba odpowiedzialna |
|-----|----------------------|
| D (Dane) | *do uzupełnienia* |
| M (Model) | *do uzupełnienia* |
| N (Sieć city-wide) | *do uzupełnienia* |
| U (Unity MCP) | *do uzupełnienia* |

**Oś czasu:** kamienie milowe z datą „najpóźniej do”. Wcześniej = lepiej.

**Dane:** logger GTFS-RT działa **ciągle na osobnym komputerze**. Co jakiś czas dane trafiają z niego na wspólny folder Google Drive, a każdy z zespołu pobiera je stamtąd ręcznie i scala z lokalnym `data/raw_A` (do końca projektu; procedura w M0). Drive służy też jako kopia poza dyskiem loggera, plus okresowa kopia na inny dysk. Pipeline przetwarza je przyrostowo, a kalibracja pracuje na zamrożonej liście dni (decyzja 8). Surowych danych nie commitować publicznie.

**Unity:** tor równoległy od M2; **Unity MCP**. Symulacja w Pythonie; Unity odtwarza eksport.

**Kontekst miasta (tor U):** istniejące budynki Geoportal LoD1/LoD2 + automatycznie pobierane NMT i ortofotomapa WCS; geometria ulic/wody/zieleni z OSM pozostaje do dodania. Przygotowanie danych i próbny fragment miasta może iść równolegle z replayem i integracją DES. Pobieranie rastrów: [GEOPORTAL.md](data/GEOPORTAL.md), decyzja 10; import do Unity jest oddzielnym zadaniem.

**Wygląd pojazdów i przystanków (tor U):** autobusy jako rozpoznawalne modele 3D z kołami, szybami i malowaniem; przystanki jako słupki z nazwami oraz warianty z wiatą, ławką i fragmentem peronu. Pierwszy etap to jeden model autobusu i dwa warianty przystanku, sprawdzone na fragmencie linii 179. Osobne oznaczenia opóźnień zachowują malowanie pojazdu, a modele upraszczamy z odległością kamery (LOD). Szczegóły: decyzja 11 i checklisty toru U.

**Szczegóły operacyjne:** [`milestones/`](milestones/README.md).

---

## Docelowa sieć (definicja Done produktu)

| Warstwa | Wymaganie |
|---------|-----------|
| Topologia | Wszystkie linie autobusowe z aktywnego GTFS dnia (słupki, odcinki, shapes, łańcuchy `block_id`, także łańcuchy przechodzące między liniami) |
| Symulacja | Pełna doba ruchu sieci w DES (SimPy), wspólne `u` na współdzielonych odcinkach |
| Kalibracja | Hierarchicznie: globalne / segmentowe `u`, `e_d`, γ → grupa linii (pooling, „parametry zbiorcze”) → **per linia** (dryf / skale η / reguła pętli) |
| Walidacja | OOS dni; **linie spoza kalibracji metodą leave-line-out** (prognoza z warstwy global/grupa przed dopasowaniem linii); ablacje; baseline'y; metryki sieciowe i per-route coverage |
| Scenariusze | Jak w TEMAT, uruchamiane na korytarzu **i** (gdzie ma sens) na pełnej sieci |
| Viz | pydeck + Unity: replay; obs‖sim; docelowo widok sieci / korytarza z danymi city-wide |

Ścieżka budowy (nie da się zacząć od „wszystkie linie naraz” w debugu): **179 → korytarz → batche linii → cała sieć**, ale architektura i joby kalibracyjne od początku pod city-wide.

---

## Kamienie milowe

Kolejność wg daty domknięcia.

| ID | Kamień | Najpóźniej | Done oznacza | Szczegóły |
|----|--------|------------|--------------|-----------|
| **M0** | Fundament | *trwa* | Logger, TEMAT, pierwsze dane/raport | [M0](milestones/M0_fundament.md) |
| **M1** | Dane wiarygodne | **24.10.2026** | GTFS per dzień, events, łańcuchy, fakty, kalendarz dni specjalnych; pipeline gotowy na wszystkie linie | [M1](milestones/M1_dane.md) |
| **M2** | DES (pilot + graf miasta) | **7.11.2026** | Silnik + testy na 179; loader grafu/łańcuchów **całego** GTFS (z łańcuchami międzyliniowymi); szybka ścieżka wektorowa zgodna z SimPy; CLI scope=pilot\|corridor\|city | [M2](milestones/M2_des.md) |
| **M3** | Kalibracja (skalowalna) | **21.11.2026** | Pipeline S + Optuna/ABC; **wspólne `u` skalibrowane na korytarzu**; γ; prognozy leave-line-out zamrożone; **batch per-route** (API pod wszystkie linie) | [M3](milestones/M3_kalibracja.md) |
| **M4** | Walidacja + korytarz + start city | **5.12.2026** | **MVP z TEMAT kompletne** (walidacja/ablacje/baseline, korytarz); draft raportu; **pierwsze batche linii poza korytarzem** skalibrowane | [M4](milestones/M4_walidacja.md) |
| **M5** | Scenariusze | **12.12.2026** | 5 scenariuszy; warianty korytarz + sieć (S2/S3) | [M5](milestones/M5_scenariusze.md) |
| **M6** | Cały Kraków + Unity | **20.12.2026** | **100% aktywnych linii** w sim + kalibracja per linia; Unity demo; viz | [M6](milestones/M6_cala_siec.md) |
| **U** | Unity MCP | ‖ M2→M6, domknięcie **20.12** | Replay + obs‖sim; potem skala wizualizacji | [U](milestones/U_unity_mcp.md) |
| **N** | Scale-out sieci | ‖ M2→M6, domknięcie **20.12** | Tor gęstości: batche, compute, coverage, perf | [N](milestones/N_siec_krakow.md) |
| **M7** | Raport + oddanie | **31.12.2026** | Raport, README, prezentacja | [M7](milestones/M7_raport.md) |

---

## Cztery tory równoległe

```
TOR D (Dane)       TOR M (Model)                  TOR N (Sieć city-wide)     TOR U (Unity MCP)

logger+sync
GTFS/events/łańcuchy (M1) ──► DES + graf ALL (M2) ────────► batche linii (N)
fakty + kalendarz ──────────► calib API + u korytarza (M3) ► per-route jobs (N)
                              leave-line-out (M3) ────────► dopiero potem fit linii OOS (N)
                              walidacja+korytarz (M4) ────► coverage→100% (M6)
                              scenariusze (M5) ───────────► S2/S3 na sieci
eksport ◄── wyniki ─────────────────────────────────────────────────────► Unity replay
```

1. **D** — sync, przetwarzanie przyrostowe i rejestr dni, jakość, events dla całej sieci (nie tylko 179), kalendarz dni specjalnych.
2. **M** — mechanika, kalibracja, walidacja, scenariusze.
3. **N** — scale-out: kolejka linii, joby, wydajność doby city-wide, coverage report.
4. **U** — Unity MCP; nie kasujemy przy obciążeniu N — idzie równolegle na eksporcie.

---

## Decyzje metodologiczne (przekrojowe)

Dotyczą kilku kamieni naraz; szczegóły w checklistach.

1. **Wersje rozkładu.** Feed ZTP jest kroczący: `service_id` i `trip_id` mają prefiks daty pokolenia (np. `20261005_1_…`), kalendarz jest tylko w `calendar_dates.txt`. Rozkład kursu bierzemy po `trip_id` z najnowszej wersji, która go zawiera (ten sam `trip_id` ma identyczne `stop_times` we wszystkich wersjach); kalendarz dnia D z najnowszej wersji, która ma wpis na D. Data obsługi zdarzenia: wczoraj / dziś / jutro, tylko spośród dni, w których usługa kursu jest aktywna; brak dopasowania = brak daty (nie cichy wybór „wczoraj”). Implementacja: `sandbox/gtfs-experiments/gtfs_versions.py`.
2. **Walidacja na liniach spoza kalibracji przy kalibracji per linia.** Skoro docelowo każda linia dostaje własne parametry, linie walidacyjne z TEMAT (194, 494, 139, 138, 123, porównawczo 704) walidujemy **leave-line-out**: symulacja z warstwy global/grupa, bez danych tej linii w kalibracji. Wyniki zapisujemy i zamrażamy (M3) **zanim** tor N dopasuje te linie. Metryki po dopasowaniu per linia to dopasowanie na danych uczących, nie walidacja.
3. **Identyfikacja `u`.** Na jednej linii wspólne zakłócenie `u` zlewa się z dryfem `a` i szumem `η` — wyróżnia je dopiero korelacja między liniami na wspólnych odcinkach. Dlatego parametry `u` kalibrujemy wspólnie co najmniej na korytarzu (M3), a nie na samym 179. Korelacja między liniami na wspólnych odcinkach jest wtedy składową S do kalibracji `u`, ale jej wzór dobowy i korelacja na liniach spoza korytarza zostają do walidacji.
4. **Łańcuchy międzyliniowe.** `block_id` czasem przechodzi między liniami. W jobie kalibracji pojedynczej linii opóźnienie wjeżdżające z innej linii jest warunkiem brzegowym z danych (obserwowane opóźnienie na końcu poprzedniego kursu w łańcuchu), a nie zerem. W symulacji city-wide łańcuch jedzie w całości.
5. **Struktura przestrzenna `u` w skali miasta.** Do decyzji w M2 (przed S2 na sieci): niezależne pola `u` na odcinkach vs korelacja między sąsiednimi odcinkami / w obrębie korytarza ulicznego. Bez tego „fala” rozchodzi się tylko przez dosłownie wspólne odcinki. Decyzję i jej uzasadnienie z danych (korelacja residuów na odcinkach sąsiednich vs odległych) zapisać w configu i w raporcie. **Decyzja (16.10, M2): `independent`** — `u` wspólne dla wszystkich linii na tym samym skierowanym odcinku, niezależne między odcinkami, AR(1) w czasie (okna 900 s). Korelacja residuów między liniami z M1: ten sam odcinek 0, 29, sąsiedni 0, 04, od 3 odcinków dalej tyle co losowe pary (0, 005). `configs/sim.yaml` (`u.spatial`), spec M2.
6. **Szybka ścieżka obliczeń.** Przy γ=0 pojazdy są niezależne poza łańcuchem i polem `u`, więc dobę można liczyć zwektoryzowaną rekursją (numpy) zamiast pełnego SimPy. Używamy jej w jobach kalibracyjnych; SimPy zostaje silnikiem referencyjnym (walidacja, scenariusze, γ>0). Test równoważności (te same seedy → te same opóźnienia) jest warunkiem użycia.
7. **Kalendarz dni.** Do kalibracji/walidacji tylko pełne dni robocze. Jawna lista dni specjalnych w configu: zmiana czasu 25.10 (nd), 1.11 (nd, Wszystkich Świętych) i dni okołoświąteczne 31.10/2.11, 11.11 (śr, Święto Niepodległości) i 10.11/12.11 do sprawdzenia, okres przedświąteczny w grudniu. Split dni kalibracja/walidacja zbalansowany względem wersji rozkładu (zmiany 5.10, 10.10, 13.10, kolejne wg loggera).
8. **Ciągły napływ danych.** Dane przybywają do końca projektu, więc:
   - **Przetwarzanie przyrostowe:** wyniki zapisywane osobno dla każdej daty obsługi (`data/processed/events/YYYY-MM-DD.parquet`, komenda `uv run build-events`), dzień D liczony z okna surowych partycji D-1..D+1 (partycje loggera są w UTC, kursy nocne jadą po północy). `manifest.json` trzyma odcisk wejść każdego dnia; wgranie przelicza tylko dni ze zmienionym odciskiem, nowa wersja GTFS tylko dni ze zmienionym właścicielem kalendarza, `--full` wszystko. Pamięć i czas zależą od liczby nowych dni, nie od wszystkich zebranych.
   - **Rejestr dni `days.csv`** ze statusem `complete` / `provisional` / `gap` / `special`. Do analiz, kalibracji i walidacji wchodzą tylko dni `complete`. Ostatni dzień wgrania jest zawsze `provisional` i dolicza się przy kolejnym wgraniu.
   - **Zamrożony podział dni:** do M3 rola dnia (`calib` / `valid` / `excluded`) jest propozycją; przy starcie kalibracji w M3 lista dni kalibracyjnych zostaje zamrożona w `configs/days_split.yaml`. Każdy dzień `complete`, który przyjdzie później, automatycznie dostaje rolę `valid` — to dodatkowa walidacja na dniach z przyszłości (out-of-time), a nie powód do ponownej kalibracji.
   - **Migawka danych przy wynikach:** każdy artefakt kalibracji, walidacji i scenariuszy zapisuje listę użytych dni i hash `manifest.json`. Nowe dane nigdy nie zmieniają po cichu już policzonego wyniku; ponowna kalibracja na większej liczbie dni to świadoma decyzja z nową migawką.
   - **Łatwa aktualizacja M3 (18.10):** przygotowanie wykrywa nowe dni complete i przejścia provisional → complete. Domyślnie rozszerzamy walidację bez ponownego fitu. Jawne rozszerzenie calib tworzy potomną wersję splitu i nowy eksperyment, z podglądem różnic przed zapisem. Pierwotny hold-out nie przechodzi automatycznie do calib. Stare wyniki wskazują niezmienny split i utrwalony snapshot danych do objective; przełączenie aktywnego `configs/days_split.yaml` ich nie zmienia. Szczegóły: [spec M3, A1](superpowers/specs/2026-10-18-m3-calibration-design.md).
   - **Rutyna po wgraniu:** ręczne pobranie z Google Drive, rozpakowanie, scalenie z `data/raw_A` (tylko dokładanie plików; pliki `part-*` są niezmienne, niepełny bywa tylko ostatni dzień), `build-events` (przyrostowo), raport — konkretne polecenia w [M0](milestones/M0_fundament.md). Każdy robi to u siebie; zgodność danych między osobami sprawdza się po hashu manifestu wypisywanym przez `build-events`.
9. **Złożoność na trzech filarach (16.10, po M2).** Przy γ = 0 model jest sumą niezależnych pojazdów: łączy je tylko własny łańcuch i zewnętrzne pole `u` (wspólna przyczyna, nie interakcja), co widać po tym, że szybka ścieżka liczy całą dobę sumą skumulowaną. Argument „system złożony” nie może więc wisieć na jednej hipotezie γ, która w danych wstępnych jest bliska zera. Filary:
   - **A. Interakcja autobus–autobus w strukturze modelu.** Sprzężenie od odstępu rozszerzone z „ta sama linia i kierunek” na „dowolny autobus na tym samym słupku” (pasażerowie wspólnego przystanku wsiadają do pierwszego pasującego autobusu) oraz blokowanie się autobusów na przystanku. Mechanizm jest w modelu zawsze; dane (obserwowany postój `dep_ts − arr_ts` vs odstęp do poprzedniego autobusu, także innej linii) mówią tylko, jak jest silny (M3 E). Wynik bliski zera zostaje wynikiem, ale scenariusz z γ w wiarygodnym zakresie pokazuje, kiedy zbijanie się pojawia się samo (M5 E).
   - **B. Próg przejścia.** Reguła pętli `max(...)` jest nieliniowa: przy dużych zapasach zaburzenie zostaje lokalne, przy małych rozlewa się po łańcuchach i blokach międzyliniowych. Skan zapasu (i siły `u`) z miarą zasięgu i rozkładem wielkości kaskad z pojedynczego źródła (M5 E), liczony szybką ścieżką.
   - **C. Sprzężenie pośrednie przez sieć.** Bloki międzyliniowe (101 bloków w dniu roboczym) łączą linie bez wspólnych odcinków. Model kalibrowany na statystykach lokalnych przewiduje korelację opóźnień linii połączonych tylko blokami; sprawdzamy ją w danych jako walidację, której nie ma w funkcji celu (M4 C2).
   
   Ablacje (M4 D) pokazują wkład każdego filaru. Szybka ścieżka zostaje do kalibracji przy γ = 0 i do skanów B; wszystko z interakcją A liczy SimPy. `TEMAT.md` bez zmian: rozszerzenie γ mieści się w jego opisie sprzężenia od odstępu.

10. **Źródła i przygotowanie miasta dla Unity (17.10).** Budynki bierzemy z lokalnych zbiorów Geoportalu (LoD1 Kraków 2024, LoD2 Kraków 2017; aktualność i układ wysokościowy do sprawdzenia przy imporcie). NMT i ortofotomapę pobieramy kodem z oficjalnych WCS GUGiK (`uv run --group geodata fetch-geoportal`), zamiast ręcznego klikania arkuszy. Wyjście: kafelki GeoTIFF w EPSG: 2180; NMT 1 m w PL-EVRF2007-NH, ortofotomapa zadanego rastra 0, 5 m/piksel. Rozdzielczości, endpointy i limity w `configs/config.yaml`. Dane zostają w ignorowanym `data/geoportal/`; metadane każdego kafelka zapisują URL, czas pobrania, parametry, kompletność i SHA-256. Cache utrzymuje lokalną migawkę; czas pobrania nie jest datą pomiaru i nie gwarantujemy odtworzenia identycznej mozaiki z aktualizowanej usługi. WCS dla małych obszarów został potwierdzony pobraniem i odczytem obu rastrów przy Rynku Głównym. Dopasowanie wysokości/układu lokalnego, import terenu, tekstur i budynków oraz geometria OSM to kolejne zadania toru U; nie wpływają na logikę DES.

11. **Modele autobusów i przystanków (17.10).** Docelowa wizualizacja obejmuje rozpoznawalne autobusy 3D oraz modelowane przystanki w otoczeniu miasta. Zaczynamy od jednego wspólnego modelu autobusu (koła, szyby, malowanie) i dwóch prefabów przystanku: słupek z nazwą oraz wariant z wiatą, ławką i fragmentem peronu. Model autobusu podpinamy do istniejącego odtwarzania pozycji i kierunku; zaznaczanie oraz panel informacji pozostają dostępne. Opóźnienie pokazujemy osobnym znacznikiem lub obwódką, zachowując malowanie i czytelne rozróżnienie obs/sim. GTFS daje lokalizacje i nazwy przystanków, ale nie pełny opis ich wyposażenia — przy braku danych stosujemy jawnie umowny wariant standardowy, bez deklarowania wiernego odwzorowania konkretnego przystanku. Z bliska pełne modele, z daleka uproszczone modele lub znaczniki (LOD); płynność sprawdzamy z docelową liczbą pojazdów. Pierwszy pokaz na fragmencie linii 179 wraz z terenem, teksturą, budynkami i otoczeniem; później rozszerzenie obszaru. Różne typy autobusów i dokładne rekonstrukcje wybranych przystanków są kolejnym rozszerzeniem po tej podstawie.

---

## Układ repo (przy M2)

```
configs/                 # config.yaml, special_days.yaml, days_split.yaml; parametry per route, scenariusze, batche kalibracji
data/raw_A|processed/
src/krakbus/             # pakiet (uv sync), komendy w [project.scripts]
  config.py, logger.py
  ingest/                # gtfs_versions.py, raw.py (partycje loggera)
  observed/              # zdarzenia, rejestr dni, manifest; build-events, events-quality
  sim/                   # DES; scope=pilot|corridor|city; szybka ścieżka wektorowa
  calib/                 # S, Optuna/ABC, per-route batch runner, leave-line-out
  scenarios/
  viz/
sandbox/gtfs-experiments/ # logger, week_analysis.py (eksploracja)
notebooks/
tests/                   # lustro src/krakbus/ (ingest/, observed/, ...)
docs/
```

---

## Backlog (skrót P0)

Pełne checklisty: [`milestones/`](milestones/README.md).

- [x] **M1 / P0:** match GTFS do dnia + przeliczenie events (wszystkie linie w parquet) — `gtfs_versions.py`, testy w `tests/`
- [x] **M1 / P0:** `build-events` przyrostowo per dzień + `manifest.json` + `days.csv` (M1 A2), szkielet `src/krakbus/` (M2 A)
- [x] **M1 / P0:** `vehicle_chains` per dzień z flagą `cross_route` (M1 C)
- [ ] Stałe: logger + sync + backup (rutyna w M0)
- [ ] Wpisać osoby odpowiedzialne za tory (tabela wyżej)
- [x] **M2:** silnik 179 **oraz** graf/łańcuchy całego miasta w loaderze; decyzja o strukturze przestrzennej `u` (16.10)
- [ ] **M3/N:** API kalibracji per `route_id` + kolejka batchy; `u` na korytarzu; zamrożone prognozy leave-line-out
- [ ] Tor U: kontrakt eksportu (od M2)

---

## Ryzyka (bez bramek — alarm i naprawa, bez cięcia zakresu)

| Ryzyko | Objaw | Reakcja |
|--------|--------|---------|
| Zły match GTFS | brudne opóźnienia, dni przesunięte o 1 | reguła z decyzji 1 + kontrola liczby zdarzeń i `calendar_stamp` dzień po dniu w `days.csv` |
| Walidacja linii OOS zjedzona przez kalibrację per linia | brak niezależnego testu przestrzennego | leave-line-out zamrożony w M3 przed batchami N (decyzja 2) |
| `u` niezidentyfikowane | `u` zamienia się z `a`/`η` przy fit na jednej linii | wspólna kalibracja na korytarzu (decyzja 3) |
| Łańcuchy międzyliniowe | job jednej linii zaniża przenoszenie | warunek brzegowy z obserwacji (decyzja 4) |
| Perf. doby city-wide | sim nie kończy się w praktycznym czasie | szybka ścieżka wektorowa (decyzja 6), mniej I/O, równoległe pojazdy/repliki, profilowanie (tor N) — zakres zostaje |
| Kalibracja per linia nie mieści się w czasie | kolejka stoi | więcej równoległych jobów, ciepły start z sąsiednich linii, hierarchia (global → grupa → route), **nie** redukcja do „tylko korytarz” |
| Linie z małą liczbą zdarzeń | niestabilne S | reguły minimum n + pooling części parametrów z grupą; i tak osobny rekord per linia |
| Dni specjalne w próbie | zawyżony `e_d`, fałszywe efekty | lista dni specjalnych w configu (decyzja 7) |
| Czas i pamięć przeliczenia rosną z liczbą dni | pełne przeliczenie ~1 h i kilkanaście GB przy końcu zbierania | przetwarzanie przyrostowe per dzień z manifestem (decyzja 8, M1 A2) |
| Nowe dane zmieniają wyniki po cichu | inna kalibracja / walidacja przy każdym wgraniu, niepowtarzalne liczby w raporcie | zamrożony podział dni + migawka danych przy każdym wyniku (decyzja 8) |
| Niepełny ostatni dzień w analizach | sztuczna dziura wieczorem, zaniżone liczby | status `provisional` w `days.csv`, do analiz tylko `complete` |
| Unity vs sieć | konflikt czasu | oba tory; eksport city-wide może być downsamplowany do viz |
| Święta / M7 | raport | draft jako zadanie w M4; M6 twardo 20.12 |

---

## Stan na 16.10.2026 (skrót)

- Logger od 4.10 (wieczór), dane do 16.10. Dziury łącznie ~1, 8 h, wszystkie w nocy albo poza szczytem.
- **Naprawiony błąd dat** (16.10): stary pipeline brał jeden, najnowszy rozkład i przy kursach spoza niego przypisywał datę „wczoraj”, więc dni 5–9.10 były przesunięte o jeden, a rozkład był dopasowany tylko dla ~30% zdarzeń. Rzekomo pusty 9.10 był w pełni zebrany. Po naprawie: 100% zdarzeń dopasowanych do rozkładu, 99, 8% z datą obsługi, ~150 tys. zdarzeń i 147–153 linie na dzień roboczy.
- **Pełne dni robocze: 9** — 5–9.10 i 12–15.10 (wcześniej raport widział 5). Weekend: 10–11.10. Pokolenia rozkładu w danych: 20261005, 20261010, 20261013.
- Fakty stylizowane z TEMAT potwierdzone na 9 dniach: KS między dniami roboczymi ≤ 0, 10 (pooling uzasadniony), dryf mediany 59 → 205 s wzdłuż trasy, reset na pętli ~84%, γ z efektami stałymi ≈ 0, brak zbijania (obserwacja / model zerowy 0, 68), korytarz 179: 124, 144, 169, 173, 174, 608.
- Pipeline events/raport działa na wszystkich liniach (`gtfs_versions.py` + testy).
- **Przetwarzanie przyrostowe działa** (16.10, M1 A2): `uv run build-events` w pakiecie `src/krakbus/`, wynik zgodny z pełnym przeliczeniem. W `days.csv`: 10 dni `complete` (5–14.10), 4.10 `gap` (start loggera), 15.10 `provisional` (dane kończą się 16.10 o 00: 06, brak kursów nocnych; przejdzie w `complete` po kolejnym wgraniu). Raport `week_analysis` liczy więc teraz 8 pełnych dni roboczych zamiast 9; kluczowe liczby bez zmian do trzeciej cyfry.
- **Zmiana względem planu z 14.10:** docelowo **cała sieć + kalibracja per linia**, bez ucinania Unity/scenariuszy; dodany tor **N** i wyższa gęstość zadań; decyzje metodologiczne 2–6 (leave-line-out, `u` z korytarza, łańcuchy międzyliniowe, struktura przestrzenna `u`, szybka ścieżka).
- **Łańcuchy kursów** (16.10, M1 C): `data/processed/chains/`, łańcuch obserwowany per pojazd; `block_id` zgodny z pojazdem w 99%, przejścia na inną linię 5, 3% (większość linii 0–2, 5%, 151: 17, 5%).
- **Jakość zdarzeń** (16.10, M1 B): jeden filtr `delay_class` / `arr_good` / `dep_good`; kursy zgłaszane z `trip_id` innej doby przepinane na bliźniaka (5018 zdarzeń), bez bliźniaka zostaje 36. Noce graniczne pokoleń mają w RT lukę w godz. 2–3 (tylko linie nocne).
- **M1 Done** (16.10): `route_ranking.csv` (160 linii; 26 linii daje 50% zdarzeń, 49 daje 70%), robocza propozycja podziału dni (valid 6, 8, 14.10; reszta calib), raport na `arr_good` z CI z bootstrapu (dryf 145 s [143, 147], reset X 0, 836 [0, 827, 0, 840]), Marey dla dowolnej linii. Korelacja residuów między liniami: ten sam odcinek 0, 29, sąsiedni 0, 04, dalej jak losowe, co jest wejściem do decyzji 5 w M2. Czeka na dane: kontrola 25.10 i okres przedświąteczny.
- **M2 etap 1** (16.10): `uv run simulate` — sieć dnia z całego GTFS, silnik SimPy z regułą pętli, γ i warunkiem brzegowym, testy weryfikacyjne D zielone, decyzja 5 = `independent`. Doba city (10 279 kursów) liczy się w 0, 4 s.
- **M2 etap 2** (16.10): `--engine fast` (numpy, γ = 0) zgodny z SimPy do 1e-6 s na pilocie, korytarzu i city; doba city 0, 015 s zamiast 0, 30 s. Decyzja 6 spełniona: fast można używać w kalibracji.
- **M2 Done** (16.10, etap 3): `uv run marey 179 --sim <run_id>` (nakładka obserwacja ‖ symulacja), `uv run export-unity` z kontraktem v1 (`docs/unity/EXPORT_UNITY.md`); tor U może zacząć scenę na próbce pilota.
- M3 A (18.10): wersjonowany split, samowystarczalne migawki i wspólne S obs/sim gotowe; smoke 179 i 169 na 5 dniach calib. Aktualizacja danych: [instrukcja](model/KALIBRACJA.md).
- M3 B (18.10): skale/wagi wyznaczane na calib, objective i trwały lokalny fit Optuny z baseline i wznowieniem. Wynik pilota nie identyfikuje globalnego `u`.
- M3 — osobna walidacja 179 (18.10): 3 dni valid, 19 cech, d baseline 5.96891 → fitted 4.91665; wynik warunkowy z observed boundary, bez refitu.
- M3 B2 (18.10): model per linia i wspólny job korytarza gotowe; u/e_d wspólne, parametry lokalne wolne, warstwy provisional.
- M3 B2 stabilność (18.10): 3 niezależne restarty po 64 próby, dodatkowe seedy DES i niezmienny raport. Późna poprawa oraz rozrzut parametrów globalnych oznaczają needs_further_work; warstwy pozostają provisional. Wstępne restarty z nakładającymi się seedami wyłączone; mapowanie RNG poprawione i przetestowane.
- M3 C (18.10): narzędzie Morrisa i projekt 416 ocen gotowe; 95 punktów z brakiem aktywnej cechy, pełny ranking niewyznaczony. Odtworzony przypadek zerowej wariancji i nieokreślonej korelacji; raport/diagnoza niezmienne, bez filtrowania trajektorii.
- M3 C lokalnie (18.10): osobny projekt wokół treningowego best, promień 10% pierwotnych zakresów, 416/416 kompletnych punktów i wstępny ranking. Najsilniejszy łączny wpływ na S: u.sigma i lokalne skale eta; bez dowodu identyfikowalności lub poprawności całej przestrzeni.
- M3 C MC (18.10): druga grupa DES na tych samych 416 lokalnych punktach kompletna; czołówka podobna (d: top 10 10/10, Spearman 0.919; cechy: 9/10 i 0.977). Bez redukcji parametrów lub zamrożenia na podstawie dwóch grup.
- Rejestr wyników i wniosków M3: [WYNIKI_M3.md](results/WYNIKI_M3.md); aktualizować po każdym eksperymencie wraz z DZIENNIK.md.
- M3 B2 refinement (18.10): dwa lokalne joby po 96 od dotychczasowego best, poprawa treningowego d 12.41%/11.30%, na dodatkowych seedach 11.35%/10.90%. Minima bliskie, ale parametry różne i późny postęp w jednym jobie; warstwy nadal provisional.
- M3 profile (18.10): pilot u.sigma z dopasowaniem 50 pozostałych parametrów, 288 COMPLETE; niski punkt gorszy, porównanie dwóch wyższych nierozstrzygnięte przy ograniczonej optymalizacji. Wyniki i decyzje w WYNIKI_M3.md, bez zamrożenia. Wybrany model B2 nadal refinement617-v1, d=3.9027951276.
- M3 profile rho/efektu dnia (18.10): dodatkowe 576 COMPLETE, zero FAIL. Rho sugeruje sprawdzenie dolnej granicy, a efekt dnia ma rozstęp restartów do 0.11859 i późną poprawę 2.20%. Łącznie z sigma trzy pilotaże gotowe; identyfikowalność i zamrożenie nadal otwarte. Wyniki/ograniczenia w WYNIKI_M3.md.
- M3 Done (18.10): profile 96, fit 128 i MC 30, dodatni Morris 416, warunkowy Sobol 1280, analiza i warianty interakcji, grupy 2 × 96, batch 179 × 64. Zamrożone global/grupy, route 179 i 6 linii leave-line-out na 8 dniach; commit modeli dda08506, hashe w configs/calib/loo_freeze.yaml. Wybór operacyjny gamma=0/gain=0, nie CI ani unikalna identyfikacja. RMSE valid 241–418 s i zaniżone ogony jawnie przekazane do M4.
- Następne: M4 baseline’y, ablacje i ocena OOS oraz N batch korytarza; heldout 6 odblokowane dopiero przez lol_frozen. 704 traktowana także jako odłożona linia porównawcza, przeniesiona do batcha 3 N. Tor U pozostaje równoległy. Szczegóły i ograniczenia w WYNIKI_M3.md.

Szczegóły liczb — `data/processed/week_report/report.txt`.

## Decyzja wykonawcza M5 #33 - C4 (31.10.2026)

Pełny skan zapasu wykonujemy jako osobny kontekst C4: rzeczywisty plan C2, stałe źródłowe kursy i przyrosty tła C3, minimum jazdy 1 s, N=30/dzień, rezerwy 0,25-2 i A=0/60/120/300/600 s. Historyczne m*L przy niezmienionym rozkładzie oraz wariant infrastrukturalnego szoku C2 pozostają oddzielne. Uzasadnienie: pierwotny smoke naruszał chronologię, a przesuwanie kursów zmieniało ekspozycję i porę wymuszeń. [Protokół](experiments/M5_33_PELNY_C4.md), [pełne wyniki](results/M5_33_PELNY_C4.md).

Pytanie o próg nie wymaga pozytywnego potwierdzenia przejścia fazowego. Raport rozdziela największą zmianę na skończonej siatce od empirycznego wygaszenia, dopuszcza wynik >2 i pokazuje warunkową niepewność. Kontrola m=1 normalizuje zbyt krótkie przerwy; nie określamy na tej podstawie bezpieczeństwa rzeczywistych zapasów ZTP ani optymalnej oferty. Rejestr bez refitu/promocji, modele grupowe city jawne, koszt przesunięć planu obowiązuje. Zakres obliczeniowy #33 ukończony; #34/#35 pozostają oddzielnymi zadaniami.

## Decyzja wykonawcza M5 #34 - kaskady (01.11.2026)

Źródła losujemy jednostajnie po kursach mających odcinek w oknie kontroli [07:00,19:00), następnie po jednym kwalifikowanym odcinku kursu; unikamy nadawania większej wagi długim trasom. Panele city/network27 są odrębne, po 100 źródeł każdego z trzech dni, wspólne między rezerwami 0,25/1/2 i 30 replikacjami. Reużywamy wymuszeń C4, pojedynczy szok +300 s nie trafia innych autobusów współdzielących odcinek. Nie zmieniamy parametrów ani rejestru.

Kaskada obejmuje dostępną ścieżkę obiegu, bez ucięcia o 23:00. Koniec historii z nadal dodatnim efektem jest oznaczony; nie traktujemy go jako dowodu naturalnego wygaszenia. Ogon od S=5 porównujemy opisowo z geometrycznym odpowiednikiem wykładniczego z pojemnością H; zbyt małe wsparcie daje brak fitu. Nie interpretujemy prostej log-log ani odchylenia od referencji jako prawa potęgowego. Źródła i tło powtarzają się, więc CI wymagają skrzyżowanego bootstrapu z parowaniem rezerw. [Protokół](experiments/M5_34_PROTOKOL.md), [pełne wyniki](results/M5_34_KASKADY.md). Zakres #34 ukończony; #35 pozostaje osobną analizą SimPy.

## Decyzja wykonawcza M5 #35 - chronologiczne interakcje (02.11.2026)

Interakcje badamy w osobnym silniku SimPy z rzeczywistym zegarem, pełnym postojem, minimum jazdy 1 s i dostępnością pojazdu; gamma=0 ma odtwarzać chronologiczny C1 do 1e-6 s. Historyczny silnik M3 i zamrożone modele pozostają zachowane. Korytarz sześciu linii oraz osobna najczęstsza rozkładowo 179, oba gamma_scope, siatka 0-0.5, trzy dni i N=30/dzień, bez fitu lub promocji.

Smoke ujawnił eksplozję sprzężenia i brak dokładności zegara przy ogromnych wartościach. Jawna inżynierska domena opóźnienia do 86400 s odrzuca całą realizację bez obcinania zegara; odrzucone przypadki pozostają w mianowniku. Nawet jedno odrzucenie blokuje średnie/CI odstępów dla całego wariantu, a osobno raportujemy częstość przekroczenia. To nie jest krytyczny próg ruchu. Kohorty dobieramy według planu, z minimum 5 przyjazdów na linię/kierunek/przystanek/dwugodzinny przedział, aby objąć wszystkie sześć linii. Rewizje po diagnostyce smoke zapisano w [protokole](experiments/M5_35_PROTOKOL.md).

Pełna analiza daje wzrost nieregularności przy małej gamma, ale brak podstaw do realistycznej granicy spontanicznego zbijania. [Wyniki i ograniczenia](results/M5_35_ZBIJANIE.md). [Zbiór punktów do materiału na spotkanie](materialy/PUNKTY_DO_SPOTKANIA.md) łączy #33-#35 i schematyczny pokaz z Pythona, częściowo realizując #36. Nie zastępuje aktualizacji city-wide, rozszerzenia Unity ani eksperymentu nowej linii #75. M5 ma ukończone analizy #33-#35; końcowa synteza interwencji i kosztów pozostaje jawnie w narracji kamienia milowego.

## Synteza M5 i przejście do S6 - 05.11.2026

Ukończono [syntezę efektów, kosztów i ograniczeń](results/M5_SYNTEZA.md), zamykając opisową checklistę narracji M5. Nie wybieramy jednej „najlepszej” interwencji z odrębnych modeli i miar. Podajemy wynik względem własnej kontroli, właściwy zakres przestrzenny oraz koszt w jego rzeczywistych jednostkach; historyczna wrażliwość algebraicznego zapasu nie oznacza wykonalnego rozkładu. Kontrola przebudowy obiegów S3, osobne reference/candidate S4/S5 i domena chronologicznych analiz pozostają jawne. Nie wykonano nowego fitu, symulacji ani promocji modelu.

[Zbiór punktów do późniejszego materiału](materialy/PUNKTY_DO_SPOTKANIA.md) rozszerzono o kompromisy efekt-koszt, bez ustalania czasu lub kolejności wystąpienia. Następny krok to projekt hipotetycznej nowej linii S6 (#75): cel relacji, trasa, przeniesienie parametrów i trzy warianty oferty z wykonalnymi obiegami przy podobnym budżecie. Synteza wymienia wymagania przenoszone do S6; nie ustala jeszcze konkretnej trasy, częstotliwości ani nie zastępuje osobnego protokołu tego eksperymentu.

## S6 - rozpoznanie trasy przez Miasteczko AGH i Arenę (05.11.2026)

Na prośbę użytkownika audyt obejmuje dwa warianty: Bronowice Małe przez Miasteczko Studenckie AGH do TAURON Areny oraz przedłużenie do Czyżyn Dworca. Miasteczko i Arena są wymaganymi punktami obsługi, nie z góry narzuconymi końcami linii. [Audyt](audits/S6_MIASTECZKO_ARENA.md) wykorzystuje historyczne sieci 06/08/14.10 i pięć dni calib, bez fitu lub symulacji.

Do dalszego projektu rekomendowany jest wariant do Areny na fragmentach 199/124. Planowe szacunki 48-50 i 45-47 min nie są predykcją czasu przejazdu. Brak wsparcia pierwszej krawędzi z Bronowic i zmiana części przebiegu 124 pozostają jawne; potrzeba sprawdzenia terminali i skrętów. Przedłużenie do Czyżyn wymaga rozstrzygnięcia miejsca obsługi Areny i dziennego wsparcia odcinków, zamiast bezpośredniego użycia nocnych dawców. Nie zamrożono trasy, częstotliwości ani budżetu i nie zamknięto #75. Synteza istniejących interwencji jest w osobnym PR #80; audyt nie zmienia jej wyników.

Uzupełnienie decyzji S6 (05.11.2026): użytkownik wybrał Przybyszewskiego - Miasteczko AGH - Arena, po stwierdzeniu przelotowego charakteru wybranych słupków Bronowic. Po 21 przystanków w obu kierunkach, dawcy 139/124. [Zaakceptowany projekt eksperymentu](superpowers/specs/2026-11-05-s6-agh-arena-design.md) zawiera propozycje godzin, częstotliwości, modeli i porównania kosztów. Użytkownik zaakceptował projekt i proponowane ustawienia 05.11.2026; protokół wykonawczy i źródła zostaną zamrożone przed pełnym uruchomieniem.

S6 wykonane obliczeniowo (05.11.2026): [wyniki](results/M5_S6_NOWA_LINIA.md), 90 sparowanych jednostek dzień/replikacja i 1170 logicznych realizacji. Podstawowa oferta co 15 min: 96 kursów, 7 bloków i 82,3917 dodatkowych zajętych pojazdogodzin/dzień; alternatywa wzmacniająca 139/124 kosztuje 82,8583 h. Oryginalne trajektorie zachowane, wznowienie bez zmian 580 plików. Dalsza ocena uruchomienia realnej linii wymaga popytu, przesiadek i kontroli ulic/terminali; Publikacja zatwierdzona przez użytkownika: [PR #81](https://github.com/Kapek432/Symulacja-sieci-autobusowej-Krakowa/pull/81) do main, powiązany z #75.

## Dalsze rozwinięcia S6 - zakres przyjęty 05.11.2026

Użytkownik wybrał wszystkie trzy rozwinięcia: [#82 - audyt ulic i terminali](https://github.com/Kapek432/Symulacja-sieci-autobusowej-Krakowa/issues/82), [#83 - czas podróży z autobusami, tramwajami, dojściami i przesiadkami](https://github.com/Kapek432/Symulacja-sieci-autobusowej-Krakowa/issues/83) oraz [#84 - pokaz hipotetycznej linii w Unity](https://github.com/Kapek432/Symulacja-sieci-autobusowej-Krakowa/issues/84). Porównanie pasażerskie obejmuje kontrolowane podróże, bez modelu liczby pasażerów i zapełnienia. [Zakres, zależności i braki danych](experiments/S6_ROZWINIECIA.md). Najpierw audyt geometrii i źródeł tramwajowych, następnie porównanie podróży i pokaz tej samej wersji trasy. Zadania są otwarte, przypisane do Kapek432, bez terminów. Decyzją użytkownika rozwinięcia zbieramy razem z bazowym S6 na gałęzi feature/75-new-line-audit w istniejącym roboczym PR #81; do odbioru końcowego przejdzie po zakończeniu uzgodnionego zakresu.

Stan #82 (05.11.2026): [audyt danych ulic i terminali](audits/S6_ULICE_I_TERMINALE.md) wykonany z mapami i eksportem geometrii. Wykryto konflikt łamanej GTFS z kierunkiem małego ronda oraz brak potwierdzenia miejsca postoju przy Arenie (szczyt planowej obecności 3 pojazdy zamiast 2). Osobny kandydat korekty nie zmienia zamrożonego S6. Przejezdność operacyjna i pełne ograniczenia pozostają do potwierdzenia; tunel i masę na Warszawskiej użytkownik zaakceptował dla projektu w późniejszej decyzji z 05.11.2026.

Uzupełnienie #82: oficjalny komunikat MPK potwierdza trasę dawcy 124 przez tunel, a lokalna kontrola OSM potwierdza łączność i kierunki kandydata korekty ronda. Wykryto konflikt identyfikacji słupka Dworzec Główny Wschód (GTFS powrotu: 82; komunikat: 02). Przed porównaniem podróży i pokazem należy rozstrzygnąć ten punkt; zamrożonego S6 nie podmieniono. Szczegóły i dowody w [audycie](audits/S6_ULICE_I_TERMINALE.md).

Decyzja użytkownika #82 (05.11.2026): tunel mieści autobus, masa na Warszawskiej nie stanowi problemu. Przyjmujemy oba punkty jako zaakceptowane dla rozpatrywanego S6 na podstawie deklaracji użytkownika; nie blokują dalszej pracy projektowej. Pozostałe otwarte punkty audytu zachowują swój status.

Odbiór danych #82 do przeglądu: [audyt](audits/S6_ULICE_I_TERMINALE.md) obejmuje 20 wieloodcinkowych relacji i porównanie postojów trzech ofert. Wersja s6-street-v2-audit przekazuje korektę ronda bez zmiany S6-v1. Rzadsza oferta nie usuwa szczytu trzech oczekujących pojazdów; przed deklaracją operacyjnej wykonalności potrzebne jest miejsce postoju lub przeprojektowanie obiegów. Screen użytkownika pokazuje Dworzec 01, ale nie rozstrzyga historycznej równoważności kodu 82.

#83 rozpoczęte: [rozpoznanie źródeł](audits/S83_ZRODLA_ROZKLADOW.md) potwierdza historyczne T dla 08 i 14.10. Użytkownik zachowuje okres S6 i wybiera relację Miasteczko AGH-Arena oraz kontrole Przybyszewskiego-Arena i Plac Inwalidów-Arena, oba kierunki. [Projekt porównania](superpowers/specs/2026-11-05-s83-travel-times-design.md) po przeglądzie, przed akceptacją i implementacją; T dla 06.10, M i dojścia wymagają uzupełnienia.

## Końcowe zamrożenie i przeliczenie wyników - plan 16.11.2026

Przygotowano [plan wykonawczy do #92](superpowers/plans/2026-11-16-final-data-freeze.md). Obejmuje synchronizację i kontrolę źródeł, zatwierdzenie daty granicznej oraz rozłącznych CALIB/SELECT/TEST, ponowne dopasowanie całej hierarchii i modeli odniesienia, zamrożenie prognoz przestrzennych przed fitami lokalnymi, wspólną końcową ocenę, powtórzenie scenariuszy pozostających w sprawozdaniu i aktualizację eksportów Unity. Przeliczenia nie zostały uruchomione; konkretne daty i politykę kalibracji trzeba zatwierdzić przed końcowym testem. Liczba linii z parametrami wynika z nowej próby, a parametry 301 mają wejść do tego samego końcowego rejestru.
