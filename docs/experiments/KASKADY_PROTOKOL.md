# Zasięg kaskad po pojedynczym zakłóceniu

## Wybory przed odczytem efektów

Dodajemy 300 s czasu jazdy na jednym odcinku jednego kursu. Inne autobusy na tym samym odcinku nie otrzymują dodatkowego czasu jazdy. Zachowujemy gamma=0, minimalny czas jazdy 1 s oraz wcześniej dopasowane parametry. [Audyt rozkładów](REZERWA_PLAN_ODJAZDOW.md) określa plany z mnożnikami zapasu 0,25, 1 i 2. Różnice godzin oraz koszt pracy pojazdów uwzględniamy przy interpretacji wyników.

Źródło danych: te same trzy dni 06/08/14.10.2026, modele i bank calib co w [badaniu różnych długości zakłócenia](REZERWA_SKAN_ZAKLOCEN.md). Katalog referencyjny: `data/processed/scenarios/m5-full-fixed-c4-v2`, SHA przebiegu 46db5477cb5bc86d3a8fb25dcbd6a148c03804582c13353cddbdd5d2f7be769f. Używamy zapisanych przyrostów tła i losowych poprawek na początku kursu z 30 replikacji dla każdego dnia. Wejścia i kod identyfikujemy sumami kontrolnymi.

## Populacja źródeł i losowanie

Dwa odrębne panele: city (główny, wszystkie aktywne linie) i network27 (pomocniczy, lokalne modele). W każdym panelu/dniu populację tworzą kursy mające co najmniej jeden odcinek wychodzący z planowym odjazdem w planie kontrolnym dla m=1 w [07:00,19:00). Losujemy bez zwracania 100 różnych kursów, z uporządkowanej leksykograficznie listy trip_id; następnie jednostajnie jeden kwalifikowany odcinek danego kursu. Źródła niezależne od efektów i szumu modelu. Seedy paneli 3401/3402, z funkcją day_seed. Nie losujemy jednostajnie wśród wszystkich odcinków: dawałoby to większą wagę długim kursom.

Pełne 100 kluczy wybieramy raz, zapisujemy ich planowy czas kontroli, linię, pochodzenie parametrów i pojemność łańcucha. Klucze pozostają identyczne we wszystkich mnożnikach i replikacjach. Panele są próbkowane osobno, więc porównanie city-network27 nie izoluje samej wielkości sieci. Brak 100 kwalifikowanych kursów blokuje wykonanie zamiast automatycznie zmniejszać próbę.

## Estymandy i skończona historia

Dla źródła, dnia, replikacji i rezerwy: A=300 minus własny A=0, przy identycznym tle i banku. Wielkość S to liczba kursów z maksymalnym przyrostem przyjazdu >=30 s, w całej dostępnej historii wybranego grafu od źródła do końca łańcucha; nie ucinamy o 23:00. Zapisujemy też liczbę różnych linii, część pośrednią, próg 10/60 s, nominalną i efektywną dawkę po ograniczeniu minimum jazdy, pochodzenie parametrów dotkniętych kursów oraz pojemność H (liczbę dostępnych kursów, razem ze źródłem). Zero pozostaje pełnoprawnym wynikiem, np. gdy minimum jazdy pochłonie dawkę.

Przy gamma=0 źródło wpływa tylko na bezpośrednich następców w tym samym obiegu. Graf ma postać łańcuchów, nie rozgałęziającej się sieci kontaktów. Poza tą ścieżką efekt musi być zero. Na kursach następczych przyrost jest stały wzdłuż kursu i nie rośnie przy przejściu do następnego: reguła max jest monotoniczna i nie powiększa różnicy dwóch wejść. Umożliwia to dokładne liczenie ścieżki bez ponownej symulacji całej sieci dla każdego źródła. Wymagamy porównania z silnikiem użytym do badania różnych długości zakłócenia oraz kontroli chronologii na przykładach i w próbie technicznej.

S jest kompletną liczbą w skończonym grafie. Jeżeli ostatni dostępny kurs nadal ma przyrost >= progu, zapisujemy boundary_limited oraz typ service_end/scope_cut. Nie nazywamy tego potwierdzonym wygaszeniem poza dostępną historią. Ograniczenie grafu i jego długość muszą być pokazane obok ogona; network27 może utracić przejścia do linii grupowych.

## Rozkłady, ogon i niepewność

Zapisujemy masę S=0, empiryczną CCDF P(S>=s), średnią, medianę/p90, prawdopodobieństwo S>=2 i S>=10, udział ograniczonych historią przypadków i sparowane różnice rezerw. Wykresy log-log oraz semi-log nie zastępują testu prawa potęgowego; zera pomijamy wyłącznie przy rysowaniu logarytmu, bez dodawania epsilon i bez usuwania z estymand.

Porównanie ogona: próg s_min=5 ustalony z góry. Używamy geometrycznego odpowiednika dyskretnego rozkładu wykładniczego dla S>=5, z jawnym ograniczeniem pojemnością łańcucha. Dla zakończonej przed granicą kaskady wkład to (1-q)*q**(S-5), dla boundary_limited q**(S-5). Estymator q = suma(S-5)/(suma(S-5)+liczba naturalnych zakończeń). To opisowy model pamięci bez historii; obcięcie i heterogeniczność źródeł mogą naruszać jego założenia. Nie wyprowadzamy z odchylenia od wykładniczego wniosku o prawie potęgowym. Raportujemy liczebność ogona, liczbę różnych kursów źródłowych, cenzurę, q i opisową odległość CCDF od modelu z pojemnością H. Fit wymaga >=50 przypadków ogona, >=20 różnych źródłowych kursów, przynajmniej jednego naturalnego zakończenia i dodatniej sumy nadwyżek; inaczej jawny status niewystarczającego wsparcia/identyfikacji.

Dni ważymy równo. N=30 nie oznacza 3000 niezależnych prób dziennie: te same źródła są powtarzane w losowaniach tła. Bootstrap skrzyżowany: 1000 resampli, seed 3421; losujemy źródła ze zwracaniem osobno w każdym dniu oraz wspólny indeks replikacji dla wszystkich dni, źródeł i rezerw. Zachowujemy parowanie między mnożnikami. Punktowe 95% CI średniej, P(S>=2), P(S>=10), udziału boundary_limited i sparowanych kontrastów oraz q są warunkowe na dniach, modelach i empirycznej populacji źródeł. Bez korekty skończonej populacji. Mediana/p90 pozostają opisowe. CI q pokazujemy tylko, gdy co najmniej 95% ustalonych resampli daje identyfikowalny parametr; nie losujemy do uzyskania korzystnej próby. Dla próby technicznej z jedną replikacją pomijamy przedziały niepewności.

## Etapy i kompletność

Audyt zapisuje populacje i pełne panele, bez odczytu skutków. Próba techniczna używa pierwszych 10 źródeł z gotowego panelu i pierwszej replikacji wszystkich trzech dni/zakresów/rezerw: 180 par, 360 logicznych realizacji. Nie losuje osobnego małego panelu. Pełny eksperyment: 2 zakresy * 3 dni * 100 źródeł * 30 replikacji * 3 rezerwy = 54000 par A=300/A=0, czyli 108000 logicznych realizacji ze współdzielonym baseline. Audyt, próbę techniczną i pełny eksperyment zapisujemy osobno. Pełne obliczenia wymagają zaliczonej próby technicznej.

Kontrole: zgodność źródeł, dawki i tła między rezerwami, zerowe kontrole, nieujemny i niepowiększający się efekt w łańcuchu, dostępność pojazdu i minimum obrotu, minimum jazdy, brak nałożeń oraz zgodność wybranych pełnych trajektorii z silnikiem użytym do badania różnych długości zakłócenia. Wszystkie klucze i oczekiwane kombinacje wymagane, SHA partycji, atomowy zapis i wznowienie bez nadpisywania. Dane poza Gitem. Wnioski odnoszą się do badanych dni, rozkładów i warunków modelu. Wynik może nie potwierdzić ciężkiego ogona rozkładu. [Badanie sprzężenia między autobusami](ZBIJANIE_PROTOKOL.md) dotyczy osobno odstępów między pojazdami.
