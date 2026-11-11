# Synteza M5 - efekty, koszty i granice wniosków

> **Wyniki historyczne DES - trwa przeliczenie.** Liczby z symulacji w tym raporcie powstały przed ujednoliceniem czekania na początku kursu i ponownym dopasowaniem. Nie są jeszcze oceną nowego modelu. Części oparte wyłącznie na GPS lub rozkładzie pozostają niezależne od tej poprawki. [Zakres i stan przeliczeń](PRZELICZENIE_STARTOW_DES.md).

Stan: 05.11.2026. Synteza istniejących eksperymentów i obserwacji, przygotowana po scaleniu analizy interakcji. Nie wykonano nowych symulacji, dopasowania ani wyboru parametrów według wyniku. Dokument porządkuje odpowiedzi badawcze i materiał do dalszych prac; nie jest rankingiem rozwiązań dla rzeczywistej sieci ani konspektem wystąpienia.

## Najważniejsze wnioski

- Rezerwa na pętli ogranicza przenoszenie opóźnienia, ale jej zwiększenie ma koszt i może zmieniać godziny oferty. Zasięg reakcji zależy od źródła i amplitudy; nie wykazano jednego uniwersalnego progu wygaszenia.
- Więcej kursów może skrócić oczekiwanie, jednocześnie pogarszając punktualność lub rozrzut w przyjętych obiegach. Sama przebudowa obiegów także zmienia wynik, dlatego wymaga własnej kontroli.
- Holding poprawia regularność za punktem kontroli i w agregacie linii, lecz dodaje postój, wydłuża kursy i może opóźniać następne starty. Efekt lokalny jest większy od efektu uśrednionego po linii.
- Zmniejszenie indywidualnych wahań jazdy na dwóch odcinkach daje w badanym modelu niewielką poprawę regularności. Nie potwierdza praktycznie istotnego skrócenia całej podróży ani efektu rzeczywistego buspasa.
- Dodatnia gamma zwiększa nieregularność, ale silne sprzężenie często wyprowadza model poza jego domenę. Brak wiarygodnego progu rzeczywistego zbijania jest wynikiem analizy.

## Dlaczego nie wskazujemy jednej najlepszej interwencji

Badania mają różne modele odniesienia, dni, zakresy przestrzenne i koszty. Starsze S1-S3 używały historycznego silnika fast i gamma=0; kontrole chronologii w późniejszej analizie rezerwy wykazały ograniczenia tej rodziny modelu. S4/S5 używają osobnego chronologicznego modelu 179 w kontekstach reference/candidate i czterech dniach. C4 oraz kaskady mają własny kontekst fizycznej rezerwy z zamrożonym rejestrem M4, a analiza gamma używa oryginalnego GTFS z chronologicznym SimPy. Nie sklejono tych kontekstów w jedną próbę.

Wartości efektów i ich 95% CI odnoszą się do własnej kontroli eksperymentu. Nie są testem różnicy między interwencjami z odrębnych eksperymentów. W oznacza modelową miarę oczekiwania wynikającą z odstępów, przy losowym przyjściu i bez popytu, pojemności oraz wyboru połączeń. Lokalnego efektu za punktem kontroli nie utożsamiamy z efektem dla całej linii. CI Monte Carlo są warunkowe na stałym modelu i wybranych dniach; nie obejmują niepewności kalibracji ani reprezentatywności kalendarza.

Nie wyceniono czasu pasażerów, kosztów pieniężnych ani infrastruktury. Godziny jazdy, zajęcie bloków, wydłużenie planowych obiegów i dodatkowy postój są różnymi wielkościami. Nie sumujemy ich w jeden koszt i nie przeliczamy efektu na pasażera bez danych o popycie.

## Pętla - co oznacza historyczne 83,6%

Historyczna analiza obserwacji na ośmiu pełnych dniach roboczych podała reset X=0,836, z bootstrapowym 95% CI [0,827; 0,840]. Definicja to `X = 1 - mediana(opóźnienia odjazdu następnego kursu) / mediana(opóźnienia przyjazdu na koniec poprzedniego kursu)`. Mediany dotyczą połączonej próby zakwalifikowanych par kursów, a bootstrap grupuje pojazd w dobie. W implementacji punktowa definicja wymaga dodatniej mediany opóźnienia końcowego.

Jest to około 83,6% redukcji ilorazu dwóch median w tej próbie. Nie oznacza, że każda pętla pochłania 83,6% opóźnienia, ani że jest to mediana indywidualnych procentów. Nie jest oszacowaniem przyczynowego efektu dodania zapasu. Nie przenosimy tej liczby jako prognozy nowych dni lub nowej linii.

Źródło: [M1 - historyczne statystyki i CI](../milestones/M1_dane.md), sekcja o bootstrapie; lokalny `data/processed/week_report/report.txt`, wiersz reset_X. Definicja i bootstrap: [week_analysis.py](../../sandbox/gtfs-experiments/week_analysis.py), sekcja pętli i podsumowanie bootstrapu. To obserwacja z M1, a nie wynik dopasowania M5.

## Rezerwa - mechanizm i koszt planu

Historyczne S1 algebraicznie skaluje całą przerwę, przy zachowaniu godzin kursów. Przykładowo dla 179 zapas x1,5 dawał efekt mediany opóźnienia -5,91 s, CI [-6,86; -4,99] s. To archiwalna wrażliwość modelu, nie wykonalny rozkład; nie używamy jej jako głównego dowodu operacyjnej poprawy. Suma dodanych sekund efektywnego zapasu nie jest dodatkową liczbą roboczogodzin. [Historia S1](WYNIKI_M5.md#zmiana-zapasu-i-wykonalność).

Późniejszy C4 materializuje rzeczywiste przesunięcia kursów w obiegach, a własny baseline każdej rezerwy pozwala mierzyć skutek szoku +A. W city dla A=300 s kotwica 179 daje średnio 108,22 dotkniętego kursu przy m=0,25, 14,54 przy m=1 i 13,19 przy m=2. Dla m=1 punktowe CI wynosi [14,31; 14,77], a dla m=2 [13,12; 13,26]. To poziomy skutku szoku względem własnego A=0, nie bezpośredni CI kontrastu między dwiema rezerwami.

Podwojenie rezerwy względem kontroli dodaje około 3056-3058 godzin łącznej długości obiegów na dobę w pełnym planie miasta i przesuwa kursy o wiele godzin. Już kontrola m=1 normalizuje 507 krótkich przerw i dodaje 12,3436 h względem GTFS. Zmiana zasięgu i koszt dotyczą różnych miar: liczby kursów dotkniętych szokiem oraz długości planowej pracy obiegów. Nie wyznaczono optimum oferty.

W 24 badanych krzywych największa zmiana przypada na odcinek m=0,25-0,5. Granice empirycznego wygaszenia zależą od źródła i amplitudy, czasem wykraczają poza m=2. Pojedyncze źródła potwierdzają wzrost rozmiaru kaskad przy małej rezerwie, ale ich ogony są silnie ograniczone długością dostępnej historii. Brak uniwersalnego progu i brak dowodu prawa potęgowego pozostają częścią wyniku.

Źródła: [koszt rzeczywistego planu C2](M5_33_ROZKLAD_C2.md), [pełny skan C4](M5_33_PELNY_C4.md) oraz [rozkłady pojedynczych kaskad](M5_34_KASKADY.md). C4 i kaskady: 06/08/14.10.2026, N=30/dzień; parametry historyczne, gamma=0, minimum jazdy 1 s. Poprawna chronologia nie stanowi niezależnego potwierdzenia jakości dopasowania tego kontekstu.

## Częstotliwość - oczekiwanie kontra zasoby i opóźnienia

Interwencja S3 dotyczy 179. Kontrola `reblock_control` ma ten sam rozkład co GTFS, ale przebudowane obiegi. Efekt częstotliwości oznacza wariant minus tę kontrolę, nie minus oryginalny GTFS. Sama przebudowa zwiększa W o 3,98 s, CI [3,32; 4,68] s, więc pominięcie jej kontroli zmieniłoby interpretację interwencji.

- Więcej kursów: 305 zamiast 246, 17 zamiast 13 bloków, szczyt równoczesnych kursów 16 zamiast 12. Modelowe W spada o 18,70 s, CI [-20,51; -16,97] s, ale mediana opóźnienia rośnie o 23,90 s, CI [21,08; 26,71] s, a sigma_e o 77,72 s, CI [66,41; 89,28] s. Suma czasów kursów wzrasta o 36,90 h/dzień, a zajęcie bloków o 60,8917 h/dzień względem kontroli.
- Mniej kursów: 188 zamiast 246, 11 zamiast 13 bloków, szczyt równoczesnych kursów 10 zamiast 12. W rośnie o 134,00 s, CI [133,22; 134,76] s, mimo spadku mediany opóźnienia o 12,87 s, CI [-14,85; -10,83] s. Suma czasów kursów spada o 36,40 h/dzień, a zajęcie bloków o 30,30 h/dzień. Niższe opóźnienie nie oznacza tu lepszej oferty.

Liczba bloków wynika z konkretnego algorytmu, nie dowodzi minimalnej floty. Zajęcie obejmuje przerwy, bez pracy zajezdni i kierowców; szczyt równoczesnych kursów nie obejmuje obrotów i dojazdów technicznych. Przy gamma=0 dodane autobusy nie powodują automatycznie kongestii na innych liniach. Nie rekomendujemy wdrożenia na podstawie samego historycznego wyniku fast.

Źródło: [S3 - częstotliwość i obiegi](WYNIKI_M5.md#s3--częstotliwość-i-przebudowa-obiegów-31-22102026). Korytarz i podzbiór 27 linii, 06/08/14.10, N=30/dzień. Efekty 179 są zgodne między zakresami w tolerancji numerycznej; nie izoluje to uniwersalnego wpływu skali sieci. Przy planowaniu nowej linii trzeba zachować kontrolę przebudowy i jawny bilans zasobów, ale przeliczyć ją w wybranym spójnym kontekście.

## Holding - lokalna poprawa i koszt czasu

Limit 60 s jest ilustracyjnym punktem ustalonej siatki 0/30/60/120 s, nie wybranym optimum. W kontekście reference dla agregatu całej 179 sigma_e spada z 89,7852 do 78,6140 s: efekt -11,1711 s, CI [-11,3601; -10,9649] s. Względny spadek 12,44% to opisowy iloraz różnicy i wartości bazowej, a nie osobno oszacowany efekt procentowy z CI. Mediana czasu kursu rośnie o 30,586 s, CI [29,199; 31,768] s.

Dodatkowy holding to średnio 7072,98 s czasu pojazdów dziennie, czyli 1,9647 h, z CI [1,9496; 1,9799] h po przeliczeniu sekund na godziny. To suma dodatkowego postoju, nie koszt pieniężny ani liczba potrzebnych pojazdów. Średnie opóźnienie startów następców rośnie o 1,839 s, CI [1,658; 2,023] s.

- Cała linia, reference: W spada o 1,653 s, CI [-1,697; -1,607] s.
- Pierwszy przystanek za kontrolą, reference: W spada o 3,835 s w kierunku 0 i 3,339 s w kierunku 1; sigma_e odpowiednio o 25,366 i 26,421 s. To większy efekt lokalny, którego nie przypisujemy całej linii.
- Cała linia, candidate: sigma_e spada o 12,5585 s, CI [-12,8746; -12,2439] s, co daje opisowo 11,33% względem jego własnego baseline. W spada o 2,318 s, a mediana czasu kursu rośnie o 30,911 s. Dodatkowy postój wynosi około 1,9697 h/dzień. Wyniki candidate pozostają osobnym kontekstem, bez dowodu empirycznej przewagi modelu.

Większy limit daje w badanej siatce większą poprawę lokalnej regularności i większy koszt. Bez popytu, obłożenia i wyceny czasu nie da się rozstrzygnąć, czy pasażerska korzyść z oczekiwania przewyższa koszt dłuższej jazdy. Nie oznaczamy limitu 60 s jako najlepszego wdrożenia.

Źródło: [S4/S5 - holding i priorytet](WYNIKI_M5.md#s4s5---holding-i-selektywny-priorytet-na-179-32). Odrębne reference/candidate, 06/08/14/26.10, N=30/dzień, minimum jazdy 1 s, gamma=0. Miary dla linii i odcinków pochodzą z różnych jawnie oznaczonych scope_id; nie uśredniamy ich ze sobą.

## Priorytet - mały efekt przy warunkowej redukcji wahań

S5 skaluje podpisane eta na dwóch odcinkach, a nie odejmuje stały czas jazdy. Wariant q=0,5 zmniejsza dodatnie i ujemne wahania, pozostawiając dryf i inne źródła zmienności. Nie reprezentuje infrastruktury konkretnego buspasa i nie ma oszacowanego kosztu budowy lub utrzymania.

Dla pierwszego przystanku za kontrolą zmiana W wynosi -0,047/-0,057 s w kierunkach 0/1 w reference oraz -0,280/-0,347 s w candidate. W reference mediana czasu kursu ma efekt +0,044 s, CI [-0,229; 0,313] s; w candidate -0,368 s, CI [-1,069; 0,336] s. CI obejmują zero: te wyniki nie potwierdzają skrócenia mediany czasu całego kursu. Mały efekt regularności jest warunkowym wynikiem modelu, nie wystarczającą podstawą oceny realnej inwestycji.

Źródło: [S4/S5 - wyniki i ograniczenia](WYNIKI_M5.md#wnioski-i-ograniczenia). Te same cztery dni co S4, ale własny baseline każdego eksperymentu i kontekstu. Nie odejmujemy bezpośrednio wartości holdingu i priorytetu ani nie stosujemy CI jednego kontrastu do innego porównania.

## Zaburzenie i interakcje - pytania o mechanizm, nie ranking interwencji

S2 pokazuje zasięg zadanej przeszkody: na korytarzu szok +300 s daje średnio 14,73 dotkniętego kursu, w tym 2,73 pośrednio przez następców; w podzbiorze 27 linii odpowiednio 33,89 i 4,89. To odpowiedzi na zadany szok w historycznym modelu, nie koszt ani poprawa po wdrożeniu interwencji. [S2](WYNIKI_M5.md#s2--lokalny-skok-u-i-zasięg-przez-obiegi-30).

Analiza gamma w chronologicznym SimPy daje na izolowanej 179, scope=route, wzrost udziału bliskich par z około 0,028% do 0,225% dla gamma=0 -> 0.01. Silniejsze warianty często przekraczają domenę opóźnienia jednej doby; metryki nieważnych wariantów pozostają nieokreślone. Nie jest to empirycznie wyznaczona krytyczna gamma. [Interakcje i domena modelu](M5_35_ZBIJANIE.md).

## Odpowiedź zamiast jednego hasła o najlepszej interwencji

W historycznych obserwacjach reset ilorazu median na pętli wynosi około 83,6%. W osobnym chronologicznym scenariuszu reference holding do 60 s zmniejsza agregat rozrzutu 179 opisowo o 12,44%, kosztem około 1,965 godziny dodatkowego postoju pojazdów dziennie i wzrostu mediany czasu kursu o 30,586 s. Zwiększenie liczby kursów w historycznym S3 skraca oczekiwanie, ale pogarsza inne miary i wymaga więcej zasobów. Nie wyznaczono jednej najlepszej interwencji przy wspólnym budżecie.

Te trzy stwierdzenia odnoszą się do odrębnych źródeł i populacji. Nie tworzą łącznego estymatora korzyści. Zamykają opis wykonanych analiz M5 i ich kompromisów; nie zastępują oceny OOS, pełnej kalibracji city-wide, nowych wykonalnych planów ani eksperymentu z hipotetyczną linią.

## Co przenieść do eksperymentu nowej linii

- Ustalić cel relacji i trasę przed odczytem efektów. Pierwszeństwo mają znane przystanki i odcinki; brak danych na nowym odcinku wymaga osobnego założenia i wrażliwości.
- Wybrać jeden jawny kontekst modelu i brzegów dla wszystkich wariantów, z poprawną chronologią. Nowa linia nie ma własnych obserwacji do kalibracji; przeniesione parametry trzeba oznaczyć i zbadać ich wrażliwość.
- Porównać obecną ofertę, nową linię i wzmocnienie istniejących połączeń za podobny budżet pojazdogodzin; ujawnić różnice zasobów i osobno kontrolować przebudowę obiegów.
- Zachować oba kierunki, minima obrotu i bilans pojazdów. Raportować liczbę kursów, bloki, szczyt równoczesnych kursów, godziny jazdy i zajęcia bloków, odstępy oraz opóźnienia i rozrzut.
- Miary połączonej oferty liczyć tylko dla jawnie określonych relacji, na których linie są zamienne. Bez popytu i modelu przesiadek oceniać podaż i niezawodność, bez prognoz liczby pasażerów.
- Zamrozić projekt przed symulacją, wykonać własny baseline oraz sparowane N=30/dzień i zachować jawne braki lub wyjście poza domenę. Zmiana danych lub modelu oznacza nową wspólną wersję porównania.

To wymagania wynikające z dotychczasowych analiz, a nie wykonanie [eksperymentu nowej linii](https://github.com/Kapek432/Symulacja-sieci-autobusowej-Krakowa/issues/75). Konkretny cel, trasa i budżet wymagają projektu przed uruchomieniem.

## Ślad źródłowy i kontrola

Sprawdzono migawki analiz S3, obu kontekstów S4/S5, C4, kaskad i interakcji. Nie żądano zgodności historycznych hashy kodu z bieżącym drzewem repozytorium: jest to odczyt niezmiennych historycznych tabel, nie wznowienie symulacji nowym kodem. Numeryczne źródła znajdują się poza Gitem.

- S3: `m5-s3-corridor-v1/analyses/metrics-7b37622e3b02b5fd/summary.parquet`; zasoby z `reports/metrics-7b37622e3b02b5fd/resources.csv`. Wiersze route_id=179, position_bin=-1, other_route pusty; reference=reblock_control dla efektu częstotliwości i baseline dla samej przebudowy. Statystyki zasobów są identyczne na trzech dniach.
- S4 reference: `m5-s4-reference-v1/analyses/metrics-72ab1c884a036f16/summary.parquet`; candidate: `m5-s4-candidate-v1/analyses/metrics-f1a31eccccee6070/summary.parquet`. Wiersze variant=hold60, scope_id=route:179 dla agregatu linii i downstream:0:11248:1/downstream:1:12967:1 dla pierwszego przystanku za kontrolą.
- S5 reference: `m5-s5-reference-v1/analyses/metrics-4a4c32cac31eaa20/summary.parquet`; candidate: `m5-s5-candidate-v1/analyses/metrics-4d6f0882aa0cef79/summary.parquet`. Wiersze variant=eta05 z jawnym scope_id; koszt infrastrukturalny nie został oszacowany.
- Godziny przeliczono przez podzielenie sekund przez 3600. Opisowy procent redukcji sigma_e to `100 * (wartość bazowa - wartość wariantu) / wartość bazowa`. Nie wyprowadzano procentowego CI z procentu redukcji ani nie odejmowano granic niezależnych CI.
- Lokalny audyt: `data/processed/scenarios/m5-synthesis-20261105-v1/evidence.json` zachowuje wybrane rekordy, SHA tabel i manifestów oraz obliczenia jednostek. Skrypt audytu i log pozostają obok. Historyczny reset sprawdzono w report.txt i jego implementacji, nie przeliczano obserwacji.

Dokument można cytować jako syntezę z odnośnikami do szczegółowych wyników. Punkty do wyboru przy późniejszym składaniu materiału są w [zbiorze punktów](../materialy/PUNKTY_DO_SPOTKANIA.md); nie ustala to jeszcze zakresu kolejnego spotkania.
