# Początki kursów 301 i ponowna ocena interwencji

Aktualna ocena po nowym dopasowaniu: [wyniki 301, przerwy i skrajne losowanie](PRZELICZENIE_301.md). Poniższe liczby zachowują znaczenie historyczne.

> **Wyniki historyczne DES - trwa przeliczenie.** Liczby z symulacji w tym raporcie powstały przed ujednoliceniem czekania na początku kursu i ponownym dopasowaniem. Nie są jeszcze oceną nowego modelu. Części oparte wyłącznie na GPS lub rozkładzie pozostają niezależne od tej poprawki. [Zakres i stan przeliczeń](PRZELICZENIE_STARTOW_DES.md).

Sprawdziliśmy, czy wczesne odjazdy z poprzedniego pilotażu występują również po ograniczeniu próby do tych samych kursów w GPS i DES. Następnie przetestowaliśmy opcjonalne czekanie do rozkładowej godziny rozpoczęcia każdego kursu i ponowiliśmy interwencje przy oryginalnych obiegach. Użyliśmy trzech dób 20.10, 27.10 i 06.11.2026, siedmiu wariantów i 30 sparowanych ziaren na dobę. Łącznie wykonaliśmy 630 przebiegów. [Protokół](../experiments/STARTY_301.md)

## Wspólna próba GPS i DES

Obserwacje przeszły istniejącą kanonizację zdarzeń, w tym wykluczenie kursów przypisanych do kilku pojazdów. Początkowe odjazdy porównujemy tylko tam, gdzie istnieje poprawny odjazd GPS z pierwszego przystanku. Osobna próba przyjazdów obejmuje wszystkie poprawne obserwacje na trasie 301. Każdy wariant dostaje identyczne klucze kursów i przystanków, a obserwacje służą wyłącznie do oceny.

| Doba | Początkowe odjazdy | Przyjazdy na trasie | Początkowe odjazdy GPS ponad minutę przed czasem |
| --- | ---: | ---: | ---: |
| 2026-10-20 | 85 | 2292 | 1,2% |
| 2026-10-27 | 72 | 1909 | 0,0% |
| 2026-11-06 | 72 | 1996 | 0,0% |

Łącznie porównaliśmy 229 początkowych odjazdów i 6197 przyjazdów. Najpierw liczymy błędy osobno dla każdej replikacji i doby, a potem uśredniamy po ziarnach i trzech dobach z równymi wagami.

## Skąd biorą się zbyt wczesne odjazdy?

W dotychczasowym modelu początek kursu wyznacza maksimum dostępności poprzedniego kursu i losowego resztkowego opóźnienia. Losowa reszta może być ujemna. Gdy pojazd jest gotowy odpowiednio wcześnie, model dopuszcza start przed czasem.

W wariancie z czekaniem opóźnienie początkowego odjazdu ograniczamy dodatkowo od dołu zerem. Zachowujemy dostępność pojazdu i wymagane minimum obrotu. Późniejsze ruszenie przesuwa kolejne zdarzenia kursu i może wpłynąć na dalsze kursy w obiegu. Regułę zastosowaliśmy do początków kursów w całej symulowanej sieci. Na przystankach pośrednich nadal obowiązuje dotychczasowy model.

| Miara na wspólnych obserwacjach | Dotychczasowy DES | DES z czekaniem |
| --- | ---: | ---: |
| MAE początkowego odjazdu [s] | 242,3 | 205,0 |
| Średni błąd początkowego odjazdu ze znakiem [s] | -207,2 | -162,1 |
| Początkowe odjazdy ponad minutę przed rozkładem | 18,4% | 0,0% |
| MAE przyjazdów na trasie [s] | 408,0 | 393,6 |

MAE początkowych odjazdów zmalał o 37,3 s, z opisowym 95-procentowym przedziałem od 36,3 do 38,3 s poprawy. MAE przyjazdów zmalał o 14,3 s, z przedziałem od 13,1 do 15,5 s. Przedziały uwzględniają wspólne losowanie indeksów ziaren, po uśrednieniu trzech ustalonych dób. Wynik dotyczy zmienności losowej modelu na tej próbie.

Pozostaje wyraźne niedoszacowanie początkowego spóźnienia. Średni błąd ze znakiem nadal wynosi -162,1 s, czyli model przeciętnie przewiduje odjazd wcześniej niż wystąpił on w GPS. Sama reguła czekania nie wystarcza do pełnego dopasowania rozkładu opóźnień początkowych.

## Narastanie opóźnienia podczas kursu

Dla 218 kursów zaobserwowaliśmy zarówno początkowy odjazd, jak i końcowy przyjazd. Odejmujemy opóźnienie początkowe od końcowego osobno w każdym kursie. DES oceniamy na dokładnie tych samych identyfikatorach.

| Doba | Kursy | Średni przyrost w GPS [s] | Średni przyrost w DES [s] | MAE przyrostu względem GPS [s] |
| --- | ---: | ---: | ---: | ---: |
| 20.10 | 83 | 431,6 | 469,5 | 479,3 |
| 27.10 | 69 | 626,0 | 471,6 | 511,4 |
| 06.11 | 66 | 505,9 | 483,8 | 468,5 |

Średnia z trzech dobowych przyrostów wynosi 521,2 s w GPS i 475,0 s w DES. MAE pojedynczego przyrostu wynosi 486,4 s. Model wymaga więc dalszej oceny zmienności czasu jazdy poszczególnych kursów.

Czekanie przed pierwszym odjazdem przesuwa początek i koniec kursu o ten sam czas. Przy stałych rozkładowych godzinach wyboru składników losowych nie zmienia przyrostu opóźnienia wewnątrz kursu. Obie wersje modelu mają zatem w tej tabeli identyczny wynik.

## Interwencje przy oryginalnych obiegach

Zachowujemy identyfikatory pojazdów, połączenia kolejnych kursów i ich liczbę. Warianty jazdy skracają modelowy czas przejazdu o 10% lub 20% na trzech wcześniej wybranych odcinkach 301, dla planowych odjazdów z odcinka między 15:00 a 19:00.

Dodatkowy zapas przy tych samych obiegach wymaga przesunięcia godzin. Dodajemy 2, 5 lub 8 min przed kursami 301 rozpoczynającymi się według oryginalnego planu między 15:00 a 19:00 i mającymi poprzednika. Każde takie przesunięcie przechodzi na wszystkie dalsze kursy tego pojazdu. Przy wielokrotnym zastosowaniu przesunięcia sumują się. Miary punktualności względem nowego planu trzeba zatem zestawić z faktyczną godziną przyjazdu względem pierwotnej oferty.

| Wariant | Średnie spóźnienie względem własnego planu [s] | Zmiana faktycznej godziny przyjazdu [s] | Dodatkowe pojazdogodziny [h/dobę] |
| --- | ---: | ---: | ---: |
| Czekanie, oryginalny rozkład | 298,2 | 0,0 | 0,0 |
| Jazda -10% | 294,4 | -3,8 | 0,0 |
| Jazda -20% | 290,8 | -7,5 | 0,0 |
| Zapas +2 min | 288,5 | 94,5 | 0,8 |
| Zapas +5 min | 280,3 | 242,6 | 2,0 |
| Zapas +8 min | 276,6 | 395,4 | 3,2 |

Punktem odniesienia jest wariant z czekaniem i oryginalnym rozkładem. Zmiana godziny przyjazdu obejmuje ten sam zbiór planowych przyjazdów 301 od drugiego przystanku, z równą wagą każdej doby. Dodatnia wartość oznacza późniejszy dojazd. Koszt opisuje wydłużenie planowej rozpiętości obiegów w całej sieci.

Skrócenie jazdy o 20% daje przyjazd średnio 7,5 s wcześniej, po uśrednieniu całej doby i obu kierunków. Średni rzeczywisty czas kursu skraca się o 10,3 s. Bezpośrednie usprawnienie obejmuje jedynie wskazane odcinki w czterogodzinnym oknie.

Zapas +5 min zmniejsza spóźnienie względem zmienionego planu z 298,2 do 280,3 s, ale autobus faktycznie przyjeżdża średnio 242,6 s później niż w wariancie z oryginalnym planem. Dla zapasu +8 min ta różnica wynosi 395,4 s. W tym sposobie organizacji większy zapas poprawia formalną punktualność kosztem przesunięcia oferty.

![MAE początkowych odjazdów i rzeczywista zmiana godziny przyjazdu w wariantach interwencji](../figures/m6/starts-301.png)

## Co wynika z tego porównania?

Reguła czekania usuwa wczesne starty z modelu i poprawia zgodność na tej samej próbie GPS, jednak model nadal za słabo odtwarza rzeczywiste spóźnienia początkowe. Kolejnym przedmiotem kalibracji powinien być rozkład opóźnienia początkowego oraz jego zależność od poprzedniego kursu.

Dodatkowy zapas przez przesuwanie odjazdów oraz zapas przez zmianę przydziału pojazdów z poprzedniego pilotażu to dwie różne interwencje. W pierwszym przypadku rośnie czas dojazdu względem pierwotnej oferty. W drugim zmienia się układ obiegów i może być potrzebny dodatkowy pojazd. W obu ocenę warto oprzeć na faktycznym czasie przyjazdu, punktualności i koszcie razem.

Miary zgodności z GPS opisują warianty modelu przed interwencją. Wyniki wariantów usprawnienia jazdy i zapasu są scenariuszami kontrfaktycznymi, dla których nie mamy obserwacji GPS po wdrożeniu. Parametrów ponownie nie dopasowywano. Ocena na końcowym zestawie danych pozostaje częścią zadania #92.

## Odtworzenie

[Agregaty, sparowane przedziały i wyniki dobowe](../benchmarks/starts-301.json) · [Konfiguracja źródeł i wariantów](../../configs/experiments/starts-301.json)

Reguła `not_before_schedule=True` jest opcjonalnym argumentem silnika chronologicznego. W istniejących wywołaniach domyślnie pozostaje False. Eksperyment używa osobnych katalogów wynikowych z kontrolą tożsamości źródeł, kodu i modeli.

```sh
uv run python tools/m6/starts_301.py --out data/processed/scenarios/starts-301-v1
uv run python tools/m6/report_starts_301.py data/processed/scenarios/starts-301-v1
```
