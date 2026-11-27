# Plan oddania projektu

Ustalenia po spotkaniu 27 listopada 2026 r. Priorytetowe zadania mają na GitHubie etykietę [priorytet: oddanie](https://github.com/Kapek432/Symulacja-sieci-autobusowej-Krakowa/labels/priorytet%3A%20oddanie). Szczegóły wcześniejszych badań pozostają w [planie badawczym](raport/PLAN_BADAWCZY.md).

## 1. Raport i interpretacja wyników

- [ ] Zostawić około 30% głównej treści na wprowadzenie, kontekst, dane i najważniejsze założenia metody. Większość miejsca przeznaczyć na wyniki, ich interpretację i wnioski. Jako pierwsze miejsca do skrócenia przejrzeć powtórzenia między celem i charakterystyką problemu oraz między wynikami i dyskusją. Wzorzec AGH wyznacza zakres treści. Pokrewne rozdziały można połączyć, zachowując czytelną granicę między doborem modelu, końcową oceną i eksperymentami.
- [ ] Rozszerzyć i powiązać z tekstem bibliografię dotyczącą punktualności i regularności transportu publicznego, zapasu w rozkładach, przenoszenia opóźnień, odporności sieci i oceny zmian oferty. Przy omawianiu źródła wskazać, w czym jego metoda lub wyniki pomagają zrozumieć nasze badanie. Przy planach inwestycyjnych korzystać z dokumentów i komunikatów miasta, ZTP lub BIP.
- [ ] Dodać sekcję „Wkład autorów”. Dla Kacpra Lipca, Bartosza Lecha i Kamila Trojana opisać odpowiedzialność i konkretne wykonane prace. Przygotować zestawienie z PR-ów i dziennika, a następnie potwierdzić je z całą trójką, uwzględniając pracę zespołową i wkład poza Git.
- [ ] Zrobić spis wszystkich eksperymentów wykorzystanych w raporcie. Każdy podsumować w 2-3 własnych akapitach. Zacząć od pytania, przed którym stoi organizator, operator lub pasażer. Pokazać wynik z konkretną liczbą i odnośnikiem do dowodu. Na końcu opisać nakład, kompromis i warunki decyzji. Zastosować to też do analiz takich jak propagacja w GPS, krótkie odstępy i porównania modeli, gdzie praktyczny wniosek dotyczy sposobu planowania lub doboru narzędzia.

**Przykład do rozwinięcia w raporcie.** Na linii 301 wariant dodania pięciu minut przerwy wymagał dodatkowych 1,5 pojazdogodziny na dobę, a przyjazdy przesunął średnio o ok. 4 min 32 s. Punktualność względem zmienionego planu pozostała na zbliżonym poziomie. W badanym wariancie organizator przeznacza więc więcej czasu pracy pojazdów na ofertę z późniejszymi przyjazdami i bez poprawy punktualności. [Wyniki scenariusza 301](results/FINAL_PRZERWY_301.md).

Zgłoszenia [#37 Raport](https://github.com/Kapek432/Symulacja-sieci-autobusowej-Krakowa/issues/37), [#46 Skład i wkład autorów](https://github.com/Kapek432/Symulacja-sieci-autobusowej-Krakowa/issues/46) i [#106 Wnioski do eksperymentów](https://github.com/Kapek432/Symulacja-sieci-autobusowej-Krakowa/issues/106).

## 2. Rozeznanie i wybór nowych eksperymentów

- [ ] **Pomysły oparte na planach Krakowa.** Przejrzeć oficjalne plany zmian tras i częstotliwości oraz inwestycje mogące zmienić ofertę autobusową. Przy każdym kandydacie ustalić status, odróżnić zmiany już obecne w zamrożonym rozkładzie od planowanych oraz sprawdzić dostępność rozkładów, tras, przystanków i danych do oszacowania nakładu. **Przykładowa propozycja:** porównanie wariantów dowozu autobusem do przyszłego przystanku SKA Prądnik Czerwony, z oceną oczekiwania na przesiadkę oraz potrzebnej liczby pojazdów. [Umowa na przystanek SKA](https://krakow.pl/dzielnica_iii_pradnik_czerwony/343924,2316,komunikat,ska_krakow_pradnik_czerwony_coraz_blizej__umowa_podpisana.html), [plan zmian siatki KMK](https://krakow.pl/aktualnosci/331707,1912,komunikat,czesciej__wygodniej__lepiej__krakow_przedstawia_przyszla_siatke_polaczen_komunikacji_miejskiej.html), [SUMP Metropolii Krakowskiej](https://www.bip.krakow.pl/?metka=1&sub_dok_id=183504).
- [ ] **Pomysły dotyczące pracy autobusów.** Przejrzeć istniejące wyniki i literaturę pod kątem decyzji, których jeszcze nie badaliśmy, np. przesunięcia odjazdów dla lepszych przesiadek albo zmian częstotliwości przy tym samym budżecie pracy pojazdów. **Przykładowa propozycja:** przeniesienie części istniejącego zapasu między kursami, np. na linii 301, przy zachowaniu liczby kursów, pojazdów, czasu ich zajęcia i minimalnego obrotu.
- [ ] **Porównać propozycje i dopiero wybrać tematy do obliczeń.** Dla każdej zapisać decyzję, której mogą pomóc wyniki, przewidywanych odbiorców, wariant odniesienia, mierzalne korzyści i nakłady, dostępność danych oraz koszt przygotowania analizy. Przedstawić zespołowi krótką listę z uzasadnieniem rekomendacji.

Przed uruchomieniem zapisać punkt odniesienia, warianty, miary i reguły wyboru. W miarę dostępności danych korzystać z zamrożonych parametrów, tych samych dni i losowań w porównywanych wariantach. Przy braku danych o popycie wnioski dotyczą dostępnej oferty i badanych relacji. Czas pracy i liczba pojazdów opisują nakład operacyjny, a wycena w złotych wymaga źródeł stawek. Przy analizie inwestycji rozstrzygamy pytanie o obsługę transportem, a pełna ocena ekonomiczna wymaga m.in. danych o popycie, kosztach i korzyściach inwestycji.

Zgłoszenia [#107 Rozeznanie planów miasta](https://github.com/Kapek432/Symulacja-sieci-autobusowej-Krakowa/issues/107) i [#108 Rozeznanie pomysłów operacyjnych](https://github.com/Kapek432/Symulacja-sieci-autobusowej-Krakowa/issues/108).

## 3. Instrukcja uruchomienia

- [ ] Uzupełnić główne README o krótką ścieżkę dla prowadzącego. Podać wymagania, potrzebne pliki i polecenia oraz jak sprawdzić, czy przykład się uruchomił. Wskazać sposób uruchomienia modelu na przykładzie oraz odnośniki do panelu, Unity, budowy PDF i pełnego odtwarzania.
- [ ] Zaznaczyć, które kroki działają z publicznymi artefaktami, a które wymagają lokalnego archiwum. Sprawdzić instrukcję z czystej kopii, a przed oddaniem powtórzyć próbę w katalogu rozpakowanego ZIP-a.

Zgłoszenie [#38 Instrukcja uruchomienia i odtwarzalność](https://github.com/Kapek432/Symulacja-sieci-autobusowej-Krakowa/issues/38).

## 4. Prezentacja

- [ ] Przygotować 8-10 slajdów. Propozycja dziewięciu slajdów: problem decyzyjny, pytania projektu, dane i metoda, wiarygodność modelu, skutki zakłóceń, decyzja operacyjna, decyzja dotycząca zmiany oferty, zestawienie korzyści i nakładów, rekomendacja z ograniczeniami.
- [ ] Konspekt oprzeć na 2-3 najlepiej udokumentowanych przypadkach. Na każdym pokazać jedną centralną liczbę, mapę lub wykres i wyjaśnić, co można zdecydować na tej podstawie. Po redakcji wniosków przygotować finalne slajdy i przeprowadzić próbę zespołową.
- [ ] Obejrzeć całe nagranie Unity dołączane do sprawozdania. Sprawdzić, czy pokazuje działające sceny i różne widoki, w tym MSIP, oraz czy interfejs jest czytelny. Zweryfikować odtwarzanie z folderu materiałów, odnośnik w raporcie i rozmiar filmu. Ewentualne poprawki zapisać z minutami nagrania. Wersję do oddania uzgodnić przy składaniu paczki.

Zgłoszenia [#39 Prezentacja](https://github.com/Kapek432/Symulacja-sieci-autobusowej-Krakowa/issues/39) i [#109 Przegląd nagrania Unity](https://github.com/Kapek432/Symulacja-sieci-autobusowej-Krakowa/issues/109).

## 5. Końcowe porządki i ZIP poniżej 100 MB

- [ ] Po zamknięciu raportu, prezentacji i instrukcji przygotować spis plików wraz z rozmiarami oraz propozycję zawartości ZIP-a. Wykaz plików do wyłączenia z paczki i wykaz zmian w repo przygotować osobno.
- [ ] Kacper Lipiec podejmuje ostateczne decyzje o zakresie czyszczenia i zawartości paczki. Po akceptacji wykonać uzgodnione porządki, przygotować ZIP mniejszy niż 100 MB, przetestować integralność archiwum i uruchomienie po rozpakowaniu.

Zgłoszenie [#40 Pakiet oddania](https://github.com/Kapek432/Symulacja-sieci-autobusowej-Krakowa/issues/40).

## Kolejność

Zacząć od spisu eksperymentów i redakcji wniosków na podstawie gotowych wyników. Równolegle zebrać propozycje nowych analiz, sprawdzić instrukcję i przejrzeć film Unity. Po porównaniu propozycji wybrać tematy do obliczeń. Następnie uzupełnić raport, zamknąć prezentację i przeprowadzić próbę. Paczkę przygotować na końcu po decyzji o jej składzie i porządkach w repo.
