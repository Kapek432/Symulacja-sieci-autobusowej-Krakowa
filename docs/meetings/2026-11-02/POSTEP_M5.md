# Materiał na kolejne spotkanie - przygotowanie 02.11.2026

Punktem odniesienia jest [konspekt poprzedniego spotkania](../2026-10-30/KONSPEKT.md), który przedstawiał model, dopasowanie kandydata 179 oraz pokaz Unity GPS/DES. Ten materiał pokazuje przejście od demonstracji pojedynczego przebiegu do kontrolowanych eksperymentów propagacji i interakcji. Nie przypisujemy nowych wyników historycznemu kandydatowi 179: #33-#35 używają wcześniejszego zamrożonego rejestru M4, z jawnym kontekstem chronologicznym.

## 1. Jak zapas zmienia propagację? Około 2 minuty

![Zasięg propagacji w city przy różnych zapasach](../../figures/m5/reserve-city-c4.png)

**Do powiedzenia:** „Sprawdziliśmy wiele źródeł i amplitud w modelu miasta. Największa zmiana zasięgu jest między mnożnikami rezerwy 0,25 i 0,5, ale granica wygaszenia zależy od źródła i siły zaburzenia. Nie ma jednego wspólnego progu bezpieczeństwa.”

**Co zrobiono:** city i 27 linii lokalnie dopasowanych, trzy źródła, osiem rezerw, pięć amplitud i N=30 na każdy z trzech dni. 21600 realizacji, sparowane kontrole i niepewność. Warianty mają rzeczywiście przesunięte rozkłady.

**Ograniczenie do wyjaśnienia:** zwiększenie rezerw kosztuje godziny pojazdów i przesuwa ofertę. Kontrola m=1 normalizuje zbyt krótkie przerwy; nie jest oryginalnym GTFS. Wynik nie jest rekomendacją pomnożenia zapasów ZTP. [Wyniki #33](../../results/M5_33_PELNY_C4.md).

## 2. Ile kolejnych kursów dotknie jeden incydent? Około 2 minuty

![Rozkład wielkości kaskad i opisowa referencja ogona](../../figures/m5/cascade-ccdf.png)

**Do powiedzenia:** „Po zaburzeniu jednego kursu o pięć minut średni rozmiar kaskady w panelu city wynosi około 8 kursów przy ćwierci rezerwy, 1,38 przy kontroli i 1,16 przy podwojeniu. Wniosek dotyczy tego modelu i populacji źródeł, a nie wszystkich możliwych incydentów w mieście.”

**Co zrobiono:** po 100 różnych kursów na panel/dzień, trzy dni, 30 replikacji, 54000 sparowanych szoków i 108000 logicznych realizacji. Losowanie źródeł przed odczytem efektów; przedziały uwzględniają powtarzane źródła i wspólne losowe tło.

**Ograniczenie do wyjaśnienia:** przy małej rezerwie około 80% ogona city kończy się na granicy dostępnego łańcucha z nadal dodatnim efektem. Nie jest to potwierdzone wygaszenie. Kształt wykresu log-log nie dowodzi prawa potęgowego. [Wyniki #34](../../results/M5_34_KASKADY.md).

## 3. Co zmienia interakcja między autobusami? Około 3 minuty

Wykresy i liczby pełnego #35 są w [osobnym raporcie](../../results/M5_35_ZBIJANIE.md). Osobno pokazujemy regularność odstępów i udział przebiegów przekraczających domenę modelu; nie usuwamy nieudanych realizacji z analizy.

![Regularność odstępów i zakres ważności interakcji](../../figures/m5/bunching-gamma.png)

**Do powiedzenia:** „Na 179 gamma=0.01 zwiększa częstość bliskich par z około 0,028% do 0,225%. Silniejsze interakcje powodują wyjście poza domenę modelu. Umiemy pokazać wrażliwość mechanizmu i jego ograniczenia; nie ogłaszamy progu rzeczywistego zbijania autobusów.”

**Mechanizm do wyjaśnienia:** dodatnia gamma wzmacnia błąd odstępu. Autobus bardziej opóźniony od poprzednika otrzymuje dodatni przyrost opóźnienia na następnym odcinku; autobus z mniejszym opóźnieniem może odrabiać czas, z zachowaniem minimum jazdy. Nie jest to pełny model wymiany pasażerów lub kongestii.

![Porównanie trajektorii 179 na wspólnym zegarze](../../figures/m5/bunching-marey.png)

![Schematyczny animowany pokaz Mareya](../../figures/m5/bunching-marey.gif)

Pokaz ma planowe trajektorie w szarości i symulację w kolorze. Poranny przykład ilustruje mechanikę; nie wybieraliśmy godziny o największej różnicy, a efekt całego dnia przedstawiają statystyki z replikacji. Wspólna godzina, ta sama replikacja i kursy. Oś pionowa to pozycja przystanku na jednym wariancie trasy 179, nie mapa miasta. Panel „Outside model domain” oznacza odrzucenie całej doby tej realizacji, nawet jeśli pierwszy fragment rano wyglądałby spokojnie. Nie przelosowujemy przykładu, aby ukryć ograniczenie.

## Co jest nowym postępem

- Kontrolowane porównania zamiast pojedynczego pokazu trajektorii: wspólne losowania, własne baseline, N=30 i jawne przedziały.
- Zbadane dwa różne mechanizmy: przenoszenie opóźnień przez obiegi oraz interakcje między pojazdami na przystankach.
- Odtwarzalne protokoły, zamrożone źródła i kontrola chronologii. Wykryte ograniczenia są wynikiem, nie schowanym błędem.
- Gotowe wykresy do omówienia i krótka animacja. Ten pokaz pochodzi z Pythona; nie rozszerza jeszcze replayu Unity na cały korytarz.

## Propozycja rozmowy z prowadzącym

Po przedstawieniu wyników przejść do pomysłu nowej linii: [#75](https://github.com/Kapek432/Symulacja-sieci-autobusowej-Krakowa/issues/75). Ustalić cel relacji i porównanie „nowa linia kontra wzmocnienie obecnej oferty” za podobny budżet pojazdogodzin. Bez modelu popytu możemy ocenić podaż i niezawodność, nie liczbę pasażerów lub korzyść z przesiadek. #75 nie jest wykonane przez ten materiał.

## Pochodzenie materiałów

Wykres rezerwy pochodzi z data/processed/scenarios/m5-full-fixed-c4-v2/reports/city_active_per_day-curves.png; kaskady z m5-cascades-full-v1/reports/cascade-ccdf.png. Wykresy i animacja #35 pochodzą z m5-bunching-full-v2/reports. W repo przechowujemy mały wybrany zestaw w docs/figures/m5, a surowe wyniki i pełne raporty w ignorowanym data/. SHA i polecenia odtworzenia zapisano w odpowiednich raportach wynikowych. To częściowy materiał #36, nie zamknięcie pełnego M6 lub wszystkich finalnych figur raportu.
