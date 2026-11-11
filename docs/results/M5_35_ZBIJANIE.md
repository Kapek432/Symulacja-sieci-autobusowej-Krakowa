# M5 #35 - interakcje gamma i zbijanie autobusów

> **Wyniki historyczne DES - trwa przeliczenie.** Liczby z symulacji w tym raporcie powstały przed ujednoliceniem czekania na początku kursu i ponownym dopasowaniem. Nie są jeszcze oceną nowego modelu. Części oparte wyłącznie na GPS lub rozkładzie pozostają niezależne od tej poprawki. [Zakres i stan przeliczeń](PRZELICZENIE_STARTOW_DES.md).

## Wynik do opowiedzenia

W chronologicznym modelu dodatnie sprzężenie odstępów zwiększa nieregularność i częstość bliskich par. Dla izolowanej 179, scope=route, gamma=0.01 zwiększa CV_h z 0,194 do 0,221, a udział odstępów poniżej ćwierci planowej mediany z 0,028% do 0,225%. Silniejsze gamma najczęściej wyprowadzają model poza jawną domenę zastosowania. Nie wykazano jednego realistycznego progu spontanicznego zbijania; nie jest to nowa estymacja gamma z danych ani dowód rzeczywistych korków.

## Zakres i model

[Protokół](../experiments/M5_35_PROTOKOL.md), konfiguracja scenarios.bunching w configs/config.yaml. Korytarz 124/144/169/173/174/179 oraz odrębny panel samej 179, dni 06/08/14.10.2026. 179 wybrana według liczby kursów w rozkładzie przed odczytem efektów: 246/dzień, wobec 96-128 na pozostałych liniach. Gamma=0/0.001/0.01/0.05/0.1/0.25/0.5, scope route/stop, N=30/dzień, wspólne wymuszenia i bank calib. 0-0.1 to zakres poszukiwania M3, nie CI; 0.25/0.5 są eksploracyjne.

Zamrożone źródła historycznego rejestru M4, bez refitu i promocji. Nie używamy nowego kandydata 179 z prezentacji październikowej. Oryginalny rozkład GTFS, bez przesuwania planu C2. Osobny wariant SimPy zachowuje pełen planowy postój, minimum jazdy 1 s, minimum obrotu i dostępność poprzednika. Gamma=0 jest zgodne z C1; historyczny silnik interakcji M3 pozostaje zachowany. W tej wersji zegar fizyczny jest równy planowi plus opóźnienie, bez rozbieżności nominalnego czasu i zegara SimPy.

Reguła gamma dodaje na wychodzącym odcinku gamma razy różnicę opóźnień bieżącego i poprzedniego przyjazdu innego pojazdu. Na przykład gamma=0.01 i błąd odstępu 100 s dodaje 1 s przyrostu. Dodatnia gamma wzmacnia nierówności. To uproszczony mechanizm, bez modelu popytu i wymiany pasażerów. scope=route porównuje tę samą linię i kierunek, scope=stop wszystkie linie obecne na przystanku w panelu. Korytarz nie reprezentuje historii ruchu wszystkich linii Krakowa.

## Co policzono

2520 zaplanowanych przebiegów: 1077 zakończyło się kompletną trajektorią, a 1443 zatrzymano jako outside_model_domain. Odrzucenie oznacza pierwsze opóźnienie ponad 86400 s; nie obcinamy czasu do limitu i nie liczymy metryk z pozostałej części trajektorii. Granica jednej doby jest decyzją inżynierską po technicznym smoke, nie empirycznym progiem ruchowym. Cała siatka ma zapisany wynik albo jawny status.

Pierwotny smoke ujawnił eksplozję dodatniego sprzężenia do zegarów rzędu 1e17 s, przy których zanikają wymagane dokładności czasowe. Kolejny audyt kohort wykazał, że minimum 10 przyjazdów/grupę pomijało pięć linii korytarza; przed pełnym N zmieniono je na 5. Protokół ujawnia rewizje. Techniczne smoke v1-v4 pozostają osobno; v5 potwierdził pełną siatkę, a finalny v6 ma poprawiony kod prezentacji CI. Pierwszy pełny v1 był bramką kontroli raportu; finalny v2 wiąże obliczenia z finalnym kodem prezentacji. Nie mieszamy ich tożsamości ani nie wybieramy replikacji po efektach.

## Stała kohorta i niepewność

Wybór oparty wyłącznie na rozkładzie: wewnętrzne przystanki, planowe przyjazdy [07:00,19:00), grupy linia/kierunek/przystanek/dwugodzinny przedział. Minimum 5 zdarzeń, h0 to mediana dodatnich planowych odstępów grupy. Nie łączymy ofert różnych linii w mierze odstępu. Rzeczywiste przyjazdy tej samej kohorty sortujemy, zachowując krótkie i zerowe odstępy; pary tego samego pojazdu są wykluczone. Liczebności są zapisane. CV_h to średnia grupowych CV ważona liczbą par, z ddof=0, a nie CV mieszaniny wszystkich linii i pór dnia.

Każdego dnia korytarz ma 13654 zdarzenia i 1675 grup: 124 - 1805/258, 144 - 2296/324, 169 - 1294/181, 173 - 2164/306, 174 - 2304/336, 179 - 3791/270. Osobna 179: 3791 zdarzeń i 270 grup. Krótkie grupy mają 5-9 zdarzeń, 179 ma 11-17; CV krótkich grup zależy od liczebności. Porównujemy warianty na tej samej kohorcie, nie twierdzimy, że różnica paneli izoluje skalę sieci.

Przedziały 95% z 1000 bootstrapów całych sparowanych replikacji obejmujących trzy dni, wszystkie gamma i oba panele/zakresy; dni z równą wagą. To CI Monte Carlo warunkowe na modelu i dniach, bez niepewności kalibracji. Powtarzane przystanki i pary nie są traktowane jako niezależne obserwacje. Smoke N=1 nie ma CI. Zera i jedynki częstości w próbie mogą dawać [0;0] lub [1;1]; nie są gwarancją zachowania nowych dni.

## Regularność i bliskie pary

Dla 179, scope=route:

- Gamma=0: CV_h 0,194109, CI [0,192043; 0,196350]; bliskie pary 0,0281%, CI [0,0126%; 0,0477%].
- Gamma=0.001: CV_h 0,196320; bliskie pary 0,0338%. Sparowana zmiana CV +0,002212, CI [0,002122; 0,002299].
- Gamma=0.01: CV_h 0,220744, CI [0,217841; 0,223718]; bliskie pary 0,2253%, CI [0,1685%; 0,2869%]. Sparowana zmiana CV +0,026635, CI [0,025679; 0,027579]; zmiana częstości +0,1972 punktu procentowego, CI [0,1489; 0,2499] pp.

Dla 179, scope=stop, gamma=0.01: CV_h 0,219661, CI [0,216867; 0,222506], bliskie pary 0,2146%, CI [0,1590%; 0,2758%]. Pokazujemy osobne wyniki zakresów; nie przeprowadzono osobnego testu przewagi jednego scope.

Dla korytarza, scope=route: CV_h rośnie z 0,225581 do 0,228707 przy gamma=0.001; sparowana zmiana +0,003126, CI [0,002967; 0,003310]. Bliskie pary rosną z 0,6391% do 0,6911%; zmiana +0,0520 pp, CI [0,0401; 0,0638] pp. scope=stop daje CV_h 0,228320 i częstość 0,6890%. Baseline zawiera już bliskie pary, więc pierwsza dodatnia częstość nie oznacza pojawienia się nowej fazy.

![Regularność, bliskie pary i odrzucenia domeny](../figures/m5/bunching-gamma.png)

Lewy i środkowy wykres mają powiększoną oś gamma i pokazują tylko kompletne warianty z CI. Prawy zachowuje całą siatkę i pokazuje częstość przekroczenia domeny. Szarość oznacza zakres poszukiwania M3, a nie zgodność z danymi ani przedział ufności gamma.

## Granica zastosowania zamiast wymuszonego progu

Przy gamma=0 i 0.001 wszystkie 90 realizacji na panel/scope pozostają w domenie. Przy gamma=0.01 korytarz ma po 2 odrzucone przypadki na 90 dla obu scope (2,22%, bootstrap CI [0%; 5,56%]); 179 nie ma odrzuceń. Dlatego metryki korytarza dla 0.01 są NaN dla całego wariantu, bez średniej z wybranych 88 poprawnych przypadków.

Przy gamma=0.05 odrzucenia obejmują 90/90 dla obu zakresów korytarza i route na 179 oraz 89/90 dla stop na 179 (98,89%, CI [96,67%; 100%]). Przy 0.1/0.25/0.5 wszystkie kombinacje mają 90/90 odrzuceń. Nie nazywamy przejścia od 0.01 do 0.05 krytyczną gamma: siatka jest rzadka, limit jest techniczny, a niestabilność wynika z modelowego sprzężenia i dostępnej doby.

Największe opóźnienie wśród kompletnych realizacji wynosi 56379,62 s, czyli około 15,66 h. Najwyższy udział odcinków na technicznym minimum jazdy w jednej kompletnej realizacji to 5,43%. Nawet brak przekroczenia limitu 24 h nie oznacza realistyczności trajektorii. Warianty dodatnie są scenariuszami wrażliwości; operacyjny model M3 nadal ma gamma=0. Nie zwalidowano empirycznie nowej dodatniej gamma.

## Czas do pierwszej bliskiej pary

Czas liczony od 07:00 do pierwszego późniejszego przyjazdu bliskiej pary w rzeczywistym oknie [07:00,19:00). Jeśli pary nie ma, found=false i ograniczony czas 43200 s. Nie zastępujemy braku zerem i nie interpretujemy średniej ograniczonego czasu jako średniego nieobserwowanego czasu zdarzenia.

Na 179, scope=route, odsetek realizacji ze znalezioną parą wynosi 12,22% przy gamma=0 (CI [5,56%; 18,89%]) i 67,78% przy 0.01 (CI [57,78%; 77,78%]). Średni ograniczony czas spada z 40505,00 do 28224,69 s. Dla korytarza baseline znajduje parę we wszystkich realizacjach; średni ograniczony czas wynosi 2142,04 s, przy gamma=0.001 scope=route 1876,70 s. Nie jest to czas od uruchomienia modelu bez historii.

## Punkty i ilustracje do późniejszego wykorzystania

[Punkty do późniejszego materiału na spotkanie](../materialy/PUNKTY_DO_SPOTKANIA.md) łączy wpływ rezerwy #33, kaskady #34 i interakcje #35. Zawiera wyniki, odnośniki, ograniczenia i ilustracje do wyboru przy późniejszym składaniu finalnego materiału, bez harmonogramu mówienia.

![Marey rozkład i symulacje 179](../figures/m5/bunching-marey.png)

Wybrano przed pełnym N dzień 06.10, rep=0, panel dense, scope=route, gamma=0/0.01/0.05. Po diagnostyce smoke doprecyzowano panele pokazu i ujawniono to w protokole. Wybór kursów opiera się na najczęstszym planowym wzorcu przystanków w oknie 07:00-08:00; remisy rozstrzygane leksykograficznie. To schemat, nie mapa. Gamma=0.05 ma komunikat przekroczenia domeny całej doby; nie zastępujemy go dogodniejszym przykładem. Szczegóły kursów i przystanków są w reports/demo-selection.json.

## Odtworzenie i kontrola

Finalny smoke: data/processed/scenarios/m5-bunching-smoke-v6. Finalny pełny przebieg: data/processed/scenarios/m5-bunching-full-v2. Komendy w [instrukcji scenariuszy](../model/SCENARIUSZE.md#35---interakcje-gamma-i-odstępy-w-simpy). Pełne tabele summary.csv, paired.csv i coverage.csv, wersjonowane partycje inputs/cohort/forcing/wyniki/analysis, raport HTML, wykresy PNG/PDF i GIF. Dane poza Gitem; mały zestaw figur do spotkania w docs/figures/m5.

Wynik 742 testów regresji (102,37 s), Ruff i formatowanie bez uwag; po zmianie wyłącznie prezentacji wykresów ponownie zaliczono 13 testów #35. Testy obejmują zgodność z C1, zgodność z fizycznymi przypadkami historycznego silnika, oba scope, pełny postój i minimum jazdy, wykluczenie własnego pojazdu, bank brzegowy, przekroczenie domeny, krótkie/zerowe odstępy, niezależne porównanie agregacji, sparowany bootstrap oraz odmowę niepełnego raportu. SHA, kompletność finalnych partycji i kontrola wznowienia są zapisane w verification.json finalnego artefaktu.

Zakres analizy #35 wykonany z jawnymi wynikami niedostępności części wariantów, bez deklarowania realistycznego progu. #36 zrealizowano częściowo przez materiał spotkania; pełny zestaw M6, rozszerzenie Unity i hipotetyczna nowa linia #75 pozostają osobnymi zadaniami.

Finalny run SHA: `147a07dec3c110e49baaa81c8cda54db6a0b308f4c7923ad3f0fee0e0b8050e4`. Smoke SHA: `137b2aa84ab37584298e3c3fe93b174132434fdc7f8bc6ff7ada24c9fc1cc300`. Zweryfikowano 278 partycji finalnego pełnego przebiegu i 17 smoke; wznowienie zachowało bez zmiany mtime 1342 istniejące pliki pełnego artefaktu i 206 smoke. 160 hashy plików kodu zgodnych, integralność źródeł i wymuszeń potwierdzona, wszystkie sześć prefiksów rep=0 identyczne ze smoke. Maksymalna różnica gamma=0 względem C1: 2,37e-9 s. Animacja ma 61 klatek; PNG i wybraną klatkę GIF sprawdzono wizualnie.

Po poprawce prezentacji sprawdzono dokładną identyczność 540 tabel samples/audit/groups finalnego v2 i pierwszego pełnego v1, po trzy tabele dla 180 partycji. Jedyna różnica kodu dotyczy bunching_report.py; model, siatka, dane, bank, seedy i konfiguracja nie zmieniły się. Potwierdzenie: presentation-comparison.json. Finalne katalogi zawierają skrypty verify_bunching.py i compare_bunching_versions.py oraz logi wykonania i testów.

Korekta prezentacji z 04.11.2026 usuwa numery zadań z tytułów ilustracji. Aktualne figury odtwarza tools/reports/render_m5_figures.py z historycznych tabel, a docs/figures/m5/sources.json przechowuje odrębną tożsamość prezentacji. Nie zmieniono zapisanych symulacji, tabel, wcześniejszych manifestów ani ich kontroli SHA.
