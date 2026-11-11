# M5 #33 - sparowany smoke C2 z zakłóceniem

> **Wyniki historyczne DES - trwa przeliczenie.** Liczby z symulacji w tym raporcie powstały przed ujednoliceniem czekania na początku kursu i ponownym dopasowaniem. Nie są jeszcze oceną nowego modelu. Części oparte wyłącznie na GPS lub rozkładzie pozostają niezależne od tej poprawki. [Zakres i stan przeliczeń](PRZELICZENIE_STARTOW_DES.md).

## Zakres

Wykonano [zamrożony protokół smoke C2](../experiments/M5_33_C2_SMOKE.md): trzy dni 06/08/14.10.2026, city i network27, trzy odcinki źródłowe 194/494/179, wszystkie osiem mnożników rzeczywistej rezerwy oraz A=0/300 s. To 18 jednostek dnia/zakresu/źródła i 288 logicznych realizacji. N=1 na dzień jest diagnostyką, bez CI i bez oszacowania progu. Plany C2 i ich duży koszt opisuje [audyt rozkładów](M5_33_ROZKLAD_C2.md).

Pierwszy seed pochodzi z listy N=30 przy bazie 408. W obrębie dnia używamy jednego Noise na maksymalnym horyzoncie wszystkich planów; delta/eta i pole u są wspólne dla par. Nowe planowe godziny wybierają dryf i okna u. Modele rejestru nie są ponownie dopasowywane; gamma=0, min_travel_s=1 s. Bank calib na uciętych poprzednikach jest przenoszony jako rozkład opóźnień względem nowych godzin, co pozostaje założeniem warunkowym.

## Wynik kontroli

Wszystkie 288 realizacji spełniają minimum jazdy 1 s, minimum obrotu i brak nakładań kursów. Zapisane efekty poza źródłami i potomkami w wybranym grafie są zerowe z tolerancją 1 mikrosekundy. Dodatni szok nie daje ujemnego przyrostu. Wszystkie kontrole A=0 są tożsame z własnym baseline, a kontrola C2 m=1 ma zerowy kontrast zmiany planu względem siebie. Mianownik oryginalnej kohorty jest stały między mnożnikami i źródłami w danym zakresie i dniu.

Zweryfikowano SHA 19 partycji (inputs i 18 jednostek), zgodność kodu z tożsamością uruchomienia, konkretne klucze ekspozycji i nominalną dawkę. Zapisano 619038 pełnych zdarzeń wybranych kontroli; ich klucze zgadzają się z kompletnym planem zakresu. Wznowienie pozostawiło bez zmiany mtime 121 plików partycji. Wszystkie rzeczywiste komórki A=300 miały co najmniej jedną ekspozycję; przypadek braku ekspozycji sprawdzono testem syntetycznym, z zerowym efektem zamiast błędu.

Pełna regresja: 706 testów zaliczonych (98,16 s); Ruff oraz formatowanie produkcji i zmienionych testów bez uwag. Run SHA-256: `9d7d7c25baf49644b3f4ea8e13cbef0ed2b173c5d8e6510a7e6113c16cbcaeea`.

## Co można odczytać z przebiegu

Na odcinku kotwicy 179 w city 06.10: kontrola m=1 trafia bezpośrednio 13 kursów, a przyrost >=30 s obejmuje 14 kursów (13 bezpośrednich i jednego następcę). Przy m=2 szok trafia dziewięć kursów i tylko te dziewięć przekracza próg. Nominalna dawka spada z 3900 do 2700 s. Spadku 14 -> 9 nie można w całości przypisać lepszemu pochłanianiu - zmieniła się również ekspozycja.

Na odcinku kotwicy 194 w network27 06.10: dla m=1 szok trafia dwa kursy i dotyka trzech kursów przy progu 30 s; dla m=2 trafia trzy i dotyka czterech. Większa rezerwa nie daje tu monotonicznego spadku liczby dotkniętych kursów. Zmiana godzin zmienia skład źródeł, a nie tylko pochłanianie przy tych samych autobusach.

W całej siatce trzech dni city zasięg przy progu 30 s wynosi 6-94 kursów dla odcinka 194, 7-52 dla 494 i 9-102 dla 179. Te zakresy łączą różne mnożniki, dni i dawki; nie są CI, rankingiem linii ani estymacją progu. Dla network27 analogiczne zakresy to 2-52, 3-32 i 8-77. Kotwica nazywa odcinek, szok obejmuje wszystkie linie jadące tym odcinkiem w danym oknie.

Smoke przechodzi warunki inżynierskie. Do interpretacji progu nadal potrzebna jest oddzielna analiza przy zamrożonych źródłowych kursach albo badanie infrastrukturalnego szoku z jawną dawką i zmienioną ofertą. Samo zwiększenie N tego problemu nie rozwiąże. #33 pozostaje otwarte; nie wykonano pełnego N=30 ani refitu modelu.

## Interpretacja kontrastów

Shock porównuje A=300 z A=0 przy identycznym planie i losowaniach. Mianownik i zdarzenia kohorty wynikają z oryginalnych przyjazdów [07:00,23:00), nawet gdy nowe godziny wychodzą poza okno. Reserve_clock i Total_clock porównują rzeczywiste godziny przyjazdu do kontroli C2 m=1; obejmują przesunięcie rozkładu i nie są miarą poprawy punktualności. Normalizacja kontroli C2 nie jest niezmienionym GTFS.

Dawka nominalna jest równa 300 s razy liczba bezpośrednio trafionych zdarzeń odcinka w nowym oknie [07:00,07:30). Po zmianie planu trafione trip_id mogą się zmienić nawet przy tej samej liczbie kursów. Miary zasięgu trzeba czytać wraz z dawką, wejściem/wyjściem kluczy ekspozycji i kosztem planu. Zmniejszenie skutku przy mniejszej ekspozycji nie dowodzi lepszego wygaszania. Ten smoke nie realizuje jeszcze oddzielnego eksperymentu z zamrożonym zbiorem źródłowych kursów.

## Artefakty i odtworzenie

Katalog: `data/processed/scenarios/m5-reserve-shock-c2-smoke-v1`. Wejścia obejmują oryginalne plany trzech dni, bank calib, modele rejestru, protokoły i SHA. Partycje wynikowe zapisują metryki, chronologię i konkretne klucze ekspozycji dla każdego mnożnika. Zdarzenia utrwalamy wyłącznie dla m=1, A=0/300, pierwszego źródła i pierwszego dnia w obu zakresach. Pozostałe komórki zachowują pełne metryki i diagnostykę, bez wielokrotnego eksportu całych trajektorii.

```bash
uv run -m krakbus.scenarios.reserve_smoke --design docs/experiments/M5_33_PROTOKOL.yaml --output data/processed/scenarios/m5-reserve-shock-c2-smoke-v1
# Wznowienie wymaga tego samego kodu, protokołów i źródeł:
uv run -m krakbus.scenarios.reserve_smoke --design docs/experiments/M5_33_PROTOKOL.yaml --output data/processed/scenarios/m5-reserve-shock-c2-smoke-v1 --resume
```

Implementacja: [reserve_smoke.py](../../src/krakbus/scenarios/reserve_smoke.py). Testy: zmiana ekspozycji i brak dawki, pierwotna kohorta po przesunięciu poza okno, oddzielny kontrast godzin przyjazdu, ucięty poprzednik, odmowa za krótkiego pola u i zmienionej kolejności kluczy, jedno wspólne losowanie na najdłuższym planie, właściwy seed z N=30, wznowienie i wykrycie uszkodzonej partycji.

Pliki podsumowania: `checks.json`, `chronology.csv`, `exposure.csv`, `impact.csv`, `metrics.parquet` oraz wykresy `city_active_per_day-exposure-impact.png` i `network27-exposure-impact.png`. W katalogu zachowano skrypty `verify_smoke.py`, `generate_plots.py` i logi przebiegu; dane pozostają poza Gitem.
