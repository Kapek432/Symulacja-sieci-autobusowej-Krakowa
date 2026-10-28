# Ponowna kalibracja 179 - dane dostępne do 27.10.2026

**Cel:** Wykonać issue #66 dla linii 179 na aktualnych danych, w wariancie chronological-v1, z odrębną kalibracją i oceną valid. Data odcięcia oznacza ostatni dostępny zapis, a nie gwarancję kompletnego dnia 27.10.

**Podstawa:** Zakres uzgodniony w issue #66 i polecenie użytkownika z 27.10.2026. Zachować historyczne modele, podziały i wyniki M3-M5. Bez aktualizacji scen i eksportów Unity oraz bez PR, dopóki użytkownik go nie zleci.

**Podejście:** Istniejący pipeline Python/Optuna, osobne konfiguracje, katalog pochodnych danych i niezmienna migawka. Zachować wcześniej odłożone valid poza treningiem. Nowe daty przypisać przed optymalizacją, na podstawie kompletności i wersji GTFS. Sprawdzić zgodność minimum 1 s i tożsamości cache; nie przenosić trialów ani skal z poprzednich badań.

## Zadania

- [x] Zaktualizować datę odcięcia w #66 i zachować stan bazowy źródeł, konfiguracji oraz lokalnych assetów Unity.
- [x] Zamrozić dostępny zakres wejść, przeliczyć events/chains w osobnym katalogu i sprawdzić kompletność, GTFS oraz dane po zmianie czasu; 25.10 pozostaje dniem specjalnym.
- [x] Ustalić podział calib/valid, zakres parametrów, objective, budżet i seedy przed uruchomieniem optymalizacji. Zapisać uzasadnienie stałych parametrów i ograniczenia identyfikowalności na jednej linii.
- [x] Utworzyć nową migawkę chronological-v1, przetestować zgodność obu silników i działanie minimum czasu w ścieżce kalibracji oraz zależność kontraktu/cache od modelu i wejść. Ewentualne poprawki kodu poprzedzić regresją.
- [x] Uruchomić kalibrację, zachować próby, wybrać model wyłącznie na calib i wykonać niezależną ocenę na valid oraz porównanie z historycznymi parametrami w tym samym wariancie chronologicznym.
- [x] Sprawdzić przyrosty, opóźnienia, ogony, pętle, chronologię, nakładanie kursów i osiąganie technicznego minimum; zapisać dane liczbowe i ograniczenia.
- [x] Uzupełnić raport, konfigurację wyniku, checklisty i dziennik; wykonać właściwe testy, Ruff i przegląd. Dane i duże artefakty pozostają lokalnie.

## Wynik i ograniczenie

Raport i konfiguracja kandydata są gotowe. Pełny score valid pozostaje niedostępny z powodu dwóch rzadkich cech pętli; zapisano `complete: false`, bez zmiany celu i refitu po ocenie. Wynik mediany i prawego ogona jest mieszany, a dryf poza szczytem blisko granicy. Kandydat nie został automatycznie aktywowany. Odhaczenie kroków oznacza wykonanie badania i jawnej oceny, nie potwierdzenie przewagi. Testy: 572/572; przegląd eksperymentu i poprawki dat bez znalezionych blokujących usterek.

## Ograniczenia interpretacji

- Wcześniejsze valid były już oceniane w M3; raportować je oddzielnie od nowych dni, gdy to możliwe.
- Weekend, dzień specjalny, luki i niekompletna doba nie stają się automatycznie treningiem. Zmiana czasu wymaga kontroli rzeczywistych znaczników epoki i dat obsługi.
- Jedna linia nie identyfikuje automatycznie wspólnego u, efektu dnia ani gamma; każde ponowne oszacowanie albo pozostawienie parametru wymaga jawnego uzasadnienia.
- Poprawa funkcji celu i rozrzut Monte Carlo nie są przedziałami ufności parametrów ani dowodem ogólnej przewagi modelu.
