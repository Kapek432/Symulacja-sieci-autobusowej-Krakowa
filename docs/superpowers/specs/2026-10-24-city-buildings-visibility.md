# Widoczność budynków miasta — projekt #10

Cel: ograniczyć koszt szerokiego kadru 91257 budynków, zachowując pełną geometrię w zbliżeniu, przełącznik Budynki i niezmienione dane replayu. Użytkownik zatwierdził kierunek ukrywania dalekiej zabudowy i ograniczenia cieni.

Istniejący eksport łączy budynki w siatki kafelków około 250 m. Polityka dotyczy całych siatek, nie pojedynczych małych domów. Nie zmieniamy kształtu, wysokości ani indeksów brył; nie dodajemy streamingu pamięci. Każda siatka pozostaje w pamięci i może wrócić po zmianie kamery.

Wielkość ekranową przybliża promień kuli obejmującej siatkę podzielony przez odległość do kamery i tangens połowy pionowego FOV; kamera ortograficzna używa orthographicSize. Pomiary są względem wysokości kadru. Pokazujemy kafelek powyżej 0,025; ukrywamy poniżej 0,020. Cienie włączamy powyżej 0,18 i wyłączamy poniżej 0,144. Progi oraz interwał 0,1 s są ustawieniami `unity_buildings.rendering` w configs/config.yaml, przekazywanymi w opcjonalnej sekcji manifestu budynków. Unity waliduje wartości i odrzuca niekompletną lub błędną politykę. Starsze paczki bez polityki zachowują dotychczasowy widok.

Aktualizacja nie wykonuje pracy na nieruchomej kamerze. Podczas ruchu jest ograniczona interwałem, a histereza pamięta stan każdego kafelka. Zmiana globalnego przełącznika lub trybu diagnostycznego stosuje stan od razu. Ukryta warstwa nie może zostać włączona przez aktualizację LOD; ponowne pokazanie od razu uwzględnia aktualną kamerę. Brak kamery zachowuje pełny widok. Standardowy frustum culling Unity pozostaje aktywny.

Paczka całego miasta zostanie odtworzona z lokalnych arkuszy z nową polityką i podłączona do BusReplayCity. Istniejące sceny małego fragmentu i porównania pozostają dostępne. Kontrola obejmuje brak migania przy progach, powrót blisko/daleko, ukrywanie/pokazywanie podczas pauzy i poprawność cieni. Pomiary porównują pełne renderowanie i politykę na tych samych danych oraz kamerach; zrzuty i nagranie powstają poza mierzonym okresem.

Zakres #10 obejmuje również pomiar pełnego startu i odtworzenie pokazu. Nie zamykamy issue wyłącznie na podstawie poprawy dalekiego kadru. Zachowujemy lokalny ShelterGlass.mat oraz otwarty cache Unity.
