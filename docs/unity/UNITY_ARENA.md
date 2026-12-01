# Pokaz hipotetycznej linii S6 w Unity

Scena `Assets/Scenes/BusReplayNowaLinia.unity` pokazuje trasę Przybyszewskiego - Miasteczko Studenckie AGH - TAURON Arena Kraków w obu kierunkach. Dostępne są takty 15 i 20 min. Autobusy odtwarzają zdarzenia modelu chronologicznego, a postoje wynikają z czasów przyjazdów i odjazdów. Słupki i pojazdy to modele umowne. Niebieskie odcinki wymagają dodatkowej weryfikacji geometrii lub przejazdu według audytu. Cała linia ma status hipotetyczny, również na pozostałych odcinkach. [Audyt ulic i terminali #82](../audits/ARENA_ULICE_I_KONCOWKI.md).

## Uruchomienie

1. Dane aktualnego pokazu pochodzą z data/processed/scheduled-start-refit-v1/new-line-full-v1. Do eksportu użyj zachowanej kopii runtime, aby zachować dokładną wersję kodu tego przebiegu: `PYTHONPATH=data/processed/scheduled-start-refit-v1/new-line-runtime/src uv run python data/processed/scheduled-start-refit-v1/new-line-runtime/tools/unity/export_arena_demo.py --frozen data/processed/scheduled-start-refit-v1/new-line-full-v1 --street data/processed/scenarios/s6-street-final-20261105-v1 --output unity/Assets/StreamingAssets/data/s6_hypothetical`. Eksporter sprawdza kod, biblioteki, trajektorie i plan względem zamrożonego wyniku. [Aktualne wyniki i pochodzenie](../results/ARENA_NOWA_LINIA.md).
2. W tym samym projekcie Unity przygotuj pełną paczkę `StreamingAssets/data/city_krakow`. Możesz użyć istniejącej paczki z innego worktree. Opcjonalną paczkę `buildings_krakow` przygotuj lub skopiuj razem z odpowiadającą jej wersją mapy. [Teren, ortofotomapa i warstwy OSM](UNITY_CITY.md), [budynki LoD1](UNITY_BUILDINGS.md).
3. Otwórz `BusReplayNowaLinia` i kliknij **Play**. Początkowy kadr obejmuje linię. Po załadowaniu mapy użyj przycisków **Cała trasa**, **Miasteczko AGH** i **Arena**. Przełącznik **Mapa OSM** zmienia widok między stylizowaną mapą i ortofotomapą.
4. Wybierz drugi takt i kliknij **Zmień**, aby przełączyć przebieg w tej samej godzinie. Z końca dłuższej symulacji przewiń do czasu wspólnego dla obu wariantów. Zatrzymaj zegar i kliknij autobus, aby wyświetlić dane pojazdu. Rozmiar wizualny autobusu można zmienić przyciskiem skali.

Do odtworzenia na świeżym klonie potrzebne są lokalne migawki wejść modelu i sieci z protokołu eksperymentu, zamrożony wynik `scheduled-start-refit-v1/new-line-full-v1` i jego kopia `new-line-runtime`, audyt ulic `s6-street-final-20261105-v1` oraz paczka mapy `city_krakow`. Eksport i paczki są przechowywane lokalnie poza Gitem. [Protokół eksperymentu](../experiments/ARENA_PROTOKOL.md) · [Odtworzenie audytu ulic](../audits/ARENA_ULICE_I_KONCOWKI.md#przekazanie-geometrii-i-stan-odbioru).

Dla każdego taktu obok trajektorii JSONL powstają pliki `s6_<takt_w_s>_plan_trips.csv` i `s6_<takt_w_s>_plan_stops.csv`. Pierwszy zawiera kursy, ich kolejność i przerwy w obiegu. Drugi zapisuje przystanki oraz planowe czasy przyjazdu i odjazdu w sekundach od początku doby GTFS. `block_key` jest identyfikatorem pojazdu w trajektorii. Metadane replayu zawierają SHA-256 obu plików. Eksporter porównuje też kod i wersje bibliotek z manifestem zamrożonego przebiegu.

## Co oznacza kolor niebieski

Pomarańczowy oznacza zwykły przebieg trasy, a niebieski wskazuje odcinki z uwagą w audycie geometrii. Oba kolory obowiązują na mapie OSM i na ortofotomapie. Audyt obejmuje trzy rodzaje kontroli: zgodność toru przejazdu z kierunkowością dróg, położenie właściwego słupka względem toru jazdy oraz dopasowanie wymiarów i obwiedni skrętu wybranego autobusu do miejsca.

- **Spadochroniarzy - Akacjowa.** W scenie pokazano korektę przebiegu na rondzie Pilotów/Ułanów, zgodną z kierunkiem łuków w historycznym OSM. Przed oceną przejazdu trzeba sprawdzić oznakowanie i tor skrętu wybranego pojazdu. Dodatkowe wskazanie kierunkowości występuje też między Pilotów a Rondem Młyńskim oraz na wyjeździe z rejonu Dworca.
- **Dworzec Główny Wschód.** W kierunku powrotnym historyczny kod 82 leży przy inwentaryzowanym 01 i około 41 m od łamanej dawcy. Komunikat MPK wskazywał 02. Potrzebne jest potwierdzenie, który słupek obowiązywał w badanym okresie i którędy autobus do niego dojeżdżał oraz wyjeżdżał.
- **Wymiary pojazdu.** Flagi są z wcześniejszego przeglądu danych ulicznych. Na potrzeby projektu przyjęto, zgodnie z decyzją użytkownika, że tunel i masa na Warszawskiej są akceptowalne. Osobną kontrolą przed rzeczywistym uruchomieniem pozostają obwiednia skrętu konkretnego autobusu oraz miejsce postoju na końcach trasy.

## Dane i weryfikacja

- Dzień 14.10.2026, replikacja 0, seed `89370521`, wiązka `frequent`, wariant `chronological-v1`. Eksporter sprawdza integralność migawek, ponawia DES i porównuje statystyki linii oraz audyt chronologii z tabelami zamrożonej replikacji. W oryginalnej części sieci maksymalna różnica opóźnień względem referencji wynosi 0 s.
- Wariant 15 min ma 96 kursów i 7 pojazdów, a wariant 20 min ma 72 kursy i 6 pojazdów. Oba eksporty przeszły bez brakujących odcinków, przystanków i odrzuconych kursów. Graf ma 40 słupków i 40 skierowanych odcinków, z czego 9 ma oznaczenie do weryfikacji.
- Metadane każdego eksportu zawierają SHA przebiegu S6, geometrii i pliku JSONL. Użyto geometrii `s6-street-v2-audit` z SHA `b5344d93a3e19968b9d4716321bd076453b37a62c87fc0f37281371497954970`. Kształt trasy służy do odtwarzania pozycji. Czasy jazdy pochodzą z zamrożonego S6.
- Pokrycie mapy zweryfikowano po 7 788 próbkach przystanków i geometrii w odstępach do 4 m. Dla 15 kafelków sprawdzono wysokość NMT i SHA 129 plików terenu, ortofotomapy i warstw miasta. Próbkowanie potwierdza pokrycie powierzchnią NMT, a osobne poziomy jezdni w tunelach i na obiektach nie były przedmiotem tej kontroli.
- W Unity 6000.6.6f1 sprawdzono uruchomienie sceny, pokaz obu wariantów i powrót 15 → 20 → 15 min z zachowaniem godziny i pauzy. Zweryfikowano 40 słupków, niebieskie oznaczenia oraz przełączenie na ortofotomapę. Przeszły 232 testy EditMode, 892 testy Python i kontrole Ruff.

[Widok całej linii](../figures/arena-unity/widok-trasy.jpg) · [Ortofotomapa przy Miasteczku AGH](../figures/arena-unity/miasteczko-ortofoto.jpg).

Przy takcie co 15 min plan nowej linii zajmuje 82,39 pojazdogodziny dziennie, a odpowiadające mu wzmocnienie 139/124 zajmuje 82,86. Przy co 20 min wartości wynoszą 69,95 i 71,06. Czasy podróży pasażerskich, dojścia i przesiadki opisano w osobnym porównaniu. [Koszt nowej oferty i wzmocnienia](../results/ARENA_NOWA_LINIA.md#koszt-nowej-oferty-i-kontroli) · [Wyniki #83](../audits/ARENA_PODROZE_WYNIKI.md).
