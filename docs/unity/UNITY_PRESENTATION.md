# Sceny Unity, kadry i zaznaczenie autobusu

Aktualne pakiety i pochodzenie końcowych przebiegów opisuje [Unity po zamrożeniu](UNITY_FINAL.md). Główne sceny używają 9 listopada 2026 r. i pierwszej replikacji końcowego TEST. Starsze pomiary oraz instrukcje niżej mają własne daty i zakres.

## Sceny do pokazu

W edytorze Unity otwórz wybraną scenę w `Assets/Scenes` i kliknij Play. Pliki odtwarzania i mapy przygotuj zgodnie z podlinkowanymi instrukcjami.

- `BusReplayComparisonCity` - GPS i DES dla całego Krakowa na wspólnym zegarze. Koła oznaczają GPS, a romby DES. Liczniki pokazują pozycje dostępne na mapie w bieżącej chwili, także na postoju, bez względu na kadr. GPS liczy identyfikatory pojazdów, a DES symulowane obiegi. [Uruchomienie](UNITY_CITY.md#des-i-porównanie-gps-z-des-dla-całego-miasta) · [Audyt liczników](../results/AUDYT_LICZNIKOW_REPLAY.md)
- `BusReplayDesCity` - osobna scena do odtworzenia całej doby DES. [Uruchomienie](UNITY_CITY.md#des-i-porównanie-gps-z-des-dla-całego-miasta)
- `BusReplayComparison179` - porównanie końcowego GPS i DES na linii 179, bez listy scenariuszy. [Uruchomienie](UNITY_FINAL.md)
- `BusReplayCityIncident` - porównanie przebiegu kontrolnego z zakłóceniem na odcinku Muzeum Narodowe - Jubilat. [Uruchomienie](../results/MAPA_ZAKLOCEN_SIECI.md)
- `BusReplayReserveBus` - porównanie trzech decyzji o wysłaniu rezerwy z Os. Podwawelskiego z licznikiem czasu od odjazdu. [Uruchomienie](../experiments/AUTOBUS_REZERWOWY.md#pokaz-w-unity)
- `BusReplayNowaLinia` - hipotetyczna linia przez Miasteczko Studenckie AGH do TAURON Areny, z wyborem częstotliwości. [Uruchomienie](UNITY_ARENA.md)
- `BusReplayLibertow` - proponowana linia przez Libertów z porównaniem przejazdów przy dwóch zestawach parametrów modelu. Dostępne są kadry całej trasy, Borku Fałęckiego, Libertowa, Korabnik i Czerwonych Maków. [Uruchomienie](UNITY_LIBERTOW.md)

## Sceny pomocnicze i wcześniejsze porównania

- `BusReplay` - podstawowe odtwarzanie bez terenu. [Dane replayu](EXPORT_UNITY.md)
- `BusReplayTerrain` i `BusReplayCity` - odtwarzanie GPS z terenem i warstwami mapy na małym wycinku albo w całym Krakowie. [Wycinek](UNITY_TERRAIN.md) · [Całe miasto](UNITY_CITY.md)
- `BusReplayDes179` - sam DES linii 179. [Dane replayu](EXPORT_UNITY.md)
- `BusReplayComparison179Calibrated` - drugie wejście do końcowego porównania GPS i DES 179 z 9.11. [Dane i uruchomienie](UNITY_FINAL.md)
- `BusReplayMixedFleetDemo` - demonstracja wariantów autobusów i wyposażenia przystanków. [Modele i uruchomienie](UNITY_MODEL_VARIANTS.md)

## Sterowanie

Komponenty prezentacji działają w scenach korzystających z `ReplayApp`.

- W polu **Szukaj przystanku** wpisz nazwę, jej fragment lub ID słupka. Możesz pisać bez polskich znaków. Wyniki pokazują ID przed nazwą, a strzałki przewijają kolejne strony. Kliknięcie wyniku lub Enter przenosi kamerę do słupka i oznacza go na mapie. Wyszukiwarka korzysta z sieci wczytanej w danej scenie.
- Przyciski pod zegarem ustawiają kadr: Miasto, Linia 179, Jubilat i Pętla. Ostatni oznacza Kurdwanów P+R. Punkty nieobecne w sieci sceny nie dostają przycisku; dla sieci jednej innej linii dostępny jest kadr tej linii.
- Kadry powstają z dostępnej geometrii i obszaru mapy. Miasto obejmuje obszar wczytanej paczki, nie pobiera dodatkowych danych poza sceną.
- Kliknij autobus: biała ramka i etykieta pokazują linię, GPS/DES i opóźnienie. Kliknięcie innego pojazdu przenosi zaznaczenie, a pustej mapy je usuwa.
- Turkusowa wstęga pokazuje całą linię wybranego autobusu, z odcinkami obu kierunków i wariantów obecnych w sieci. Nie jest to dokładna trasa pojedynczego kursu ani ślad dotychczasowego przejazdu. Zaznaczenie GPS nie dobiera automatycznie odpowiednika DES.
- Ukrycie warstwy, zmiana scenariusza lub przewinięcie poza zakres dostępnych danych pojazdu usuwa zaznaczenie. Wyjazd poza kadr zachowuje panel szczegółów i podświetlenie całej linii, więc można oglądać jej dalszy przebieg. Etykieta omija panele sterowania; gdy autobus jest za panelem lub poza ekranem, znika jedynie ramka i etykieta przy modelu. Po powrocie do kadru pojawiają się ponownie bez kolejnego kliknięcia.

## Koszt i ograniczenia

Jednocześnie istnieją jedna etykieta, jedna ramka i jedna siatka podświetlonej linii. Tekst jest sprawdzany co 0,2 s i zmieniany dopiero po zmianie wyświetlanej wartości. Geometria linii nie jest budowana w każdej klatce: powstaje po zmianie linii lub terenu przecinającego jej odcinki, maksymalnie po 32 fragmenty w jednej aktualizacji. Podczas aktualizacji terenu poprzednia gotowa siatka pozostaje widoczna do podmiany na nową. Kolejne zdarzenia nie resetują rozpoczętej budowy; są łączone w jedno oczekujące odświeżenie. Zmiana zaznaczonej linii lub usunięcie zaznaczenia ukrywa poprzednią geometrię od razu. Wyłączenie zaznaczenia ukrywa siatkę; kolejne zaznaczenie może ją zastąpić, a jej materiały i siatki są zwalniane przy zniszczeniu komponentu.

Nie dodano etykiet wszystkim pojazdom, cieni ani efektu pełnoekranowego. Przyciski zmieniają kadr od razu; koszt wczytywania szczegółów po dużym skoku kamery zależy nadal od istniejącego systemu kafelków.

## Odtworzenie kontroli

W Unity uruchom EditMode assembly BusReplay.Tests. W Play sprawdź przyciski, zmianę zaznaczenia między GPS i DES, pustą mapę, ukrywanie obu źródeł, przewijanie i zmianę scenariusza. Na zbliżeniu do Jubilatu sprawdź wysokość wstęgi, etykietę i czytelność polskich znaków. W BusReplayCity sprawdź kadr całej mapy oraz wybranie autobusu innej linii niż 179.

Skrypt `tools/unity/benchmark_presentation_controls.csx` wykonuje porównanie A/B przy tym samym czasie i kadrze w aktywnym oknie Unity. Kolejność prób: wyłączone, włączone, włączone, wyłączone. Dla 179 każda próba ma 5 s rozgrzewki i 20 s próbkowania; dla sceny miasta wykonywana jest jedna para z 15 s próbkowania po 5 s rozgrzewki. Raport kontekstu zapisuje fokus okna; próba z utratą fokusu nie jest ważnym porównaniem wydajności. Wyniki są lokalnie w unity/Logs/presentation_20261028/paired i city-paired. Skrypt wymaga sceny z warstwą GPS; nie uruchamiaj drugi raz do istniejącego katalogu wyników.

## Wyniki kontroli 28.10.2026

Wszystkie 190 testów EditMode przeszło. Na żywo sprawdzono kadry i zmianę zaznaczenia, ukrywanie źródeł, przewijanie i ponowne wczytanie scenariusza. W scenie miasta sprawdzono 537 trajektorii i zaznaczenie linii 148. Etykiety i polskie znaki obejrzano na zrzutach obu scen. Niezależny przegląd wskazał kierunek trójkątów, wysokość brzegów wstęgi i kolizję etykiety z UI; po poprawkach regresje przechodzą, a ponowny przegląd nie wskazał blokujących usterek.

Cztery ważne próby w stałym kadrze 179: p95 bez nakładki 17,00-17,07 ms, z nakładką 16,98-17,45 ms; liczba wywołań rysowania wzrosła z 871 do 879. Mediany były zmienne: 13,99-14,14 ms bez i 9,42-13,71 ms z nakładką, dlatego nie deklarujemy przyspieszenia. W jednej parze miasta mediana wyniosła 16,90 -> 16,94 ms, p95 18,22 -> 17,93 ms, a wywołania rysowania 7372 -> 7380. Wszystkie sześć prób miało pełny fokus w zarejestrowanych klatkach kontrolnych. Dla obu scen pauza, czas replayu i rzeczywista pozycja kamery były stałe w porównaniu.

Próby nie pokazują dużego pogorszenia płynności stałego kadru przez nowe oznaczenia. Nie mierzą całego startu, kosztu każdego wyboru linii, poruszania kamery ani wczytywania kafelków. Szczegóły, warunki, sprzęt i SHA kodu: [podsumowanie JSON](../benchmarks/replay_presentation_2026-10-28.json). Surowe logi i zrzuty pozostają lokalnie poza Gitem.

Podczas wczytywania 397 kafelków całego miasta renderer zgłosił pojedyncze ostrzeżenie o wyczerpaniu Graphics Ring Buffer, przed próbami A/B. Nie zmieniano ustawień bufora; krótkie porównanie stałego kadru nie jest potwierdzeniem braku przycięć startu. Końcowa kontrola kompilacji nie wykazała błędów.

## Poprawka migania podczas ładowania

Aktualizacja z 28.10 usuwa wyłączanie renderera przy każdym zdarzeniu zmiany terenu. Dwie regresje odtworzyły problem przed poprawką, a pełny zestaw po poprawce ma 192/192 zaliczone testy. Kontrola w działającej scenie miasta: 400 klatek, 40 wymuszonych aktualizacji i zero wyłączeń nakładki po jej pierwszym pojawieniu się. Zapisane wyżej próby A/B dotyczą wcześniejszej wersji przed tą poprawką; nie wykonywano ponownie całego benchmarku. Limit 32 fragmentów na aktualizację pozostał bez zmian.
