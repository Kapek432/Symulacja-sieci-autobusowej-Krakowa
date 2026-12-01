# Porównanie przerw przy tych samych zakłóceniach

## Pytanie przed pomiarem

Chcemy sprawdzić, ile opóźnienia pochłania zapas między kursami tego samego autobusu. W [próbie zakłócenia w stałym oknie](REZERWA_PROBA_TECHNICZNA.md) przesunięcie godzin mogło zmienić listę kursów trafionych i ich tło losowe. W tym porównaniu dodajemy opóźnienie tym samym kursom na tych samych odcinkach i zachowujemy tło losowe po przesunięciu godzin.

Plan i osiem mnożników zapasu pochodzą z [audytu przerw w obiegach](REZERWA_PLAN_ODJAZDOW.md). Stałe korzenie obiegów, jazda i postoje, nowy rzeczywisty plan; kontrola m=1 normalizuje za krótkie przerwy. Te same trzy zamrożone dni, zakresy city/network27, odcinki kotwic 194/494/179 i parametry rejestru, bez refitu. Gamma=0 i minimum jazdy 1 s. Replikacje: pierwsze trzy seedy z replication_seeds(408,30), pochodne dnia jak poprzednio. N=3/dzień jest diagnostyką, bez naukowych CI, wyznaczenia progu i automatycznego N=30. Logicznie 864 realizacje (3 dni * 3 replikacje * 2 zakresy * 3 źródła * 8 mnożników * A=0/300).

## Co zamrażamy

Dla każdego dnia i odcinka wybieramy klucze (trip_id, stop_sequence) eksponowane w planie kontrolnym z mnożnikiem m=1 w oknie [07:00,07:30). Ten pełny zbiór wybieramy przed zakresem city/network27 i bez używania opóźnień lub obserwacji valid. Każdy wariant otrzymuje dokładnie +300 s przyrostu na tych samych odcinkach tych samych kursów, bez ponownego filtrowania po nowej godzinie. Zapisujemy oryginalny czas kontroli i nowy czas zdarzenia, również gdy wychodzi z okna.

Dla dnia i replikacji losujemy jeden Noise na maksymalnym horyzoncie wszystkich wariantów. Przyrost bazowy drift*t/60 + efekt dnia + u + eta wyznaczamy wyłącznie w kontroli m=1 i zachowujemy w tej samej kolejności zdarzeń we wszystkich planach. W kernelu realizujemy to korektą eta o różnicę przyrostów kontroli i nowego planu, przy niezmienionych delta i u. Korekta nie jest nowym dopasowaniem eta; to techniczny sposób zadania zamrożonych wymuszeń. Przed symulacją weryfikujemy zgodność przyrostów przed i po ograniczeniu minimum jazdy. Szok dodajemy do eta wyłącznie na zamrożonych kluczach, dzięki czemu nie trafia innych autobusów dzielących nowe okno u.

Nominalna dawka i dawka po ograniczeniu minimalnej jazdy muszą być identyczne między mnożnikami, choć ograniczenie może częściowo pochłonąć nominalne 300 s. Resztkowe delta i bankowe końce uciętych poprzedników są wspólne; bank pozostaje rozkładem opóźnień wobec nowego planu. Model pomija zmiany kierowców, przejazdy techniczne i flotę kolejnej doby. Zmiany rozkładu nadal przesuwają odjazdy i zmieniają czas pracy pojazdów.

## Porównania i kontrole

Shock = wariant A=300 minus własny wariant A=0 przy tym samym m. Kohorta i jej mianownik pochodzą z oryginalnych planowych przyjazdów [07:00,23:00), niezależnie od nowego czasu. Zapisujemy progi 10/30/60 s (główny 30), bezpośrednie i pośrednie dotknięte kursy, zasięg linii i przyrosty. Nie porównujemy samego opóźnienia względem dwóch różnych rozkładów jako poprawy godzin przyjazdu. Wszystkie metryki pochodzą z pełnej symulacji doby, także poza 24 h GTFS.

Kontrole: komplet kluczy i skończonych wyników, tożsamość A=0, nieujemność efektu dodatniego szoku, zero poza źródłami/potomkami w wybranym grafie, minimum jazdy 1 s, minimum obrotu, brak nakładań, dostępność bankowych poprzedników. Pierwszy dzień/replikację i źródło 194 przy m=1 porównujemy do zdarzeń zapisanych w próbie zakłócenia w stałym oknie, obu zakresów i amplitud, z tolerancją 1 mikrosekundy. Referencja: run SHA 9d7d7c25baf49644b3f4ea8e13cbef0ed2b173c5d8e6510a7e6113c16cbcaeea, katalog `data/processed/scenarios/m5-reserve-shock-c2-smoke-v1`. Dla m=1 oba badania mają ten sam plan, wymuszenia i źródła. Dla pozostałych mnożników to porównanie zachowuje kursy źródłowe mimo przesunięcia ich godzin.

Wyniki agregujemy opisowo po trzech replikacjach, zachowując dni i zakresy osobno. Nie wybieramy siatki ani parametrów po korzystnym efekcie. Nie zakładamy monotoniczności zasięgu przed pomiarem. [Porównanie różnych długości zakłócenia](REZERWA_SKAN_ZAKLOCEN.md) rozszerza badanie do 30 replikacji, większej liczby dawek i przedziałów dla sparowanych porównań.
