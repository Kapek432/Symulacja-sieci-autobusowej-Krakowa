# Jak dobrze DES odtwarza przenoszenie opóźnień?

Po analizie TEST sprawdziliśmy osobno regułę odjazdu z pętli, przebieg całej doby i stabilność rankingu sześciu odcinków. Użyliśmy [modelu wybranego na SELECT](../../configs/final/v1/selected-model.yaml) bez ponownego dopasowania. Szczegóły zawierają sekcje 6.1.3 i 6.5.4 [sprawozdania](../raport/main.pdf).

## Od poprzedniego przyjazdu do następnego odjazdu

Z 81 168 par rozkładowych 45 392 miały wiarygodne czasy i ten sam pojazd. Po odrzuceniu 238 ujemnych przerw pozostały 45 154 pary. Dla każdej grupy planowych przerw pytamy, jak często kolejny kurs odjeżdżał co najmniej 2 min po czasie, gdy poprzedni przyjazd był spóźniony o co najmniej 10 min.

| Przerwa | Pary GPS | GPS | Reguła z przyjazdem GPS | Pary DES na przebieg | Pełny DES | DES minus GPS [pp] | Przedział 95% [pp] |
|---|---:|---:|---:|---:|---:|---:|---:|
| Poniżej 5 min | 70 | 100,00% | 100,00% | 18,5 | 100,00% | 0,00 | 0,00 do 0,00 |
| Od 5 do poniżej 10 min | 531 | 97,74% | 96,79% | 471,4 | 96,20% | -1,54 | -2,93 do +1,40 |
| Od 10 do poniżej 15 min | 1539 | 44,64% | 61,88% | 791,7 | 67,94% | +23,30 | +17,18 do +35,13 |
| Co najmniej 15 min | 5331 | 11,46% | 19,64% | 2576,5 | 12,60% | +1,14 | -1,73 do +4,81 |

W kontroli reguły podstawiamy spóźnienie przyjazdu z GPS. Odjazd jest opóźniony o co najmniej 120 s z prawdopodobieństwem 1, gdy wymusza to ograniczenie obrotu. W innych parach używamy prawdopodobieństwa przekroczenia progu przez losową poprawkę linii rozpoczynającej kurs. Przy przerwie od 10 do poniżej 15 min samo ograniczenie wymusiło późny odjazd w 905 parach. Średnia przewyższała GPS we wszystkich dziesięciu dobach.

W pełnym DES oba progi sprawdzamy w każdej realizacji. Do porównania wybieramy te same identyfikatory kursów, ale warunek poprzedniego spóźnienia sprawdzamy w każdym źródle oddzielnie. W środkowej grupie od 10 do poniżej 15 min symulacja rzadziej osiągała próg przyjazdu (8,08% wobec 15,71% z 9795 par). Pomimo większego odsetka warunkowego oba progi spełniało średnio 537,9 par w DES wobec 687 w GPS. Nie można przeliczyć tej różnicy wprost na skutki hipotetycznego incydentu.

W [tabeli zbiorczej](../benchmarks/post-test/propagation.csv) kolumna n liczy wszystkie pary w grupie. Kolumny gps_n i des_n liczą przyjazdy spełniające próg. Kolumny z końcówką _hits obejmują pary spełniające oba progi lub ich oczekiwaną liczbę dla reguły. Liczebności DES są podzielone przez 30. Dzielimy sumy po parach, zachowując wszystkie realizacje każdej doby razem. Przedziały to percentyle 2,5 i 97,5 z 10 000 wspólnych losowań całych dób ze zwracaniem, ziarno 421. Kolumny _empty liczą pominięte losowania z zerowym mianownikiem. Dla najkrótszych przerw w głównej analizie jedno losowanie nie miało par GPS.

[Wyniki dobowe](../benchmarks/post-test/propagation-daily.csv) zawierają warianty bez 704, dla par kolejnych również w obserwacjach i po przesunięciu samego przyjazdu GPS o 30 s w obie strony. Przy przesunięciu zachowujemy zbiór par po filtrze chronologii i ponownie stosujemy próg przyjazdu. [Podział według następnej linii](../benchmarks/post-test/by-route.csv) dotyczy przerw od 10 do poniżej 15 min. Kolumna excess to oczekiwana liczba późnych odjazdów według reguły pomniejszona o ich liczbę w GPS. Trzy największe dodatnie wkłady wyznaczają linie wyłączane pojedynczo w dodatkowych próbach.

## Czy zmiana tła zmienia ranking?

[Wyniki dla każdej dawki, lokalizacji i amplitudy](../benchmarks/post-test/rankings.csv) podają średnie liczby kursów, czas ostatniego dotkniętego przyjazdu w sekundach od 17:00 i rangi według liczby dalszych kursów. Dla każdej dawki kolejność odcinków przy 50% i 0% amplitudy była taka sama jak przy 100% (korelacja Spearmana 1). Rangi remisów są średnie. Przy braku zmienności korelacja pozostaje nieokreślona.

Losowy składnik wspólny mnożymy przez 1, 0,5 lub 0. Dla każdej amplitudy liczymy pełną kontrolę. Przy sprzężeniu równym zero zmiany po incydencie wystarczy przeliczyć w kursach objętych ekspozycją i ich następcach. Dodajemy stałą dawkę przed nałożeniem minimum jazdy 1 s. Nadwyżka czasu ponad zapas do bazowego odjazdu przechodzi na następny kurs. Planowe okno od 16:30 do chwili przed 17:00 i próg dodatkowej minuty względem kontroli są takie same jak w [głównym eksperymencie](zaklocenia-sieci.md).

## Odtworzenie

Potrzebne są obie części [lokalnego archiwum](../../README.md#odtworzenie-końcowych-wyników). Pierwszy skrypt zapisuje pośrednie pliki poza zamrożonymi katalogami. Drugi sprawdza liczebności GPS dla całej próby i po wyłączeniu 704 oraz porównuje liczby kursów i czas ostatniego skutku z 5400 archiwalnymi porównaniami przy pełnej amplitudzie. Polecenia uruchamia się z katalogu głównego projektu.

```bash
uv run --frozen python tools/reproduce_final.py --phase verify
uv run --frozen python tools/calibration/run_post_test.py --output data/processed/post-test --workers 4
uv run --frozen python tools/reports/publish_post_test.py --source data/processed/post-test
```

Skrypty używają dziesięciu zwykłych dób TEST i ziaren 60101-60130 przeliczanych przez CalibrationContext.day_seed. Tabele zawierają dane do odtworzenia porównań z raportu. Słupki na slajdzie 3 pochodzą z [tabeli GPS](../benchmarks/final-v1/propagation-test-summary.csv) dla ordinary, chronological_vehicle, all i 10+.
