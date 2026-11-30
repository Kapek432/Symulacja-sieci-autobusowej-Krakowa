# Przenoszenie opóźnienia na następny kurs - końcowy TEST GPS

Sprawdziliśmy, jak często autobus rusza w kolejny kurs co najmniej dwie minuty po planie, zależnie od spóźnienia poprzedniego przyjazdu i długości planowanej przerwy. Analiza obejmuje 10 zwykłych dób TEST (2026-11-07, 2026-11-08, 2026-11-09, 2026-11-13, 2026-11-14, 2026-11-15, 2026-11-16, 2026-11-17, 2026-11-18, 2026-11-19). Doby 10-12 listopada oceniamy osobno. To obserwacje GPS, bez symulacji i bez ponownego dopasowania modelu.

## Co oznacza para kursów

Poprzednika wyznacza obieg GTFS. Potrzebujemy dobrego przyjazdu na rzeczywisty ostatni przystanek poprzednika i dobrego odjazdu z pierwszego przystanku następcy. Nie zastępujemy brakującego końca ostatnim widocznym przystankiem ani nie przeskakujemy niewidocznego kursu. Główna próba wymaga tego samego niepustego identyfikatora pojazdu na obu końcach pary, zgodnie z [wcześniejszą analizą CALIB](FINAL_PROPAGACJA_GPS.md). Kursy z niejednoznacznym pojazdem odrzuca już normalizacja zdarzeń.

W zwykłych dobach TEST znaleźliśmy 45531 par z oboma dobrymi końcami; 45392 potwierdziło ten sam pojazd. W dodatkowej kontroli 45232 par było również kolejnymi kursami tego pojazdu w dostępnych raportach GPS, ze zgodnością z następnikiem GTFS. Brak raportów może jednak ukryć pośredni kurs. Plan zawiera 81168 połączeń z nieujemną przerwą; oba dobre końce obserwowaliśmy w 56.1% z nich. Dokładny audyt braków i podmian pojazdu znajduje się w tabeli źródłowej.

## Odsetki według przerwy i spóźnienia

Wykres pokazuje pary dla tego samego pojazdu, w których odjazd następnego kursu nie wypada przed przyjazdem poprzedniego. Pierwsza tabela zachowuje definicję porównywalną z CALIB i obejmuje także 238 par z niespójną chronologią. Obie próby zestawiamy w sekcji o kontroli chronologii.

![Odsetki i liczebności par GPS w zwykłych dobach TEST](../figures/final-v1/gps-propagation-test.png)

Każda komórka pokazuje odsetek odjazdów opóźnionych o co najmniej 120 s oraz liczbę par n. Przykładowo 40% oznacza cztery takie odjazdy na dziesięć par o wskazanej przerwie i spóźnieniu przyjazdu. Wynik jest ilorazem sum liczników wszystkich par w zwykłych dobach TEST, jak w analizie CALIB. Nie jest średnią dobowych odsetków; tę zapisaliśmy oddzielnie. Brak par nie oznacza odsetka 0%. Komórki z n<30 są oznaczone jako mała próba.

Przedziały są lewostronnie domknięte: 5-<10 min oznacza od 5 do mniej niż 10 minut. Przyjazdy poniżej 5 min obejmują także przyjazdy przed czasem. Planowana przerwa oznacza różnicę między planowym przyjazdem poprzednika i odjazdem następcy; nie jest dodatkowym czasem odpoczynku ponad wymagane minimum obrotu.

Poniższa tabela rozwija wiersz przyjazdów spóźnionych co najmniej 10 minut. Przedziały 95% pochodzą z 5000 losowań całych dób z powtórzeniami (seed 69007), z ponownym liczeniem ilorazu sum par. Jeśli choć jedno losowanie ma pusty mianownik, przedział pozostaje niedostępny; liczba takich losowań jest jawna w CSV. Kolumna dni mówi, ile dób zawierało pary danej komórki.

| Zakres | Planowana przerwa [min] | Pary n | Odjazd >=2 min po planie | 95% przedział [%] | Dni z parami |
| --- | --- | ---: | ---: | --- | ---: |
| Wszystkie linie | 0-<5 | 70 | 100,0% | [100.0; 100.0] | 6 |
| Wszystkie linie | 5-<10 | 535 | 97,4% | [94.8; 98.5] | 10 |
| Wszystkie linie | 10-<15 | 1587 | 43,4% | [32.7; 49.2] | 10 |
| Wszystkie linie | 15+ | 5509 | 11,1% | [8.0; 13.7] | 10 |
| Bez 704 | 0-<5 | 54 | 100,0% | [100.0; 100.0] | 6 |
| Bez 704 | 5-<10 | 535 | 97,4% | [94.8; 98.5] | 10 |
| Bez 704 | 10-<15 | 1587 | 43,4% | [32.7; 49.2] | 10 |
| Bez 704 | 15+ | 5466 | 11,2% | [8.0; 13.7] | 10 |

Wśród przyjazdów spóźnionych co najmniej 10 minut kolejny odjazd był spóźniony o co najmniej dwie minuty w 97,4% par z przerwą 5-<10 min, 43,4% z przerwą 10-<15 min i 11,1% z przerwą co najmniej 15 min. W badanych rozkładach dłuższe przerwy wiążą się z rzadszym przenoszeniem dużych spóźnień. Dla przerwy krótszej niż 5 min otrzymaliśmy 100,0% na 70 parach.

## Dlaczego osobno bez linii 704

W analizie CALIB linia 704 była silnie reprezentowana wśród bardzo krótkich przerw, dlatego utrzymaliśmy wcześniej zaplanowaną kontrolę. Usuwamy parę, jeśli którykolwiek kurs należy do 704; główny wynik nadal obejmuje wszystkie linie. Po tej zmianie w zwykłym TEST pozostaje 44414 par.

Dla przerw krótszych niż 5 min i poprzedniego przyjazdu opóźnionego o mniej niż 5 min odsetek wynosi 49,2% przy 2822 parach, a bez 704 37,5% przy 1979 parach. Tabela różnic zachowuje wspólne losowania dni dla obu zakresów; jednostką różnicy są punkty procentowe.

## Kontrola chronologii końców

Sam identyfikator pojazdu nie gwarantuje, że czasy końców są spójne. Rzeczywisty odstęp między przyjazdem i następnym odjazdem liczymy jako planowana przerwa + opóźnienie odjazdu - opóźnienie poprzedniego przyjazdu. Wynik ujemny oznacza, że odjazd wypada przed przyjazdem. W zwykłym TEST dotyczy to 238 z 45392 par, a w całym TEST 307. Największe odwrócenie wynosi 1388 s. Nawet 299 z tych par w całym TEST przechodzi kontrolę kolejności kursów w raportach, więc sama ta kontrola nie rozwiązuje problemu.

Zachowaliśmy pierwotną definicję dla porównania z CALIB i policzyliśmy osobno wariant `chronological_vehicle`, który wymaga tego samego pojazdu oraz nieujemnego rzeczywistego odstępu. To dodatkowa kontrola jakości po wykryciu problemu; nie zmienia zamrożonych zdarzeń, kalibracji ani wcześniejszych ocen modeli. W zwykłych dobach pozostaje 45154 par. Tabela dotyczy poprzedniego przyjazdu spóźnionego co najmniej 10 minut.

| Planowana przerwa [min] | Pary przed kontrolą | Odsetek przed kontrolą | Pary z poprawną chronologią | Odsetek po kontroli |
| --- | ---: | ---: | ---: | ---: |
| 0-<5 | 70 | 100,0% | 70 | 100,0% |
| 5-<10 | 535 | 97,4% | 531 | 97,7% |
| 10-<15 | 1587 | 43,4% | 1539 | 44,6% |
| 15+ | 5509 | 11,1% | 5331 | 11,5% |

Wniosek o rzadszych późnych odjazdach przy dłuższych przerwach pozostaje podobny. Odsetki po kontroli chronologii są osobnym wynikiem na lepiej sprawdzonym podzbiorze; pierwszej tabeli nie traktujemy jako zbioru wszystkich fizycznie spójnych par. Dane nie pozwalają ustalić przyczyny każdego odwrócenia czasu. Audyt źródłowych znaczników i rekonstrukcji końców pozostaje ograniczeniem jakości GPS. Przedziały dla wariantu z poprawną chronologią są w tabeli zbiorczej CSV.

## Kontrola następstwa i ograniczenia

W tabeli wyników tryb `planned_endpoints` obejmuje same dobre końce planowej pary, `same_vehicle` dodatkowo potwierdza pojazd, a `observed_sequence` także następstwo w dostępnych raportach. Kontrola następstwa nie zastępuje po cichu definicji użytej w CALIB. Osobne grupy `weekday`, `weekend` i `special` odpowiadają dniom roboczym, weekendowym i nietypowym.

Po potwierdzeniu następstwa w raportach zostaje 45232 z 45392 par. W komórkach obu definicji mających co najmniej 30 par największa zmiana odsetka wynosi 0.05 punktu procentowego. Kontrola zachowuje podobny wzorzec odsetków w tych dobach; nie jest to test równoważności statystycznej. Kontrola kolejności kursów i kontrola chronologii końców sprawdzają różne własności danych.

To zależność obserwacyjna. Dłuższe przerwy mogą występować na innych liniach, terminalach i o innych godzinach, więc różnica odsetków nie jest skutkiem przyczynowym wydłużenia przerwy. Jakość i kompletność GPS ograniczają dobór par. Pary jednego pojazdu i tej samej doby są zależne; bootstrap losuje doby, nie pojedyncze pary. Stabilność sezonowa wymagałaby dłuższej obserwacji. Analiza ocenia zachowanie rzeczywistych odjazdów i nie przesądza jeszcze, czy DES odtwarza tę warunkową zależność.

## Odtwarzalność

Zestaw dobowych partycji wskazuje dokładnie te same zamrożone obserwacje i rozkłady co główny TEST. Nie zmieniono produkcyjnego kodu przetwarzania ani poprzednich wyników. Szczegółowe pary i identyfikatory pojazdów pozostają lokalnie w `data/processed/final-v1-extended-test/gps-propagation-test`; publikujemy wyłącznie agregaty.

Polecenia: `uv run python tools/calibration/run_final_propagation.py`, następnie `uv run python tools/reports/publish_final_propagation.py`. [Komórki dobowe](../benchmarks/final-v1/propagation-test-daily.csv), [grupy i przedziały](../benchmarks/final-v1/propagation-test-summary.csv), [różnice bez 704](../benchmarks/final-v1/propagation-test-without704.csv), [audyt jakości](../benchmarks/final-v1/propagation-test-audit.csv), [manifest publikacji](../benchmarks/final-v1/propagation-test-sources.json).
