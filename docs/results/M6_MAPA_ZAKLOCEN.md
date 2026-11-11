# M6 - mapa podatności sieci autobusowej na zakłócenia

> **Wyniki historyczne DES - trwa przeliczenie.** Liczby z symulacji w tym raporcie powstały przed ujednoliceniem czekania na początku kursu i ponownym dopasowaniem. Nie są jeszcze oceną nowego modelu. Części oparte wyłącznie na GPS lub rozkładzie pozostają niezależne od tej poprawki. [Zakres i stan przeliczeń](PRZELICZENIE_STARTOW_DES.md).

## Eksperyment

Porównaliśmy sześć skierowanych odcinków w dobie obsługi 06.11.2026 (158 linii, 10 292 kursy). Przed symulacją wybraliśmy odcinki obsługiwane przez co najmniej dwie linie w oknie 16:30-17:00. Uporządkowaliśmy je według liczby planowych przejazdów, potem liczby linii, a przy remisie według identyfikatorów słupków. Kolejny odcinek musiał mieć środek oddalony o co najmniej 750 m od wcześniej wybranych. [Zamrożony protokół](../../configs/experiments/m6_20261107/disruptions.json) zawiera identyfikatory słupków, parametry eksperymentu i skróty wejść.

W każdym wariancie dodaliśmy 300 s do składnika modelu odpowiadającego za czas jazdy na jednym odcinku. Dawka obejmuje kursy z planowym odjazdem z pierwszego słupka w oknie [16:30, 17:00). Symulujemy całą dobę, bez zmiany rozkładu i obiegów. Dla każdego z 30 ziaren użyliśmy tej samej kontroli i tych samych losowań we wszystkich sześciu wariantach. Użyliśmy rejestru z [replayu M6](WYNIKI_M6.md), chronologicznego modelu bez sprzężenia między pojazdami (gamma=0) i minimum jazdy 1 s. Dodanie 300 s przed zastosowaniem minimum jazdy może dać mniejszy przyrost czasu na odcinku.

Kurs uznajemy za dotknięty, jeżeli któryś jego przyjazd opóźnił się względem kontroli o co najmniej 60 s. Kursy z zaplanowanym przejazdem przez odcinek w oknie liczymy jako bezpośrednio eksponowane. Osobno liczymy pozostałe kursy, w których efekt pojawił się przez następstwo w obiegu. Łączne dodatkowe opóźnienie to suma przyrostów na ostatnich przystankach kursów. Czas utrzymywania się skutku to czas od końca okna do ostatniego symulowanego przyjazdu z przyrostem co najmniej 60 s. Jeżeli ostatni przyjazd bloku nadal przekraczał próg, oznaczamy koniec obserwacji tego bloku. Osobno zliczamy przebiegi, w których istotny skutek sięgnął po północy.

## Wyniki

![Mapa testowanych odcinków i ranking skutków przenoszonych przez obiegi](../figures/m6/disruption-map.png)

Uszeregowaliśmy lokalizacje według średniej liczby kursów pośrednio dotkniętych. Wyniki w tabeli to średnie z 30 replikacji. Przedziały to 95% przedziały bootstrapowe średniej z 5000 losowań całych ziaren, wspólnych dla porównywanych lokalizacji. [Pełne wyniki i przedziały dla pozostałych miar](../benchmarks/m6-disruption-map.json).

| Odcinek w badanym kierunku | Planowe przejazdy / linie | Kursy bezpośrednie | Kursy pośrednie (95% CI) | Linie dotknięte | Suma opóźnień na końcu kursów [min] | Ostatni istotny przyjazd po 17:00 [min] |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Muzeum Narodowe → Jubilat | 35 / 16 | 35,0 | 13,8 [12,9; 14,8] | 16,0 | 229,0 | 156,3 |
| Rondo Grunwaldzkie → Konopnickiej | 24 / 10 | 24,0 | 10,3 [9,0; 11,6] | 10,1 | 157,3 | 143,1 |
| Rondo Ofiar Katynia → Bronowice SKA | 13 / 10 | 13,0 | 6,4 [5,7; 7,2] | 10,0 | 91,1 | 134,0 |
| Plac Inwalidów → AGH / UR | 24 / 11 | 24,0 | 4,3 [3,9; 4,8] | 11,0 | 136,9 | 144,8 |
| Nowy Kleparz → Radio Kraków | 14 / 7 | 14,0 | 2,7 [2,4; 2,9] | 7,0 | 81,9 | 104,1 |
| Góra Borkowska → Borek Fałęcki | 14 / 14 | 14,0 | 1,3 [1,1; 1,5] | 14,0 | 75,4 | 126,0 |

Najwięcej skutków pośrednich dał wariant **Muzeum Narodowe → Jubilat**. Średnio próg 60 s przekroczyło **13,8 kolejnych kursów** bez bezpośredniej ekspozycji. Ostatni taki przyjazd w całym wariancie (z uwzględnieniem kursów bezpośrednich) występował średnio **156,3 min po 17:00**. Łącznie w 180 parach odnotowano **278 końców bloków** z nadal istotnym skutkiem oraz **0 wariantów z istotnym skutkiem po północy**.

Ranking porównuje wybrane odcinki w jednym oknie jednej doby. Skutki zależą od liczby przejazdów w tym oknie i od dalszych obiegów. W modelu zakłócenie przechodzi przez obiegi, a pojazdy nie generują wzajemnie korków i nie zmieniają tras. Przedziały pokazują zmienność w ramach modelu przy ustalonym planie, lokalizacji i dawce.

## Odtworzenie

Potrzebny jest katalog wynikowy [M6](WYNIKI_M6.md#odtworzenie) z rejestrem, planem i replayem, oraz migawka GTFS z jego metadanych. Skrypt sprawdza skróty artefaktów i zgodność odtworzonego planu. Tryb `--select` służy do zapisania do nowego pliku wyboru odcinków przed symulacją. Do odtworzenia tego przebiegu użyj protokołu zapisanego w repozytorium.

```bash
uv run python tools/m6/city_disruptions.py \
  --m6 data/processed/m6-20261107-v1 \
  --static data/raw_A/static \
  --protocol configs/experiments/m6_20261107/disruptions.json \
  --out data/processed/m6-20261107-v1/disruptions-v1
```

Skrypt zapisuje wyniki każdej pary w `pairs.csv`, mapę w `map.png` i podsumowanie w `summary.json`. Katalog `m6_incident` zawiera dwa eksporty Unity i wspólną sieć. Skopiuj ten katalog do `unity/Assets/StreamingAssets/data/`, przygotuj [teren Krakowa](../unity/UNITY_CITY.md) i otwórz `Assets/Scenes/BusReplayCityIncident.unity`. W Play przewiń do czasu tuż po 16:30 i wybierz wariant z listy. Przycisk **Wczytaj** przełącza wariant z zachowaniem bieżącej sekundy. Oba eksporty pokazują tę samą grupę bloków bezpośrednio eksponowanych na odcinku Muzeum Narodowe - Jubilat. Wyniki eksperymentu uwzględniają całą sieć.

W Play sprawdzono przełączenie kontrola → incydent → kontrola o 16:42. Zegar pozostał na tej samej sekundzie. Oba warianty wczytały 35 bloków bez pominiętych wierszy, a pozycje pojazdów różniły się między wariantami. Konsola Unity nie zgłosiła błędów.
