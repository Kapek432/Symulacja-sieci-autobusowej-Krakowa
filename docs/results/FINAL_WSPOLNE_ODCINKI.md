# Wspólne zmiany opóźnień na tych samych odcinkach

Dwa autobusy mogą mieć podobne opóźnienie, bo przejeżdżają przez ten sam korek. Samo dopasowanie średnich czasów przyjazdu nie mówi, czy symulacja odtwarza takie wspólne zmiany. Sprawdziliśmy więc przyrost opóźnienia dwóch linii jadących tym samym skierowanym odcinkiem w tym samym 15-minutowym oknie planowego odjazdu. Porównanie obejmuje pełny DES i ten sam model po wyłączeniu wspólnego pola zakłóceń u, na 13 dobach końcowego TEST i 30 seedach 60101-60130.

## Dobór par i wspólne wsparcie

Wybraliśmy wszystkie 390 par obejmujących 105 linii, które na co najmniej trzech zwykłych dobach CALIB miały po co najmniej 30 wspólnych komórek odcinek/okno i 10 różnych okien. Dobór nie korzystał z korelacji TEST ani wyników modeli. Okno 900 s odpowiada zamrożonemu polu u. Jest to dodatkowa diagnostyka zaplanowana po innych ocenach TEST, a nie nowe niezależne prospektywne potwierdzenie. Parametry i wybór modelu pozostają zamrożone.

Przyrost to opóźnienie przyjazdu na koniec odcinka minus opóźnienie odjazdu z jego początku [s]. Obie obserwacje muszą dotyczyć sąsiednich pozycji tego samego kursu; brakującego przystanku nie przeskakujemy. Wszystkie warianty korzystają z dokładnie tych samych obserwowanych przejazdów. W komórce linii uśredniamy jej przejazdy; każda wspólna komórka ma równą wagę. GPS wyznacza dostępność danych, a nie wartości prognoz. Pary z niedostatecznym GPS, stałym szeregiem albo brakiem wyniku modelu pozostają oznaczone w tabelach. Brak nie jest korelacją równą zero.

## Dwie definicje korelacji

**Profil CALIB:** od każdego przyrostu odejmujemy medianę danej linii, odcinka i godziny, policzoną w CALIB przy co najmniej 30 przejazdach. Brak takiego centrum zastępuje globalna mediana zamrożonego banku CALIB. Centrowanie usuwa typowe różnice, bez uczenia profilu na ocenianym dniu. Tabela pokrycia zlicza fallbacki dla wszystkich obserwowanych przejazdów odcinków całej sieci, nie tylko komórek zakwalifikowanych par.

**Kontrola wewnątrz odcinka:** dodatkowo, osobno dla każdej strony pary, odejmujemy średnią reszt na każdym odcinku ocenianej doby. Usuwa to stałe poziomy specyficzne dla tej doby i pozwala porównać zmiany w czasie. Pojedyncze okna odcinka pomijamy; wymagamy co najmniej 30 pozostałych komórek, 10 różnych okien i 10 resztowych stopni swobody. To diagnostyczne przekształcenie stosowane tak samo do GPS i każdej symulacji, bez zmiany parametrów. Może też usuwać rzeczywisty stały składnik wspólnego zakłócenia, dlatego oba wyniki pokazujemy oddzielnie.

Korelacja Pearsona jest bez jednostki. Kowariancję [s²] zapisaliśmy osobno, aby skontrolować także skalę wspólnego rozrzutu: dla profilu CALIB dzielimy sumę iloczynów przez N-1, a dla kontroli przez N minus liczbę średnich odcinków. Stały szereg nie ma zdefiniowanej korelacji.

## Wyniki - zwykłe doby TEST

Dla każdej pary i doby liczymy bezwzględną różnicę między korelacją pojedynczej realizacji modelu a GPS, potem średnią po 30 seedach. Nie porównujemy wyłącznie średniej korelacji modelu: zawyżenia i zaniżenia nie mogą się wzajemnie skasować. Pary mają równą wagę w dobie, a doby równą wagę w grupie. Liczba ocenialnych par na dobę wynosi 159-343 dla profilu CALIB oraz 159-340 dla kontroli. Sumy komórek między parami wielokrotnie obejmują te same przejazdy i nie są liczbą niezależnych obserwacji.

| Metoda | Średnia korelacja GPS | Średnia korelacja DES | Średnia korelacja bez u | Błąd korelacji DES | Błąd korelacji bez u | Różnica błędów DES minus bez u [95% CI] |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Profil CALIB | 0.326 | 0.753 | 0.437 | 0.447 | 0.304 | +0.143 [+0.130; +0.157] |
| Kontrola wewnątrz odcinka | 0.251 | 0.727 | 0.284 | 0.494 | 0.261 | +0.233 [+0.211; +0.250] |

Po odjęciu profilu CALIB średnia korelacja GPS wynosi 0.326, pełnego DES 0.753, a wariantu bez u 0.437. Po kontroli wewnątrz odcinka są to odpowiednio 0.251, 0.727 i 0.284. Pełny model wiąże więc zmiany silniej niż GPS w tej próbie. W obu metodach przedziały różnicy błędów leżą powyżej zera: na tych dobach wyłączenie u lepiej odtwarza korelację GPS.

To ograniczenie zamrożonego modelu, a nie dowód, że w rzeczywistości nie ma wspólnych zakłóceń. Wynik nie służy do ponownego wyboru modelu na TEST; wybór pozostaje oparty na wcześniej ustalonym kryterium SELECT. Nie modyfikujemy parametrów po tej ocenie.

Ujemna różnica błędów przemawia za pełnym DES na tej miarze, dodatnia za wariantem bez u. Przedziały to bootstrap 5000 prób całych sparowanych dób, seed 69006. Trzydzieści symulacji nie zastępuje zaobserwowanych dni. To nie jest dowód przyczynowego wpływu korków ani ocena niepewności dopasowanych parametrów.

![Błąd odtworzenia korelacji i przedziały bootstrapu dni](../figures/final-v1/shared-correlation-errors.png)

Wykres rozdziela 10 zwykłych dób (2026-11-07, 2026-11-08, 2026-11-09, 2026-11-13, 2026-11-14, 2026-11-15, 2026-11-16, 2026-11-17, 2026-11-18, 2026-11-19), w tym 6 roboczych i 4 weekendowych i trzy nietypowe (10-12 listopada). Punkty to średnie dobowe, kreski oznaczają 95% przedziały bootstrapu dni. Grupy mają mało dni; ich wyniki nie określają stabilności sezonowej.

## Kontrola zmiennego składu par

Poniżej pozostawiamy tylko pary ocenialne w obu modelach na wszystkich zwykłych dobach. Taki skład jest stały między dniami, ale pomija linie z gorszym pokryciem. Różnica między tą tabelą a główną oceną pokazuje wrażliwość na dostępność GPS; żadnej nie wybieramy według lepszego wyniku modelu.

| Metoda | Stały zestaw par | Błąd DES | Błąd bez u | Różnica [95% CI] |
| --- | ---: | ---: | ---: | ---: |
| Profil CALIB | 134 | 0.438 | 0.292 | +0.146 [+0.126; +0.166] |
| Kontrola wewnątrz odcinka | 134 | 0.469 | 0.241 | +0.228 [+0.205; +0.248] |

Wniosek o mniejszym błędzie bez u utrzymuje się również przy stałym składzie par.

## Ograniczenia i odtwarzalność

Ocena dotyczy wspólnych odcinków między słupkami, nie dokładnego położenia na jezdni ani całego ruchu ulicznego. Okna są planowe, więc silnie opóźnione pojazdy mogą faktycznie przejechać w różnych chwilach. Centra o słabym pokryciu korzystają z fallbacku; kontrola wewnątrz odcinka usuwa stałe poziomy, ale nie wszystkie zmienne w czasie różnice. Pary współdzielą odcinki i obserwacje, a dni są nieliczne. Przedziały bootstrapu nie uwzględniają błędu estymacji parametrów ani niepewności GPS. Wyłączenie u pozostawia efekt doby i obiegi, więc nie usuwa wszystkich zależności między autobusami.

Pełną sieć symulowano bez danych GPS ocenianej doby na wejściu modelu. Dla każdej linii, modelu i seeda oraz średniej prognozy potwierdzono n/MAE/RMSE/bias zgodne z głównym TEST do 1e-6 s. Publikacja wymaga kompletu wszystkich par, metod i replikacji; nie usuwa gorszych seedów. Niezmienne wejścia i wyniki lokalne są w `data/processed/final-v1/comparison-shared-test-v2`.

[Odtworzenie publikacji końcowej](../../README.md#odtworzenie-końcowych-wyników). [Pary CALIB](../benchmarks/final-v1/shared-pairs.csv), [każda para i doba](../benchmarks/final-v1/shared-pair-days.csv), [średnie dobowe](../benchmarks/final-v1/shared-daily.csv), [grupy i przedziały](../benchmarks/final-v1/shared-summary.csv), [statusy braków](../benchmarks/final-v1/shared-statuses.csv), [pokrycie i centra](../benchmarks/final-v1/shared-coverage.csv), [kontrola zgodności TEST](../benchmarks/final-v1/shared-reproduction.csv), [manifest publikacji](../benchmarks/final-v1/shared-sources.json).
