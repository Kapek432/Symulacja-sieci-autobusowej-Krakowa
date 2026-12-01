# Linie z największym średnim spóźnieniem w GPS

Przejrzeliśmy pięć dni roboczych, 28-30 października oraz 3-4 listopada 2026 r. Celem jest wskazanie linii i fragmentów tras do dalszego badania na podstawie zaobserwowanych spóźnień. W tej analizie korzystamy z GPS i rozkładów, bez symulowania interwencji.

## Jak liczymy ranking

Średnie spóźnienie liczymy jako średnią z wartości max(opóźnienie, 0). Przyjazd przed czasem wnosi zero. Każdą dobę ważymy jednakowo, a w obrębie doby każdy poprawny przyjazd ma równą wagę. Dłuższy lub częściej obserwowany kurs może więc mieć więcej zdarzeń niż krótki kurs. Ranking opisuje zaobserwowane przyjazdy, bez ważenia liczbą pasażerów.

Stosujemy istniejącą regułę kanonicznych zdarzeń. Wybieramy pierwszy poprawny przyjazd dla kursu i przystanku, a kursy przypisane do kilku pojazdów wykluczamy. Z 704 844 zapisów spełniających filtr jakości zostało 692 865 kanonicznych przyjazdów. Do rankingu dopuszczamy linie z co najmniej 100 poprawnymi przyjazdami w co najmniej trzech dobach. Kryterium spełniło 146 linii. Wszystkie linie pierwszej dziesiątki mają wsparcie we wszystkich pięciu dobach.

Pokrycie to udział poprawnych przyjazdów względem liczby planowanych przyjazdów od drugiego przystanku kursu, uśredniony po dobach z wymaganym wsparciem. Brak obserwacji może zależeć od miejsca i pory. Wynik odnosi się do obserwowanej części oferty, obejmującej też odcinki aglomeracyjne poza Krakowem.

## Pierwsza dziesiątka

Czasy w tabeli podano w minutach i sekundach. Odsetek przyjazdów spóźnionych ponad pięć minut również jest średnią z dobowych odsetków.

| Miejsce | Linia | Średnie spóźnienie [min:s] | Ponad 5 min | Przyjazdy | Pokrycie planu |
| --- | --- | ---: | ---: | ---: | ---: |
| 1 | 301 | 7:51 | 46,3% | 10 138 | 70,7% |
| 2 | 204 | 7:20 | 45,2% | 7 553 | 59,7% |
| 3 | 307 | 7:05 | 51,4% | 5 851 | 57,0% |
| 4 | 304 | 6:52 | 41,6% | 15 485 | 89,6% |
| 5 | 132 | 6:24 | 41,4% | 10 330 | 79,6% |
| 6 | 174 | 6:15 | 35,1% | 15 289 | 85,0% |
| 7 | 199 | 6:06 | 39,4% | 7 741 | 56,8% |
| 8 | 224 | 6:05 | 42,7% | 1 599 | 80,8% |
| 9 | 310 | 5:54 | 39,3% | 8 158 | 59,4% |
| 10 | 128 | 5:52 | 35,4% | 8 193 | 52,3% |

![Ranking opóźnień oraz wyniki pierwszej trójki według dni](../figures/network-experiments/gps-delay-ranking.png)

## Gdzie przebiegają te linie?

Na mapie zaznaczyliśmy trasy pierwszej trójki z GTFS dla 28 października 2026 r. Niebieski oznacza 301, pomarańczowy 204, a zielony 307. Szara przerywana linia pokazuje granicę Krakowa. Widoczne są też odcinki aglomeracyjne w Wieliczce, Podłężu i Michałowicach.

Numery 1-5 odpowiadają parom przystanków w tabeli poniżej. Dolne panele pokazują je w powiększeniu, a czarne strzałki łączą przystanki w badanym kierunku. Przebiegi tras odczytano z geometrii GTFS. Podkład dróg i rzek pochodzi z lokalnego eksportu OpenStreetMap.

![Mapa linii 301, 204 i 307 oraz pięciu wskazanych par przystanków](../figures/network-experiments/gps-delay-map.png)

## Czy czołówka utrzymuje się między dobami?

- **301** jest w pierwszej dziesiątce we wszystkich pięciu dobach. Dobowa średnia waha się od 5 min 21 s do 9 min 27 s, a miejsce od drugiego do ósmego. To najbardziej stabilny kandydat spośród pierwszej trójki.
- **204** jest w pierwszej dziesiątce w czterech dobach, a raz na miejscu jedenastym. Średnia wynosi od 5 min 24 s do 8 min 26 s.
- **307** jest w pierwszej dziesiątce w czterech dobach, a raz na miejscu dwunastym. Średnia wynosi od 5 min 20 s do 10 min 05 s. Ponad połowa obserwowanych przyjazdów jest spóźniona o więcej niż pięć minut, po uśrednieniu dobowych udziałów.

W pierwszej trójce nie ma obserwacji z opóźnieniem ponad godzinę. Dodatkowe przeliczenie bez takich wartości daje te same średnie. Pozostaje natomiast różnica pokrycia GPS, od około 57% dla 307 do 71% dla 301.

## Kiedy narasta opóźnienie?

Wszystkie trzy linie mają największe średnie spóźnienia po południu. Godzina oznacza planową godzinę przyjazdu na przystanek. Dla każdej linii i godziny najpierw łączymy kierunki z wagami równymi liczbie obserwacji w dobie, a potem uśredniamy wyniki pięciu dób.

- **301** między 16:00 a 17:00 ma średnio 20,0 min spóźnienia, a między 17:00 a 18:00 ma 19,7 min. Te dwa przedziały obejmują odpowiednio 677 i 606 przyjazdów.
- **204** między 16:00 a 17:00 ma średnio 25,6 min spóźnienia, a między 17:00 a 18:00 ma 24,0 min. Odpowiednio 355 i 323 przyjazdy.
- **307** między 16:00 a 17:00 ma średnio 12,9 min spóźnienia, a między 17:00 a 18:00 ma 15,4 min. Odpowiednio 471 i 416 przyjazdów.

Na początku i na końcu tego samego kursu udało się porównać 338 kursów linii 301, 223 kursy 204 oraz 281 kursów 307. Mediana opóźnienia początkowego odjazdu wynosi odpowiednio 37, 35 i 48 s. Mediana przyrostu opóźnienia od startu do końca, liczona osobno w każdym kursie, wynosi 6 min 38 s dla 301, 9 min 17 s dla 204 i 8 min 28 s dla 307. W tej podpróbie duża część spóźnienia narasta podczas kursu. Ocena przejścia opóźnienia na następny kurs wymaga osobnego sprawdzenia połączeń w obiegach.

## Odcinki do dokładniejszego sprawdzenia

Dla kolejnych przystanków obliczamy przyrost opóźnienia jako opóźnienie następnego przyjazdu minus opóźnienie bieżącego odjazdu. W ten sposób odejmujemy spóźnienie obecne już na początku odcinka. Odrzucamy pary z ujemnym rzeczywistym czasem jazdy. Wymagamy co najmniej 20 poprawnych par z co najmniej trzech dób. Poniższe przykłady mają wsparcie we wszystkich pięciu dobach.

| Punkt na mapie | Linia | Odcinek i kierunek | Pary | Mediana planowego czasu | Mediana czasu z GPS | Mediana przyrostu opóźnienia |
| --- | --- | --- | ---: | ---: | ---: | ---: |
| 1 | 301 | Podłęże Balachówka -> Podłęże Remiza | 71 | 1 min | 2 min 32 s | +1 min 32 s |
| 2 | 301 | Prokocim Szpitale Uniwersyteckie -> Jerzmanowskiego | 184 | 2 min | 2 min 56 s | +56 s |
| 3 | 204 | Wieliczka Cmentarz -> Wieliczka Kampus | 115 | 2 min | 7 min 57 s | +5 min 57 s |
| 4 | 307 | Michałowice Ujęcie Wody -> Michałowice P+R | 105 | 1 min | 3 min 42 s | +2 min 42 s |
| 5 | 307 | Michałowice Jana Pawła II -> Michałowice Ujęcie Wody | 82 | 2 min | 4 min 01 s | +2 min 01 s |

Dwa największe wskazane przyrosty dla 204 i 307 występują na ostatnim odcinku kursu. Przed wyborem interwencji trzeba sprawdzić przebieg dojazdu do pętli oraz sposób wyznaczania przyjazdu końcowego. Te obserwacje wskazują lokalizację różnicy względem planu, ale same nie rozstrzygają, czy wynika ona z warunków drogowych, rozkładowego czasu jazdy czy obsługi końca kursu.

## Dlaczego linia 125 zmieniła miejsce?

Wstępny ranking wszystkich zapisów z dobrą flagą jakości stawiał 125 na pierwszym miejscu ze średnią 8 min 34 s. Po kanonizacji zdarzeń jej średnia spadła do 5 min 17 s i zajęła miejsce siedemnaste. W surowych danych z 3 listopada występowały kursy tej linii przypisane do więcej niż jednego pojazdu. Dlatego ranking opieramy na kanonicznych zdarzeniach i zapisujemy kontrolę usuniętych obserwacji.

## Wnioski do dalszej pracy

301 ma najwyższe średnie spóźnienie i najbardziej stabilne miejsce w czołówce. Na 204 i 307 również widać powtarzające się problemy po południu, ale duże lokalne przyrosty przy końcach kursów wymagają dokładniejszej kontroli. Przed eksperymentem warto rozdzielić trzy zjawiska, czyli późny start, utratę czasu na trasie i późne rozpoznanie przyjazdu na pętlę.

Ten ranking jest rozpoznaniem na pięciu dobach, które wykorzystaliśmy też we wcześniejszej ocenie modeli. Po wybraniu linii i interwencji ich skutki trzeba ocenić na oddzielnie ustalonych dobach.

## Źródła i odtworzenie

[Pełny ranking](../benchmarks/gps-delay-ranking.csv) · [Miary według dób](../benchmarks/gps-delay-daily.csv) · [Pory dnia i kierunki](../benchmarks/gps-delay-profiles.csv) · [Przyrosty na odcinkach](../benchmarks/gps-delay-segments.csv) · [Początki i końce kursów](../benchmarks/gps-delay-terminal_summary.csv) · [Kontrola liczebności i sumy źródeł](../benchmarks/gps-delay-summary.json)

Protokół określa dobór dni, minimalne liczebności i definicję rankingu. Skrypt sprawdza sumy kontrolne źródeł i korzysta z istniejącej normalizacji obserwacji. Zapisane artefakty lokalne obejmują też pary końców kursów, których identyfikatorów nie publikujemy w dokumentacji.

Mapa wymaga lokalnego eksportu `data/osm/city/features.geojson` oraz granicy miasta w `unity/Assets/StreamingAssets/data/city_krakow/city.json`. Geometrię trzech linii i obecność pięciu par przystanków sprawdzono na rozkładzie z doby mapy. [Źródła geometrii i oznaczeń](../benchmarks/gps-delay-map.json)

```sh
uv run python tools/network_experiments/rank_observed_delays.py \
  --out data/processed/gps-delay-ranking-v1 \
  --figure docs/figures/network-experiments/gps-delay-ranking.png

for table in ranking daily segments profiles supported terminal_summary; do
  cp "data/processed/gps-delay-ranking-v1/$table.csv" "docs/benchmarks/gps-delay-$table.csv"
done
cp data/processed/gps-delay-ranking-v1/summary.json docs/benchmarks/gps-delay-summary.json

uv run python tools/network_experiments/map_observed_delays.py
```
