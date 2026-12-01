# Wrażliwość sieci na wielkość zakłócenia

> **Aktualizacja 11.11.2026.** Wszystkie 1620 porównań ponowiono po nowym dopasowaniu DES i wprowadzeniu czekania na początku kursu. Daty, odcinki, dawki i ziarna pozostały takie same.

Sprawdziliśmy, jak po dodaniu czasu jazdy na jednym odcinku zmieniają się liczba opóźnionych kolejnych kursów i czas ostatniego skutku. Porównaliśmy też dwa sposoby wskazywania podatnych odcinków na podstawie rozkładu. Punktem wyjścia był [eksperyment z 6 listopada](MAPA_ZAKLOCEN_SIECI.md), z którego wzięliśmy sześć skierowanych odcinków.

## Dobór i przebieg

Z pięciu kompletnych dni roboczych użytych wcześniej do walidacji sieci wybraliśmy trzy najnowsze, dla których każdy z sześciu odcinków obsługiwały co najmniej dwie linie w oknie 16:30-17:00. Warunek spełniły 30 października, 3 i 4 listopada 2026 r. Zestaw wejść, odcinki, dawki, ziarna i miary ustaliliśmy przed symulacją. Wszystkie trzy doby miały na sześciu odcinkach odpowiednio 35, 24, 24, 14, 14 i 13 planowych przejazdów. Dodatkowo sprawdziliśmy zgodność rozkładowych godzin przyjazdu ze wszystkimi 419 284 obserwacjami, które przeszły kontrolę jakości w tych dobach. [Protokół](../../configs/experiments/scheduled-start-v2/disruption-sensitivity.json)

Osobno dla każdego odcinka dodaliśmy 2, 5 lub 10 min do czasu jazdy kursów z planowym odjazdem na tym odcinku w badanym oknie. W każdej dobie wykonaliśmy 30 powtórzeń. Dla danego ziarna każdy scenariusz miał wspólny przebieg bez zakłócenia, te same losowania i ten sam rozkład. Daje to 54 kombinacje doby, odcinka i dawki oraz 1620 porównań z kontrolą.

Kurs uznaliśmy za dotknięty, jeśli co najmniej jeden przyjazd nastąpił co najmniej 60 s później niż w kontroli. Za pośrednio dotknięty uznaliśmy taki kurs spoza grupy z dodanym czasem jazdy. Druga miara to czas od 17:00 do ostatniego przyjazdu spełniającego próg, także w kursach dotkniętych bezpośrednio. Jeśli wszystkie przekroczenia wystąpiły do 17:00, miara wynosi 0. Jeżeli efekt nadal występuje na końcu bloku, jego dalszy przebieg wykracza poza model. Przedziały dla średnich wyznaczyliśmy z 5000 losowań całych ziaren w obrębie doby.

## Jak działają rankingi

- **Liczba przejazdów.** Odcinek jest wyżej, jeśli w oknie obsługuje więcej planowych przejazdów.
- **Zapas w obiegach.** Każde wystąpienie zakłócenia dodaje zadaną liczbę sekund. Przed następnym kursem tego samego pojazdu od skumulowanego opóźnienia odejmujemy zaplanowaną przerwę, z dolną granicą zero. Ujemną przerwę traktujemy jako brak zapasu. Liczymy kursy spoza bezpośredniej ekspozycji, do których przechodzi co najmniej 60 s. Przybliżenie opiera się wyłącznie na planie. Pomija wahania czasu jazdy i dodatkowe minima obrotu używane w DES.

Dla każdej doby i dawki porównaliśmy oba rankingi z rankingiem średniej liczby pośrednio dotkniętych kursów w DES. Miarą zgodności jest korelacja rang Spearmana dla sześciu odcinków. Remisy otrzymują średnią rangę. Porównanie ocenia zgodność z tym wariantem DES na wybranych odcinkach, bez obserwacji skutków rzeczywistego incydentu.

## Wyniki

![Liczba kursów dotkniętych pośrednio i czas ostatniego skutku dla trzech wielkości zakłócenia](../figures/network-experiments/scheduled-refit-sensitivity.png)

- **Wielkość zakłócenia.** Na odcinku Muzeum Narodowe - Jubilat 30 października średnia liczba pośrednio dotkniętych kursów wyniosła 8,6 przy 2 min (95% przedział bootstrapowy 7,9-9,3), 11,1 przy 5 min (10,3-11,9) i 17,0 przy 10 min (16,2-17,9).
- **Lokalizacja.** Przy 5 min odcinki Rondo Grunwaldzkie - Konopnickiej i Plac Inwalidów - AGH / UR miały po 24 planowe przejazdy w oknie. Pierwszy miał średnio 13,2-13,8 kursu dotkniętego pośrednio na powtórzenie, a drugi 2,3-2,4. Przy dawkach 5 i 10 min Rondo Grunwaldzkie miało najwyższą średnią we wszystkich trzech dobach; przy 2 min pierwsze było Muzeum Narodowe - Jubilat.
- **Doba i długość skutków.** Przy 10 min na odcinku Góra Borkowska - Borek Fałęcki ostatni istotnie opóźniony przyjazd występował średnio 230 min po 17:00 w rozkładzie z 30 października i 129 min w rozkładach listopadowych. Wyniki dla 3 i 4 listopada były identyczne w każdej replikacji. Te dni mają te same czasy przystankowe i powiązania kursów oraz wspólne ziarna. Trzy daty obejmują więc dwa różne układy czasów i obiegów.
- **Trafność rankingów.** Dla 2 i 5 min wskaźnik zapasu przypisał wszystkim odcinkom zero, podczas gdy DES pokazał skutki pośrednie w każdej lokalizacji. Korelacja rang dla stałej oceny jest nieokreślona. Ranking liczby przejazdów osiągnął wtedy od 0,35 do 0,53. Przy 10 min korelacja wskaźnika zapasu wyniosła 0,88 wobec 0,26 dla liczby przejazdów 30 października i 0,94 wobec 0,38 w obu dobach listopadowych. Lepsza zgodność dotyczy więc największego zakłócenia w tej próbie, a nie wszystkich dawek.

[Wyniki liczbowe dla wszystkich 54 kombinacji](../benchmarks/scheduled-refit-sensitivity.json)

## Odtworzenie

Potrzebne są trzy archiwa GTFS z protokołu w `data/raw_A/static` i rejestr `data/processed/scheduled-start-refit-v1/routes/registries/batch-051`. Skrypt weryfikuje skróty plików, sprawdza ekspozycję, a wyniki zapisuje w osobnej partycji dla każdej doby i ziarna. Ponowne wywołanie weryfikuje i pomija ukończone partycje.

```sh
for day in 2026-10-30 2026-11-03 2026-11-04; do
  uv run python tools/network_experiments/disruption_sensitivity.py \
    --static data/raw_A/static \
    --registry data/processed/scheduled-start-refit-v1/routes/registries/batch-051 \
    --protocol configs/experiments/scheduled-start-v2/disruption-sensitivity.json \
    --out data/processed/scheduled-start-refit-v1/disruption-sensitivity-v1 --day "$day" || exit 1
done
uv run python tools/reports/render_disruption_sensitivity.py \
  --protocol configs/experiments/scheduled-start-v2/disruption-sensitivity.json \
  --results data/processed/scheduled-start-refit-v1/disruption-sensitivity-v1 \
  --summary docs/benchmarks/scheduled-refit-sensitivity.json \
  --figure docs/figures/network-experiments/scheduled-refit-sensitivity.png
```
