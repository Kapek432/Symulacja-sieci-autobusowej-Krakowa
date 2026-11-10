# Konspekt prezentującego - drugie spotkanie

Otwórz obok Unity [materiał dla prowadzącego](README.md), wykresy oraz zrzut trasy. Pokaz obejmuje trzy sceny. Skalę całej sieci i audyt liczników omawiamy w tym samym przebiegu sceny porównawczej.

## 0:00-2:15 | Cała sieć i GPS/DES

- **Przed spotkaniem** uruchom `BusReplayComparisonCity` w Play, poczekaj na teren i obie warstwy, ustaw widok całego miasta i zatrzymaj zegar w okolicach 11:58. W tej scenie pełne wczytanie obu flot trwało około 40 s w jednym pomiarze. [Instrukcja uruchomienia](../../unity/UNITY_CITY.md#des-i-porównanie-gps-z-des-dla-całego-miasta)
- Pokaż koła GPS i romby DES w tym samym kadrze. Wyłącz i włącz jedną warstwę, żeby uwidocznić różnicę. Wspomnij o 158 liniach i 10 292 kursach.
- Podaj wartości z audytu o 11:58:04, nawet jeżeli suwak zatrzymał się na sąsiedniej sekundzie. Liczby 250 i 252 pochodzą z raportu, a scena pokazuje łączny licznik. Wyjaśnij flagę postoju w jednym zdaniu. [Wykres zastępczy](../../figures/m6/replay-counts.png)
- Po przejeździe GPS i DES pokaż tabelę dni roboczych. Wskaż, że na linii 179 najmniejszy błąd miał DES, a na pozostałych pięciu liniach model autoregresyjny. [Tabela w rozdziale „Rezultaty symulacji”](../../raport/chapters/06-rezultaty.tex)
- Przejdź do sceny incydentu. W czasie ładowania miej pod ręką mapę i ranking.

## 2:15-5:45 | Incydent i kaskady

- Zacznij od mapy. Wskaż dwa miejsca z 24 kursami bezpośrednio dotkniętymi i wynik 10,3 wobec 4,3 dodatkowo opóźnionych kursów na próbę. Wyjaśnij, że część opóźnienia przechodzi na następne kursy tego samego pojazdu. [Mapa i ranking](../../figures/m6/disruption-map.png)
- W `BusReplayCityIncident` zatrzymaj zegar około 16:42. Zacznij od **Bez zakłócenia**, wybierz **Z zakłóceniem** i kliknij **Wczytaj**. Pokaż, że zegar pozostał na tej samej godzinie. W próbie w obu wariantach wczytało się 35 tych samych bloków. W tym pokazie obserwujemy położenie autobusów, a liczby dla wszystkich replikacji pochodzą z rankingu. [Uruchomienie sceny](../../results/M6_MAPA_ZAKLOCEN.md#odtworzenie)
- Przejdź do sceny hipotetycznej linii. Podczas ładowania pokaż w dokumencie przebieg trasy.

## 5:45-8:45 | Nowa linia do Areny

- W `BusReplayNowaLinia` pokaż **Całą trasę**, potem kliknij **Miasteczko AGH** i **Arena**. Zostań na takcie 15 min, do którego odnoszą się główne wyniki. [Sterowanie sceną](../../unity/UNITY_S6.md#uruchomienie)
- Pokaż [mapę punktów dojścia](../../figures/s83-inputs/wejscia-osm.png) i powiedz w jednym zdaniu, że liczymy czas od wejścia do wejścia po chodnikach i przejściach.
- W dokumencie pokaż **39,2% vs 8,3%** poprawionych zapytań przy podobnym koszcie. Powiedz, że mediana zmiany wyniosła zero. Pokaż [wykres czasu podróży według godziny wyjścia](../../figures/s83/studio-arena-czas-podrozy.png). Jeśli zostaje czas, użyj przykładu 42 min 27 s -> 41 min 24 s i wskaż krótsze dojście do Areny. [Przykład podróży](../../audits/S83_WYNIKI.md#przykład-podróży)
- Gdy scena się ładuje, przebieg i oba końce można omówić na [zrzucie całej trasy](../../figures/s84/s6-widok-trasy.jpg) oraz [zbliżeniu Miasteczka AGH](../../figures/s84/s6-miasteczko-ortofoto.jpg).

## 8:45-10:00 | Podsumowanie i pytania

W podsumowaniu wróć do dwóch wyników: incydent o tej samej dawce ma różny zasięg zależnie od miejsca w sieci, a nowa linia poprawia część podróży przy koszcie zbliżonym do wzmocnienia istniejących linii. Szczegóły rezerwy na pętli, zbijania autobusów i matematyki zachowaj do pytań.

## Przygotowanie stanowiska

- Do jednej instalacji projektu Unity z wszystkimi trzema scenami przygotuj lokalne katalogi `city_krakow`, `m6_city`, `m6_incident` i `s6_hypothetical` w `unity/Assets/StreamingAssets/data/`. W razie korzystania z dwóch checkoutów sprawdź wcześniej, który edytor ma otwartą którą scenę i gdzie znajdują się dane.
- Przećwicz kolejno uruchomienie scen i przybliżone ustawienie godzin. Zatrzymaj zegar w każdej scenie przed omawianiem liczników lub przełączaniem wariantu. Otwórz wcześniej mapę rankingu i zrzuty w osobnym oknie na czas przejść.
