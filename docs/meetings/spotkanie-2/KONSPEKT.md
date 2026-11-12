# Konspekt prezentującego - drugie spotkanie

**Wyniki po ponownym dopasowaniu DES.** Porównanie modeli, liczniki, lokalne zakłócenia i oba pokazy 179 uwzględniają już nowy DES z czekaniem na początku kursu. Pełny operacyjny eksperyment nowej linii obejmuje już po 30 powtórzeń na każdą z trzech dób; scena korzysta z nowych eksportów. Rozkładowe porównanie podróży do Areny pozostaje niezależne od tej zmiany. [Stan prac](../../results/PRZELICZENIE_STARTOW_DES.md).

Otwórz obok Unity [materiał dla prowadzącego](README.md), wykresy oraz zrzut trasy. Pokaz obejmuje trzy sceny. Skalę całej sieci i audyt liczników omawiamy w tym samym przebiegu sceny porównawczej.

## 0:00-2:15 | Cała sieć i GPS/DES

- **Przed spotkaniem** uruchom `BusReplayComparisonCity` w Play, poczekaj na teren i obie warstwy, ustaw widok całego miasta i zatrzymaj zegar w okolicach 11:58. W tej scenie pełne wczytanie obu flot trwało około 40 s w jednym pomiarze. [Instrukcja uruchomienia](../../unity/UNITY_CITY.md#des-i-porównanie-gps-z-des-dla-całego-miasta)
- Pokaż koła GPS i romby DES w tym samym kadrze. Wyłącz i włącz jedną warstwę, żeby uwidocznić różnicę. Wspomnij o 158 liniach i 10 292 kursach.
- Podaj wartości z audytu o 11:58:04, nawet jeżeli suwak zatrzymał się na sąsiedniej sekundzie. Liczby 250 i 254 pochodzą z raportu, a scena pokazuje łączny licznik. Wyjaśnij flagę postoju w jednym zdaniu. [Wykres zastępczy](../../figures/m6/scheduled-refit-replay-counts.png)
- Po przejeździe GPS i DES pokaż tabelę dni roboczych. Wskaż, że na liniach 174 i 179 najmniejszy błąd miał DES bez wspólnych zakłóceń, a na pozostałych czterech model autoregresyjny. [Tabela porównawcza](README.md#2-jak-dokładnie-des-rozkład-i-pozostałe-modele-odtwarzają-przyjazdy)
  - **AR (model autoregresyjny).** Opóźnienie na następnym przystanku wylicza z własnej prognozy opóźnienia na poprzednim. Z danych kalibracyjnych uczy się, jaka część tego opóźnienia zwykle się utrzymuje, i dodaje losową poprawkę z błędów dopasowania.
  - **Model empiryczny.** Do bieżącego opóźnienia dodaje wylosowaną zmianę, którą wcześniej zaobserwowano między odjazdem z jednego przystanku a przyjazdem na następny. W pierwszej kolejności losuje z danych dla tej samej linii, odcinka i godziny. Gdy obserwacji jest za mało, korzysta z szerszej puli.
  - **Różnica względem DES.** AR i model empiryczny zaczynają każdy kurs od osobno wylosowanego opóźnienia. DES łączy kursy tego samego pojazdu w obieg, więc krótki postój na pętli może przenieść część opóźnienia na następny kurs. [Szczegóły modeli odniesienia](../../model/MATEMATYKA_PROJEKTU.md#baseline-ablacje-i-przenoszenie-na-nowe-linie)
  - **Pełny i uproszczony DES.** W porównaniu całej sieci oba warianty uwzględniają obiegi pojazdów i losowe zmiany czasu jazdy poszczególnych autobusów. W pełnym DES autobusy jadące tym samym odcinkiem, w tym samym kierunku i oknie rozkładowym dostają dodatkowo tę samą losową zmianę czasu jazdy. W uproszczonym DES wyzerowaliśmy tylko ten wspólny składnik. [Porównanie wariantów](../../results/WSPOLNE_ZAKLOCENIA_DES.md)
- Przy tabeli dla 151 linii: pełny DES i rozkład miały praktycznie taki sam MAE (312,3 i 312,4 s), a wariant bez wspólnych zakłóceń mniejszy (298,7 s). AR najwierniej odtwarzał skalę dużych odchyleń od planu. [Tabela całej sieci](README.md#porównanie-całej-sieci)
- Przy pytaniu o inne linie: w sprawdzianie sześciu linii DES bez ich danych miał mniejszy błąd niż rozkład na pięciu. Lokalny fit poprawił cztery, pogorszył dwie. Wynik zależy od miary i dni; więcej parametrów nie gwarantuje dokładniejszych przyjazdów. [Szczegóły](../../results/PRZENOSZENIE_DES_NA_INNE_LINIE.md)
- Przejdź do sceny incydentu. W czasie ładowania miej pod ręką mapę i ranking.

## 2:15-5:45 | Incydent i kaskady

- Zacznij od mapy. Wskaż dwa miejsca z 24 planowymi przejazdami i wynik 12,4 wobec 2,3 pośrednio opóźnionego kursu na próbę. Wyjaśnij, że część opóźnienia przechodzi na następne kursy tego samego pojazdu. [Mapa i ranking](../../figures/m6/scheduled-refit-disruption-map.png)
- W `BusReplayCityIncident` zatrzymaj zegar około 16:42. Zacznij od **Bez zakłócenia**, wybierz **Z zakłóceniem** i kliknij **Wczytaj**. Pokaż, że zegar pozostał na tej samej godzinie. W próbie w obu wariantach wczytało się 35 tych samych bloków. W tym pokazie obserwujemy położenie autobusów, a liczby dla wszystkich replikacji pochodzą z rankingu. [Uruchomienie sceny](../../results/M6_MAPA_ZAKLOCEN.md#odtworzenie)
- Przejdź do sceny hipotetycznej linii. Podczas ładowania pokaż w dokumencie przebieg trasy.

## 5:45-8:45 | Nowa linia do Areny

- W `BusReplayNowaLinia` pokaż **Całą trasę**, potem kliknij **Miasteczko AGH** i **Arena**. Zostań na takcie 15 min, do którego odnoszą się główne wyniki. [Sterowanie sceną](../../unity/UNITY_S6.md#uruchomienie)
- Pokaż [mapę punktów dojścia](../../figures/s83-inputs/wejscia-osm.png) i powiedz w jednym zdaniu, że liczymy czas od wejścia do wejścia po chodnikach i przejściach.
- W dokumencie pokaż **39,2% vs 8,3%** poprawionych zapytań przy podobnym koszcie. Powiedz, że mediana zmiany wyniosła zero. Pokaż [wykres czasu podróży według godziny wyjścia](../../figures/s83/studio-arena-czas-podrozy.png). Jeśli zostaje czas, użyj przykładu 42 min 27 s -> 41 min 24 s i wskaż krótsze dojście do Areny. [Przykład podróży](../../audits/S83_WYNIKI.md#przykład-podróży)
- Gdy scena się ładuje, przebieg i oba końce można omówić na [zrzucie całej trasy](../../figures/s84/s6-widok-trasy.jpg) oraz [zbliżeniu Miasteczka AGH](../../figures/s84/s6-miasteczko-ortofoto.jpg).

## 8:45-10:00 | Podsumowanie i pytania

W podsumowaniu wróć do dwóch wyników: incydent o tej samej dawce ma różny zasięg zależnie od miejsca w sieci, a nowa linia poprawia część podróży przy koszcie zbliżonym do wzmocnienia istniejących linii. Szczegóły rezerwy na pętli, zbijania autobusów i matematyki zachowaj do pytań.

## Dodatkowy pokaz - nowy widok miasta

- Uruchom lokalną scenę `Assets/LocalMsipProbe/MsipCity.unity`. Pokaż całe miasto, przybliż Muzeum klawiszem `F`, wybierz autobus, zmień wielkość ×1/×2/×4 oraz tempo ×1/×10/×60. To teksturowany model MSIP 2023 z istniejącym replayem DES 06.11.2026, 07:30-08:00. [Opis do spotkania](README.md#nowy-widok-miasta-w-unity).
- Przygotuj scenę i lokalne paczki `msip_city` przed pokazem; start ma przycięcie i trwa około 6 s. Scena oraz paczki są lokalne i nie są dołączone do repozytorium. [Przygotowanie i obsługa](../../unity/UNITY_MSIP_CITY.md).

## Przygotowanie stanowiska

- Do jednej instalacji projektu Unity z wszystkimi trzema scenami przygotuj lokalne katalogi `city_krakow`, `m6_city`, `m6_incident` i `s6_hypothetical` w `unity/Assets/StreamingAssets/data/`. W razie korzystania z dwóch checkoutów sprawdź wcześniej, który edytor ma otwartą którą scenę i gdzie znajdują się dane.
- Przećwicz kolejno uruchomienie scen i przybliżone ustawienie godzin. Zatrzymaj zegar w każdej scenie przed omawianiem liczników lub przełączaniem wariantu. Otwórz wcześniej mapę rankingu i zrzuty w osobnym oknie na czas przejść.
