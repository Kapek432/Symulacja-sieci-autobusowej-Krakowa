# Wyniki M5 — scenariusze

## Zakres ukończonego eksperymentu

Ukończono infrastrukturę #27, metryki #28, pierwszy eksperyment S1 (#29) i S2 na korytarzu oraz 27 liniach (#30), a także S3 (#31) w obu zakresach. Nie oznacza to ukończenia całego M5: S4–S5 oraz analizy progu, kaskad i zbijania pozostają otwarte. Instrukcja uruchamiania i aktualizacji: [SCENARIUSZE.md](../model/SCENARIUSZE.md).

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
