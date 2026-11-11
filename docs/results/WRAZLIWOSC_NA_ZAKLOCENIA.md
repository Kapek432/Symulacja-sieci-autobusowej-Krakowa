# Wrażliwość sieci na wielkość zakłócenia

> **Wyniki historyczne DES - trwa przeliczenie.** Liczby z symulacji w tym raporcie powstały przed ujednoliceniem czekania na początku kursu i ponownym dopasowaniem. Nie są jeszcze oceną nowego modelu. Części oparte wyłącznie na GPS lub rozkładzie pozostają niezależne od tej poprawki. [Zakres i stan przeliczeń](PRZELICZENIE_STARTOW_DES.md).

Sprawdziliśmy, jak po dodaniu czasu jazdy na jednym odcinku zmieniają się liczba opóźnionych kolejnych kursów i czas ostatniego skutku. Porównaliśmy też dwa sposoby wskazywania podatnych odcinków na podstawie rozkładu. Punktem wyjścia był [eksperyment z 6 listopada](M6_MAPA_ZAKLOCEN.md), z którego wzięliśmy sześć skierowanych odcinków.

## Dobór i przebieg

Z pięciu kompletnych dni roboczych użytych wcześniej do walidacji sieci wybraliśmy trzy najnowsze, dla których każdy z sześciu odcinków obsługiwały co najmniej dwie linie w oknie 16:30-17:00. Warunek spełniły 30 października, 3 i 4 listopada 2026 r. Zestaw wejść, odcinki, dawki, ziarna i miary ustaliliśmy przed symulacją. Wszystkie trzy doby miały na sześciu odcinkach odpowiednio 35, 24, 24, 14, 14 i 13 planowych przejazdów. Dodatkowo sprawdziliśmy zgodność rozkładowych godzin przyjazdu ze wszystkimi 419 284 obserwacjami, które przeszły kontrolę jakości w tych dobach. [Protokół](../../configs/experiments/m6_20261107/disruption-sensitivity.json)

Osobno dla każdego odcinka dodaliśmy 2, 5 lub 10 min do czasu jazdy kursów z planowym odjazdem na tym odcinku w badanym oknie. W każdej dobie wykonaliśmy 30 powtórzeń. Dla danego ziarna każdy scenariusz miał wspólny przebieg bez zakłócenia, te same losowania i ten sam rozkład. Daje to 54 kombinacje doby, odcinka i dawki oraz 1620 porównań z kontrolą.

Kurs uznaliśmy za dotknięty, jeśli co najmniej jeden przyjazd nastąpił co najmniej 60 s później niż w kontroli. Za pośrednio dotknięty uznaliśmy taki kurs spoza grupy z dodanym czasem jazdy. Druga miara to czas od 17:00 do ostatniego przyjazdu spełniającego próg, także w kursach dotkniętych bezpośrednio. Jeśli wszystkie przekroczenia wystąpiły do 17:00, miara wynosi 0. Jeżeli efekt nadal występuje na końcu bloku, jego dalszy przebieg wykracza poza model. Przedziały dla średnich wyznaczyliśmy z 5000 losowań całych ziaren w obrębie doby.

## Jak działają rankingi

- **Liczba przejazdów.** Odcinek jest wyżej, jeśli w oknie obsługuje więcej planowych przejazdów.
- **Zapas w obiegach.** Każde wystąpienie zakłócenia dodaje zadaną liczbę sekund. Przed następnym kursem tego samego pojazdu od skumulowanego opóźnienia odejmujemy zaplanowaną przerwę, z dolną granicą zero. Ujemną przerwę traktujemy jako brak zapasu. Liczymy kursy spoza bezpośredniej ekspozycji, do których przechodzi co najmniej 60 s. Przybliżenie opiera się wyłącznie na planie. Pomija wahania czasu jazdy i dodatkowe minima obrotu używane w DES.

Dla każdej doby i dawki porównaliśmy oba rankingi z rankingiem średniej liczby pośrednio dotkniętych kursów w DES. Miarą zgodności jest korelacja rang Spearmana dla sześciu odcinków. Remisy otrzymują średnią rangę. Porównanie ocenia zgodność z tym wariantem DES na wybranych odcinkach, bez obserwacji skutków rzeczywistego incydentu.

## Wyniki

![Liczba kursów dotkniętych pośrednio i czas ostatniego skutku dla trzech wielkości zakłócenia](../figures/m6/disruption-sensitivity.png)

- **Wielkość zakłócenia.** Na odcinku Muzeum Narodowe - Jubilat 30 października średnia liczba pośrednio dotkniętych kursów wyniosła 8,9 przy 2 min (95% przedział bootstrapowy 8,1-9,6), 13,3 przy 5 min (12,5-14,0) i 21,0 przy 10 min (20,3-21,6).
- **Lokalizacja.** Przy 5 min oba odcinki Rondo Grunwaldzkie - Konopnickiej i Plac Inwalidów - AGH / UR miały po 24 przejazdy w oknie. Pierwszy miał średnio 10,6-11,1 kursu dotkniętego pośrednio na powtórzenie w badanych dobach, drugi 4,4-4,5. Muzeum Narodowe - Jubilat miało najwyższą średnią przy 2 i 5 min we wszystkich dobach. Przy 10 min 30 października średnie dla tego odcinka i odcinka Rondo Grunwaldzkie - Konopnickiej były niemal równe (20,97 i 21,03).
- **Doba i długość skutków.** Przy 10 min na odcinku Góra Borkowska - Borek Fałęcki ostatni istotnie opóźniony przyjazd występował średnio 264 min po 17:00 w rozkładzie z 30 października i 130 min w rozkładach listopadowych. Wyniki dla 3 i 4 listopada były identyczne w każdej replikacji. Te dwa dni miały te same czasy przystankowe i powiązania kursów oraz wspólne ziarna. Trzy daty obejmują więc dwa różne układy czasów i obiegów.
- **Trafność rankingów.** Dla 2 i 5 min wskaźnik zapasu przypisał wszystkim odcinkom zero, podczas gdy DES pokazał skutki pośrednie w każdej lokalizacji. Korelacja rang dla stałej oceny pozostaje nieokreślona. Ranking liczby przejazdów osiągnął wtedy 0,59. Przy 10 min korelacja dla wskaźnika zapasu wyniosła 0,64 wobec 0,50 dla liczby przejazdów 30 października i 0,70 wobec 0,59 w obu dobach listopadowych. Przewaga wskaźnika zapasu dotyczy więc największego zakłócenia w tej próbie.

[Wyniki liczbowe dla wszystkich 54 kombinacji](../benchmarks/disruption-sensitivity.json)

## Odtworzenie

Potrzebne są trzy archiwa GTFS z protokołu w `data/raw_A/static` i rejestr `data/processed/m6-20261107-v1/scaleout-remaining-v1/registry`. Skrypt weryfikuje skróty plików, sprawdza ekspozycję, a wyniki zapisuje w osobnej partycji dla każdej doby i ziarna. Ponowne wywołanie weryfikuje i pomija ukończone partycje.

```sh
for day in 2026-10-30 2026-11-03 2026-11-04; do
  uv run python tools/m6/disruption_sensitivity.py \
    --static data/raw_A/static \
    --registry data/processed/m6-20261107-v1/scaleout-remaining-v1/registry \
    --protocol configs/experiments/m6_20261107/disruption-sensitivity.json \
    --out data/processed/m6-20261107-v1/disruption-sensitivity-v1 --day "$day" || exit 1
done
uv run python tools/reports/render_disruption_sensitivity.py \
  --protocol configs/experiments/m6_20261107/disruption-sensitivity.json \
  --results data/processed/m6-20261107-v1/disruption-sensitivity-v1 \
  --summary docs/benchmarks/disruption-sensitivity.json \
  --figure docs/figures/m6/disruption-sensitivity.png
```
