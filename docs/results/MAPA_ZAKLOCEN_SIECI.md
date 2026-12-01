# M6 - mapa podatności sieci autobusowej na zakłócenia

> **Aktualizacja 11.11.2026.** Wyniki przeliczono po ponownym dopasowaniu DES z czekaniem do rozkładowego początku kursu. Zachowano tę samą dobę, sześć odcinków, dawkę i ziarna. Ranking zmienił się względem wcześniejszej wersji modelu.

## Eksperyment

Porównaliśmy sześć skierowanych odcinków w dobie obsługi 06.11.2026 (158 linii, 10 292 kursy). Przed symulacją wybraliśmy odcinki obsługiwane przez co najmniej dwie linie w oknie 16:30-17:00. Uporządkowaliśmy je według liczby planowych przejazdów, potem liczby linii, a przy remisie według identyfikatorów słupków. Kolejny odcinek musiał mieć środek oddalony o co najmniej 750 m od wcześniej wybranych. [Zamrożony protokół](../../configs/experiments/scheduled-start-v2/disruptions.json) zawiera identyfikatory słupków, parametry eksperymentu i skróty wejść.

W każdym wariancie dodaliśmy 300 s do składnika modelu odpowiadającego za czas jazdy na jednym odcinku. Dawka obejmuje kursy z planowym odjazdem z pierwszego słupka w oknie [16:30, 17:00). Symulujemy całą dobę, bez zmiany rozkładu i obiegów. Dla każdego z 30 ziaren użyliśmy tej samej kontroli i tych samych losowań we wszystkich sześciu wariantach. Użyliśmy nowego rejestru 148 indywidualnych dopasowań i [replayu z czekaniem](PRZELICZENIE_STARTOW_DES.md), chronologicznego modelu bez sprzężenia między pojazdami (gamma=0) i minimum jazdy 1 s. Dodanie 300 s przed zastosowaniem minimum jazdy może dać mniejszy przyrost czasu na odcinku.

Kurs uznajemy za dotknięty, jeżeli któryś jego przyjazd opóźnił się względem kontroli o co najmniej 60 s. Kursy z zaplanowanym przejazdem przez odcinek w oknie liczymy jako bezpośrednio eksponowane. Osobno liczymy pozostałe kursy, w których efekt pojawił się przez następstwo w obiegu. Łączne dodatkowe opóźnienie to suma przyrostów na ostatnich przystankach kursów. Czas utrzymywania się skutku to czas od końca okna do ostatniego symulowanego przyjazdu z przyrostem co najmniej 60 s. Jeżeli ostatni przyjazd bloku nadal przekraczał próg, oznaczamy koniec obserwacji tego bloku. Osobno zliczamy przebiegi, w których istotny skutek sięgnął po północy.

## Wyniki

![Mapa testowanych odcinków i ranking skutków przenoszonych przez obiegi](../figures/network-experiments/scheduled-refit-disruption-map.png)

Uszeregowaliśmy lokalizacje według średniej liczby kursów pośrednio dotkniętych. Wyniki w tabeli to średnie z 30 replikacji. Przedziały to 95% przedziały bootstrapowe średniej z 5000 losowań całych ziaren, wspólnych dla porównywanych lokalizacji. [Pełne wyniki i przedziały dla pozostałych miar](../benchmarks/scheduled-refit-disruptions.json).

| Odcinek w badanym kierunku | Planowe przejazdy / linie | Kursy bezpośrednie | Kursy pośrednie (95% CI) | Linie dotknięte | Suma opóźnień na końcu kursów [min] | Ostatni istotny przyjazd po 17:00 [min] |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Rondo Grunwaldzkie -> Konopnickiej | 24 / 10 | 24,0 | 12,4 [11,3; 13,6] | 10,1 | 168,2 | 159,8 |
| Muzeum Narodowe -> Jubilat | 35 / 16 | 35,0 | 11,2 [10,3; 12,3] | 16,0 | 221,0 | 181,1 |
| Nowy Kleparz -> Radio Kraków | 14 / 7 | 14,0 | 4,4 [4,1; 4,8] | 7,0 | 88,4 | 104,2 |
| Rondo Ofiar Katynia -> Bronowice SKA | 13 / 10 | 13,0 | 4,0 [3,5; 4,6] | 10,0 | 81,2 | 108,7 |
| Góra Borkowska -> Borek Fałęcki | 14 / 14 | 14,0 | 2,7 [2,4; 2,9] | 14,0 | 82,6 | 122,9 |
| Plac Inwalidów -> AGH / UR | 24 / 11 | 24,0 | 2,3 [1,9; 2,7] | 11,0 | 129,2 | 108,6 |

Najwięcej skutków pośrednich dał odcinek **Rondo Grunwaldzkie -> Konopnickiej**: średnio **12,4 dalszego kursu na próbę**. Dla Muzeum Narodowego -> Jubilat było to **11,2**, a dla Placu Inwalidów -> AGH / UR **2,3**. Po ponownym dopasowaniu zmieniły się więc kolejność lokalizacji i skala skutków. Wariant Muzeum Narodowe -> Jubilat pozostał przykładem Unity, wybranym wcześniej na podstawie planowej liczby przejazdów, bez zmiany przykładu po odczytaniu nowego rankingu.

W 180 porównaniach z kontrolą odnotowano **192 końców bloków** z nadal istotnym skutkiem. W **1 wariancie** istotny skutek wystąpił po północy. Część długich skutków dotyczy więc końca dostępnego obiegu, co ogranicza ocenę czasu wygaszenia.

Ranking porównuje wybrane odcinki w jednym oknie jednej doby. Skutki zależą od liczby przejazdów w tym oknie i od dalszych obiegów. W modelu zakłócenie przechodzi przez obiegi, a pojazdy nie generują wzajemnie korków i nie zmieniają tras. Przedziały pokazują zmienność w ramach modelu przy ustalonym planie, lokalizacji i dawce.

## Odtworzenie

Potrzebny jest katalog wynikowy [M6](WYNIKI_CALEJ_SIECI.md#odtworzenie) z rejestrem, planem i replayem, oraz migawka GTFS z jego metadanych. Skrypt sprawdza skróty artefaktów i zgodność odtworzonego planu. Tryb `--select` służy do zapisania do nowego pliku wyboru odcinków przed symulacją. Do odtworzenia tego przebiegu użyj protokołu zapisanego w repozytorium.

```bash
uv run python tools/network_experiments/city_disruptions.py \
  --m6 data/processed/scheduled-start-refit-v1 \
  --static data/raw_A/static \
  --protocol configs/experiments/scheduled-start-v2/disruptions.json \
  --out data/processed/scheduled-start-refit-v1/disruptions-v1
```

Skrypt zapisuje wyniki każdej pary w `pairs.csv`, mapę w `map.png` i podsumowanie w `summary.json`. Katalog `m6_incident` zawiera dwa eksporty Unity i wspólną sieć. Skopiuj ten katalog do `unity/Assets/StreamingAssets/data/`, przygotuj [teren Krakowa](../unity/UNITY_CITY.md) i otwórz `Assets/Scenes/BusReplayCityIncident.unity`. W Play przewiń do czasu tuż po 16:30 i wybierz wariant z listy. Przycisk **Wczytaj** przełącza wariant z zachowaniem bieżącej sekundy. Oba eksporty pokazują tę samą grupę bloków bezpośrednio eksponowanych na odcinku Muzeum Narodowe - Jubilat. Wyniki eksperymentu uwzględniają całą sieć.

Sprawdzenie przełączenia w Play opisane dla poprzedniej wersji nie jest odbiorem nowych danych. Nowe pliki przeszły kontrolę kompletności eksportu, ale wymagają jeszcze sprawdzenia w edytorze Unity.
