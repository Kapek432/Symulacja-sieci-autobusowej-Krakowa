# M5/S6 - hipotetyczna linia przez Miasteczko AGH i Arenę

> **Wyniki historyczne DES - trwa przeliczenie.** Liczby z symulacji w tym raporcie powstały przed ujednoliceniem czekania na początku kursu i ponownym dopasowaniem. Nie są jeszcze oceną nowego modelu. Części oparte wyłącznie na GPS lub rozkładzie pozostają niezależne od tej poprawki. [Zakres i stan przeliczeń](PRZELICZENIE_STARTOW_DES.md).

Stan: 05.11.2026. Wynik pełnego eksperymentu dla wybranej przez użytkownika trasy Przybyszewskiego - Miasteczko Studenckie AGH - Arena Al. Pokoju. Po 21 przystanków w obu kierunkach, z fragmentów 139/124. [Protokół](../experiments/M5_S6_PROTOKOL.md), [projekt](../superpowers/specs/2026-11-05-s6-agh-arena-design.md), [audyt kandydatów](../audits/S6_MIASTECZKO_ARENA.md). To predykcja warunkowa, nie propozycja zatwierdzona operacyjnie przez organizatora transportu.

## Zakres i ślad wykonania

Kod zgodny z eksperymentem: commit `2e273f3d`. Artefakt lokalny poza Gitem: `data/processed/scenarios/s6-full-v1`. SHA run.json: `f268192dc236401275117a39b6bff73c0cbad3ad7ad07f566cbd5e110e524b21`. Zgodny poprzedzający smoke: s6-smoke-v2. Dni valid: 06/08/14.10.2026, N=30 sparowanych replikacji/dzień, 90 jednostek dzień/replikacja i 1170 logicznych realizacji oferty/modelu (baseline + 3 wzmocnienia + 9 nowych ofert na jednostkę). Źródła, parametry i kod mają SHA w run.json; wszystkie partycje zweryfikowane. Maksymalna różnica oryginalnych trajektorii: 0 s.

Model: C1, gamma=0 i min_travel_s=1. Nowa linia otrzymuje parametry przeniesione z frequent, z wrażliwością na całe lokalne zestawy 139 i 124; bez nowego fitu i bez promocji rejestru. Oryginalne kursy i bloki są zachowane. Czasy planu pochodzą wyłącznie z calib, geometria jest decyzją projektową według wzorców 14.10. Dwie krawędzie powrotu mają plan tylko 13.10 w calib; nie opisujemy tego jako stabilnego pięciodniowego pokrycia.

## Koszt nowej oferty i kontroli

W trzech dniach audytu wybrane koszty dodatkowych planów są takie same. Rachunek obejmuje zajęcie od pierwszego odjazdu do ostatniego przyjazdu bloku, z przerwami między kursami, bez dojazdów z/do zajezdni i rezerwy poza blokiem. Wzmocnienia dobrano przed wynikami, minimalizując różnicę kosztu w zamrożonej siatce.

- Co 10 min: nowa linia 144 kursów, 10 bloków, szczyt 10 pojazdów i 118.2500 dodatkowych zajętych pojazdogodzin/dzień. Wzmocnienie: 109 kursów, 12 bloków, szczyt 11, 117.4333 h, niedopasowanie 0.691%.
- Co 15 min: nowa linia 96 kursów, 7 bloków, szczyt 7 pojazdów i 82.3917 dodatkowych zajętych pojazdogodzin/dzień. Wzmocnienie: 69 kursów, 9 bloków, szczyt 8, 82.8583 h, niedopasowanie 0.566%.
- Co 20 min: nowa linia 72 kursów, 6 bloków, szczyt 6 pojazdów i 69.9500 dodatkowych zajętych pojazdogodzin/dzień. Wzmocnienie: 56 kursów, 8 bloków, szczyt 7, 71.0583 h, niedopasowanie 1.584%.

Wszystkie 9 par planów spełnia tolerancję 5%, ale nie są to oferty o identycznej liczbie kursów lub pojazdów. Liczba bloków wynika z algorytmu zachłannego, nie jest dowodem matematycznie minimalnej floty.

![Koszt dodatkowej oferty](../figures/s6/koszt-oferty.png)

## Bezpośrednia relacja Miasteczko-Arena

Podstawowy wariant: odjazdy co 15 min, model frequent. Poniższe wartości najpierw uśredniają replikacje w dniu, potem równo ważą trzy dni. Liczebności odnoszą się do odjazdów na źródle relacji, więc opóźnienia i granica 19:00 mogą zmienić liczbę względem planu terminalowego.

- Miasteczko AGH do Areny: baseline ma średnio 0.00 bezpośrednich odjazdów w oknie 7-19; nowa linia 47.98. W nowej oferty wynosi 7.750 min, CV 0.1599, a pokrycie pełnych odstępów 11.815 h. Przy braku baseline nie wyznaczamy różnicy W.
- Arena do Miasteczka AGH: baseline ma średnio 0.00 bezpośrednich odjazdów w oknie 7-19; nowa linia 47.52. W nowej oferty wynosi 7.559 min, CV 0.0808, a pokrycie pełnych odstępów 11.624 h. Przy braku baseline nie wyznaczamy różnicy W.

W = sum(h²)/(2 sum(h)) opisuje oczekiwanie w pokryciu pełnych odstępów. Nie jest dokładną średnią oczekiwania dla wszystkich przyjść przez całe 12 godzin. Brak bezpośredniej oferty pozostaje NaN, nie W=0. Nie wnioskujemy z tego o braku alternatyw tramwajowych lub przesiadkowych.

![Wrażliwość oczekiwania nowej oferty](../figures/s6/oczekiwanie-nowej-linii.png)

## Wspólne podrelacje - porównanie względem baseline

Różnice dla podstawowego odstępu 15 min i modelu frequent. 95% CI z 1000 bootstrapów całych sparowanych replikacji, z równą wagą dni. Ujemna wartość oznacza spadek wskaźnika W. CI opisują losowość replikacji przy stałych dniach i modelach, nie niepewność doboru dni lub transferu parametrów. Różnic efektów dwóch interwencji nie traktujemy automatycznie jako osobnego przetestowanego kontrastu.

- Miasteczko-Plac, nowa linia: różnica W -67.134 s, 95% CI [-69.029, -65.304] s względem baseline. W dotyczy pełnych odstępów we własnym pokryciu, nie całkowitego czasu podróży.
- Miasteczko-Plac, wzmocnienie 139/124: różnica W -39.398 s, 95% CI [-40.367, -38.423] s względem baseline. W dotyczy pełnych odstępów we własnym pokryciu, nie całkowitego czasu podróży.
- Plac-Arena, nowa linia: różnica W -220.267 s, 95% CI [-222.683, -217.755] s względem baseline. W dotyczy pełnych odstępów we własnym pokryciu, nie całkowitego czasu podróży.
- Plac-Arena, wzmocnienie 139/124: różnica W -88.763 s, 95% CI [-90.107, -87.452] s względem baseline. W dotyczy pełnych odstępów we własnym pokryciu, nie całkowitego czasu podróży.
- Arena-Plac, nowa linia: różnica W -241.288 s, 95% CI [-242.372, -240.316] s względem baseline. W dotyczy pełnych odstępów we własnym pokryciu, nie całkowitego czasu podróży.
- Arena-Plac, wzmocnienie 139/124: różnica W -88.637 s, 95% CI [-89.651, -87.499] s względem baseline. W dotyczy pełnych odstępów we własnym pokryciu, nie całkowitego czasu podróży.
- Plac-Miasteczko, nowa linia: różnica W -111.216 s, 95% CI [-114.121, -108.286] s względem baseline. W dotyczy pełnych odstępów we własnym pokryciu, nie całkowitego czasu podróży.
- Plac-Miasteczko, wzmocnienie 139/124: różnica W -69.547 s, 95% CI [-71.338, -67.668] s względem baseline. W dotyczy pełnych odstępów we własnym pokryciu, nie całkowitego czasu podróży.

![Zmiana W na wspólnych relacjach](../figures/s6/wspolne-relacje.png)

Nowa linia daje większe oszacowane spadki W w czterech badanych podrelacjach. Wzmocnienie pełnych linii dostarcza także ofertę poza tym zestawem relacji. Ocena globalna wymaga ich uwzględnienia oraz modelu popytu i przesiadek.

## Niezawodność nowej linii

Opisowe średnie z realizacji podstawowej oferty, według przenoszonego modelu. Rozrzut oznacza średnie odchylenie standardowe zdarzeń wewnątrz realizacji, nie błąd średniej ani CI. Opóźnienia odnoszą się do własnego planu nowej linii.

- Zestaw 124: średnie opóźnienie 194.109 s, średni rozrzut wewnątrz realizacji 237.043 s, średni czas kursu 43.286 min.
- Zestaw 139: średnie opóźnienie 79.611 s, średni rozrzut wewnątrz realizacji 251.423 s, średni czas kursu 42.450 min.
- Zestaw frequent: średnie opóźnienie 188.098 s, średni rozrzut wewnątrz realizacji 228.410 s, średni czas kursu 43.280 min.

Pełne zestawienia według częstotliwości i modelu: report/absolute-offer.csv, report/paired-summary.csv oraz report/route-summary.csv w artefakcie. Statystyki zrealizowanych czasów odcinków i kursów są utrwalone w routes.parquet każdej replikacji, razem ze statystykami opóźnień; audyt chronologii jest w audit.parquet.

## Wnioski i granice

Eksperyment rozdziela dwie kwestie: koszt utworzenia bezpośredniej relacji oraz zmianę regularności na odcinkach mających już ofertę. Wzmocnienie istniejących linii jest kontrolą kosztową, a nie pełnym zamiennikiem bezpośredniego kursu. Nowe połączenie musi uzasadniać znaczące dodatkowe zasoby, których rachunek pokazujemy jawnie.

Przy gamma=0 i oddzielnej flocie niezmienność oryginalnych trajektorii jest wymaganą kontrolą poprawności, nie odkryciem korzystnego wpływu nowej linii na miasto. Bez popytu, wyboru trasy i przesiadek nie porównujemy całkowitego czasu podróży, liczby pasażerów lub opłacalności. Historyczna obecność słupków i odcinków nie zastępuje sprawdzenia realnych skrętów, dostępu do stanowisk i pojemności terminali.

Nowe dni danych lub inny model wymagają nowej wersji źródeł oraz ponownego porównania baseline z wariantami. Nie dopisujemy wyników do tej zamrożonej wersji i nie stroimy ustawień na efektach valid.

## Decyzje wykonawcze

- Dla wspólnego pola zakłóceń przekazujemy jawny słownik odcinków banku, ponieważ sam Noise nie przechowuje ich tożsamości. Ryzyko błędnej mapy ograniczają testy dopisywania krawędzi i zachowania trajektorii.
- Postój dobieramy według przyjazdu, jazdę według wynikowej pory odjazdu. Unika to kołowej definicji czasu na granicy przedziału; inną konwencję trzeba traktować jako zmianę modelu planu.
- Przeszukanie kosztów liczy dodatki na podzbiorze dawców, po czym ten sam wybór nakłada na pełną sieć. Ryzykiem byłaby zmiana kosztu między tymi reprezentacjami; testy porównują wynikowy koszt dodatków.
- Raport wdrożono przed końcowym smoke, aby kod raportowania objął ten sam zamrożony hash co full. Nowe zmiany kodu wymagają ponownego zgodnego smoke.
- Kod eksperymentu utrwalono w commicie `2e273f3d`; użytkownik zlecił publikację przez PR do main. Pełny batch oceniono osobno od przeglądu technicznego, a czytelność końcowych figur sprawdzono wizualnie. Nie deklarujemy operacyjnego zatwierdzenia linii.

## Weryfikacja końcowa

807 testów zaliczonych, Ruff lint i kontrola formatowania zaliczone, odnośniki i figury sprawdzone. Niezależny przegląd wykrył cztery istotne problemy; każdy odtworzono testem przed poprawieniem, bez odłożonych uwag. Wznowienie pełnego artefaktu zachowało treść i czas modyfikacji wszystkich 580 plików partycji; dowód: resume-verification.json w artefakcie.
