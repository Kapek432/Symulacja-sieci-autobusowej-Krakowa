# Przenoszenie opóźnień między kursami w danych GPS

Sprawdziliśmy, jak często autobus wyjeżdża w kolejny kurs co najmniej 2 minuty po czasie. Zestawiliśmy planowaną przerwę z opóźnieniem na ostatnim przystanku poprzedniego kursu. Analiza obejmuje 19 dób CALIB i pary kolejnych kursów według obiegów GTFS, dla których GPS potwierdził ten sam pojazd na końcu pierwszego i na początku drugiego kursu. Odsetki liczymy ze wszystkich par w danym przedziale.

![Odsetki spóźnionych odjazdów według planowanej przerwy i opóźnienia poprzedniego kursu](../figures/final-v1/gps-propagation-calib.png)

- Przy opóźnieniu poprzednika o co najmniej 10 min spóźniało się 96,3% kolejnych odjazdów po przerwie 5-<10 min (1355 par), 44,7% po przerwie 10-<15 min (3634 par) i 12,1% po przerwie co najmniej 15 min (12 260 par).
- Wyłączenie 704 z obu stron pary zmniejsza próbę z 91 356 do 88 447 par. Największa zmiana odsetka występuje przy przerwie krótszej niż 5 min i opóźnieniu poprzednika poniżej 5 min: z 50,2% (5202 pary) do 28,3% (3114 par).
- Przy przerwie krótszej niż 5 min i opóźnieniu poprzednika co najmniej 10 min odsetek wyniósł 100% w obu zakresach. Po wyłączeniu 704 zostało w tym przedziale tylko 12 par zamiast 303, więc wynik tej komórki ma małą próbę.

W zebranych danych dłuższe planowane przerwy wiążą się z rzadszymi spóźnionymi odjazdami, szczególnie po dużym opóźnieniu poprzednika. Przerwy nie były przydzielane losowo, więc różnice mogą również zależeć od doboru linii, terminali i godzin. To wynik obserwacyjny dla dni CALIB.

Wykres odtwarza polecenie `uv run python tools/calibration/plot_final_gps_propagation.py` z niezmiennej tabeli `gps-propagation-daily.parquet` opisanej w [dokumentacji zamrożenia](../data/FINAL_ZAMROZENIE.md).
