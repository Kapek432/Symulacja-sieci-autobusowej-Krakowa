# M7 — Raport, odtwarzalność, oddanie

**Najpóźniej:** 31.12.2026  
**Tor:** wszyscy  
**Wymaga:** artefakty M3–M6; draft rozdziałów dane / model / weryfikacja / kalibracja powstaje w M4 H — tutaj tylko uzupełnienie i redakcja

## Cel

Oddawalny pakiet: raport końcowy, repo odtwarzalne, prezentacja / FAQ. Bez dopisywania nowych feature’ów — tylko domknięcie i poprawki.

## Wyjście

- Sprawozdanie PDF generowane z LaTeX według dostarczonego wzorca AGH SSD: [`../templates/agh-ssd/report.tex`](<../templates/agh-ssd/report.tex>) (issue #46).
- `README.md` z instrukcją end-to-end
- Zamrożona konfiguracja runów (YAML + seed + wersje)
- Slajdy lub konspekt prezentacji
- (Opcjonalnie) nagranie 2–3 min Unity demo

## Kolejność

Draft M4 (20.10.2026): `docs/raport/main.tex`, osiem rozdziałów, dane/model/ weryfikacja/kalibracja i dostępne wyniki. Kompilacja i kontrola PDF wykonane; liczby oraz figury generuje `krakbus.validation.latex_export` ze zweryfikowanego raportu. Poniższe punkty dotyczą końcowej redakcji M7, obejmującej również M5–M6.

### A. Raport — szkielet treści

- [x] Zachowany wzorzec AGH SSD: źródła, styl, parametry i referencyjny PDF. Docelowy raport zachowuje osiem rozdziałów: cel i zakres, charakterystyka problemu, dane porównawcze, model formalny, realizacja praktyczna, rezultaty symulacji, dyskusja wyników, podsumowanie; poniższe tematy umieszczamy jako podrozdziały tej struktury.
- [x] Cel i cztery pytania badawcze w [sprawozdaniu](../raport/main.tex) i [planie badawczym](../raport/PLAN_BADAWCZY.md).
- [x] Dodano sekcję „Wkład autorów” w podsumowaniu [sprawozdania](../raport/main.pdf) (#46).
- [x] Uzasadnienie biznesowe i wnioski do dotychczasowych wyników (#106). Przed wynikami opisano, jaką decyzję może wspierać badanie. Po wynikach podano odpowiedzi na pytania praktyczne wraz z ich uzasadnieniem, kosztami i zakresem zastosowania. Wnioski do przyszłych eksperymentów powstaną po ich wykonaniu.
- [x] Rozpoznano połączenie Borek Fałęcki - Libertów - Czerwone Maki P+R (#107). [Audyt rozkładu, wstępne czasy podróży i warianty](../results/LIBERTOW_ROZEZNANIE.md).
- [x] Przetestowano próbne rozkłady nowej linii i dodatkowych kursów 235 przy dwóch autobusach w obu wariantach (#107). [Pilotaż planowy](../results/LIBERTOW_ROZEZNANIE.md#pilotaż-trzech-ofert).
- [x] Porównano warianty Libertowa z opóźnieniami w DES. Sprawdzono wykonalność planowych przesiadek oraz wpływ szerszej oferty autobusowej MPK w głównych relacjach (#107). [Pilotaż DES](../results/LIBERTOW_ROZEZNANIE.md#pilotaż-z-opóźnieniami-des).
- [x] Sprawdzono przesunięcia dodatkowych kursów 235 przy stałym koszcie oraz wyznaczono na mapie przebieg do sprawdzenia w Korabnikach (#107). [Zgranie 235 i przejazd przez Korabniki](../results/LIBERTOW_ROZEZNANIE.md#czy-lepsze-zgranie-235-z-przesiadkami-wystarczy).
- [x] Porównano nową linię przez Libertów z dodatkową ofertą 235. [Sprawozdanie](../raport/main.pdf) przedstawia czasy podróży, różne cele obu ofert i ograniczenia wdrożenia (#107, #106).
- [x] Dodano scenę Unity dla proponowanej linii przez Libertów z dwoma przebiegami DES. [Uruchomienie i pochodzenie danych](../unity/UNITY_LIBERTOW.md).
- [x] Sprawdzono dojścia i porównano planowe warianty Górka Narodowa - Park Wodny - Czyżyny, w tym zgranie przesiadki i koszt wydłużenia trasy (#107). [Pilotaż i wnioski](../results/GORKA_NARODOWA_ROZEZNANIE.md).
- [x] Porównano wpływ opóźnień na czasy podróży i przesiadki przy Rondzie Barei. Sprawdzono dwie wersje parametrów DES dla nowej linii (#107). [Wyniki symulacji](../results/GORKA_NARODOWA_ROZEZNANIE.md#porównanie-po-uwzględnieniu-opóźnień-w-des).
- [x] Sprawdzono wpływ minut odjazdów na podróże z Górki Narodowej. Dodano mapę, wykres i wnioski o użyciu dwóch lub trzech autobusów do [sprawozdania](../raport/main.pdf) (#107, #106).
- [x] Sprawdzono źródło pomysłu dowozu do Krakowa Płaszowa i ofertę w zamrożonych rozkładach. Wybrano 143 do pierwszego porównania (#107). [Rozeznanie](../results/PLASZOW_ROZEZNANIE.md).
- [x] Zidentyfikowano istniejącą pętlę Dworzec Płaszów 01, oszacowano dojścia i porównano podjazdy 143 z osobnym dowozem z Kokotowa dla przesiadek na SKA1 w Płaszowie (#107). [Pilotaż planowy](../results/PLASZOW_ROZEZNANIE.md#pilotaż-planowy-z-kabla).
- [x] Sprawdzono dowóz do Płaszowa z dalszych punktów i porównano z dojściem do bliższych stacji. Wynik i wnioski o czasie podróży, dojściu i nakładzie taboru trafiły do [sprawozdania](../raport/main.pdf) (#107, #106). Potwierdzenie dojść i przejazdu na miejscu pozostaje warunkiem oceny wdrożenia.
- [x] Porównano trzy pomysły na eksperyment operacyjny i wykonano pilotaż przesunięcia istniejącego zapasu na 301. Wyniki i wniosek dla organizatora dodano do [sprawozdania](../raport/main.pdf). [Protokół i wyniki regularności przy tej samej flocie](../results/REGULARNOSC_301.md) (#108, #37, #106).
- [x] Po przeglądzie wniosków rozdzielono oba eksperymenty 301, doprecyzowano warunki użycia rezerwy i decyzję dla Płaszowa oraz ujednolicono próbę GPS na wykresie i w opisie [sprawozdania](../raport/main.pdf) (#106, #37).
- [x] Opisano panel walidacji w rozdziale „Realizacja praktyczna” (#110). Dodano sposób interpretacji i agregacji wyników, mapę trasy, dwa zrzuty oraz odnośnik do instrukcji.
- [x] Dodano zakładkę Eksperymenty z sześcioma przypadkami, źródłami pomysłów oraz dwoma zrzutami w [sprawozdaniu](../raport/main.pdf). [Uruchomienie i przykładowy pokaz](../../apps/panel-walidacji/README.md#eksperymenty).
- [x] Dodano do zakładki Eksperymenty porównanie podjazdu 143 pod dworzec Kraków Płaszów z osobnym dowozem z Kokotowa (#107).
- [x] Wpisano wyniki studium linii do Areny, eksperymentu na sześciu odcinkach i oceny dokładności całej sieci dla pięciu wskazanych dób. Dalsze analizy pozostają oznaczone w sprawozdaniu.
- [x] Analiza zapasu na pętli na trzech dobach GPS, czułość na wyłączenie linii 704 oraz porównanie GPS z pełnym DES i wariantem z rozciętymi obiegami na sześciu liniach. Wyniki i oba wykresy w sprawozdaniu. [Metoda i odtworzenie](../results/ZAPAS_NA_PETLI.md).
- [x] Zbadano skutki zakłóceń o 2, 5 i 10 min na sześciu odcinkach w trzech dobach oraz sprawdzono dwa rankingi podatności. Wyniki i ograniczenia wpisano do sprawozdania. [Metoda i odtworzenie](../results/WRAZLIWOSC_NA_ZAKLOCENIA.md).
- [x] Porównano pełny DES i wariant bez wspólnego składnika na pięciu odłożonych dobach. Osobno oceniono korelacje czterech par linii i błędy przyjazdów w sieci. [Metoda i odtworzenie](../results/WSPOLNE_ZAKLOCENIA_DES.md).
- [x] Porównano czasy przyjazdów w rozkładzie i dwóch wariantach DES na pięciu odłożonych dobach. W sprawozdaniu zestawiono MAE, błąd ze znakiem i duże odchylenia od planu. [Wyniki](../results/DOKLADNOSC_DES_WZGLEDEM_ROZKLADU.md).
- [ ] Dane: GTFS + GTFS-RT, okres, luki, match wersji rozkładu (feed kroczący, reguła z `gtfs_versions.py`), dni specjalne
- [ ] Model: opis ODD-like (encje, procesy, skala, wejścia/wyjścia, stochastyka), struktura przestrzenna `u`
- [ ] Weryfikacja (testy M2, test równoważności szybkiej ścieżki z SimPy)
- [ ] Kalibracja (S, metoda, γ, hierarchia global → grupa → linia, `u` z korytarza, **per linia / coverage całej sieci**)
- [ ] Walidacja (OOS dni, leave-line-out, ablacje, baseline’y) — „z konstrukcji” vs nietrywialne; metryki sieciowe; jawnie: fit per linia ≠ walidacja
- [ ] Scenariusze (korytarz + warianty city) + wrażliwość warunkowych
- [x] Opis odtwarzania GPS i DES w Unity w rozdziale „Realizacja praktyczna”, z wyjaśnieniem liczników i [listą scen do pokazu](../unity/UNITY_PRESENTATION.md#sceny-do-pokazu).
- [ ] Ograniczenia (γ≈0, okres danych i liczba wersji rozkładu, S4/S5, low_n pooling, perf city-wide, warunek brzegowy łańcuchów międzyliniowych, założona struktura przestrzenna `u`)
- [ ] Wnioski — odpowiedzi 1:1 na pytania badawcze

### B. Odtwarzalność

- [x] Obszerny [przewodnik matematyczny](../model/MATEMATYKA_PROJEKTU.md) od podstaw: dane, model i jego warianty, kalibracja, badania wrażliwości, walidacja, scenariusze, geometria i ograniczenia, z przykładami liczbowymi oraz odnośnikami do kodu (29.10.2026). Materiał pomocniczy, bez oznaczania raportu końcowego jako zakończonego.
- [x] Dokumentacja produkcyjnego Pythona w stylu Google, komentarze do wzorów i jednostek oraz aktualne odnośniki do implementacji w konspekcie; Google-style sprawdzany przez Ruff (26.10.2026).
- [x] [README dla nowej osoby](../../README.md#szybki-start-bez-pobierania-danych) opisuje start panelu, przykład DES, Unity i PDF oraz prowadzi do instrukcji kalibracji, scenariuszy i eksportów (#38).
- [x] Publiczna weryfikacja i publikacja z zamrożonych artefaktów mają wspólne narzędzie `tools/reproduce_final.py`. W czystej kopii sprawdzono instalację, publiczną kontrolę plików, panel, małą próbę DES i kompilację PDF.
- [x] Instrukcja używa `uv sync --frozen` i `npm ci` z wersjami zależności zapisanymi w repozytorium.
- [x] [Dostęp do archiwum](../../README.md#dostęp-do-archiwum-danych) opisuje prośbę o dostęp, układ surowych danych i osobne artefakty do pełnego odtworzenia. Przykład 179 zweryfikowano od surowych danych po wykres (#38).

### C. Prezentacja

- [x] [Lokalny panel walidacji](../../apps/panel-walidacji/README.md) do porównania sześciu modeli na zamrożonym TEST według linii, rodzaju dnia i doby, z mapą rozkładowej trasy wybranej linii.

- [ ] Konspekt: problem → dane → model → kalibracja per linia / cała sieć → walidacja → scenariusze → Unity
- [ ] FAQ przygotowane:
  - Dlaczego to nie „rozkład + szum”?
  - Jak skalibrowaliście **wszystkie** linie (job per route, pooling low_n)?
  - Skoro wszystkie linie są skalibrowane, gdzie jest walidacja na liniach spoza kalibracji? (leave-line-out zamrożony przed fitem)
  - Skąd wiecie, że `u` to zakłócenie wspólne, a nie dryf linii? (wspólna kalibracja na korytarzu, ablacja bez `u`)
  - Co z γ / zbijaniem?
  - Czy łańcuchy mają efekt przy dużym zapasie?
  - Co jest założeniem w scenariuszach warunkowych?
  - Jak krótki okres danych i perf city-wide ograniczają wnioski?
- [ ] Próbna prezentacja wewnątrz zespołu (timer)

### D. Freeze

- [ ] Tag / commit „submission” (gdy będziecie gotowi commitować)
- [ ] Lista ścieżek do figurek i demo Unity
- [x] Krótki opis tematu i drzewo katalogów w [głównym README](../../README.md).
- [x] Uporządkować katalogi narzędzi, połączyć instrukcje eksportu Unity i sprawdzić, czy nowe ścieżki pozwalają odtworzyć opublikowane tabele i wykresy.

## Definition of Done

- Raport kompletny względem szkieletu A.
- Obca osoba z README odpala przynajmniej: zbudowanie zdarzeń **albo** wczytanie processed + jeden run sim + otwarcie 1 wykresu / Unity sample.
- Zespół przećwiczył odpowiedzi na FAQ.

## Pułapki

- Nie otwierać nowych epików feature po 20.12.
- Nie wkładać surowego `raw_A` do publicznego archiwum oddania bez świadomej decyzji licencyjnej — processed + opis pozyskania zwykle wystarczy.

## Przygotowanie spotkania — 24.10.2026

- [x] Konspekt najbliższego spotkania 24.10, sześć odpowiedzi FAQ i lokalny film pomocniczy 16 s; częściowy zakres #39, [materiały](../meetings/2026-10-30/KONSPEKT.md). Próba zespołowa z timerem i finalna prezentacja pozostają otwarte.

- [x] Uzgodniony z użytkownikiem główny materiał Markdown na 30.10: 10 minut pokazu, dokładniejsza metoda dopasowania, najpierw całe miasto, następnie GPS/DES 179, bez scenariusza zakłóceń; [konspekt](../meetings/2026-10-30/KONSPEKT.md). Wyniki nowej kalibracji pozostają do uzupełnienia.

- [x] Osobny [materiał dla prowadzącego na 30.10](../meetings/2026-10-30/README.md), z zachowanym wewnętrznym konspektem; bez instrukcji prezentera, z jawnymi polami wyników do uzupełnienia.

- [x] Uporządkowana dokumentacja: [główny indeks](../README.md), kategorie model/wyniki/dane/Unity, osobny folder spotkania i wzorce; odwołania sprawdzone po przenosinach (25.10.2026).

- [x] Materiał dla prowadzącego i wewnętrzny konspekt na 30.10 zaktualizowane po zakończeniu dopasowania, diagnozy i kontroli technicznej 28.10: daty, parametry, wykres, niepełna walidacja, mieszane wyniki i osobna scena `BusReplayComparison179Calibrated`. Próba prezentera z timerem nadal pozostaje otwarta.

## Końcowa seria wyników - #92

- [x] Przygotować plan zamrożenia i ponownych obliczeń, z listą fitów, scenariuszy i bramek odbioru.
- [x] Zsynchronizować źródła, zatwierdzić datę graniczną i rozłączny podział CALIB/SELECT/TEST. Użytkownik zamknął zbiór: T=14.11; [rzeczywiste kohorty i ograniczenia](../data/FINAL_ZAMROZENIE.md).
- [ ] Przygotować parametryzowaną ścieżkę obliczeń i zamrozić dane, konfiguracje oraz kod. Zaimplementowano uruchamianie przygotowania źródeł, kohort i treningu, wspólnego fitu, kontroli interakcji i fitu grup; pozostałe etapy ścieżki końcowej pozostają do dodania. Wyniki obliczeń są rozliczane osobno poniżej.
- [x] Ponownie dopasować warstwy wspólną, grupową i lokalne, AR i model empiryczny; zachować niezależną ocenę przestrzenną. Zamrożono kwalifikację 155 linii do fitów lokalnych i 7 do fallbacku grupowego; nie jest to liczba wykonanych fitów. Ukończono wspólne 2x256, kontrolę interakcji i grupy 2x96; zamrożono warstwy wspólną i grupową oraz prognozy przestrzenne 20x30. Ukończono lokalne 2x64 i zaakceptowano wszystkie 155 modeli, w tym ponowienia 290/608 po korekcie punktu startowego. AR i model empiryczny są dopasowane. Ukończono [niezależną ocenę przestrzenną](../results/FINAL_TRANSFER_LINII.md), z tym samym bankiem startów dla transferu i prognoz lokalnych. Rozrzut parametrów pozostaje jawnym ograniczeniem.
- [x] Opracować [wyniki propagacji GPS](../results/FINAL_PROPAGACJA_GPS.md) dla CALIB i sprawdzić porównanie sześciu wariantów na wspólnej próbce przyjazdów.
- [x] Przygotować wznawialne porównanie dla dziewięciu zwykłych dób SELECT i sprawdzić je w pełnej sieci na CALIB. Audyt rozkładu sprawdził ekspozycję odcinków, przerwy 301 i ofertę rezerwy. [Polecenia i kryterium wyboru](../data/FINAL_ZAMROZENIE.md#uruchomienie-porównania-na-select).
- [x] Wybrać i zamrozić końcowy model na CALIB/SELECT. Pełny DES wybrano według średniego dobowego RMSE średniej prognozy na dziewięciu dobach SELECT.
- [x] Wykonać końcowy TEST. Ukończono pięć zwykłych i trzy nietypowe doby z wyborem i modelami utrwalonymi przed oceną. [Raport, wyniki i ograniczenia](../results/FINAL_TEST_MODELI.md).
- [x] Powtórzyć scenariusze pozostające jako końcowe wyniki; jawnie wydzielić studia historyczne. Uruchomiono końcowe sześć lokalizacji z dawkami 2/5/10 min oraz zapas 0/2/5/8 min na 301: pięć zwykłych dób TEST, po 30 sparowanych powtórzeń. Ukończono i opublikowano [przerwy 301](../results/FINAL_PRZERWY_301.md), w tym zmianę rzeczywistego przyjazdu oraz koszt zajętości pojazdów. Ukończono i sprawdzono [autobus rezerwowy](../results/FINAL_AUTOBUS_REZERWOWY.md): 150 symulacji incydentu, 1350 ocen oferty, dwie reguły i reakcje 2/5/10 min. Dla linii do Areny zaliczono smoke 5x1x13: zerowa różnica trajektorii oryginałów, poprawna chronologia i dopasowanie kosztu. Ukończono i sprawdzono [pełną serię Areny](../results/FINAL_LINIA_ARENA.md): 1950 przebiegów, poprawna chronologia i identyczne trajektorie oryginałów. Ukończono i zweryfikowano [sześć lokalizacji zakłóceń](../results/FINAL_ZAKLOCENIA.md): 150 par doba/seed, komplet 2700 interwencji z trzema dawkami. Pozostałe analizy, aktualizacja dokumentu i eksporty Unity pozostają otwarte.
- [ ] Odświeżyć raport, agregaty, wykresy i sceny Unity oraz zweryfikować odtwarzalność.
- [x] Domknąć rozszerzenie TEST o 15-19 listopada. Przeliczono ocenę modeli, diagnostyki i scenariusze, a wyniki uwzględniono w [sprawozdaniu](../raport/main.tex), [indeksie wyników](../results/FINAL_WYNIKI.md) i [materiale na spotkanie](../meetings/spotkanie-2/README.md).

- [x] Opracować [diagnostykę historii i granic](../results/FINAL_DIAGNOSTYKA_DOPASOWANIA.md): 310 restartów, 155 modeli, zakresy liniowe i logarytmiczne, jawne ograniczenia budżetu i identyfikacji. Parametry pozostają bez zmian.

- [x] Porównać [rankingi podatności](../results/FINAL_RANKINGI_PODATNOSCI.md) z końcowymi efektami sześciu lokalizacji i trzech dawek. Stałe rankingi oraz retrospektywny charakter przeliczenia są jawnie opisane; nie dopasowano wzoru do wyników.

- [x] Sprawdzić [stabilność Monte Carlo i ogony](../results/FINAL_STABILNOSC_MC.md): 3090 przebiegów na trzech dobach CALIB, po 1000 dodatkowych seedów, 10 wybranych linii, wspólne wsparcie GPS i jawne ograniczenia referencji. Bez zmiany głównego TEST.

- [x] Opracować [rozkłady opóźnień](../results/FINAL_ROZKLADY_OPOZNIEN.md) ośmiu dób końcowego TEST: mediana, P90/P99, spóźnienia ponad 5/10 minut i przyjazdy przed czasem. Ukończono sześć modeli i 30 seedów, potwierdzono zgodność wszystkich metryk z głównym TEST; rozkład realizacji i średniej prognozy pozostają oddzielne.

- [x] Opracować [współzmienność przyrostów na wspólnych odcinkach](../results/FINAL_WSPOLNE_ODCINKI.md): 390 par CALIB, osiem dób TEST x 30 seedów pełnego DES/no_u, kontrola stałych poziomów i składu par. Publikacja zweryfikowana, z jawnym ograniczeniem zbyt silnej korelacji pełnego DES.

- [x] Uzupełnić [empiryczną propagację GPS na TEST](../results/FINAL_PROPAGACJA_TEST.md): osiem dób, zgodność pojazdu i następstwa, 704 po obu stronach pary, przedziały bootstrapu dni i jawne małe próby. Nie jest to jeszcze ocena warunkowej propagacji DES.

- [x] Ukończyć [audyt chronologii i źródeł GPS](../results/FINAL_AUDYT_CHRONOLOGII.md) na 40 przyjętych dobach, z niepewnością czasu, przecięciem wsparcia CALIB i 18 dowodami źródłowymi. Oddzielna ocena wrażliwości modeli nadal trwa.

- [x] Ukończyć [szczegółowe porównanie sześciu modeli](../results/FINAL_POROWNANIE_SZCZEGOLOWE.md): 160 linii, godziny, kierunki i części kursu, cztery wspólne maski jakości oraz bootstrap dni. Osiem dób odtwarza główny TEST; 1047 testów zaliczonych.

- [x] Zastąpić pilotażowe liczby w sprawozdaniu i istniejącym materiale spotkania końcową serią: [indeks](../results/FINAL_WYNIKI.md), sześć modeli, jakość GPS, mechanizmy i scenariusze. Zachować oddzielne historyczne podróże do Areny i jawne braki. Kompilacja i kontrola PDF wykonane; eksporty Unity pozostają otwarte.

- [x] Odświeżyć i sprawdzić końcowe paczki miasta/179/incydentu/Areny/rezerwy w Unity: [instrukcja](../unity/UNITY_FINAL.md), manifesty i dowody Play, 255 EditMode oraz 1050 Python. Pozostałe punkty odtwarzalności i finalnej redakcji są rozliczane oddzielnie.

- [x] Domknąć przegląd czterech końcowych etapów: rozdział eksperymentów w metadanych Unity, publikacja bez mutowania źródeł i odnośniki 179. Po poprawkach 1052 testy Python oraz ponowne przełączenie wszystkich wariantów Areny/rezerwy/incydentu bez błędów.

- [x] Powtórzyć końcowy [audyt liczników, postojów i wspólnych czasów odcinków](../results/FINAL_AUDYT_LICZNIKOW.md): 1758 chwil, pięć kontroli BusFleet i sparowane zdarzenia tej samej doby.

- [x] Dodać wspólne [verify/report i lokalne archiwum](../../README.md#odtworzenie-końcowych-wyników): 15 publikatorów, 81 identycznych tabel i figur, fizyczna izolacja publikacji i kontrola SHA.

- [x] Uzupełnić abstrakt, kontekst literaturowy z [dowodami źródłowymi](../raport/ZRODLA_I_DOWODY.md), rzeczywiste ustawienia zasobów, audyt Unity i wyprowadzenia w dodatku. Niewykonane badania opisano jako dalszą pracę; pozostaje końcowy przegląd autorów.

- [x] Pokazać interfejs Unity w sprawozdaniu i dołączyć film z działającymi scenami. Zrzuty w rozdziale realizacji praktycznej, w tym panorama i zbliżenie modelu MSIP, oraz plik `unity-demo.mp4` w lokalnym komplecie materiałów.

## Przegląd dokumentacji przed spotkaniem 27.11.2026

- [x] Uzgodnić [materiał spotkania](../meetings/spotkanie-3/README.md), [konspekt](../meetings/spotkanie-2/KONSPEKT.md) i indeksy z końcowym TEST: aktualne liczby, wagi metryk i pakiety Unity; odróżnić historyczne podróże do Areny.
- [x] Doprecyzować próbę krótkich odstępów, diagnostykę po TEST i rzeczywisty zakres badania rezerwy; poprawić wniosek RMSE/MAE transferu zgodnie z tabelą źródłową.
- [x] Uzgodnić generator raportu transferu z tabelą wyników i odtworzyć raport wraz z jego sumą kontrolną.
- [ ] Domknąć kontrolę kodu produkcyjnego przy wznawianiu dodatkowego porównania sprzężenia; [ustalenie przeglądu PR #102](../results/FINAL_KROTKIE_ODSTEPY.md#odtwarzanie-i-otwarte-ustalenie-przeglądu).

Próba prezentacji i końcowy przegląd sprawozdania przez autorów pozostają otwarte.
