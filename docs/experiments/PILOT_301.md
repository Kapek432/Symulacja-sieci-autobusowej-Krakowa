# Pilotaż interwencji na linii 301

## Pytanie i dobór próby

Sprawdzamy, czy większy odstęp między kursami tego samego pojazdu czy skrócenie jazdy na problematycznych odcinkach skuteczniej ogranicza spóźnienia 301. Wybór linii i odcinków pochodzi z rankingu GPS na dobach 28-30.10 i 03-04.11.2026. Ocenę wykonujemy na trzech kompletnych dobach roboczych 20.10, 27.10 i 06.11, rozłącznych z tym rankingiem i kalibracją.

## Warianty

- Oryginalne obiegi są dodatkowym punktem odniesienia.
- Kontrola ma te same kursy i godziny, z ponownym przydziałem pojazdów przez istniejący algorytm zgodności terminali. Minimum obrotu jest największym minimum modelowym w objętych obiegach.
- Warianty zapasu zwiększają to wymagane minimum o 2, 5 i 8 min. Algorytm może użyć dodatkowego pojazdu. Dłuższy wymagany odstęp nie gwarantuje identycznego przyrostu każdej rzeczywistej przerwy.
- Usprawnienie skraca modelowy czas jazdy o 10% lub 20% na trzech skierowanych odcinkach o największym medianowym przyroście w rankingu 301. Stosujemy je tylko dla planowych odjazdów z odcinka od 15:00 do 19:00, z zachowaniem minimum jazdy 1 s.
- Wariant łączony stosuje zapas 5 min i skrócenie jazdy o 20%.

Wybór zachowania rozkładu, reguły przydziału i wariantu łączonego jest roboczą decyzją wykonawczą pilotażu. Wszystkie warianty interwencji porównujemy do tej samej kontroli po przydziale obiegów. Różnicę względem oryginalnych obiegów pokazujemy osobno.

## Wspólne warunki i miary

Używamy chronologicznego DES z istniejącym rozszerzonym rejestrem, bez ponownej kalibracji. Parametry, źródła i kod identyfikujemy sumami kontrolnymi. Każda doba ma 30 ziaren. Losowania przenosimy po identyfikatorach kursów i przystanków. Symulujemy całą sieć, zachowując kursy innych linii współdzielących obiegi z 301.

Mierzymy średnie dodatnie spóźnienie, udział przyjazdów ponad 5 min, rzeczywisty czas kursu, zmianę bezwzględnej godziny przyjazdu i udział odjazdów przed rozkładem. Koszt opisują liczba obiegów i planowy czas ich zajęcia w całej sieci. Nie wyceniamy usprawnienia infrastruktury. Wyniki i przedziały sparowanych różnic dotyczą tej konfiguracji i trzech rozkładów, bez modelu popytu.

## Sprawdzenie

Kontrole obejmują tożsamość wariantów zerowych, identyczność godzin rozkładowych wszystkich wariantów, zgodność terminali i wymaganego minimum między kursami, zachowanie losowań, nieujemne czasy jazdy i komplet wyników każdej doby oraz replikacji.
