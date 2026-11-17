# Końcowe zakłócenia w sześciu lokalizacjach

Sprawdziliśmy, jak pojedyncze spowolnienie może opóźnić kolejne kursy tego samego pojazdu. Każdą lokalizację badaliśmy osobno: dodaliśmy 2, 5 albo 10 minut jazdy na jednym skierowanym odcinku. Zakłócenie obejmowało tylko przejazdy z rozkładowym odjazdem w oknie 16:30-17:00. Nie zmienialiśmy godzin odjazdów ani obiegów w planie.

Użyliśmy pełnego DES wybranego na SELECT, z oczekiwaniem na rozkładowy odjazd na początku każdego kursu. Dla każdej doby i każdego seeda kontrola oraz wszystkie interwencje korzystały z tych samych losowań. Kurs uznajemy za dotknięty, gdy na co najmniej jednym przystanku przyjeżdża o minimum 60 s później niż w kontroli. Kursy bezpośrednie przejeżdżają badany odcinek w oknie; kolejne kursy przejmują skutki przez obieg pojazdu.

Dobami oceny są 2026-11-07, 2026-11-08, 2026-11-09, 2026-11-13, 2026-11-14. Na każdą dobę przypada 30 sparowanych powtórzeń i 18 interwencji. Łącznie otrzymaliśmy 2700 porównań interwencji z kontrolą. Podane średnie najpierw uśredniają powtórzenia w dobie, a potem doby z równymi wagami.

![Liczba kolejnych opóźnionych kursów w zależności od dawki zakłócenia](../figures/final-v1/disruptions-dose.png)

Szare linie pokazują średnie dla poszczególnych dób. Pas pokazuje 95% przedział bootstrapowy uzyskany przez losowanie całych dób, z zachowaniem parowania lokalizacji. Obejmuje zmienność w tych pięciu dobach; przy dwóch dniach roboczych i trzech weekendowych nie opisuje stabilności sezonowej ani reprezentatywnego tygodnia.

## Zakłócenie o pięć minut

Tabela rozdziela kursy, które przejeżdżają utrudniony odcinek, od dalszych kursów tego samego pojazdu. Liczby są średnimi z powtórzeń i dób, dlatego mogą być ułamkowe. Ostatnia kolumna sumuje dodatkowe spóźnienie na końcach wszystkich kursów, a następnie przelicza sekundy na minuty; nie jest czasem oczekiwania pasażerów.

| Odcinek | Kursy eksponowane | Kursy bezpośrednio opóźnione | Kolejne opóźnione kursy | Suma na końcach kursów [min] |
| --- | ---: | ---: | ---: | ---: |
| Muzeum Narodowe -> Jubilat | 26,6 | 26,6 | 12,2 | 186,2 |
| Rondo Grunwaldzkie -> Konopnickiej | 19,2 | 19,2 | 10,8 | 137,8 |
| Plac Inwalidów -> AGH / UR | 19,2 | 19,2 | 5,9 | 122,4 |
| Rondo Ofiar Katynia -> Bronowice SKA | 10,0 | 10,0 | 3,4 | 64,6 |
| Góra Borkowska -> Borek Fałęcki | 9,4 | 9,4 | 2,9 | 59,3 |
| Nowy Kleparz -> Radio Kraków | 13,6 | 13,6 | 2,6 | 77,7 |

## Co wynika z porównania

Przy dawce pięciu minut najwięcej kolejnych kursów opóźnia odcinek Muzeum Narodowe -> Jubilat: średnio 12,2 kursu. Plac Inwalidów -> AGH / UR oraz Rondo Grunwaldzkie -> Konopnickiej mają tę samą średnią liczbę kursów bezpośrednio opóźnionych (19,2), ale skutek przechodzi odpowiednio na 5,9 i 10,8 kolejnego kursu. Sama liczba przejazdów odcinka nie wyjaśnia całego zasięgu skutków; znaczenie mają też dalsze obiegi i dostępne przerwy.

Dla dawki dziesięciu minut najwyższą średnią uzyskał odcinek Rondo Grunwaldzkie -> Konopnickiej: 18,7 kolejnego kursu. Kolejność lokalizacji zależy więc także od wielkości zakłócenia. To porównanie średnich z pięciu dób; nakładające się przedziały nie pozwalają traktować każdej różnicy jako jednoznacznej przewagi.

## Zakres wniosków

To eksperyment w zamrożonym modelu. Wyniki zależą od rozkładu, przerw między kursami i parametrów przekazywania opóźnienia. Nie uwzględniają reakcji dyspozytora, objazdów ani przenoszenia korka na inne odcinki. Lokalizacje zachowano z wcześniejszego protokołu; nie wybrano ich na podstawie końcowego rankingu skutków. Próg dotyczy dodatkowego opóźnienia względem kontroli, a nie opóźnienia względem rozkładu.

[Pełna tabela wszystkich dawek](../benchmarks/final-v1/disruptions-summary.csv), [wyniki dobowe](../benchmarks/final-v1/disruptions-daily.csv). Pliki zawierają także zasięg linii, czas ostatniego przekroczenia progu od 17:00 oraz liczbę obiegów kończących dobę z utrzymującym się skutkiem. W takim obiegu dalszy czas zaniku nie jest znany.
