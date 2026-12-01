# M6 - audyt liczników GPS i DES

> **Aktualizacja 11.11.2026.** Audyt ponowiono w Play na nowych danych DES z czekaniem na początku kursu i nowym dopasowaniem. Trajektorie GPS pozostały takie same. Sprawdzono 1762 chwile na wspólnej osi i pięć porównań z rzeczywistym licznikiem floty w Unity.

## Co pokazują liczniki

W scenie `BusReplayComparisonCity` GPS liczy identyfikatory raportujących pojazdów z dostępną trajektorią, a DES liczy symulowane bloki kursów. Oba liczniki stosują filtr wysokości terenu lub mostu, niezależnie od kadru kamery. Zegar sceny korzysta z zakresu GPS. Audyt objął 1584 pełnych minut od 03:01 w piątek 06.11.2026 do 05:24 następnego dnia (Europe/Warsaw) oraz próbki co sekundę wokół 11:58. GPS ma 596 unikalnych identyfikatorów w całej paczce, DES 572 bloki.

![Liczniki GPS i DES oraz etapy ograniczania raportów GPS](../figures/network-experiments/scheduled-refit-replay-counts.png)

## Przykład z Unity

O **11:58:04** liczniki nowej sceny wskazały **322 GPS i 480 DES**. Po pominięciu flagi postoju między kursami pozostało **250 GPS i 254 DES**. Wcześniejszy zrzut 326/481 dotyczył poprzedniego przebiegu i nie stanowi wyniku tego audytu.

| Etap lub składnik licznika | GPS | DES |
| --- | ---: | ---: |
| Trajektoria ma pozycję w tej sekundzie, przed filtrem terenu | 371 | 527 |
| Pozycja odpada przez filtr terenu lub mostu | 49 | 47 |
| **Licznik w scenie** | **322** | **480** |
| W tym bez flagi postoju między kursami | 250 | 254 |
| W tym z flagą postoju między kursami | 72 | 226 |

**154 ze 158 różnicy w licznikach przypada w tej sekundzie na kategorię z flagą postoju.** DES rysuje ciągłą przerwę między kursami, gdy pojazd kończy i zaczyna na tym samym słupku. Eksporter GPS nadaje flagę heurystycznie na podstawie pozycji, numeru przystanku i czasu względem odjazdu. Kategoria bez flagi obejmuje też postoje na przystankach w trakcie kursu. Zbliżone liczby bez flagi nie ustalają zgodności rzeczywistej liczby pojazdów w ruchu.

W poprzednich 120 s mieliśmy **374 ID z raportem GPS**, wszystkie na liniach z zakresu DES i z danymi wystarczającymi do próby dopasowania. **372** udało się dopasować do rozkładu i dnia obsługi. Różnica tego etapu wynosi dwa ID. Ten pomiar korzysta z czasu zapisanego w raporcie (`veh_ts`), a pozycja w scenie wymaga również próbki po analizowanej chwili. Są to osobne zliczenia, więc nie odejmujemy 371 od 372 jako liczby pojazdów zgubionych między etapami.

Spośród 596 trajektorii GPS, 171 znajdowało się wtedy w luce między próbkami dłuższej niż 120 s, a 54 poza zakresem własnej trajektorii. W DES 10 bloków miało próbkę jawnie ukrytą, a 35 było poza zakresem. Tych liczb nie przypisujemy do odwołanych kursów ani zaginionych autobusów, ponieważ GPS i DES nie mają wspólnej tożsamości pojazdu, a brak raportu może odpowiadać m.in. przerwie w obiegu.

W godzinach 06:00-22:00 (960 próbek minutowych) DES miał średnio o **62,9** wyższy licznik. Różnica wyniosła średnio **+79,0** z flagą postoju oraz **-16,1** bez flagi. Luka zależała od godziny. O 07:00 liczniki wynosiły 421/429, o 11:00 321/482, a o 16:00 440/464. Późnonocny wzrost surowych raportów GPS obejmuje pojazdy rozpoczynające kolejną dobę obsługi, dlatego nie przechodzi do licznika analizowanego dnia.

## Czasy na tych samych kursach

Dopasowano zdarzenia po ID kursu, numerze przystanku i ID słupka, w jednej wersji GTFS. Odcinek porównujemy od odjazdu do przyjazdu na następny rozkładowy przystanek. W GPS oba końce muszą przejść filtry jakości i mieć to samo ID pojazdu. Postój porównujemy na przystankach wewnątrz kursu z zaakceptowanym przyjazdem i odjazdem. Pominięto 349 kluczy z wieloma epizodami GPS.

| Miara | Przedziały sparowane / DES | Kursy w próbie | Mediana GPS | Mediana DES | Mediana różnicy DES minus GPS | MAE |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Jazda odcinkiem | 123 450 / 209 218 (59,0%) | 8830 | 79 s | 98,7 s | +13,5 s | 49,9 s |
| Postój w trakcie kursu | 136 512 / 198 926 (68,6%) | 8955 | 11 s | 0 s | -11 s | 17,7 s |

Model odtwarzany w Unity daje dłuższe przejazdy i krótsze postoje w tej sparowanej próbie. W DES postoje wewnątrz kursu opierają się na rozkładzie, a GPS mierzy przedział od pierwszej do ostatniej próbki z epizodu postoju. To wynik dla jednej doby i demonstracyjnego DES z minimum 1 s na odcinek. Czasy postoju wewnątrz kursu nie mierzą przerw na pętli między kursami. Z tego porównania nie wynika, jaki udział w różnicy liczników miał błąd modelu ani ile pojazdów rzeczywiście pozostawało w ruchu.

## Odtworzenie

1. Przygotuj paczkę dla [sceny miejskiej](../unity/UNITY_CITY.md#des-i-porównanie-gps-z-des-dla-całego-miasta). Uruchom `BusReplayComparisonCity` w Play i zaczekaj na wczytanie obu warstw oraz terenu. Do próbkowania użyj [skryptu Unity](../../tools/network_experiments/sample_unity_counts.csx) w narzędziu `execute_code` Unity MCP. Przed treścią skryptu zadeklaruj `string outputPath = "/tmp/krakbus-86-unity.csv"; long exampleTime = 1793962684;`. Użyj nowej ścieżki CSV. Skrypt próbuje faktyczne `VehicleTrack.Sample` i zamrożony stan pokrycia terenu z bieżącej sceny. W pięciu chwilach porównuje wynik z licznikiem `BusFleet.VisibleCount` i przywraca pozycje floty na pierwotny czas.
2. Uruchom skrypt poniżej z checkoutu zawierającego kod i z lokalnymi artefaktami [przebiegu M6](WYNIKI_CALEJ_SIECI.md#odtworzenie). Skrypt niezależnie odtwarza stany trajektorii z JSONL, sprawdza je względem próbek Unity i zapisuje CSV, wykres i podsumowanie par. Skróty wejść oraz liczby są w [podsumowaniu audytu](../benchmarks/scheduled-refit-count-audit.json).

```bash
m6_data=data/processed/scheduled-start-refit-v1
uv run python tools/network_experiments/audit_replay_counts.py \
  --bundle unity/Assets/StreamingAssets/data/m6_city \
  --raw data/raw_A \
  --replay "$m6_data/replay-v1" \
  --observed data/processed/m6-20261107-v1/events/2026-11-06.parquet \
  --unity /tmp/krakbus-scheduled-unity-counts-common.csv \
  --out "$m6_data/replay-count-audit-v1"
```

Zegar sceny obejmuje GPS. Nowy replay DES rozpoczyna się nieco później, więc pierwsza minuta z pełnego zrzutu leży poza wspólną osią. W audycie uwzględniono wyłącznie wspólny zakres. Aktualny sample_unity_counts.csx wyznacza go bezpośrednio z trajektorii obu warstw. Zachowano skrót pełnego zrzutu i zrzutu użytego do audytu.
