# Plan badawczy do sprawozdania końcowego

**Proponowany tytuł:** Propagacja opóźnień i odporność sieci autobusowej Krakowa na zakłócenia. Analiza danych GPS i symulacja zdarzeń dyskretnych.

Badanie łączy trzy kroki. Najpierw opisujemy przenoszenie opóźnień na podstawie danych rzeczywistych. Następnie sprawdzamy, z jaką dokładnością symulacja zdarzeń dyskretnych (DES) odtwarza przyjazdy i zależności między kursami. Na końcu badamy, jak w modelu rozchodzą się skutki zakłóceń.

## Pytania badawcze

### 1. Ile opóźnienia przechodzi na następny kurs tego samego pojazdu przy różnym zapasie na pętli?

Połączymy pary kolejnych kursów z potwierdzoną zgodnością pojazdu w danych GPS. Dla każdej pary zestawimy opóźnienie przyjazdu na koniec pierwszego kursu, planowany czas między kursami i opóźnienie odjazdu następnego kursu. Pokażemy rozkład opóźnień odjazdu w przedziałach zapasu i opóźnienia początkowego, podamy liczebności i powtórzymy analizę po wyłączeniu linii 704. Wynik opisuje zależność obserwowaną w danych. Efekt zmiany zapasu w rozkładzie wymaga osobnego scenariusza. [Wyniki walidacji i reguły parowania](../results/WYNIKI_M4.md).

### 2. Jak dokładnie DES odtwarza rzeczywiste przyjazdy i rozkład opóźnień?

Na dniach spoza kalibracji porównamy przyjazdy wyznaczone z GPS, symulację i sam rozkład jazdy na tych samych kursach i przystankach. Dla przyjazdów podamy średni błąd bezwzględny (MAE) oraz średni błąd ze znakiem (DES minus GPS), w sekundach. Oddzielnie zestawimy medianę i 90. percentyl bezwzględnego odchylenia od rozkładu dla GPS i DES. Przy wystarczającej liczbie obserwacji pokażemy przekroje według linii, pory dnia i położenia przystanku w kursie. Podamy liczebności, wyniki według dób i regułę agregacji replikacji.

**Punkt wyjścia.** W pięciu odłożonych dobach sparowano 704 844 przyjazdy. MAE wyniósł 319,4 s (ok. 5 min 19 s) dla bazowej konfiguracji i 324,1 s (ok. 5 min 24 s) po rozszerzeniu kalibracji. Średnia z dobowych 90. percentyli bezwzględnego odchylenia od rozkładu wyniosła 633,4 s (ok. 10 min 33 s) w GPS i 452,1 s (ok. 7 min 32 s) w bazowym DES. MAE porównuje przyjazd symulowany z obserwowanym, a percentyl opisuje skalę odchyleń od rozkładu w każdym źródle osobno. [Wyniki walidacji sieci](../results/WYNIKI_M6.md).

**Porównanie z rozkładem.** Na tych samych 704 844 obserwacjach MAE wyniósł 312,4 s dla rozkładu, 320,8 s dla pełnego chronologicznego DES i 308,7 s po wyłączeniu wspólnego składnika. Oba warianty zaniżały 90. percentyl bezwzględnego odchylenia od planu. [Wyniki i metoda](../results/DOKLADNOSC_DES_WZGLEDEM_ROZKLADU.md).

**Świeża walidacja.** Dla linii 195, 301 i 610 użyjemy zamrożonego protokołu bez ponownego dopasowania. Obejmuje on pierwszych pięć kompletnych zwykłych dni roboczych i pierwsze dwie kompletne doby weekendowe od 9 listopada 2026 r., wybrane na podstawie jakości danych przed obliczeniem wyników. Zachowamy warunki minimalnej próby dla linii 610 i pokażemy osobno dni robocze i weekendy. [Zamrożony protokół](../../configs/experiments/m6_20261107/chronological-prospective.json).

### 3. Co do modelu wnoszą obiegi pojazdów i wspólne zakłócenia na odcinkach?

Porównamy pełny DES z prostszymi modelami odniesienia i z wariantami, w których osobno wyłączamy powiązania między kolejnymi kursami pojazdu lub wspólne zakłócenia na odcinkach. Użyjemy tych samych dób, obserwacji i sparowanych losowań tam, gdzie porównujemy warianty DES. Wykres z pytania 1 rozszerzymy o pełny DES i wariant z rozciętymi obiegami. Dla wspólnych odcinków sprawdzimy, na ile warianty odtwarzają współzmienność opóźnień różnych linii. Błąd pojedynczych przyjazdów i trafność odtwarzania zależności przedstawimy osobno.

**Punkt wyjścia.** Dotychczasowy model autoregresyjny miał niższy punktowy RMSE na pięciu z sześciu linii korytarza, a DES uzyskał niższy RMSE na linii 179. Porównanie korelacji między liniami po rozcięciu obiegów miało zbyt mało par z pełnym zestawem wyników, żeby wyciągnąć mocny wniosek. [Modele odniesienia i warianty uproszczone](../results/WYNIKI_M4.md).

### 4. Jak lokalizacja i wielkość zakłócenia wpływają na liczbę pośrednio opóźnionych kursów i czas utrzymywania się skutków?

Rozszerzymy eksperyment na kilka dób i trzy wielkości zakłócenia (2, 5 i 10 minut dodane do czasu przejazdu). W każdej dobie porównamy przebiegi z zakłóceniem i kontrolne przy tym samym rozkładzie i tych samych losowaniach. Zachowamy próg co najmniej jednej minuty dodatkowego opóźnienia na którymkolwiek przyjeździe, rozdzielimy kursy bezpośrednio objęte zakłóceniem od dotkniętych pośrednio i podamy czas ostatniego przyjazdu przekraczającego próg. Zmienność między replikacjami w jednej dobie pokażemy osobno od zmian wyników między dobami.

**Punkt wyjścia.** Eksperyment z 6 listopada 2026 r. objął sześć odcinków i 30 sparowanych porównań dla każdego odcinka, z zakłóceniem 5 minut w oknie 16:30-17:00. Na odcinkach Rondo Grunwaldzkie -> Konopnickiej oraz Plac Inwalidów -> AGH / UR zakłócenie objęło po 24 kursy bezpośrednio. Średnia liczba pośrednio dotkniętych kursów na jedną replikację wyniosła odpowiednio 10,3 i 4,3. [Mapa zakłóceń i wyniki](../results/M6_MAPA_ZAKLOCEN.md).

**Podpytanie.** Czy rozkład i obiegi pozwalają wskazać podatne odcinki lepiej niż sama liczba planowanych przejazdów? Przed obejrzeniem wyników nowych symulacji zdefiniujemy dwa rankingi. Pierwszy oprzemy na liczbie przejazdów w oknie, drugi na tym, ile dodatkowego opóźnienia może pozostać po wykorzystaniu planowanego zapasu przed kolejnymi kursami. Sprawdzimy, który ranking trafniej wskazuje odcinki z największą liczbą pośrednio dotkniętych kursów w DES. Porównanie z rzeczywistym zdarzeniem wykonamy, jeśli znajdziemy udokumentowany incydent z ustalonym miejscem, czasem i wystarczającym pokryciem GPS.

## Studium przypadku i hipoteza pomocnicza

- **Nowa linia Przybyszewskiego - Miasteczko Studenckie AGH - TAURON Arena.** Pytanie brzmi, kiedy nowa linia skraca podróż bardziej niż dodatkowe kursy 139 i 124 przy porównywalnym koszcie. Porównanie obejmuje dojście, oczekiwanie, przejazd i przesiadki dla tych samych punktów i godzin rozpoczęcia podróży. W głównej relacji nowa linia skróciła podróż względem dotychczasowej oferty w 339 z 864 przypadków (39,2%), a dodatkowe kursy w 72 z 864 (8,3%). Popyt i zapełnienie są poza zakresem. [Porównanie podróży](../meetings/spotkanie-2/README.md).
- **Zbijanie się autobusów.** Zostaje hipotezą pomocniczą omawianą w dyskusji z uwzględnieniem ograniczeń pomiaru. Interwencje porównamy w ramach ich celów, efektów i kosztów. [Analiza zbijania](../results/M5_35_ZBIJANIE.md) i [synteza scenariuszy](../results/M5_SYNTEZA.md).

## Końcowa seria wyników

Główne analizy przeliczymy po zamrożeniu migawki danych zebranych do końca listopada. Przed oceną ustalimy chronologiczny podział dób i kryteria kompletności. Na wspólnej próbie porównamy kalibracje, dokładność przyjazdów, przenoszenie opóźnień i warianty DES. Scenariusze zakłóceń powtórzymy na rozkładach z tego okresu. Studium linii do Areny i świeża walidacja linii 195, 301 i 610 zachowują własne protokoły. [Zakres i kryteria ukończenia #92](https://github.com/Kapek432/Symulacja-sieci-autobusowej-Krakowa/issues/92).

## Kolejność prac i materiał do raportu

1. **Na obecnych danych** zaczniemy od wykresu przejścia opóźnienia między kursami w zależności od zapasu na pętli. Następnie uporządkujemy dotychczasowe wyniki walidacji, porównania z prostszymi modelami i warianty z wyłączonymi mechanizmami. Przed rozszerzeniem eksperymentu z zakłóceniami ustalimy dobór dób, odcinków, miar i zasady obu rankingów.
2. **Po dopływie danych** przeprowadzimy walidację linii 195, 301 i 610 zgodnie z protokołem. Ewentualne sprawdzenie rzeczywistego incydentu zależy od dostępności dokumentacji zdarzenia i GPS.
3. **Do sprawozdania** przypiszemy każdemu pytaniu główny wykres lub tabelę. W „Rezultatach symulacji” i „Dyskusji wyników” rozdzielimy obserwacje GPS, walidację DES i wnioski warunkowe ze scenariuszy. W charakterystyce problemu powiążemy decyzje badawcze z literaturą o [propagacji opóźnień w obiegach](https://doi.org/10.1287/trsc.2017.0757) oraz [weryfikacji i walidacji symulacji](https://www.informs-sim.org/wsc04papers/004.pdf). W dodatku do głównych wyników podamy źródła danych, daty, wersję modelu, konfigurację, ziarna losowe i instrukcję odtworzenia. [Kamień milowy raportu](../milestones/M7_raport.md).
