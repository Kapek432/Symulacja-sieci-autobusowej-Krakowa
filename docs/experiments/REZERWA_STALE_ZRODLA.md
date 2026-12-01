# M5 #33 - stałe zdarzenia źródłowe i przyrosty, C3

## Pytanie przed pomiarem

Izolujemy wpływ rzeczywistej rezerwy w zachowanych obiegach. Poprzedni [smoke infrastrukturalny C2](../results/REZERWA_PROBA_TECHNICZNA.md) zmieniał zbiór ekspozycji, porę jazdy i odczyty pola u. C3 jest osobnym eksperymentem warunkowym: zakłócenie podróżuje z wybranym kursem, a przyrosty tła nie zmieniają się po przesunięciu godzin. Nie jest symulacją tej samej przeszkody drogowej trwającej stale 07:00-07:30.

Plan i wszystkie osiem mnożników rezerwy jak w [C2](REZERWA_PLAN_ODJAZDOW.md). Stałe korzenie obiegów, jazda i postoje, nowy rzeczywisty plan; kontrola m=1 normalizuje za krótkie przerwy. Te same trzy zamrożone dni, zakresy city/network27, odcinki kotwic 194/494/179 i parametry rejestru, bez refitu. Gamma=0 i minimum jazdy 1 s. Replikacje: pierwsze trzy seedy z replication_seeds(408,30), pochodne dnia jak poprzednio. N=3/dzień jest diagnostyką, bez naukowych CI, wyznaczenia progu i automatycznego N=30. Logicznie 864 realizacje (3 dni * 3 replikacje * 2 zakresy * 3 źródła * 8 mnożników * A=0/300).

## Co zamrażamy

Dla każdego dnia i odcinka wybieramy klucze (trip_id, stop_sequence) eksponowane w kontroli C2 m=1 w oknie [07:00,07:30). Ten pełny zbiór wybieramy przed zakresem city/network27 i bez używania opóźnień lub obserwacji valid. Każdy wariant otrzymuje dokładnie +300 s przyrostu na tych samych odcinkach tych samych kursów, bez ponownego filtrowania po nowej godzinie. Zapisujemy oryginalny czas kontroli i nowy czas zdarzenia, również gdy wychodzi z okna.

Dla dnia i replikacji losujemy jeden Noise na maksymalnym horyzoncie wszystkich wariantów. Przyrost bazowy drift*t/60 + efekt dnia + u + eta wyznaczamy wyłącznie w kontroli m=1 i zachowujemy w tej samej kolejności zdarzeń we wszystkich planach. W kernelu realizujemy to korektą eta o różnicę przyrostów kontroli i nowego planu, przy niezmienionych delta i u. Korekta nie jest nowym dopasowaniem eta; to techniczny sposób zadania zamrożonych wymuszeń. Przed symulacją weryfikujemy zgodność przyrostów przed i po ograniczeniu minimum jazdy. Szok dodajemy do eta wyłącznie na zamrożonych kluczach, dzięki czemu nie trafia innych autobusów dzielących nowe okno u.

Nominalna dawka i dawka po ograniczeniu minimalnej jazdy muszą być identyczne między mnożnikami, choć ograniczenie może częściowo pochłonąć nominalne 300 s. Resztkowe delta i bankowe końce uciętych poprzedników są wspólne; bank pozostaje rozkładem opóźnień wobec nowego planu. C3 nie modeluje zmian kierowców, przejazdów technicznych ani floty kolejnej doby. Koszt i duże przesunięcia oferty C2 nadal obowiązują.

## Porównania i kontrole

Shock = wariant A=300 minus własny wariant A=0 przy tym samym m. Kohorta i jej mianownik pochodzą z oryginalnych planowych przyjazdów [07:00,23:00), niezależnie od nowego czasu. Zapisujemy progi 10/30/60 s (główny 30), bezpośrednie i pośrednie dotknięte kursy, zasięg linii i przyrosty. Nie porównujemy samego opóźnienia względem dwóch różnych rozkładów jako poprawy godzin przyjazdu. Wszystkie metryki pochodzą z pełnej symulacji doby, także poza 24 h GTFS.

Kontrole: komplet kluczy i skończonych wyników, tożsamość A=0, nieujemność efektu dodatniego szoku, zero poza źródłami/potomkami w wybranym grafie, minimum jazdy 1 s, minimum obrotu, brak nakładań, dostępność bankowych poprzedników. Pierwszy dzień/replikację i źródło 194 przy m=1 porównujemy do zapisanych zdarzeń fizycznego smoke C2, obu zakresów i amplitud, z tolerancją 1 mikrosekundy. Referencja: run SHA 9d7d7c25baf49644b3f4ea8e13cbef0ed2b173c5d8e6510a7e6113c16cbcaeea, katalog data/processed/scenarios/m5-reserve-shock-c2-smoke-v1. Wariant m=1 ma ten sam plan, wymuszenia i zbiór źródeł co referencja; pozostałe mnożniki C3 mają inną interpretację niż C2.

Wyniki agregujemy opisowo po trzech replikacjach, zachowując dni i zakresy osobno. Nie wybieramy siatki ani parametrów po korzystnym efekcie. Nie zakładamy monotoniczności zasięgu przed pomiarem. Kolejny etap #33 wymaga zamrożenia docelowego pytania i pełnego N=30 z szerszą siatką amplitud oraz sparowaną niepewnością; C3 nie promuje modelu do aktywnego rejestru.
