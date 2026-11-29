# Unity - proponowana linia przez Libertów

Scena `BusReplayLibertow` odtwarza trasę Borek Fałęcki - Libertów - Czerwone Maki P+R w obu kierunkach. Dwa autobusy wykonują łącznie 36 kursów w piątek 13 listopada 2026 r. Odjazdy zaplanowano co 50 min w godzinach obsługi wariantu. Przyciski **Parametry z linii 235** i **Parametry z linii 233** przełączają pierwszą replikację (ziarno 60101) dla tego samego rozkładu i obu zestawów parametrów. [Wyniki porównania ofert](../results/LIBERTOW_ROZEZNANIE.md#pilotaż-z-opóźnieniami-des).

## Uruchomienie

1. Jeśli masz już lokalne pliki `unity/Assets/StreamingAssets/data/libertow`, przejdź do kroku 2. Eksport korzysta z zamrożonego modelu i GTFS w `data/processed/final-v1-extended-test` oraz pierwszej zapisanej replikacji z `data/processed/scenarios/libertow-des-mpk-v1`. [Odtworzenie wyników DES](../results/LIBERTOW_ROZEZNANIE.md#dane-i-odtworzenie-kontroli).

   ```bash
   uv run python -m tools.unity.export_libertow_demo --publish
   ```

   Eksport zapisuje oba przebiegi i graf trasy w `data/processed/scenarios/libertow-des-mpk-v1/unity`. Opcja `--publish` kopiuje pakiet do projektu Unity. Katalogi wynikowe muszą być nowe. Jeśli masz gotowy pakiet poza projektem, skopiuj go do `unity/Assets/StreamingAssets/data/libertow`.

2. Przygotuj podkład dla całej trasy, także poza granicami Krakowa. Jeśli masz już `unity/Assets/StreamingAssets/data/terrain_libertow/terrain.json`, przejdź do kroku 3. Polecenia pobierają NMT i ortofotomapę GUGiK oraz tworzą lokalną paczkę terenu. [Zasady eksportu terenu](UNITY_TERRAIN.md).

   ```bash
   uv run --group geodata fetch-geoportal --config configs/unity/libertow.yaml --bbox 558600 232000 568600 241400
   uv run --group geodata export-terrain --config configs/unity/libertow.yaml
   ```

3. Otwórz `Assets/Scenes/BusReplayLibertow.unity` i kliknij **Play**. Wybierz kadr całej trasy albo zbliżenie na Borek Fałęcki, Libertów, Korabniki lub Czerwone Maki. Zegarem można przejść do interesującej godziny, a wyszukiwarką do wybranego słupka.

## Co pokazuje scena

Geometria odcinków pochodzi z przebiegów 233 i 235 w użytym GTFS. Dwa niebieskie odcinki wychodzące z Korabnik są umowne. Pokazują połączenie obu części trasy między słupkami z modelu. Weryfikacji na miejscu wymagają skręt między łącznikiem a ul. Graniczną i wybór stanowiska dla każdego kierunku.

Przed zapisem odtwarzania skrypt porównuje statystyki chronologii z zapisaną replikacją eksperymentu oraz sprawdza, czy po dodaniu linii czasy istniejących kursów są takie same jak w przebiegu bazowym. Każdy z dwóch plików zawiera ruch 2 pojazdów i wszystkie 36 kursów. Scena pokazuje przykładową dobę, a porównanie czasów podróży w sprawozdaniu obejmuje trzy doby i 10 powtórzeń na dobę.
