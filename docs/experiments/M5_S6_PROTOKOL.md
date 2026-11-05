# S6 - nowa linia Przybyszewskiego - Miasteczko AGH - Arena

Projekt zaakceptowany 05.11.2026: [specyfikacja](../superpowers/specs/2026-11-05-s6-agh-arena-design.md). Wykonawczy protokół jest rozdzielony na [geometrię i źródła](M5_S6_PROTOKOL.yaml) oraz scenarios.new_line w configs/config.yaml. Efekty S6 są warunkową predykcją modelu, bez indywidualnej kalibracji nowej linii.

## Źródła i plan

Zamrożone migawki treningu m3-a-corridor-v2, oceny m4-evaluation-inputs-v1 i rejestru batch-017 mają literalne SHA w YAML. Weryfikacja sprawdza także pliki wewnątrz migawek, rozdział calib/valid i pochodzenie modeli. Geometria z modalnych wzorców 139/124 dnia 14.10 jest wyborem projektu. Czasy i postoje pochodzą wyłącznie z calib 05/07/09/12/13.10; ocena obejmuje 06/08/14.10.

Po 21 przystanków w obu kierunkach. Przybyszewskiego 7423 i Arena Al. Pokoju 11514 są terminalami; Plac Inwalidów 7426/9916 łączy fragmenty bez dwukrotnego postoju. Same dane historycznego GTFS nie potwierdzają współczesnej dostępności pętli lub legalności nowego połączenia skrętów. Nie używamy numeru istniejącej linii: identyfikator to S6-AGH-ARENA.

Podstawowa oferta: starty z obu końców od 07:00 do 18:45 co 15 min (96 kursów/dzień). Wrażliwość: 10/20 min. Kursy rozpoczęte przed 19:00 kończą pełną trasę. Profile powstają z median wewnątrz dni, potem median między dniami, w dwugodzinnych przedziałach od 07:00. Wyłącznie bezpośrednio kolejne przystanki dawcy tworzą odcinek; brak przystanku nie tworzy skrótu.

Brak komórki zastępujemy medianą istniejących komórek tej samej krawędzi i dawcy. Poza 7-19 używamy skrajnej dostępnej komórki. Brak całej krawędzi lub nieskończony czas blokuje plan. Flagi są w profiles.parquet i profile_flag planu. Postój wybieramy według planowej pory przyjazdu, a jazdę według wynikowej pory odjazdu; to jawna konwencja rozstrzygająca granice przedziałów. Start i koniec nie dodają postoju do czasu kursu.

## Porównanie i koszt

Baseline zachowuje wszystkie oryginalne kursy i bloki. Nowa linia i wzmocnienie otrzymują oddzielną flotę. Minimalny planowy obrót to max(360 s, minimum przenoszonego modelu), wspólny dla siatki. Łączenie wymaga zgodnego stop_id; brak dojazdów między słupkami. Zachłanna liczba bloków nie jest dowodem minimalnej floty.

Alternatywa wzmacnia pełne kursy 139/124 w połowie wybranych przerw w [7,19). Siatka k to brak dodatków albo 1/2/3/4/6/8/12, 64 pary ustawień. Jeden k na linię, osobna numeracja kwalifikowanych przerw w każdym kierunku, wybór indeksów 0,k,2k. Kursy muszą być sąsiednie w kierunku i mieć identyczną pełną sekwencję. Remisy startów rozstrzyga trip_id.

Dobór kosztu odbywa się osobno dla dnia i odstępu S6, bez symulacji. Minimalizujemy bezwzględną różnicę dodatkowych zajętych pojazdogodzin, z ustaloną kolejnością par (najpierw 139, potem 124; brak/1/2/3/4/6/8/12). Koszt obejmuje pełen czas bloku od pierwszego odjazdu do ostatniego przyjazdu, łącznie z przerwami między kursami. Rozbieżność ponad 5% jest jawnie raportowana jako brak dopasowania. Nie wliczamy zajezdni, kosztu kierowców i rezerwy poza blokiem. Pokazujemy też kursy, bloki, szczyt floty, godziny obsługi i przerw.

## Model, losowania i pomiary

Chronologia C1: gamma=0, min_travel_s=1, dotychczasowe parametry oryginalnych linii. Nowa linia używa grupy frequent; wrażliwość przenosi cały lokalny zestaw 139 albo 124. Częstotliwość nie zmienia wybranego zestawu. To jawny transfer, nie walidacja empiryczna nowej linii. Dodanie autobusów przy gamma=0 i osobnej flocie nie wpływa na oryginalne kursy przez korki lub wymianę pojazdów.

Bank oryginalnych losowań powstaje raz na dzień i replikację. Zachowane kursy/zdarzenia mapujemy po identyfikatorach; nowe mają niezależne stabilne strumienie. Wspólny efekt dnia i pole odcinkowe u są współdzielone. Nowe krawędzie dopisujemy bez zmiany oryginalnych seg_id; kontynuacja AR(1) nie zmienia prefiksu. Jeden horyzont obejmuje wszystkie plany danego dnia. Oryginalne trajektorie muszą zgadzać się z baseline do tolerancji numerycznej 1e-6 s.

Relacje OD: Miasteczko 10065-Plac 7426, Plac 7426-Arena 11514, Arena 11514-Plac 9916, Plac 9916-Miasteczko 10064 oraz obie pełne relacje Miasteczko-Arena. Liczą się wszystkie linie obsługujące źródło przed celem. Kohorta odjazdów na źródle obejmuje [7,19), niezależnie od startu terminalowego. Plan i realizacja mają własne czasy. W = sum(h²)/(2 sum(h)) obejmuje tylko pełne odstępy w oknie; raportujemy zakres pokrycia. Brak odstępu oznacza NaN, a CV wymaga dwóch odstępów. Nie przypisujemy W=0 do braku bezpośredniej oferty, nie sumujemy W odcinków w czas podróży z przesiadką. Model nie porównuje pełnej oferty tramwajowej i przesiadkowej.

Smoke ma N=1/dzień i służy kontroli. Full ma N=30/dzień. Efekty są sparowane w obrębie dnia i mają równą wagę trzech dni; 1000 bootstrapów całych replikacji, 95% CI, seed w konfiguracji. Brak wsparcia nie zmienia po cichu wag dni. Wyniki linii opisują opóźnienia względem własnego rozkładu; nie wyznaczają korzyści pasażerskich bez modelu popytu.

## Wykonanie i odtwarzanie

```bash
uv run python -m krakbus.scenarios.new_line_runner --mode audit --output data/processed/scenarios/s6-audit-NEW
uv run python -m krakbus.scenarios.new_line_runner --mode smoke --output data/processed/scenarios/s6-smoke-NEW
uv run python -m krakbus.scenarios.new_line_runner --mode full --smoke-reference data/processed/scenarios/s6-smoke-NEW --output data/processed/scenarios/s6-full-NEW
uv run python -m krakbus.scenarios.new_line_report --output data/processed/scenarios/s6-full-NEW
```

Zastąp NEW nowym identyfikatorem. Przy wznowieniu dodaj --resume i zachowaj zgodne źródła, kod, konfigurację i odnośnik smoke. Kontrola full wymaga zgodnego, ukończonego smoke oraz integralnych partycji. run.json identyfikuje kod, modele, konfigurację, projekt, biblioteki i źródła. Niezmienne partycje przechowują kopie wejść, plany, profile, lineage, zasoby, metryki i audyty realizacji. Przerwany zapis nie oznacza ukończonej partycji.

Nowe dane lub zmieniony model wymagają nowej wersji artefaktu i przeliczenia baseline oraz wariantów. Nie dopisujemy nowego dnia do historycznego wyniku i nie nadpisujemy poprzednich migawek. Brak zgodności źródeł, chronologii lub zachowanych trajektorii blokuje pełne porównanie.
