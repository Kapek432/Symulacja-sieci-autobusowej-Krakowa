# Warstwy DES z czekaniem na początku kursu

Kandydat do ponownej walidacji po korekcie startów, przygotowany 11.11.2026. Każdy kurs rozpoczyna się najwcześniej według rozkładu; minimum jazdy na odcinku wynosi 1 s. Nie wprowadzono wyrównywania do rozkładu na przystankach pośrednich.

Warstwy globalną i sześć lokalnych wybrano po 128 próbach wspólnego fitu; najlepszy pozostał punkt startowy. Parametry grup wybrano po dwóch badaniach po 96 prób na podstawie celu treningowego, bez wyboru na dniach oceny. Wybrany seed: 1318, próba 49. Kontrola interakcji została powtórzona dla tej wersji modelu i nie przekroczyła progu materialnej poprawy 2%.

Przed lokalnym dopasowaniem 123, 138, 139, 194, 494 i 704 trzeba zapisać nowe prognozy leave-line-out i `loo_freeze.yaml` zgodne z tymi warstwami. Tych prognoz nie zastępują wcześniejsze wyniki starego modelu.

Źródła i sumy kontrolne znajdują się w `global.yaml`, `groups.yaml` i pochodzeniu każdej linii. Pełne niezmienne badania są lokalnie w `data/processed/scheduled-start-refit-v1/`; nie trafiają do Gita. [Przebieg, zależności i stan prac](../../../docs/results/PRZELICZENIE_STARTOW_DES.md).
