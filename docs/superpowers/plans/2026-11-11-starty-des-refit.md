# Odjazdy początkowe DES i ponowne dopasowanie

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:executing-plans. Realizacja samodzielnie na feature/ranking-opoznien, zgodnie z poleceniem użytkownika; PR po zakończeniu.

**Goal:** Ujednolicić zakaz odjazdu przed czasem na początku każdego kursu, ponownie dopasować parametry i zastąpić aktywne wyniki zgodnymi przeliczeniami.

**Architecture:** Jedna jawna reguła modelu obowiązuje w silniku szybkiej kalibracji, SimPy, chronologicznym i wariantach operacyjnych/interakcyjnych. Nowy wariant ma osobną tożsamość, nowe katalogi wejść, dopasowań i wyników. Historyczne migawki pozostają niezmienne i służą jedynie porównaniu.

**Tech Stack:** Istniejący Python, NumPy, SimPy, Optuna, YAML, Parquet i eksport JSONL do Unity; bez nowych zależności.

## Uzgodniony zakres

- Pierwszy przystanek każdego kursu: odjazd nie wcześniej niż plan; zachowanie dostępności pojazdu, minimum obrotu i planowego postoju. Model nadal może przyjechać przed czasem na przystanki pośrednie i nie otrzymuje tam nowego wyrównywania do rozkładu.
- Nie wystarcza przeliczenie ze starymi parametrami. Ponownie dopasowujemy warstwę wspólną, grupy i linie. Dni oceny nie uczestniczą w optymalizacji.
- Wariant historyczny jest jawnie wybierany wyłącznie do diagnostyki. Metadane, kontrakty i wznowienie muszą odróżniać warianty; nie wolno podmieniać starej migawki.
- Zachować niezacommitowane zmiany użytkownika w materiale na spotkanie i dwóch zasobach Unity. Commity obejmują tylko własne zmiany. Nie edytować TEMAT.md i nie commitować data/.

## Audyt zależności

- [x] Silniki: src/krakbus/sim/{model,params,fast,engine,chronological,chronological_interactions,interactions,operational}.py. Ujemne delta i ucięte warunki brzegowe mogą rozpocząć kurs przed czasem. Sama reguła pętli nie obejmuje korzeni obiegów.
- [x] Kalibracja: CalibrationContext.evaluate -> simulate -> fast; corridor/global -> groups -> batch/route. Potrzebna nowa migawka sim.yaml, min_travel_s=1 i nowy kod workerów; stary zamrożony worker nie zawiera poprawki.
- [x] Wyniki zależne: porównanie DES/rozkład/AR/empiryczny, pełna sieć i korytarz, ablacje, interakcje, zapas na pętli, rezerwa autobusów, zakłócenia/kaskady i 301, część operacyjna nowej linii. Ranking oparty wyłącznie na GPS i piesze porównanie rozkładowe nie zależą od reguły DES.
- [x] Zbudować maszynowy wykaz powiązań skrypt -> protokół -> raport/figura -> scena i oznaczyć status każdego przeliczenia.
- [ ] Przejrzeć docs/raport/main.tex i pliki składowe, docs/meetings/spotkanie-2/{README,KONSPEKT}.md, docs/results, docs/benchmarks, docs/figures, milestone M3-M6 oraz konfiguracje/StreamingAssets Unity. Starsze wpisy dziennika zachować jako historię.

## Task 1: Reguła modelu i testy

- [x] Napisać testy: ujemny start korzenia, ujemne delta następcy, ujemny warunek brzegowy, spóźniony poprzednik, postój początkowy, przystanek pośredni, jawny wariant historyczny, zgodność silników i YAML.
- [x] Zobaczyć ich błąd przed zmianą. Wdrożyć wspólną regułę i wersję modelu we wszystkich sześciu silnikach.
- [x] Uruchomić testy sim/calib/validation, a następnie pełny zestaw 929 testów i osobno test manifestu oceny oraz Ruff; dopisać dziennik i milestone; kod w commicie 21a0a2a6.

## Task 2: Nowe dopasowanie

- [x] Zweryfikować źródłową migawkę treningową i rozłączność dni oceny. Zamrozić nową migawkę i kod, zachowując sumy kontrolne źródeł oraz ustawienia prób/ziaren.
- [x] Ukończyć wspólny fit korytarza (128 prób), nowe dopasowania grupowe (2 x 96) oraz zamrożenie prognoz sześciu odłożonych linii przed ich lokalnym dopasowaniem.
- [x] Dokończyć kolejkę 152 pozostałych linii (51 partii, po 64 próby na kwalifikującą się linię) i potrzebne retry.
- [x] Zapisywać trwały postęp i niepowodzenia, wznowienie tylko zgodnych badań. Publikować kolejno ukończone partie; dodać osobny retry, wyłączną blokadę i testy ochrony przed mieszaniem starych warstw z nowymi.

## Task 3: Przeliczenia i publikacja

- [x] Ukończyć kontrolę stare parametry/stara reguła vs stare parametry/nowa reguła na tych samych 704 844 przyjazdach; zapisać tabelę, wykres i przedziały po dniach. Wynik pełnego refitu dołączono po ukończeniu kolejki.

- [x] Osobno porównać: stare parametry/stara reguła, stare parametry/nowa reguła, nowe parametry/nowa reguła na tych samych obserwacjach i losowaniach. Wynik oceniany na danych nieużytych do fitu; raportować MAE/RMSE, ogon, starty i pokrycie.
- [ ] Przeliczyć zależne eksperymenty, tabele, figury i eksporty; sprawdzić komplet partycji i nieujemne początkowe opóźnienia odjazdów.
- [ ] Zaktualizować sprawozdanie i materiał na spotkanie wyłącznie sprawdzonymi wynikami. Wyraźnie oznaczyć historyczne/pending raporty i sceny.
- [ ] Skompilować istniejący LaTeX, obejrzeć zmieniane figury, sprawdzić sceny i niezależny przegląd; commity. PR dopiero na polecenie użytkownika.

## Review Focus

- Korzeń obiegu i ucięty poprzednik też muszą czekać do planu; sama zmiana loop_departure nie wystarcza.
- Zakaz wczesnego odjazdu nie może usuwać spóźnienia ani przenosić wyrównywania na wszystkie przystanki.
- Chronologia, pełen postój i minimum obrotu pozostają obowiązujące także przy niezerowym początkowym postoju.
- Kontrakty zapisują regułę i kod; istniejąca partycja z innej wersji nie jest uznawana za nowy wynik.
- Kalibracja nie używa dni oceny, a poprawa na jednej linii nie jest wnioskiem o całej sieci.
