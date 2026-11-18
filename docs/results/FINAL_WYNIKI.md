# Końcowa seria wyników po zamrożeniu danych

Dane zamknięto na dobie obsługi **14 listopada 2026 r.** CALIB obejmuje 19 zwykłych dób 5-24 października (bez 23.10), SELECT dziewięć zwykłych dób 26-30.10 i 3-6.11. TEST obejmuje 7, 8, 9, 13 i 14.11: dwa zwykłe dni robocze i trzy weekendowe. Doby 10-12.11 oceniamy oddzielnie jako nietypowe. [Manifest, wykluczenia i polecenia obliczeń](../data/FINAL_ZAMROZENIE.md).

Pełny DES wybrano na SELECT i utrwalono przed TEST. Zaakceptowano 155 modeli indywidualnych. Sześć modeli ma wspólną ocenę dla 160 linii na zwykłym TEST; to inna liczba niż liczba fitów. Podstawowa prognoza to średnia z 30 replikacji (seedy 60101-60130), a wynik sieci waży doby jednakowo. Szczegółowe rankingi linii ważą przyjazdy. Nie zmieniano parametrów na podstawie TEST.

## Zachowane wyniki i publikacja

Polecenia wykonujemy z głównego katalogu repozytorium. Wymagają lokalnych, niecommitowanych artefaktów `data/processed/final-v1`. Publikatory sprawdzają źródła przed aktualizacją raportów; nie uruchamiają ponownej kalibracji.

- [FINAL_TEST_MODELI](FINAL_TEST_MODELI.md) - Główne sześć modeli, RMSE i MAE średnich prognoz. Publikacja: `uv run python tools/reports/publish_final_test.py`.
- [FINAL_POROWNANIE_SZCZEGOLOWE](FINAL_POROWNANIE_SZCZEGOLOWE.md) - 160 linii, godziny, kierunki, części kursu i maski jakości. Publikacja: `uv run python tools/reports/publish_final_detailed.py`.
- [FINAL_AUDYT_CHRONOLOGII](FINAL_AUDYT_CHRONOLOGII.md) - 40 dób i 18 źródłowych przykładów; przecięcie CALIB. Publikacja: `uv run python tools/reports/publish_final_chronology_audit.py`.
- [FINAL_PROPAGACJA_TEST](FINAL_PROPAGACJA_TEST.md) - Pary GPS, chronologia, liczebności i kontrola bez 704. Publikacja: `uv run python tools/reports/publish_final_propagation.py`.
- [FINAL_ROZKLADY_OPOZNIEN](FINAL_ROZKLADY_OPOZNIEN.md) - Rozkład realizacji oddzielony od średniej prognozy. Publikacja: `uv run python tools/reports/publish_final_distributions.py`.
- [FINAL_TRANSFER_LINII](FINAL_TRANSFER_LINII.md) - Sześć wyłączonych linii i wspólne warunki brzegowe. Publikacja: `uv run python tools/reports/publish_final_spatial.py`.
- [FINAL_WSPOLNE_ODCINKI](FINAL_WSPOLNE_ODCINKI.md) - 390 par, korelacje i kontrola poziomów odcinka. Publikacja: `uv run python tools/reports/publish_final_shared.py`.
- [FINAL_STABILNOSC_MC](FINAL_STABILNOSC_MC.md) - 3090 przebiegów na trzech dobach CALIB. Publikacja: `uv run python tools/reports/publish_final_mc.py`.
- [FINAL_PRZERWY_301](FINAL_PRZERWY_301.md) - Zapas 0/2/5/8 min, przyjazdy i koszt. Publikacja: `uv run python tools/reports/publish_final_buffer_301.py`.
- [FINAL_ZAKLOCENIA](FINAL_ZAKLOCENIA.md) - Sześć lokalizacji, trzy dawki, 2700 interwencji. Publikacja: `uv run python tools/reports/publish_final_disruptions.py`.
- [FINAL_AUTOBUS_REZERWOWY](FINAL_AUTOBUS_REZERWOWY.md) - Dwie reguły, reakcja 2/5/10 min, jeden terminal. Publikacja: `uv run python tools/reports/publish_final_reserve_bus.py`.
- [FINAL_LINIA_ARENA](FINAL_LINIA_ARENA.md) - 1950 przebiegów, oferta bezpośrednia i koszt. Publikacja: `uv run python tools/reports/publish_final_arena.py`.

- [Diagnostyka dopasowania](FINAL_DIAGNOSTYKA_DOPASOWANIA.md) i [rankingi podatności](FINAL_RANKINGI_PODATNOSCI.md) zawierają własne polecenia odtworzenia. Wskaźniki rankingu zachowują wcześniejsze wzory, ale liczby na końcowych dobach przeliczono retrospektywnie.

## Tożsamość źródeł

Migawka wybranego modelu ma SHA-256 `f5baa77e7f160d2d9a6b39a1ca4699e8f62867cf410b8093eaba7110df0a7189`. [Manifest głównego TEST](../benchmarks/final-v1/test-complete.json) zawiera sumy kontrolne modelu, przebiegów, ośmiu partycji dobowych i publikacji. Szczegółowe analizy zachowują własne manifesty `*-sources.json` obok tabel. [Indeks plików publikacji](../benchmarks/final-v1/publication-index.json) pozwala sprawdzić wersję tabel, figur i raportów; nie zastępuje manifestu danych wejściowych. Dane surowe i przetworzone pozostają lokalne, poza Git.

## Historyczne analizy i zakres końcowej serii

Zachowujemy oddzielne studium planowych podróży Klub Studio - wejście nr 1 Areny z 6, 8 i 14 października: obejmuje autobus, tramwaj, dojścia i przesiadki. Nie jest wynikiem końcowego DES. Końcowa seria Areny mierzy ofertę bezpośrednią i jej regularność w innych dobach, bez czasu od drzwi do drzwi.

Historycznych skanów mnożników zapasu, losowych kaskad, dodatniego sprzężenia gamma, odstępów 179 i korelacji wynikających tylko ze zmiany linii w obiegu nie traktujemy jako końcowych wyników ilościowych. Pozostają w archiwalnych raportach, bez przenoszenia ich liczb do aktualnych wniosków. Wcześniejszy protokół pięciu nowych dni roboczych dla 195/301/610 nie został zrealizowany po zamknięciu zbioru; nie nazywamy obecnego TEST jego potwierdzeniem.

## Ograniczenia i pozostałe prace

Audyt ujawnił niespójne granice epizodów GPS również w CALIB. Maski jakości mają mały wpływ na błędy tych samych ustalonych prognoz, lecz nie dowodzą stabilności parametrów po nowej rekonstrukcji. Ewentualna poprawa rekonstrukcji wymaga osobnej wersji danych, dopasowania i oceny. Pięć zwykłych dni TEST nie potwierdza stabilności sezonowej. Dodatkowe analizy tych samych dób są diagnostyką, nie nową niezależną walidacją.

Sprawozdanie i materiał na spotkanie korzystają z tej serii. Przegląd literatury, rzeczywisty incydent, walidacja odstępów i pełna jazda rezerwy pozostają jawnie nieukończone. [Końcowe pakiety i kontrola scen Unity](../unity/UNITY_FINAL.md) są ukończone w zakresie opisanym w instrukcji: bez ręcznej próby paneli i bez benchmarku FPS. Pełny audyt liczników/postojów oraz pojedyncze polecenie odtworzenia archiwum pozostają odrębnymi punktami szerszego planu.

## Audyt replayu i odtwarzalność

[Liczniki, flagi postoju i sparowane czasy odcinków](FINAL_AUDYT_LICZNIKOW.md) odtwarza `uv run python tools/reports/publish_final_replay_audit.py`. [Wspólna instrukcja verify/report](../data/ODTWARZANIE_FINAL.md) opisuje 15 publikatorów i lokalne archiwum analiz. Kontrola 81 tabel i figur potwierdziła identyczne SHA-256.
