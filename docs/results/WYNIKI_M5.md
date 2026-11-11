# Wyniki M5 — scenariusze

> **Wyniki historyczne DES - trwa przeliczenie.** Liczby z symulacji w tym raporcie powstały przed ujednoliceniem czekania na początku kursu i ponownym dopasowaniem. Nie są jeszcze oceną nowego modelu. Części oparte wyłącznie na GPS lub rozkładzie pozostają niezależne od tej poprawki. [Zakres i stan przeliczeń](PRZELICZENIE_STARTOW_DES.md).

## Synteza M5 - 05.11.2026

[Efekty, koszty i granice wniosków](M5_SYNTEZA.md) zbierają odpowiedzi z wykonanych analiz. Zweryfikowano źródła tabel S3, obu kontekstów S4/S5 oraz C4/kaskad/interakcji i definicję historycznego resetu pętli. Holding60 w reference daje opisowo -12,44% agregatu sigma_e 179 przy +1,9647 h dodatkowego postoju dziennie i +30,586 s mediany czasu kursu; zwiększenie częstotliwości skraca W kosztem zasobów i innych miar. To odrębne eksperymenty, więc nie wyznaczono wspólnego rankingu lub optimum. S1-S3 pozostają historycznymi kontekstami z jawnymi ograniczeniami; ich dawnych wniosków nie promujemy do nowej walidacji operacyjnej. Uzupełniono [zbiór punktów](../materialy/PUNKTY_DO_SPOTKANIA.md), bez ustalania zakresu spotkania. Poniższe wpisy zachowują historyczne wyniki i ówczesny stan prac.

## Stan #35 i materiał spotkania (02.11.2026)

[Analiza zbijania #35](M5_35_ZBIJANIE.md) wykonana: 2520 zaplanowanych przebiegów SimPy, korytarz/179, oba gamma_scope, trzy dni i N=30. 1077 kompletnych trajektorii, 1443 jawnie poza inżynierską domeną opóźnienia jednej doby. Na 179 scope=route gamma=0.01 zwiększa CV_h 0,194->0,221, bliskie pary 0,028%->0,225%; korytarz przy 0.01 ma po 2/90 przekroczenia. Silne sprzężenie najczęściej unieważnia model; brak realistycznego progu jest wynikiem. CI sparowane, bez uśredniania tylko poprawnej części nieważnych wariantów. 742 testy, kontrola fizycznych zegarów/C1 i odtwarzalności. [Zbiór punktów do późniejszego materiału na spotkanie](../materialy/PUNKTY_DO_SPOTKANIA.md) łączy #33-#35 i pokaz Mareya; #36 częściowo, Unity/koszty końcowej syntezy/nowa linia pozostają osobno. Poniższe wpisy są historią wcześniejszych etapów, z ich ówczesnym stanem.

## Stan #34 po pełnym eksperymencie (01.11.2026)

[Kaskady #34](M5_34_KASKADY.md) ukończone: 54000 par, N=30/dzień, 100 źródeł/panel/dzień, city/network27, rezerwy 0,25/1/2 i pojedynczy odcinek kursu +300 s. Średni rozmiar city wynosi 7,965/1,383/1,159 kursu, z CI skrzyżowanego bootstrapu. Ogon przy małej rezerwie jest silnie ograniczony długością historii, a przy m=1/2 ma zbyt małe wsparcie do fitu. Wykres log-log nie dowodzi prawa potęgowego. Protokół, rozkłady, linie, porównanie geometryczne/H, SHA i wznowienie zapisane; 729 testów. Następne zadanie to #35 z interakcjami gamma w SimPy.

## Stan #33 po pełnym C4 (31.10.2026)

[Pełny C4](M5_33_PELNY_C4.md) ukończony: N=30/dzień, 21600 logicznych realizacji, 712800 wierszy metryk, city/network27, trzy odcinki, osiem rzeczywistych rezerw i pięć amplitud, z CI i sprawdzonym wznowieniem. Najszybsza zmiana zasięgu wypada na 0,25-0,5, ale nie ma jednego uniwersalnego progu. Granice empirycznego wygaszenia zależą od źródła/A, często nie mieszczą się do 2. Modele pozostają bez refitu, kontrola m=1 normalizuje przerwy, koszt oferty i fallback grupowy są jawne. Skan #33 jest gotowy obliczeniowo do PR; #34/#35 pozostają otwarte. Poniższe wpisy C1/C2/C3 opisują wcześniejsze etapy i ich ówczesny stan.

## Zakres ukończonego eksperymentu

Ukończono infrastrukturę #27, metryki #28, pierwszy eksperyment S1 (#29) i S2 na korytarzu oraz 27 liniach (#30), a także S3 (#31) w obu zakresach. Ukończono również S4/S5 (#32) na 179, w dwóch oddzielnych zamrożonych kontekstach. Nie oznacza to ukończenia całego M5: analizy progu, kaskad i zbijania pozostają otwarte. Instrukcja uruchamiania i aktualizacji: [SCENARIUSZE.md](../model/SCENARIUSZE.md).

Eksperyment `m5-s1-v1` wykonano 21.10.2026 dla linii 179, 169, 174, 173, 144 i 124 na rozkładach dni 06/08/14.10.2026. Użyto zamrożonej migawki `data/processed/calib/m3-a-corridor-v2` oraz rejestru `data/processed/validation/m4-scaleout-v2/registries/batch-017` w trybie `post_route_fit`. To modele po indywidualnych fitach M4, nie pierwotne zamrożone predykcje LOO. Pomocnicza migawka scaleout-support nie jest zgodna z tożsamością wsparcia rejestru i nie zastępuje wejścia wybranego przez audyt.

Konfiguracja: `configs/scenarios/s1-layover.yaml`, silnik fast (gamma=0), seed bazowy 404, 30 replikacji na każdy dzień, baseline oraz zapas ×0,5 / ×1 / ×1,5. Łącznie 90 kompletnych par, 360 realizacji wariantów i 8 325 000 zdarzeń (23 125 na dzień i wariant w replikacji). Seedy realizacji są zapisane w manifeście; pary współdzielą szum i losowania banku calib.

Czas polecenia `--stage all`: 163,94 s na lokalnym komputerze, około 187 MiB artefaktów. N=30 spełnia minimum; zwiększenie do 50–100 jest możliwe jako osobny eksperyment, ale nie było potrzebne do ukończenia pierwszego S1. Smoke N=2 był sprawdzeniem technicznym, nie podstawą wniosków.

## Artefakty i odtworzenie

```bash
uv run run-scenarios --scenario configs/scenarios/s1-layover.yaml --output data/processed/scenarios/m5-s1-v1 --stage all
```

Istniejący kompletny katalog można sprawdzić/wznowić przez `--resume` przy niezmienionej tożsamości wejść i kodu. Nie należy nadpisywać wyników po zmianie konfiguracji. Etapy `metrics` i `report` ponownie wykorzystują zapisane zdarzenia.

- Manifest: `data/processed/scenarios/m5-s1-v1/run.json`, SHA-256 `00066527da0c06aeae7f1a55720e1f07d74e352ebc253a29e5c58e42738c3c95`.
- Metryki: `analyses/metrics-d1853b9381e9fd1f/metrics.parquet` — 39 960 wierszy.
- Efekty: `analyses/metrics-d1853b9381e9fd1f/summary.parquet` i `summary.csv` — 444 wiersze.
- Manifest analizy: SHA-256 `917dd04e9161ff9b9b71cd37636b92f1d8c39cb2b333d33a5c52e8e445ef8b0c`.
- Raport: `reports/metrics-d1853b9381e9fd1f/index.html`; wykresy `effects.png` i `sigma-position.png`.
- Kontrole pełnego eksperymentu: `checks.json` — zgodność SHA wszystkich partycji, dokładna tożsamość ×1, monotoniczność zapasu i zgodność hashy źródeł w chwili kontroli.

Wymienione ścieżki artefaktów są względem katalogu eksperymentu, poza pierwszą ścieżką manifestu. Duże dane, wyniki i wykresy pozostają lokalne w ignorowanym `data/`; nie są częścią repozytorium Git.

## Wpływ na opóźnienia

Efekt = scenariusz minus baseline. Najpierw liczono miarę dnia/replikacji, następnie średnią z trzech dni w replikacji i średni efekt po replikacjach. Poniższe przedziały to 95% CI Monte Carlo z 1000 bootstrapów całych sparowanych replikacji; nie są to CI niepewności kalibracji ani wszystkich możliwych dni.

Zwiększenie efektywnego zapasu o połowę zmienia średnią dziennych median opóźnienia następująco:

- 124: −14,11 s; CI [−15,64; −12,63] s.
- 144: −4,51 s; CI [−5,15; −3,82] s.
- 169: −9,10 s; CI [−10,27; −8,02] s.
- 173: −29,44 s; CI [−31,94; −26,70] s.
- 174: −13,79 s; CI [−15,50; −12,12] s.
- 179: −5,91 s; CI [−6,86; −4,99] s.

Skrócenie zapasu o połowę zwiększa tę samą miarę o 84,48–309,31 s. Przykład 173: +309,31 s, CI [285,65; 333,07] s; dla 179: +84,48 s, CI [75,05; 93,33] s. Efekt redukcji zapasu jest znacznie większy od korzyści z jego zwiększenia w tej siatce interwencji. Nie jest to wyznaczenie optymalnego zapasu ani progu przejścia; gęstszy skan należy do #33.

## Rozrzut, oczekiwanie i pętle

Dla zapasu ×1,5 `sigma_e` spada o 1,95–58,88 s, a przybliżony czas oczekiwania W o 0,36–11,65 s. Największy efekt obu miar ma 173: `sigma_e` −58,88 s, CI [−80,12; −43,51] s oraz W −11,65 s, CI [−13,10; −10,18] s. Dla zapasu ×0,5 W rośnie o 10,11–95,17 s. W jest miarą wynikającą z odstępów przyjazdów, bez modelu popytu i pojemności.

Pochłanianie na pętli nie musi rosnąć wraz z zapasem, gdy jednocześnie spada opóźnienie dopływające do pętli. Dla 173 efekt mediany pochłaniania przy ×1,5 wynosi +3,15 s, CI [−2,03; 8,30] s i jest niejednoznaczny; dla 124 wynosi −10,24 s, CI [−13,01; −7,66] s mimo mniejszych opóźnień. Tej miary nie należy samodzielnie interpretować jako rankingu interwencji. Metryki pętli obejmują pełną dobę, podczas gdy opóźnienia, odstępy i zależności odcinków korzystają z okna analizy 05:00–23:00.

440 z 444 wierszy podsumowania ma wynik liczbowy. Pozostałe cztery dotyczą wspólnego przyrostu 124–174 (jeden wiersz na wariant): brak wspólnych kwalifikowanych komórek daje `undefined_metric`, n=0. Nie wpisano sztucznej korelacji równej zero. Macierz korelacji opisuje współzmienność przyrostów, nie przyczynowy kierunek rozchodzenia się zaburzenia.

## Zmiana zapasu i wykonalność

Każdego dnia skala ×1,5 zmienia 780 kwalifikowanych przejść: łącznie +616 920 s efektywnego zapasu, mediana +600 s na przejście, średnia +790,92 s, maksimum +11 490 s. Skala ×0,5 daje przeciwne zmiany. Sumy policzono raz na dzień, bez mnożenia przez replikacje.

Duże wartości wynikają ze skalowania całej przerwy GTFS, także długich przerw w blokach. To ograniczenie szerokiego scenariusza wrażliwości: nie wszystkie takie zmiany są sensowną interwencją operacyjną. Nie przesuwano kursów i nie przebudowywano obiegów. Sekundy nie oznaczają dodatkowych roboczogodzin ani liczby autobusów. Plan wykonalny wymaga osobnego modelowania rozkładu, bloków i zasobów.

## Wniosek i dalsze kroki

W zamrożonym modelu korytarza obecny zapas silnie ogranicza propagację opóźnień: jego skrócenie o połowę pogarsza wyniki znacznie mocniej, niż wydłużenie o połowę je poprawia. Jest to wniosek warunkowy na modelu M4, jego ograniczeniach jakości predykcji oraz użytych rozkładach. Nie jest empirycznym pomiarem efektu zmiany organizacji komunikacji.

Nowe dni najpierw służą ocenie zamrożonego modelu. Jeśli zostanie przyjęta nowa kalibracja, baseline i scenariusze należy ponowić razem dla nowej wersji danych/modelu; kod i YAML interwencji pozostają do wykorzystania. S2 (#30) ukończono w eksperymentach opisanych poniżej. S3 (#31) opisano poniżej; otwarte pozostają S4/S5 i analizy złożoności.

## Sprawdzenie implementacji

35 testów M5 obejmuje deterministyczność, parowanie, wznowienie, uszkodzone pliki, przeciek z obserwacji ocenianego dnia, definicje miar, wyprzedzanie/północ, brakujące wsparcie, powtórzone klucze YAML oraz nową tożsamość analizy po zmianie zależności metryk. Cała regresja: 432 testy zaliczone (`uv run --group geodata --group visualization pytest -q`), Ruff bez uwag (`uv run ruff check src tests`). Trzy uwagi niezależnego przeglądu odtworzono w testach RED i poprawiono do GREEN. Kontrola wszystkich 90 par potwierdziła identyczność ×1 i monotoniczność opóźnień względem zapasu przy wspólnym szumie. Wykresy sprawdzono wizualnie.


## S2 — lokalny skok u i zasięg przez obiegi (#30)

Ukończono dwa eksperymenty z interwencją 07:00–07:30: korytarz sześciu linii na odcinku Konopnickiej → Jubilat i duży podzbiór 27 skalibrowanych linii na odcinku Muzeum Narodowe → Jubilat. To różne miejsca zakłócenia; porównanie ich wyników nie izoluje wpływu samego rozszerzenia zakresu. Definicje, YAML i polecenia: [SCENARIUSZE.md](../model/SCENARIUSZE.md#s2--lokalne-zakłócenie-korytarza-i-szerszej-sieci).

Każdy zakres obejmuje dni 06/08/14.10.2026, 30 replikacji na dzień, baseline, zerową kontrolę tożsamości oraz skoki +120/+300 s na przejazd wskazanego odcinka. Łącznie policzono 180 kompletnych par, 720 realizacji wariantów i 40 998 960 zdarzeń. Modele: zamrożony rejestr `m4-scaleout-v2/registries/batch-017`; migawka `m3-a-corridor-v2`, gamma=0 i silnik fast. Nie wykonano ponownego fitu.

### Korytarz

`m5-s2-corridor-v1` ma 8 325 000 zdarzeń, 12 bezpośrednio eksponowanych kursów pięciu linii każdego dnia oraz mianownik zasięgu 763 kursy z co najmniej jednym zdarzeniem od początku zakłócenia do 23:00. Próg dotknięcia kursu to maksymalny przyrost opóźnienia przyjazdu ≥30 s względem sparowanego baseline.

- +120 s: średnio 12,96 dotkniętego kursu, 95% CI [12,68; 13,27], w tym 12 bezpośrednio i 0,96 przez następców w blokach. Odsetek: 1,70%. Potwierdzony czas powrotu: 39,5 min od 07:30, CI [36,83; 42,33] min.
- +300 s: średnio 14,73 dotkniętego kursu, CI [14,47; 15,00], w tym 12 bezpośrednio i 2,73 przez następców, CI [2,47; 3,00]. Odsetek: 1,93%. Potwierdzony czas powrotu: 55,67 min, CI [53,67; 57,67] min.

Oba wymuszenia dotykają pięciu linii; w tym eksperymencie nie wystąpił ślad przejścia przez blok do innej linii. Nie jest to dowód braku takich powiązań w mieście. Średni przyrost po wszystkich zdarzeniach horyzontu wynosi odpowiednio 1,08 i 3,00 s; jest znacznie mniejszy od przyrostu w samych dotkniętych kursach i nie powinien go zastępować.

### Hotspot w podzbiorze 27 linii

`m5-s2-network27-v1` ma 32 673 960 zdarzeń, 29 bezpośrednio eksponowanych kursów 12 linii każdego dnia i mianownik zasięgu 3586 kursów. Odcinek obsługuje 14 linii w całej dobie calib, lecz w oknie 07:00–07:30 eksponowanych jest 12. Podzbiór 27 linii nie jest pełną siecią Krakowa.

- +120 s: średnio 31,54 dotkniętego kursu, 95% CI [31,17; 32,00], w tym 29 bezpośrednio i 2,54 przez następców, CI [2,17; 3,00]. Odsetek: 0,88%. Potwierdzony czas powrotu: 51,67 min od 07:30, CI [47,50; 56,33] min.
- +300 s: średnio 33,89 dotkniętego kursu, CI [33,53; 34,34], w tym 29 bezpośrednio i 4,89 przez następców, CI [4,53; 5,34]. Odsetek: 0,94%. Potwierdzony czas powrotu: 92 min, CI [85; 102] min.

Dotkniętych jest 12 linii. Macierz osiągalności bloków ma niezerowe komórki między 194 i 494: 194→494 średnio 1,47 dotkniętego kursu, CI [1,34; 1,60], oraz 494→194 1,93, CI [1,81; 2,07], dla +300 s. To ślad osiągalności dotkniętych kursów w grafie bloków. Komórki mogą obejmować także kursy z własną bezpośrednią ekspozycją; nie są osobną estymacją przyczynowego wkładu każdej linii. Bez dodatkowych ablacji nie przypisujemy całego efektu w kursie jednej linii źródłowej.

Średni przyrost po wszystkich zdarzeniach horyzontu to 0,60 s dla +120 i 1,61 s dla +300. Oba zakresy mają zero dotkniętych kursów poza zbiorem ekspozycji i osiągalnych następców, zgodnie z mechanizmem modelu gamma=0.

### Powrót, CI i ograniczenia

Przytoczony czas powrotu jest początkiem trzech kolejnych obserwowanych okien 15-minutowych ze średnim przyrostem ≤10 s, po ostatnim obserwowanym przekroczeniu tego progu. Dotyczy zdarzeń kursów eksponowanych i ich następców; okno wymaga co najmniej 10 zdarzeń. Jest to operacyjna definicja wygasania w modelu, nie pomiar rzeczywistej długości korka.

W głównych wynikach całego korytarza i podzbioru nie było cenzury czasu powrotu. Na poziomie poszczególnych linii brak ekspozycji lub wystarczającego wsparcia pozostaje jawnie niezdefiniowany; nie usuwamy takich przypadków, aby wyliczyć pozornie precyzyjny CI. Podsumowanie korytarza ma 896 wierszy (878 liczbowych, 18 niezdefiniowanych), a podzbioru 7280 (6160 liczbowych, 1120 niezdefiniowanych). Pełne statusy i liczebności są w tabelach.

CI Monte Carlo wyznaczono z 1000 bootstrapów całych sparowanych replikacji, po równym uśrednieniu dni. CI nie obejmuje niepewności kalibracji, doboru modelu, reprezentatywności dni ani błędu wynikającego z ucięcia sieci. Zakłócenie jest dodatkiem do wspólnego u według rozkładowego czasu odjazdu, nie według rzeczywistego wjazdu w korek. Przy `u.spatial=independent` nie ma automatycznej fali między sąsiednimi odcinkami; dalsze skutki biegną przez dotknięte kursy i ich symulowane bloki. Ścieżki przez linie spoza zakresu zastępuje bank calib i nie przenoszą one interwencji do ponownie wchodzącego kursu.

Wniosek: lokalny półgodzinny skok czasu przejazdu pozostawia w modelu skutki po jego zakończeniu, ale większość kursów dotkniętych progiem 30 s jest eksponowana bezpośrednio. Przy +300 s średnia liczba dalszych dotkniętych kursów wynosi 2,73 dla wybranego korytarza i 4,89 dla wybranego hotspotu 27 linii. Nie należy przedstawiać tego jako empirycznie zmierzonego zasięgu miejskiego ani wyniku dla całej sieci.

### Artefakty, koszt i sprawdzenie S2

- Korytarz: `data/processed/scenarios/m5-s2-corridor-v1`, manifest SHA-256 `925e4c61efb2d3ae7647bb3dcb247fb042d3e96aa5fd0828b31cd92ef545b33c`; analiza `metrics-3d975fe65e8ce1f7`, SHA `13d5d677f940b89548f1608fdb3bfb866e6f829d8a3bc8c01f5986d08bea988d`. Tabela metryk ma 80 640 wierszy. Czas całego polecenia: 195,22 s.
- Podzbiór 27 linii: `data/processed/scenarios/m5-s2-network27-v1`, manifest SHA-256 `c6dbbc1c25b415979512519aa0376101aa164dea6f55988dc674a4ca7b0bdde5`; analiza `metrics-acdc05001dce8648`, SHA `5f4c93efb129a82a2f6431c6c6fc05f04962fd7f9dc205d92eb3c42185a78be3`. Tabela metryk ma 655 200 wierszy. Czas całego polecenia: 755,17 s.
- W każdym katalogu raport jest w `reports/<identyfikator-analizy>/index.html`, mapy i profile w `shock-map.png` oraz `shock-recovery.png`; ekspozycja w partycjach `exposure.parquet`, profile w analizie `impact-profiles.parquet`, kontrole w `checks.json`. Artefakty pozostają lokalne w ignorowanym `data/`.
- Wszystkie 180 par przeszły kontrolę SHA, zgodności kluczy/seedów i dokładnej tożsamości wariantu zerowego. Monotoniczność wymuszenia potwierdzono z tolerancją 1 µs; największe ujemne różnice zaokrągleń wyniosły około 1,52 ns i wynikają z sumowania/subtrakcji prefiksów w szybkiej ścieżce. Nie wpływają na próg 30 s ani wnioski.
- Wznowienie ukończonego korytarza zachowało wszystkie 90 plików zdarzeń bez ponownego zapisu. Wykresy obu zakresów sprawdzono wizualnie.
- 49 testów M5, w tym 14 nowych dla S2; pełna regresja 446 testów zaliczona. Ruff i `git diff --check` bez uwag. Uwagę niezależnego przeglądu dotyczącą przypięcia mapy do SHA wejść analizy odtworzono RED i poprawiono GREEN. Optymalizacja budowania zbiorów macierzy zachowała wszystkie miary rzeczywistej pary smoke.

## S3 — częstotliwość i przebudowa obiegów (#31, 22.10.2026)

Zrealizowano dwa pełne eksperymenty: korytarz sześciu linii i podzbiór 27 linii, w obu interwencja na 179 w dwóch kierunkach. Zamrożona migawka `m3-a-corridor-v2`, rejestr `m4-scaleout-v2/registries/batch-017`, silnik fast (gamma=0), seed bazowy 405, dni 06/08/14.10.2026, po 30 replikacji i cztery warianty. W każdym zakresie jest 90 kompletnych sparowanych replikacji i 360 realizacji; nie są to wyniki smoke.

### Rozkład i zasoby

Interwencja dotyczy odjazdów 05:00–23:00; grupowanie po linii, kierunku i pełnym wzorcu przystanków. Usuwamy co czwarty kurs wewnętrzny albo dodajemy kurs w połowie co czwartej dodatniej przerwy, z zachowaniem skrajnych kursów i kursów poza oknem. Statystyki poniżej dotyczą całej doby. Oryginalny GTFS jest punktem odniesienia dla całkowitego efektu; główne efekty częstotliwości odnoszą się do `reblock_control`, czyli tego samego rozkładu z przebudowanymi obiegami.

We wszystkich trzech dniach statystyki rozkładowe 179 są identyczne:

- `baseline`: 246 kursów (0,00% względem GTFS), 15 bloków, szczyt 12 równoczesnych kursów; mediana/p90 odstępu 600,00/600,00 s; suma czasów kursów 152,90 h i zajęcia bloków 236,85 h.
- `reblock_control`: 246 kursów (0,00% względem GTFS), 13 bloków, szczyt 12 równoczesnych kursów; mediana/p90 odstępu 600,00/600,00 s; suma czasów kursów 152,90 h i zajęcia bloków 206,48 h.
- `fewer`: 188 kursów (-23,58% względem GTFS), 11 bloków, szczyt 10 równoczesnych kursów; mediana/p90 odstępu 600,00/1200,00 s; suma czasów kursów 116,50 h i zajęcia bloków 176,18 h.
- `more`: 305 kursów (23,98% względem GTFS), 17 bloków, szczyt 16 równoczesnych kursów; mediana/p90 odstępu 420,00/600,00 s; suma czasów kursów 189,80 h i zajęcia bloków 267,38 h.

Bloki wyznacza deterministyczny algorytm zachłanny, wymagający tego samego terminala i co najmniej 360 s obrotu. Liczba bloków nie jest dowodem minimalnej floty. Szczyt jednoczesnych kursów nie uwzględnia obrotów ani przejazdów technicznych; zajęcie bloku obejmuje jego przerwy w zakresie, bez pracy zajezdni i kierowców. Parametr 360 s jest założeniem operacyjnym, nie ponownym fitem parametru pętli.

### Efekt częstotliwości na 179

Efekt = wariant minus `reblock_control`. Najpierw liczymy statystykę dnia/replikacji, następnie równo ważymy trzy dni i bootstrapujemy całe sparowane replikacje (1000 losowań, 95% CI Monte Carlo). To zmiana średniej dziennych statystyk, nie wspólna mediana wszystkich dni.

- `fewer`: W: efekt 134,00 s, CI [133,22; 134,76] s; wartość wariantu 418,03 s; mediana opóźnienia: efekt -12,87 s, CI [-14,85; -10,83] s; wartość wariantu 208,33 s; p90 opóźnienia: efekt -19,50 s, CI [-22,42; -16,47] s; wartość wariantu 456,69 s; sigma_e: efekt 8,74 s, CI [6,73; 10,88] s; wartość wariantu 118,49 s.
- `more`: W: efekt -18,70 s, CI [-20,51; -16,97] s; wartość wariantu 265,33 s; mediana opóźnienia: efekt 23,90 s, CI [21,08; 26,71] s; wartość wariantu 245,11 s; p90 opóźnienia: efekt 72,83 s, CI [59,00; 87,57] s; wartość wariantu 549,02 s; sigma_e: efekt 77,72 s, CI [66,41; 89,28] s; wartość wariantu 187,47 s.

### Wpływ samej przebudowy i zakresu sieci

- Sama przebudowa wobec GTFS, W: 3,98 s, CI [3,32; 4,68] s.
- Sama przebudowa wobec GTFS, mediana opóźnienia: 26,78 s, CI [23,96; 29,39] s.
- Sama przebudowa wobec GTFS, p90 opóźnienia: 43,29 s, CI [38,20; 48,58] s.
- Sama przebudowa wobec GTFS, sigma_e: 21,06 s, CI [17,98; 24,35] s.

Wyniki efektów 179 w obu zakresach są zgodne do maksymalnej różnicy 5.43e-11 s dla metryk sekundowych. Kontrola zdarzeń pierwszej replikacji każdego dnia wykazała maksymalną zmianę opóźnienia linii poza 179 względem baseline 2.56e-09 s. Przy gamma=0 i braku innych linii w przebudowanych blokach nie ma mechanizmu oddziaływania dodanych autobusów przez ruch uliczny; różnice na nietkniętych liniach mieszczą się w tolerancji numerycznej 1 µs. Nie przedstawiamy podzbioru 27 linii jako całej sieci Krakowa.

### Artefakty i weryfikacja

- `corridor`: `data/processed/scenarios/m5-s3-corridor-v1`, 8 327 250 zdarzeń; manifest SHA-256 `cad388610e2fe407aa146350fc00e7858497703f3ce09626714edd20cd24de3f`; analiza `metrics-7b37622e3b02b5fd`, SHA `73e13f1b220cea2ad5f7152d3556f04767d35e578ce76afba5c25c331a01ddc3`. Czas pełnego polecenia 246,69 s (oba zakresy wykonywane równolegle).
- `network27`: `data/processed/scenarios/m5-s3-network27-v1`, 32 676 210 zdarzeń; manifest SHA-256 `27a37f3ce039fbd4ff92742d5e724a00e3903409ef5d33ae1f0bee117bd858b4`; analiza `metrics-557221e18f8b70ca`, SHA `b5338c05ec364bc835de3827f5eb0a7a68680d2b7da4a1d680a28eb156114a49`. Czas pełnego polecenia 780,79 s (oba zakresy wykonywane równolegle).

Raporty HTML znajdują się w `reports/<analiza>/index.html`; `resources.csv`, `frequency-headways.png`, `frequency-blocks.png`, `effects.png` i `sigma-position.png` pokazują zasoby i efekty. Plany są osobne dla dnia/wariantu, z lineage i audytem w partycji wejść. `checks.json` zawiera kontrolę SHA wszystkich 180 par obu zakresów, liczebności, kluczy własnych planów dla pierwszej replikacji każdego dnia oraz zgodności terminali i obrotów całych zapisanych audytów. Dane i obrazy pozostają lokalne w ignorowanym `data/`.

CRN zachowuje istniejące losowania po identyfikatorach kursu/zdarzenia, a nowe kursy mają niezależne strumienie z lokalnymi parametrami; efekt dnia i u są wspólne. Testy odtwarzają też zmianę liczby i kolejności zdarzeń, mieszane bloki, odrzucenie brakującego zakresu i horyzontu, uszkodzenie poprawnego Parquet oraz wznowienie. Pełna regresja: 499 testów, w tym 26 nowych; Ruff bez uwag. Niezależny przegląd wykrył błędny audyt rezerw starej sieci i pomijanie dni bez wsparcia na wykresie; oba naprawiono po odtworzeniu w testach RED→GREEN. Poprawiono też etykietę dozwolonej pojedynczej referencji innej niż baseline. Pozostaje drobna optymalizacja powtarzanej kontroli SHA/odczytu planów; obecne sprawdzanie integralności pozostaje włączone.

### Interpretacja i ograniczenia

W tym eksperymencie częstszy wariant skraca W o 18,70 s względem kontroli (CI [−20,51; −16,97] s), ale zwiększa medianę opóźnienia o 23,90 s i sigma_e o 77,72 s. Algorytm przydziela mu 17 zamiast 13 bloków linii 179. Rzadszy wariant zwiększa W o 134,00 s, mimo niższej mediany opóźnienia. Nie ma więc wspólnego polepszenia wszystkich miar. Większa liczba kursów skraca rozkładowe odstępy, lecz jej wpływ na rozrzut i opóźnienia wynika także z przyjętych obiegów i reguły pętli. Właśnie dlatego pokazujemy osobno kontrolę przebudowy. CI opisuje niepewność Monte Carlo warunkową na zamrożonym modelu i trzech dniach; nie uwzględnia błędu kalibracji, reprezentatywności dni ani niepewności algorytmu obiegów. W przybliża oczekiwanie losowo przychodzących pasażerów na kompletnych odstępach, bez popytu, pojemności i czasu wymiany pasażerów. Nie szacujemy zmian kongestii, kosztu pieniężnego ani minimalnej floty. Po nowej kalibracji cały baseline, kontrolę i oba warianty należy przeliczyć razem.

## S4/S5 - holding i selektywny priorytet na 179 (#32)

Ukończono cztery oddzielne eksperymenty: S4 i S5, każdy w kontekście reference i candidate. Każdy ma cztery dni oceny (06/08/14/26.10.2026), N=30 na dzień i 120 sparowanych replikacji; łącznie 480 par, 2160 realizacji i 13 018 320 zdarzeń. Bank brzegowy pochodzi tylko z 11 dni calib. Modele są zamrożone, gamma=0, minimum jazdy 1 s; kandydat nie zastępuje aktywnego modelu. Dni były wcześniej używane do oceny, więc nie jest to nowy nieoglądany hold-out. Definicje, geometria i polecenia: [SCENARIUSZE.md](../model/SCENARIUSZE.md#s4s5---holding-i-selektywny-priorytet-32).

Efekt oznacza wariant minus własny baseline w danym kontekście. Przedziały poniżej to 95% CI Monte Carlo (1000 bootstrapów, seed 1421) całych sparowanych replikacji po równym uśrednieniu dni. Nie łączymy modeli. W opisuje oczekiwanie przy losowych przyjściach na podstawie kompletnych rzeczywistych odstępów, bez ważenia popytem. Ujemny efekt W lub sigma_e oznacza zmniejszenie miary. Nie jest to empiryczna ocena wdrożenia interwencji.

### S4 - reference

Poniżej efekty W i sigma_e w sekundach na trzech kolejnych przystankach za kontrolą, osobno dla obu kierunków; zapis: efekt [dolna; górna granica CI].

- `hold30`, kierunek 0: +1: W -2.266 [-2.317; -2.217], sigma_e -13.973 [-14.184; -13.753]; +2: W -2.276 [-2.329; -2.227], sigma_e -13.727 [-13.948; -13.509]; +3: W -2.276 [-2.331; -2.225], sigma_e -13.500 [-13.720; -13.277].
- `hold30`, kierunek 1: +1: W -2.074 [-2.140; -2.007], sigma_e -15.013 [-15.285; -14.713]; +2: W -2.084 [-2.145; -2.019], sigma_e -14.697 [-14.959; -14.409]; +3: W -2.098 [-2.163; -2.025], sigma_e -14.393 [-14.655; -14.114].
- `hold60`, kierunek 0: +1: W -3.835 [-3.918; -3.753], sigma_e -25.366 [-25.760; -24.981]; +2: W -3.848 [-3.930; -3.763], sigma_e -24.827 [-25.213; -24.432]; +3: W -3.853 [-3.936; -3.764], sigma_e -24.366 [-24.756; -23.991].
- `hold60`, kierunek 1: +1: W -3.339 [-3.450; -3.214], sigma_e -26.421 [-26.936; -25.852]; +2: W -3.349 [-3.458; -3.228], sigma_e -25.697 [-26.197; -25.146]; +3: W -3.363 [-3.471; -3.239], sigma_e -25.027 [-25.511; -24.492].
- `hold120`, kierunek 0: +1: W -5.661 [-5.780; -5.524], sigma_e -41.808 [-42.467; -41.128]; +2: W -5.678 [-5.800; -5.540], sigma_e -40.645 [-41.281; -39.960]; +3: W -5.694 [-5.822; -5.553], sigma_e -39.687 [-40.339; -38.960].
- `hold120`, kierunek 1: +1: W -4.461 [-4.622; -4.275], sigma_e -40.477 [-41.321; -39.473]; +2: W -4.479 [-4.634; -4.303], sigma_e -38.973 [-39.842; -38.014]; +3: W -4.487 [-4.655; -4.301], sigma_e -37.624 [-38.433; -36.686].

Koszty i efekty na pełnych kursach: średnie po dniach statystyki dzienne, nie statystyki połączonej puli zdarzeń. Suma holdingu to sekundy pojazdu na dzień; mediana/p90 obejmują także kursy z zerowym holdingiem.

- `hold30`: suma holdingu 3541.670 s, efekt/CI 3541.670 [3512.164; 3571.295] s; mediana postoju na kurs 10.588 s, efekt/CI 10.588 [9.623; 11.573] s; p90 postoju na kurs 30.000 s, efekt/CI 30.000 [30.000; 30.000] s; aktywne decyzje 134.49/dzień; mediana czasu kursu: efekt/CI 15.520 [14.649; 16.337] s; p90 czasu kursu: efekt/CI 14.359 [13.241; 15.493] s; średnie opóźnienie startów następców: efekt/CI 0.842 [0.754; 0.932] s.
- `hold60`: suma holdingu 7072.982 s, efekt/CI 7072.982 [7018.446; 7127.734] s; mediana postoju na kurs 25.503 s, efekt/CI 25.503 [24.654; 26.385] s; p90 postoju na kurs 60.000 s, efekt/CI 60.000 [60.000; 60.000] s; aktywne decyzje 150.92/dzień; mediana czasu kursu: efekt/CI 30.586 [29.199; 31.768] s; p90 czasu kursu: efekt/CI 29.741 [28.249; 31.177] s; średnie opóźnienie startów następców: efekt/CI 1.839 [1.658; 2.023] s.
- `hold120`: suma holdingu 14087.325 s, efekt/CI 14087.325 [13975.580; 14198.492] s; mediana postoju na kurs 55.205 s, efekt/CI 55.205 [54.024; 56.344] s; p90 postoju na kurs 120.000 s, efekt/CI 120.000 [120.000; 120.000] s; aktywne decyzje 178.62/dzień; mediana czasu kursu: efekt/CI 60.405 [58.761; 61.952] s; p90 czasu kursu: efekt/CI 60.673 [58.149; 63.194] s; średnie opóźnienie startów następców: efekt/CI 4.347 [3.953; 4.754] s.

### S4 - candidate

Poniżej efekty W i sigma_e w sekundach na trzech kolejnych przystankach za kontrolą, osobno dla obu kierunków; zapis: efekt [dolna; górna granica CI].

- `hold30`, kierunek 0: +1: W -2.992 [-3.051; -2.930], sigma_e -14.744 [-14.941; -14.534]; +2: W -3.020 [-3.075; -2.965], sigma_e -14.400 [-14.584; -14.183]; +3: W -3.031 [-3.092; -2.968], sigma_e -14.059 [-14.259; -13.830].
- `hold30`, kierunek 1: +1: W -2.825 [-2.946; -2.691], sigma_e -15.582 [-16.005; -15.140]; +2: W -2.840 [-2.959; -2.712], sigma_e -15.138 [-15.539; -14.745]; +3: W -2.851 [-2.964; -2.730], sigma_e -14.778 [-15.162; -14.389].
- `hold60`, kierunek 0: +1: W -5.229 [-5.341; -5.109], sigma_e -27.338 [-27.766; -26.885]; +2: W -5.272 [-5.380; -5.167], sigma_e -26.608 [-27.003; -26.164]; +3: W -5.287 [-5.404; -5.166], sigma_e -25.869 [-26.288; -25.383].
- `hold60`, kierunek 1: +1: W -4.678 [-4.893; -4.457], sigma_e -27.759 [-28.495; -26.965]; +2: W -4.698 [-4.912; -4.476], sigma_e -26.792 [-27.506; -26.026]; +3: W -4.706 [-4.914; -4.493], sigma_e -26.000 [-26.698; -25.253].
- `hold120`, kierunek 0: +1: W -8.098 [-8.309; -7.882], sigma_e -46.739 [-47.662; -45.810]; +2: W -8.162 [-8.352; -7.974], sigma_e -45.219 [-45.971; -44.404]; +3: W -8.178 [-8.382; -7.979], sigma_e -43.667 [-44.474; -42.823].
- `hold120`, kierunek 1: +1: W -6.565 [-6.887; -6.220], sigma_e -43.637 [-44.892; -42.302]; +2: W -6.613 [-6.945; -6.271], sigma_e -41.788 [-43.115; -40.493]; +3: W -6.624 [-6.953; -6.295], sigma_e -40.326 [-41.666; -39.033].

Koszty i efekty na pełnych kursach: średnie po dniach statystyki dzienne, nie statystyki połączonej puli zdarzeń. Suma holdingu to sekundy pojazdu na dzień; mediana/p90 obejmują także kursy z zerowym holdingiem.

- `hold30`: suma holdingu 3546.191 s, efekt/CI 3546.191 [3517.913; 3576.522] s; mediana postoju na kurs 10.271 s, efekt/CI 10.271 [9.104; 11.488] s; p90 postoju na kurs 30.000 s, efekt/CI 30.000 [30.000; 30.000] s; aktywne decyzje 131.98/dzień; mediana czasu kursu: efekt/CI 15.501 [14.505; 16.596] s; p90 czasu kursu: efekt/CI 14.347 [12.834; 15.913] s; średnie opóźnienie startów następców: efekt/CI 1.871 [1.774; 1.975] s.
- `hold60`: suma holdingu 7091.072 s, efekt/CI 7091.072 [7023.124; 7162.047] s; mediana postoju na kurs 24.938 s, efekt/CI 24.938 [23.479; 26.455] s; p90 postoju na kurs 60.000 s, efekt/CI 60.000 [60.000; 60.000] s; aktywne decyzje 145.65/dzień; mediana czasu kursu: efekt/CI 30.911 [29.063; 32.824] s; p90 czasu kursu: efekt/CI 27.550 [25.242; 29.928] s; średnie opóźnienie startów następców: efekt/CI 3.888 [3.686; 4.100] s.
- `hold120`: suma holdingu 14171.966 s, efekt/CI 14171.966 [14036.445; 14310.390] s; mediana postoju na kurs 54.619 s, efekt/CI 54.619 [53.202; 56.152] s; p90 postoju na kurs 120.000 s, efekt/CI 120.000 [120.000; 120.000] s; aktywne decyzje 171.08/dzień; mediana czasu kursu: efekt/CI 59.915 [57.776; 62.113] s; p90 czasu kursu: efekt/CI 56.224 [53.705; 58.854] s; średnie opóźnienie startów następców: efekt/CI 8.380 [7.930; 8.855] s.

### S5 - reference

Poniżej efekty W i sigma_e w sekundach na trzech kolejnych przystankach za kontrolą, osobno dla obu kierunków; zapis: efekt [dolna; górna granica CI].

- `eta075`, kierunek 0: +1: W -0.027 [-0.032; -0.021], sigma_e -0.144 [-0.170; -0.118]; +2: W -0.028 [-0.034; -0.023], sigma_e -0.146 [-0.174; -0.121]; +3: W -0.028 [-0.034; -0.023], sigma_e -0.145 [-0.172; -0.121].
- `eta075`, kierunek 1: +1: W -0.032 [-0.038; -0.026], sigma_e -0.197 [-0.230; -0.158]; +2: W -0.032 [-0.037; -0.027], sigma_e -0.194 [-0.226; -0.154]; +3: W -0.032 [-0.037; -0.027], sigma_e -0.188 [-0.220; -0.149].
- `eta05`, kierunek 0: +1: W -0.047 [-0.058; -0.035], sigma_e -0.252 [-0.303; -0.199]; +2: W -0.050 [-0.060; -0.038], sigma_e -0.257 [-0.311; -0.207]; +3: W -0.050 [-0.061; -0.039], sigma_e -0.254 [-0.308; -0.207].
- `eta05`, kierunek 1: +1: W -0.057 [-0.068; -0.046], sigma_e -0.350 [-0.417; -0.273]; +2: W -0.057 [-0.067; -0.046], sigma_e -0.344 [-0.407; -0.264]; +3: W -0.057 [-0.067; -0.046], sigma_e -0.333 [-0.397; -0.256].

Koszty i efekty na pełnych kursach: średnie po dniach statystyki dzienne, nie statystyki połączonej puli zdarzeń.

- `eta075`: mediana czasu kursu: efekt/CI -0.003 [-0.153; 0.137] s; p90 czasu kursu: efekt/CI -0.048 [-0.184; 0.090] s; średnie opóźnienie startów następców: efekt/CI -0.006 [-0.009; -0.002] s.
- `eta05`: mediana czasu kursu: efekt/CI 0.044 [-0.229; 0.313] s; p90 czasu kursu: efekt/CI -0.062 [-0.297; 0.179] s; średnie opóźnienie startów następców: efekt/CI -0.010 [-0.018; -0.003] s.

Diagnostyka odcinków: wartość wariantu oraz efekt [CI] względem baseline. Częstość minimum jest ułamkiem, czasy są w sekundach.

- `priority:exposed`, `baseline`: średnia jazdy 99.35869, efekt/CI 0.00000 [0.00000; 0.00000]; p90 jazdy 158.11696, efekt/CI 0.00000 [0.00000; 0.00000]; częstość minimum 0.00403, efekt/CI 0.00000 [0.00000; 0.00000].
- `priority:exposed`, `eta075`: średnia jazdy 99.35773, efekt/CI -0.00095 [-0.01747; 0.01740]; p90 jazdy 157.88682, efekt/CI -0.23015 [-0.32580; -0.13263]; częstość minimum 0.00364, efekt/CI -0.00039 [-0.00070; -0.00011].
- `priority:exposed`, `eta05`: średnia jazdy 99.35736, efekt/CI -0.00133 [-0.03409; 0.03539]; p90 jazdy 157.76645, efekt/CI -0.35052 [-0.54101; -0.16169]; częstość minimum 0.00368, efekt/CI -0.00035 [-0.00067; -0.00004].
- `priority:other`, `baseline`: średnia jazdy 111.16449, efekt/CI 0.00000 [0.00000; 0.00000]; p90 jazdy 186.17285, efekt/CI 0.00000 [0.00000; 0.00000]; częstość minimum 0.00331, efekt/CI 0.00000 [0.00000; 0.00000].
- `priority:other`, `eta075`: średnia jazdy 111.16449, efekt/CI -0.00000 [-0.00000; 0.00000]; p90 jazdy 186.17285, efekt/CI 0.00000 [0.00000; 0.00000]; częstość minimum 0.00331, efekt/CI 0.00000 [0.00000; 0.00000].
- `priority:other`, `eta05`: średnia jazdy 111.16449, efekt/CI -0.00000 [-0.00000; 0.00000]; p90 jazdy 186.17285, efekt/CI 0.00000 [0.00000; 0.00000]; częstość minimum 0.00331, efekt/CI 0.00000 [0.00000; 0.00000].

### S5 - candidate

Poniżej efekty W i sigma_e w sekundach na trzech kolejnych przystankach za kontrolą, osobno dla obu kierunków; zapis: efekt [dolna; górna granica CI].

- `eta075`, kierunek 0: +1: W -0.164 [-0.188; -0.140], sigma_e -0.730 [-0.835; -0.635]; +2: W -0.166 [-0.191; -0.142], sigma_e -0.727 [-0.830; -0.632]; +3: W -0.164 [-0.190; -0.139], sigma_e -0.714 [-0.819; -0.619].
- `eta075`, kierunek 1: +1: W -0.198 [-0.221; -0.176], sigma_e -1.006 [-1.105; -0.917]; +2: W -0.193 [-0.216; -0.170], sigma_e -0.961 [-1.064; -0.867]; +3: W -0.193 [-0.217; -0.172], sigma_e -0.944 [-1.048; -0.844].
- `eta05`, kierunek 0: +1: W -0.280 [-0.329; -0.233], sigma_e -1.252 [-1.461; -1.061]; +2: W -0.286 [-0.336; -0.237], sigma_e -1.250 [-1.456; -1.059]; +3: W -0.289 [-0.343; -0.238], sigma_e -1.228 [-1.438; -1.036].
- `eta05`, kierunek 1: +1: W -0.347 [-0.394; -0.305], sigma_e -1.773 [-1.965; -1.602]; +2: W -0.336 [-0.381; -0.293], sigma_e -1.691 [-1.890; -1.507]; +3: W -0.338 [-0.384; -0.296], sigma_e -1.661 [-1.861; -1.472].

Koszty i efekty na pełnych kursach: średnie po dniach statystyki dzienne, nie statystyki połączonej puli zdarzeń.

- `eta075`: mediana czasu kursu: efekt/CI -0.162 [-0.532; 0.247] s; p90 czasu kursu: efekt/CI -0.070 [-0.457; 0.356] s; średnie opóźnienie startów następców: efekt/CI -0.027 [-0.042; -0.013] s.
- `eta05`: mediana czasu kursu: efekt/CI -0.368 [-1.069; 0.336] s; p90 czasu kursu: efekt/CI -0.093 [-0.923; 0.743] s; średnie opóźnienie startów następców: efekt/CI -0.046 [-0.074; -0.016] s.

Diagnostyka odcinków: wartość wariantu oraz efekt [CI] względem baseline. Częstość minimum jest ułamkiem, czasy są w sekundach.

- `priority:exposed`, `baseline`: średnia jazdy 99.82018, efekt/CI 0.00000 [0.00000; 0.00000]; p90 jazdy 160.91675, efekt/CI 0.00000 [0.00000; 0.00000]; częstość minimum 0.00847, efekt/CI 0.00000 [0.00000; 0.00000].
- `priority:exposed`, `eta075`: średnia jazdy 99.79569, efekt/CI -0.02449 [-0.06533; 0.01866]; p90 jazdy 159.96849, efekt/CI -0.94826 [-1.17478; -0.73129]; częstość minimum 0.00644, efekt/CI -0.00203 [-0.00259; -0.00151].
- `priority:exposed`, `eta05`: średnia jazdy 99.78367, efekt/CI -0.03651 [-0.11728; 0.04963]; p90 jazdy 159.16853, efekt/CI -1.74822 [-2.07872; -1.41469]; częstość minimum 0.00508, efekt/CI -0.00340 [-0.00417; -0.00256].
- `priority:other`, `baseline`: średnia jazdy 111.76901, efekt/CI 0.00000 [0.00000; 0.00000]; p90 jazdy 188.35739, efekt/CI 0.00000 [0.00000; 0.00000]; częstość minimum 0.00661, efekt/CI 0.00000 [0.00000; 0.00000].
- `priority:other`, `eta075`: średnia jazdy 111.76901, efekt/CI -0.00000 [-0.00000; 0.00000]; p90 jazdy 188.35739, efekt/CI 0.00000 [0.00000; 0.00000]; częstość minimum 0.00661, efekt/CI 0.00000 [0.00000; 0.00000].
- `priority:other`, `eta05`: średnia jazdy 111.76901, efekt/CI 0.00000 [0.00000; 0.00000]; p90 jazdy 188.35739, efekt/CI 0.00000 [0.00000; 0.00000]; częstość minimum 0.00661, efekt/CI 0.00000 [0.00000; 0.00000].

### Artefakty, czas i sprawdzenia

Przed pełnymi przebiegami wykonano cztery audyty i po jednej replikacji na każdy dzień/kontekst, następnie powtórzono smoke po poprawkach przeglądu w osobnych katalogach `*-smoke-v2`. Z pomiaru przygotowania, czterech par, metryk i renderowania oszacowano pełny koszt na 219-275 s na eksperyment. Zakresu ani parametrów nie wybierano według korzystniejszych efektów. Czasy pełnych poleceń poniżej dotyczą lokalnego uruchamiania po dwóch eksperymentach równolegle.

- `m5-s4-reference-v1`: 120 par  600 realizacji  3 616 200 zdarzeń  248.65 s; SHA manifestu `4e7197ebedfbd0d67f47bd560b6c1aa486ecbeb6b9996e46208015015a179e9f`; analiza `metrics-72ab1c884a036f16`  SHA `693bc58bddcfef9ddf29169b748f8b7a4e6dab213120194866dff9031897fe85`.
- `m5-s4-candidate-v1`: 120 par  600 realizacji  3 616 200 zdarzeń  248.53 s; SHA manifestu `714a400180f6cfa630479a03350a14d4a518eba081d9f3668c40bff712cf7051`; analiza `metrics-f1a31eccccee6070`  SHA `9a89fdd2f23015f458fcd3054ae941ccfa7073f06a91e30e46c96f9a0d2814a8`.
- `m5-s5-reference-v1`: 120 par  480 realizacji  2 892 960 zdarzeń  212.20 s; SHA manifestu `1990c146e9f71e2f63c97d5bb9ecb71e235a5327eda408d4738beb64732e4b55`; analiza `metrics-4a4c32cac31eaa20`  SHA `51367f826b7d01031bb84b1b3ae636b30222687a2031f29eed59d8f4810a1eeb`.
- `m5-s5-candidate-v1`: 120 par  480 realizacji  2 892 960 zdarzeń  213.58 s; SHA manifestu `5f5c73a40c75822f87ced4aaf7aad48995cea00c43ba9f6ed76891aa21f5a055`; analiza `metrics-4d6f0882aa0cef79`  SHA `212f445b428e4dd67d77b243b85a8cdd59ab077da07368d06071d1d6c5778dc0`.

Źródła wspólne: calib SHA `71a99bdc705911f43b5b10859bd44c61395a8d32b0667537d315c1d3b9092aae`, ocena SHA `4016a6d765696a1c9c99cbf8f9f549c461dea2b18e360edc03f23ffc165034fa`. Model reference SHA `dd63e3798b13062394b68378f426ff6a9c7d52a50714ef479da7d2509dbafe01`, candidate SHA `93fab463fa983ee4343e4ad99d2b36f7a22cb51ae84370c69fb5b58f9452c917`. Każdy run jest w `data/processed/scenarios/`, z raportem `reports/<analiza>/index.html`, pełną tabelą CSV/Parquet, wykresem wrażliwości i kosztem. Dane i obrazy pozostają poza Gitem.

Każdy `checks.json` potwierdza SHA wejść, analizy i wszystkich 120 partycji, kompletne unikalne klucze własnego planu dla wszystkich wariantów/replikacji, dokładną tożsamość kontroli hold0/eta1 z baseline, skończone czasy i nieujemne postoje, jazdę co najmniej 1 s, gotowość pojazdu między kursami, limity i przyczynową formułę holdingu. Wznowiono wszystkie cztery przebiegi: wszystkie mtime plików partycji pozostały identyczne. Kopia `verify_results.py` w katalogu run odtwarza kontrolę przez `uv run <run>/verify_results.py <run> <YAML>`, przy zgodnej tożsamości kodu. `execution.log` i `cost-estimate.txt` zachowują pomiary.

Pełna regresja: 675 testów (43 więcej niż baza), Ruff i format produkcji oraz zmienionych testów bez uwag. Świeży niezależny przegląd wykrył trzy istotne problemy: brak kontroli pochodzenia treningu modelu, brak związania kopii archiwalnych z wcześniej sprawdzonym SHA oraz przejście między kursami z dodatnim pierwszym postojem. Odtworzono siedem porażek regresji, poprawiono wszystkie trzy przyczyny i ponowiono pełną regresję oraz rzeczywiste smoke przed pełnymi wynikami. Brak odłożonych uwag krytycznych lub drobnych z tego przeglądu.

### Wnioski i ograniczenia

S4 poprawia regularność za kontrolą w obu kontekstach, ale wymaga dodatkowego postoju i wydłuża kursy. Dla limitu 60 s model reference daje na pierwszym przystanku efekty W -3,835 s (kierunek 0) i -3,339 s (kierunek 1), przy wzroście mediany czasu kursu o 30,586 s. W candidate są to -5,229/-4,678 s i +30,911 s. Większy limit zwiększa efekt i koszt; nie wyznaczamy optimum bez popytu i wyceny czasu pasażerów.

S5 daje znacznie mniejszy efekt od holdingu: przy q=0,5 W na pierwszym przystanku za kontrolą zmienia się o -0,047/-0,057 s (reference) i -0,280/-0,347 s (candidate) w kierunkach 0/1. Przedziały efektu średniej jazdy na masce oraz mediany czasu całego kursu obejmują zero w obu kontekstach. Niewielki efekt regularności w symulacji nie dowodzi praktycznie istotnego skrócenia podróży. Skalowanie podpisanego eta zmniejsza zarówno dodatnie, jak i ujemne wahania, dlatego nie gwarantuje skrócenia czasu jazdy. Utrzymano dryf i inne źródła zmienności. Wynik na dwóch odcinkach nie jest dowodem skuteczności konkretnego buspasa ani prognozą zysku dla całej linii.

Wszystkie wyniki są warunkowe na stałych parametrach i wybranych dniach. CI nie zawiera niepewności kalibracji, reprezentatywności próby, nieznanego popytu i pojemności ani sprzężenia z kongestią. Różnica wielkości efektów między reference i candidate pokazuje wrażliwość na kontekst modelu; nie jest rankingiem jakości modeli. Po nowych danych/modelu tworzymy nową wersję protokołu i przeliczamy baseline oraz warianty razem, bez ponownego implementowania mechanizmu. Analizy progu, kaskad i zbijania z sekcji E M5 pozostają otwarte.

## #33 - stan implementacji skanu

Dodano runner sparowanej siatki zapasu i amplitudy zakłócenia, testy oraz diagnostyczny smoke. [Szczegółowy stan i ograniczenia](M5_33_SMOKE.md) rozdzielają ukończoną infrastrukturę od pełnych wyników: N=30 nie uruchomiono z powodu naruszeń chronologii modelu historycznego. Nie wyznaczono progu ani nie zamknięto #33.

## #33 - chronologiczny baseline C1

[Ocena C1](M5_33_BASELINE_CHRONO.md) obejmuje city i network27, trzy dni i trzy replikacje. Zniknęły naruszenia chronologii w sprawdzonych realizacjach, ale porównania z obserwacjami nie wskazują jednolitej przewagi modelu. To nie nowa kalibracja ani pełny skan progu. Przed N=30 trzeba fizycznie zdefiniować zmianę zapasu przy uwzględnieniu rozkładu i obiegów.

## #33 - fizyczny rozkład C2, etap audytu

Dodano [24 deterministyczne warianty C2](M5_33_ROZKLAD_C2.md) na trzech dniach, bez skanu szoku. Zero nakładań planowych kursów; zmiany przerw zgodne z godzinami i bilansem długości obiegów. Kontrola normalizacji dodaje 12,34 h obiegów dziennie; globalne m=2 dodaje około 3069-3070 h względem GTFS i przesuwa część kursów o 11,92 h. To duża zmiana godzin oferty, a nie poprawa punktualności przy zachowaniu rozkładu. #33 pozostaje otwarte; następny etap wymaga jawnej ekspozycji szoku i kontrastu względem kontroli C2.

## #33 - sparowany smoke C2 z szokiem

[Smoke C2](M5_33_C2_SMOKE.md) ukończony: 288 logicznych realizacji, trzy dni, dwa zakresy, trzy odcinki i osiem mnożników, N=1/dzień. Wszystkie kontrole chronologii, dawki, kohorty, SHA i wznowienia zaliczone; 706 testów. Wynik nie wyznacza progu: nowe godziny zmieniają ekspozycję i zasięg nie musi maleć monotonicznie. Do izolacji pochłaniania potrzebny jest osobny eksperyment ze stałymi źródłowymi kursami; pełne #33 pozostaje otwarte.

## #33 - C3 ze stałymi źródłami i tłem

[C3 ukończony diagnostycznie](M5_33_STALE_ZRODLA.md): 864 logiczne realizacje, N=3/dzień, stałe źródła i dawka, bez naruszeń chronologii. Kontrola m=1 identyczna ze zdarzeniami C2; 713 testów zaliczonych. Przy A=300 s rezerwa m=0,25 nasila propagację, a podwojenie względem m=1 zmniejsza zasięg city średnio o mniej niż jeden kurs dla każdej z trzech kotwic. To opis warunkowy przy dużym koszcie zmiany oferty, bez CI i bez wyznaczenia progu. Pełne N=30 i szersza siatka amplitud pozostają do wykonania; #33 otwarte.
