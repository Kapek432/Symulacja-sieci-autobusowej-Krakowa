# Unity - końcowe dane po zamrożeniu

Główne sceny korzystają z **9 listopada 2026 r.**, pierwszej zwykłej doby roboczej TEST, i **seeda 60101**, pierwszej replikacji. Przykładu nie wybrano według dopasowania do GPS. Jest pojedynczym przebiegiem DES, a nie średnią prognozą z 30 powtórzeń używaną w głównej ocenie dokładności. Mapa, modele autobusów, wyszukiwarka i sterowanie pozostają wspólne.

## Sceny i zakres

- `BusReplayComparisonCity`: GPS i pełny DES, wspólny zegar, 155 linii i 10 280 planowych kursów w 573 obiegach tej doby. Liczba 160 ocenialnych linii dotyczy wszystkich 10 zwykłych dób TEST, a 155 dopasowań to jeszcze inna wielkość.
- `BusReplayDesCity`: ten sam przebieg całej sieci, bez warstwy GPS.
- `BusReplayCity`: GPS tej samej doby. Raporty zachowują własne czasy; do pokazu zachowujemy jedną próbkę na 30 s oraz granice kursów i luk. To inna reprezentacja niż odtworzone przyjazdy oceniane w raporcie.
- `BusReplayComparison179` i `BusReplayComparison179Calibrated`: dwa wejścia do aktualnego porównania 179. DES jest wycinkiem pełnosieciowego przebiegu, zachowuje poprzedników i losowania. Historyczna nazwa drugiej sceny nie oznacza już osobnego dopasowania.
- `BusReplayDes179`: sam ten wycinek DES.
- `BusReplayCityIncident`: kontrola oraz +5 min na Muzeum Narodowe -> Jubilat dla planowych odjazdów 16:30-17:00. Oba warianty mają ten sam plan, seed i parametry.
- `BusReplayNowaLinia`: końcowy wariant nowej linii co 15 lub 20 min, z parametrami grupy częstych linii. Miary odtworzono względem partycji końcowej serii, oryginalne trajektorie są identyczne z kontrolą. Niebieskie fragmenty nadal wskazują potencjalne ograniczenia trasy; symulacja ich nie rozstrzyga.
- `BusReplayLibertow`: zaproponowane połączenie Borek Fałęcki - Libertów - Czerwone Maki P+R co 50 min. Scena pokazuje pierwszą replikację z 13 listopada 2026 r. i pozwala przełączać parametry przeniesione z 235 i 233. [Przygotowanie odtwarzania i mapy](UNITY_LIBERTOW.md).
- `BusReplayReserveBus`: decyzja o 17:00 i reakcja po 2 min, kontrola oraz dwie reguły. Odjazdy i miary odtworzono z końcowej serii. **Dalsza jazda rezerwy jest ilustracją według planu kursu wzorcowego.** Końcowe badanie ocenia dodatkowy odjazd z pętli, nie pełną trasę rezerwy; scena zawiera takie wyjaśnienie.

Podstawowe sceny `BusReplay`, `BusReplayTerrain` i `BusReplayMixedFleetDemo` pozostają pomocniczymi demonstracjami, a nie źródłem końcowej walidacji. Teksturowany widok MSIP pozostaje osobną warstwą prezentacyjną; jego historyczny zrzut nie potwierdza jakości końcowego DES.

## Odtworzenie pakietów

Wymagane są lokalne zamrożone artefakty `data/processed/final-v1`, geometria audytu ulicznego dla Areny oraz istniejące pakiety mapy. Dane nie trafiają do Git. Z głównego katalogu repozytorium:

```bash
uv run python tools/unity/export_final_demo.py --publish
uv run python tools/unity/export_final_arena.py --publish
uv run python tools/unity/export_final_reserve.py --publish
uv run python tools/unity/finalize_demo_packages.py
```

Eksportery wymagają nowych katalogów roboczych `unity-demo-v1`, `unity-arena-v1` i `unity-reserve-v1`; chronią istniejące wyniki przed nadpisaniem. Do oglądania gotowych pakietów nie uruchamiaj ich ponownie. Plan wszystkich zdarzeń tej samej doby zapisano jako `schedule-stops.parquet`, bez zmiany godzin rozkładowych. Metadane i manifesty są przy plikach danych, a publiczna kopia identyfikacji jest w [unity-exports.json](../benchmarks/final-v1/unity-exports.json). Zapisany `producer.py` identyfikuje źródło konkretnego eksportu; końcowy publikator tworzy odrębną, kompletną kopię i dopisuje identyfikatory par właściwe dla danego eksperymentu. Nie modyfikuje katalogów źródłowych ani próbek JSONL. Przerwane kopiowanie można ponowić tym samym poleceniem, a ostatnia kompletna paczka pozostaje dostępna.

Pakiety w `unity/Assets/StreamingAssets/data/final_v1`, `final_v1_arena` i `final_v1_reserve` mają zgodne współrzędne i dobę obsługi. Sceny mają zapisane ich ścieżki. Otwórz scenę w Unity i kliknij Play. [Zasady sterowania](UNITY_PRESENTATION.md#sterowanie) pozostają aktualne.

## Weryfikacja

Odtworzony DES miasta zgadza się z zapisanymi zdarzeniami końcowego TEST do 1e-6 s. Eksporter kontroluje wszystkie kursy, skończone czasy, kolejność przyjazdu i odjazdu oraz brak przedwczesnych początków. Geometria pochodzi z właściwych wersji GTFS kursów; jednakowe identyfikatory kształtów z różnych archiwów pozostają rozdzielone. Graf zachowuje techniczne proste odcinki dla brakujących lub odległych kształtów GTFS; ogranicza to wierność geometryczną. Eksporter trajektorii ukrywa przedział, jeśli nie ma odcinka w grafie.

Testy EditMode: **255 zaliczonych**. Kontrola Play obejmuje osobno przesuwanie klatek i zegara, wczytanie warstw, przełączenie wariantów i błędy konsoli. Wynik tej kontroli oraz zakres obrazów kamery są w [runtime-check.json](../benchmarks/final-v1/unity-runtime-check.json). Kontrola w sesji bez okna nie zastępuje próby klikania paneli ani pomiaru FPS z aktywnym oknem. Obrazy kamery nie obejmują nakładek UI; wcześniejsze próby interakcji opisuje dokument prezentacji.
