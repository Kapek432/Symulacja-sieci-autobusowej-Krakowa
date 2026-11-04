# Wyposażenie przystanków z ZTP (#43)

Sześć punktów demonstracyjnych AGH / UR, Muzeum Narodowe i Jubilat korzysta z inwentaryzacji ZTP: łącznie 8 wiat, 10 koszy, 18 gablot i 0 ławek poza wiatami. Liczby obejmują sumy kategorii ZTP, w tym kosze innych zarządców. Każdy przystanek ma dodatkowy umowny słupek z nazwą. Razem powstają 42 obiekty wyposażenia. Geometria, rozstaw i orientacja pozostają umowne.

## Jak obejrzeć

Otwórz `unity/Assets/Scenes/BusReplayMixedFleetDemo.unity` albo `BusReplay.unity` i uruchom Play. Przybliż AGH / UR, Muzeum Narodowe lub Jubilat; oba punkty AGH mają po dwie wiaty, pozostałe po jednej. Kółko przybliża, lewy przycisk/WASD przesuwa, prawy obraca. W Hierarchy odszukaj wyposażenie; komponent `StopEquipmentPart` pokazuje `stop_id`, kod BusMan, rodzaj części, źródło, czas pobrania i SHA-256. `count_from_inventory` odróżnia policzone wyposażenie od umownego słupka.

Wszystkie sceny używające `StopFurniture.InitDefault` wczytują `Resources/CityModels/stop_models.json`. Nie trzeba generować modeli ani pobierać danych przy zwykłym uruchomieniu. Sceny z NMT wymagają danych terenu i mogą ukryć elementy poza pokryciem; każdy element osobno pobiera wysokość po uwzględnieniu obrotu i przesunięcia.

## Źródło i odtwarzanie

Jawne powiązania GTFS/BusMan i ograniczenia źródeł opisuje [audyt](STOP_REFERENCE_AUDIT_2026-11-04.md). Konfiguracja zawiera URL oficjalnej warstwy ZTP, czas pobrania, hash surowej odpowiedzi, identyfikator rekordu i datę jego edycji. Odczyt z 04.11.2026 nie dowodzi zgodności całego wyposażenia z datą replayu 14.10.2026.

```bash
uv run python tools/geodata/probe_ztp_stops.py --output data/processed/stop_reference_audit/2026-11-04/equipment_probe
uv run python -m krakbus.viz.stop_equipment --probe data/processed/stop_reference_audit/2026-11-04/equipment_probe/candidates.json --response data/processed/stop_reference_audit/2026-11-04/equipment_probe/response.json --output unity/Assets/Resources/CityModels/stop_models.json
```

Importer wymaga jawnych, zweryfikowanych kodów `source_stop_code`. Odrzuca niezgodne atrybuty i geometrię sondy względem surowej odpowiedzi, ponowne przypisanie rekordu źródłowego, nieprawidłowe liczniki oraz odległość ponad `unity_stop_equipment.match_max_distance_m` w `configs/config.yaml` (5 m). Odległość przelicza ze współrzędnych. Nie dobiera przystanku po samej nazwie. Zapis następuje po walidacji; surowe dane pozostają w ignorowanym `data/`.

Nieznane liczniki opcjonalne pozostają `-1` i nie tworzą zgadywanych obiektów; znane zero także nie tworzy obiektu. Suma jest nieznana, jeśli choć jeden składnik jest nieznany. Liczba wiat musi być znana. Nawierzchnia peronu, krawężnik i uwaga o zielonym przystanku pozostają metadanymi. Pas dotykowy pojawia się tylko przy `Pasy_medialne=tak` według ZTP; audyt wskazuje rozbieżności z OSM.

## Przybliżona orientacja

`yaw_deg` dopasowano do najbliższego odcinka łamanej GTFS połączonej z danym przystankiem, po uwzględnieniu przesunięcia modelu. Lokalna oś +Z biegnie wzdłuż wiaty, a otwarta strona +X wskazuje ku łamanej. Dla kierunku odcinka `(dx, dz)` wybieramy normalną `(dz, -dx)` albo przeciwną, skierowaną od modelu ku najbliższemu punktowi odcinka; kąt Unity wynosi `atan2(-normal_z, normal_x)`. W `orientation_reference` zapisano parę przystanków, indeks krawędzi (od zera) i SHA-256 wersjonowanego `StreamingAssets/data/network.json`. Import wyposażenia zachowuje te jawne ustawienia.

Kąty dla 12306/12307/12940/12941/11248/12967 wynoszą odpowiednio 193,34 / 12,90 / 335,53 / 157,82 / 161,28 / 338,08 stopnia. Zastępują stare demonstracyjne 0/180 stopni, które m.in. odwracały obie wiaty AGH tyłem do łamanej. GTFS opisuje przybliżony przebieg autobusu, nie pomiar krawędzi peronu; dokładna orientacja, położenie i odstępy nadal wymagają referencji terenowej.

## Modele i ograniczenia

Modułowe prefaby `StopEquipmentShelter`, `StopEquipmentBench`, `StopEquipmentBin` i `StopEquipmentTimetable` mają współdzielone siatki, materiały i LOD. Wiata nie zawiera gablot, koszy ani słupka, aby nie podwajać liczników. Ławka wewnątrz wiaty jest elementem umownego szablonu i nie odpowiada licznikowi ławek poza wiatą. Szablon nie odtwarza zielonego dachu ani konkretnego producenta.

Menu **KrakBus → Rebuild stop equipment** odtwarza tylko ten zestaw z istniejącej palety materiałów. Starsze konfiguracje bez `equipment` nadal używają `StopPole` lub złożonego `StopShelter`. Ponowne `Init` zastępuje wcześniejsze wyposażenie; błędna konfiguracja jest odrzucana przed usunięciem działających modeli.

Sprawdzono 232/232 testy Unity EditMode: liczniki, oddzielne części, LOD, ponowną inicjalizację, obrót, wysokości i odzyskiwanie pokrycia terenu. Importer ma 19 testów, w tym regresje niepełnej sondy i ponownego użycia rekordu. Nie wykonywano nowych pomiarów FPS ani przechwytywania obrazu; starsze pomiary i zdjęcia dotyczą poprzedniego układu. Aktualne zdjęcia, wymiary i dokładna orientacja konstrukcji pozostają otwartą częścią #43.
