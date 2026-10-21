# M5 — runner eksperymentów, metryki i zapas na pętli

Data: 2026-10-21. Zakres: issues #27, #28 i #29, w tej kolejności. Status: specyfikacja zatwierdzona przez użytkownika 2026-10-21; nie potwierdza implementacji ani ukończenia issues. Plan: [2026-10-21-m5-scenarios.md](../plans/2026-10-21-m5-scenarios.md).

## Cel i punkt startowy

Powtarzalnie porównywać model bazowy z interwencjami na wspólnych realizacjach losowych, rozpoczynając od wpływu zapasu na pętli. Użytkownik zatwierdził podjęcie tych trzech zadań po mergu M4. Wyniki mają nadawać się do raportu i ponownego obliczenia po napływie danych, bez przepisywania kodu eksperymentów.

Istnieją już: rejestr modeli, migawki z kontrolą hashy, `draw_noise`, silniki fast/SimPy, bank `EmpiricalBoundary` z calib, metryki M3/M4 oraz odświeżanie kohort oceny bez zmiany treningu. Wykorzystujemy te elementy; M5 nie tworzy drugiego silnika ani nie dopasowuje modeli podczas uruchomienia scenariusza.

## Wybrany kierunek i alternatywy

Rekomendowany jest osobny pakiet `src/krakbus/scenarios/`, oparty na istniejących interfejsach symulacji i artefaktów. Rozszerzanie protokołu walidacji M4 mieszałoby ocenę predykcji względem obserwacji z eksperymentami kontrfaktycznymi. Jednorazowe skrypty byłyby krótsze na start, lecz utrudniałyby wznowienia i porównania kolejnych wersji danych.

W pierwszej iteracji obsługujemy brak interwencji, walidowane nadpisania istniejących parametrów i S1. S2–S5 pozostają osobnymi zadaniami; runner odrzuca nieobsługiwane interwencje zamiast ignorować konfigurację.

## Protokół i tożsamość eksperymentu — #27

YAML określa nazwę, identyfikator migawki, rejestr modelu, zakres linii, jawne dni reprezentujące rozkład, silnik, seed bazowy, liczbę replikacji oraz warianty interwencji. Dzień jest konkretną datą usługi z właściwym GTFS; określenie „typowy” nie oznacza syntetycznego mieszania rozkładów. Wartości domyślne i progi są w `configs/config.yaml`, a konkretne eksperymenty w `configs/scenarios/`.

Pełny eksperyment wymaga co najmniej 30 replikacji. Krótszy smoke jest jawnie oznaczony, służy sprawdzeniu pipeline i nie spełnia kryterium ukończenia issue. Manifest zawiera hashe migawki, modeli i konfiguracji, tożsamość kodu, silnik, dni, linie, wszystkie seedy oraz status każdego zadania. Brak aktywnej wymaganej linii, niezgodna migawka, nieobsługiwany parametr lub niepoprawna dziedzina silnika przerywają uruchomienie.

Baseline i interwencje korzystają z tej samej sieci dnia, kolejności identyfikatorów i seedów. S1 zmienia wyłącznie zapas w regule pętli, więc może współdzielić dokładnie te same tablice szumu i losowania warunków brzegowych. Nadpisania parametrów skali wykorzystują istniejące reguły losowań; manifest określa, które składniki rzeczywiście pozostają wspólne. Zmiana topologii, liczby kursów lub okien wymaga osobnego mapowania CRN; pierwsza wersja jej nie obsługuje.

Poprzednik spoza zakresu korzysta z banku empirycznego calib. Obserwacje badanego dnia nie trafiają do symulacji scenariusza. Bank i jego fallback są częścią pochodzenia eksperymentu.

Wyniki trafiają do ignorowanego `data/processed/scenarios/<run-id>/`: manifest, zdarzenia parquet, metryki replikacji, tabela efektów i raport. Zapis zadania jest atomowy; wznowienie pomija wyłącznie kompletne artefakty o zgodnych hashach. Zmiana wejść tworzy nowy eksperyment. Można ponowić samo raportowanie na zapisanych zdarzeniach bez ponownej symulacji.

## Metryki i niepewność — #28

Najpierw liczymy miary osobno dla dnia, replikacji, wariantu i linii, zachowując identyczne wsparcie porównań. Miary obejmują medianę i p90 opóźnienia, `sigma_e` jako odchylenie standardowe błędu odstępu, pochłanianie na pętli i zależność końca poprzednika od początku następnego kursu oraz macierz zależności między liniami. Definicje i filtry przejmujemy z M3/M4 tam, gdzie odpowiadają tym samym wielkościom. Każdy wynik ma jednostkę, liczebność i status; brak dostatecznych danych daje status braku wyniku, nigdy sztuczne zero.

Odstępy liczymy w grupach zgodnych przystanku i kierunku z rzeczywistych czasów przyjazdu, po uporządkowaniu pojazdów w danej realizacji. `W = E[h]/2 × (1 + CV_h²)` interpretujemy wyłącznie jako przybliżenie dla losowo przychodzących pasażerów, bez ograniczeń pojemności i bez rozkładowego planowania przyjścia. Zakres czasowy i reguły obsługi brzegów są jawne i identyczne dla wariantów.

Efekt jest różnicą scenariusz minus baseline w sparowanej replikacji. CI Monte Carlo powstaje przez bootstrap całych sparowanych replikacji, ze wspólnym losowaniem indeksów wariantów; nie losujemy pojedynczych zdarzeń jako niezależnych próbek. Przy wielu dniach pokazujemy wyniki dzienne i ustaloną agregację o równych wagach dni. CI warunkowe na wybranych dniach nie opisuje niepewności estymacji parametrów ani reprezentatywności wszystkich dni. W raporcie to ograniczenie jest jawne.

## Pierwszy eksperyment S1 — #29

Porównujemy mnożniki zapasu 0,5 / 1,0 / 1,5 na korytarzu z baseline. Mnożnik 1,0 jest kontrolą tożsamości. Interwencja dotyczy jawnie wskazanych przejść do kursów w zakresie, także gdy poprzednik jest poza zakresem; pozostałe przejścia pozostają bez zmian. Brak poprzednika oraz ujemne przerwy nie otrzymują sztucznego zapasu i mają osobne liczebności diagnostyczne.

W pierwszej wersji jest to eksperyment wrażliwości reguły pochłaniania: efektywny zapas w `max(opóźnienie_końca + l_min − zapas, delta)` zmienia się bez przebudowy GTFS. Nie oznacza to wykonalnego nowego rozkładu. Zapisujemy zapas oryginalny i efektywny, różnicę sekund na przejście oraz sumę zmian. Nie przeliczamy tej sumy na liczbę dodatkowych autobusów ani koszt finansowy bez modelu organizacji obiegów. Przebudowa rozkładu i bloków należy do osobnego rozszerzenia.

Raport pokazuje efekty z CI, pochłanianie i przenoszenie opóźnień, rozrzut wzdłuż trasy oraz wykres porównania wariantów. Wniosek opisuje kierunek i wielkość efektu wraz z ograniczeniami modelu, także gdy efekt jest mały lub niejednoznaczny.

## Aktualizacja po napływie danych

Nowe dni można najpierw dołączyć do oceny zamrożonego modelu przez istniejący mechanizm refresh M4. To nie wymaga ponownego fitu. Ocena może wykazać potrzebę nowej kalibracji, ale samo pojawienie się plików nie zmienia aktywnego modelu.

Ponowna kalibracja ma osobny podział calib/valid, nową tożsamość treningu, rejestr i walidację. Dni użyte wcześniej jako test nie stają się po cichu treningiem tego samego eksperymentu. Po przyjęciu nowego modelu uruchamiamy baseline i wszystkie porównywane interwencje ponownie na tej wersji, z zapisanym protokołem seedów. Stare i nowe efekty pozostają osobno; nie porównujemy baseline starego modelu ze scenariuszem nowego.

Jeśli zmienia się wyłącznie tabela lub wykres, wykorzystujemy zapisane zdarzenia. Jeśli zmienia się model, bank brzegowy, sieć albo wejście wpływające na symulację, potrzebne są nowe przebiegi. Kod runnera i konfiguracje interwencji pozostają do ponownego użycia.

## Weryfikacja i ukończenie

- #27: deterministyczność, kontrola tożsamości baseline, zgodność szumu i banku w parach, wznowienie po przerwaniu, odmowa mieszania zmienionych wejść oraz poprawna odmowa nieobsługiwanego scenariusza.
- #28: małe przykłady z ręcznie znanym wynikiem metryk, właściwe jednostki, zachowanie par w bootstrapie, brak pseudoreplikacji i jawne braki danych.
- #29: mnożnik 1 daje identyczne zdarzenia; kontrolowany przypadek potwierdza działanie zapasu, w tym przejście spoza zakresu; pełny przebieg co najmniej 30 replikacji daje tabelę i wykres.
- Po implementacji aktualizujemy checklisty M5 i dodajemy własny wpis na górze dziennika. Nie dodajemy danych ani dużych artefaktów do Git. Zmiana Unity `ShelterGlass.mat` pozostaje poza zakresem.
