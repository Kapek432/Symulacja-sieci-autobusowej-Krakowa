# Plan oddania projektu

Ustalenia po spotkaniu 27 listopada 2026 r. Priorytetowe zadania mają na GitHubie etykietę [priorytet: oddanie](https://github.com/Kapek432/Symulacja-sieci-autobusowej-Krakowa/labels/priorytet%3A%20oddanie). Szczegóły wcześniejszych badań pozostają w [planie badawczym](raport/PLAN_BADAWCZY.md).

## 1. Raport i interpretacja wyników

- [ ] Zostawić około 30% głównej treści na wprowadzenie, kontekst, dane i najważniejsze założenia metody. Większość miejsca przeznaczyć na wyniki, ich interpretację i wnioski. Jako pierwsze miejsca do skrócenia przejrzeć powtórzenia między celem i charakterystyką problemu oraz między wynikami i dyskusją. Wzorzec AGH wyznacza zakres treści. Pokrewne rozdziały można połączyć, zachowując czytelną granicę między doborem modelu, końcową oceną i eksperymentami.
- [ ] Rozszerzyć i powiązać z tekstem bibliografię dotyczącą punktualności i regularności transportu publicznego, zapasu w rozkładach, przenoszenia opóźnień, odporności sieci i oceny zmian oferty. Przy omawianiu źródła wskazać, w czym jego metoda lub wyniki pomagają zrozumieć nasze badanie. Przy planach inwestycyjnych korzystać z dokumentów i komunikatów miasta, ZTP lub BIP.
- [ ] Dodać sekcję „Wkład autorów”. Dla Kacpra Lipca, Bartosza Lecha i Kamila Trojana opisać odpowiedzialność i konkretne wykonane prace. Przygotować zestawienie z PR-ów i dziennika, a następnie potwierdzić je z całą trójką, uwzględniając pracę zespołową i wkład poza Git.
- [ ] Zrobić spis wszystkich eksperymentów wykorzystanych w raporcie. Każdy podsumować w 2-3 własnych akapitach. Zacząć od pytania, przed którym stoi organizator, operator lub pasażer. Pokazać wynik z konkretną liczbą i odnośnikiem do dowodu. Na końcu opisać nakład, kompromis i warunki decyzji. Zastosować to też do analiz takich jak propagacja w GPS, krótkie odstępy i porównania modeli, gdzie praktyczny wniosek dotyczy sposobu planowania lub doboru narzędzia.

**Przykład do rozwinięcia w raporcie.** Na linii 301 wariant dodania pięciu minut przerwy wymagał dodatkowych 1,5 pojazdogodziny na dobę, a przyjazdy przesunął średnio o ok. 4 min 32 s. Punktualność względem zmienionego planu pozostała na zbliżonym poziomie. W badanym wariancie organizator przeznacza więc więcej czasu pracy pojazdów na ofertę z późniejszymi przyjazdami i bez poprawy punktualności. Wynik przemawia za sprawdzeniem, czy można przesunąć część już dostępnego zapasu między kursami bez zwiększania nakładu. [Wyniki scenariusza 301](results/FINAL_PRZERWY_301.md).

Zgłoszenia [#37 Raport](https://github.com/Kapek432/Symulacja-sieci-autobusowej-Krakowa/issues/37), [#46 Skład i wkład autorów](https://github.com/Kapek432/Symulacja-sieci-autobusowej-Krakowa/issues/46) i [#106 Wnioski do eksperymentów](https://github.com/Kapek432/Symulacja-sieci-autobusowej-Krakowa/issues/106).

## 2. Nowe eksperymenty z decyzją do podjęcia

- [ ] **Obsługa rzeczywistej inwestycji.** Zacząć od przyszłego przystanku kolejowego SKA Prądnik Czerwony, dla którego miasto poinformowało o podpisaniu umowy. Zbadać, czy dowóz autobusem można poprawić korektą godzin lub trasy istniejącej linii albo dodatkowymi kursami. Porównać próbki podróży przy obecnej ofercie autobusowej i przy wybranej zmianie, przy tych samych założeniach o przyszłym węźle. Mierzyć dojście, oczekiwanie, możliwe przesiadki oraz czas pracy i liczbę pojazdów. Przyszły rozkład kolei i sposób dojścia trzeba potwierdzić albo jawnie przyjąć do analizy wariantowej. Warianty zespołu opisać jako propozycje. Wybór alternatywnego tematu oprzeć na zweryfikowanym etapie zmian siatki KMK i danych potrzebnych do porównania. [Umowa na przystanek SKA](https://krakow.pl/dzielnica_iii_pradnik_czerwony/343924,2316,komunikat,ska_krakow_pradnik_czerwony_coraz_blizej__umowa_podpisana.html), [plan zmian siatki KMK](https://krakow.pl/aktualnosci/331707,1912,komunikat,czesciej__wygodniej__lepiej__krakow_przedstawia_przyszla_siatke_polaczen_komunikacji_miejskiej.html), [SUMP Metropolii Krakowskiej](https://www.bip.krakow.pl/?metka=1&sub_dok_id=183504).
- [ ] **Przesunięcie zapasu czasu przy tym samym nakładzie.** Sprawdzić, czy przeniesienie części istniejących przerw między kursami może ograniczyć długie oczekiwanie, zachowując liczbę kursów, pojazdów w szczycie, czas ich zajęcia i minimalny obrót. Pierwszy przypadek to linia 301. Porównać przerwy między odjazdami, przesunięcia godzin względem pierwotnego planu oraz to, które pory i kierunki zyskują lub tracą.

Przed uruchomieniem zapisać punkt odniesienia, warianty, miary i reguły wyboru. W miarę dostępności danych korzystać z zamrożonych parametrów, tych samych dni i losowań w porównywanych wariantach. Przy braku danych o popycie wnioski dotyczą dostępnej oferty i badanych relacji. Czas pracy i liczba pojazdów opisują nakład operacyjny, a wycena w złotych wymaga źródeł stawek. Przy analizie inwestycji rozstrzygamy pytanie o obsługę transportem, a pełna ocena ekonomiczna wymaga m.in. danych o popycie, kosztach i korzyściach inwestycji.

Zgłoszenia [#107 Inwestycja miejska](https://github.com/Kapek432/Symulacja-sieci-autobusowej-Krakowa/issues/107) i [#108 Zapas przy tym samym nakładzie](https://github.com/Kapek432/Symulacja-sieci-autobusowej-Krakowa/issues/108).

## 3. Instrukcja uruchomienia

- [ ] Uzupełnić główne README o krótką ścieżkę dla prowadzącego. Podać wymagania, potrzebne pliki i polecenia oraz jak sprawdzić, czy przykład się uruchomił. Wskazać sposób uruchomienia modelu na przykładzie oraz odnośniki do panelu, Unity, budowy PDF i pełnego odtwarzania.
- [ ] Zaznaczyć, które kroki działają z publicznymi artefaktami, a które wymagają lokalnego archiwum. Sprawdzić instrukcję z czystej kopii, a przed oddaniem powtórzyć próbę w katalogu rozpakowanego ZIP-a.

Zgłoszenie [#38 Instrukcja uruchomienia i odtwarzalność](https://github.com/Kapek432/Symulacja-sieci-autobusowej-Krakowa/issues/38).

## 4. Prezentacja

- [ ] Przygotować 8-10 slajdów. Propozycja dziewięciu slajdów: problem decyzyjny, pytania projektu, dane i metoda, wiarygodność modelu, skutki zakłóceń, decyzja operacyjna, decyzja dotycząca zmiany oferty, zestawienie korzyści i nakładów, rekomendacja z ograniczeniami.
- [ ] Konspekt oprzeć na 2-3 najlepiej udokumentowanych przypadkach. Na każdym pokazać jedną centralną liczbę, mapę lub wykres i wyjaśnić, co można zdecydować na tej podstawie. Po redakcji wniosków przygotować finalne slajdy i przeprowadzić próbę zespołową.

Zgłoszenie [#39 Prezentacja](https://github.com/Kapek432/Symulacja-sieci-autobusowej-Krakowa/issues/39).

## 5. Końcowe porządki i ZIP poniżej 100 MB

- [ ] Po zamknięciu raportu, prezentacji i instrukcji przygotować spis plików wraz z rozmiarami oraz propozycję zawartości ZIP-a. Wykaz plików do wyłączenia z paczki i wykaz zmian w repo przygotować osobno.
- [ ] Kacper Lipiec podejmuje ostateczne decyzje o zakresie czyszczenia i zawartości paczki. Po akceptacji wykonać uzgodnione porządki, przygotować ZIP mniejszy niż 100 MB, przetestować integralność archiwum i uruchomienie po rozpakowaniu.

Zgłoszenie [#40 Pakiet oddania](https://github.com/Kapek432/Symulacja-sieci-autobusowej-Krakowa/issues/40).

## Kolejność

Zacząć od spisu eksperymentów i redakcji wniosków na podstawie gotowych wyników. Równolegle zweryfikować dane do scenariusza miejskiego, przygotować wariant zapasu i sprawdzić instrukcję. Po nowych obliczeniach uzupełnić raport, zamknąć prezentację i przeprowadzić próbę. Paczkę przygotować na końcu po decyzji o jej składzie i porządkach w repo.
