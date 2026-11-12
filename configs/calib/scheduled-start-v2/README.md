# Warstwy DES z czekaniem na początku kursu

Nowy rejestr po korekcie startów, przygotowany i oceniony poza kalibracją 11.11.2026. Każdy kurs rozpoczyna się najwcześniej według rozkładu; minimum jazdy na odcinku wynosi 1 s. Nie wprowadzono wyrównywania do rozkładu na przystankach pośrednich.

Warstwy globalną i sześć lokalnych wybrano po 128 próbach wspólnego fitu; najlepszy pozostał punkt startowy. Parametry grup wybrano po dwóch badaniach po 96 prób na podstawie celu treningowego, bez wyboru na dniach oceny. Wybrany seed: 1318, próba 49. Kontrola interakcji została powtórzona dla tej wersji modelu i nie przekroczyła progu materialnej poprawy 2%.

Prognozy leave-line-out dla 123, 138, 139, 194, 494 i 704 zamrożono przed ich lokalnym dopasowaniem. Potwierdza to `loo_freeze.yaml`. Rejestr zawiera 148 indywidualnych dopasowań, obejmujących 99,94% poprawnych przyjazdów treningowych. Dziesięć linii ze zbyt małą próbą i dwie bez poprawnych przyjazdów korzystają z nowych parametrów grupowych. `snapshot.json` pozwala sprawdzić tożsamość publikowanych parametrów względem końcowej migawki lokalnej.

Źródła i sumy kontrolne znajdują się w `global.yaml`, `groups.yaml` i pochodzeniu każdej linii. Pełne niezmienne badania są lokalnie w `data/processed/scheduled-start-refit-v1/`; nie trafiają do Gita. [Przebieg, zależności i stan prac](../../../docs/results/PRZELICZENIE_STARTOW_DES.md).
