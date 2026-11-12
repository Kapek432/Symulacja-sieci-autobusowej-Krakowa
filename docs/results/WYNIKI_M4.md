# M4 — wyniki i wnioski

## Aktualizacja 12.11.2026

Ponowiono ocenę sześciu linii korytarza na trzech dobach roboczych i dwóch weekendowych (84 904 poprawne przyjazdy). AR miał niższy RMSE średniej prognozy na pięciu liniach, a DES na 179. Ponowiono też pełną ocenę przestrzenną sześciu linii na 55 185 przyjazdach, z porównaniem lokalnego fitu na tych samych trzech ziarnach. [Nowe metryki przestrzenne](PRZENOSZENIE_DES_NA_INNE_LINIE.md). Historyczne liczby poniżej nie są nową walidacją.

[Aktualne porównanie modeli](POROWNANIE_MODELI_CALEJ_SIECI.md) - [pełny stan i zakres przeliczeń](PRZELICZENIE_STARTOW_DES.md).

## Archiwum wyników sprzed poprawki startów

Poniższe liczby DES dokumentują wcześniejszą wersję modelu i nie opisują nowego rejestru. Części oparte wyłącznie na GPS lub rozkładzie nie zależą od reguły startów.

Stan: M4 wykonane dla dostępnych danych. Zatwierdzony protokół opisuje [specyfikacja](../superpowers/specs/2026-10-20-m4-validation-design.md), a kolejność prac [plan](../superpowers/plans/2026-10-20-m4-validation.md).

## Dane i pochodzenie

- Snapshot: `data/processed/calib/m3-a-corridor-v2`, split `s-2a3c21f60441e1b2`, manifest danych `dd5a166abd0e2966`.
- Calib: 05/07/09/12/13.10.2026; valid: 06/08/14.10.2026.
- Rejestr: `configs/calib/global.yaml`, `groups.yaml` i istniejące modele 124/144/169/173/174/179. Hash warstw i prognoz LOO pozostaje zgodny z freeze.
- Każdy run zapisuje `run.json` z protokołem, SHA danych/modeli/kodu i wersjami bibliotek. Partycje mają osobne `snapshot.json` i kontrolę SHA produktów.
- Nowe dni out-of-time i dni specjalne nie zostały jeszcze ocenione. Dostępne weekendy 10–11.10 oceniono osobno; dzień 15.10 pozostaje provisional.

## Kontrola wejść i pierwsza ocena M3

`m4-audit-v1` potwierdził 61 710 poprawnych przyjazdów valid na sześciu liniach korytarza. Bank warunków brzegowych zawiera 3216 końców kursów wyłącznie z calib. Ten audit nie jest oceną jakości modelu.

```bash
uv run validate-model --snapshot data/processed/calib/m3-a-corridor-v2 \
  --registry configs/calib --output data/processed/validation/m4-audit-v1 --stage audit
```

`m4-temporal-v1` wykonał bezwarunkowy wariant B z dziesięcioma seedami z protokołu. Raportowane RMSE to średnia dziennych RMSE średniej prognozy po replikacjach, w sekundach: 124 — 213,33; 144 — 301,08; 169 — 326,89; 173 — 506,55; 174 — 345,40; 179 — 195,08. Wyniki pochodzą z `partitions/compare/summary.parquet`. To pierwsza kontrola działania oceny, bez wniosku o przewadze nad baseline'ami.

```bash
# Dla tego historycznego uruchomienia protocol.variants zawierało tylko m3.
uv run validate-model --snapshot data/processed/calib/m3-a-corridor-v2 \
  --registry configs/calib --output data/processed/validation/m4-temporal-v1 --stage compare
```

Istniejących wyników nie odtwarza się zmienionym configiem pod tym samym ID. Po zmianie protokołu/kodu należy użyć nowego katalogu. Stary manifest zachowuje tożsamość pierwotnej oceny.

`m4-loo-v1` ocenił 55 185 poprawnych przyjazdów valid dla sześciu chronionych linii na oryginalnych prognozach M3, bez ich regenerowania i bez użycia route-level. Seedy pochodzą z zamrożonego manifestu prognoz. Protokół odtworzenia jest lokalnie w `data/processed/validation/protocols/m4-loo-v1.yaml`; miary, krzywe i CI zapisano w `data/processed/validation/m4-loo-v1/partitions/compare/`.

## Kontrole i wnioski metodologiczne

- Bootstrap losuje całe sparowane dni. Przy trzech dniach przedziały są opisowe i mają ograniczoną wiarygodność; seedy nie zwiększają liczby niezależnych dni.
- Brak predykcji, replikacji albo całej wymaganej kohorty przerywa porównanie. Poprzednicy kursów pochodzą z pełnego GTFS, z zachowaniem granic dni.
- Rzeczywiste dane nie mają poprawnych przyjazdów na początkach kursów. Bank początków baseline'ów wykorzystuje poprawne odjazdy z calib. Zachowujemy w treningu zdarzenia mające tylko poprawny odjazd, ale punktowa ocena przyjazdów nadal używa wyłącznie poprawnych przyjazdów. Testy odtwarzają ten przypadek.
- Pierwszy job `m4-baselines-v1` został przerwany kontrolowanym błędem przed predykcją, ponieważ poprzedni filtr usuwał początki kursów. Nie jest wynikiem porównania modeli; jego audit i log zachowano do diagnostyki.
- Pełny suite po pierwszych modułach i instalacji opcjonalnej grupy geodata: 314 passed, 68,53 s. Po poprawce początków kursów lokalny zestaw M4: 31 passed. Odbiór końcowy po poprawkach review: 360 passed w 53,01 s; `ruff check src tests` i `git diff --check` bez błędów.

## Baseline’y i ablacje

`m4-baselines-v2` porównał M3, rozkład, AR oraz empiryczne przyrosty na tych samych 61 710 poprawnych przyjazdach valid, przy 10 replikacjach. AR ma niższe RMSE średniej prognozy na 5 z 6 linii; M3 wygrywa na 179 (195,08 s wobec 221,88 s dla AR). Nie dostrajano modeli na podstawie valid. Nie oznacza to jeszcze przewagi AR w odtwarzaniu rozkładów, ogonów i zależności między kursami.

`m4-ablations-v1` ukończył ablacje bezwarunkowe; diagnostykę `m3_known_day` zapisano oddzielnie w `partitions/conditional`. `m4-interactions-v1` porównał historyczny baseline M3, dodatnie interakcje route/stop oraz blocking-1 wybrany na calib. Te historyczne kandydaty nie są zagnieżdżonymi ablacjami najnowszego modelu.

Pierwsze tabele pętli z v1 były niekompletne: filtr usuwał zdarzenia z dobrym odjazdem, lecz bez dobrego przyjazdu na początku kursu. Poprawkę pokrywają testy; `m4-corridor-final-v1` zastąpił wcześniejszy filtr. Review wykryło dodatkowo 11 par ze zmianą pojazdu wśród 1667 par korytarza oraz 54 wśród 16 343 par city. Końcowe wsparcie pętli wymaga zgodności pojazdu w obserwacjach; symulacje używają tych samych kluczy, również po rozcięciu bloków. Metryki przeliczono z zachowanych predykcji, bez ponownego DES i fitu. Historycznych artefaktów nie nadpisano.

## Pełna sieć i bloki

`m4-city-v1` ukończył 60 przebiegów (3 dni × 10 seedów × M3/rozcięte bloki), łącznie 13 130 120 symulowanych zdarzeń. Każda doba/seed/wariant ma osobną zweryfikowaną partycję z pełnymi zdarzeniami, czasem wykonania i źródłami modeli. Użyto dotychczasowych sześciu modeli lokalnych; pozostałe linie korzystały z grup.

Graf wyznaczony z GTFS calib zawiera 16 par powiązanych wyłącznie blokami, 1227 par ze wspólnym odcinkiem oraz 42 pary z obiema relacjami. Dla 15 par block-only dobrano po 5 kontroli o częstościach ±20%; jedna para nie ma kwalifikujących się kontroli. Pierwotnie zapisano 3549 profili wspólnych odcinków i 343 203 pary końca/początku kursu (obserwacje i przebiegi).

Wymagamy co najmniej 5 wspólnych okien dwugodzinnych do korelacji. Tylko para 229–310 ma skończoną sparowaną różnicę M3 minus rozcięte bloki na wszystkich trzech dniach: −0,00405, opisowe CI [−0,01071; 0,00032]. Nie obserwujemy tu przekonującego zaniku korelacji po rozcięciu bloków. Brak estymaty pozostałych par pozostaje brakiem wsparcia, nie zerową korelacją ani dowodem braku efektu. Pełne statusy: `m4-city-v1/partitions/blocks/scores.parquet`.

## Rozszerzanie kalibracji

Migawka `m4-scaleout-support-v1` rozszerza wsparcie na wszystkie trasy z tych samych zapisanych sieci i surowych danych calib. Zachowuje tożsamość treningu rodzica, bez zmiany zamrożonej warstwy globalnej/grupowej. Objective jest liczone osobno dla linii; nie wyznaczamy zbędnego wspólnego objective całego miasta.

179 ma zweryfikowany wcześniejszy fit indywidualny. Pozostałe pięć pierwotnych plików lokalnych pochodzi ze wspólnego dopasowania korytarza, dlatego nie liczymy ich jako ukończonych fitów indywidualnych. W `m4-scaleout-v2` ukończono batch 2 (169/174/173/144/124/608) oraz batch 3 (123/138/139/194/494/704), każdy po 64 próby. Po batchach i rankingu ukończono 27 zweryfikowanych modeli, pokrywających 50,3612% z 694 572 poprawnych przyjazdów calib. Wszystkie 26 nowych fitów zakończyły się statusem `ok`; 179 wykorzystuje wcześniejszy zweryfikowany fit. Nie jest to miara jakości predykcji. Końcowy rejestr: `registries/batch-017`.

Nowe rejestry są niezmiennymi artefaktami w `m4-scaleout-v2/registries/`. Aktywny rejestr `configs/calib/` nie jest nadpisywany. Kod, konfiguracja, budżet i modele wejściowe procesu są zarchiwizowane w `worker/`; `ranking.csv`, `coverage.csv`, `outcomes.csv` i logi batchy zapisują postęp. Modele po tych fitach oceniono osobno w `m4-post-route-fit-v1`: 209 588 dobrych przyjazdów valid, 27 linii, 10 seedów. Oryginalne LOO pozostaje osobno.

Pełnodobowy smoke `m4-city-post-fit-smoke-v1` dla 06.10 i seeda 404 ukończył oba warianty M3/rozcięte bloki: po 218 758 zdarzeń, 27 modeli lokalnych i 133 grupowe. Diagnostyka i pełne zdarzenia pozostają w partycjach.

Na sześciu liniach LOO RMSE po lokalnym ficie jest niższe dla 194 i 494, wyższe dla 123, 138, 139 i 704. Przykładowo 704: 417,95 s przed fitem lokalnym wobec 522,78 s po nim. Porównanie punktowe zapisano w `m4-scaleout-v2/loo-vs-post-route-fit.csv`; pierwotne LOO ma 3 zamrożone seedy, a `post_route_fit` 10 seedów protokołu M4. To opisowy kontrast dwóch zamrożonych zespołów prognoz, nie kontrolowana ablacja z identycznymi losowaniami. Fit minimalizuje treningowe S, dlatego ukończona kalibracja nie gwarantuje poprawy RMSE na valid. Nie dostrajano ponownie parametrów do tego wyniku.

## Raporty po review i dodatkowe dni

Końcowe artefakty (każdy z `reports/final/index.html`, tabelami CSV/parquet, figurami i własnym manifestem):

- `m4-corridor-reviewed-v1`: baseline’y, ablacje, osobny wariant A;
- `m4-weekend-reviewed-v1`: 61 710 przyjazdów valid i 23 194 weekendowych, łącznie 84 904, z oddzielnymi kohortami;
- `m4-loo-reviewed-v2`: oryginalne zamrożone prognozy przestrzenne i poprawne pętle;
- `m4-interactions-reviewed-v1`: historyczni kandydaci interakcji;
- `m4-city-reviewed-v1`: bloki, kontrole, wspólne odcinki i poprawione pętle;
- `m4-post-route-fit-v1`: ocena czasowa po batchach.

Eksport `m4-loo-reviewed-v1` przerwał się na braku sieci w starszym audycie. Poprawiony adapter archiwizuje zweryfikowane sieci i początki dób; v2 zastępuje ten nieukończony eksport. Test odtwarza historyczny brak plików.

Na weekendach AR ma niższe RMSE od M3 na 124/144/169/173, a M3 na 174/179. Dwa dni weekendowe i trzy valid dają tylko opisowe CI. Raporty nie uśredniają obu reżimów razem. `sigma_e_s` i podpisy figur dotyczą błędu odstępu między kursami; błędna początkowa etykieta „σ opóźnienia” została poprawiona po review.

Procedura nowych danych jest w [WALIDACJA.md](../model/WALIDACJA.md). Wykonany przykład `m4-evaluation-inputs-v1` zachował SHA wszystkich wejść treningowych, dopisał weekendy i wygenerował osobny protokół. Nie znaleziono kompletnych nowych dni OOT ani dni specjalnych; nie deklarujemy ich oceny.

Draft w `docs/raport/` zachowuje osiem rozdziałów wzorca AGH SSD. Liczby i figury czyta z eksportu raportu, a `generated/sources.json` identyfikuje ich pochodzenie. Kompilację sprawdzono wbudowanym kompilatorem i lokalnym Tectonic; źródła używają przenośnych fontów TeX Gyre Termes, bez zależności od systemowego Times New Roman. Końcowy PDF ma 17 stron; sprawdzono tytuł, tekst polski, tabelę i figury. `data/processed/validation/m4-final-checks-v1.json` zapisuje SHA sześciu raportów, wynik coverage, zgodność zamrożonych warstw i treningu oraz kontrolę wsparcia pętli. Niezależny review po fix passie nie zgłosił błędów blokujących.

## Otwarte

Ocena nowych kompletnych dni OOT i dni specjalnych po dopływie danych. Kalibracja pozostałej części sieci należy do M6; scenariusze do M5.
