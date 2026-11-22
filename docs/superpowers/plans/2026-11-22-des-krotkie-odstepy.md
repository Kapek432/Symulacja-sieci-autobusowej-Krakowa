# Porównanie sprzężenia między autobusami z obserwacjami GPS

**Cel.** Ustalić, czy wprowadzenie dodatniego sprzężenia poprawia odtwarzanie krótkich odstępów i ich utrzymywania się na kolejnych przystankach przy zachowaniu dokładności przewidywanych przyjazdów.

**Zakres.** Dziesięć zwykłych dób rozszerzonego TEST, cała sieć i obiegi z obowiązującego rozkładu. Parametry bierzemy z rejestru wybranego na SELECT. Porównujemy gamma 0, 0,001 i 0,01, zgodnie z wcześniej badanymi małymi wartościami. Sprzężenie dotyczy pojazdów tej samej linii i kierunku. Dla każdego dnia używamy pierwszych dziesięciu zapisanych ziaren końcowej oceny. Każda trójka przebiegów ma te same losowania i warunki początkowe.

**Miary.** Stosujemy te same grupy przystanków i godzin oraz tę samą definicję krótkiego odstępu co w analizie GPS. Wszystkie warianty oceniamy na grupach z kompletem poprawnych przyjazdów GPS. Kolejność autobusów ustalamy osobno dla każdego przebiegu. Mierzymy udział krótkich odstępów między kolejnymi autobusami oraz udział krótkich odstępów utrzymanych na następnym wspólnym przystanku wśród przypadków możliwych do oceny. Dwa kolejne przystanki i linia 179 to dodatkowe przekroje. RMSE liczymy na tych samych wiarygodnych przyjazdach w całej sieci co w głównej ocenie, po uśrednieniu dziesięciu prognoz dla każdego przyjazdu, a następnie z równą wagą dób.

**Interpretacja przed uruchomieniem.** Wariant dodatni jest kandydatem do dalszej oceny, jeśli zbliża do GPS obie główne miary, kończy wszystkie przebiegi przed zastosowaną wcześniej granicą opóźnienia 24 h i podnosi średni dobowy RMSE najwyżej o 5 s. Próg 5 s jest roboczą tolerancją dla tego porównania. Wyniki sprawdzimy też według dób. Ponieważ pytanie powstało po analizie tego TEST, decyzja o zmianie wybranego wcześniej modelu wymagałaby potwierdzenia na odrębnych danych.

- [x] Wykorzystać istniejący silnik interakcji i definicje grup GPS. Sprawdzić zgodność trajektorii gamma 0 z użytym w końcowej ocenie silnikiem szybkim.
- [x] Wykonać sparowane przebiegi, zachować liczniki i statusy dla każdego dnia i ziarna, a następnie sprawdzić kompletność i odtworzyć punkty odniesienia GPS.
- [x] Porównać wyniki z kryteriami i opisać ich znaczenie w sprawozdaniu.

**Wynik.** Gamma 0,001 spełniła robocze kryteria dla całej sieci. Odsetek krótkich odstępów wzrósł z 0,252% do 0,261%, a utrzymania odstępu z 76,60% do 77,10%, wobec 0,367% i 87,55% w GPS. RMSE wzrósł o 0,30 s. Dla gamma 0,01 cztery przebiegi przekroczyły granicę 24 godzin opóźnienia. Końcowy model zachowuje gamma 0. [Liczniki i status przebiegów](../../benchmarks/final-v1/des-gps-headway-replications.csv), [dobowe RMSE](../../benchmarks/final-v1/des-gps-headway-rmse.csv).
