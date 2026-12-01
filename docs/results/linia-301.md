# Linia 301 - zapas czasu i odstępy między odjazdami

Linię 301 wybraliśmy po przeglądzie pięciu dni roboczych (28-30 października i 3-4 listopada 2026 r.). Miała w tej próbie najwyższe średnie dodatnie spóźnienie, 7 min 51 s. Sprawdziliśmy dwie decyzje rozkładowe: wydłużenie przerw kosztem późniejszego rozkładu i przesunięcie godzin w granicach istniejącego obiegu. Oba eksperymenty używają dziesięciu zwykłych dób TEST i zamrożonego pełnego DES.

## Dodanie zapasu między kursami

Dodaliśmy 2, 5 lub 8 min przerwy przed kwalifikującymi się kursami z planowym początkiem od 15:00 do 19:00. W każdym wariancie przesunęliśmy również późniejsze kursy tego autobusu. Porównanie obejmuje 30 par przebiegów na dobę i wszystkie przyjazdy 301 po pierwszym przystanku.

![Punktualność względem własnego planu i faktyczne godziny przyjazdu](../figures/final-v1/buffer-301.png)

Przy dodaniu 5 min średnie dodatnie spóźnienie względem własnego planu wzrosło ze 110,7 do 111,6 s. Przyjazdy przesunęły się średnio o 271,8 s, a zajętość pojazdów wzrosła o 1,5 godziny na dobę. W badanym wariancie wydłużanie przerw przez przesuwanie całego planu nie poprawiło punktualności, a pasażerowie docierali później. [Tabela wariantów](../benchmarks/final-v1/buffer-301-summary.csv)

## Korekta przy tej samej flocie

Przesuwaliśmy wybrane odjazdy o maksymalnie 2 lub 5 min, zachowując wszystkie kursy, początek i koniec pracy pojazdu oraz minimalną przerwę. Godziny wybrano według regularności w planie, po czym oceniono w DES po 10 wspólnych losowań na dobę. Każde oczekiwanie liczono od tej samej godziny przyjścia na pętlę.

| Dni i kierunek | Średni najdłuższy odstęp w bazie [min] | Po korekcie do 5 min [min] | Zmiana średniego oczekiwania [s] |
| --- | ---: | ---: | ---: |
| Robocze z Nowego Kleparza | 30,3 | 25,4 | -9 |
| Robocze z Niepołomic | 30,2 | 25,4 | +21 |
| Weekend z Nowego Kleparza | 62,2 | 62,2 | 0 |
| Weekend z Niepołomic | 71,0 | 66,1 | -10 |

Korekta wydaje się najbardziej użyteczna dla dwóch weekendowych odjazdów z Niepołomic, gdzie skróciła najdłuższy odstęp i średnie oczekiwanie. W dni robocze z tej pętli skrócenie największej przerwy podniosło średnie oczekiwanie. Przed wdrożeniem warto sprawdzić ważne przesiadki, popyt w konkretnych godzinach i wymagane przerwy kierowców. Zajętość w porównaniu jest miarą pracy taboru w planie.

~~~bash
uv run python -m tools.calibration.run_final_retime_301 \
  --output data/processed/scenarios/retime-301-pilot-v1 --replications 10
~~~

`plans.parquet` zawiera korekty rozkładu, `metrics.parquet` wyniki w DES, a `run.json` źródła, doby i ziarna. [Odtworzenie eksperymentu z dodawaniem zapasu](../model/eksperymenty.md)
