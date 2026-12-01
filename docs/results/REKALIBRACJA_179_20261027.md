# Ponowne dopasowanie 179 - dane dostępne do 27.10.2026

> **Wyniki historyczne DES - trwa przeliczenie.** Liczby z symulacji w tym raporcie powstały przed ujednoliceniem czekania na początku kursu i ponownym dopasowaniem. Nie są jeszcze oceną nowego modelu. Części oparte wyłącznie na GPS lub rozkładzie pozostają niezależne od tej poprawki. [Zakres i stan przeliczeń](PRZELICZENIE_STARTOW_DES.md).

Realizacja [issue #66](https://github.com/Kapek432/Symulacja-sieci-autobusowej-Krakowa/issues/66), rozpoczęta 27.10 i kontynuowana 28.10.2026. Odcięcie danych pozostaje na 27.10. Dotyczy wariantu `chronological-v1` z technicznym minimum przejazdu odcinka 1 s; to ograniczenie kolejności zdarzeń, a nie empirycznie oszacowany czas jazdy. Eksperyment nie zmienia historycznych modeli i wyników M3-M5 ani scen i eksportów Unity.

## Dane i kontrola jakości

Surowe wejścia zawierają osiem wersji GTFS i zapis loggera do 27.10.2026, godz. 21:54:58 CET. Nowy pipeline działa w `data/processed/recalibration179-20261027/`; dotychczasowe `data/processed/events`, `chains` i eksperymenty pozostają zachowane. Parametry filtrów jakości nie zostały poluzowane.

- 23.10 wykluczono przez przerwę 327,9 min przy dopuszczalnych 30 min.
- 25.10 pozostaje dniem specjalnym, poza calib i valid. Lokalna doba ma 25 h, a początek doby GTFS to lokalne południe minus 12 rzeczywistych godzin, czyli tego dnia 01:00 CEST.
- 27.10 pozostaje `provisional`: brak końca doby i nocnego okna do 04:00 następnego dnia. Dane tego dnia są objęte inwentaryzacją i kontrolą, ale nie służą do fitu ani oceny.
- Weekendy poza dniem specjalnym pozostają poza próbą dni roboczych.
- 16.10 i 26.10 mają maksymalne luki odpowiednio 18,0 i 9,1 min, poniżej niezmienionego progu 30 min; luki są raportowane, a nie uzupełniane symulacją.

Kontrola zmiany czasu powiązana z #17 wykryła rzeczywistą anomalię wejścia. W partycji UTC 25.10 jest 22 642 raportów, w których `veh_ts` wyprzedza `fetched_at` o ponad 60 s; 17 061 różni się o około godzinę. W pierwszej lokalnej godzinie 02:00 mediana `fetched_at - veh_ts` wynosi około -3588 s. Problem dotyczy nocnych raportów całej sieci; nie wystąpił w odczytanych raportach linii 179 ani w partycjach 26-27.10. Nie przesuwano surowych znaczników o godzinę ani nie uznano całego #17 za zamknięte. Wykluczenie 25.10 oraz kontrola następnych dni pozwalają zachować ten eksperyment niezależnie od dalszej diagnozy źródła anomalii.

Nocne zdarzenia całej sieci mają medianę dobrych opóźnień 47 s dla niedzieli 18.10 i 55 s dla niedzieli 25.10; nie stwierdzono globalnego skoku o godzinę w zachowanym zbiorze zdarzeń. Nie oznacza to poprawności wszystkich surowych znaczników. Dla 26.10 sprawdzono 5 539 574 raporty całej sieci, w tym 150 538 dla 179: zero przypadków wyprzedzenia pobrania o ponad 60 s. Weryfikacja równości epoki, czasu GTFS i zapisanego opóźnienia także nie wykazała rozbieżności w skontrolowanych dobach.

## Zamrożony eksperyment

- Identyfikator: `179-chronological-20261027-v1`.
- Wersja podziału: `s-a83ceca9f57910dd`, dziecko historycznego `s-2a3c21f60441e1b2`.
- Calib, 11 dni: 05/07/09/12/13/15/16/19/20/21/22.10.2026.
- Valid, 4 dni: 06/08/14/26.10.2026. Pierwsze trzy były już oceniane historycznie i nie są nowym, nigdy nieoglądanym hold-outem. Jedynym nowym dniem valid jest 26.10.
- [Protokół](../../configs/experiments/179_20261027/protocol.yaml), [filtry i ścieżki](../../configs/experiments/179_20261027/pipeline.yaml), [podział](../../configs/experiments/179_20261027/days_split.yaml) i [punkt odniesienia](../../configs/experiments/179_20261027/baseline.yaml).
- SHA-256 migawki: `71a99bdc705911f43b5b10859bd44c61395a8d32b0667537d315c1d3b9092aae`.
- Hash manifestu przetworzonych danych: `743870cd691c03a9`; SHA-256 pełnego manifestu: `09064b4e250ad102120ce71b4fc4ccff58ee9d9a8fe10a9f336628cfbdc87f6d`.
- Inwentaryzacja SHA 6485 plików wejściowych, w tym GTFS: `89018ea5e9dfe3e53a2f365fa44b4765f21da525e7f23f0e33ad90c46611db6e`. Pełna lista i duże artefakty pozostają lokalnie.

## Parametry i wybór modelu

Ponownie optymalizowane są dryfy trzech pór dnia, `eta.scale_s`, `eta.df`, `loop.l_min_s`, `loop.delta_mean_s` i `loop.delta_sd_s`: łącznie 8 parametrów. Granice, progi wsparcia, kwantyle, bootstrap i wagi rodzin pochodzą z istniejącego pipeline'u. `eta.scale_s` jest skalą rozkładu t-Studenta, a nie jego odchyleniem standardowym.

Wspólne `u.sigma_s`, `u.rho`, `u.window_s`, struktura `u.spatial` i `day_effect_sd_s` pozostają w punkcie M3. Jedna linia nie dostarcza celu korelacji między liniami, a efekt dnia może kompensować dryf i inne wariancje. Nie przypisujemy temu badaniu ponownej identyfikacji składników globalnych. Gamma pozostaje 0 zgodnie z punktem odniesienia; nie dopasowujemy interakcji do tej samej funkcji celu. Okna pór dnia, granice reżimów i techniczne minimum 1 s pozostają stałe. Wynik jest warunkowym dopasowaniem lokalnym.

Przed rozpoczęciem optymalizacji zamrożono dwa restarty po 64 triale, z seedami samplera 179 i 180 oraz wspólnymi seedami symulacji 101/202/303. Każdy budżet obejmuje punkt odniesienia i próby nieudane. Aktywne cechy, skale z bootstrapu całych dni i wagi ustalane są wyłącznie na calib. Wybór to minimum odległości treningowej spośród obu restartów; valid nie służy do wyboru parametrów, budżetu ani wariantu.

## Wyniki

Wybrano trial 55 restartu 179, wyłącznie na calib. Wszystkie 128 triali obu restartów mają status COMPLETE. Oba restarty mają identyczne 21 aktywnych cech i punkt odniesienia. Odległość treningowa zmniejszyła się z 2,560305 do 2,080602, o 18,74%; drugi restart uzyskał 2,189292. Nie jest to oszacowanie poprawy na nowych danych ani dowód zbieżności optymalizacji.

Pełna odległość valid jest **niedostępna**. Najdłuższy przedział zapasu na pętli, od 2400 s, ma w valid tylko jedną parę wobec 16 w calib; minimum liczebności wynosi 10. Brakuje dwóch z 21 zamrożonych statystyk: pochłaniania opóźnienia i punktualnego startu w tym przedziale. Nie usuwano ich z celu, nie przeliczano wag ani nie wybierano nowego modelu po obejrzeniu valid. Raport walidacji zachowuje `complete: false`, a oba pełne wyniki mają wartość `null`. W 19 dostępnych cechach błąd znormalizowany jest mniejszy dla nowego fitu w 10 i większy w 9; to opis poszczególnych cech, nie zastępczy score ani test przewagi.

Walidacja obejmuje 20 968 dobrych przyjazdów, 20 113 porównywalnych odcinków i 619 par pętli. Dodatkowo wykonano 10 niezależnych replikacji dla każdego modelu, z seedami zapisanymi w protokole. Poniższe wartości symulacji to średnia statystyki po replikacjach z odchyleniem standardowym Monte Carlo; nie są przedziałami ufności danych ani parametrów.

- Całe valid: mediana obserwowana 142 s, punkt odniesienia 197,1 ± 14,1 s, nowy fit 205,6 ± 15,6 s. Kwantyl 0,95: obserwacje 623 s, punkt odniesienia 501,4 ± 24,0 s, nowy fit 561,2 ± 27,3 s.
- Historyczne valid 06/08/14.10: mediana obserwowana 136 s, punkt odniesienia 196,9 ± 16,4 s, nowy fit 205,1 ± 17,4 s. Kwantyl 0,95: obserwacje 593,5 s, punkt odniesienia 499,3 ± 30,1 s, nowy fit 562,8 ± 28,0 s.
- Nowy dzień 26.10, 5217 dobrych przyjazdów: mediana obserwowana 162 s, punkt odniesienia 199,3 ± 28,2 s, nowy fit 208,2 ± 29,5 s. Kwantyl 0,95: obserwacje 700,2 s, punkt odniesienia 499,6 ± 35,6 s, nowy fit 554,1 ± 58,3 s.

Nowy fit lepiej odtwarza część prawego ogona, lecz pogarsza medianę opóźnienia. Na trzech seedach głównej walidacji korelacja między końcem i startem kursów wynosi 0,204 w obserwacjach, 0,164 w punkcie odniesienia i 0,267 dla nowego fitu. Pochłanianie opóźnienia przy zapasie 1200-2400 s poprawia się z 358,9 do 409,8 s wobec obserwowanych 427 s, ale przy zapasie 600-1200 s pogarsza się z 364,6 do 356,9 s wobec 467 s. Wynik nie uzasadnia stwierdzenia ogólnej przewagi modelu poza treningiem.

### Wybrane parametry lokalne

Pełna, samowystarczalna konfiguracja z pochodzeniem znajduje się w [fitted.yaml](../../configs/experiments/179_20261027/fitted.yaml), a zapis decyzji treningowej w [selection.yaml](../../configs/experiments/179_20261027/selection.yaml). Efektywne parametry 179 są w `model.routes['179']`; pola globalne służą jako zachowany kontekst modelu.

- Dryf rano: 2,1637 s/min; po południu: 9,2869 s/min; poza szczytem: 11,9857 s/min.
- Szum indywidualny: skala 12,4340 s, liczba stopni swobody 8,6109.
- Pętla: minimum postoju 119,4117 s, średnia resztkowego opóźnienia startu 24,3172 s i odchylenie 36,8259 s.
- Wspólne parametry zachowane: `u.sigma_s=26,9442`, `u.rho=0,73293`, okno 900 s, SD efektu dnia 1,52198 s oraz gamma 0.

Dryf poza szczytem dochodzi do górnej granicy 12 s/min. Parametry mogą kompensować się w funkcji celu; wynik jest punktem operacyjnym przy zadanych globalnych składnikach i budżecie, a nie ich unikalną identyfikacją. Nie rozszerzano granic ani budżetu po walidacji. Dalsze sprawdzenie tej granicy wymaga osobno zaplanowanego badania i odpowiedniego hold-outu.

### Chronologia i techniczne minimum

Dla obu wariantów w sprawdzonych przebiegach nie ma odcinków krótszych niż 1 s, ujemnych postojów ani nakładania sąsiednich wybranych kursów tego samego bloku. Tolerancja porównania zapisanych epok wynosi 1e-6 s.

- Calib, 11 dni i 3 seedy: nowy fit dochodzi do 1 s na 1247 ze 190 773 odcinków, 0,654%; punkt odniesienia na 647 odcinkach, 0,339%.
- Valid, 4 dni i 10 niezależnych seedów: nowy fit dochodzi do 1 s na 1577 z 231 240 odcinków, 0,682%; punkt odniesienia na 780 odcinkach, 0,337%.
- Na nowym dniu 26.10 wartości wynoszą odpowiednio 356/57 810 i 193/57 810. Mianowniki sumują replikacje tego samego rozkładu i nie oznaczają tylu niezależnych obserwacji.
- Dla dnia 26.10, seedu 0 i obu modeli różnica czasów między fast i SimPy nie przekracza 2,3842e-7 s. Parametr minimum 1 s jest zachowany w aplikacji RouteSpace i kontrakcie fitu; model i SHA nowej migawki uczestniczą w kontroli wznowienia/cache.

Częstsze osiąganie minimum wskazuje na ograniczenie realizmu części odcinków. Nowy fit zapisano jako kandydata; nie podmieniono automatycznie rejestru M3 ani danych demonstracji Unity. Potrzebne są kolejne niezależne dni do pełniejszej oceny, zwłaszcza rzadkich długich postojów. Brak pełnego score valid pozostaje ograniczeniem wyniku, a nie naprawianym po fakcie brakiem w danych.

## Dodatkowa diagnoza i gotowość pokazu (28.10)

Po zakończeniu eksperymentu sprawdzono, z czego wynika poprawa celu, przed aktualizacją materiałów spotkania. Na seedach fitu wkład rodziny korelacji kursów maleje z 0,349665 do 0,044084, pętli z 0,874070 do 0,773092, a odcinków z 1,336570 do 1,263425. Korelacja i jedna cecha pochłaniania opóźnienia przy najdłuższym postoju odpowiadają za 90,5% łącznego zysku. Mediana całych opóźnień przyjazdu nie jest bezpośrednim składnikiem S; poprawa D może więc współistnieć z jej pogorszeniem.

Oceniono te same dwa zamrożone modele na 10 dodatkowych seedach calib, bez ponownego wyboru modelu. Średnia odległość wynosi 2,9062 dla punktu odniesienia i 2,2528 dla fitu; średnia sparowana różnica -0,65345, przedział bootstrapu replikacji Monte Carlo [-0,83898; -0,48364]. Dotyczy on losowania symulacji przy stałych dniach treningowych, nie niepewności parametrów ani generalizacji. Diagnoza wskazuje na kompromis zdefiniowanej funkcji celu; nie uzasadnia zmiany celu po obejrzeniu valid. Zachowano pierwotny wybór.

Na osobne polecenie przygotowano scenę `BusReplayComparison179Calibrated`, pozostawiając sceny historyczne i rejestr M3 bez zmian. GPS/DES mają dzień 26.10, GTFS z 23.10 i stałe okno 07:30-07:59:59; DES używa seedu 0 oraz dokładnie wybranego kandydata. Pełny eksport przyjął 246/246 kursów. Do paczki pokazu zachowano 6467 próbek DES, 22 kursy i 15 bloków oraz sąsiednie próbki brzegowe do niezmienionej interpolacji. Rozmiar JSONL spadł z około 81 MB do 2,4 MB. GPS ma 2606 próbek i 15 trajektorii. Kontrola identyfikatorów jest jawna: ciągi wyglądające jak liczby, również z podkreśleniami i powyżej dokładności float64, pozostają tekstem.

W Unity zweryfikowano obie warstwy bez pominiętych wierszy, postęp klatek i zegara, pauzę, przewijanie, niezależne ukrywanie źródeł, skale autobusów, przełączanie mapy i ponowne wczytanie kandydata. Interfejs wyświetla status kandydata i polskie znaki. Pełne testy EditMode: 183/183. Osobno sprawdzono zachowany `BusReplayCity`: 537 trajektorii GPS z 14.10 i 91 257 budynków, gotowa mapa i postępujący zegar. To kontrola funkcjonalna, nie nowy benchmark FPS. [Podsumowanie odbioru](../benchmarks/meeting_fit179_readiness_20261028.json) zachowuje dane i SHA; [wykres](../figures/recalibration_179_valid_20261026.png) przedstawia wynik nowego dnia valid z odchyleniem Monte Carlo.

## Wydajność przygotowania i kontrole

Profil procesu wskazał wielokrotne wywołania `strftime` dla tej samej lokalnej daty w każdym wierszu. Formatowanie przeniesiono na unikalne daty i odwzorowano etykiety na pierwotne indeksy. Konwersja strefy, wybór daty obsługi, początek doby GTFS i porządek rozstrzygania remisów pozostają bez zmian. W próbie 10 000 obserwacji przechodzących przez zmianę czasu przypisanie dat i początków doby dało identyczny wynik, a czas spadł z 4,138 s do 0,01484 s. Oddzielna kontrola faktycznych dat dała identyczne etykiety, z czasem 1,366 s i 0,00394 s. Są to pomiary tych operacji na tej maszynie, nie gwarantowane przyspieszenie całego pipeline'u.

Nowy test obejmuje obie lokalne godziny 02:30 podczas zmiany czasu, kurs o czasie GTFS ponad 24 h, powtórzone indeksy i brakujące dane. Dla 12.10 porównano pełne tabele przed i po zmianie: identyczne 149 186 zdarzeń i 8984 wiersze łańcuchów. Oddzielny przegląd nie znalazł błędów w zmianie operacji dat.

## Odtworzenie

Poniższe polecenia korzystają z lokalnych, niecommitowanych danych. Nie należy nadpisywać istniejących katalogów eksperymentu. Pierwszy blok służy do przygotowania nowego katalogu pochodnych danych przy niezmienionych surowych plikach; jeżeli jego manifest już istnieje i ma wskazane SHA, używa się zamrożonej migawki. Historyczny aktywny split w `configs/days_split.yaml` pozostaje niezależny od tego eksperymentu.

```bash
uv run python - <<'PY'
from pathlib import Path
from krakbus.config import load_config
from krakbus.logger import setup_logging
from krakbus.observed.pipeline import run
setup_logging()
run(load_config(Path('configs/experiments/179_20261027/pipeline.yaml')))
PY
uv run prepare-calibration --config configs/experiments/179_20261027/pipeline.yaml --sim-config configs/experiments/179_20261027/baseline.yaml --routes 179 --snapshot 179-chronological-20261027-v1
uv run calibrate-route --snapshot data/processed/recalibration179-20261027/calib/179-chronological-20261027-v1 --route 179 --config configs/experiments/179_20261027/fit_seed179.yaml --output data/processed/recalibration179-20261027/fit-s179 --trials 64
uv run calibrate-route --snapshot data/processed/recalibration179-20261027/calib/179-chronological-20261027-v1 --route 179 --config configs/experiments/179_20261027/fit_seed180.yaml --output data/processed/recalibration179-20261027/fit-s180 --trials 64
```

Przywrócenie dokładnie tej migawki wymaga zgodnych SHA danych, konfiguracji i źródeł zapisanych w `snapshot.json`. Zmiana któregokolwiek wejścia oznacza nową wersję eksperymentu. `--resume` jest dopuszczalne tylko dla przerwanego fitu z niezmienionym kontraktem; nie przenosi trialów do nowej próby. Polecenie przygotowania nie kwalifikuje ponownie valid do calib.

Po zamrożeniu wyboru treningowego:

```bash
uv run validate-calibration --snapshot data/processed/recalibration179-20261027/calib/179-chronological-20261027-v1 --fit data/processed/recalibration179-20261027/fit-s179 --output data/processed/recalibration179-20261027/validation
uv run validate-calibration --output data/processed/recalibration179-20261027/validation --verify
uv run python tools/calibration/audit_recalibration179.py --root data/processed/recalibration179-20261027 --fit data/processed/recalibration179-20261027/fit-s179 --output data/processed/recalibration179-20261027/audit-v2
```

Pełne tabele trialów, zdarzenia replikacji i metadane są w lokalnym katalogu eksperymentu. Małe podsumowanie liczbowe jest wersjonowane w [raporcie JSON](../benchmarks/recalibration_179_20261027.json). Skrypt audytu ma regresje dla kanonicznych obserwacji bez znaczników czasu, utraty kluczy oraz znanego nakładania kursów bloku.
