# M3 E — warianty interakcji na słupku

Kontynuacja zaakceptowanego M3 E. Nie zmieniamy równań legacy M2 ani wyników aktywnych badań. Nowy moduł sim/interactions.py przechowuje jawny InteractionPolicy i wariant SimPy; istniejące ModelParams/Noise pozostają bez zmian.

## Reguły

- gamma_scope route: poprzedni inny pojazd tej samej linii/kierunku na słupku; stop: poprzedni inny pojazd dowolnej linii wybranego zakresu. Pojazd to block_key, nie trip_id.
- Zdarzenia przetwarzane według zegara SimPy. Dziedziczymy aproksymację M2: nominalny czas kolejnego przystanku może być wcześniejszy niż bieżący zegar po dużym ujemnym przyroście. Do interakcji używamy bieżącego zegara i wcześniejszych rezerwacji; nie czytamy przyszłych przyjazdów. Licznik takich korekt i największa korekta są w metadanych. Nie wprowadzamy nieuzgodnionego obcięcia szumu/zmiany fizyki gamma=0 w trakcie M3.
- gamma dodaje składnik błędu odstępu do przyrostu następnego odcinka, jak w M2. gamma=0 i brak blokowania dają te same opóźnienia co legacy, także przy dużych ujemnych szokach.
- Opcjonalne blokowanie dotyczy odjazdu z wewnętrznego przystanku. Dodatkowy postój = gain × max(0, ostatni zarezerwowany odjazd innego pojazdu + clearance_window − bieżący przyjazd). Rezerwacja jest stanem kolejki ustalonym przez wcześniejsze zdarzenie, nie przyszłą obserwacją. Gain∈[0, 1], gamma_scope niezależne od zakresu kolejki (kolejka na słupku).
- clearance_window jest przybliżeniem minimalnego odstępu obsługi/zwolnienia słupka, nie pełnym modelem ruchu i obsługi pasażerów. Wariant danych ma medianę dodatniego postoju 20 s (Q25/Q75: 10/21 s); użyć 20 s jako jawnej propozycji z danych, niezależnie od wyniku dopasowania wariantów. Analiza danych przy gap≤30 s pozostaje osobnym, wcześniej ustalonym kontrastem.
- Zapisywać osobno arrival_delay i departure_delay; kolejka wydłuża dep_ts i przenosi się na kolejne przystanki. Oryginalne S obs/sim nadal liczone tą samą funkcją. Pętle używają tej samej reguły M2; blokowania nie dodajemy na końcowych przystankach.
- Wariant gamma=0, gain=0 może korzystać z fast. Każdy aktywny składnik interakcji wymaga SimPy. Interakcje w wybranym zakresie odnoszą się do autobusów tego zakresu, a nie niewidocznego ruchu całego miasta.

## Testy i analiza

1. RED/GREEN: zerowe sprzężenie zgodne z legacy/fast, wpływ między liniami tylko w stop, brak samosprzężenia pojazdu, kolejka zwiększa odjazd i późniejszy przyjazd, brak przyszłych przyjazdów, walidacja parametrów.
2. Dwa zakresy gamma>0 oraz gamma=0 na tych samych danych/seeds i frozen objective. Najpierw jawnie warunkowe porównanie przy stałych pozostałych parametrach; nie nazywać go profilem z reoptymalizacją nuisance.
3. Raport wyników zawiera te ograniczenia, pomiar korekt zegara i różnicę między asocjacjami FE a parametrem modelu. Dalszy fit nuisance wymagany, jeśli warunkowe porównanie wskazuje poprawę; brak poprawy warunkowej nie dowodzi gamma=0.
