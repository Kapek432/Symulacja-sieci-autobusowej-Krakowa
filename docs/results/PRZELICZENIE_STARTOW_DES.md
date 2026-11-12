# Ponowne dopasowanie DES z czekaniem na początku kursu

Stan 12.11.2026: ukończono nowe dopasowanie wspólne, grupowe i indywidualne oraz ocenę korytarza i całej sieci. Przeliczono aktywne eksperymenty, pełny DES nowej linii i zależności między liniami; odświeżono eksporty i sprawdzono sześć scen porównawczych w Play. Materiał na spotkanie i sprawozdanie używają nowych wyników. Pełne skany zapasów, kaskad i interakcji oraz ocena leave-line-out również są ukończone; pierwotne artefakty pozostają archiwalne. Otwartym ograniczeniem jest stabilność skrajnych losowań, ujawniona na linii 301.

## Co zmieniamy i dlaczego

Każdy kurs zaczyna się najwcześniej o godzinie rozkładowej. Dotyczy to zarówno pierwszego kursu w obiegu, jak i kolejnych kursów tego samego pojazdu oraz uciętego warunku brzegowego. Spóźniony autobus nadal musi zakończyć poprzedni kurs i odbyć wymagany postój. Planowy postój początkowy pozostaje zachowany. Na przystankach pośrednich nie dodajemy wyrównywania do rozkładu.

Dotychczas ujemna losowa reszta startu mogła dopuścić odjazd przed czasem. Wcześniejsze kalibracje również korzystały z tej reguły, dlatego sama zmiana replayu lub ponowne uruchomienie ze starymi parametrami nie wystarczą. Wariant `scheduled-start-v2` wymaga ponownego dopasowania parametrów wspólnych, grupowych i lokalnych. Dodatkowo kalibracja używa minimum jazdy 1 s, tak jak oceniany wariant chronologiczny; historyczne dopasowania wykonywano również bez tego ograniczenia.

## Kod i ochrona przed mieszaniem wersji

- Parametry: `src/krakbus/sim/params.py`; jawne `not_before_schedule`, domyślnie true, zapis w YAML i metadanych oraz nowa nazwa wariantu.
- Wspólna reguła: `src/krakbus/sim/model.py`; nakładana dopiero po uwzględnieniu gotowości pojazdu, wyłącznie na początku kursu.
- Sześć ścieżek: `fast.py`, `engine.py`, `chronological.py`, `chronological_interactions.py`, `interactions.py`, `operational.py` w `src/krakbus/sim/`.
- Dodatkowa ścieżka macierzowa scenariuszy: `src/krakbus/scenarios/fixed_grid.py`; również używa wspólnej reguły, a test sprawdza zgodność całej siatki z silnikiem skalarnym w obu wersjach startu.
- Kalibracja: `calib/context.py`, `route_api.py`, `corridor.py`, `group_fit.py`, `batch.py`, `freeze.py`, `registry.py`, `leave_line_out.py`; kontekst wskazuje nową migawkę, a procesy używają nowej zamrożonej kopii kodu.
- Wersję historyczną uruchamia się z jawnym false; nie jest nowym punktem operacyjnym. Stare katalogi badań i ich sumy kontrolne pozostają niezmienne.

Pełny wykaz bezpośrednich wywołań silników, raportów, odnośników do artefaktów, plików LaTeX, protokołów i scen znajduje się w [inwentarzu zależności](../benchmarks/scheduled-start-dependencies.json). Odtworzenie: `uv run python tools/calibration/audit_start_rule_dependencies.py`. To inwentarz kontroli, a nie deklaracja ukończenia przeliczeń.

## Kolejność obliczeń

1. Migawka treningowa: te same obserwacje z 5, 7, 9, 12 i 13 października, nowa konfiguracja i kontrola SHA. Dni oceny nie wchodzą do funkcji celu.
2. Wspólny refit korytarza 124, 144, 169, 173, 174 i 179: 128 prób, trzy ziarna treningowe na próbę. Stare parametry służą wyłącznie jako punkt startowy; wszystkie parametry tej przestrzeni są ponownie optymalizowane.
3. Ponowna kontrola interakcji, dopasowanie grup i zamrożenie prognoz leave-line-out przed lokalną kalibracją chronionych linii. Nie kopiujemy starych dopasowań jako nowych.
4. Dopasowanie pozostałych kwalifikujących się linii, raport coverage i jawne niepowodzenia. Linie ze zbyt małą próbą zachowują nowo dopasowany pooling grupowy.
5. Ocena na odłożonych dniach: osobno efekt samej reguły przy starych parametrach i efekt ponownego dopasowania. Porównania z rozkładem, AR i modelem empirycznym korzystają z tych samych obserwacji i ustalonych losowań.
6. Przeliczenia scenariuszy, figury, tabele, eksporty do Unity, aktualizacja materiałów i kompilacja sprawozdania. Każdy punkt poniżej ma własny status odbioru.

## Raporty i eksperymenty do ponownego obliczenia

- [x] Kalibracja i walidacja korytarza: `WYNIKI_M3.md`, `WYNIKI_M4.md`, `DOKLADNOSC_DES_WZGLEDEM_ROZKLADU.md`, `REKALIBRACJA_179_20261027.md`; wygenerowane tabele i figury korytarza w `docs/raport/generated/`.
- [x] Cała sieć i ablacje: `WYNIKI_M6.md`, `POROWNANIE_MODELI_CALEJ_SIECI.md`, `WSPOLNE_ZAKLOCENIA_DES.md`; `tools/m6/evaluate_{city,model_comparison,shared_ablation,chronological,chronological_retro}.py` i odpowiednie podsumowania/figury.
- [x] Przenoszenie opóźnień: `ZAPAS_NA_PETLI.md`, `tools/reports/render_loop_propagation.py`. Część wyłącznie obserwacyjna pozostaje bez zmian; części GPS/DES i DES bez obiegów wymagają przeliczenia.
- [x] Oznaczyć jako archiwalne scenariusze historyczne M5: `WYNIKI_M5.md`, `M5_SYNTEZA.md`, `M5_33_*.md`, `M5_34_KASKADY.md`, `M5_35_ZBIJANIE.md`; odpowiadające moduły `scenarios/*_runner.py`, `chronology_baseline.py`, `fixed_source.py`, `reserve_smoke.py`. Wyników starych, nieodtwarzanych wariantów nie przenosimy do nowej syntezy.
- [x] Zakłócenia całej sieci: `M6_MAPA_ZAKLOCEN.md`, `WRAZLIWOSC_NA_ZAKLOCENIA.md`; `tools/m6/{city_disruptions,disruption_sensitivity}.py` i generatory wykresów. Ponownie ocenić ranking lokalizacji i kaskady.
- [x] Autobus rezerwowy: `tools/m6/{reserve_bus,export_reserve_bus_demo}.py` oraz odnośniki w dokumentacji; odtworzyć kontrolę i obie polityki z nowym modelem.
- [x] Przykład 301: `PILOT_301.md`, `STARTY_301.md`; historyczne porównanie startów pozostaje diagnozą, ale wnioski o nowym modelu i efekt zapasu wymagają nowego refitu. Wariant skracania jazdy o arbitralne 20% usunięto z materiału na spotkanie.
- [x] Nowa linia: `M5_S6_NOWA_LINIA.md` i operacyjne wyniki `new_line_runner.py`; geometria trasy, graf pieszy, kontrolowane rozkładowe czasy podróży i koszt planowej oferty nie zależą od tej poprawki. Przeliczyć wyłącznie komponent DES, z jawnym rozróżnieniem w raporcie.
- [x] Liczniki i replay: `M6_AUDYT_LICZNIKOW.md`, `tools/m6/{export_replay,audit_replay_counts,split_replay}.py`; ponownie sprawdzić liczby autobusów i czasy GPS/DES.

## Unity i materiały do aktualizacji

- [x] Nowe eksporty w `StreamingAssets/data/des_179`, `des_179_fit_20261027`, `m6_city`, `m6_incident`, `m6_reserve_bus` oraz operacyjny `s6_hypothetical`. Plików JSONL nie poprawiamy ręcznie.
- [x] Sprawdzić dane wspólne scen DES i Play sześciu scen porównawczych: `BusReplayDes179`, `BusReplayComparison179`, `BusReplayComparison179Calibrated`, `BusReplayDesCity`, `BusReplayComparisonCity`, `BusReplayCityIncident`, `BusReplayReserveBus`, `BusReplayNowaLinia`. Nazwy i odnośniki sprawdzono; osobne sceny BusReplayDes179 i BusReplayDesCity korzystają z tych samych paczek, ale nie otrzymały osobnej kontroli Play w tym odbiorze.
- [x] Sceny wyłącznie GPS: `BusReplay`, `BusReplayTerrain`, `BusReplayCity`, `BusReplayMixedFleetDemo` nie wymagają zmiany pozycji z powodu reguły DES.
- [x] `docs/meetings/spotkanie-2/README.md`, `KONSPEKT.md` i `docs/materialy/PUNKTY_DO_SPOTKANIA.md`: zastąpić tylko sprawdzone wyniki; nie prezentować historycznych liczb jako oceny nowego modelu.
- [x] `docs/raport/chapters/04-model.tex`: nowa reguła; `06-rezultaty.tex`, `07-dyskusja.tex`, `08-podsumowanie.tex` i `generated/`: nowe wyniki, podpisy i wnioski. Opis danych i planowych podróży zmienia się tylko tam, gdzie zależy od fitu.
- [x] `docs/model/MATEMATYKA_PROJEKTU.md`, opisy kalibracji/walidacji i instrukcje odtworzenia: wzory, wersja modelu, ścieżki, sumy kontrolne i aktualne odnośniki do kodu.
- [x] Milestones M3-M6 i N, indeks wyników oraz dziennik: odróżnić historycznie zakończone zadania od otwartego przeliczenia. Nie zmieniać historycznych wpisów dziennika.

## Odtworzenie uruchomionego dopasowania

`uv run python tools/calibration/refit_scheduled_start.py`

Domyślny katalog: `data/processed/scheduled-start-refit-v1`. `protocol.json` przypina migawki danych i kodu, `progress.json` zapisuje stan etapu, `corridor.log` zawiera kolejne próby, a `corridor/study.sqlite3` umożliwia wznowienie tego samego badania. Domyślnie skrypt wykonuje etap wspólnego fitu. `--phase layers` sprawdza jego ukończenie, ponawia kontrolę interakcji i następnie fit grup. Publikacja rejestru oraz dalsze etapy pozostają osobnymi punktami odbioru. Wywołanie powtórne wznawia zgodne dopasowanie, a nie podmienia ukończonych historycznych wyników.

## Stan wykonania 11.11.2026

- Poprawiono sześć silników i dodano 29 testów kontraktu startu. Zestaw 367 testów sim/calib/validation przeszedł w całości. Przegląd ujawnił zależny od starej nazwy wariantu warunek eksportu pokazu 179; jego test najpierw potwierdził błąd, a po korekcie przeszedł. Pełny zestaw ujawnił jeszcze pominięcie reguły w macierzowym silniku scenariuszy C4; poprawiono je i dodano kontrolę zgodności obu wersji. Końcowe uruchomienie całego zestawu zakończyło się wynikiem 929/929 (170,33 s); osobno przeszedł nowy test niezmienności manifestu przyszłej oceny. Ruff i kontrole formatowania są czyste.
- Zakończono 128 prób wspólnego fitu. Najlepszy pozostał treningowy punkt startowy, z odległością celu 2,6726; optymalizacja nie poprawiła go w tym budżecie. Nie jest to jeszcze nowy wynik walidacji ani dowód poprawy dokładności.
- Kontrola interakcji zakończyła się bez przekroczenia progu materialnej poprawy 2%. Ukończono dwa nowe dopasowania grupowe (seedy 1317 i 1318, po 96 prób); wybrano seed 1318 na podstawie celu treningowego. Zamrożono nowe prognozy leave-line-out i uruchomiono kolejkę wszystkich pozostałych linii.
- We wszystkich 51 408 kursach pięciu dni treningowych początkowy planowy przyjazd i odjazd mają ten sam czas. Dodatkowe zabezpieczenie pełnego początkowego postoju w silnikach chronologicznych nie zmienia więc tej próby treningowej.
- Sprawozdanie skompilowano lokalnym Tectonic. Wbudowany kompilator odrzucił odczyt istniejących figur spoza katalogu `docs/raport`; lokalna kompilacja tego samego `main.tex` zakończyła się poprawnie.

Manifest przyszłej oceny przypięto w osobnej migawce `evaluation-spec/` (SHA `b17e2989fd1697d6994ab3352ad42a98966fe4e01a12ed30879092f9608eb3ec`). Zmiana treści protokołu podczas wznowienia jest odrzucana.

## Kontrola samej reguły startu - ukończone porównanie

Żeby oddzielić skutek poprawki od skutku dopasowania parametrów, wykonaliśmy dodatkowe porównanie na niezmienionym, wcześniejszym rejestrze 146 dopasowań. W obu wariantach obowiązuje minimum jazdy 1 s; zmieniliśmy tylko czekanie na początku kursu. Warianty korzystają z tych samych losowań. Oceniliśmy 704 844 obserwowane przyjazdy z 28-30 października oraz 3-4 listopada, po dziesięć powtórzeń na dobę. To ta sama próba i wagi co w dotychczasowym porównaniu całej sieci. Historyczny wynik DES został odtworzony z dokładnością do 0,000001 s.

| Wariant | Średni błąd bezwzględny przyjazdu względem GPS [s] | RMSE przyjazdu względem GPS [s] |
| --- | ---: | ---: |
| Godziny z rozkładu | 312,4 | 1355,4 |
| Wcześniejsze parametry DES, dawna reguła startu | 320,8 | 1355,0 |
| Te same parametry DES, czekanie na początku kursu | 307,5 | 1352,2 |

![Średni błąd przyjazdu i zmiana błędu w każdej z pięciu dób po wprowadzeniu czekania](../figures/m6/start-rule-controls.png)

Sama reguła czekania zmniejszyła MAE o 13,4 s, czyli około 4,2%. Poprawa wystąpiła w każdej z pięciu ocenianych dób. Opisowy przedział 95% dla zmiany MAE wyniósł od -14,7 do -12,0 s; obliczyliśmy go przez losowanie całych dób z zachowaniem sparowania wariantów. Opisuje tę krótką próbę, bez wniosku o stabilności sezonowej.

Średni MAE wariantu z czekaniem był o 4,9 s mniejszy od rozkładu. Przedział dla tej różnicy wyniósł od -16,1 do +7,3 s i obejmuje zero, więc próba nie rozstrzyga jednoznacznie przewagi nad rozkładem. Duże odchylenia pozostają niedoszacowane: średnia z dobowych 90. percentyli bezwzględnego odchylenia od planu wyniosła 437,9 s w wariancie z czekaniem oraz 633,4 s w GPS.

W 514 370 początkach kursów z wszystkich powtórzeń stary model miał 92 935 odjazdów ponad minutę przed czasem, czyli 18,1%. Po wprowadzeniu reguły nie wystąpił żaden przedwczesny początkowy odjazd. Liczby te obejmują powtarzane symulacje, a nie tyle niezależnych kursów GPS.

To porównanie mierzy skutek samej reguły przy wcześniejszych parametrach. Wynik ponownego dopasowania opisano w [aktualnym porównaniu modeli](POROWNANIE_MODELI_CALEJ_SIECI.md). [Agregaty i tożsamość źródeł](../benchmarks/scheduled-start-controls.json).

Pierwotne uruchomienie kontroli: `uv run python tools/m6/evaluate_scheduled_start_controls.py`; odtworzenie agregatów i wykresu: `uv run python tools/reports/render_scheduled_start_controls.py`. Kontrola ma własny manifest i partycje w `data/processed/scheduled-start-refit-v1/start-rule-controls/`.

## Kolejka wszystkich linii i ponowienia

Nowe warstwy i sześć wspólnie dopasowanych linii zapisano w `configs/calib/scheduled-start-v2/`, commit `e7c08753`. Nowe prognozy sześciu odłożonych linii powstały przed ich lokalnymi dopasowaniami i są powiązane z tym commitem przez `loo_freeze.yaml`. Zweryfikowano nieujemny początkowy odjazd dla 27 720 początków kursów w tych prognozach.

`uv run python tools/calibration/refit_scheduled_routes.py` uruchamia lub wznawia 51 partii po maksymalnie trzy linie. Łącznie obejmuje 152 pozostałe linie, w tym linie ze zbyt małą próbą, dla których zapisuje jawny status i nowe parametry grupowe. Partie pracują równolegle, a publikacja rejestrów zachodzi w ustalonej kolejności. Każda linia dostaje 64 próby, zgodnie z zamrożoną konfiguracją. Wstępna kontrola danych wykazała 148 linii z co najmniej 200 poprawnymi obserwacjami; ostateczną liczbę udanych fitów ustali kolejka i ewentualne retry.

Po ukończeniu wszystkich zwykłych partii `uv run python tools/calibration/refit_scheduled_routes.py --retry-failed` ponawia linie o statusie failed z istniejącym protokołem warm-start i budżetem 48 prób. Warm-start pochodzi wyłącznie z nowych zaakceptowanych parametrów i geometrii dni calib. Awaria całej zwykłej partii wymaga najpierw zwykłego wznowienia. Po rozpoczęciu retry kolejne wznowienia również używają `--retry-failed`, aby nie odtworzyć starszego rejestru sprzed retry.

Pierwsza publikacja wykryła odziedziczony znacznik parent_training_identity, który przesłaniał dokładną zgodność rzeczywistych skrótów nowych danych treningowych. Poprawiono kontrolę: akceptuje dokładną tożsamość danych albo zgodną, historyczną tożsamość rodzica. Pozostałe kontrole modeli, kontraktów i manifestów nadal obowiązują. Test najpierw odtworzył odmowę publikacji, a następnie potwierdził korektę. Dziewięć gotowych dopasowań opublikowano po wznowieniu bez ponownego liczenia.

Dla dokładnego odtworzenia zachowano osobny `control-runtime/`, zgodny ze wszystkimi skrótami kodu i helperów zapisanymi w manifeście kontroli. Polecenie z katalogu repozytorium:

```bash
PYTHONPATH=data/processed/scheduled-start-refit-v1/control-runtime/src uv run python data/processed/scheduled-start-refit-v1/control-runtime/tools/m6/evaluate_scheduled_start_controls.py --root data/processed/scheduled-start-refit-v1 --m6 data/processed/m6-20261107-v1
```

Odtworzenie z tej kopii zweryfikowano po korekcie publikacji rejestru; agregat zachował identyczny SHA. Późniejsza zmiana modułu publikacji, nieużywanego przez kontrolę, nie zastępuje zapisanej wersji jej runtime.

## Odbiór bieżącego etapu

- Przeszły wszystkie 943 testy projektu; Ruff src/tests oraz kontrola formatowania src i zmienionych testów są czyste.
- Przegląd kolejki wskazał brak osobnego retry dla statusu failed; dodano `--retry-failed`, test dyspozycji i ochronę przed pomyleniem retry z wznowieniem awarii całej partii. Wyjątek kontrolera zapisuje stan failed zamiast pozostawić running. Kontroler ma wyłączną blokadę uruchomienia.
- Ukończona kontrola samej reguły ma komplet pięciu partycji i odtwarza wcześniejszy punkt odniesienia. Wykres obejrzano po wygenerowaniu.
- Ukończono 51/51 partii bez nieudanych dopasowań: 148 linii ma własne parametry, obejmujące 99,94% z 694 572 poprawnych przyjazdów treningowych. Dziesięć linii ma za mało danych, a dwie dalsze nie mają poprawnych przyjazdów treningowych; korzystają z nowych parametrów grupowych. [Pokrycie](../benchmarks/scheduled-refit-coverage.json), [szczegóły linii](../benchmarks/scheduled-refit-coverage.csv).
- Przeszły wszystkie 953 testy projektu (381,32 s), w tym dziesięć testów nowej oceny.
- Ukończono ocenę całej sieci: pełny nowy DES MAE 312,3 s, rozkład 312,4 s, DES bez wspólnych zakłóceń 298,7 s. Nowe dopasowanie ma MAE o 4,9 s wyższy niż stary model po samej korekcie startu. Wariantów nie wybierano według tych dni oceny. [Agregaty](../benchmarks/scheduled-refit-models.json).
- Ukończono ocenę sześciu linii korytarza na trzech dniach roboczych i dwóch weekendowych, łącznie 84 904 poprawne przyjazdy. Wyeksportowano nowe tabele i figury do istniejącego sprawozdania. [Wyniki i pochodzenie](../benchmarks/scheduled-refit-corridor.json).

## Dalsze przeliczenia - stan po scenariuszach

- Ukończono [wspólne zakłócenia](WSPOLNE_ZAKLOCENIA_DES.md), [przerwy między kursami](ZAPAS_NA_PETLI.md), [mapę zakłóceń](M6_MAPA_ZAKLOCEN.md) i [1620 porównań wielkości zakłócenia](WRAZLIWOSC_NA_ZAKLOCENIA.md). Nowe figury i agregaty mają prefiks scheduled-refit, bez zastępowania starszych plików wynikowych.
- Ukończono [autobus rezerwowy](../experiments/AUTOBUS_REZERWOWY.md) dla reakcji po 2, 5 i 10 min. Różnica między regułami nie jest jednoznaczna; wcześniejszy przykład zmienił kierunek wyniku po ponownym dopasowaniu.
- Ukończono [360 przebiegów 301](PRZELICZENIE_301.md), bez arbitralnego skracania jazdy. Wykryto skrajne losowanie t-Studenta, które podnosi średnie błędy. To otwarte ograniczenie stabilności dopasowania, a nie wynik usunięty z próby.
- Opublikowano 148 zestawów parametrów w configs/calib/scheduled-start-v2, z manifestem identycznym jak końcowa migawka rejestru. Pliki danych i badania pozostają poza Gitem.
- Odświeżono lokalne paczki m6_city, m6_incident, m6_reserve_bus, des_179 i des_179_fit_20261027, przy zachowaniu ścieżek używanych przez sceny oraz istniejących obserwacji GPS. [Skróty eksportów miejskich](../benchmarks/scheduled-refit-unity-exports.json). Kontrolę Play, konsoli, terenu i liczników ukończono 12.11, zgodnie z manifestem eksportów.
- Pełny eksperyment nowej linii ukończył 90 jednostek doba/powtórzenie i 1170 realizacji, z niezmienionymi trajektoriami oryginalnych kursów. [Nowe wyniki](M5_S6_NOWA_LINIA.md). Ukończono także 60 miejskich przebiegów z kontrolą obiegów między liniami; jedyną parą z wynikiem we wszystkich trzech dobach była 229-310, z małą różnicą korelacji +0,0022. [Agregaty](../benchmarks/scheduled-refit-city-blocks.json).
- Po dodaniu ochrony wersji wejść scenariuszy przeszło 957 testów projektu (150,53 s). Nowe testy najpierw odtworzyły brak zachowania wersji w eksporcie i brak jawnego kontekstu modelu; po poprawkach przeszły. Ruff src/tests jest czysty.

Skrajne losowanie 301 wymaga kontroli przed końcowym przyjęciem parametrów. Średnia przyjazdów z ustalonego zestawu ziaren nie jest pełną oceną stabilności Monte Carlo. Starsze skany M5 i historyczna diagnoza startów pozostają jawnie oznaczone; nie podmieniamy ich liczb bez odtworzenia odpowiadającego protokołu.

## Odbiór końcowy bieżącego przeliczenia - 12.11.2026

- Niezależny przegląd wykrył niejawne włączanie nowej reguły przy historycznych wejściach scenariuszy i niepełny skrót kodu nowych ewaluatorów. Dodano jawne kontrole kontekstu i pełny skrót źródeł; regresje najpierw odtworzyły błędy, następnie przeszły. Oceny korelacji i 301 ponowiono w katalogach v2, z identycznymi wynikami liczbowymi.
- Zachowano pełny planowy postój początkowy również w silnikach szybkich i SimPy. Test porównujący sześć silników najpierw wykazał trzy błędy. Audyt 45 migawek planu nie znalazł niezerowego początkowego postoju, więc poprawka nie zmienia ukończonych dopasowań i wyników. [Audyt](../benchmarks/scheduled-refit-initial-dwell.json).
- Pełny zestaw Python: 958/958 testów (216,71 s). Ruff i formatowanie kodu oraz zmienionych testów poprawne. Unity EditMode: 237/237. Ochrona scenariuszy akceptuje pary nowego wariantu i odrzuca pary mieszane lub nieznane wersje.
- W Play sprawdzono BusReplayComparisonCity, BusReplayCityIncident, BusReplayReserveBus, BusReplayComparison179, BusReplayComparison179Calibrated i BusReplayNowaLinia: dane nowego modelu, postęp klatek, brak pominiętych wierszy i błędów konsoli. W scenach z kilkoma wariantami przełączenie zachowuje czas. Edytor pozostawiono na BusReplayCity, poza Play.
- Odłożona drobna uwaga przeglądu: identyfikatory par pokazów incydentu i rezerwy nie zawierają dokładnego SHA rejestru. Bieżące pliki są powiązane z konkretnym rejestrem przez zewnętrzny manifest eksportów; przyszłe podmienianie pojedynczych plików wymaga zachowania tej kontroli.

Na etapie odbioru poprzedniego commita starsze skany M5, profile wrażliwości parametrów i pełne zestawienie metryk leave-line-out nie były jeszcze odtworzone. Skany rezerwy, kaskad, interakcji i metryki leave-line-out uzupełniono w dalszej części 12.11. Mają oznaczenie historii albo otwartego etapu; nie są podstawą nowych wniosków. Dalsza kontrola stabilności ogona oraz końcowe zamrożenie danych pozostają osobnymi zadaniami.

## Uzupełnienie leave-line-out i dawnych skanów - 12.11.2026

Ukończono ocenę zamrożonych prognoz sześciu linii i porównanie z lokalnym dopasowaniem na tych samych trzech ziarnach i 55 185 poprawnych przyjazdach. [Pełny raport](PRZENOSZENIE_DES_NA_INNE_LINIE.md). DES bez danych linii miał niższy RMSE niż rozkład na pięciu liniach; lokalny fit poprawił cztery, a pogorszył dwie.

Na polecenie użytkownika uruchomiono również ponowienie pełnych skanów rezerwy, kaskad i interakcji. Nowy projekt zachowuje oryginalny panel 27 linii mimo większego rejestru parametrów. Referencja skalarna, bramka macierzowa i nowe katalogi oddzielają poprzedni wariant modelu od bieżących obliczeń. Wszystkie partycje i raporty tych trzech skanów są już ukończone. [Nowe wyniki, koszty i ograniczenia](PONOWIONE_EKSPERYMENTY_DES.md).

Końcowy odbiór uzupełnienia: pełny C4 540 jednostek i 21 600 realizacji, kaskady 54 000 sparowanych szoków i 108 000 realizacji, interakcje 2520 zaplanowanych przebiegów (1429 jawnie poza domeną). Zachowano panel 27 linii, wspólne próby, źródła i tożsamości kodu. Profilowanie parametrów Morris/Sobol pozostaje historią wcześniejszego fitu; nie jest ponowionym eksperymentem z tej części. Stabilność ciężkiego ogona i końcowe zamrożenie danych pozostają otwarte.
