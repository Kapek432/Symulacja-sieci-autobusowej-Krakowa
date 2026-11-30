# Panel walidacji i eksperymentów

Lokalny widok wyników końcowego TEST dla krakowskiej sieci autobusowej. Można porównać sześć modeli względem GPS dla całej sieci albo pojedynczej linii. Panel pokazuje MAE, RMSE, różnicę RMSE względem rozkładu, liczbę obserwacji i przebieg błędu w kolejnych dobach.

## Uruchomienie

Wymagany Node.js 24 lub nowszy. Przy pierwszym uruchomieniu z katalogu głównego repozytorium zainstaluj zależności aplikacji.

```bash
npm --prefix apps/panel-walidacji ci
```

Na pokaz uruchom poniższe polecenie. Panel otworzy się pod [http://localhost:5180/](http://localhost:5180/). Po instalacji zależności działa bez internetu i bez danych z katalogu `data/`.

```bash
npm --prefix apps/panel-walidacji run dev -- --open
```

Przykładowy pokaz zaczyna się od całej sieci i zwykłych dób. Następnie wybierz linię 179, przełącz na weekendy i wybierz 14 listopada. Zmień miarę na wykresie z RMSE na MAE albo rozwiń dokładne wartości dla każdej doby. Doby nietypowe (10-12 listopada) można obejrzeć osobno.

Po wybraniu linii mapa pojawia się pod wynikami. Przyciski nad mapą pokazują lub ukrywają poszczególne kierunki. Najedź na przystanek lub dotknij go, aby odczytać nazwę. Pod mapą można rozwinąć listę przystanków w kolejności przejazdu.

## Eksperymenty

W zakładce **Eksperymenty** są propozycje nowych linii, porównanie obsługi dworca Kraków Płaszów, korekty rozkładu 301 oraz dwa scenariusze reakcji na zakłócenia. Każdy przypadek pokazuje, skąd wziął się pomysł, jaki problem badaliśmy i co wynika z porównania. Przy Górce Narodowej, Libertowie i Płaszowie można przejść do dokumentów w BIP. Połączenie AGH z Areną jest pomysłem własnym zespołu. W zależności od eksperymentu można zmienić m.in. kierunek podróży, takt nowej linii, długość zakłócenia lub czas reakcji rezerwy.

Na pokaz możesz otworzyć bezpośrednio [Górkę Narodową](http://localhost:5180/#eksperymenty/gorka-narodowa), [Kraków Płaszów](http://localhost:5180/#eksperymenty/plaszow) albo [linię 301](http://localhost:5180/#eksperymenty/linia-301). Opisy, mapy i zapisane wyniki działają lokalnie po instalacji zależności. Rozwijana sekcja **Metoda** pokazuje założenia porównania.

Krótkie opisy i wartości użyte w zakładce są zapisane w `src/experiments.ts`. Przy aktualizacji wniosków sprawdź liczby w materiałach z wynikami eksperymentu. Mapy Areny i Libertowa pochodzą z materiałów sprawozdania. Mapę Górki Narodowej można odtworzyć poleceniem `pdftoppm -singlefile -png -r 165 docs/figures/gorka-narodowa/gorka-trasy.pdf docs/figures/gorka-narodowa/gorka-trasy` uruchomionym w katalogu głównym.

## Źródło i kontrola wyników

[Dane panelu](../../docs/benchmarks/final-v1/test-panel.json) zawierają tylko liczebności oraz sumy błędów w rozbiciu na linie, warianty i doby. Powstają razem z [raportem TEST](../../docs/results/FINAL_TEST_MODELI.md) podczas publikowania rozszerzonego zamrożonego TEST z zapisanych wyników. Dla całej sieci każda doba waży tyle samo. Dla wybranej linii każdy przyjazd ma równą wagę.

Mapa korzysta z [geometrii rozkładu GTFS](../../docs/benchmarks/final-v1/test-route-map.json). Dla danej doby i kierunku pokazuje przebieg z największą liczbą zaplanowanych kursów. Przy wyborze grupy dób wyświetla zestaw kierunków powtarzający się w największej liczbie dób. Przy remisie używa wcześniejszej doby ze wskazanej grupy. Wyświetlona data dotyczy mapy; metryki dalej obejmują cały wybrany zakres.

[Podkład mapy](../../docs/benchmarks/final-v1/panel-basemap.json) zawiera główne drogi, rzeki i granicę Krakowa. Dane © [OpenStreetMap contributors](https://www.openstreetmap.org/copyright), udostępnione na [ODbL 1.0](https://opendatacommons.org/licenses/odbl/1-0/). Dalej od Krakowa część tras wychodzi poza zasięg podkładu. Oba pliki mapy są w repozytorium. Polecenie `uv run python tools/reports/publish_panel_map.py` odtwarza je z lokalnych archiwów GTFS rozszerzonego TEST, snapshotu OSM i metadanych granicy miasta.

```bash
npm --prefix apps/panel-walidacji test
npm --prefix apps/panel-walidacji run build
```

Testy porównują wyniki panelu z opublikowanymi metrykami całej sieci i poszczególnych linii.
