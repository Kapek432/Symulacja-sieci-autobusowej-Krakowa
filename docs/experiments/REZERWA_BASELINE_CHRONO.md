# M5 #33 - chronologiczny baseline sieci, rewizja C1

Cel tej rewizji to ocena baseline, nie pełny skan progu. Powodem są ujemne czasy jazdy i niewykonalne przejścia kursów w [historycznym smoke](../results/REZERWA_SMOKE.md). Wariant historyczny pozostaje zapisany. Nowy kontekst nie zastępuje rejestru i nie jest nową kalibracją.

## Wybory przed pomiarem

Te same zamrożone migawki calib i oceny, modele batch-017 i dni 06/08/14.10.2026. Wszystkie SHA oraz lista źródeł są w [protokole historycznym](REZERWA_PROTOKOL.yaml). Dwa zakresy: city aktywne per dzień i dokładnie network27. Modelowe pochodzenie route/group pozostaje jawne; obserwacje valid nie sterują symulacją. Gamma=0, brak dodatkowego szoku, mnożnik zapasu wyłącznie x1. Seedy: pierwsze trzy replikacje istniejącej listy replication_seeds(408,30), pochodne dnia jak w M5. To test inżynierski N=3 na dzień, nie docelowe N=30 i nie podstawa wnioskowania o skuteczności.

Parametry dryfu, rozkładów eta, delta, efektu dnia, u i minimum obrotu pochodzą niezmienione z historycznego rejestru. Jedyną zmianą modelu odcinka jest min_travel_s=1 s: przyrost spełnia travel_s+increment>=1 s. To ograniczenie czasu jazdy, nie minimalnego opóźnienia. Zachowujemy pełne rozkładowe postoje. Nie dopasowujemy ponownie parametrów ani nie wybieramy minimum po korzystniejszych efektach.

## Dostępność pojazdu

Przy oryginalnym rozkładzie reguła pętli wyznacza opóźnienie kolejnego odjazdu `d_dep=max(d_end+l_min-L,delta)`. Pierwszy przyjazd ma shift `d_first=max(d_dep, A_previous_terminal - scheduled_first_arrival)`. Wtedy zachowany jest planowy postój początkowy, pierwszy przyjazd nie poprzedza pojazdu, a odjazd jest co najmniej l_min po terminalnym przyjeździe poprzednika. Postój na pierwszym przystanku większy niż l_min może dodatkowo przesunąć odjazd; nie usuwamy go, aby odtworzyć wynik legacy. Kurs bez poprzednika zaczyna z delta. Ucięty poprzednik używa końca wylosowanego z calib, z takim samym ograniczeniem dostępności; brak końca pozostawia jawny fallback delta, bez gwarancji nieznanej historii.

Wektorowy kernel baseline ma być zgodny z silnikiem operational przy wyłączonych interwencjach i tym samym kontrakcie starts. Testy obejmują także dodatni postój początkowy i ujemne losowe przyrosty. Odrzucamy sztucznie pomnożone layover_in_s niezgodne z rzeczywistą różnicą start_s poprzednika/end_s następcy w rozkładzie. Nie stosujemy tego kernela do pierwotnej siatki mnożników.

## Pomiary i warunki przejścia

W każdej replikacji i dniu: zero ujemnych rzeczywistych odcinków, zero nałożeń wybranych kursów, zero naruszeń minimum obrotu oraz komplet kluczy planu. Minimum jazdy oceniamy z tolerancją numeryczną 1 mikrosekundy. Zapisujemy liczbę i udział aktywnych ograniczeń jazdy oraz zmianę opóźnień względem historycznego baseline przy identycznych losowaniach. Dla jednej rzeczywistej realizacji city porównujemy tablice do operational, a nie tylko do własnej implementacji.

Dla każdej linii, dnia i replikacji zapisujemy medianę i p90 opóźnień przyjazdu historycznego, chronologicznego i obserwowanego, na wspólnych kluczach dobrych obserwacji w oknie planowych przyjazdów [05:00,23:00). Zapisujemy liczebności i pokrycie; poniżej 30 par wynik rozkładowy ma NaN. Miarami opisowymi są luki median/p90 względem obserwacji, nie błąd przewidywania trajektorii konkretnego autobusu. Trzy replikacje nie służą estymacji naukowego CI ani dowodzeniu poprawy modelu. Wyniki pokazujemy osobno dla modeli lokalnych i grupowych, nie wybieramy linii po mniejszym błędzie. Fizyczna poprawność nie dowodzi zgodności z danymi.

Po pomiarze zapisujemy ocenę zmiany rozkładu i potrzebę ponownej kalibracji/oceny. Nie promujemy nowego kontekstu do aktywnego rejestru. Jeśli odchylenia od danych są duże, kolejny krok to diagnoza i ewentualna kalibracja wyłącznie na calib, z oddzielną walidacją i zachowaniem historycznych prognoz. Nie wybieramy parametrów na podstawie valid.

## Zapas pozostaje osobną decyzją

W nieruchomym rozkładzie czas między końcem poprzednika a odjazdem następcy jest ustalony. Zastąpienie L przez m*L w równaniu nie tworzy dodatkowego fizycznego czasu. Dla m>1 może naruszać dostępność pojazdu i minimum obrotu, a dla m<1 wymusza dodatkowe oczekiwanie. Obcięcie wyniku do granicy fizycznej zmieniłoby znaczenie siatki i mogłoby sztucznie wypłaszczyć korzyść większego zapasu. Dlatego po C1 potrzebny jest osobny wybór: przebudowa rozkładu/obiegów z rzeczywistym zapasem albo jawnie warunkowa analiza reguły pochłaniania, odróżniona od wykonalnej oferty. Pierwotnego pełnego #33 nie uruchamiamy automatycznie po samym wyzerowaniu liczby ujemnych jazd.
