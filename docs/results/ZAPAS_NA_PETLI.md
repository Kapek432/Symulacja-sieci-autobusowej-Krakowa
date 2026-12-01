# Zapas na pętli i opóźnienie kolejnego kursu

> **Aktualizacja 11.11.2026.** Część DES przeliczono po ponownym dopasowaniu z czekaniem do rozkładowego początku każdego kursu. Zestaw par GPS i sposób ich wyboru pozostały takie same. [Pochodzenie oceny korytarza](../benchmarks/scheduled-refit-corridor.json).

Próba obejmuje 6, 8 i 14 października 2026 r. Parę tworzą sąsiednie kursy z tego samego obiegu GTFS, dla których odtworzone z GPS zdarzenia końca i początku kursu mają zgodny identyfikator pojazdu. Planowana przerwa to czas od rozkładowego przyjazdu na koniec pierwszego kursu do rozkładowego odjazdu drugiego. Raportujemy udział par, w których drugi kurs ruszył co najmniej 120 s po czasie. Każda para w danej grupie ma taką samą wagę.

## Obserwacje w sieci

Nad słupkami podajemy odsetek następnych odjazdów opóźnionych o co najmniej 2 min, z dokładnością do 0,1 punktu procentowego. Tabela pod wykresem podaje całkowitą liczbę par w każdej grupie. Kolory rozróżniają opóźnienie poprzedniego przyjazdu.

![Opóźnienia odjazdu według przerwy i opóźnienia poprzedniego przyjazdu](../figures/loop-propagation/zapas-gps.png)

W 16 289 parach kolejny kurs należał do jednej ze 152 linii. Liczebności dla poszczególnych dób wyniosły 5329, 5468 i 5492 pary. Gdy autobus przyjechał od 5 do mniej niż 10 min po czasie, kolejny odjazd był spóźniony w 26,2% par z przerwą od 5 do mniej niż 10 min (158/603), a w 3,9% par z przerwą co najmniej 15 min (79/2023). Różnica wyniosła 22,3 punktu procentowego. Dobowe odsetki w tych grupach mieściły się odpowiednio w zakresach 21,2-30,7% i 2,7-5,2%. Zakresy pokazują zmienność w trzech obserwowanych dobach.

Linia 704 występowała w 3,4% wszystkich par, ale w 527 z 1129 par z planowaną przerwą poniżej 5 min. Dlatego sprawdziliśmy osobno, jak silnie ta linia wpływa na odsetki dla najkrótszych przerw. Po usunięciu 549 par z linią 704 na którymkolwiek końcu zostało 15 740 par. W obu grupach użytych do porównania 26,2% i 3,9% liczebności i wyniki się utrzymały. Linia 704 wpływała głównie na wynik dla przerw poniżej 5 min. Wśród par z tak krótką przerwą i opóźnieniem przyjazdu poniżej 5 min odsetek spóźnionych odjazdów spadł z 50,3% (465/925) do 31,1% (177/570).

## Porównanie z DES na korytarzu

![Porównanie GPS i obu wariantów DES dla tych samych par kursów](../figures/loop-propagation/scheduled-start-v2/zapas-gps-des.png)

Na liniach 124, 144, 169, 173, 174 i 179 porównaliśmy 1074 wspólne pary, w których GPS wskazywał opóźnienie pierwszego przyjazdu co najmniej 5 min. Dla każdego z dwóch wariantów DES użyliśmy dziesięciu replikacji z tymi samymi ziarnami. Najpierw liczyliśmy odsetek w każdej replikacji, potem średnią, minimum i maksimum. W wariancie z rozciętymi obiegami każdy kurs rozpoczyna nowy łańcuch.

- **Przerwa poniżej 15 min (362 pary).** GPS 28,7%, pełny DES 18,0% (13,3-24,6% między replikacjami), DES z rozciętymi obiegami 3,0% (2,5-3,9%).
- **Przerwa co najmniej 15 min (712 par).** GPS 7,2%, pełny DES 8,9% (6,6-11,4%), DES z rozciętymi obiegami 6,5% (4,9-7,9%).

W każdej z trzech dób uwzględnienie obiegów przybliżało wynik do GPS w grupie z krótszymi przerwami. W tej grupie pełny DES wciąż zaniżał odsetek spóźnionych odjazdów o 18,7 punktu procentowego. Dobór par według przyjazdu w GPS pozwala porównać te same kursy, a każdy wariant DES wyznacza własne czasy przyjazdu. Rozbieżność obejmuje więc także błąd symulowanego przyjazdu. Grupy różnią się składem linii i pór dnia, a rozkład przerw pochodzi z obserwowanego planu. Wyniki opisują trzy doby i dostępne pary, przy których udało się odtworzyć oba zdarzenia GPS.

## Odtworzenie

```sh
uv run python tools/reports/render_loop_propagation.py
```

Skrypt odczytuje istniejące partycje z `data/processed/validation`, sprawdza ich manifesty i wypisuje liczebności, wyniki według dób oraz czułość na wyłączenie linii 704. Wejścia to `m4-city-reviewed-v1/partitions/blocks/loops.parquet`, `m4-city-reviewed-v1/partitions/audit/plan.parquet` i `m4-weekend-reviewed-v1/partitions/compare/loops.parquet`. Ziarna replikacji to 404, 505, 606, 707, 808, 909, 1010, 1111, 1212 i 1313. [Dokumentacja walidacji](WYNIKI_WALIDACJI_KORYTARZA.md)

Odtworzenie nowego porównania: `uv run python tools/reports/render_loop_propagation.py --des-run data/processed/scheduled-start-refit-v1/corridor-evaluation-v1 --output docs/figures/loop-propagation/scheduled-start-v2`. Przy krótkiej przerwie DES nadal zaniża odsetek spóźnionych startów, ale zachowanie obiegów przybliża wynik do GPS. Przy przerwie co najmniej 15 min pełny DES przekracza obserwowany odsetek; korzyść z obiegów zależy więc od grupy przerw. Zakresy między replikacjami nie są przedziałami ufności dla GPS.
