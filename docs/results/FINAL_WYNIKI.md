# Końcowa seria wyników po zamrożeniu danych

Ocena końcowa obejmuje dane do doby obsługi **19 listopada 2026 r.** CALIB to 19 zwykłych dób 5-24 października (bez 23.10), a SELECT to dziewięć zwykłych dób 26-30.10 i 3-6.11. Zwykły TEST obejmuje 7-9 i 13-19 listopada: sześć dni roboczych i cztery weekendowe. Doby 10-12 listopada oceniamy osobno jako nietypowe. [Manifest, kwalifikacja i polecenia obliczeń](../data/FINAL_ZAMROZENIE.md).

Pełny DES wybrano na SELECT i utrwalono przed TEST. Zaakceptowano 155 modeli indywidualnych. Liczebności linii ze wspólną oceną sześciu modeli wynikają z pokrycia GPS w TEST. Podstawowa prognoza to średnia z 30 replikacji (seedy 60101-60130), a wynik sieci waży doby jednakowo. Szczegółowe rankingi linii ważą przyjazdy. Nie zmieniano parametrów na podstawie TEST.

## Zachowane wyniki i publikacja

Analizy zależne od TEST odtwarza wspólne polecenie `uv run python tools/reproduce_final.py --phase report --output data/processed/final-v1-extended-report-nowy`. Odczytuje wyniki z rozszerzonego TEST i migawki bazowej. [Instrukcja i weryfikacja](../../README.md#odtworzenie-końcowych-wyników).

- [Krótkie odstępy i dodatkowe porównanie sprzężenia](FINAL_KROTKIE_ODSTEPY.md) - diagnostyka po TEST, selekcja pełnych grup GPS i otwarta kontrola wznawiania.
- [FINAL_TEST_MODELI](FINAL_TEST_MODELI.md) - Główne sześć modeli, RMSE i MAE średnich prognoz.
- [FINAL_POROWNANIE_SZCZEGOLOWE](FINAL_POROWNANIE_SZCZEGOLOWE.md) - Linie, godziny, kierunki, części kursu i maski jakości.
- [FINAL_AUDYT_CHRONOLOGII](FINAL_AUDYT_CHRONOLOGII.md) - 45 dób i 18 źródłowych przykładów; przecięcie CALIB.
- [FINAL_PROPAGACJA_TEST](FINAL_PROPAGACJA_TEST.md) - Pary GPS, chronologia, liczebności i kontrola bez 704.
- [FINAL_ROZKLADY_OPOZNIEN](FINAL_ROZKLADY_OPOZNIEN.md) - Rozkład realizacji oddzielony od średniej prognozy.
- [FINAL_TRANSFER_LINII](FINAL_TRANSFER_LINII.md) - Sześć wyłączonych linii i wspólne warunki brzegowe.
- [FINAL_WSPOLNE_ODCINKI](FINAL_WSPOLNE_ODCINKI.md) - 390 par, korelacje i kontrola poziomów odcinka.
- [FINAL_STABILNOSC_MC](FINAL_STABILNOSC_MC.md) - 3090 przebiegów na trzech dobach CALIB. Publikacja: `uv run python tools/reports/publish_final_mc.py`.
- [FINAL_PRZERWY_301](FINAL_PRZERWY_301.md) - Zapas 0/2/5/8 min, przyjazdy i koszt.
- [FINAL_ZAKLOCENIA](FINAL_ZAKLOCENIA.md) - Sześć lokalizacji, trzy dawki, 5400 interwencji.
- [FINAL_AUTOBUS_REZERWOWY](FINAL_AUTOBUS_REZERWOWY.md) - Dwie reguły, reakcja 2/5/10 min, jeden terminal.
- [FINAL_LINIA_ARENA](FINAL_LINIA_ARENA.md) - 3900 przebiegów, oferta bezpośrednia i koszt.

- [Diagnostyka dopasowania](FINAL_DIAGNOSTYKA_DOPASOWANIA.md) i [rankingi podatności](FINAL_RANKINGI_PODATNOSCI.md) zawierają własne polecenia odtworzenia. Wskaźniki rankingu zachowują wcześniejsze wzory, ale liczby na końcowych dobach przeliczono retrospektywnie.

## Tożsamość źródeł

Migawka wybranego modelu ma SHA-256 `f5baa77e7f160d2d9a6b39a1ca4699e8f62867cf410b8093eaba7110df0a7189`. [Manifest głównego TEST](../benchmarks/final-v1/test-complete.json) zawiera sumy kontrolne modelu, przebiegów, 13 partycji dobowych i publikacji. Szczegółowe analizy zachowują własne manifesty `*-sources.json` obok tabel. [Indeks plików publikacji](../benchmarks/final-v1/publication-index.json) pozwala sprawdzić wersję tabel, figur i raportów; nie zastępuje manifestu danych wejściowych. Dane surowe i przetworzone pozostają lokalne, poza Git.

## Historyczne analizy i zakres końcowej serii

Zachowujemy oddzielne studium planowych podróży Klub Studio - wejście nr 1 Areny z 6, 8 i 14 października: obejmuje autobus, tramwaj, dojścia i przesiadki. Nie jest wynikiem końcowego DES. Końcowa seria Areny mierzy ofertę bezpośrednią i jej regularność w innych dobach, bez czasu od drzwi do drzwi.

Historycznych skanów mnożników zapasu, losowych kaskad, dodatniego sprzężenia gamma, odstępów 179 i korelacji wynikających tylko ze zmiany linii w obiegu nie traktujemy jako końcowych wyników ilościowych. Pozostają w archiwalnych raportach, bez przenoszenia ich liczb do aktualnych wniosków. Wcześniejszy protokół pięciu nowych dni roboczych dla 195/301/610 nie został zrealizowany po zamknięciu zbioru; nie nazywamy obecnego TEST jego potwierdzeniem.

## Ograniczenia i pozostałe prace

Audyt ujawnił niespójne granice epizodów GPS również w CALIB. Maski jakości mają mały wpływ na błędy tych samych ustalonych prognoz, lecz nie dowodzą stabilności parametrów po nowej rekonstrukcji. Ewentualna poprawa rekonstrukcji wymaga osobnej wersji danych, dopasowania i oceny. Sprawdziliśmy 10 zwykłych dób TEST. Stabilność między sezonami wymagałaby danych z dłuższego okresu. Dodatkowe analizy tych samych dób są diagnostyką, nie nową niezależną walidacją.

Sprawozdanie i materiał na spotkanie korzystają z tej serii. Dalszej oceny wymagają rzeczywisty incydent, prognozowanie odstępów i pełna jazda rezerwy. [Sceny Unity](../unity/UNITY_FINAL.md) pokazują wybrane, ustalone przebiegi.

## Audyt replayu i odtwarzalność

[Audyt liczników, flag postoju i czasów w Unity](FINAL_AUDYT_LICZNIKOW.md) dotyczy konkretnej realizacji z 9 listopada. [Instrukcja odtwarzania](../../README.md#odtworzenie-końcowych-wyników) obejmuje zarówno wyniki TEST, jak i analizy o ustalonym zakresie.
