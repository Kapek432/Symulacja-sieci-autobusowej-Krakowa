# Dokładność DES względem rozkładu jazdy

## Aktualizacja 12.11.2026

Na tych samych 704 844 przyjazdach pełny DES po ponownym dopasowaniu miał MAE 312,3 s, a rozkład 312,4 s. Opisowy przedział różnicy po dniach obejmuje zero. DES bez wspólnych zakłóceń miał MAE 298,7 s, ale mocniej zaniżał skalę dużych odchyleń. Przeliczone zestawienie podaje metody ważenia i niepewność.

[Aktualne porównanie modeli](POROWNANIE_MODELI_CALEJ_SIECI.md) - [pełny stan i zakres przeliczeń](PRZELICZENIE_STARTOW_DES.md).

## Archiwum wyników sprzed poprawki startów

Poniższe liczby DES dokumentują wcześniejszą wersję modelu i nie opisują nowego rejestru. Części oparte wyłącznie na GPS lub rozkładzie nie zależą od reguły startów.

Na 704 844 obserwacjach przyjazdu porównaliśmy trzy wartości: rozkładowy czas przyjazdu, przyjazd w pełnym chronologicznym DES i przyjazd w DES bez wspólnego składnika zakłóceń. W każdym porównaniu użyliśmy tych samych obserwacji GPS oraz odpowiadających im kursów i przystanków. Doby to 28-30 października oraz 3-4 listopada 2026 r., odłożone wcześniej do oceny sieci. Przebiegi korzystają z tego samego rejestru parametrów i sparowanych losowań co [porównanie wspólnego składnika](WSPOLNE_ZAKLOCENIA_DES.md).

Dla każdego przyjazdu błąd to czas przewidywany minus czas GPS. Dodatnia wartość oznacza przewidywanie przyjazdu później, ujemna wcześniej. Raportujemy średni błąd ze znakiem oraz średni błąd bezwzględny (MAE). Najpierw liczymy błędy w każdej replikacji, potem je uśredniamy. Przy łączeniu dób ważymy błędy liczbą przyjazdów. Różnicę MAE względem rozkładu opisujemy 95-procentowym przedziałem bootstrapowym z 5000 losowań indeksów replikacji dla ustalonej próby pięciu dób.

Dodatkowo dla każdej doby liczymy medianę i 90. percentyl bezwzględnego odchylenia od rozkładu, osobno w GPS i w DES. Wartości DES uśredniamy po replikacjach. Wynik zbiorczy jest średnią z pięciu dobowych kwantyli. Ta część opisuje skalę odchyleń generowanych przez model, podczas gdy MAE dotyczy zgodności czasów tych samych przyjazdów.

## Wyniki

![Różnica MAE względem rozkładu i 90. percentyl bezwzględnego odchylenia od planu według doby](../figures/m6/arrival-accuracy.png)

- **Rozkład jazdy.** MAE wyniósł 312,4 s (5 min 12 s), a średni błąd ze znakiem wyniósł -195,3 s.
- **Pełny DES.** MAE wyniósł 320,8 s (5 min 21 s). To o 8,4 s więcej niż dla rozkładu (2,7%, opisowy 95% przedział dla różnicy 6,1-10,8 s). Średni błąd ze znakiem wyniósł -82,9 s. W dwóch z pięciu dób MAE był niższy niż dla rozkładu.
- **DES bez wspólnego składnika.** MAE wyniósł 308,7 s (5 min 9 s). To o 3,7 s mniej niż dla rozkładu (1,2%, opisowy 95% przedział dla różnicy -6,4 do -0,8 s). Średni błąd ze znakiem wyniósł -91,3 s. W trzech z pięciu dób MAE był niższy niż dla rozkładu.

Różnica zależała od doby. Dla pełnego DES wynosiła od -3,3 do +26,5 s, a dla wariantu uproszczonego od -15,1 do +12,9 s. W obu dobach listopadowych sam rozkład miał niższy MAE od obu wariantów. Pełny DES ograniczył przeciętne przewidywanie przyjazdu za wcześnie, ale jednocześnie zwiększył średnią wielkość błędu.

Średnie z dobowych median i 90. percentyli bezwzględnego odchylenia od planu wyniosły odpowiednio **135,4 i 633,4 s dla GPS**, **126,1 i 422,9 s dla pełnego DES** oraz **109,4 i 382,7 s dla wariantu uproszczonego**. Oba warianty miały niższy 90. percentyl od GPS w każdej dobie. Pełny DES był bliżej GPS dla obu tych miar. [Pełne agregaty i wyniki według dób](../benchmarks/arrival-accuracy.json)

## Odtworzenie

Uruchomienie wariantów opisano w [porównaniu wspólnego składnika](WSPOLNE_ZAKLOCENIA_DES.md#odtworzenie). Te same partycje zawierają metryki rozkładu oraz obu wariantów DES.

```sh
uv run python tools/reports/render_arrival_accuracy.py \
  --protocol configs/experiments/m6_20261107/city-evaluation.json \
  --results data/processed/m6-20261107-v1/shared-ablation-v2 \
  --summary docs/benchmarks/arrival-accuracy.json \
  --figure docs/figures/m6/arrival-accuracy.png
```
