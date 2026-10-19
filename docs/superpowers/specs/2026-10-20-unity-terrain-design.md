# Issue #3: NMT i ortofotomapa w replayu

Cel: fragment rzeczywistego podłoża przy linii 179, zgodny z istniejącym
replayem GPS. Teren i ortofotomapa pochodzą z istniejącego downloadera WCS;
duże wejścia i eksporty pozostają lokalne. DES i GTFS nie zmieniają się.

## Rozwiązanie

Python przelicza rastry EPSG:2180 na istniejący sferyczny układ replayu
(`geo.to_xz`, R=6371000, origin 50.0617/19.9373). Nie wystarcza odjęcie
współrzędnych EPSG:2180: kierunek północy siatki różni się od geograficznego.
NMT i RGB są resamplowane do tego samego lokalnego prostokąta. Eksport zawiera
manifest JSON, wysokości float32 little-endian w metrach bezwzględnych,
maskę poprawności i PNG. Wiersz 0 wysokości jest południowy; PNG ma północ
na górze. Manifest przechowuje georeferencję, źródła/SHA, bbox, datum
PL-EVRF2007-NH, wspólne odniesienie Y i minimum trzy punkty kontrolne.

Unity buduje siatkę terenu z teksturą w runtime. Wybór mesh zamiast komponentu
Terrain pozwala zachować jawne dziury NoData, dokładną zgodność samplera
wysokości z trójkątami i nie wymaga dodawania modułu Terrain do projektu.
Środek i rozmiar tekstury odpowiadają dokładnie granicom siatki; brak lustrzanych
odbić. Jeden sampler służy autobusom, drogom, znacznikom i etykietom przystanków.
Lokalne Y = wysokość NMT - height_origin_m; wysokość połowy aktualnego modelu
autobusu dodawana jest dopiero do położenia środka bryły. Próbka w dziurze
NoData jest niewidoczna, zamiast udawać zmierzoną wysokość. Poza wycinkiem
pozostaje płaski widok sieci.

Osobna scena `BusReplayTerrain` korzysta z tego samego ReplayApp, z włączonym
ładowaniem lokalnego manifestu terenu. Dotychczasowa scena pozostaje działającym
demo bez pobierania rastrów. Brak/uszkodzenie plików lub niezgodny origin daje
czytelny komunikat. Wycinek omija mosty; dokumentacja wskazuje konieczność
osobnych danych o nawierzchni przy późniejszym rozszerzeniu. Nie sugerujemy,
że NMT opisuje nawierzchnię mostów.

## Weryfikacja

Testy Python: georeferencja, odwzorowanie zgodne z geo.to_xz, orientacja RGB,
wysokości, mozaika, NoData, wadliwe CRS i parametry, pochodzenie danych.
Testy Unity: walidacja manifestu i długości danych, brzegi siatki,
interpolacja zgodna z trójkątami, dziury, wspólne Y autobusu/znacznika,
brakujące pliki. Testy regresji istniejącego replayu.

Realne demo: mały odcinek 179, trzy punkty kontrolne w geometrii wejściowej
i Unity, ruch oraz pauza/przewijanie, bliski/daleki widok i zrzut.
Dokumentacja zawiera bbox, komendy odtworzenia i ograniczenia pokrycia.

## Decyzje wykonawcze

Użytkownik upoważnił do wszystkich przygotowań i realizacji #3, następnie
push/PR oraz oznaczenie do review. Wykonanie w bieżącym checkout na branchu
`feature/3-unity-terrain-ortho`, ponieważ z niego działa otwarty edytor Unity.
Zastana zmiana ProjectAuditorSettings.asset pozostaje poza zadaniem.
