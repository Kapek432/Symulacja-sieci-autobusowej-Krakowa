# Plan badawczy do sprawozdania końcowego

**Proponowany tytuł:** Propagacja opóźnień i odporność sieci autobusowej Krakowa na zakłócenia. Analiza danych GPS i symulacja zdarzeń dyskretnych.

Badanie łączy trzy kroki. Najpierw opisujemy przenoszenie opóźnień na podstawie danych rzeczywistych. Następnie sprawdzamy, z jaką dokładnością symulacja zdarzeń dyskretnych (DES) odtwarza przyjazdy i zależności między kursami. Na końcu badamy, jak w modelu rozchodzą się skutki zakłóceń.

## Wykonana końcowa seria

Końcowa ocena obejmuje dane do doby obsługi 19 listopada. Chronologiczny podział zawiera 19 zwykłych dób CALIB, dziewięć SELECT, dziesięć zwykłych TEST i trzy nietypowe TEST. Parametry i wybór modelu ustalono przed oceną. [Wyniki, źródła i polecenia](../results/FINAL_WYNIKI.md).

## Pytania badawcze i materiał dowodowy

1. **Ile opóźnienia przechodzi na następny kurs przy różnym zapasie?** [GPS na TEST](../results/FINAL_PROPAGACJA_TEST.md), z liczebnościami, kontrolą chronologii i bez 704. Zależność obserwacyjna, bez wniosku przyczynowego. [Audyt źródeł](../results/FINAL_AUDYT_CHRONOLOGII.md) obejmuje także rzeczywiste wsparcie CALIB.
2. **Jak dokładnie DES odtwarza przyjazdy i rozkład opóźnień?** [Sześć modeli](../results/FINAL_TEST_MODELI.md), [wyniki według linii i przekroje](../results/FINAL_POROWNANIE_SZCZEGOLOWE.md), [rozkłady realizacji](../results/FINAL_ROZKLADY_OPOZNIEN.md), [transfer sześciu linii](../results/FINAL_TRANSFER_LINII.md). Średnia prognoza i losowa realizacja są różnymi obiektami oceny.
3. **Co wnoszą obiegi i wspólne zakłócenia?** Ablacje w głównym TEST oraz [390 par na wspólnych odcinkach](../results/FINAL_WSPOLNE_ODCINKI.md). Warunkowe odsetki propagacji DES na parach wybranych według GPS i korelacje wynikające wyłącznie ze zmiany linii w obiegu pozostają do osobnej końcowej oceny.
4. **Jak lokalizacja i dawka wpływają na zasięg zakłócenia?** [Sześć lokalizacji i dawki 2/5/10 min](../results/FINAL_ZAKLOCENIA.md) oraz [rankingi](../results/FINAL_RANKINGI_PODATNOSCI.md). Wskaźniki przeliczono retrospektywnie według wcześniejszych wzorów. Wyniki są skutkami w modelu, bez potwierdzenia rzeczywistym incydentem.

## Zastosowania i diagnostyka

- [Zapas 301](../results/FINAL_PRZERWY_301.md): punktualność wobec planu, zmiana rzeczywistego przyjazdu i koszt.
- [Rezerwa](../results/FINAL_AUTOBUS_REZERWOWY.md): oferta odjazdów jednego terminalu, bez pełnej jazdy i dyżuru.
- [Nowa linia do Areny](../results/FINAL_LINIA_ARENA.md): bezpośrednia oferta i koszt na dziesięciu zwykłych dobach TEST. Historyczne porównanie Studio-Arena z dojściami, tramwajami i przesiadkami pozostaje osobne, dla 6, 8 i 14 października.
- [Historie dopasowania](../results/FINAL_DIAGNOSTYKA_DOPASOWANIA.md) i [Monte Carlo](../results/FINAL_STABILNOSC_MC.md): ograniczenia budżetu i losowań, bez dostrajania po TEST.

## Pozostałe elementy sprawozdania

Przegląd i porównanie z literaturą, redakcja oraz odtwarzalność pakietu. Hipoteza zbijania pozostaje pomocnicza, bez końcowego skanu dodatniego sprzężenia. Protokół dodatkowych pięciu nowych dni roboczych dla 195/301/610 nie został domknięty po zamknięciu zbioru; obecnego TEST nie przedstawiamy jako jego realizacji. Nowa rekonstrukcja GPS wymagałaby osobnej wersji danych i kalibracji.
