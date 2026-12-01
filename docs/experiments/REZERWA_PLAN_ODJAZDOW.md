# Zapas czasu między kursami w tych samych obiegach

## Pytanie i zakres

Czy zwiększenie rzeczywistej rezerwy między kursami ogranicza propagację szoku i jaki ma koszt rozkładowy? Stała liczba kursów i obiegów, te same identyfikatory, przystanki, czasy jazdy, postoje i kolejność w obiegach. Zmieniają się godziny kursów i długość obsługi. To eksperyment warunkowy, nie gotowa oferta dla pasażerów: nie modeluje dojazdów technicznych, zmian kierowców, pojemności zajezdni ani zgodności przestrzennej końców obiegów.

Przygotowujemy i sprawdzamy rozkłady dla trzech zamrożonych dni i ośmiu mnożników zapasu. Ten audyt sprawdza wykonalność planu i koszt taboru przed uruchomieniem symulacji zakłóceń.

## Reguła przed pomiarem

Dla następcy j: L_j = oryginalny odjazd j - oryginalny końcowy przyjazd poprzednika, P_j = planowy postój początkowy, F_j = max(P_j, l_min_j), R_j = max(0, L_j-F_j). Nowa rzeczywista przerwa to L'_j = F_j + m*R_j. Mnożnik działa na rezerwę ponad minimum, a nie na niezbędny obrót. Kursy bez poprzednika zachowują plan. Kolejne kursy przesuwamy w całości tak, aby odjazd j = nowy koniec poprzednika + L'_j. Dzięki F_j >= P_j pierwszy przyjazd nie poprzedza planowego końca poprzednika. Model nie dodaje jawnego przejazdu między różnymi terminalami.

Plan kontrolny przy m=1 normalizuje wyłącznie przerwy L_j<F_j i przenosi to przesunięcie na dalsze kursy. Oryginalny GTFS oraz przebieg z zachowaniem pierwotnego rozkładu stanowią odrębne punkty odniesienia. Efekt rezerwy mierzymy względem tej kontroli; koszt normalizacji pokazujemy osobno względem GTFS. m<1 może przyspieszać kursy względem GTFS, dlatego nie interpretujemy tego jako jednoczesnego zachowania oferty. Interwencja obejmuje całą sieć przed wyborem city/network27, aby wspólny kurs miał identyczny nowy plan w obu zakresach.

## Audyt wykonalności i kosztu

Zapisujemy osobno każdy dzień i mnożnik: liczbę kursów i obiegów, liczbę normalizowanych przerw, sumę zmiany przerw, sumę zmiany długości obiegów w godzinach, medianę/p90/maksimum bezwzględnego przesunięcia odjazdu, najpóźniejszy odjazd w sekundach doby GTFS (także ponad 24 h), liczbę kursów przekraczających granicę 23:00 oraz wchodzących/wychodzących z oryginalnego okna 07:00-07:30. Zmiana długości obiegu jest przybliżeniem planowych godzin pojazdu od pierwszego do ostatniego zdarzenia, nie kosztem zatrudnienia ani potrzebną flotą. Liczba obiegów jest stała z konstrukcji, nie dowodzi wystarczalności floty przy powtarzaniu rozkładu następnego dnia.

Kontrole automatyczne: wszystkie klucze i kolejność bez zmian, oryginał niemutowany, pełne postoje i czasy odcinków zachowane, przerwy zgodne z nowymi zdarzeniami, minimum obrotu zachowane, zerowe nakładanie planowych kursów, koszt czasu obiegów równy sumie zmian przerw. Każdy wariant zapisuje tabelę przesunięć i kosztów obiegów, SHA źródeł i kodu. Przy niechronologicznym wejściu wewnątrz kursu lub niespójnych poprzednikach odmawiamy transformacji.

## Kontrakt następnego etapu

Wyniki symulacji zakłóceń zapisujemy oddzielnie od audytu rozkładów. Bazowe delta/eta muszą być wspólne według zachowanych kursów/zdarzeń; pole u losujemy raz na wspólny maksymalny horyzont wszystkich wariantów, bez zmiany strumienia przy kolejnych mnożnikach. Dryf i u indeksujemy nowymi planowymi godzinami, więc wynik obejmuje również zmianę pory jazdy. Nie zamrażamy po cichu pory dnia z GTFS.

Szok infrastruktury pozostaje w fizycznym oknie 07:00-07:30 na tej samej parze przystanków; bezpośrednio trafione kursy mogą zmienić się po przesunięciu planu. Raport musi podać ich liczbę, dawkę i brak ekspozycji oraz oddzielić efekt zmiany ekspozycji od wygaszania. Do opisu propagacji potrzebna będzie dodatkowa analiza stałego zbioru kursów źródłowych, jawnie oznaczona jako inny eksperyment. Mianownik i kohorta porównania pozostają zamrożone na kluczach oryginalnego planu [07:00,23:00), także gdy zdarzenie wariantu wychodzi poza to okno; symulacja nie ucina jego dalszej historii. Każdy mnożnik ma własny baseline A=0, a wpływ samego planu jest osobnym kontrastem względem planu kontrolnego z m=1.

Przed 30 replikacjami wykonujemy [sparowaną próbę techniczną z zakłóceniem](REZERWA_PROBA_TECHNICZNA.md), sprawdzamy kolejność zdarzeń, warunki brzegowe i skalę przesunięć. Parametry zapasu, minimum jazdy i rejestr dopasowań ustalamy przed odczytaniem wyników.
