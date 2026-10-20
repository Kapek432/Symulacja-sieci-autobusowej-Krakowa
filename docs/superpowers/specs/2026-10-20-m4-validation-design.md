# M4 — specyfikacja walidacji i rozszerzenia sieci

Data: 2026-10-20. Zakres: issue #13 i `docs/milestones/M4_walidacja.md`.
Status: specyfikacja zatwierdzona przez użytkownika 2026-10-20.
Plan implementacji: [2026-10-20-m4-validation.md](../plans/2026-10-20-m4-validation.md).
Dokument opisuje wymagania, nie potwierdza ukończenia M4.

## Cel i granice

Ocenić zamrożony model M3 na niewykorzystanych do dopasowania dniach i liniach,
porównać go z prostymi modelami oraz określić wkład jego składników. Następnie
domknąć ocenę korytarza i rozszerzyć kalibrację per linia na znaczącą część sieci.
Wyniki, także negatywne, mają być odtwarzalne i nadawać się do sprawozdania AGH.

Wybrano powtarzalny pipeline zamiast jednorazowego notebooka. Ponowne uruchomienie
na nowych danych ma tworzyć nową ocenę bez zmiany wybranego modelu. Ponowna
kalibracja jest osobnym eksperymentem. M4 nie obejmuje scenariuszy M5, rozbudowy
Unity ani obowiązkowego pokrycia kalibracją 100% sieci, należącego do M6.

## Zweryfikowany punkt startowy

- Podział `configs/days_split.yaml`: calib 05/07/09/12/13.10.2026,
  valid 06/08/14.10.2026, split `s-2a3c21f60441e1b2`, manifest `dd5a166abd0e2966`.
- `require_loo_freeze` zaakceptował rejestr i zamrożone artefakty dla
  123/138/139/194/494/704. Źródłem tożsamości modeli są pliki i ich SHA-256,
  a nie samo oznaczenie gałęzi albo nazwa katalogu.
- `configs/calib/routes/` zawiera modele 124/144/169/173/174/179. Sama obecność
  plików nie oznacza ukończenia oceny batcha ani poprawnego coverage.
- Lokalne `days.csv` zawiera kompletne weekendy 10–11.10; 15.10 jest provisional.
  Brak kolejnego kompletnego dnia roboczego do oceny out-of-time.
- Role w `days.csv` są nieprzypisane; dla istniejącego eksperymentu obowiązuje
  zamrożony YAML. Przed oceną trzeba ponownie sprawdzić fingerprinty wejść.

## Architektura i przepływ danych

Nowy pakiet `src/krakbus/validation/` będzie koordynować ocenę. Wykorzystuje
istniejące API snapshotów, rejestru, sieci, symulacji i metryk z `calib/` oraz
`sim/`; nie tworzy drugiego silnika ani drugiego mechanizmu podziału danych.
Ewentualne wydzielenie wspólnych funkcji zachowuje dotychczasowe interfejsy M3.

Odpowiedzialności są rozdzielone:

1. Protokół i wejścia: wybór kohort dni, modeli, linii i replikacji oraz kontrola
   SHA, rozkładów GTFS, pokrycia i wykluczeń.
2. Predykcje: adapter zamrożonych prognoz M3, uruchomienie DES, baseline'y
   i jawne przekształcenia konfiguracji dla ablacji.
3. Ocena: wspólne klucze obserwacji, metryki zdarzeń i zależności, agregacja
   po dniach, przedziały niepewności i porównania parami.
4. Raportowanie: tabele maszynowe, wykresy, opis ograniczeń i odnośniki do
   artefaktów; bez ukrytego dopasowywania parametrów podczas raportowania.

Publiczne polecenie oceny ma przyjmować jawny snapshot, rejestr/prognozy,
protokół i katalog wyjściowy. Szczegóły składni zostaną określone w planie.
Progi i budżety mają być w `configs/config.yaml`, zgodnie z konwencją repo.

Wyniki trafiają do ignorowanego `data/processed/validation/<run-id>/`.
Manifest uruchomienia zapisuje kohorty dni, fingerprinty wejść, konfigurację,
pochodzenie warstw modelu, wersję kodu, silnik, seedy i kompletność zadań.
Istniejących wyników nie nadpisujemy. Wznowienie pomija wyłącznie zadania
kompletne i zgodne z manifestem; częściowe wyniki nie trafiają do podsumowania.
Zmiana protokołu, modelu lub danych wymaga nowej tożsamości uruchomienia.

## Protokół statystyczny

Główna ocena czasowa używa wyłącznie valid 06/08/14.10. Wszystkie parametry,
reguły fallback, budżety i seedy ustala się przed odczytaniem nowych wyników.
Nie wybieramy modelu ani progu na podstawie wyniku walidacyjnego. Zaobserwowane
słabości zapisujemy jako hipotezy dla kolejnego eksperymentu.

Wariant B jest główną oceną bez znajomości dnia: `e_d` losujemy z zamrożonego
rozkładu M3. Warunki brzegowe nie mogą korzystać z ocenianych obserwacji;
stosujemy istniejący bank empiryczny z calib, z zachowaniem wykluczeń LOO.

Wariant A ma charakter diagnostyczny i warunkowy. Rzeczywisty latentny `e_d`
nie jest obserwowany. Jego przybliżenie jest średnią reszt przyrostów opóźnienia
na kolejnych poprawnie obserwowanych odcinkach danego dnia po odjęciu dryfu
zamrożonego modelu; wykorzystuje filtr jakości i odcinków odziedziczony z M3.
Przy braku poprawnych par wynik ma status braku danych. Pozostałe parametry
pozostają zamrożone. Użycie obserwacji valid jest jawnie oznaczone i nie służy
do rankingu bezwarunkowej jakości prognoz. Adapter silnika ma umożliwić podanie
tego efektu bez zmiany kolejności pozostałych losowań.

Porównania używają klucza `service_date, trip_id, stop_sequence` i zgodnego GTFS.
Podstawą jest z góry ustalone wsparcie poprawnych obserwacji, wspólne dla modeli.
Brak predykcji modelu na wymaganym kluczu przerywa porównanie zamiast cicho
usuwać trudne przypadki. Coverage i powody wykluczeń raportujemy osobno.

Raportujemy RMSE średniej predykcji po replikacjach, odległość KS rozkładów,
kwantyle i udział opóźnień >300 s, korelacje kolejnych kursów oraz krzywe
`sigma_e` błędu odstępu między kursami. `sigma_e` nie jest odchyleniem opóźnienia
pojedynczego przyjazdu. KS jest miarą różnicy, nie testem z naiwnym p-value
traktującym zdarzenia zależne jako niezależne.

Agregacja główna daje równą wagę dniom; wynik ważony liczbą zdarzeń jest dodatkowy.
Porównania modeli są sparowane po dniu i wsparciu. Bootstrap losuje całe dni,
wspólnie dla porównywanych modeli; replikacje symulacji nie zastępują dni.
Przy trzech dniach CI są opisowe i mają ograniczoną wiarygodność. Osobno
raportujemy zmienność Monte Carlo. Niezdefiniowana korelacja, za mała próba
lub nieobecna linia dają jawny status i liczebność, nigdy sztuczne zero.

## Baseline'y, ablacje i walidacja przestrzenna

Baseline'y uczą się wyłącznie na calib: rozkład (zerowe opóźnienie), AR(1)
wzdłuż kursu i empiryczny rozkład przyrostów dla linii/odcinka/godziny.
AR generuje trajektorię od warunku początkowego, bez podawania prawdziwego
opóźnienia na każdym kolejnym przystanku. Rzadkie grupy empiryczne przechodzą
do szerszych grup i poziomu zbiorczego według stałej hierarchii; każda predykcja
zapisuje poziom fallback. Dla LOO dopasowanie i fallback wykluczają sześć linii
chronionych, a grupowanie opiera się na danych calib i metadanych rozkładu.

Ablacje: bez łańcuchów, bez `u`, bez `e_d`, bez przejść bloków między liniami
oraz bez interakcji. Wyłączenie łańcuchów rozcina wszystkie połączenia kursów;
wyłączenie bloków międzyliniowych zachowuje połączenia wewnątrz linii.
Warunki początkowe i pozostałe składniki pozostają zgodne z protokołem.
Wspólne liczby losowe zachowujemy tam, gdzie pozwala na to tożsamość zdarzeń;
zmiany grafu wymagają mapowania po identyfikatorach, a nie numerze wiersza.

Zamrożony model M3 ma gamma=0: jego ablacja interakcji jest kontrolą tożsamości,
nie dowodem braku znaczenia interakcji. Dodatnie warianty z eksperymentów M3
porównujemy jako osobne zamrożone modele, bez strojenia na valid. Szybki silnik
stosujemy tylko w obsługiwanej dziedzinie; gamma>0 wymaga właściwego silnika.

Ocena przestrzenna korzysta z oryginalnych zamrożonych prognoz LOO. Kalibracja
route-level może ruszyć dopiero po potwierdzeniu freeze. Wynik po takim fitowaniu
nie jest już walidacją przestrzenną; nadal może być walidacją czasową, jeśli fit
korzystał wyłącznie z calib. Oba typy wyników mają osobne oznaczenia i pochodzenie.

## Korytarz, bloki i rozszerzenie sieci

Korytarz obejmuje 179, 169, 174, 173, 144, 124 oraz 608, jeśli jest aktywna.
Wspólne zakłócenia odcinków i powiązania bloków muszą działać także po złożeniu
modeli route-level; testujemy to na pełnym przebiegu, nie samą obecnością YAML.

Graf linii rozróżnia wspólne odcinki i przejścia bloków. Pary połączone tylko
blokami i pary kontrolne dopasowane częstością wybieramy na calib i GTFS,
bez oglądania korelacji valid. Korelacje po dniu i oknie porównujemy w danych,
symulacji city i ablacji rozcinającej bloki międzyliniowe. Spadek korelacji
jest hipotezą do sprawdzenia, nie warunkiem uznania eksperymentu za wykonany.

Batch 2 weryfikuje pełny korytarz i uzupełnia brakujące poprawne modele. Batch 3
obejmuje sześć linii LOO, następnie linie z rankingu zdarzeń calib do co najmniej
50% pokrycia zdarzeń sieci przez zaakceptowane modele route-level. Coverage
liczymy względem wszystkich poprawnych zdarzeń calib; status grupowy nie liczy
się jako kalibracja per linia. Raport obejmuje też low_n, failed i inactive.
Smoke city korzysta z jawnego fallback grupowego dla pozostałych linii.
Budżety jobów i replikacji ustala plan przed uruchomieniem; wykonanie rejestruje
czas i zużycie zasobów. Nieudane zadania zachowują diagnostykę i stan wznowienia.

## Nowe dane i raport

Odświeżenie danych tworzy potomny snapshot istniejącym `prepare-calibration`.
Nowe kompletne dni robocze trafiają do osobnej kohorty out-of-time, weekendy
i dni specjalne mają osobne wyniki. Provisional nie jest oceniane jako pełna doba.
Przy braku kohorty raport wskazuje brak danych, bez oznaczania jej jako ukończonej.
Przeniesienie wcześniej chronionego valid do calib pozostaje zabronione.

`docs/WYNIKI_M4.md` ma zawierać protokół, identyfikatory uruchomień, wyniki
i ograniczenia. Dane liczbowe i wykresy powstają z artefaktów. Wizualizacje
obejmują Marey obs/sim, krzywe błędu odstępu i podgląd korytarza w pydeck.
Draft `docs/raport/` zachowuje osiem rozdziałów i styl wzorca AGH SSD;
oryginalny folder wzorca pozostaje bez zmian. Duże dane pozostają poza Git.

## Weryfikacja i kryteria odbioru

Testy obejmują odmowę przy zmienionym SHA, przecieku calib/valid i LOO,
niezgodnym GTFS, brakujących predykcjach i duplikatach; poprawność metryk na
małych przykładach; bootstrap dni i sparowanie porównań; rozcinanie bloków;
zachowanie pozostałych losowań przy ablacji oraz bezpieczne wznowienie.
Testy regresji chronią zamrożone artefakty i dotychczasowe API M3.

Odbiór wymaga rzeczywistych uruchomień na dostępnych valid, tabel baseline'ów
i ablacji, oceny sześciu LOO, korytarza, coverage >=50%, smoke city, wykresów
i draftu raportu. Dziennik i checklisty aktualizujemy wyłącznie dla wykonanych
punktów. Brak nowych dni/special days pozostaje jawną zależnością danych.
Słaby wynik modelu nie blokuje odbioru rzetelnie wykonanego eksperymentu.
