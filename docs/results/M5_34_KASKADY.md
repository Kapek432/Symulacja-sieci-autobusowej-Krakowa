# M5 #34 - rozkład wielkości kaskad po pojedynczym źródle

> **Wyniki historyczne DES - trwa przeliczenie.** Liczby z symulacji w tym raporcie powstały przed ujednoliceniem czekania na początku kursu i ponownym dopasowaniem. Nie są jeszcze oceną nowego modelu. Części oparte wyłącznie na GPS lub rozkładzie pozostają niezależne od tej poprawki. [Zakres i stan przeliczeń](PRZELICZENIE_STARTOW_DES.md).

## Pytanie i zakres

[Protokół](../experiments/M5_34_PROTOKOL.md) dotyczy +300 s na jednym odcinku jednego kursu, bez bezpośredniego szoku innych autobusów. Najpierw jednostajnie losujemy kurs, następnie jego odcinek; nie zwiększamy szansy długich tras przez losowanie wszystkich zdarzeń jednakowo. Panele city i network27 mają po 100 źródeł każdego dnia 06/08/14.10.2026, wybranych przed odczytem efektów. Przedział odjazdów kontroli C2 m=1 wynosi [07:00,19:00). Zapisany panel zawiera klucz źródła, pochodzenie parametrów, godzinę kontroli oraz pojemność i koniec łańcucha.

Rzeczywiste rezerwy m=0,25/1/2, zamrożone przyrosty i delta wszystkich 30 replikacji C4 oraz ten sam bank calib. Gamma=0, minimum jazdy 1 s, bez refitu. Warianty przesuwają plan, a szok podróżuje z wybranym zdarzeniem jak w C3/C4. Nie jest to ta sama przeszkoda drogowa trwająca w nieruchomym oknie. Koszt zmiany oferty C2 nadal obowiązuje.

## Ukończenie i kontrole

Pełne N=30 na każdy z trzech dni i 100 źródeł na panel/dzień ukończone: 54000 sparowanych szoków z własnym baseline, 108000 logicznych realizacji i 162000 rekordów przy trzech progach. Panele zawierają 600 zamrożonych źródeł (data/panel/kurs). W każdym panelu i rezerwie jest 9000 przypadków źródło/tło; nie traktujemy ich jako 9000 niezależnych losowań.

Smoke v3: 180 par, 360 logicznych realizacji i 540 rekordów. Dwanaście rzeczywistych porównań trajektorii z C4 (dwa źródła na panel/dzień, wszystkie rezerwy) ma maksymalną różnicę 4,66e-10 s. Pełny prefiks pierwszej replikacji jest zgodny ze smoke. Baseline zachowuje minimum jazdy 1 s, minimum obrotu i brak nakładań; ścieżki mają nieujemny, niepowiększający się efekt, stałą dawkę i zerowe kontrole.

Zweryfikowano 273 partycje pełnego eksperymentu oraz 12 partycji smoke, kod i konfigurację, wszystkie źródła i klucze paneli. Wznowienie pozostawiło bez zmiany mtime 1063 pliki pełnego przebiegu. Pełna regresja: 729 testów zaliczonych (90,66 s), Ruff i formatowanie produkcji oraz zmienionych testów bez uwag. Suma czasów jednostek przed zapisem to 98,97 s, bez przygotowania wejść, analizy i niezależnej weryfikacji; nie jest to cały wall-clock.

Run SHA pełnego eksperymentu: `5deae5d100ee6947e8ae7f0d313bd4e3fca0db76afa6cfb5af6af3dbbfcb5d5f`. Smoke SHA: `6cba1cfed8772358508169b6c33a86081f26f95af64df5c9af1c827a161f82f0`. Źródła losowano z 7165 kwalifikowanych kursów city i 2897 network27 każdego dnia; po jednym z 100 różnych kursów na panel. Przypadki i panele nie zostały wybrane po wielkości efektu.

## Wynik przy progu przyrostu 30 s

Średni rozmiar S obejmuje kurs źródłowy, jeśli przekroczy próg. P(S>=2) oznacza propagację przynajmniej na jeden kolejny kurs, a P(S>=10) duże kaskady według ustalonej definicji. Poniższe 95% CI pochodzą ze skrzyżowanego bootstrapu źródeł i wspólnych replikacji tła, z równymi wagami dni.

- City, m=0.25: średnio 7.965 kursu [7.410; 8.538], P(S>=2)=90.63% [87.87; 93.23], P(S>=10)=33.700%.
- City, m=1: średnio 1.383 kursu [1.331; 1.442], P(S>=2)=33.49% [29.20; 38.22], P(S>=10)=0.011%.
- City, m=2: średnio 1.159 kursu [1.125; 1.196], P(S>=2)=15.82% [12.44; 19.54], P(S>=10)=0.000%.
- Network27, m=0.25: średnio 6.338 kursu [5.932; 6.761], P(S>=2)=88.49% [85.82; 90.85], P(S>=10)=25.178%.
- Network27, m=1: średnio 1.322 kursu [1.272; 1.375], P(S>=2)=27.74% [23.82; 32.17], P(S>=10)=0.000%.
- Network27, m=2: średnio 1.131 kursu [1.099; 1.167], P(S>=2)=13.06% [9.88; 16.68], P(S>=10)=0.000%.

W city redukcja rezerwy z 1 do 0,25 zwiększa średni rozmiar o 6,582 kursu (sparowane 95% CI [6,025; 7,153]); podwojenie względem 1 zmniejsza go o 0,224 kursu (CI [-0,269; -0,188]). Odpowiednie zmiany w network27 to +5,016 [4,623; 5,448] i -0,191 [-0,229; -0,157]. Nie są to porównania dwóch niezależnych prób ani rekomendacja podwojenia rezerwy: plany zmieniają godziny oferty i koszt obiegów.

Największe zaobserwowane kaskady city mają odpowiednio 39/10/3 kursy dla m=0,25/1/2; network27 32/9/3. Największe pojemności dostępnych ścieżek wynoszą 39 i 36. W próbie kaskady obejmują najwyżej dwie linie. Udział kaskad wieloliniowych city to 6,76%/1,16%/0,067%; network27 6,80%/2,84%/1,27%. Nie jest to globalny maksymalny zasięg wszystkich możliwych źródeł w Krakowie.

Zera są zachowane: P(S=0) wynosi około 0,022% city i 0,011% network27, jednakowo między rezerwami. Brak S>=10 przy m=2 jest wynikiem empirycznym, nie dowodem zerowego ryzyka. Przy braku zdarzeń empiryczny bootstrap daje [0;0], ponieważ nie tworzy niezaobserwowanych rzadkich przypadków; nie przenosimy tego jako gwarancji na nowe źródła/dni lub rzeczywisty ruch.

## Ogon i granica dostępnej historii

Przy m=0,25 do końca dostępnego łańcucha z przyrostem nadal >=30 s dochodzi 58,56% wszystkich przypadków city i 55,10% network27. W ogonie S>=5 udziały te rosną do 79,70% i 76,30%. Pojemność obiegu lub ucięcie zakresu silnie wpływają więc na rozkład i ograniczają wnioski o dalszym rozchodzeniu się zaburzenia poza historią.

Dla city przy m=0,25 ogon ma 5685 przypadków i 245 różnych źródeł (data,kurs); parametr opisowego modelu geometrycznego z pojemnością H wynosi q=0,9684 (95% CI [0,9612; 0,9741]), a odległość CCDF 0,0337. Network27: 5067 przypadków, 239 źródeł, q=0,9495 [0,9381; 0,9592], odległość 0,0690. Naturalne zakończenia ogona to odpowiednio 1154 i 1201, pozostałe są ograniczone dostępną historią. Wszystkie ustalone resample q były identyfikowalne.

Przy m=1 jest tylko 42 przypadki ogona z 10 źródeł city i 17 przypadków z ośmiu źródeł network27. Nie spełniają minimum 50 przypadków i 20 źródeł; q i CI pozostają NaN ze statusem insufficient_support. Przy m=2 nie ma S>=5, więc dopasowania również nie wymuszamy. Duża liczba powtórzeń kilku źródeł nie zastępuje wsparcia wielu różnych kursów.

Na wykresach log-log i semi-log jest empiryczna CCDF oraz opisowa referencja geometryczna z pojemnością H tam, gdzie ma wsparcie. Odległość od referencji nie jest p-value. Nie twierdzimy, że wykazano prawo potęgowe ani że je formalnie odrzucono; skończone łańcuchy, ich ograniczenia i heterogeniczne parametry uniemożliwiają taki wniosek z samego kształtu krzywej. Sprawdzonym wynikiem jest silna zależność wielkości kaskad od rezerwy przy pojedynczym źródle w założonym modelu gamma=0.

## Stan zadania

Zakres #34 ukończony w repo: odtwarzalne losowanie kursów/odcinków, pełne porównanie rezerw z własnym baseline, liczby kursów i linii, rozkłady i ogon, porównanie z wykładniczym oraz niepewność i ograniczenia. Bez refitu i promocji modeli. Kod, testy i dokumentacja są przygotowane do przeglądu; issue #34 zostanie zamknięte po scaleniu powiązanego PR. Następne zadanie M5 to #35: zbijanie autobusów z interakcjami gamma>0 w SimPy, poza zakresem tego eksperymentu.

## Interpretacja wielkości i ogona

S jest liczbą kursów z maksymalnym przyrostem >=30 s, od źródła do końca dostępnej ścieżki, bez ucięcia o 23:00. Raportujemy również linie, część pośrednią i progi 10/60 s. Gamma=0 daje ścieżki w obiegach, bez rozgałęziania przez interakcje ruchowe. Wielkość jest ograniczona pojemnością H. Jeżeli efekt nadal przekracza próg na końcu historii, boundary_limited oznacza brak potwierdzonego wygaszenia poza tą historią; typ końca rozróżnia service_end i scope_cut.

Ogon od S=5 porównujemy opisowo z geometrycznym odpowiednikiem wykładniczego, uwzględniając skończoną pojemność. Przypadki, które dochodzą do granicy historii, wnoszą do referencyjnego dopasowania funkcję przeżycia zamiast gęstości zakończenia. Nie zakładamy, że granica obiegu jest niezależnym mechanizmem cenzury; q i odległość CCDF są opisową charakterystyką referencji, bez p-value i bez dowodu prawa potęgowego. Heterogeniczność źródeł i modeli też może zmieniać kształt ogona.

Źródła powtarzają się między replikacjami, a wspólne tło koreluje ich wyniki. Pełny raport używa skrzyżowanego bootstrapu źródeł osobno w dniach i wspólnych indeksów replikacji, zachowując parowanie rezerw. CI są warunkowe na dniach i modelach. Mediana/p90 pozostają opisowe. Panele city i network27 są losowane oddzielnie, więc różnica nie izoluje samej wielkości sieci.

## Odtworzenie

Konfiguracja i progi: [configs/config.yaml](../../configs/config.yaml), sekcja scenarios.cascades. Wymagane są zamrożone wejścia M4 i pełny C4 opisany w protokole. Finalny smoke: `data/processed/scenarios/m5-cascades-smoke-v3`; techniczne v1/v2 zachowano oddzielnie po dopracowaniu kodu raportu i audytu źródeł. Pełny przebieg: `data/processed/scenarios/m5-cascades-full-v1`. Każdy etap ma własną tożsamość, kod, źródła i SHA. Dane poza Gitem.

```bash
uv run -m krakbus.scenarios.cascade_runner --mode audit --output data/processed/scenarios/m5-cascades-audit-v1
uv run -m krakbus.scenarios.cascade_runner --mode smoke --output data/processed/scenarios/m5-cascades-smoke-v3
uv run -m krakbus.scenarios.cascade_report --output data/processed/scenarios/m5-cascades-smoke-v3
uv run -m krakbus.scenarios.cascade_runner --mode full --smoke-reference data/processed/scenarios/m5-cascades-smoke-v3 --output data/processed/scenarios/m5-cascades-full-v1
uv run -m krakbus.scenarios.cascade_report --output data/processed/scenarios/m5-cascades-full-v1
# Ten sam kod/protokół/konfiguracja są wymagane przy wznowieniu:
uv run -m krakbus.scenarios.cascade_runner --mode full --smoke-reference data/processed/scenarios/m5-cascades-smoke-v3 --output data/processed/scenarios/m5-cascades-full-v1 --resume
```

Implementacja: [cascade_core.py](../../src/krakbus/scenarios/cascade_core.py), [cascade_runner.py](../../src/krakbus/scenarios/cascade_runner.py), [cascade_stats.py](../../src/krakbus/scenarios/cascade_stats.py), [cascade_report.py](../../src/krakbus/scenarios/cascade_report.py). Każdy przebieg zawiera panele, wymuszenia, samples i kontrole baseline. Raport zapisuje summary/paired/tails/ccdf, wykres log-log/semi-log oraz HTML. verification.json potwierdza także niezależną kontrolę źródeł i wznowienia.

Finalne artefakty: reports/index.html, reports/cascade-ccdf.png, summary.csv, paired.csv, tails.csv, ccdf.csv, checks.json i verification.json oraz partycja analysis-v1. Wykres smoke i pełnego przebiegu obejrzano. Skrypt verify_cascades.py, logi i wynik regresji zachowano przy wynikach.
