# Autobusy i wyposażenie przystanków

Scena `BusReplayMixedFleetDemo` pokazuje umowne modele 12 i 18 m. Geometria jest własna. Zdjęcia posłużyły jako referencja wizualna, a gotowe prefaby i materiały znajdują się w [CityModels](../../unity/Assets/Resources/CityModels). Przy oddaleniu kamery uproszczone znaczniki zastępują pełne bryły.

Model wybiera komponent `ReplayApp`. Wpis **Bus Models** dla dokładnego `vehicle_id` ma pierwszeństwo przed ustawieniem **Bus Prefab**. Bez obu ustawień działa domyślny model przegubowy. W pokazie mieszanej floty identyfikatory 120 i 652 są przypisaniami demonstracyjnymi. Zwykłe uruchomienie sceny korzysta z gotowych modeli. W razie edycji geometrii można je odbudować poleceniem **KrakBus > Rebuild city models** przy wyłączonym Play.

Sześć słupków przy AGH / UR, Muzeum Narodowym i Jubilacie ma zinwentaryzowane wyposażenie ZTP. Zestaw obejmuje 8 wiat, 10 koszy i 18 gablot. Rozkład i kierunek elementów na peronie są przybliżone, a odczyt ZTP z 4 listopada 2026 r. dokumentuje stan źródła. Powiązanie ze słupkiem wykorzystuje sprawdzony kod BusMan i odległość, więc brak rekordu nie powoduje przypisania elementów według podobnej nazwy.

Gotowa konfiguracja to [`stop_models.json`](../../unity/Assets/Resources/CityModels/stop_models.json). Przy przebudowie z danych ZTP zachowaj obok wyników odpowiedź źródłową i powiązania z kodami słupków. Ustaw wyjście w katalogu roboczym i obejrzyj różnice przed podmianą pliku w projekcie.

~~~bash
uv run python tools/geodata/probe_ztp_stops.py --output data/processed/stop_reference_audit/2026-11-04/equipment_probe
uv run python -m krakbus.viz.stop_equipment --probe data/processed/stop_reference_audit/2026-11-04/equipment_probe/candidates.json --response data/processed/stop_reference_audit/2026-11-04/equipment_probe/response.json --output data/processed/stop_models.json
~~~

W scenach z terenem wysokość wyposażenia wyznacza NMT w punkcie ustawienia elementu. Brak pokrycia może ukryć model. Geometria przystanków i autobusów ma charakter ilustracyjny.
