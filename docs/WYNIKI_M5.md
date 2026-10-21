# Wyniki M5 — scenariusze

## Zakres ukończonego eksperymentu

Ukończono infrastrukturę #27, metryki #28 i pierwszy eksperyment S1 (#29). Nie oznacza to ukończenia całego M5: S2–S5 oraz analizy progu, kaskad i zbijania pozostają otwarte. Instrukcja uruchamiania i aktualizacji: [SCENARIUSZE.md](SCENARIUSZE.md).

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

Nowe dni najpierw służą ocenie zamrożonego modelu. Jeśli zostanie przyjęta nowa kalibracja, baseline i scenariusze należy ponowić razem dla nowej wersji danych/modelu; kod i YAML interwencji pozostają do wykorzystania. Następne zadanie M5 to #30 (zakłócenie korytarza i hotspot city), a później #31 (częstotliwość ze spójną przebudową łańcuchów).

## Sprawdzenie implementacji

35 testów M5 obejmuje deterministyczność, parowanie, wznowienie, uszkodzone pliki, przeciek z obserwacji ocenianego dnia, definicje miar, wyprzedzanie/północ, brakujące wsparcie, powtórzone klucze YAML oraz nową tożsamość analizy po zmianie zależności metryk. Cała regresja: 432 testy zaliczone (`uv run --group geodata --group visualization pytest -q`), Ruff bez uwag (`uv run ruff check src tests`). Trzy uwagi niezależnego przeglądu odtworzono w testach RED i poprawiono do GREEN. Kontrola wszystkich 90 par potwierdziła identyczność ×1 i monotoniczność opóźnień względem zapasu przy wspólnym szumie. Wykresy sprawdzono wizualnie.
