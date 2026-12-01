# Próba techniczna zakłócenia przy różnych długościach przerw

## Zamrożony zakres przed przebiegiem

Kontynuacja [audytu przerw w obiegach](REZERWA_PLAN_ODJAZDOW.md). Używamy wszystkich ośmiu mnożników i trzech dni z historycznego YAML, obu zakresów city/network27 i trzech odcinków źródłowych 194/494/179. Każdy wariant planu ma baseline A=0 oraz szok A=300 s w tym samym fizycznym oknie [07:00,07:30), na tej samej skierowanej parze przystanków. Nie wybieramy mnożników po korzystnej zmianie opóźnień. Jedna replikacja dziennie: pierwszy seed z replication_seeds(408,30), a nie osobna lista wygenerowana dla N=1. To diagnostyka inżynierska, bez CI, estymacji progu i wnioskowania o empirycznej skuteczności.

Logicznie 288 realizacji: 3 dni * 2 zakresy * 3 źródła * 8 mnożników * 2 amplitudy. Transformacja dotyczy pełnej sieci przed wyborem zakresu, identyczne klucze i kolejność we wszystkich wariantach. Parametry rejestru bez refitu, gamma=0, min_travel_s=1 s. Audyt rozkładów, przebieg przy pierwotnym rozkładzie i tę próbę zapisujemy w osobnych katalogach.

## Parowanie i czas

Dla każdego dnia losujemy jeden Noise na planie mającym największy horyzont odjazdów spośród wszystkich ośmiu wariantów. Daje to wspólne delta/eta według identyfikatorów oraz jedno pole u obejmujące cały wymagany horyzont. Nie losujemy nowego u dla każdego mnożnika. Nowe planowe godziny sterują dryfem i odczytem u. Pole jest wspólne w obrębie tego zamrożonego projektu; zmiana horyzontu projektu wymaga nowej tożsamości i ponownego losowania wszystkich par.

W city i network27 stosujemy te same losowania i plan wspólnych kursów. Bankowe opóźnienia uciętych poprzedników pochodzą wyłącznie z calib i pozostają opóźnieniami względem nowego planu poprzednika. To warunkowe założenie przenoszenia rozkładu reszt, nie nowe obserwacje po przebudowie oferty. Chronologiczny brzeg wymusza dostępność pojazdu i minimum obrotu. Odcinek szoku jest wyznaczony raz w geometrii; ekspozycję rozpoznajemy osobno w każdym nowym planie.

## Metryki i ekspozycja

Kohorta metryk pozostaje zamrożona według oryginalnych planowych przyjazdów [07:00,23:00), także gdy nowy czas wychodzi poza to okno. Symulujemy całą dobę planu, również godziny GTFS ponad 24 h. Shock = opóźnienie wariantu A=300 minus własny baseline A=0 przy tym samym m. Reserve_clock = rzeczywisty przyjazd baseline danego m minus rzeczywisty przyjazd planu kontrolnego z m=1; Total_clock analogicznie obejmuje szok. Kontrasty clock zawierają przesunięcie planu i mogą być ujemne. Nie nazywamy ich poprawą punktualności. Plan kontrolny z m=1 wydłuża przerwy krótsze od wymaganego minimum.

Progi przyrostu 10/30/60 s, główny 30 s. Zapisujemy zasięg kursów/linii, część bezpośrednią, potomków w wybranym grafie i pozostałe kursy, średni/maksymalny przyrost oraz mianownik oryginalnej kohorty. Ekspozycja ma zapisane konkretne trip_id, stop_sequence i nowe dep_s, liczbę zdarzeń i kursów trafionych w całym zakresie, liczbę trafionych w oryginalnej kohorcie, dawkę nominalną A*liczba zdarzeń oraz dopływ/odpływ kluczy ekspozycji względem planu kontrolnego z m=1. Dawka nominalna jest sumą dodanych sekund do odczytów u, nie sumą opóźnień kursów po ograniczeniu jazdy. Brak ekspozycji jest poprawnym wynikiem: zero efektu szoku, bez przerywania i bez interpretowania go jako dobrego wygaszania.

## Kontrole przejścia

Każda realizacja musi mieć komplet skończonych wybranych zdarzeń, minimum czasu jazdy 1 s, zero nakładań i minimum obrotu. Efekt dodatniego szoku względem własnego baseline nieujemny z tolerancją 1 mikrosekundy. Poza bezpośrednio trafionymi kursami i ich potomkami w wybranym grafie efekt wynosi zero. Jawne przejście przez apply_shocks z A=0 daje dokładnie baseline. Bezpośrednia ekspozycja z tabeli musi odpowiadać komórkom u, które rzeczywiście czyta nowy rozkład.

Zapisujemy wszystkie metryki, diagnostykę i ekspozycje z SHA; pełne zdarzenia tylko m=1, A=0/300, pierwszego źródła i pierwszego dnia w obu zakresach. Przed badaniem z 30 replikacjami sprawdzamy kolejność zdarzeń, liczbę kursów trafionych i koszt planu. Jedna replikacja służy sprawdzeniu obliczeń.
