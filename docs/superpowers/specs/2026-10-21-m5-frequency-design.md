# M5 S3 — częstotliwość i spójne obiegi

Data: 2026-10-21. Zakres: issue #31. Status: specyfikacja zaakceptowana przez użytkownika; nie potwierdza implementacji ani ukończenia eksperymentów. Plan wykonania: [S3 — częstotliwość](../plans/2026-10-22-m5-frequency.md).

## Cel i zweryfikowany punkt startowy

Zmierzyć wpływ dodawania i usuwania kursów na opóźnienia, błędy odstępów, przybliżone oczekiwanie pasażerów oraz zasoby rozkładowe, z poprawną przebudową powiązań pojazdów. Korzystamy z zamrożonych modeli i infrastruktury M5 po PR #56; nie kalibrujemy modelu na wynikach scenariusza.

Na rozkładzie dnia calib 05.10.2026 linia 179 ma 246 kursów, po 123 w każdym kierunku, dwa wzorce sekwencji przystanków i 15 bloków. Wszystkie kursy tych bloków należą do 179; nie ma ujemnych przerw. Minimalna przerwa w tych blokach to 360 s. To uzasadnia wybór 179 na pierwszy eksperyment, ale nie zwalnia implementacji z obsługi bloków międzyliniowych w testach.

## Warianty podejścia

Rekomendowane jest kontrolowane dodawanie/usuwanie kursów oraz deterministyczna odbudowa dotkniętych obiegów, z dodatkowym porównaniem wpływu samej odbudowy. Zachowuje to niezmienione kursy i pozwala jawnie mierzyć koszt floty według ustalonego algorytmu.

Klonowanie lub usuwanie całych bloków byłoby prostsze, ale dawałoby trudniejszą do kontrolowania zmianę odstępów i ingerowało w inne linie w blokach mieszanych. Pełna optymalizacja rozkładu i floty byłaby osobnym większym zadaniem, wymagającym dodatkowych danych o przejazdach technicznych, zajezdniach i pracy kierowców. S3 nie realizuje takiej optymalizacji.

## Interwencja w rozkład

Linia podlegająca interwencji: 179, oba kierunki, odjazdy w oknie 05:00–23:00 czasu usługi GTFS. Kolejność i fazę wyboru ustalamy przed odczytaniem wyników. Grupujemy kursy według linii, kierunku i pełnej sekwencji przystanków, aby nie mieszać skróconych i pełnych tras.

- Wariant rzadszy: usunąć co czwarty kurs wewnętrzny grupy; zachować skrajne kursy okna. Usunięty kurs znika z sieci i wszystkich powiązań, nie tylko z tabeli zdarzeń.
- Wariant częstszy: wstawić kurs w połowie co czwartej kwalifikowanej przerwy między odjazdami tego samego wzorca w oknie. Geometrię i czasy między przystankami kopiujemy z wcześniejszego kursu, przesuwając wszystkie czasy o ten sam odstęp. Nowy kurs dostaje osobny stabilny identyfikator i zapis pochodzenia.
- Raportować rzeczywiście osiągniętą zmianę liczby kursów i odstępów. Określenie „około ±25%” nie zastępuje rzeczywistych liczebności; zachowanie skrajnych kursów i kwalifikacja przerw mogą zmienić proporcje.

Pozostałe kursy zachowują identyfikatory, przystanki i rozkładowe czasy. Walidacja odrzuca ujemne czasy odcinków, duplikaty kluczy, nieobsługiwany wzorzec i niewykonalne okno. Nie przesuwamy pojedynczego odjazdu bez odpowiadającego przesunięcia reszty kursu.

## Odbudowa obiegów i kontrola jej wpływu

Dotknięty zbiór obejmuje wszystkie kursy z oryginalnych bloków zawierających zmienianą linię, także kursy innych linii. Zbiór wyznaczamy z oryginalnej sieci przed usunięciem kursów i stosujemy we wszystkich wariantach przebudowy. Linie tego zbioru muszą mieścić się w zakresie symulacji; w przeciwnym razie audyt wymaga jawnego rozszerzenia zakresu zamiast cichego pominięcia części obiegu.

Odbudowa jest deterministycznym przydziałem chronologicznie uporządkowanych kursów do syntetycznych pojazdów. Pojazd można ponownie wykorzystać, jeśli poprzedni kurs kończy się na przystanku startowym następnego i pozostaje co najmniej 360 s na obrót. Wybieramy spośród zgodnych pojazdów ten najpóźniej gotowy, z deterministycznym rozstrzyganiem remisów. Gdy brak zgodnego pojazdu, powstaje nowy blok. Nie zakładamy przejazdu technicznego między różnymi przystankami. Reguła 360 s jest jawnym założeniem operacyjnym opartym na minimum sprawdzonego rozkładu calib, nie nowo dopasowanym parametrem modelu.

Przeliczamy `block_key`, `blk_idx`, `prev_trip`, `layover_in_s`, kolejność kursów, `row_start` i `n_rows`. Każdy zmodyfikowany blok musi mieć monotoniczną chronologię, wymagany obrót i zgodność końca ze startem. Kurs nie może mieć nieistniejącego poprzednika, a dwa kursy tego samego pojazdu nie mogą się nakładać. Bloki spoza dotkniętego zbioru pozostają niezmienione.

Cztery główne warianty to oryginalny GTFS (`baseline`), niezmieniony rozkład z odbudowanymi obiegami (`reblock_control`), rzadszy rozkład z odbudowanymi obiegami oraz częstszy rozkład z odbudowanymi obiegami. Główne porównanie częstotliwości dotyczy dwóch ostatnich wobec `reblock_control`; osobno raportujemy efekt kontroli przebudowy wobec oryginalnego GTFS i całkowite zmiany względem GTFS. Nie nazywamy kontroli przebudowy kontrolą tożsamości, jeśli zmieniła obiegi.

## Wspólne losowania przy zmienionej topologii

Ten sam seed przy ponownym `draw_noise` na sieci o innym rozmiarze nie zapewnia CRN. S3 wymaga mapowania losowań według tożsamości kursu i zdarzenia. Zachowane kursy współdzielą `delta` i `eta` według oryginalnego `trip_id` oraz `stop_sequence`, niezależnie od kolejności wierszy. Usunięte kursy nie zużywają ponownie strumienia innych kursów.

Nowe kursy mają osobne, stabilnie kluczowane strumienie; nie kopiują indywidualnego szumu kursu wzorcowego. Wspólny efekt dnia i procesy `u` pozostają zgodne dla tych samych skierowanych odcinków i okien. Nowy czas odjazdu może świadomie trafić do innego okna `u`. Bank calib nadal obsługuje rzeczywistą granicę zakresu; nie korzystamy z obserwacji ocenianego dnia.

Pierwsza wersja utrzymuje interwencję wewnątrz dostępnego horyzontu bazowej sieci i siatki `u`. Przekroczenie tego horyzontu jest odrzucane w audycie zamiast tworzyć niejawny proces losowy. Mapowanie zachowuje rozkłady lokalnych parametrów po rozstrzygnięciu rejestru.

## Metryki, zasoby i artefakty

Każdy wariant ma własny zapisany plan. Metryki odstępów, sigma_e, pętli i W odnoszą się do jego rozkładu; zdarzenia dodane lub usunięte nie są traktowane jako brakujące predykcje na kluczach baseline. Porównujemy sparowane skalary dnia/replikacji, nie pozornie identyczne listy zdarzeń. Linie niezmieniane mają osobną ocenę, aby pokazać ewentualny wpływ przez bloki.

Raportujemy liczbę kursów, rzeczywiste odstępy, liczbę syntetycznych bloków, szczytowe zapotrzebowanie rozkładowe oraz sumę rozkładowych czasów kursów i okresów zajęcia pojazdów. Liczba bloków wynika z ustalonego algorytmu; nie jest dowodem minimalnej floty. Nie wyliczamy kosztu finansowego, zapotrzebowania na kierowców ani wykonalności pracy zajezdni.

Główne miary efektu: mediana/p90 opóźnienia, sigma_e i W, z 95% CI Monte Carlo z bootstrapu całych sparowanych replikacji oraz równymi wagami dni. Parametry dryfu, szumu i obsługi pozostają zamrożone. Bez modelu popytu i pojemności nie twierdzimy, że zmiana częstotliwości przewiduje nowe zapełnienie lub czas wymiany pasażerów; gamma=0 nie modeluje sprzężenia korków i liczby autobusów.

Archiwizujemy YAML, plany wariantów, mapę pochodzenia kursów, audyt bloków i zasobów, zasady CRN, fingerprinty, zdarzenia i tabele efektów. S1/S2 zachowują dotychczasowe domyślne zachowanie. Wznowienie sprawdza kompletną tożsamość wariantów i planów.

## Eksperymenty i weryfikacja

Najpierw smoke, potem co najmniej 30 replikacji na każdy z dni 06/08/14.10.2026. Główny zakres to istniejący korytarz sześciu linii z interwencją na 179; szerszy wariant 27 linii wykonujemy, jeśli pomiar smoke potwierdzi rozsądny koszt. Nie wybieramy wersji algorytmu, seedów ani fazy dodawania/usuwania po wynikach.

Testy obejmują usunięcie środkowego kursu, nowy kurs w obu kierunkach, bloki mieszane, kolizje i brak zgodnego terminala, przekroczenie doby/horyzontu, brak mutacji oryginalnej sieci, poprawność wskaźników tablic, deterministyczny audyt oraz CRN przy zmianie liczby i kolejności zdarzeń. Kontrola niezmienionej sieci musi dawać zgodne losowania i wyniki; samo przeplanowanie obiegów może zmienić trajektorie i jest mierzone osobno. Sprawdzamy także wznowienie, metryki na różnych planach i dotychczasowe testy S1/S2.

Po rzeczywistych uruchomieniach zapisujemy wyniki i ograniczenia w `docs/results/WYNIKI_M5.md`, aktualizujemy checklistę S3 i dopisujemy własny wpis dziennika. Nie zmieniamy historycznych wpisów, `TEMAT.md`, danych treningowych ani lokalnego materiału Unity. Commit i publikacja wymagają osobnego polecenia użytkownika.
