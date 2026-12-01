# Model DES i jego ocena

Model opisuje sieć przystanków jako skierowany graf. Każdy odcinek łączy dwa kolejne przystanki w kursie. Rozkład określa planowe godziny, a obieg pojazdu wskazuje, który kurs autobus wykona później. Symulacja zapisuje przyjazdy i odjazdy w sekundach względem początku doby obsługi.

Czas jazdy na odcinku to czas planowy powiększony o przyrost opóźnienia, z dolną granicą 1 s. Przyrost ma postać `a × t / 60 + e + u + η`, gdzie `t` oznacza planowy czas jazdy w sekundach, `a` dryf zależny od linii i pory dnia w sekundach na minutę, `e` efekt doby, `u` wspólne zakłócenie, a `η` szum indywidualny. W pełnym DES przejazdy tym samym skierowanym odcinkiem w tym samym oknie rozkładowym otrzymują wspólną wartość `u`.

Na pętli część opóźnienia może pochłonąć przerwa w obiegu. Opóźnienie startu to maksimum z zera, losowej poprawki oraz sumy opóźnienia poprzednika i wymaganego postoju pomniejszonej o przerwę zaplanowaną w rozkładzie. Na przykład przy spóźnieniu 5 min oraz 4 min planowej przerwy i 2 min wymaganego postoju, kolejny odjazd musi wypaść co najmniej 3 min po planie. Po rozpoczęciu kursu autobus może dojechać na przystanek przed rozkładem. Osobne sprzężenie zależne od odstępu między autobusami miało w końcowej konfiguracji parametr równy zero.

## Kalibracja, wybór i ocena

1. **CALIB.** Dopasowujemy parametry do statystyk przyrostu opóźnienia i przejść między kursami. Najpierw powstają parametry wspólne, potem grupowe i lokalne dla linii z dostateczną liczbą obserwacji. Statystyki i wagi celu pochodzą z danych treningowych.
2. **SELECT.** Porównujemy pełny DES i DES bez wspólnych zakłóceń według średniego dobowego RMSE. Wybrany wariant utrwalamy wraz z parametrami i identyfikacją wejść.
3. **TEST.** Porównujemy zamrożone warianty, rozkład, opóźnienia z modelu autoregresyjnego (AR) i z modelu empirycznego. AR wykorzystuje wcześniejsze opóźnienie kursu, a model empiryczny losuje przyrosty z danych treningowych. Wszystkie warianty oceniamy na tych samych przyjazdach GPS. [Wyniki porównania](../results/ocena-modeli.md)

Warstwy i protokoły końcowej serii są pod [`configs/final/v1/`](../../configs/final/v1). Sekwencja przygotowania wejść jest w [opisie zamrożenia](../data/zamrozenie.md). Na tych wejściach etap `corridor` uruchamia dopasowania wspólne, które są podstawą warstw grupowych i lokalnych.

~~~bash
uv run --frozen python tools/calibration/run_final_freeze.py --phase corridor
~~~

Kolejne operacje opisują skrypty [rozszerzenia dopasowania wspólnego i grupowego](../../tools/calibration/refine_final_corridor.py), [zamrożenia warstw i prognoz transferu](../../tools/calibration/run_final_spatial.py) oraz [dopasowań lokalnych](../../tools/calibration/run_final_locals.py). W badaniu utrwaliliśmy prognozy transferu przed dopasowaniem sześciu linii odłożonych do tego porównania.

Z gotowym rejestrem i danymi modeli odniesienia uruchomienie SELECT na bazowych wejściach opisuje pierwsze polecenie. Drugie ocenia model wskazany w decyzji SELECT na bazowym TEST. Pełny, rozszerzony TEST odtwarza się z obu zamrożonych zestawów według [README](../../README.md#odtworzenie-końcowych-wyników).

~~~bash
uv run --frozen python tools/calibration/run_final_selection.py
uv run --frozen python tools/calibration/run_final_test.py
~~~

Jeśli chcesz sprawdzić działanie DES bez archiwum, zacznij od [krótkiej symulacji na danych testowych](../../README.md#przykład-des-i-kontrola-opublikowanych-wyników). Historyczna [konfiguracja 179](../../configs/replay/179_chronological.yaml) służy do odtwarzania pierwotnego wycinka porównawczego w Unity. Aktualne sceny testowe korzystają z pełnego przebiegu, z którego wyodrębniono tę linię.

Szczegóły równań, rozdziałów badania i miar opisuje [sprawozdanie](../raport/main.pdf). [Instrukcja eksperymentów](eksperymenty.md) wskazuje polecenia do scenariuszy.
