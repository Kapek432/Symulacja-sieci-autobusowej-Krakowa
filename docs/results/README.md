# Wyniki badań

Główne wyniki po zamrożeniu danych są w [indeksie końcowej serii](FINAL_WYNIKI.md). Starsze raporty poniżej opisują własne okresy i wersje modelu; nie zastępują końcowej oceny.

- [Krótkie odstępy GPS i porównanie sprzężenia](FINAL_KROTKIE_ODSTEPY.md) - dodatkowa diagnostyka po TEST, pokrycie próby i ograniczenia odtwarzania.
- [Końcowy audyt liczników i postojów](FINAL_AUDYT_LICZNIKOW.md) - rzeczywiste próbkowanie Unity, dostępność raportów i czasy na tych samych odcinkach.
- [Szczegółowa końcowa ocena sześciu modeli](FINAL_POROWNANIE_SZCZEGOLOWE.md) - Linie, przekroje błędów i wspólne maski jakości GPS.
- [Audyt chronologii GPS i danych kalibracyjnych](FINAL_AUDYT_CHRONOLOGII.md) - 45 dób, przedziały niepewności, źródłowy przykład oraz wpływ na wsparcie CALIB.
- [Przenoszenie opóźnienia GPS na końcowym TEST](FINAL_PROPAGACJA_TEST.md) - przerwy między kursami, odsetki i liczebności, zgodność pojazdu oraz kontrola bez 704.
- [Końcowe korelacje wspólnych odcinków](FINAL_WSPOLNE_ODCINKI.md) - 390 par linii wybranych na CALIB, pełny DES/no_u, kontrola różnic między odcinkami i zmiennego pokrycia GPS.
- [Końcowe rozkłady opóźnień całej sieci](FINAL_ROZKLADY_OPOZNIEN.md) - 10 zwykłych dób TEST i trzy nietypowe osobno, sześć modeli, mediana, P90/P99, spóźnienia i przyjazdy przed czasem; rozkład realizacji oddzielony od średniej prognozy.
- [Kontrola nowej reguły startu i ponowne dopasowanie](PRZELICZENIE_STARTOW_DES.md#kod-i-ochrona-przed-mieszaniem-wersji) - izolowany efekt czekania, tabela, wykres i stan nowej kalibracji.
- [Początki kursów 301 i interwencje w oryginalnych obiegach](STARTY_301.md) - wspólna próba GPS/DES, czekanie do planowej godziny i faktyczne czasy przyjazdu.
- [Pilotaż zapasu i skrócenia jazdy na 301](PILOT_301.md) - sparowane porównanie efektów, kosztów i ograniczeń modelu.
- [Ranking spóźnień w GPS](RANKING_OPOZNIEN_GPS.md) - pierwsza dziesiątka, zmienność dobowa i odcinki do sprawdzenia na liniach 301, 204 i 307.
- [M3: kalibracja](WYNIKI_KALIBRACJI_PILOTAZOWEJ.md).
- [Ponowne dopasowanie 179, dane do 27.10.2026](REKALIBRACJA_179_20261027.md) - wariant chronologiczny, odrębna migawka i jawne ograniczenia walidacji.
- [M4: walidacja i rozszerzanie modelu](WYNIKI_WALIDACJI_KORYTARZA.md).
- [M5: scenariusze](WYNIKI_SCENARIUSZY.md).
- [M6: pełna sieć, walidacja i replay](WYNIKI_CALEJ_SIECI.md) - wyniki, ograniczenia oraz odtworzenie.
- [Porównanie modeli przyjazdów w całej sieci](POROWNANIE_MODELI_CALEJ_SIECI.md) - rozkład, AR, model empiryczny i trzy konfiguracje DES na wspólnych obserwacjach GPS.
- [M6: audyt liczników GPS i DES](AUDYT_LICZNIKOW_REPLAY.md) - źródła rozbieżności w Unity oraz porównanie czasów na wspólnych kursach.
- [M6: mapa podatności sieci na zakłócenia](MAPA_ZAKLOCEN_SIECI.md) - lokalne incydenty i skutki przenoszone przez obiegi.

Każdy dokument określa zakres eksperymentu i ograniczenia wyników. Instrukcje wykonania znajdują się w [model/](../model/README.md), a raporty pomiarów Unity w [dokumentacji Unity](../unity/UNITY_DEMO_PERFORMANCE.md).

Powrót do [indeksu dokumentacji](../README.md).
