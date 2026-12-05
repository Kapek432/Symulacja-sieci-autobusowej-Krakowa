# Dziennik prac

Po każdej zakończonej implementacji (kod, zmiana danych/pipeline'u, decyzja metodologiczna) dopisujemy wpis **na górze** listy. Wpis robi osoba (albo jej agent), która wykonała pracę. Dziennik wyjaśnia zakres i powody zmian. Szczegóły kodu są w commitach.

Szablon:

```
## YYYY-MM-DD — krótki tytuł (kamień milowy, np. M1 A2)

**Kto:** imię nazwisko
**Commity:** abc1234, def5678

Zrobione:
- ...

Decyzje:
- decyzja — dlaczego (odrzucona alternatywa, jeśli była)

Sprawdzone:
- testy / porównania / liczby, które potwierdzają wynik

Otwarte / dalej:
- ...
```

Zasady:

- Decyzje o zakresie, metodologii lub danych odnotowujemy w dzienniku i uwzględniamy w odpowiedniej instrukcji lub opisie badania.
- Liczby z dziennika muszą dać się odtworzyć: podawać dni danych (albo hash manifestu z `build-events`) i komendę.
- Bez wpisów dla drobiazgów (literówka, formatowanie).

---

## 2026-12-05 - uzupełnienie dodatku do sprawozdania

**Kto:** Kacper Lipiec

**Commity:** brak.

Zrobione:
- Dodano kalendarz dób, tabelę dopasowanych parametrów linii 179 i 301 oraz histogram różnic RMSE pełnego DES i rozkładu dla 160 linii.

Decyzje:
- W kalendarzu użyto podziału danych z końcowym zakresem TEST. Histogram porównuje modele na tych samych przyjazdach w obrębie linii.

Sprawdzone:
- Daty względem podziału danych i kwalifikacji rozszerzenia TEST, 16 wartości i ich oznaczenia względem wyników kalibracji, liczebności przedziałów względem wyników według linii oraz układ dodatku w skompilowanym PDF.

Otwarte / dalej:
- Przegląd redakcyjny autorów.

## 2026-12-05 - przebudowa dyskusji wyników

**Kto:** Kacper Lipiec

**Commity:** brak.

Zrobione:
- Uporządkowano rozdział 7 wokół interpretacji miar, wiarygodności różnic i zakresu uogólnienia. Analizę dopasowania parametrów z wykresem zachowano w dyskusji, a analizę liczby powtórzeń przeniesiono do dodatku.

Decyzje:
- Wyniki kalibracji pozostają w głównym tekście, ponieważ tam omawiamy przebieg dopasowania i położenie parametrów względem granic zakresu.

Sprawdzone:
- Kompilacja LaTeX i położenie obu analiz w PDF.

Otwarte / dalej:
- Przegląd redakcyjny autorów.

## 2026-12-05 - sprawdzenie spójności sprawozdania

**Kto:** Kacper Lipiec

**Commity:** (docs) ujednolić raport i prezentację.

Zrobione:
- Uzupełniono streszczenie o Kraków Płaszów i wynik DES z rozciętymi obiegami. Doprecyzowano podział danych, równania DES, zakres porównań GPS i sposoby liczenia wyników scenariuszy.
- Ujednolicono slajdy 2 i 3 oraz konspekt z raportem w zakresie sieci MPK, wyboru pełnego DES na SELECT i najniższego RMSE na TEST.

Decyzje:
- Opis wyboru pełnego DES do scenariuszy oparto na SELECT. Ranking dokładności wszystkich modeli podano dla TEST. Dla studiów nowych połączeń wskazano, kiedy wyniki pochodzą z rozkładów, a kiedy z symulacji.

Sprawdzone:
- Zestawiono treść raportu z opublikowanymi tabelami wyników i implementacją. Przebudowano PDF i sprawdzono sumy kontrolne plików raportu.

Otwarte / dalej:
- Końcowy przegląd autorów.

## 2026-12-03 - mapa trasy linii 301

**Kto:** Kacper Lipiec

**Commity:** (docs) dodaj prezentację końcową i konspekt.

Zrobione:
- Dodano slajd z trasą między Nowym Kleparzem a dworcem w Niepołomicach. Zaktualizowano konspekt i numerację następnych slajdów.

Decyzje:
- Najpierw omawiamy wyniki korekty rozkładu, a na następnym slajdzie pokazujemy trasę i pętlę, z której zaczynały się badane odjazdy z Niepołomic.

Sprawdzone:
- Przebiegi w obu kierunkach z archiwalnego rozkładu GTFS i układ slajdu w PDF-ie.

Otwarte / dalej:
- Próba prezentacji z pomiarem czasu.

## 2026-12-03 - konspekt wystąpienia

**Kto:** Kacper Lipiec

**Commity:** (docs) dodaj prezentację końcową i konspekt.

Zrobione:
- Rozpisano konspekt wszystkich 19 slajdów w formie haseł z dopowiedzeniami, w tym rozwinięcia skrótów i objaśnienia najważniejszych liczb.

Decyzje:
- Konspekt pozostaje w instrukcji prezentacji. Czasy przy slajdach dotyczą krótkiej wypowiedzi, a szczegóły liczb przydają się przy pytaniach.

Sprawdzone:
- Numerację, kolejność i wartości w konspekcie zestawiono z aktualnym PDF-em prezentacji i opisami eksperymentów.

Otwarte / dalej:
- Próba prezentacji z pomiarem czasu.

## 2026-12-03 - opis eksperymentu ze spowolnieniem

**Kto:** Kacper Lipiec

**Commity:** (docs) dodaj prezentację końcową i konspekt.

Zrobione:
- Na slajdzie porównano liczbę opóźnionych kursów objętych spowolnieniem i dalszych kursów tych samych autobusów dla wszystkich sześciu odcinków.
- W sprawozdaniu doprecyzowano zasady eksperymentu i wyjaśniono na przykładzie Ronda Grunwaldzkiego i Placu Inwalidów, skąd bierze się średnia 20,8 oraz czego dotyczą wyniki 12,4 i 5,4.

Decyzje:
- Każdy odcinek pokazano na dwóch wspólnych skalach, żeby porównać obie grupy kursów i powiązać je z tym samym miejscem utrudnienia.

Sprawdzone:
- Definicje grup w symulacji, wyniki dobowe i zbiorcze oraz kompilacja i układ obu PDF-ów.

Otwarte / dalej:
- Próba prezentacji z pomiarem czasu.

## 2026-12-03 - zdjęcia w prezentacji

**Kto:** Kacper Lipiec

**Commity:** (docs) dodaj prezentację końcową i konspekt.

Zrobione:
- Libertów, Górka Narodowa i Kraków Płaszów mają osobne slajdy z opisem i ze zdjęciem oraz mapą. Zaktualizowano konspekt.
- Porównanie błędu względem GPS przeniesiono przed propozycje zmian w sieci.
- Na slajdzie o zakłóceniach pokazano sześć odcinków z kierunkami przejazdu i wynikami dla dodatkowych 5 min jazdy.
- Wprowadzenia do przypadków zaczynają się od źródła propozycji i problemu transportowego. Opisy położenia umieszczono przy mapach.
- Zdjęcie Zakopianki z 2007 r. zastąpiono zdjęciem GDDKiA z czerwca 2026 r. Punkt na mapie odpowiada pozycji zapisanej w metadanych zdjęcia.

Decyzje:
- Każdy przypadek zaczyna się od opisu sytuacji i badanych wariantów. Następny slajd pokazuje miejsce, a kolejny wynik. Pod zdjęciami podano autorstwo i licencję.
- Wszystkie mapy mają wspólny zasięg, który obejmuje większą część Krakowa oraz Libertów. Wyróżniono rejon zdjęcia Zakopianki, pętlę Górka Narodowa i stację Kraków Płaszów. Podkład pochodzi z wycinka OpenStreetMap używanego w projekcie.
- Po opisie działania modelu pokazano jego dokładność, aby odbiorcy mogli ocenić wyniki scenariuszy w tym kontekście.

Sprawdzone:
- Kompilacja prezentacji, układ nowych slajdów, odsyłacze oraz publiczny manifest.

Otwarte / dalej:
- Próba prezentacji z pomiarem czasu.

## 2026-12-02 - prezentacja końcowa

**Kto:** Kacper Lipiec

**Commity:** (docs) dodaj prezentację końcową i konspekt.

Zrobione:
- Przygotowano 12 slajdów głównych i dwa do dyskusji w LaTeX-u, PDF oraz przebieg wystąpienia z pytaniami do dyskusji.

Decyzje:
- Po wprowadzeniu do modelu pokazano trzy sprawy z dokumentów mieszkańców i miasta, propozycję zespołu dla AGH - Arena i trzy eksperymenty dotyczące działania sieci. Szczegóły oceny GPS i pokaz narzędzi przeniesiono na slajdy do dyskusji.

Sprawdzone:
- Kompilacja Tectonic, skład wszystkich slajdów oraz zgodność przytoczonych wyników z publikacjami.

Otwarte / dalej:
- Próba zespołowa z pomiarem czasu i sprawdzenie pokazu na sprzęcie używanym podczas prezentacji.

## 2026-12-01 - odwołania między protokołami

**Kto:** Kacper Lipiec

**Commity:** (docs) opisz powiązania między protokołami bez oznaczeń etapów.

Zrobione:
- Zastąpiono skróty etapów i numery zadań w treści sześciu protokołów opisami badań. Odwołanie do wycofanego sprawozdania z próby prowadzi teraz do opisu jej metody.

Decyzje:
- Identyfikatory zamrożonych artefaktów pozostają w ścieżkach i metadanych. Publiczny manifest zawiera sumy aktualnych dokumentów.

Sprawdzone:
- Lokalne odnośniki, manifest oraz testy scenariuszy i odtwarzania.

Otwarte / dalej:
- Końcowe przygotowanie paczki do oddania.

## 2026-12-01 - opisowe tytuły protokołów eksperymentów

**Kto:** Kacper Lipiec

**Commity:** (docs) usuń oznaczenia etapów z nagłówków protokołów.

Zrobione:
- Zastąpiono oznaczenia etapów i numery zadań w nagłówkach sześciu protokołów opisami badanych zagadnień.

Decyzje:
- Aktualne sumy plików zapisano w publicznym manifeście. Przy wznawianiu wcześniejszych przebiegów obowiązuje wersja protokołu wskazana w metadanych przebiegu.

Sprawdzone:
- Publiczny manifest, porównanie treści protokołów poza nagłówkami oraz testy scenariuszy i odtwarzania.

Otwarte / dalej:
- Końcowe przygotowanie paczki do oddania.

## 2026-12-01 - krótsza dokumentacja projektu

**Kto:** Kacper Lipiec

**Commity:** (chore) oddziel lokalne kopie raportów od pakietu źródeł, (docs) uporządkuj instrukcje i wyniki badań.

Zrobione:
- Z 115 plików Markdown pod `docs/` powstały 23 dokumenty do czytania i 6 protokołów wykorzystywanych przez kod.
- Wyniki zebrano w dziewięciu opisach tematycznych. Instrukcje danych, modelu i Unity pokazują aktualne polecenia i wymagane pliki.
- Wycofano z Gita 101 starszych dokumentów z kopią w `local/archiwum-dokumentacji/`. Pełne raporty generują się podczas odtwarzania.

Decyzje:
- Zachowano wejścia i opublikowane wyniki liczbowe. Indeks publikacji obejmuje tabele, wykresy i metadane. Protokoły, które kod odczytuje lub kopiuje do wyników, zachowują dotychczasowe sumy kontrolne.

Sprawdzone:
- Lokalne odnośniki, publiczny manifest i odtworzenie tabel oraz wykresów. Sprawdzono też testy Pythona, kompilację PDF oraz testy i kompilację panelu.

Otwarte / dalej:
- Oddzielna decyzja o zawartości końcowej paczki.

## 2026-12-01 - instrukcja danych i specyfikacje robocze

**Kto:** Kacper Lipiec

**Commity:** (docs) popraw drzewo danych i wycofaj specyfikacje robocze.

Zrobione:
- Dodano polskie znaki i klasyczne drzewo w instrukcji skryptów danych.
- Przeniesiono robocze plany i specyfikacje do `local/plany/`. Odnośniki w instrukcjach prowadzą do dokumentacji i protokołów operacyjnych.

Decyzje:
- Pakiet odtwarzania pomija katalog roboczy. Historyczne ścieżki pozostają częścią zapisów archiwalnych.

Sprawdzone:
- Weryfikacja publicznego manifestu, testy odtwarzania i kontrola zmienionych odnośników.

Otwarte / dalej:
- Końcowe przygotowanie paczki do oddania.

## 2026-12-01 - opisowe nazwy plików i katalogów

**Kto:** Kacper Lipiec

**Commity:** (chore) zastąp kody etapów nazwami opisowymi.

Zrobione:
- Zmieniono ścieżki 134 plików, w tym konfiguracji, instrukcji, narzędzi, tabel i wykresów. Zaktualizowano odwołania w panelu, LaTeX-u, kodzie i manifestach.

Decyzje:
- Dotychczasowe identyfikatory źródeł zostają w zapisach historycznych, które wskazują konkretne zamrożone przebiegi. Weryfikacja historycznego wzoru rankingu dopuszcza wyłącznie zmianę ścieżki konfiguracji.

Sprawdzone:
- Ruff, 1105 testów Pythona, kompilacja sprawozdania w Tectonic, 13 testów i kompilacja panelu, weryfikacja manifestu oraz zgodność 81 odtworzonych tabel i wykresów z indeksem publikacji.

Otwarte / dalej:
- Końcowe przygotowanie paczki do oddania.

## 2026-12-01 - lokalne plany i kamienie milowe

**Kto:** Kacper Lipiec

**Commity:** (chore) wycofaj plany i kamienie milowe z repozytorium.

Zrobione:
- Przeniesiono plan realizacji i plan badawczy do lokalnego `local/plany/`. Checklisty `docs/milestones/` są plikami lokalnymi.
- Przeniesiono instrukcję pobierania i scalania danych z checklisty do dokumentacji danych. Uporządkowano odnośniki i inwentarz pakietu odtwarzania.

Decyzje:
- Checklisty służą do pracy zespołu. Instrukcje uruchomienia, protokoły i wyniki pozostają źródłem informacji dla odbiorcy projektu.

Sprawdzone:
- Ruff i 9 testów odtwarzania, w tym kontrola wykluczenia kamieni milowych z inwentarza i kopii raportu.

Otwarte / dalej:
- Końcowe przygotowanie paczki do oddania.

## 2026-12-01 - lokalne materiały ze spotkań

**Kto:** Kacper Lipiec

**Commity:** (chore) wycofaj materiały ze spotkań z repozytorium.

Zrobione:
- Wycofano materiały ze spotkań z Gita, zachowując pliki na dysku. Zaktualizowano odnośniki i inwentarz pakietu odtwarzania.

Decyzje:
- Konspekty i punkty na spotkania są materiałami roboczymi zespołu. Indeks dokumentacji prowadzi do raportów i wyników, które pozostają dostępne w repozytorium.

Sprawdzone:
- Ruff i 9 testów narzędzia odtwarzania. Testy obejmują pomijanie notatek w inwentarzu i w kopii raportu.

Otwarte / dalej:
- Końcowe przygotowanie paczki do oddania.

## 2026-12-01 - katalog narzędzi do eksperymentów sieciowych

**Kto:** Kacper Lipiec

**Commity:** (chore) nazwij narzędzia eksperymentów według zastosowania.

Zrobione:
- Przeniesiono 34 pliki do `tools/network_experiments/`. Dostosowano polecenia w instrukcjach, importy, testy i manifest odtwarzania. Przygotowanie sceny miejskiej i audyt liczników korzystają z przeniesionego eksportera GPS.

Decyzje:
- Zachowano pierwotne ścieżki w zapisach zamrożonych przebiegów, gdzie identyfikują konkretną wersję kodu.

Sprawdzone:
- Ruff i pełna seria Pythona, 1105 zaliczonych testów. Uruchomiono odtwarzanie raportów z zamrożonych artefaktów. Wszystkie 81 tabel CSV i wykresów PNG z indeksu publikacji zachowało swoje sumy SHA-256.
- Eksport GPS dla linii 179 z 14.10.2026 w godz. 07:30-08:00 dał identyczne dane i metadane przed i po przeniesieniu narzędzia. Próba objęła 2775 pozycji 15 pojazdów.

Otwarte / dalej:
- Końcowe przygotowanie paczki do oddania.

## 2026-12-01 - porządki w instrukcji i narzędziach projektu

**Kto:** Kacper Lipiec

**Commity:** (chore) uporządkuj pliki projektu i instrukcje.

Zrobione:
- Przeniesiono opis tematu i dodano drzewo katalogów w głównym README. Scalono instrukcje eksportu Unity i przeniesiono eksporter pozycji GPS do narzędzi Unity. Logger i tygodniowa analiza obserwacji trafiły do `tools/observations/`.
- Usunięto prototypy Geoportalu, ich ilustracje i dodatkowy punkt wejścia do Mareya. Ujednolicono język opisów w narzędziu eksportu GPS i wskazanych modułach Pythona.

Decyzje:
- Eksport pozycji GPS zachowuje osobne polecenie, ponieważ odtwarza surowe raporty pojazdów. Jego polecenie i format plików opisano w instrukcji eksportów Unity.

Sprawdzone:
- Ruff i 17 testów eksportu GPS oraz weryfikacji manifestu. Drzewa składniowe 14 zmienionych modułów produkcyjnych są zgodne po pominięciu docstringów.

Otwarte / dalej:
- W kolejnym commicie zmiana nazwy katalogu eksperymentów sieciowych.

## 2026-12-01 - instrukcja uruchomienia dla nowej osoby (#38)

**Kto:** Kacper Lipiec

**Commity:** (docs) uporządkuj instrukcję uruchomienia projektu, (docs) scal instrukcję odtwarzania wyników z README, (docs) usuń przeniesioną instrukcję odtwarzania.

Zrobione:
- Przebudowano główny README. Dodano szybki start panelu, próbę DES, publiczną weryfikację, odtwarzanie demonstracji w Unity i skład PDF. Opisano dostęp do surowego archiwum poprzez Dysk Google, pracę loggera i przygotowanie własnej symulacji. Instrukcję odtwarzania wyników scalono z głównym README. Odnośniki w dokumentacji i generatorach raportów prowadzą bezpośrednio do tej sekcji.

Decyzje:
- Oddzielono pokazy z publicznych plików od odtworzenia obserwacji i publikacji z lokalnych danych. Kompilacja zapisuje lokalne `build/main.pdf`, dzięki czemu weryfikacja nadal obejmuje opublikowany PDF.

Sprawdzone:
- W czystej kopii przeprowadzono instalację zależności, publiczną kontrolę manifestu, małą próbę DES, start panelu i jego 13 testów oraz kompilację PDF. Przykład 179 sprawdzono na surowych partycjach 13-15 października. Dla 14 października powstał przebieg DES z 246 kursami i wykres Mareya.
- Po przeniesieniu odnośników przeszło 27 testów publikacji i odtwarzania wyników oraz weryfikacja publicznego manifestu.

Otwarte / dalej:
- Powtórzyć próbę z rozpakowanego ZIP-a przy składaniu pakietu oddania (#40).

## 2026-12-01 - wkład autorów w sprawozdaniu (#46)

**Kto:** Kacper Lipiec

**Commity:** (docs) dodaj wkład autorów do sprawozdania.

Zrobione:
- Dodano sekcję „Wkład autorów” w podsumowaniu sprawozdania. Opisano prace przy zbieraniu danych, modelu, wizualizacji, rozeznaniu dokumentów miejskich i testowaniu eksperymentów.

Decyzje:
- Każdemu autorowi poświęcono osobny akapit z zadaniami i zakresem odpowiedzialności.

Sprawdzone:
- Kompilacja PDF, wpis w spisie treści, skład sekcji i zgodność publicznego manifestu.

Otwarte / dalej:
- Końcowy przegląd sprawozdania przez zespół (#37, #46).

## 2026-11-30 - doprecyzowanie wniosków dla organizatora (#106, #37)

**Kto:** Kacper Lipiec

**Commity:** (docs) doprecyzuj wnioski dla organizatora transportu.

Zrobione:
- Rozdzielono dodanie zapasu między kursami 301 od korekty godzin odjazdu przy tej samej flocie. Wyjaśniono założenie o gotowej rezerwie na Os. Podwawelskim, uzupełniono zakres studiów przypadku i doprecyzowano wniosek dla Płaszowa w podsumowaniu.

Decyzje:
- Wykres przerw na pętli pokazuje tę samą próbę GPS po kontroli chronologii co główny tekst sprawozdania. Tabele zachowują oba warianty do porównań z danymi kalibracyjnymi.

Sprawdzone:
- Dane wykresu odtworzono z partycji zamrożonego TEST. Sprawdzono zgodność z tabelami, testy analizy GPS, manifest i złożony PDF.

Otwarte / dalej:
- Końcowy przegląd całego sprawozdania przez zespół i uzgodnienie wkładu autorów (#37, #46).

## 2026-11-30 - porównanie dowozu do Płaszowa w panelu (#107)

**Kto:** Kacper Lipiec

**Commity:** (feat) pokaż dowóz do Płaszowa w panelu eksperymentów.

Zrobione:
- Dodano kartę dworca Kraków Płaszów, dwa przełączane warianty, źródło pomysłu i wniosek dla organizatora. Zaktualizowano opis zakładki w instrukcji i sprawozdaniu.

Decyzje:
- Pokazano osobno skrócenie dojścia i skrócenie całej podróży. Słupki odnoszą się do 720 prób na miejsce startu i cel. Przy każdym wariancie podano wpływ na wykorzystanie autobusów.

Sprawdzone:
- Przeszło 13 testów panelu. Sprawdzono oba warianty w przeglądarce, zgodność wartości z CSV, kompilację aplikacji i sprawozdania oraz publiczny manifest.

Otwarte / dalej:
- Weryfikacja dojść i popytu przed ewentualną zmianą trasy.

## 2026-11-30 - dojazd do centrum i na lotnisko przez Płaszów (#107, #106)

**Kto:** Kacper Lipiec

**Commity:** (feat) oceń dowóz do Płaszowa na szerszych relacjach.

Zrobione:
- Rozszerzono porównanie o Prokocim Rynek, Bieżanów Szkołę i Złocieniową. Dodano bliższe stacje, kolej do centrum i na lotnisko oraz drugą minutę odjazdu dowozu. Wyniki i decyzję organizatora dopisano do sprawozdania. [Metoda i odtworzenie](results/PLASZOW_ROZEZNANIE.md#podróże-do-krakowa-głównego-i-na-lotnisko).

Decyzje:
- Oceniono aktualną sieć i dwa warianty po istniejących ulicach. Porównanie obejmuje wszystkie minuty startu w badanym oknie, także te, przy których dodatkowa oferta nie pomaga. Czas podróży i długość dojścia oceniono osobno.

Sprawdzone:
- Przeliczono rozkłady z 13-15 listopada 2026 r. dla dwóch celów, dwóch założonych peronów w Płaszowie i wariantów wolniejszego marszu oraz dłuższego zapasu. Zachowano wynik pierwszego pilotażu z Kabla.

Otwarte / dalej:
- Przed wdrożeniem potwierdzić dojścia bez schodów, zmierzyć czas podjazdu i ustalić popyt. Przyszła zabudowa wymaga odrębnej oceny.

## 2026-11-30 - pilotaż przesiadki na SKA1 w Krakowie Płaszowie (#107)

**Kto:** Kacper Lipiec

**Commity:** (feat) porównaj podjazd 143 i osobny dowóz do SKA1.

Zrobione:
- Potwierdzono pętlę przy dworcu w wykazie miejskim i w materiałach przewoźnika. Oszacowano dojścia do peronów po OSM i porównano bazę, podjazd wybranych kursów 143 oraz osobny dowóz z Kokotowa. [Metoda, wyniki i polecenie](results/PLASZOW_ROZEZNANIE.md#pilotaż-planowy-z-kabla).

Decyzje:
- Pierwszy etap ograniczono do dojścia z Kabla i przesiadki na SKA1 w Płaszowie. Oferta bazowa obejmuje też tramwaje i marsz bezpośrednio na peron. Założenia o zapasie czasu sprawdzono w trzech wersjach.

Sprawdzone:
- Rozkład z 13-15 listopada 2026 r., dwa kierunki SKA1 i dwa założone perony. Sprawdzono czas postoju przed kolejnym kursem 143 oraz możliwość ułożenia czterech cykli osobnego autobusu w zadanym takcie.

Otwarte / dalej:
- Szersze relacje, inne stacje wejścia do SKA1 i dojście bez schodów. Zmierzony ruch na ulicy Dworcowej oraz dostępność pętli dla stałych kursów pozostają do potwierdzenia.

## 2026-11-30 - rozeznanie dowozu do dworca Kraków Płaszów (#107)

**Kto:** Kacper Lipiec

**Commity:** (docs) rozpoznaj warianty dowozu do dworca Kraków Płaszów.

Zrobione:
- Sprawdzono stenogram, status i rysunek ZPI oraz postulaty dzielnicy. Zebrano podstawę do oceny przesiadek na SKA1. [Rozeznanie](results/PLASZOW_ROZEZNANIE.md).

Decyzje:
- Zacząć od wariantu podjazdu 143, bo linia już obsługuje Dworcową i Kabel. Do porównania włączyć tramwaje na Estakadzie i policzyć koszt dodatkowego przejazdu dla osób jadących dalej.

Sprawdzone:
- Przebieg 143 i liczba postojów na Dworcowej w archiwach GTFS Mobilisu z 12 i 14 listopada. Porównano planową obsługę z rozkładami MPK i tramwajów z 13-15 listopada.

Otwarte / dalej:
- Sprawdzić dojście na perony, przejazd przy dworcu oraz możliwość postoju i obrotu przed zbudowaniem wariantów rozkładu.

## 2026-11-30 - odnośniki w zakładce Eksperymenty (M7)

**Kto:** Kacper Lipiec

**Commity:** (fix) usuń odnośniki do analiz z panelu eksperymentów.

Zrobione:
- Usunięto z panelu odnośniki do plików analiz na GitHubie. Sekcja „Metoda” zawiera założenia porównania. Odświeżono zrzuty i opis w sprawozdaniu.

Decyzje:
- Panel opisuje analizy bez zależności od ścieżek do plików z wynikami. Źródła miejskie prowadzą bezpośrednio do BIP.

Sprawdzone:
- Przeszło 12 testów panelu oraz kompilacja produkcyjna. W Chrome sprawdzono metodę i odnośniki we wszystkich sześciu widokach.

Otwarte / dalej:
- Przegląd PR #115.

## 2026-11-30 - źródła pomysłów w zakładce Eksperymenty (M7)

**Kto:** Kacper Lipiec

**Commity:** (feat) pokaż źródła pomysłów w panelu eksperymentów.

Zrobione:
- Dodano źródła wszystkich sześciu pomysłów, w tym uchwałę dla Górki Narodowej i petycję wraz z odpowiedzią miasta dla Libertowa. Połączenie AGH z Areną opisano jako pomysł zespołu. Odświeżono zrzuty i opis panelu w sprawozdaniu.

Decyzje:
- Źródło jest widoczne obok opisu problemu, w stylu pozostałych sekcji. Dokumenty można otworzyć bez rozwijania metody.

Sprawdzone:
- 12 testów panelu i kompilacja produkcyjna. W Chrome sprawdzono sześć źródeł oraz układy na komputerze i telefonie. Trzy odnośniki BIP zwróciły odpowiedź HTTP 200.

Otwarte / dalej:
- Przegląd PR #115.

## 2026-11-30 - zakładka Eksperymenty w panelu i sprawozdaniu (M7)

**Kto:** Kacper Lipiec

**Commity:** (feat) dodaj zakładkę Eksperymenty do panelu.

Zrobione:
- Dodano sześć studiów przypadków z opisami, mapami lub wykresami i wnioskami dla organizatora. Rozdział „Realizacja praktyczna” zawiera opis nawigacji i zrzuty przypadków Górki Narodowej oraz linii 301. [Instrukcja panelu](../apps/panel-walidacji/README.md).

Decyzje:
- Użyto danych opublikowanych razem z analizami. Bezpośrednie adresy z identyfikatorem przypadku umożliwiają przechodzenie do wybranej analizy podczas prezentacji.

Sprawdzone:
- Build, 11 testów panelu, sześć adresów, przełączniki, obsługa klawiaturą i telefonem w Chrome z zablokowanym internetem. Przebudowano PDF i skontrolowano skład nowych zrzutów w rozdziale.

Otwarte / dalej:
- Włączyć wybrane przypadki do próbnego pokazu na prezentacji zespołowej.

## 2026-11-30 - wynik pilotażu 301 w sprawozdaniu (#108, M7)

**Kto:** Kacper Lipiec

**Commity:** (docs) dodaj do sprawozdania wyniki korekty rozkładu 301.

Zrobione:
- Wpisano metodę i wyniki przesunięcia zapasu do sprawozdania. Uzupełniono podsumowanie o weekendowe odjazdy z Niepołomic i przebudowano PDF.

Decyzje:
- Podano osobno zmianę najdłuższego odstępu i średniego oczekiwania, bo w dni robocze z Niepołomic zmieniały się w przeciwnych kierunkach.

Sprawdzone:
- Porównano liczby z [wynikami pilotażu](results/REGULARNOSC_301.md) i skontrolowano skład zmienionych stron PDF.

Otwarte / dalej:
- Sprawdzić wymagane przerwy kierowców i wpływ korekt na przesiadki przed wdrożeniem.

## 2026-11-30 - regularność odjazdów 301 przy tej samej flocie (#108, M7)

**Kto:** Kacper Lipiec

**Commity:** (feat) sprawdź regularność linii 301 przy stałej flocie.

Zrobione:
- Porównano trzy pomysły na eksperymenty operacyjne. Dla 301 sprawdzono korekty godzin odjazdu do 2 i 5 min na dziesięciu zwykłych dobach TEST. [Protokół i wyniki](results/REGULARNOSC_301.md).

Decyzje:
- Zachowano początek i koniec pracy każdego pojazdu. Korekty wybrano na rozkładzie, a DES z tymi samymi losowaniami posłużył do oceny oczekiwania i długich odstępów.

Sprawdzone:
- 300 przebiegów wariantów i zgodność trajektorii w obiegach bez korekty. Przeszło 16 testów walidacyjnych.

Otwarte / dalej:
- Ustalić z organizatorem, czy priorytetem jest ograniczenie najdłuższych odstępów, i potwierdzić wymagane przerwy w pracy kierowców.

## 2026-11-29 - godziny odjazdu nowej linii z Górki Narodowej i sprawozdanie (#107, #106, M7)

**Kto:** Kacper Lipiec

**Commity:** (feat) sprawdź godziny odjazdów z Górki Narodowej i uzupełnij sprawozdanie.

Zrobione:
- Powtórzono porównanie z czterema relacjami wieczornymi i początkiem podróży co 5 min. W sprawozdaniu opisano wyniki, porównanie kosztu dwóch i trzech autobusów oraz korektę godzin 128. Dodano mapę i wykres. [Metoda, wyniki i odtworzenie](results/GORKA_NARODOWA_ROZEZNANIE.md#wpływ-godzin-odjazdu).

Decyzje:
- Obie nowe oferty badano przy przesunięciu wszystkich odjazdów o -5, 0 i +5 min, z zachowaniem częstotliwości, czasu pracy i liczby autobusów. Wykorzystano te same trzy doby, dziesięć losowań na dobę i parametry przeniesione z linii 128 i 139.

Sprawdzone:
- Sprawdzono 60 480 prób podróży i 420 przebiegów wariantów. Dane przesiadek oraz wyniki wcześniejszego uruchomienia kontrolnego są zgodne z poprzednim porównaniem. Przeszedł zestaw 101 testów podróży.

Otwarte / dalej:
- Ocena popytu przy dworcu i na odcinku za Parkiem Wodnym, potwierdzenie dostępności stanowisk oraz czasów dojścia w terenie.

## 2026-11-29 - opóźnienia i przesiadki w ofertach dla Górki Narodowej (#107, M7)

**Kto:** Kacper Lipiec

**Commity:** (feat) oceń oferty dla Górki Narodowej w DES.

Zrobione:
- Porównano bazę, zgranie 128 i dwa przebiegi dodatkowej linii w DES dla dób 13-15.11.2026. Policzono również, jak często przesiadka z rozkładu przy Rondzie Barei była wykonalna po uwzględnieniu opóźnień. [Metoda, wyniki i odtworzenie](results/GORKA_NARODOWA_ROZEZNANIE.md#porównanie-po-uwzględnieniu-opóźnień-w-des).

Decyzje:
- Użyto pełnego DES ze wspólnymi losowaniami dla zachowanych kursów MPK i dwoma zestawami parametrów dla hipotetycznych kursów. Zachowano planowe godziny Mobilisu i tramwajów w każdym wariancie.

Sprawdzone:
- Zakończono 30 powtórzeń dla zestawu wariantów i 69 120 zapytań o podróż, w tym analizę z drugim zestawem parametrów. Przebudowa programu zachowała wszystkich siedem plików CSV porównania rozkładowego identycznych bajtowo. W przebiegach DES sprawdzono kolejność zdarzeń, obroty i zgodność kosztu planowego z porównaniem rozkładów. Przeszło 481 testów podróży, scenariuszy i symulacji.

Otwarte / dalej:
- Ocenić wrażliwość na minuty odjazdów i potwierdzić dostępność przystanków oraz dojścia w terenie. Decyzja o wydłużeniu do Czyżyn wymaga oszacowania popytu.

## 2026-11-29 - pilotaż oferty dla Górki Narodowej (#107, M7)

**Kto:** Kacper Lipiec

**Commity:** (feat) porównaj oferty z Górki Narodowej do Parku Wodnego i Czyżyn.

Zrobione:
- Sprawdzono oba kierunki dojść przy Rondzie Barei i Parku Wodnym. Na rozkładach MPK, Mobilisu i tramwajów z 13-15.11.2026 porównano zgranie wieczornych odjazdów 128 oraz dodatkową linię w dwóch wariantach. [Wyniki i odtworzenie](results/GORKA_NARODOWA_ROZEZNANIE.md).

Decyzje:
- Zamiast obrotu przy przelotowym Parku Wodnym użyto istniejącej pętli Mistrzejowice. Drugi wariant po Parku Wodnym jedzie do dworca w Czyżynach. W obu przyjęto odjazdy co 30 min i minimum 6 min na obrót.

Sprawdzone:
- Ukończono 13 824 zapytania. Wieczorem w weekend nowa linia skróciła medianę z Górki Narodowej P+R do Parku Wodnego z 32,7 do 26,2 min. Porównanie kosztu wskazało dwa autobusy dla krótkiego przebiegu i trzy dla wariantu do Czyżyn. Przeszło 95 testów warstwy podróży i kontrole Ruff.

Otwarte / dalej:
- Sprawdzić efekt przy opóźnieniach i różnych minutach odjazdów. Potwierdzić w terenie wybrane przejścia, kierunki skrętu i dostępność stanowisk.

## 2026-11-29 - scena i wyniki linii przez Libertów (#107, #106, M7)

**Kto:** Kacper Lipiec

**Commity:** 554d010a, (docs) opisz wyniki i scenę Libertowa w sprawozdaniu.

Zrobione:
- Dodano scenę `BusReplayLibertow`, podkład NMT i ortofotomapy dla całej trasy oraz odtwarzanie 36 kursów z parametrami przeniesionymi z linii 235 i 233. [Instrukcja](unity/UNITY_LIBERTOW.md).
- W sprawozdaniu opisano petycję, odpowiedź miasta, metodę, porównanie czterech ofert i wnioski dla organizatora. Do części o Unity dodano zrzut sceny.

Decyzje:
- Do wizualizacji wybrano pierwszą replikację z 13.11.2026. Dwa umowne fragmenty w Korabnikach zaznaczono niebieskim kolorem. Osobny podkład objął przystanki leżące poza zasięgiem dotychczasowej mapy miasta.

Sprawdzone:
- Oba warianty zgodne z zapisanym audytem symulacji, 36 kursów i dwa pojazdy w każdym. Podkład pokrywa wszystkie 50 słupków i wszystkie punkty 51 odcinków. W trybie Play sprawdzono przełączenie parametrów, ruch i przewijanie, bez nowych błędów po końcowym uruchomieniu. Przeszły 255 testów EditMode i 264 testy Pythona z zakresu podróży i wizualizacji. PDF skompilowano i sprawdzono strony z nową treścią.

Otwarte / dalej:
- Zbadanie popytu oraz potwierdzenie skrętów, stanowisk, obrotu i dojść przed oceną wdrożenia.

## 2026-11-28 - zgranie przesiadek z 235 i kontrola Korabnik (#107, M7)

**Kto:** Kacper Lipiec

**Commity:** (feat) sprawdź zgranie dodatkowych kursów 235.

Zrobione:
- Porównano w DES przesunięcie dodatkowych odjazdów 235 w dobach 13-15.11.2026. Z ortofotomapy i OSM wyznaczono kandydacki przejazd przez pętlę w Korabnikach i sprawdzono rejon przejścia przy Libertowie Szkole. [Wyniki i polecenie odtworzenia](results/LIBERTOW_ROZEZNANIE.md).

Decyzje:
- Przesunięcie 235 wybrano według planowego czasu podróży z zapasem na przesiadkę. Zachowano liczbę kursów, dwa autobusy i identyczny czas zajęcia pojazdów jak w referencyjnym wzmocnieniu.

Sprawdzone:
- Kontrola potwierdziła 30 par doba i ziarno, zachowanie trajektorii pierwotnych kursów i identyczne niedzielne wyniki dla niezmienionego rozkładu.

Otwarte / dalej:
- Potwierdzenie w terenie przejazdu między ul. Graniczną i łącznikiem, numeru słupka oraz dojścia do wschodniego stanowiska przy Libertowie Szkole.

## 2026-11-28 - pilotaż opóźnień w dojeździe z Libertowa (#107, M7)

**Kto:** Kacper Lipiec

**Commity:** (feat) porównaj warianty Libertowa z opóźnieniami DES.

Zrobione:
- Powtórzono porównanie ofert w zamrożonym DES dla 13-15.11.2026. Zapisano czasy podróży i przypadki utraty przesiadki wybranej na podstawie rozkładu. [Metoda, wyniki i polecenia odtworzenia](results/LIBERTOW_ROZEZNANIE.md#pilotaż-z-opóźnieniami-des).

Decyzje:
- Po kontroli rozkładu rozszerzono główne relacje z Czerwonymi Makami o wszystkie użyteczne autobusy MPK z archiwum. Dla nowej linii użyto dwóch zestawów parametrów przeniesionych z linii 233 i 235.

Sprawdzone:
- Porównano przebiegi z tymi samymi losowaniami dla pierwotnych kursów, skontrolowano chronologię, komplet prób i miejsca przesiadek.

Otwarte / dalej:
- Potwierdzenie przejazdu przez Korabniki i obsługi pętli oraz dopracowanie połączeń pieszych. Wnioski trafią do sprawozdania w ramach #106.

## 2026-11-28 - pilotaż rozkładu dla Libertowa (#107, M7)

**Kto:** Kacper Lipiec

**Commity:** (feat) porównaj próbne rozkłady dla Libertowa.

Zrobione:
- Ułożono nową linię przez Libertów i dodatkowe kursy 235. Przetestowano obie oferty w dobach 13-15.11.2026 z tym samym rozkładem bazowym. [Metoda, polecenie i wyniki](results/LIBERTOW_ROZEZNANIE.md).

Decyzje:
- Dla obu zmian użyto dwóch dodatkowych autobusów. Przesunięcie odjazdów 235 wybrano według planowego oczekiwania w Libertowie, przy limicie różnicy pojazdogodzin.

Sprawdzone:
- Sprawdzono warunki obrotu na pętlach, komplet par porównania i zgodność z zakresem zamrożonych danych.

Otwarte / dalej:
- Sprawdzenie skrętów i obsługi słupków w Korabnikach, dokładniejsze dojścia oraz porównanie z opóźnieniami DES.

## 2026-11-28 - rozpoznanie wariantu dla Libertowa (#107, M7)

**Kto:** Kacper Lipiec

**Commity:** (docs) sprawdź ofertę autobusową w Libertowie.

Zrobione:
- Sprawdzono petycję i odpowiedź miasta, rozkład MPK w dobach 13-15.11 oraz oba warianty przesiadki z Libertowa Szkoły do Czerwonych Maków. [Wyniki, źródła i sposób obliczeń](results/LIBERTOW_ROZEZNANIE.md).

Decyzje:
- Jako główną relację przyjęto Libertów - Czerwone Maki P+R. Częstsze kursy 235 porównamy z nową linią przy możliwie zbliżonym nakładzie pracy autobusów.

Sprawdzone:
- Porównano liczby kursów 235 w piątek, sobotę i niedzielę. Wszystkie sąsiednie przystanki z petycji znaleziono w rozkładzie 235 lub 233 w obu kierunkach. Dla dwóch przesiadek policzono przejazdy próbne z trzema wartościami minimalnego czasu zmiany autobusu.

Otwarte / dalej:
- Sprawdzenie geometrii w Korabnikach, dojść między słupkami i przygotowanie ofert do właściwego eksperymentu.

## 2026-11-28 - odpowiedzi na pytania praktyczne w sprawozdaniu (#106, M7)

**Kto:** Kacper Lipiec

**Commity:** (docs) odpowiedz na pytania praktyczne we wnioskach.

Zrobione:
- Doprecyzowano wnioski po analizach i eksperymentach. Z wyników wyprowadzono odpowiedzi dotyczące doboru przerw na pętli, monitorowania odstępów i skutków zakłóceń, wyboru wariantu DES, użycia rezerwy oraz oferty do Areny.

Decyzje:
- Wnioski umieszczono bezpośrednio po wynikach. Łączną przerwę 15 min przedstawiono jako punkt odniesienia do sprawdzenia w obiegach z częstymi dużymi spóźnieniami.

Sprawdzone:
- Porównano przytaczane wartości z tabelami zwykłego TEST (7-9 i 13-19 listopada), zestawieniem decyzji rezerwy oraz agregatami czasu utrzymywania się skutków zakłóceń.

Otwarte / dalej:
- Przegląd końcowy sprawozdania.

## 2026-11-28 - panel walidacji w sprawozdaniu (#110, M7)

**Kto:** Kacper Lipiec

**Commity:** (docs) opisz panel walidacji w sprawozdaniu.

Zrobione:
- Dodano sekcję o panelu z opisem filtrów, miar, wykresu dobowego, mapy i odnośnikiem do instrukcji uruchomienia.
- Zapisano dwa zrzuty z uruchomionej aplikacji w widoku desktopowym o szerokości 1440 px. Pokazują porównanie całej sieci i typowy przebieg linii 179 w obu kierunkach.

Decyzje:
- Opis odróżnia datę rozkładu widoczną na mapie od zakresu dób użytych do porównania modeli. Podano różnicę między wagami przyjazdów i dób.

Sprawdzone:
- W przeglądarce sprawdzono sześć modeli, wyniki sieciowe i podpisy obu krańców linii 179. Sprawdzono kompilację, zrzuty i odnośniki w PDF.

Otwarte / dalej:
- Przegląd końcowy rozdziału wraz ze sprawozdaniem.

## 2026-11-28 - uzasadnienie decyzji przed wynikami (#106, M7)

**Kto:** Kacper Lipiec

**Commity:** (docs) pokaż cel biznesowy przed wynikami eksperymentów.

Zrobione:
- Przed opisami analiz i scenariuszy dopisano problem organizatora lub dyspozytora oraz to, jaką decyzję może wspierać porównanie. Dotyczy to między innymi zapasu na linii 301, rezerwy i dojazdu do Areny.

Decyzje:
- We wprowadzeniu podano spodziewaną korzyść i związany z nią kompromis. Ocena tej korzyści na podstawie zmierzonych efektów pojawia się po wynikach.

Sprawdzone:
- Zweryfikowano kolejność celu, metody i interpretacji, skład PDF oraz sumy kontrolne publicznej części pakietu.

Otwarte / dalej:
- Przegląd sformułowań przed ostateczną redakcją sprawozdania.

## 2026-11-28 - wnioski praktyczne do eksperymentów (#106, M7)

**Kto:** Kacper Lipiec

**Commity:** (docs) uzupełnij wnioski biznesowe i inżynierskie w sprawozdaniu.

Zrobione:
- Dopisano praktyczne wnioski przy obserwacjach GPS, porównaniach modeli, scenariuszach zakłóceń, linii 301, rezerwie, studium Areny i audycie Unity. Uzupełniono interpretację diagnostyki dopasowania i losowań.
- Ograniczono powtórzenia między wynikami i dyskusją. W podsumowaniu zebrano decyzje związane z zapasem w rozkładzie, rezerwą i zmianą oferty.

Decyzje:
- Wnioski wiążą zmierzone efekty z czasem podróży, regularnością odjazdów i nakładem pojazdów. Obserwacje GPS, porównanie z TEST i scenariusze odpowiadają na różne pytania.

Sprawdzone:
- Wartości porównano z [końcową serią wyników](results/FINAL_WYNIKI.md) i historycznym studium podróży do Areny. Sprawdzono skład PDF oraz odnośniki w sprawozdaniu.

Otwarte / dalej:
- Przegląd sformułowań przez zespół i dopisanie wniosków po zatwierdzeniu i wykonaniu ewentualnych nowych eksperymentów.

## 2026-11-27 - podpisy krańców linii w panelu walidacji (M7)

**Kto:** Kacper Lipiec

**Commity:** (feat) podpisz krańce tras na mapie panelu.

Zrobione:
- Stałe podpisy pierwszego i ostatniego przystanku dla widocznych kierunków.

Decyzje:
- Wspólną nazwę krańca wyświetlamy raz, żeby nie powielać podpisów po włączeniu obu kierunków.

Sprawdzone:
- Testy położenia podpisów na danych wszystkich linii TEST i widok linii 179 w Chrome na szerokim i wąskim ekranie.

Otwarte / dalej:
- Brak.

## 2026-11-27 - mapa linii w panelu walidacji (M7)

**Kto:** Kacper Lipiec

**Commity:** (feat) pokaż trasę wybranej linii w panelu walidacji.

Zrobione:
- Mapa działa lokalnie i pokazuje przebieg linii, kierunki oraz nazwy przystanków z rozkładu GTFS. Podkład przedstawia główne drogi, rzeki i granicę miasta.

Decyzje:
- Dla każdej doby prezentujemy najczęściej kursujący wariant w każdym kierunku. Przy wyborze grupy dób podajemy datę rozkładu reprezentującego najczęściej występujący przebieg. Metryki zachowują zakres wybrany w filtrach.

Sprawdzone:
- Eksport z zamrożonego GTFS obejmuje wszystkie 1880 ocenionych par linia-doba. Testy sprawdzają powiązanie z wynikami TEST, wybór daty oraz kadrowanie mapy. W Chrome sprawdzono zmianę trasy po zmianie doby, przystanki i pracę bez połączeń zewnętrznych.

Otwarte / dalej:
- Podkład obejmuje Kraków i najbliższe okolice. Przebiegi linii wychodzące poza ten obszar są nadal widoczne.

## 2026-11-27 - interaktywny wykres panelu walidacji (M7)

**Kto:** Kacper Lipiec

**Commity:** (feat) dodaj podgląd wartości na wykresie walidacji.

Zrobione:
- Najechanie na dobę lub dotknięcie wykresu pokazuje wartości dla widocznych modeli. Uproszczono oznaczenie jednostki i wyrównano wysokości kart na szerokim ekranie.

Decyzje:
- Podgląd grupuje wartości według doby, ponieważ punkty różnych modeli mogą się na siebie nakładać.

Sprawdzone:
- Chrome na szerokim i wąskim ekranie, w tym zgodność MAE i RMSE z wartościami z 7 listopada. Testy panelu odtwarzają opublikowane tabele TEST.

Otwarte / dalej:
- Brak.

## 2026-11-27 - panel walidacji modeli (M7)

**Kto:** Kacper Lipiec

**Commity:** (feat) dodaj lokalny panel walidacji modeli.

Zrobione:
- Panel w React i TypeScript porównuje sześć modeli względem GPS. Wyświetla MAE, RMSE, różnicę względem rozkładu, liczebność próby i wykres błędów z wyborem linii, rodzaju dnia i doby.

Decyzje:
- Vite udostępnia panel lokalnie na potrzeby pokazu. Eksport z podsumowania TEST zawiera sumy błędów dla linii i dób. Zestawienie sieci waży równo doby, a zestawienie linii waży równo przyjazdy, zgodnie z opublikowanymi wynikami.

Sprawdzone:
- `npm --prefix apps/panel-walidacji test` porównuje cztery grupy dób i wyniki wszystkich linii z tabelami zamrożonego TEST. Zwykłe doby mają 1 157 284 ocenione przyjazdy. Sprawdzono kompilację i przebieg pokazu w Chrome przy zablokowanych żądaniach zewnętrznych.

Otwarte / dalej:
- Osobna porównywarka scenariuszy pozostaje opcją rozbudowy.

## 2026-11-26 - odtwarzanie wniosku o transferze parametrów (M7)

**Kto:** Kacper Lipiec

**Commity:** (fix) odtwarzaj poprawny wniosek o transferze parametrów.

Zrobione:
- Generator raportu transferu wyznacza osobno wariant o najniższym średnim dobowym RMSE i wariant o najniższym średnim dobowym MAE. Raport i manifest publikacji odtworzono z zapisanych wyników rozszerzonego TEST.

Decyzje:
- Wniosek pochodzi z tej samej tabeli co wyniki, więc odtworzenie raportu zachowuje zgodność opisu z miarami.

Sprawdzone:
- Odtworzone tabele i wykres mają identyczną zawartość. Sumy źródłowego przebiegu i jego partycji się zgadzają. Polecenie odtworzenia podaje indeks końcowej serii w sekcji publikacji.

Otwarte / dalej:
- Brak w zakresie generatora raportu transferu.

## 2026-11-26 - przegląd PR #102 i materiały na spotkanie (M7)

**Kto:** trojancoding
**Commity:** bieżący commit `(docs) uzgodnij materiały spotkania i dokumentację PR 102`; gałąź `docs/pr102-review`, baza PR `5696a8b`.

Zrobione:
- Uzgodniono materiał na 27.11, szczegółowe wyniki i konspekt z 10 zwykłymi dobami końcowego TEST. Zaktualizowano liczniki, przykłady linii, dawki zakłóceń i pakiety Unity; stare zestawienie punktów oznaczono jako archiwum.
- Poprawiono wniosek transferu: najniższy średni dobowy RMSE mają parametry indywidualne, a MAE rozkład. Doprecyzowano zakres badania rezerwy i różnicę między średnią prognozą a pojedynczym replayem.
- Dodano [opis dodatkowej analizy krótkich odstępów](results/FINAL_KROTKIE_ODSTEPY.md), źródła liczb oraz ograniczenia próby i wznawiania. Zaktualizowano indeksy i checklistę M7.

Decyzje:
- Zachowano dane, modele, tabele, figury i źródła LaTeX. Poprawki dotyczą opisu wyników; diagnoza po TEST nie zmienia wcześniej wybranego gamma=0.
- Odświeżono tylko publiczny inwentarz zmienionej dokumentacji i indeks publikacji; identyfikacja prywatnych danych pozostaje bez zmian. Nie uruchamiano `--phase lock` bez lokalnych danych.

Sprawdzone:
- Ruff `check src tests`, formatowanie `--check src`, 15 testów oceny TEST/wyboru/odtwarzania oraz kontrola publicznego manifestu `uv run python tools/reproduce_final.py --phase verify --public-only`.
- Lokalne linki i kotwice w zmienionych materiałach, liczby z CSV dla zwykłego TEST 7-9 i 13-19.11: 676/184190 krótkich odstępów, 408/466 utrzymanych na następnym przystanku, 300 prób sprzężenia i cztery przekroczenia domeny. Zgodność zwycięzców RMSE/MAE z `spatial-summary.csv`.
- Niezależny przegląd kodu PR według instrukcji Bugbot; dedykowany typ Bugbot nie był dostępny, użyto dostępnego agenta przeglądowego.

Otwarte / dalej:
- P2: porównanie sprzężenia nie przypina bieżącego kodu produkcyjnego w tożsamości wznawianego eksperymentu. Po zmianie silnika może zmieszać partycje starego i nowego kodu; [szczegóły](results/FINAL_KROTKIE_ODSTEPY.md#odtwarzanie-i-otwarte-ustalenie-przeglądu).
- Brak lokalnych prywatnych artefaktów końcowej serii uniemożliwia pełne przeliczenie i potwierdzenie pochodzenia dodatkowych prób. Próba prezentacji i końcowy przegląd autorów pozostają otwarte.

## 2026-11-23 - sprzężenie między autobusami a krótkie odstępy GPS

**Kto:** Kacper Lipiec

**Commity:** (feat) porównaj krótkie odstępy GPS i DES oraz zaktualizuj sprawozdanie.

Zrobione:
- Porównano gamma 0, 0,001 i 0,01 na tych samych grupach przyjazdów co GPS, na dziesięciu zwykłych dobach TEST z dziesięcioma wspólnymi losowaniami. Wynik i wniosek opisano w sprawozdaniu. [Plan i wyniki](superpowers/plans/2026-11-22-des-krotkie-odstepy.md).

Decyzje:
- Małe dodatnie sprzężenie spełniło robocze kryteria na całej sieci, ale zmiany częstości odstępów były niewielkie. W końcowym modelu pozostawiono gamma 0. Cztery przebiegi przy gamma 0,01 przekroczyły próg 24 godzin.

Sprawdzone:
- Zgodność silników przy gamma 0 na pierwszym losowaniu każdej doby, kompletność 300 prób i zgodność liczników GPS z analizą obserwacji. Wykonano 42 testy związane z interakcjami, początkiem kursu i krótkimi odstępami.
- Odtworzenie: `uv run python tools/reports/compare_des_gps_headways.py data/processed/final-v1-extended-test data/processed/final-v1-extended-test/headway-interactions-v1`.

Otwarte / dalej:
- Ewentualna decyzja o włączeniu małego sprzężenia wymaga potwierdzenia na niezależnych dobach.

## 2026-11-23 - kontrola rozkładu używanego w audycie odstępów (#21)

**Kto:** Kacper Lipiec

**Commity:** (fix) sprawdź zgodność GTFS w audycie odstępów.

Zrobione:
- Audyt sprawdza zgodność poprawnych zdarzeń GPS z aktywnym rozkładem i przerywa obliczenia przed zapisem przy rozbieżności.

Decyzje:
- Porównanie korzysta z pełnego planu doby, także wtedy, gdy raport ma obejmować wybrane linie.

Sprawdzone:
- Odtworzono rozbieżności godzin przyjazdu, godzin odjazdu i słupków oraz potwierdzono odmowę zapisu. Rozkłady i zdarzenia były zgodne dla ośmiu opublikowanych dób 5-9 i 12-14 października 2026 r.

Otwarte / dalej:
- Brak.

## 2026-11-22 - utrzymywanie się krótkich odstępów między autobusami

**Kto:** Kacper Lipiec

**Commity:** (feat) porównaj krótkie odstępy GPS i DES oraz zaktualizuj sprawozdanie.

Zrobione:
- Prześledzono pary z krótkim odstępem na wspólnych przystankach w zwykłych dobach TEST 7-9 i 13-19 listopada. Na następnym przystanku krótki odstęp utrzymał się w 408 z 466 przypadków, które można było ocenić. [Wyniki według linii i doby](benchmarks/final-v1/gps-headway-persistence-daily.csv).

Decyzje:
- Porównano te same kursy na sąsiednich przystankach, gdy oba miały kompletne obserwacje w tej samej grupie. Dwa autobusy musiały przyjechać kolejno, żeby para nadal spełniała kryterium krótkiego odstępu.

Sprawdzone:
- Poprzednie agregaty częstości odtworzono bez zmian. Na przykładzie kontrolnym sprawdzono zamianę kolejności autobusów, wjazd innego pojazdu pomiędzy nie i brak obserwacji.
- Odtworzenie: `uv run python tools/reports/analyze_gps_headways.py data/processed/final-v1-extended-test /tmp/krakbus-headways-check.csv --persistence-output /tmp/krakbus-headways-persistence.csv`.

Otwarte / dalej:
- Ustalenie przyczyn zbliżania się autobusów wymaga osobnej analizy.

## 2026-11-22 - krótkie odstępy między autobusami w GPS

**Kto:** Kacper Lipiec

**Commity:** (feat) porównaj krótkie odstępy GPS i DES oraz zaktualizuj sprawozdanie.

Zrobione:
- Obliczono częstość krótkich odstępów dla wszystkich linii z dostateczną liczbą przyjazdów w zwykłych dobach TEST 7-9 i 13-19 listopada. W pełnych grupach wystąpiło 676 krótkich odstępów na 184 190 par GPS. Wyniki dodano do sprawozdania i zapisano [agregaty dobowe według linii](benchmarks/final-v1/gps-headways-daily.csv).

Decyzje:
- Użyto progu i podziału na grupy ze scenariusza sprzężenia. Główne porównanie z rozkładem oparto na pełnych grupach, w których każdy planowy przyjazd miał poprawną obserwację.

Sprawdzone:
- Zgodność skrótów wejściowych rozkładów i obserwacji, dat z rejestrem TEST i sum w agregatach. Kontrola na przykładzie z brakującą obserwacją objęła wykluczenie niepełnej grupy z porównania.
- Odtworzenie: `uv run python tools/reports/analyze_gps_headways.py data/processed/final-v1-extended-test /tmp/krakbus-gps-headways.csv`.

Otwarte / dalej:
- Ustalenie przyczyn krótkich odstępów wymaga osobnej analizy.

## 2026-11-22 - wyniki rozszerzonego TEST w sprawozdaniu

**Kto:** Kacper Lipiec

**Commity:** `(docs) opublikuj wyniki rozszerzonego TEST`.

Zrobione:
- Ukończono ocenę według linii, godzin i jakości GPS, analizę wspólnych odcinków oraz wszystkie scenariusze. Na dziesięciu zwykłych dobach wykonano 5400 porównań zakłóceń i 3900 przebiegów bezpośredniej oferty do Areny.
- Zaktualizowano sprawozdanie, tabele, wykresy i materiał na spotkanie. Manifest rozszerzenia zapisuje kwalifikację nowych dób, źródła i kontrolę trajektorii w próbie technicznej Areny.

Decyzje:
- Październikowe studium podróży do Areny, diagnostyka Monte Carlo na CALIB i pokaz Unity z 9 listopada zachowują swoje ustalone zakresy.

Sprawdzone:
- Zgodność dat, wspólnej próby 1 157 284 zwykłych przyjazdów i odtworzenia metryk głównego TEST przez analizy szczegółowe. Różnica RMSE pełnego DES względem rozkładu wynosi -21,29 s, a przedział różnicy od -43,28 do 4,46 s. [Wyniki, źródła i zakres](results/FINAL_WYNIKI.md).
- Kompilacja PDF w edytorze i w Tectonic. Sprawdzono strony ze streszczeniem, tabelą błędów, wynikami zakłóceń i studium Areny.

## 2026-11-22 - pokrycie statusem 1 a odstępy i postoje (#21, M1 E)

**Kto:** trojancoding
**Commity:** `3b8418e` - implementacja, testy i wyniki; bieżący commit dokumentacji - aktualizacja tego odnośnika. Branch `feat/status1-headway-coverage`.

Zrobione:
- Dodano `uv run audit-headway-coverage`: stałe pary z aktywnego GTFS przed dołączeniem obserwacji, normalizacja jakości, deduplikacja GPS także między plikami, agregaty dnia/linii/pory/odstępu, trzy wykresy i manifest SHA. Parametry w `configs/config.yaml`; dane wejściowe, split i DES pozostają bez zmian.
- Przeliczono osiem pełnych dni roboczych 05-09 i 12-14.10.2026: 1 482 166 wewnętrznych wizyt, 142 linie; 746 998 / 1 435 036 par ma dobre oba przyjazdy (52,05%). W 135 502 / 884 437 odstępów dostępnych obserwacji pominięto nieobserwowane wizyty planowe (15,32%); 5638 par z niezgodną kolejnością jest osobną kohortą. [Wyniki, filtry i odtworzenie](data/POKRYCIE_STATUSU_1.md), [mały JSON](benchmarks/headway_coverage_2026-11-22.json).
- Dodano publikator zweryfikowanych agregatów i figur `tools/reports/publish_headway_coverage.py`, instrukcję i checklistę M1. Szczegółowe Parquety i pełny manifest 1583 wejść są lokalnie w `data/processed/headway_coverage/2026-11-22-v3/`.

Decyzje:
- Nie zastępujemy nieobserwowanego poprzednika wcześniejszym dostępnym autobusem. Udział statusu 1 ma mianownik wszystkich dopasowanych raportów, a pokrycie par mianownik par planowych; to różne wielkości.
- Wyprzedzony, ale zaobserwowany autobus nie jest brakiem. Porównanie rozkładów odstępów wyłącza kohortę zmian kolejności; braku raportu nie utożsamiamy z niewykonaniem kursu. Statystyki postojów pozostają warunkowe względem obserwowalności i jakości.
- Kontrola przed/po analizie obejmuje wejścia, kod i zależności; dane i publikacje nie są nadpisywane. Surowe GPS zachowują oryginalne trip_id, a przepięcia obecnych zdarzeń są raportowanym ograniczeniem.

Sprawdzone:
- Bazowe 971 testów, następnie 16 nowych testów rdzenia i odczytu oraz pełny zestaw 987/987. Oba potwierdzone ustalenia niezależnego przeglądu (wyprzedzenie zaliczone do braków i hashe kodu pobierane dopiero po obliczeniach) odtworzono jako nieprzechodzące testy, poprawiono i sprawdzono ponownie.
- Pełny przebieg CLI, publikacja z kontrolą SHA, Ruff `check src tests` i publikatora oraz formatowanie produkcji i zmienionych testów. Obejrzano wszystkie trzy wykresy; skorygowano zakres nieujemnych odstępów i dodano zakres dni do figur.

Otwarte / dalej:
- #19 (`move_ts`) pozostaje oddzielnym zadaniem. Nie wyznaczono prawdziwych przyjazdów nieobserwowanych autobusów ani korekty błędu postojów. Nowsze dane, niezależne potwierdzenie wykonania kursu i rozdzielenie przyczyn braków wymagają osobnych analiz.

## 2026-11-21 - rozszerzenie końcowego TEST

**Kto:** Kacper Lipiec

**Commity:** `7fb6eb76`.

Zrobione:
- Dodano 15-19 listopada do jednego TEST i uruchomiono przeliczenie zależnych analiz. Główne zestawienie obejmuje 10 zwykłych dób, 1 157 284 poprawnych przyjazdów i 30 powtórzeń dla każdego wariantu. Osobna grupa 10-12 listopada nadal ma trzy doby.
- Przeliczono audyt chronologii, propagację GPS i transfer parametrów. Sprawdzono rozkłady dla nowych dób pod kątem ekspozycji na zakłócenia, kursów 301 i linii dostępnych dla rezerwy.
- Przeliczono rozkłady opóźnień oraz oba scenariusze dotyczące zapasu 301 i rezerwy. Próba techniczna Areny objęła 130 przebiegów, z zerową różnicą trajektorii istniejących kursów.

Decyzje:
- Zachowano CALIB, SELECT, wybrany model i seedy. Wcześniejsze doby zachowały przypisane wersje GTFS. Doba 20 listopada nie spełnia wymagań pokrycia nocnego i ma lukę 36 min. Szczegóły kwalifikacji i kontrola pochodzenia są w [planie rozszerzenia](superpowers/plans/2026-11-21-rozszerzony-test.md).

Sprawdzone:
- Zgodność istniejących wejść z migawką SELECT i pełna wspólna próba przyjazdów dla sześciu wariantów. Rozszerzony TEST powstał poleceniem `uv run python tools/calibration/run_extended_test.py` z wejściem `data/processed/test-extension-2026-11-21` i wyjściem `data/processed/final-v1-extended-test`.

Otwarte:
- Ukończenie scenariuszy i publikacja spójnego zestawu tabel, wykresów, sprawozdania i materiału na spotkanie.

## 2026-11-21 - polskie streszczenie sprawozdania

**Kto:** Kacper Lipiec

**Commity:** `(docs) napisz streszczenie sprawozdania po polsku`.

Zrobione:
- Zmieniono nagłówek i wpis w spisie treści na „Streszczenie”. Opis celu, etapów i głównych wyników zapisano po polsku.

Sprawdzone:
- Kompilacja sprawozdania i polski wpis w spisie treści.


## 2026-11-18 - rozdzielenie etapów badania w sprawozdaniu

**Kto:** Kacper Lipiec

**Commity:** `(docs) rozdziel kalibrację, ocenę i scenariusze`.

Zrobione:
- Dodano schemat etapów z wyraźną granicą zamrożenia oraz nazwano podział danych, ocenę na GPS i eksperymenty scenariuszowe w nagłówkach.
- Porównania wariantów DES przeniesiono do opisu oceny modelu. W scenariuszach wskazano przebieg kontrolny i zakres wspólnych dób TEST.

Sprawdzone:
- Kompilacja sprawozdania i układ schematu w PDF.

Otwarte / dalej:
- Przegląd sprawozdania przez autorów.



## 2026-11-18 - fotogrametryczny widok MSIP w pokazie Unity

**Kto:** Kacper Lipiec

**Commity:** `(docs) dodaj fotogrametryczny widok MSIP do pokazu Unity`.

Zrobione:
- Dodano panoramę oraz zbliżenie okolic Muzeum Narodowego z działającej sceny MSIP do sprawozdania i filmu.
- Podano źródło modelu i datę demonstracyjnego replayu DES.

Sprawdzone:
- Sprawdzono kadry, kompilację dokumentu i odczyt zaktualizowanego filmu.

Otwarte / dalej:
- Przekazanie PDF i filmu z materiałami projektu.



## 2026-11-18 - pokaz interfejsu i scen Unity

**Kto:** Kacper Lipiec
**Commity:** `(docs) pokaż interfejs i sceny Unity w sprawozdaniu`.

Zrobione:
- Dodano siedem zrzutów z działającego Unity: panoramę OSM, wyszukiwarkę, ortofotomapę z budynkami, widok linii 179, panel pojazdu, zakłócenie i nową linię do Areny.
- Złożono nagranie MP4 pokazujące ruch, zmianę kamery oraz przełączenie wariantów zakłócenia i rezerwy. W rozdziale realizacji praktycznej dodano odsyłacz do pliku filmu.

Decyzje:
- Film pokazuje interfejs w działaniu bez dodatkowych napisów, narracji ani plansz. Plik dołączono lokalnie obok PDF.

Sprawdzone:
- Obejrzano zrzuty oraz aktywne warianty scenariuszy. Sprawdzono kompilację i układ figur w PDF oraz odczyt całego MP4.

Otwarte / dalej:
- Przekazanie PDF i filmu wraz z materiałami do oddania.



## 2026-11-18 - pakiet odtwarzania i uzupełnienie sprawozdania

**Kto:** Kacper Lipiec
**Commity:** `(feat) przygotuj pakiet odtwarzania i uzupełnij sprawozdanie`.

Zrobione:
- Dodano wspólne verify/report/bundle: inwentarz SHA, 15 publikatorów w fizycznej kopii i lokalne archiwum kodu oraz analiz. Wszystkie 81 porównanych tabel CSV i figur PNG odtworzono identycznie. [Instrukcja](../README.md#odtworzenie-końcowych-wyników).
- Uzupełniono abstrakt, przegląd literatury i zakres porównań, rzeczywiste ustawienia zasobów, wyniki audytu liczników oraz wyprowadzenia w dodatku. [Dowody pełnotekstowe źródeł](raport/ZRODLA_I_DOWODY.md). Materiał spotkania zawiera krótkie wyjaśnienie liczników i figurę.

Decyzje:
- Archiwum obejmuje analizy, nie projekt Unity i mapy; dane pozostają poza Git i nie zostały wysłane do zewnętrznego serwisu. Brak pomiarów incydentu i walidacji odstępów opisano jako ograniczenia, bez wyników zastępczych.
- Publikacja odrzuca wyjście wewnątrz źródeł przed tworzeniem katalogów. Poprawkę potwierdzono dwoma testami odtwarzającymi błąd po niezależnym przeglądzie.

Sprawdzone:
- Siedem testów narzędzia odtwarzania, kontrola SHA wszystkich 81 tabel/figur, Ruff i formatowanie; pełna seria testów rozliczona w końcowej weryfikacji.
- Wbudowana kompilacja i Tectonic: PDF 50 stron, bez niezdefiniowanych odnośników i przepełnienia linii; obejrzano zmienione strony. Trzy wcześniejsze lokalne materiały/font Unity zachowały swoje SHA.

Otwarte / dalej:
- Końcowy przegląd autorów, przekazanie lokalnego archiwum zespołowi i ręczny pokaz interfejsu Unity. Rzeczywisty incydent, walidacja odstępów i dłuższy niezależny TEST wymagają dalszych danych/badań. Bez zmiany parametrów na podstawie TEST.









## 2026-11-18 - końcowy audyt liczników, postojów i czasów odcinków

**Kto:** Kacper Lipiec
**Commity:** `(feat) sprawdź końcowe liczniki i postoje GPS oraz DES`.

Zrobione:
- Zmierzono 1758 chwil, w tym pełną wspólną oś 1581 minut oraz pięć kontroli rzeczywistego BusFleet. Niezależna rekonstrukcja JSONL zgadza się z próbkowaniem Unity i flagami. [Raport](results/FINAL_AUDYT_LICZNIKOW.md).
- O ustalonej przed audytem godzinie 12:00: 325 GPS i 484 DES; z flagą przerwy 79 i 231, bez flagi 246 i 253. Pokaz odtwarza 9.11 i seed 60101. Opisano luki, filtr terenu i etapy dopasowania raportów.
- Sparowano 122 325 czasów jazdy i 135 121 postojów wewnątrz kursu; mediany różnicy DES minus GPS wynoszą +15,9 i -11,0 s. Wyłączono 570 niejednoznacznych kluczy epizodów.

Decyzje:
- Flaga przerwy nie mierzy rzeczywistego ruchu. Liczniki GPS i DES mają inne tożsamości; wynik nie wyznacza udziału błędu modelu w ich różnicy. Teren i mosty mają ustalony stan pokrycia.
- Nie zmieniono parametrów ani wejść TEST. Nowy audyt jest osobną niezmienną migawką; publikacja nie wymaga działającego Unity.

Sprawdzone:
- Trzy testy granicy 120 s, duplikatów czasu, przyszłych raportów oraz niejednoznacznych/ujemnych postojów zaliczone. Ruff poprawny. Obejrzano figurę, sprawdzono pięć rzeczywistych liczników i 1758 zgodności próbkowania. Trzy lokalne zasoby Unity pozostają niezmienione.

Otwarte / dalej:
- Pakiet odtwarzania verify/report i redakcja sprawozdania, zgodnie z poleceniem kontynuacji szerszego planu.


## 2026-11-18 - poprawki po końcowym przeglądzie czterech etapów

**Kto:** Kacper Lipiec
**Commity:** `(fix) rozdziel pary scenariuszy i zabezpiecz publikację Unity`.

Zrobione:
- Rozdzielono identyfikatory eksperymentów miasta, 179, Areny i rezerwy. Zamierzone warianty nadal współdzielą parę; przypadkowe wczytanie wycinka lub innego eksperymentu nie spełnia jej tożsamości.
- Publikator buduje kompletną kopię w katalogu tymczasowym i podmienia zarządzany cel z odzyskiwaniem poprzedniej generacji. Źródła pozostają niezmienne; awaria kopiowania i ponowienie mają regresję.
- Aktywne odnośniki 179 kierują do końcowych pakietów. Dawna instrukcja jest wyraźnie historyczna. Usunięto obietnicę wyboru scenariusza w scenie bez wariantów.

Decyzje:
- Zmiana dotyczy metadanych i sposobu publikacji. Próbki, czasy DES, parametry i wyniki badań pozostają identyczne. Żadnego ponownego dopasowania po TEST.
- Zakres przeglądu nie obejmuje nowej rekonstrukcji GPS i nowego fitu, ręcznego klikania paneli ani FPS. Ograniczenia pozostają opisane w raporcie i instrukcji.

Sprawdzone:
- Dwa testy odtworzyły kolizję par i zmianę źródła przed aktualizacją manifestu, a po poprawce przechodzą. Test eksportera sprawdza również różne rodziny przy tym samym modelu i sieci. Cały zestaw: 1052 testy zaliczone, Ruff poprawny.
- Rzeczywiste opublikowane nagłówki mają cztery odrębne tożsamości; wznowiona publikacja zachowuje poprawne manifesty źródeł. Ponownie sprawdzono wszystkie warianty Areny, rezerwy i incydentu w Unity, zero błędów konsoli.

Otwarte / dalej:
- Szerszy plan: audyt liczników/postojów, wygodny pakiet odtworzenia, literatura i końcowa redakcja. Cztery uzgodnione etapy są ukończone; branch pozostaje lokalnie do integracji.


## 2026-11-18 - końcowe paczki i sceny Unity

**Kto:** Kacper Lipiec
**Commity:** `(feat) odśwież sceny Unity końcowymi danymi TEST`.

Zrobione:
- Przygotowano paczki miasta, 179, incydentu, Areny i rezerwy na pierwszej zwykłej roboczej dobie TEST 9.11 i pierwszym seedzie 60101. Miasto: 155 linii, 10 280 kursów, 573 obiegi; osobny plan zdarzeń zachowuje te same godziny rozkładowe. [Instrukcja i zakres](unity/UNITY_FINAL.md).
- Zapisano ścieżki i opisy w dziewięciu istniejących scenach. Miasto odtwarza zapisane zdarzenia TEST do 1e-6 s; Arena i rezerwa odtwarzają własne końcowe metryki. Dalsza jazda rezerwy jest jawnie oznaczoną ilustracją według planu.
- Dodano manifesty danych i [dowody kontroli](benchmarks/final-v1/unity-runtime-check.json). Uzupełniono identyfikator pary wymagany przy zmianie scenariusza, z regresją odtwarzającą brak przed poprawką.

Decyzje:
- Data i seed są pierwszymi według protokołu, bez wyboru najlepszego obrazu względem GPS. Przykład jednej replikacji nie zastępuje średniej prognozy z 30 powtórzeń.
- Kontrola w trwałej sesji bez okna obejmuje ruch, warstwy, warianty, gotowość mapy i konsolę. Obrazy kamery nie obejmują paneli UI; nie wykonano ręcznego klikania ani pomiaru FPS aktywnego okna.

Sprawdzone:
- 1050 testów Python i 255 testów EditMode zaliczonych; Ruff i formatowanie poprawne. Sześć scen w Play po pełnym wczytaniu mapy: widoczne autobusy, rosnące klatki i zegar, wszystkie warianty, zero błędów konsoli. Obejrzano obrazy kamery 179, Areny, miasta i terminalu.
- Zachowano dokładną treść trzech wcześniejszych lokalnych materiałów/fontu. Dane pozostają poza Git. Kompilacja istniejącego sprawozdania przez edytor oraz Tectonic poprawna.

Otwarte / dalej:
- Końcowy przegląd zmian; pełny audyt liczników/postojów na nowej dobie i pojedyncze polecenie odtwarzania całego archiwum pozostają osobnymi punktami szerszego planu zamrożenia. Literatura i redakcja raportu nadal do uzupełnienia.


## 2026-11-18 - końcowe wyniki w sprawozdaniu i materiale na spotkanie

**Kto:** Kacper Lipiec
**Commity:** `(docs) zaktualizuj sprawozdanie i spotkanie po zamrożeniu danych`.

Zrobione:
- Zastąpiono pilotażowe wyniki w rozdziałach danych, modelu, realizacji, wyników, dyskusji i podsumowania. Dodano jakość źródła GPS, 160 linii, sześć wariantów, przekroje, transfer, korelacje, diagnostykę, zakłócenia, 301, rezerwę i Arenę.
- Zaktualizowano istniejący materiał spotkania, plan badawczy i instrukcję kompilacji. [Indeks końcowej serii](results/FINAL_WYNIKI.md) rozdziela zachowane wyniki od historycznych analiz i wskazuje polecenia publikacji oraz manifest.

Decyzje:
- Historyczne planowe podróże Studio-Arena pozostają osobnym studium z dojściami i przesiadkami; nie mieszamy ich z bezpośrednią ofertą DES. Niepowtórzone skany gamma, kaskad i odstępów nie stanowią końcowych wniosków liczbowych.
- Krótki TEST, jakość rekonstrukcji, ograniczenia parametrów oraz niewykonany wcześniejszy protokół nowych dni są jawne. Nie dopasowujemy na TEST. Literatura i wskazane analizy nadal pozostają do uzupełnienia.

Sprawdzone:
- Kompilacja istniejącego dokumentu przez wbudowany edytor z katalogiem projektu docs oraz Tectonic. Obejrzano strony PDF z tabelami, sprawdzono odnośniki figur i lokalne linki. Zachowano autorów, wzorzec AGH, strukturę i położenie figur/tabel [H].

Otwarte / dalej:
- Odświeżenie danych i weryfikacja scen Unity, następnie końcowy przegląd zmian. Trzy wcześniejsze zasoby Unity pozostają poza commitem.


## 2026-11-18 - szczegółowa ocena sześciu modeli po zamrożeniu

**Kto:** Kacper Lipiec
**Commity:** `(feat) uzupełnij końcowe porównanie modeli i kontrolę jakości GPS`.

Zrobione:
- Oceniono osiem dób TEST, sześć modeli i 30 seedów. Dodano zliczenie najniższych RMSE dla 160 linii, przekroje godzin, kierunków i pozycji w kursie oraz cztery wspólne maski jakości GPS. [Raport](results/FINAL_POROWNANIE_SZCZEGOLOWE.md).
- W pełnej próbie najniższy RMSE ma: rozkład na 17 liniach, pełny DES na 11, DES bez wspólnych zakłóceń na 39, DES z rozciętymi obiegami na 33, AR na 38 i model empiryczny na 22. Osobno pokazano 135 linii z co najmniej 200 przyjazdami i trzema dobami.

Decyzje:
- Ranking linii waży przyjazdy, główny wynik sieci waży doby. Nie utożsamiamy liczby zwycięstw z istotnością statystyczną. Parametry i wybór SELECT pozostają zamrożone.
- Usunięcie obu kursów niespójnych par zmienia RMSE pełnego DES z 205,12 na 204,95 s i nie zmienia kolejności modeli. To kontrola oceny ustalonych prognoz, bez dowodu stabilności parametrów po nowym dopasowaniu.

Sprawdzone:
- Wszystkie osiem partycji odtwarza metryki głównego TEST z tolerancją 1e-6 s. Obejrzano figurę, wykonano testy integracyjne publikacji; pełna seria: 1047 testów zaliczonych. Ruff poprawny.

Otwarte / dalej:
- Aktualizacja istniejącego sprawozdania i materiałów, następnie pakietów i scen Unity. Trzy wcześniejsze lokalne zmiany zasobów Unity pozostają poza commitem.


## 2026-11-18 - audyt źródeł chronologii we wszystkich kohortach

**Kto:** Kacper Lipiec
**Commity:** `(feat) wyjaśnij źródła niespójnej chronologii GPS`.

Zrobione:
- Ukończono audyt wszystkich 40 przyjętych dób CALIB/SELECT/TEST i ich osobnych grup nietypowych. Każdy odstęp sprawdzono względem czasów oryginalnych epizodów: nie wystąpił błąd arytmetyki różnicy ani przesunięcie strefy czasowej. [Raport i źródłowy wykres](results/FINAL_AUDYT_CHRONOLOGII.md).
- W CALIB znaleziono 631 odwróceń punktowych w 91 356 parach tego samego pojazdu; 600 ma rozłączne przedziały niepewności. W faktycznie zapisanym wsparciu funkcji celu jest 625 i 596 takich par na 91 122, odpowiednio około 0,69% i 0,65%.
- Prześledzono po trzy największe przypadki z sześciu kohort. Oba wyznaczone czasy w każdym z 18 przypadków występują dosłownie w surowych raportach. W 14 cofa się numer przystanku następcy, w 7 kolejny raport po wyznaczonym odjeździe leży do 5 m od jego pozycji, w 2 pojawiają się sprzeczne stany dla tego samego czasu pojazdu.
- Źródłowy przykład 304 z 13.11 pokazuje zmianę etykiet kursu i numeru przystanku podczas pobytu przy terminalu; sama mała luka do kolejnego raportu nie dowodzi odjazdu. Opisano ograniczenie obecnej rekonstrukcji granic epizodów.

Decyzje:
- Nie poprawiamy kolejności samym sortowaniem ani strefą czasową. Niewielkie odwrócenia zgodne z przedziałami niepewności są oddzielone od rzeczywiście rozłącznych przedziałów.
- Źródła, model i wcześniejsze oceny pozostają niezmiennymi wersjami. Nie twierdzimy, że parametry po ponownym fitowaniu byłyby identyczne; audyt dowodzi przecięcia problemu ze wsparciem CALIB. Ocena wrażliwości tych samych modeli na pełnej próbie oraz po wyłączeniu końców/całych kursów jest osobnym krokiem.
- Przebudowa rekonstrukcji GPS wymagałaby osobnej wersji danych i procesu dopasowania. W obecnym sprawozdaniu GPS opisujemy jako rekonstrukcję zdarzeń z raportów, z jawną jakością i ograniczeniami.

Sprawdzone:
- Wszystkie 40 partycji i partycja przecięcia wsparcia, manifesty źródeł i sumy kontrolne publikacji. Obejrzano wykres rzeczywistych stanów raportów, odtworzono obecność obu czasów w surowych danych.
- Trzy testy audytu i jeden test dowodu źródłowego zaliczone; Ruff poprawny. Produkcyjny kod `src` i trzy lokalne zasoby Unity pozostają poza zmianami.

Otwarte / dalej:
- Trwa szczegółowe porównanie sześciu modeli na ośmiu dobach TEST z czterema wspólnymi maskami jakości; następnie aktualizacja LaTeX/materiałów i eksportów Unity zgodnie z zaakceptowaną kolejnością.


## 2026-11-18 - propagacja GPS w końcowym TEST

**Kto:** Kacper Lipiec
**Commity:** `(feat) opublikuj propagację opóźnień GPS na TEST`.

Zrobione:
- Odtworzono osiem dób TEST z zamrożonych rozkładów i zdarzeń, bez symulacji i bez dopasowywania parametrów. [Raport, wykres odsetków i przedziały](results/FINAL_PROPAGACJA_TEST.md).
- W pięciu zwykłych dobach z 36 699 planowych połączeń uzyskano 20 562 pary z dobrymi końcami i 20 515 z tym samym niepustym pojazdem. Dodatkowe potwierdzenie kolejności w dostępnych raportach zachowuje 20 441 par.
- Przegląd wykazał 159 par z ujemnym rzeczywistym odstępem w ośmiu dobach, w tym 90 w zwykłych. Opublikowano osobny wariant z poprawną chronologią (20 425 par): odsetki 94,6%, 29,3% i 7,8% przy przerwach 5-<10/10-<15/>=15 min i poprzednim spóźnieniu >=10 min. Porównywalna z CALIB próba pozostaje jawnie oznaczona.
- Przy spóźnieniu poprzednika >=10 min odsetek kolejnych odjazdów >=2 min po planie wynosi 94,7% przy przerwie 5-<10 min (150 par), 27,9% przy 10-<15 min (487 par) i 7,6% przy >=15 min (2071 par). Komórka <5 min zawiera tylko trzy pary i ma jawną etykietę małej próby.
- Bez 704 po obu stronach zostaje 19 987 par. Dla przerwy <5 min i spóźnienia poprzednika <5 min odsetek zmienia się z 47,0% (1313 par) do 31,2% (847 par). Potwierdzenie następstwa w raportach zmienia odsetki o najwyżej 0,091 pp w komórkach obu prób mających N>=30.

Decyzje:
- Zachowano definicję CALIB wymagającą zgodnego pojazdu; następstwo w raportach stanowi dodatkową kontrolę. Brakujących kursów ani końcowych przystanków nie zastępujemy widocznymi sąsiadami.
- Główny odsetek jest ilorazem sum par jak w CALIB, osobno zapisano średnie dobowych odsetków. Bootstrap 5000 razy losuje całe doby (seed 69007), zachowując parowanie zakresów 704; puste mianowniki są jawne i wyłączają publikację przedziału, zamiast dawać 0%.
- Zgodność pojazdu i następstwo kursów w raportach nie gwarantują chronologii końców. Dodano audyt liczebności i największego odwrócenia (1064 s) oraz osobne pełne przeliczenie `chronological_vehicle`, bez zmiany zamrożonych wejść i metryk modeli.
- Zależność przerw i późnych odjazdów ma charakter obserwacyjny. Nie przypisujemy jej przyczynowo wydłużeniu przerwy ani nie twierdzimy, że ta analiza GPS potwierdza warunkową propagację DES.

Sprawdzone:
- Wszystkie osiem niezmiennych partycji i zgodność wejść z głównym TEST, pełne siatki przedziałów oraz zgodność liczników z audytem jakości.
- Pełny zestaw 1038 testów zaliczony po poprawkach w 152,07 s; sześć testów tej ścieżki obejmuje też chronologię, brak mutacji pierwotnych par i całą publikację. Test regresyjny wykazał błędne odrzucenie takich samych kluczy przy różnych porządkach categorical/tekstowym; porównujemy teraz zbiory kluczy i osobno odrzucamy duplikaty. Nie zmieniano wyliczonych par ani liczebności.
- Ruff, formatowanie, sumy kontrolne publikacji i odnośniki sprawdzone; obejrzano właściwy wykres. Niezależny przegląd wykrył brak audytu chronologii; poprawkę i pełną analizę wrażliwości zaakceptowano w ponownym przeglądzie. Szczegółowe pary i identyfikatory pojazdów pozostają lokalnie, publikacja zawiera agregaty.

Otwarte / dalej:
- Ustalić przyczynę odwróconych czasów na poziomie źródłowych znaczników i rekonstrukcji końców; obecny raport jawnie dokumentuje problem i czułość wyniku.
- Rozliczenie pozostałych analiz i definicji końcowych wyników, aktualizacja LaTeX, materiałów spotkania i eksportów Unity. Całe zamrożenie pozostaje otwarte.


## 2026-11-18 - końcowe korelacje wspólnych odcinków

**Kto:** Kacper Lipiec
**Commity:** narzędzie `04229837`; `(feat) opublikuj korelacje wspólnych odcinków TEST`.

Zrobione:
- Ukończono osiem dób TEST x 30 seedów pełnego DES/no_u, przy zamrożonych 390 parach obejmujących 105 linii. [Raport z wykresem i przedziałami](results/FINAL_WSPOLNE_ODCINKI.md).
- Na pięciu zwykłych dobach po centrach CALIB średnia korelacja wynosi GPS 0,335, pełny DES 0,754, bez u 0,451. Bezwzględny błąd korelacji to odpowiednio 0,436 i 0,292 dla modeli; różnica pełny minus bez u +0,144, 95% bootstrapu dni [+0,125; +0,165].
- Po usunięciu średnich każdego odcinka danej doby różnica błędów wynosi +0,247 [+0,236; +0,260]. Kontrola stałego składu 146 par dla profilu CALIB i 145 dla wariantu wewnątrz odcinka zachowuje kierunek wyniku.
- Opublikowano pokrycie, wszystkie pary/doby, braki i wyniki kontroli. Liczba par GPS na zwykłą dobę wynosi 176-343 lub 175-340 zależnie od definicji; braki nie dostały korelacji równej zero.

Decyzje:
- Wynik wskazuje na zbyt silne powiązanie przyrostów w pełnym DES w tej próbie. Nie dowodzi braku rzeczywistych wspólnych zakłóceń. Nie dokonujemy nowego wyboru ani fitu na TEST.
- Błąd korelacji jest średnią błędów poszczególnych realizacji, nie błędem średniej korelacji. Pary mają równą wagę w dobie, doby w grupie. Bootstrap losuje całe doby, nie traktuje par ani seedów jak niezależnych dni.
- Kontrola wewnątrz odcinka może też usunąć stały składnik rzeczywistego zakłócenia, dlatego nie zastępuje głównego profilu CALIB. Fallbacki centrów dotyczą jawnie wszystkich obserwowanych odcinków, nie tylko kwalifikowanych par.

Sprawdzone:
- Całość ośmiu partycji i zamrożenie CALIB, siatki par/metod/seedów, zgodność komórek modeli oraz sumy kontrolne publikacji. Wszystkie n/MAE/RMSE/bias każdej linii, replikacji i średniej prognozy odtworzone dokładnie względem głównego TEST (maksymalna różnica 0 s).
- Pełny zestaw 1031 testów zaliczony w 177,62 s; po dodaniu testu całej publikacji zaliczono dziewięć testów tej ścieżki. Obejmują też uszkodzenie artefaktu i zakaz usuwania niedostępnych replikacji z porównania. Ruff i formatowanie poprawne.
- Właściwy wykres obejrzany i dopracowany; niezależny przegląd bez uwag. Trzy niezwiązane zmiany Unity pozostają poza commitami.

Otwarte / dalej:
- Rozliczenie pozostałych utrzymanych analiz oraz aktualizacja dokumentu LaTeX, materiałów spotkania i eksportów Unity. Całe zamrożenie pozostaje otwarte.


## 2026-11-18 - ścieżka oceny wspólnych odcinków

**Kto:** Kacper Lipiec
**Commity:** `(feat) oceń wspólne zmiany opóźnień na odcinkach`.

Zrobione:
- Przygotowano dobór wszystkich par na zwykłych dobach CALIB: zakwalifikowano 390 par z co najmniej 30 wspólnymi komórkami i 10 różnymi oknami na co najmniej trzech dobach. Okno ma 900 s, jak zamrożone pole u.
- Uruchomiono pełny DES/no_u na ośmiu dobach TEST i 30 seedach. Oba warianty korzystają z identycznych komórek GPS; kontrolujemy odtworzenie metryk wszystkich linii względem głównego TEST.
- Przygotowano dwa profile korelacji: po centrach CALIB oraz po dodatkowym centrowaniu wewnątrz odcinka danej doby. Publikacja rozlicza brakujące wyniki i stały skład par, z bootstrapem całych sparowanych dób.

Decyzje:
- Progi i definicje zapisano w [planie](superpowers/plans/2026-11-16-final-data-freeze.md) przed obliczeniem nowych korelacji TEST. To dodatkowa diagnostyka po innych ocenach TEST, bez ponownego fitu lub wyboru modelu.
- Nie zastępujemy nieokreślonej korelacji zerem. Dla porównania modeli wymagamy wszystkich 30 replikacji obu wariantów na tym samym wsparciu.
- Pierwsze przygotowanie zatrzymało się przed zapisem partycji: factorize nie zachował nazw kolumn komórek. Po teście regresyjnym przywrócono nazwy jawnie i rozpoczęto nowy katalog `comparison-shared-test-v2`; pierwotny zachowano jako zastąpiony.

Sprawdzone:
- Osiem testów obejmuje mylącą korelację między odcinkami, brak wyniku przy stałej i małej próbie, dobór par, kierunek/okno i uśrednianie komórek, komplet replikacji oraz brak ich wybiórczego usuwania.
- Dwie pierwsze doby ukończone z poprawnym odtworzeniem głównego TEST. Na pierwszej dobie GPS kwalifikuje 179 par dla profilu CALIB i 178 dla kontroli. Pozostałe doby nadal trwają.

Otwarte / dalej:
- Ukończyć pełną serię, opublikować wyniki i obejrzeć właściwy wykres. Całe zamrożenie i aktualizacja LaTeX/Unity pozostają otwarte.


## 2026-11-18 - ukończone rozkłady opóźnień całej sieci

**Kto:** Kacper Lipiec
**Commity:** narzędzie `597b3c64`; `(feat) opublikuj końcowe rozkłady opóźnień sieci`.

Zrobione:
- Ukończono osiem dób TEST, sześć wariantów i 30 seedów. Wspólne wsparcie obejmuje 524 511 przyjazdów w pięciu zwykłych dobach oraz 345 485 w trzech nietypowych. [Raport i wykres](results/FINAL_ROZKLADY_OPOZNIEN.md).
- Opublikowano mediany, P90/P99, przekroczenia progów i przyjazdy przed czasem dla całej sieci i linii. Osobne agregaty dotyczą dni roboczych, weekendów i dni nietypowych. Rozkład realizacji i rozkład średniej prognozy pozostają oddzielne.
- Na zwykłych dobach pełny DES ma średni dobowy P90 bezwzględnego odchylenia 438,4 s wobec 303,2 s w GPS. Spóźnienia ponad 10 minut to 4,0% wobec 2,2%, a przyjazdy ponad minutę przed planem 12,4% wobec 0,8%.

Decyzje:
- Wyniki opisują zamrożony model; nie zmieniamy parametrów ani wyboru modelu po TEST. Niższy błąd średniej prognozy nie oznacza zgodności rozkładu realizacji.
- Każda doba ma równą wagę. Percentyle agregatu są średnimi percentyli dobowych, nie percentylami całej połączonej próby. Odsetki w różnicach mają jednostkę punktów procentowych.
- Statystyka przyjazdów przed czasem nie oznacza odjazdów przed planem. Czekanie obowiązuje na początku każdego kursu, bez dodatkowego czekania na przystankach pośrednich.

Sprawdzone:
- Wszystkie osiem niezmiennych partycji i siatki modeli, reprezentacji, seedów oraz liczebności. Odtworzenie n/MAE/RMSE/bias głównego TEST dla każdej linii i replikacji oraz średniej prognozy; maksymalna różnica poniżej 1e-12 s.
- Pełny zestaw 1023 testów zaliczony w 171,76 s, w tym test całej publikacji z figurą i sumami kontrolnymi. Ruff i kontrola formatowania poprawne. Obejrzano właściwy wykres.

Otwarte / dalej:
- Współzmienność opóźnień na wspólnych odcinkach, rozliczenie pozostałych analiz historycznych oraz aktualizacja LaTeX, materiałów spotkania i eksportów Unity. Całe zamrożenie nie jest jeszcze zamknięte.


## 2026-11-18 - odtwarzanie rozkładów opóźnień TEST

**Kto:** Kacper Lipiec
**Commity:** `(feat) odtwórz rozkłady opóźnień końcowego TEST`.

Zrobione:
- Dodano wznawialną ocenę rozkładów całej sieci na ośmiu dobach TEST, sześciu wariantach i tych samych 30 seedach co w głównej ocenie. Przygotowano publikację mediany, P90/P99, spóźnień ponad 5/10 minut i przyjazdów przed czasem.
- Oddzielono rozkład 30 realizacji od rozkładu średniej prognozy. Agregaty nadają równą wagę dobom; braki GPS nie są zerami.

Decyzje:
- Parametry i główne metryki TEST pozostają zamrożone. Każda doba musi odtworzyć liczebności i błędy wszystkich linii, modeli i seedów do 1e-6 s przed zapisem wyników.
- Pierwsze uruchomienie przerwano przed publikacją doby po wykryciu niezgodności typów nullable Pandas z NumPy w kontroli metryk. Poprawiono wyłącznie adapter porównania liczb i uruchomiono nowy katalog `comparison-distributions-test-v2`; stary artefakt zachowano z oznaczeniem zastąpienia.

Sprawdzone:
- Sześć testów obejmuje progi, zachowanie skrajności, różnicę między średnią a mieszaniną, typy nullable, równe wagi dni, braki linii i odrzucenie niepełnych publikacji. Ruff i kontrola formatowania poprawne.
- Pierwsze dwie ukończone doby odtworzyły główne metryki z maksymalną różnicą poniżej 6e-13 s. Pozostałe doby i pełna publikacja nadal trwają.

Otwarte / dalej:
- Ukończyć osiem dób, opublikować rzeczywiste wyniki i obejrzeć wykres. Następnie ocena współzmienności oraz aktualizacja dokumentu i eksportów Unity.


## 2026-11-18 - stabilność Monte Carlo i skrajne opóźnienia

**Kto:** Kacper Lipiec
**Commity:** `(feat) sprawdź stabilność Monte Carlo i ogony opóźnień`; pozostałe diagnostyki `d3d4897a`, `7e6423a0`.

Zrobione:
- Ukończono 3090 przebiegów: na każdej z trzech dób CALIB 30 oryginalnych i 1000 dodatkowych seedów. [Raport i wykres](results/FINAL_STABILNOSC_MC.md).
- Z góry przyjęto pierwsze poniedziałek, sobotę i niedzielę CALIB oraz linie 124/144/169/173/174/179/195/301/610 i fallback 476, wybrany według liczebności CALIB. Dobór nie korzysta z wyników TEST.
- Oryginalne 30 losowań daje średnią różnicę prognozy względem referencji 1000 około 20,7-23,4 s na przyjazd. Dla dodatkowych 100 różnica wynosi około 11,0-11,9 s, a dla 300 około 5,6-7,4 s.
- W dodatkowej próbie nie wystąpiły szumy eta ani czasy jazdy odcinka ponad godzinę. Maksymalne dodatnie eta wyniosło 764,5 s; największy czas odcinka 928,9 s. Zachowano wszystkie realizacje i skrajności.

Decyzje:
- Referencja 1000 sama ma błąd Monte Carlo; podzbiory są w niej zagnieżdżone, a oryginalne 30 seedów jest osobnym porównaniem. Różnica średnich prognoz nie jest błędem względem GPS ani niepewnością sparowanej różnicy modeli.
- Symulujemy pełne obiegi, z zachowaniem pełnosieciowych losowań. Dla pierwszego oryginalnego i dodatkowego seeda każdej doby sprawdzono zgodność projekcji z pełną symulacją do 1e-6 s.
- Nie zmieniamy parametrów, wyboru modelu ani głównej oceny TEST. Brak godzinnych losowań nie dowodzi ograniczonego ogona ani dobrego dopasowania dużych opóźnień: m.in. 301 zaniża ich skalę względem GPS w badanych dobach.

Sprawdzone:
- Wszystkie 315 niezmiennych partycji wejść, checkpointów i stabilności oraz komplet seedów i linii. Skończone prognozy na wspólnych przyjazdach GPS; braki 476 w weekendy pozostają jawne.
- Test uwzględnienia ekstremalnego wyniku, mapowania GPS na fizyczną kolejność tablic sieci i odrzucenia braków publikacji. Pięć testów trzech diagnostyk zaliczonych; pełny zestaw 1016 testów zaliczonych w 172,96 s. Ruff i formatowanie poprawne.
- Obejrzano wszystkie trzy właściwe wykresy i sprawdzono SHA raportów oraz figur. Odrębne dane i definicje pozostały bez zmian.

Otwarte / dalej:
- Przenieść ukończone analizy do sprawozdania i materiałów, odświeżyć paczki Unity oraz domknąć pozostałe kontrole całej końcowej serii.


## 2026-11-18 - ranking podatności sześciu odcinków

**Kto:** Kacper Lipiec
**Commity:** `(feat) oceń historyczne rankingi podatności odcinków`.

Zrobione:
- Porównano dwa wcześniej istniejące wskaźniki z końcowymi efektami DES, osobno dla pięciu dób i dawek 2/5/10 min. [Raport i wykres](results/FINAL_RANKINGI_PODATNOSCI.md).
- Liczba przejazdów daje średnie korelacje rang około 0,727 / 0,750 / 0,675. Wskaźnik przerw i obiegów jest stały przy 2 i 5 min, więc nie ma określonej korelacji; przy 10 min średnia wynosi 0,793.
- Wartości wskaźników z GTFS zapisano w osobnej niezmiennej migawce, bez odczytu efektów DES do ich obliczenia.

Decyzje:
- Zachowano dokładnie historyczną implementację z commita bdc80c3d. Nowe wartości są przeliczone retrospektywnie; nie przedstawiamy tego jako nowego prospektywnie zamrożonego eksperymentu.
- Stały ranking ma brak korelacji, zamiast zera. Tabela podaje liczbę ocenialnych dób, a wykres pokazuje również poszczególne doby.
- Uproszczony wskaźnik nie odwzorowuje losowego stanu przed incydentem ani minimum obrotu. Jego zerowa wartość nie wyklucza skutków w DES. Zgodność z DES nie potwierdza przewidywania rzeczywistych incydentów.

Sprawdzone:
- Wersja pliku wzoru jest bajtowo zgodna z historycznym commitem; rozkłady odpowiadają zamrożonemu scenariuszowi. Komplet 90 przypadków lokalizacja/dawka/doba.
- Test remisów i stałego rankingu zaliczony; braki pozostają jawne. Właściwy wykres i tabela sprawdzone, Ruff poprawny.

Otwarte / dalej:
- Przenieść wnioski i ograniczenia do dokumentu końcowego, bez dopasowania nowej heurystyki do tych samych wyników.


## 2026-11-18 - diagnostyka historii i granic parametrów

**Kto:** Kacper Lipiec
**Commity:** `(feat) opisz diagnostykę końcowego dopasowania`.

Zrobione:
- Sprawdzono 310 pełnych restartów po 64 próby, osiem parametrów 155 wybranych modeli i historie warstw wspólnych. [Raport i wykres](results/FINAL_DIAGNOSTYKA_DOPASOWANIA.md).
- Na 99 liniach najlepszą próbę znaleziono w ostatnich 16 próbach. Na 71 wybranych historiach cel poprawiał się w ostatniej ćwiartce o ponad 2%; 81 modeli ma co najmniej jeden parametr w skrajnych 5% zakresu.
- Odległości dla zakresów logarytmicznych liczone są w skali logarytmicznej. Źródłowe tabele zachowują osobno rozrzut restartów i każdą granicę parametru.

Decyzje:
- To diagnoza ograniczeń ukończonego budżetu, bez ponownego dopasowania lub rozszerzania granic po TEST. Późna poprawa celu nie dowodzi poprawy na nowych danych.
- Dla wspólnych warstw rozdzielono końcową ćwiartkę budżetu od wcześniejszej bramki ostatnich 16 prób. Rozrzut parametrów nie jest przedziałem ich niepewności.

Sprawdzone:
- Każda lokalna historia odpowiada SHA zamrożonego raportu fitu, a wybrane pliki parametrów odpowiadają końcowemu rejestrowi. Historie wspólne czytane są z zamrożonych kapsuł stabilności i grup.
- Robocza historia korytarza zawiera dodatkową kolumnę details względem kapsuły stabilności; sprawdzono różnicę schematu i do audytu użyto wersji zamrożonej. Bez zmiany prób ani parametrów.
- Test późnej poprawy i skali logarytmicznej zaliczony; Ruff poprawny, właściwy wykres obejrzany.

Otwarte / dalej:
- Zestawić diagnostykę z dodatkowymi losowaniami i rankingiem, następnie przenieść ograniczenia do końcowego dokumentu.


## 2026-11-18 - ocena transferu modelu na sześć wyłączonych linii

**Kto:** Kacper Lipiec
**Commity:** `(feat) oceń transfer modelu na wyłączone linie`.

Zrobione:
- Oceniono zamrożone prognozy linii 123/138/139/194/494/704 oraz indywidualne modele i rozkład na wspólnych przyjazdach. Ukończono osiem dób TEST, trzy warianty i 30 seedów. Zwykłe doby obejmują 64 696 przyjazdów, nietypowe 39 394. [Raport, wykres i wyniki](results/FINAL_TRANSFER_LINII.md).
- Dla prognoz lokalnych zastosowano dokładnie ten sam bank CALIB i zakres sześciu linii co w zamrożonej ocenie przestrzennej. Pierwszy seed transferu w każdej dobie odtworzono do tolerancji 1e-6 s.
- Na zwykłych dobach średni dobowy RMSE wynosi 222,0 s dla transferu, 218,5 s dla parametrów indywidualnych i 201,0 s dla rozkładu. Indywidualny model ma niższy RMSE od transferu na trzech z sześciu linii przy agregacji przyjazdów danej linii.

Decyzje:
- Sześć linii wyłączono jednocześnie z uczenia wspólnych warstw i banku startów. To ustalony test przenoszenia na zbiór kontrolny, nie sześć osobnych ponownych dopasowań warstw.
- Zachowano wszystkie zamrożone prognozy. Nie dopasowano modeli po TEST. Do porównania wygenerowano wyłącznie prognozy istniejących parametrów lokalnych ze zgodnymi warunkami brzegowymi.
- Pełnosieciowa ocena całych obiegów i ocena wybranego zakresu z bankiem poprzedników są osobnymi eksperymentami. Rozdzielono także średnią dobowych RMSE od wyniku po wszystkich przyjazdach linii.
- Sparowana różnica lokalny minus transfer wynosi -3,6 s, a 95% przedział z losowania dób od -16,3 do +7,9 s. Próba nie rozstrzyga jednolitej przewagi indywidualnego dopasowania.

Sprawdzone:
- Wszystkie osiem partycji, zgodność modeli wspólnych, CALIB banku, identyczne liczebności przyjazdów dla wariantów i seedów. Linia 494 jest ocenialna tylko w dwóch zwykłych dobach; brak GPS nie jest zerowym błędem.
- Test wspólnego banku i zakresu, odrzucenie brakujących dób oraz regresja porównania Int64/int64. Publikacja pierwotnie odrzucała identyczne liczebności o różnych typach całkowitych; poprawiono porównanie wartości i sprawdzono rzeczywisty błąd liczebności.
- Jedenaście testów adaptera, metryk i mechanizmu przestrzennego zaliczonych; Ruff i formatowanie poprawne. Właściwy wykres obejrzany, legenda i opisy nie zasłaniają wartości. Pełny zestaw: 1011 testów zaliczonych w 174,47 s.

Otwarte / dalej:
- Rankingi podatności, ogony opóźnień, stabilność losowań i diagnostyki dopasowania, aktualizacja końcowego dokumentu oraz Unity.


## 2026-11-18 - komplet końcowej symulacji linii do Areny

**Kto:** Kacper Lipiec
**Commity:** `(docs) opublikuj końcową symulację linii do Areny`; adapter `a0bce2fa`, publikacja `16f72cfd`.

Zrobione:
- Ukończono pięć dób, 30 powtórzeń i 13 wariantów: 1950 przebiegów oraz 23 400 wierszy miar. [Raport z wykresem i tabelami](results/FINAL_LINIA_ARENA.md).
- Przy odjazdach co 15 min miara oczekiwania bezpośredniej nowej linii wynosi około 7,7 min do Areny i 7,5 min w przeciwnym kierunku dla parametrów grupy częstych linii. Na fragmentach trasy porównano także baseline i wzmocnienie 139/124.
- Koszt nowej linii wynosi średnio 118,25 / 82,39 / 69,95 pojazdogodziny na dobę przy odjazdach co 10/15/20 min, ze szczytem floty 10/7/6 pojazdów.

Decyzje:
- Brak bezpośredniego kursu baseline lub wzmocnienia pozostaje brakiem miary, bez twierdzenia o braku możliwości podróży z przesiadką. Miary dotyczą określonych słupków i pełnych odstępów w oknie.
- Wyniki są warunkowe względem trzech wariantów transferu parametrów i pięciu dób. Nie prognozują liczby pasażerów ani opłacalności finansowej.

Sprawdzone:
- Wszystkie 155 partycji planów i wyników, ich SHA, komplet siatki wariantów i relacji. Różnica trajektorii oryginałów wynosi dokładnie 0 s, bez naruszeń chronologii.
- Właściwy wykres obejrzany; raport i jego dane sprawdzone. Manifest kontroli SHA `45769284f4fdb61513f9510d910de3ded23494f61c3994e26bd82e6e7c2465f9`.

Otwarte / dalej:
- Ocena linii wyłączonych z kalibracji, rankingi i pozostałe diagnostyki, sprawozdanie oraz Unity.


## 2026-11-18 - zaliczony smoke i pełna seria Areny

**Kto:** Kacper Lipiec
**Commity:** `(feat) przygotuj publikację końcowej serii Areny`; adapter `a0bce2fa`.

Zrobione:
- Ukończono pięć dób smoke i wszystkie 65 przebiegów. Różnica trajektorii oryginalnych kursów wynosi dokładnie 0 s, nie ma naruszeń jazdy ani obrotu. Wszystkie porównania planowego budżetu mieszczą się w 5%; największa różnica wynosi 4,4891%.
- Potwierdzono, że koszty odtwarzają wcześniejszy audyt przygotowania profili. Zapisano publiczną [kontrolę techniczną](benchmarks/final-v1/arena-smoke-complete.json).
- Po zaliczeniu bramki wystartowała pełna seria: pięć dób, 30 seedów, 13 wariantów. Dodano publikację pełnych wyników, kosztów i wykresu oczekiwania w dwóch kierunkach. Publikacja odrzuca smoke oraz niekompletną siatkę.

Decyzje:
- Brak bezpośredniej oferty pozostaje brakiem miary oczekiwania, zamiast zerem. Wzmocnienie 139/124 może poprawiać fragmenty podróży bez tworzenia bezpośredniego kursu całej relacji.
- Uśredniamy najpierw replikacje w dobie, potem doby z równymi wagami. Przedział dla miary oczekiwania losuje całe doby i ma zakres pięciu wskazanych dni.
- Miara oczekiwania wykorzystuje pełne odstępy między pierwszym i ostatnim odjazdem w oknie; czas pokrycia pozostaje w tabelach. Nie jest to cała podróż od drzwi do drzwi.

Sprawdzone:
- Wszystkie dzienne plany i replikacje smoke oraz ich SHA, identyczność kosztów z przygotowaniem do tolerancji 1e-9 h.
- Publikację i układ wykresu sprawdzono na osobnej, jawnie oznaczonej kopii smoke w `/tmp`; te liczby i pliki nie są publikowane jako końcowa seria. Przy tej kontroli poprawiono tworzenie katalogu raportu.
- Zestaw 32 testów adaptera, metryk, wspólnych szumów i publikacji zaliczony; Ruff i formatowanie poprawne. Pełny zestaw po dodaniu adapterów: 1008 testów zaliczonych w 148,47 s.

Otwarte / dalej:
- Pełna seria trwa. Po komplecie ma automatycznie powstać właściwy raport; następnie trzeba sprawdzić jego wyniki i wykres.
- Rankingi podatności i pozostałe diagnostyki, sprawozdanie końcowe oraz Unity.


## 2026-11-18 - komplet końcowych zakłóceń w sześciu lokalizacjach

**Kto:** Kacper Lipiec
**Commity:** `(docs) opublikuj końcowe wyniki zakłóceń`; narzędzia `92f659a0`.

Zrobione:
- Ukończono 150 par doba/seed i 2700 porównań interwencji z kontrolą, z dawkami 2/5/10 min. [Raport z wykresem i tabelą](results/FINAL_ZAKLOCENIA.md).
- Przy pięciu minutach Muzeum Narodowe -> Jubilat daje średnio 12,2 kolejnego opóźnionego kursu. Rondo Grunwaldzkie -> Konopnickiej oraz Plac Inwalidów -> AGH / UR mają po 19,2 bezpośrednio opóźnionego kursu, ale odpowiednio 10,8 i 5,9 kolejnego kursu.
- Raport rozdziela wpływ dawki, doby i lokalizacji oraz podaje zakres wniosków. W tabelach pozostają zasięg, czas ostatniego przekroczenia progu i skutki utrzymujące się do końca obiegu.

Decyzje:
- Każda doba ma równą wagę. Przedziały bootstrapowe losują całe doby, zachowując parowanie lokalizacji; nie służą twierdzeniom o stabilności sezonowej.
- Kolejność średnich skutków zmienia się wraz z dawką. Wyższa średnia przy nakładających się przedziałach nie rozstrzyga przewagi lokalizacji.

Sprawdzone:
- SHA wszystkich 150 partycji i podsumowania `7bed7caa5c81c787e073ec79ba471113e1e8a3bd079a811ca52c77da313d7519`, pełna siatka 2700 kluczy i skończone wyniki.
- Obejrzano właściwy wykres i sprawdzono opis. Po dodaniu interpretacji publikacja odtworzyła te same wyniki i wykres; zmienił się wyłącznie opis raportu.
- Zestaw 32 testów adaptera Areny, metryk, szumów i bramek publikacji zaliczony; Ruff i formatowanie poprawne.

Otwarte / dalej:
- Pełna seria Areny jest w toku. Pozostają rankingi podatności, pozostałe diagnostyki oraz aktualizacja sprawozdania i Unity.


## 2026-11-18 - uruchomienie końcowej symulacji linii do Areny

**Kto:** Kacper Lipiec
**Commity:** `(feat) uruchom końcowy eksperyment linii do Areny`.

Zrobione:
- Przygotowano adapter końcowego modelu dla baseline, nowej linii z odstępem 10/15/20 min i wzmocnienia 139/124 o porównywalnym koszcie. Nowa linia ma trzy warianty transferu parametrów: grupa frequent, linia 139 i linia 124.
- Profile przejazdów pochodzą wyłącznie z 19 dób CALIB i wcześniejszej niezmiennej migawki przygotowania. Geometria, słupki i punkty dojścia pozostają bez zmian. Obecny eksperyment DES mierzy relacje bezpośrednie, nie pełne podróże z przesiadkami.
- Uruchomiono smoke: pięć zwykłych dób TEST, po jednym seedzie i 13 wariantach. Pełna seria 5x30 może uruchomić się dopiero po zgodnej i kompletnej próbie technicznej.

Decyzje:
- Finalne minima obrotu dawców wynoszą około 98,0 s (frequent), 73,8 s (124) i 1,9 s (139). Przyjęte 360 s spełnia wszystkie minima, więc przygotowany audyt planowego kosztu zachowuje ważność.
- Seedy 60101-60130 i mapowanie na dobę są wspólne z oceną końcową. Transfer dodaje parametry tylko nowej linii i nie zmienia istniejących modeli.
- Próba techniczna sprawdza chronologię, minimalne czasy jazdy i obrotu, budżet oraz identyczność trajektorii wszystkich oryginalnych kursów. Wynik smoke nie jest końcową analizą niepewności.

Sprawdzone:
- Test transferu zachowuje oryginalne modele i odrzuca dawcę bez lokalnego dopasowania. Bramka full odrzuca deklarację ukończenia smoke z brakującymi partycjami dni.
- Łącznie 21 testów adaptera, istniejącego mechanizmu nowej linii i wspólnych szumów zaliczonych. Ruff i formatowanie poprawne.

Otwarte / dalej:
- Potwierdzić pięć kompletnych dób smoke, uruchomienie pełnej serii, następnie opracować jej wyniki. Sześć lokalizacji zakłóceń nadal się liczy.
- Rankingi i pozostałe diagnostyki, raport końcowy oraz Unity.


## 2026-11-18 - komplet wyników autobusu rezerwowego

**Kto:** Kacper Lipiec
**Commity:** `(docs) opublikuj końcowe wyniki autobusu rezerwowego`; narzędzia `2391eccd`.

Zrobione:
- Ukończono wszystkie 150 symulacji incydentu i 1350 ocen oferty. [Raport z tabelą i wykresem](results/FINAL_AUTOBUS_REZERWOWY.md) rozdziela obie reguły oraz czas reakcji 2/5/10 min.
- Reguły wybrały różne linie tylko w dwóch ze 150 par dla reakcji 2 min; dla 5 i 10 min decyzje były takie same. Dla reguły przerwy przy reakcji 2 min największa część przerwy zmalała średnio o 283,8 s, a średni czas do odjazdu o 4,5 s. Przy 5 min zmiany wyniosły odpowiednio 219,3 s i 6,2 s.
- Raport wskazuje konkretne kierunki, słupki, definicje miar i ograniczenie do dodatkowego odjazdu na jednym terminalu.

Decyzje:
- Interpretujemy osobno ograniczenie największej przerwy i średni czas do odjazdu. Uśrednienie trzech linii i całej godziny daje mały efekt pojedynczego dodatkowego odjazdu; nie jest to miara liczby obsłużonych pasażerów.
- Zachowano wszystkie replikacje i doby z równymi wagami. Nie dopasowano reguł ani modelu do końcowych wyników.

Sprawdzone:
- Kompletność kluczy i SHA 150 partycji oraz podsumowania `b6cff625ab10a14900ce18440b560e922b0ece357bb9d4cc42f7b640ab7de4fa`. Ukończenie i publikacja mają osobne manifesty.
- Obejrzano wykres i sprawdzono raport. Nazwy słupków potwierdzono w zamrożonym GTFS. Sześć testów adaptera, reguł i publikacji zaliczonych; Ruff i formatowanie poprawne.

Otwarte / dalej:
- Zakłócenia sześciu lokalizacji nadal się liczą. Pozostają linia do Areny, rankingi i diagnostyki, aktualizacja końcowego dokumentu i Unity.


## 2026-11-18 - końcowe porównanie reguł autobusu rezerwowego

**Kto:** Kacper Lipiec
**Commity:** `(feat) przelicz reguły autobusu rezerwowego na końcowym modelu`.

Zrobione:
- Uruchomiono 150 sparowanych symulacji incydentu Muzeum Narodowe -> Jubilat na pięciu zwykłych dobach TEST i 30 seedach. Dla każdej porównujemy brak rezerwy oraz reguły największego opóźnienia i najdłuższej przerwy, z reakcją po 2/5/10 min.
- Zachowano terminal Os. Podwawelskie i trzy wcześniejsze oferty 124/300/708. Decyzja powstaje o 17:00, wyłącznie z rozkładu i wykonanych zdarzeń. Przyszłe odjazdy służą dopiero ocenie oferty.
- Dodano publikację pełnej siatki 1350 ocen, wyników dobowych, wyboru linii i wykresów, po kontroli kompletności wszystkich partycji.

Decyzje:
- Autobus i kierowca są dostępni na terminalu w chwili decyzji. Każda reguła osobno korzysta z tego samego jednego zasobu. Przy braku odpowiedniej przerwy rezerwa pozostaje na miejscu.
- Jest to studium dodatkowego odjazdu na jednym terminalu. Nie symulujemy trasy i powrotu nowego pojazdu; planowy czas jednokierunkowej usługi nie jest pełnym kosztem dyżuru.
- Średni czas do odjazdu zakłada równomierne przychodzenie między 17:00 a 18:00 i równe wagi trzech linii. Nie zastępuje oceny z liczbą pasażerów.

Sprawdzone:
- Test zmienia przyszłe czasy zdarzeń i potwierdza te same prognozy oraz wybory linii; ocena końcowego skutku może się zmienić. Sprawdzono pojedynczy zasób, dwa różne wybory oraz odrzucenie niepełnych wyników przez publikację.
- Sześć testów adaptera, istniejących reguł i publikacji zaliczonych. Ruff i formatowanie sprawdzone. Pierwsze produkcyjne partie są poprawne.

Otwarte / dalej:
- Ukończyć serię i zweryfikować właściwy raport oraz wykres. Zakłócenia sześciu lokalizacji również nadal się liczą.
- Linia do Areny, rankingi, pozostałe diagnostyki, raport końcowy i Unity.


## 2026-11-18 - wyniki końcowego eksperymentu z przerwami 301

**Kto:** Kacper Lipiec
**Commity:** `(docs) opublikuj końcowe wyniki przerw linii 301`; narzędzia `92f659a0`.

Zrobione:
- Ukończono pięć zwykłych dób TEST, 30 sparowanych powtórzeń i cztery warianty planu, łącznie 600 przebiegów. [Raport z tabelą i wykresem](results/FINAL_PRZERWY_301.md).
- Dodano podsumowanie: wariant +5 min daje średnio 108,7 s spóźnienia względem własnego planu, wobec 107,7 s w kontroli. Faktyczny przyjazd przesuwa się o 276,0 s, a zajętość pojazdów rośnie o 1,2 h na dobę.

Decyzje:
- Wynik obejmuje kursy 301 w całej dobie, z pominięciem pierwszego przystanku. Doby mają równe wagi. Przy tej definicji i w tej próbie dodanie przerw nie poprawiło średniej punktualności; nie zmieniamy parametrów po TEST.
- Zajętość obejmuje czas między początkiem i końcem obiegu, łącznie z przerwami. Nie przedstawiamy jej jako liczby dodatkowych pojazdów potrzebnych do zachowania godzin odjazdów.

Sprawdzone:
- Wszystkie 150 niezmiennych partycji i ich manifesty, pełna siatka wariantów, skończone wyniki, zgodność modelu i kodu z zamrożonym wyborem. Podsumowanie SHA `3b5373a1c15d2ee7daa58859a492698a5173ba164c6b106414c0179ed6956b3a`.
- Obejrzano właściwy wykres i sprawdzono opis miar. Pełny zestaw: 1003 testy zaliczone w 171,86 s. Ruff i formatowanie sprawdzone.

Otwarte / dalej:
- Zakłócenia w sześciu lokalizacjach nadal się liczą. Pozostałe scenariusze, diagnostyki oraz aktualizacja końcowego sprawozdania i Unity są osobnymi zadaniami.


## 2026-11-18 - końcowe scenariusze zakłóceń i przerw 301

**Kto:** Kacper Lipiec
**Commity:** `(feat) przelicz końcowe zakłócenia i przerwy 301`.

Zrobione:
- Uruchomiono sześć historycznie wybranych lokalizacji na pięciu zwykłych dobach TEST, z dawkami 2/5/10 min, oknem 16:30-17:00 i progiem dodatkowego opóźnienia 60 s. Plan obejmuje 150 par doba/seed i 2700 interwencji względem wspólnych kontroli.
- Uruchomiono zapas 0/2/5/8 min w obiegach 301, z przesunięciem planu i następnych kursów, na tych samych pięciu dobach i 30 seedach. Osobno liczymy spóźnienie względem własnego planu, rzeczywistą zmianę godziny przyjazdu i zajętość pojazdów.
- Dodano publikację raportów, tabel i wykresów po sprawdzeniu kompletności. Ukończone partycje są niezmienne, a wznowienie wymaga identycznych źródeł, kodu, modelu i protokołu.

Decyzje:
- Wszystkie scenariusze korzystają z pełnego DES wybranego na SELECT. Wyniki TEST nie służą ponownemu dopasowaniu parametrów.
- Zachowano wcześniejszy wybór odcinków. Obecna ekspozycja wynika z rozkładu każdej doby. Seedy 60101-60130 są przekształcane na seedy dobowe tak samo jak w końcowej ocenie modeli.
- Agregacja nadaje dobom równe wagi; wykres zakłóceń pokazuje też zmienność między pięcioma dobami. Dwie doby robocze i trzy weekendowe ograniczają zakres wniosków.

Sprawdzone:
- Testy zachowania kontroli przy dawce zerowej, przekazania skutku wyłącznie w obiegu, zgodności silników oraz rozdzielenia zmiany rozkładu od rzeczywistego przyjazdu. Publikacja odrzuca brakujące seedy lub warianty.
- Pierwsze produkcyjne partycje obu eksperymentów zapisują się poprawnie. Kontrole sprawdzają fizyczną chronologię i niezmienione trajektorie niepowiązanych obiegów. Ruff i formatowanie sprawdzone.

Otwarte / dalej:
- Oba przebiegi są w toku. Po ukończeniu zweryfikować raporty i obejrzeć właściwe wykresy; nie przedstawiać uruchomienia jako gotowych wyników.
- Autobus rezerwowy, linia do Areny, diagnostyki i aktualizacja dokumentu końcowego oraz scen Unity.


## 2026-11-17 - komplet wyników TEST i raport porównania modeli

**Kto:** Kacper Lipiec
**Commity:** `(docs) opublikuj końcowe porównanie modeli na TEST`.

Zrobione:
- Ukończono osiem dób TEST, sześć wariantów i 30 replikacji. Zwykłe doby obejmują 524 511 przyjazdów GPS, a nietypowe 345 485.
- Opublikowano [raport z wykresem i tabelami](results/FINAL_TEST_MODELI.md), miary według rodzaju dnia, RMSE linii oraz zliczenie najniższych wyników.
- Dopisano interpretację różnic między dniami roboczymi i weekendami oraz wynik ablacji obiegów. Poprawiono formatowanie liczb, które nieprawidłowo zastępowało interpunkcję w zdaniach.

Decyzje:
- Pełny DES pozostaje modelem wybranym na SELECT. Wyniki TEST zachowano jako ocenę tego wyboru wraz z wcześniej określonymi modelami odniesienia i ablacjami.
- W zwykłym TEST pełny DES ma niższy RMSE od rozkładu o 2,21%, ale wyższy MAE. W weekendy rozkład osiąga niższe wartości obu miar. Wariant z rozciętymi obiegami ma najniższy RMSE, co wskazuje ograniczenie ocenianej konfiguracji przekazywania opóźnień.

Sprawdzone:
- Weryfikacja SHA wszystkich ośmiu partycji, podsumowania, raportu i wykresu. Każdy wariant i seed ma identyczną próbę GPS w danej dobie; komplet 180 kombinacji wariantu i replikacji.
- Obejrzano właściwy wykres TEST. Po poprawieniu publikacji sprawdzono interpunkcję i aktualne SHA. Wyniki symulacji i decyzja wyboru mają zachowane sumy kontrolne.

Otwarte / dalej:
- Końcowe scenariusze zakłóceń, przerw 301, autobusu rezerwowego i linii do Areny, pozostałe diagnostyki, aktualizacja sprawozdania i scen Unity.


## 2026-11-17 - uruchomienie końcowej oceny TEST

**Kto:** Kacper Lipiec
**Commity:** `(feat) uruchom ocenę zamrożonego modelu na TEST`.

Zrobione:
- Uruchomiono ocenę sześciu wariantów na pięciu zwykłych i trzech nietypowych dobach TEST, po 30 replikacji. Źródłem jest kopia pełnego rejestru zamrożona po SELECT.
- Dodano kontrolę identyczności decyzji, modeli odniesienia, źródeł i kodu względem SELECT oraz rozłączności dat przed odczytem wyników TEST. Wyniki dzienne mają niezmienne partycje i kontrolowane wznowienie.
- Przygotowano publikację raportu, tabel kohort, RMSE linii, zliczenia najniższych RMSE i wykresu po ukończeniu całej oceny. Uruchomiono dalszy etap publikacji oczekujący na komplet wyników.

Decyzje:
- Zachowano wybór pełnego DES i kryterium średniego dobowego RMSE średniej prognozy. Ocena obejmuje też wcześniej ustalone modele odniesienia i ablacje. Miary przedstawiamy dla zwykłych dni roboczych, weekendów i dób nietypowych.
- Zliczenie najlepszych wyników linii waży zdarzenia zwykłych dób jednakowo i uwzględnia remisy. Opis raportu wyjaśnia tę agregację.

Sprawdzone:
- Pełny zestaw: 999 testów zaliczonych w 171,36 s. Nowe przypadki sprawdzają zmianę decyzji, seedów i nakładanie się dat TEST. Ruff oraz formatowanie poprawne.
- Pierwsza doba TEST, 7 listopada, ukończyła wszystkie sześć wariantów na 81 363 przyjazdach. Kolejna doba się liczy. Publikację i render wykresu sprawdzono w osobnym katalogu kontrolnym z danymi CALIB.

Otwarte / dalej:
- Ukończenie pozostałych dób i sprawdzenie właściwego raportu TEST. Dalsze eksperymenty oraz aktualizacja raportu końcowego i Unity pozostają do wykonania.


## 2026-11-17 - ukończenie SELECT i zamrożenie wyboru DES

**Kto:** Kacper Lipiec
**Commity:** `(docs) zamroź wybór DES po ukończeniu SELECT`.

Zrobione:
- Ukończono dziewięć dób SELECT, sześć wariantów i 30 replikacji na wspólnych 1 249 259 przyjazdach. [Ranking i definicja miary](data/FINAL_ZAMROZENIE.md#ukończony-wybór-na-select).
- Pełny DES wygrał z wariantem bez wspólnych zakłóceń według średniej dobowej RMSE średniej prognozy (293,63 vs 295,80 s). W całym porównaniu najniższy RMSE uzyskał AR (273,94 s).
- Zamrożono model DES przed TEST, kopiując wszystkie warstwy i modele lokalne, ranking i manifesty dobowych wyników. SHA decyzji i modeli: `f5baa77e7f160d2d9a6b39a1ca4699e8f62867cf410b8093eaba7110df0a7189`.

Decyzje:
- Zastosowano kryterium określone przed SELECT. Wybór porównuje dwa warianty DES. Pełny ranking obejmuje również pozostałe modele odniesienia.

Sprawdzone:
- Każda z dziewięciu partycji i podsumowanie przeszły kontrolę SHA. Potwierdzono jednakowe liczby zdarzeń między wariantami i replikacjami oraz 155 modeli w rejestrze.

Otwarte / dalej:
- Końcowa ocena TEST i eksperymenty z zamrożonym wyborem.


## 2026-11-17 - poprawny punkt startowy dla dopasowań 290 i 608

**Kto:** Kacper Lipiec
**Commity:** `(fix) ponów dwie linie z poprawnym punktem startowym`.

Zrobione:
- Ustalono, że błędy 290 i 608 wystąpiły przed pierwszą próbą optymalizacji. Startowy model grupowy dawał nieokreśloną cechę korelacji między końcem poprzedniego i początkiem następnego kursu.
- Sprawdzono na CALIB jeden punkt początkowy z dodatnią średnią i większą zmiennością szumu startu. Następnie uruchomiono dwa restarty po 64 próby dla każdej linii, w osobnym katalogu `local-retry-v1`.
- Dodano publikację nowego rejestru po ukończeniu obu restartów obu linii. Skrypt SELECT pobiera ścieżkę ukończonego rejestru z aktualnego pliku postępu.

Decyzje:
- Początkowe `loop.delta_mean_s` i `loop.delta_sd_s` wynoszą po 60 s. Wybór powstał na CALIB, w dotychczasowych granicach. Pozostałe wartości początkowe pochodzą z grupy, a wszystkie osiem parametrów lokalnych podlega dalszej optymalizacji.
- Funkcja celu nadal obejmuje korelację. Niepoprawne próby są zapisywane i wliczane do budżetu. Wybór modelu wymaga dwóch pełnych restartów na tej samej funkcji celu.

Sprawdzone:
- W diagnozie nieokreślona była tylko cecha `chain/290/correlation` lub `chain/608/correlation`. Nowe wartości początkowe dały skończony cel odpowiednio 2,6556 i 3,8296. Obie rzeczywiste optymalizacje ukończyły po dwa restarty 64. Nowy rejestr przeszedł kontrolę SHA i zamrożenia LOO; 290 i 608 mają modele lokalne z df>=5. [Końcowe potwierdzenie](benchmarks/final-v1/local-fit-completion.json).
- Pełny zestaw: 998 testów zaliczonych w 186,68 s. Testy punktu początkowego potwierdzają tożsamość warstw wspólnych i grupowych, zachowanie pozostałych parametrów oraz odrzucenie publikacji przy nieudanym restarcie. Ruff i formatowanie poprawne. [Decyzja i SHA](benchmarks/final-v1/local-retry-decision.json).

Otwarte / dalej:
- Oba ponowienia zakończono o 22:27. Kontrola potwierdziła 155 modeli i zgodne zamrożenie LOO. Uruchomiono SELECT na gotowym rejestrze, następnie pozostaje wybór konfiguracji i końcowy TEST. Trzy lokalne zmiany Unity pozostają poza zakresem.


## 2026-11-16 - porównanie pełnej sieci i przygotowanie scenariuszy

**Kto:** Kacper Lipiec
**Commity:** `(feat) przygotuj porównanie SELECT i audyt scenariuszy`.

Zrobione:
- Dodano wznawialne porównanie dla dziewięciu zwykłych dób SELECT, po jednej replikacji w pamięci. Zachowano osobno metryki średniej prognozy, pojedynczych przebiegów i pokrycie linii.
- Sprawdzono 17 rozkładów pod kątem sześciu odcinków zakłóceń, dodatkowych przerw 301 i oferty rezerwy z Os. Podwawelskiego. Utrwalono dzienny audyt wejść niezależnie od fitów.
- Wyznaczono profile planowe dawców 139/124 na CALIB. We wszystkich 15 zestawieniach doby i odstępu dla linii do Areny koszt wzmocnienia 139/124 zmieścił się w tolerancji 5% przy planowym obrocie minimum 6 min.

Decyzje:
- Miara główna wyboru konfiguracji to średnia z dobowych RMSE średniej prognozy. Remis rozstrzyga średni dobowy MAE, a w razie dalszego remisu pełny DES. Porównujemy pełny DES i DES bez wspólnych zakłóceń. Rozcięcie obiegów służy diagnozie mechanizmu; rozkład, AR i model empiryczny są odniesieniami.
- Kontrola rozkładu obejmuje zarówno dni zwykłe, jak i nietypowe TEST; odczytano plan bez oceny opóźnień GPS. Audyt rezerwy sprawdza istnienie oferty i ekspozycji, a faktyczną lukę sprawdzi późniejsza symulacja.

Sprawdzone:
- Zgodność GTFS z kluczami, przystankami i sekundami w obserwacjach wszystkich 9 dób SELECT. Próba CALIB objęła 138 221 przyjazdów na 151 liniach z GPS (154 aktywne linie). Wszystkie 6 wariantów i 30 replikacji na wariant użyły wspólnej próby. Powtórne polecenie pominęło ukończoną partycję.
- Pełny zestaw 996 testów, w tym przypadki kolejności zdarzeń, brakującej prognozy i równej wagi dni. Ruff i formatowanie poprawne. [Wyniki kontroli](benchmarks/final-v1/selection-and-scenario-preparation.json).

Otwarte / dalej:
- Ukończyć kolejkę DES, uruchomić SELECT, zapisać wybraną konfigurację, potem ocenić TEST i efekty scenariuszy. [Polecenia i kryteria](data/FINAL_ZAMROZENIE.md).


## 2026-11-16 - wyniki propagacji GPS i próba porównania modeli

**Kto:** Kacper Lipiec
**Commity:** `(feat) udokumentuj propagację GPS i sprawdź porównanie modeli`.

Zrobione:
- Przygotowano [wykres i wnioski z propagacji GPS](results/FINAL_PROPAGACJA_GPS.md) z odsetkami i liczebnościami, w tym porównaniem po wyłączeniu linii 704.
- Uruchomiono porównanie na linii 179 z 5 października. Wspólna próba obejmuje rozkład, AR, model empiryczny, DES, DES bez wspólnych zakłóceń i DES z rozciętymi obiegami. Zapisano osobno metryki średniej prognozy i każdego przebiegu.

Decyzje:
- Wykres GPS waży każdą obserwowaną parę jednakowo i ogranicza próbę do par z tym samym pojazdem. Wyłączenie 704 dotyczy obu stron pary.
- Próba techniczna symuluje całą sieć dnia i ocenia linię 179 z modelami sprzed fitów lokalnych. Służy weryfikacji porównania przed SELECT i TEST.

Sprawdzone:
- Odczyt wykresu i liczb. Migawka porównania zawiera 6 wyników średniej prognozy oraz 180 wyników replikacji, każdy na tych samych 5311 przyjazdach. Przeszło 13 testów skupionych oraz Ruff i kontrola formatowania.

Otwarte / dalej:
- Podłączenie rejestru lokalnego oraz ocena SELECT i TEST po zakończeniu kolejki DES.


## 2026-11-16 - modele odniesienia i propagacja GPS na CALIB

**Kto:** Kacper Lipiec
**Commity:** `(feat) dopasuj końcowe modele odniesienia na CALIB`.

Zrobione:
- Dopasowano AR i empiryczne pule na 19 dobach CALIB. Utrwalono 163 dopasowania AR na poziomach linii, grup i całej próby, 2 024 414 przyrostów oraz 139 850 początków kursów.
- Zapisano dzienne liczebności par kolejnych kursów GPS i odjazdów opóźnionych o co najmniej 120 s, według przerwy i opóźnienia na końcu poprzedniego kursu. Weryfikacja tego samego pojazdu pozostawia 91 356 par, a wyłączenie 704 po obu stronach pary pozostawia 88 447.
- Dodano metryki błędu średniej prognozy oraz błędów każdego przebiegu, z kontrolą kompletnych kluczy przyjazdów GPS.

Decyzje:
- Próg 30 obserwacji dla lokalnych pul i dopasowań odniesienia zachowano z poprzedniego porównania. Przypisania linii pochodzą z zamrożonych grup.

Sprawdzone:
- Migawka modeli odniesienia ma SHA `fe1baf22247be91d8d8da6205a90b559051ed5480858c8e94010c406cc9f0a8d`. Rozkład, AR i model empiryczny sprawdzono na tych samych 5311 przyjazdach linii 179 w jednej dobie CALIB po 30 replikacji. Testy skupione: 13 zaliczonych.

Otwarte / dalej:
- Podłączyć metryki do końcowego porównania z DES po zakończeniu fitów lokalnych. Ocena SELECT i TEST pozostaje do wykonania.


## 2026-11-16 - zamrożenie prognoz i start pełnej kolejki lokalnej

**Kto:** Kacper Lipiec
**Commity:** kontynuacja `2d4e57a5`; `(feat) uruchom końcową kolejkę dopasowań lokalnych`.

Zrobione:
- Ukończono prognozy sześciu chronionych linii dla 20 przyszłych dób po 30 replikacji: 12 438 720 wierszy symulacji. Zamrożono je z commitem modeli `2d4e57a5773104e9392e09dcb9673d23827950a8`; artefakt ma SHA `62566cc5665098e7e5eab895aac59d6f517cd915ec87054974671820cfa3a36a`. Nie obliczono wyników względem przyszłego GPS. [Potwierdzenie](benchmarks/final-v1/spatial-freeze.json).
- Utworzono osobny trening lokalny, przywracając 8510 końców kursów CALIB chronionych linii. Wszystkie pozostałe pliki są identyczne z wejściami przestrzennymi; po odjęciu przywróconych wierszy otrzymujemy dokładnie poprzedni bank. Trening i prognozy modelu przestrzennego pozostają niezmienione.
- Uruchomiono lokalne 2x64 dla 155 kwalifikujących się linii. Pilot 179 ukończył oba restarty; wygrał seed 40302 według tego samego celu CALIB. Pozostałe 154 linie są w kolejce partii po trzy.
- Pomiar drugiego restartu 179: 1,585 GiB szczytowego RSS. Dla 16 GiB fizycznego RAM, limitu połowy pamięci, zapasu 1,5x i minimum 2,8 GiB na proces uruchomiono dwie partie równolegle. Fity wykonuje dotychczasowy silnik workera, po jednym procesie replikacji na partię.

Decyzje:
- Wybór lokalny wymaga obu pełnych budżetów, identycznej funkcji celu i zgodnych modeli. Pojedynczy udany restart nie zastępuje nieudanego; linia pozostaje `needs_retry`. Siedem linii z małą próbą zachowa grupowy fallback.
- Przywrócony bank jest dostępny wyłącznie dla modeli lokalnych po zamrożeniu niezależnej oceny przestrzennej. Nie zwiększamy treningu o SELECT lub TEST. Ukończenie zaplanowanego budżetu nie oznacza dowodu zbieżności; po serii pozostaje diagnostyka krzywych i granic na CALIB/SELECT przed otwarciem TEST.

Sprawdzone:
- Rzeczywiste `freeze_predictions` sprawdziło zawartość commitu modeli i kompletne prognozy; `require_loo_freeze` przechodzi dla wszystkich sześciu linii. Zweryfikowano zgodność kodu i treningu bieżącej kolejki z warstwami przestrzennymi.
- TDD RED/GREEN: przygotowanie banku i kolejki; testy potwierdzają zachowanie kopii przestrzennej, odrzucenie zmiany innych końców, niepełnego budżetu i różnych celów, brak wyboru przy nieudanym restarcie oraz przerwanie przed odczytem danych przy innym workerze. Pilot 179 potwierdził wybór z prawdziwych raportów dwóch restartów.
- Pełny zestaw po ostatniej kontroli: 993 testy zaliczone w 190,26 s. Ruff i kontrole formatowania poprawne. Początkowy systemowy pomiar `time` nie miał dostępu do sysctl w sandboxie; ukończony fit zachowano, a właściwy pomiar wykonano przez `resource.getrusage` bez zmiany obliczeń.

Otwarte / dalej:
- Trwa pełna kolejka, w tym momencie 1/155 modeli zaakceptowany. Stan w `data/processed/final-v1/local-fits/progress.json`; wynik aktualizuje się po ukończeniu obu restartów całej partii. Po serii: ewentualne kontrolowane retry, diagnostyka, modele odniesienia i wybór na SELECT, potem TEST oraz eksperymenty. Trzy wcześniejsze zmiany Unity pozostają poza zakresem.

## 2026-11-16 - zamrożone grupy i prognozy przed fitami lokalnymi

**Kto:** Kacper Lipiec
**Commity:** kontynuacja `1feb0fba`; `(feat) zamroź warstwy i przygotuj prognozy przestrzenne`.

Zrobione:
- Ukończono grupy 2x96, wybrano seed 40202 według celu CALIB. Kontrola interakcji dała poprawę 1,06% przy progu 2%; bazowy model zachowuje gamma=0 i brak dodatkowego blokowania. [Wyniki warstw](benchmarks/final-v1/shared-layers.json).
- Zamrożono warstwy w `configs/final/v1/spatial`, SHA `5400241fb464bcb848b771a21b59165e7935478306227b5acd0dc767ff439737`. Potwierdzono rozłączne role linii, minimum jazdy 1 s, czekanie na odjazd na początku kursu oraz df>=5 dla globalnego fallbacku i grup. Nadal nie wykonano 155 lokalnych fitów.
- Dodano dzienne prognozy chronionych linii, ich wznowienie i strumieniowe składanie do standardowego artefaktu LOO. Przygotowanie uruchomiono dla 20 przyszłych dób po 30 replikacji. Seedy 60101-60130 są rozłączne z oceną celu treningowego, a data wyznacza osobny strumień dnia.
- Dodano wiązanie gotowych prognoz z rzeczywistym commitem modeli przez istniejącą bramkę `freeze_predictions`. Sam kod nie omija wymogu `loo_freeze.yaml` przed lokalnymi fitami chronionych linii.

Decyzje:
- Prognozy powstają bez przyszłych opóźnień GPS; bank zawiera wyłącznie CALIB i linie dopuszczone do modelu przestrzennego. Wygenerowanie trajektorii dla TEST nie oznacza oceny testowej. Wyniki GPS pozostają nieotwarte do wyboru konfiguracji.
- Przetwarzanie po dniu ogranicza pamięć i pozwala wznowić przerwany etap bez ponownego losowania gotowych dni. Błędy, niepełne części i zmiany pochodzenia przerywają wykonanie; nie wybieramy tylko korzystnych replikacji.

Sprawdzone:
- Rzeczywiste zamrożenie porównało modele z SQLite, budżetami 2x96, kontraktem i kodem workera. Odczyt rejestru i kontrola ograniczeń modeli poprawne.
- TDD RED/GREEN: brak narzędzia prognoz, następnie test prawdziwego silnika dla dwóch przyszłych dni; strażnik zabrania odczytu `raw/events`, sprawdza dobę, linię i seedy, wznowienie bez ponownego liczenia, odrzucenie innych seedów i zmienionej części. Pełny zestaw: 990 testów zaliczonych w 163,62 s; testy prognoz i rejestru: 8 zaliczonych.

Otwarte / dalej:
- Dokończenie składania prognoz i powiązanie ich z tym commitem modeli, następnie pomiar zasobów i lokalne 2x64 dla 155 linii. Modele odniesienia, wybór SELECT, wynik TEST i eksperymenty pozostają otwarte. Trzy wcześniejsze zmiany Unity poza zakresem.

## 2026-11-16 - ukończone rozszerzenie i naprawa uruchamiania przez dowiązanie

**Kto:** Kacper Lipiec
**Commity:** kontynuacja `28a95ed5`; `(fix) rozwiązuj dowiązania przed uruchomieniem workera`.

Zrobione:
- Oba restarty ukończyły po 256 prób; wybrano 40102 według celu treningowego. W ostatnich 16 próbach nie było poprawy, a dodatkowe seedy CALIB zachowały ranking bez strat cech i pogorszenia względem początku. Rozrzut parametrów wspólnych pozostaje ograniczeniem, nie dowodem identyfikowalności. [Artefakty i stan](data/FINAL_ZAMROZENIE.md).
- Naprawiono błąd ścieżki przy uruchamianiu kodu przez dowiązanie `refinement-256/worker`. Wszystkie trzy launchery rozwiązują ścieżkę przed ustawieniem `cwd` oraz `PYTHONPATH`. Nie zmieniono zamrożonego kodu symulacji, danych ani ukończonych fitów.
- Wznowiono etap `layers`. Kontrola interakcji poprawnie utworzyła migawkę przygotowania po sprawdzeniu zgodności kodu, wartości celu i silników bazowych. Fity oraz diagnostyka 256 nie były powtarzane.

Decyzje:
- Usunięto rozbieżność ścieżek u źródła zamiast osłabiać bramki SHA lub edytować zamrożony worker. Zachowano ślad poprzedniego błędu w dopisywanym logu.

Sprawdzone:
- TDD: dwa przypadki uruchomienia warstw przez dowiązanie i launcher zamrożenia odtworzyły błąd przed poprawką; po niej 16 testów skupionych zaliczonych. Import kanonicznej ścieżki oraz rzeczywiste utworzenie migawki interakcji potwierdziły usunięcie przyczyny i zgodność z modelem 256 oraz treningiem. Pełny zestaw: 989 testów zaliczonych w 201,25 s. Ruff i formatowanie 190 plików poprawne.

Otwarte / dalej:
- Trwają interakcje, potem grupy. Nadal do wykonania zamrożenie modeli i prognoz przestrzennych, lokalne dopasowania, modele odniesienia, SELECT, TEST i eksperymenty. Trzy wcześniejsze zmiany Unity poza zakresem.

## 2026-11-16 - diagnostyka wspólnego fitu i ograniczona kontynuacja

**Kto:** Kacper Lipiec
**Commity:** kontynuacja `d6848fa2`; `(feat) kontynuuj fit wspólny po kontroli stabilności`.

Zrobione:
- Ukończono oba restarty po 128 prób. Wybrano seed 40102 według minimum celu treningowego. Dodatkowa ocena na seedach treningowych 404/505/606 zachowała ranking i nie wykazała utraty cech ani pogorszenia względem startu. [Wyniki i diagnostyka](data/FINAL_ZAMROZENIE.md#diagnostyka-wspólnego-fitu-i-rozszerzenie-budżetu).
- Diagnostyka wskazała poprawę 2,81% w ostatnich 16 próbach drugiego restartu, przy progu 2%, oraz rozrzut parametrów wspólnych. Przyjęto jedno rozszerzenie obu restartów do 256 prób. Działa pierwszy restart w osobnej kopii; oryginalne katalogi 128 są zachowane.
- Zatrzymano kolejkę zależną od pierwszego modelu przed grupami. Jej wykonane studia interakcji zachowano jako robocze, bez publikacji finalnego raportu. Nowa ścieżka po rozszerzeniu ponowi diagnostykę, a następnie interakcje i grupy, jeśli kontrola pozwoli.
- Dodano narzędzie zamrożenia warstw wspólnych i grup po pełnych budżetach, kontroli pochodzenia i diagnostyki. Nie utworzono jeszcze końcowego rejestru ani prognoz przestrzennych.

Decyzje:
- Kontynuacja dodaje maksymalnie 128 prób do każdego restartu, z tym samym celem, granicami, kodem, danymi i seedami. Wyniki SELECT/TEST nie uczestniczyły w decyzji. Następny sygnał późnej poprawy lub problem dodatkowej oceny zatrzyma automatyczną kolejkę; nie ma bezterminowego zwiększania budżetu.
- Rozrzut parametrów między restartami nie jest przedziałem ufności ani samodzielnym testem błędu predykcji. Parametrów nie opisujemy jako jednoznacznie zidentyfikowanych. Koszt dodatkowej kontroli to ponowienie zależnych obliczeń dla rozszerzonego modelu.

Sprawdzone:
- TDD RED/GREEN: brak runnera rozszerzenia i narzędzia zamrożenia; odrzucenie niepełnych grup i zmienionego wybranego modelu; odrzucenie nierozstrzygniętej diagnostyki przed zamrożeniem. Test kopii potwierdza, że dalszy zapis SQLite nie zmienia pierwotnego badania, a wznowienie nie przywraca starego stanu.
- W rzeczywistym działającym rozszerzeniu porównano pierwsze 128 wierszy obu historii: identyczne z oryginałami. Migawki decyzji i pierwotnego wyboru poprawne. Pełny zestaw: 986 testów zaliczonych w 157,12 s; dodatkowo 13 testów skupionych po ostatniej bramce diagnostycznej. Ruff i formatowanie 190 plików poprawne.

Otwarte / dalej:
- Dokończenie rozszerzenia i ponownych kontroli, grupy, zamrożenie modeli i prognoz przestrzennych, następnie 155 lokalnych fitów z dwoma restartami oraz modele odniesienia. SELECT, TEST i eksperymenty końcowe pozostają niewykonane. Trzy lokalne zmiany Unity nadal poza zakresem.

## 2026-11-16 - kwalifikacja linii do końcowych fitów lokalnych

**Kto:** Kacper Lipiec
**Commity:** kontynuacja `a445a04c`; `(feat) zamroź kwalifikację linii do końcowych fitów`.

Zrobione:
- Zliczono skończone kanoniczne obserwacje przyjazdu w CALIB i dni ich występowania. Do fitu kwalifikuje się 155 linii; 7 ma za małą próbę i zachowa model grupowy. [Pokrycie każdej linii](benchmarks/final-v1/route-coverage.csv), [protokół](data/FINAL_ZAMROZENIE.md#kwalifikacja-do-fitów-lokalnych).
- Utrwalono osobną migawkę planu z SHA `7e787f9a81d086a58d90171cca7d45ef8cca16fed7e0ab1c60d6b7dd87faa185`. Dwa restarty po 64 próby obejmą każdą kwalifikującą się linię, również sześć linii korytarza po zamrożeniu warstw wspólnych. Nie uruchomiono jeszcze fitów lokalnych.

Decyzje:
- Próg wynosi 200 poprawnych przyjazdów w co najmniej trzech dobach CALIB. Wymóg kilku dni ogranicza fit oparty na pojedynczej dobie, ale nie dowodzi identyfikowalności. Kwalifikacja nie korzysta z SELECT ani TEST. Fity lokalne wymagają wcześniejszego zamrożenia prognoz przestrzennych.

Sprawdzone:
- Test RED/GREEN obejmuje liczenie różnych dni, odrzucenie braków i nieskończonych opóźnień, linie bez obserwacji i przerwanie przy dniu spoza CALIB. Rzeczywiste przygotowanie i wznowienie planu dały identyczne SHA i liczebności. Pełny zestaw: 984 testy zaliczone w 208,40 s. Ruff i kontrola formatowania poprawne.

Otwarte / dalej:
- Trwa drugi restart wspólnego fitu. Kolejka `layers-queue.json` oczekuje na oba kompletne restarty, po czym uruchomi kontrolę interakcji i grupy. Dalsze etapy to zamrożenie warstw i prognoz przestrzennych, pomiar zasobów oraz 19 840 zaplanowanych prób lokalnych. Zmiany Unity pozostają poza zakresem.

## 2026-11-16 - wykonanie kolejnych warstw końcowej kalibracji

**Kto:** Kacper Lipiec
**Commity:** kontynuacja `1563e9c1`; `(feat) uruchamiaj końcową kontrolę interakcji i fit grup`.

Zrobione:
- Dodano fazę `layers` końcowego runnera. Weryfikuje pełne budżety obu restartów, wybiera minimum celu treningowego, uruchamia kontrolę interakcji i dopasowanie grup w zamrożonym workerze. Utrwala konfigurację oraz tożsamość modelu, treningu i kodu.
- Wznowienie sprawdza gotowe raporty i ich konfiguracje. Zmiana ustawień albo raport z innej konfiguracji przerywają wykonanie. Wymagany wspólny refit interakcji zatrzymuje etap grup.

Decyzje:
- Zachowano warunek wynikający z kontroli interakcji; sama gotowość runnera nie oznacza ukończenia kalibracji. Faza nie ocenia SELECT ani TEST i nie publikuje końcowego rejestru.

Sprawdzone:
- TDD: brak fazy odtworzony przez test, następnie poprawne przekazanie wybranego fitu i zewnętrznej konfiguracji do workera. Osobna regresja odtworzyła akceptację obcego raportu i sprawdziła jego odrzucenie. Testy obejmują zatrzymanie przed fitami grup oraz wznowienie bez powtarzania ukończonych jobów. Testy skupione: 12 zaliczonych; pełny zestaw: 983 zaliczone w 194,35 s. Ruff i kontrola formatowania poprawne.

Otwarte / dalej:
- Dokończenie wspólnego fitu, wykonanie kontroli interakcji i fitu grup, zamrożenie warstw i prognoz przestrzennych przed lokalnymi dopasowaniami. Trzy wcześniejsze zmiany Unity pozostają poza zakresem.

## 2026-11-16 - zamrożenie źródeł i uruchomienie końcowego fitu wspólnego

**Kto:** Kacper Lipiec
**Commity:** kontynuacja `afce009c`; `(feat) zamroź źródła i uruchom końcową kalibrację`.

Zrobione:
- Zamrożono kopię 11 912 plików (3 923 987 727 bajtów) oraz ponownie przetworzono 43 doby. Utrwalono podział: 19 CALIB, 9 SELECT, 5 TEST, a dni nietypowe osobno. [Audyt, liczebności, SHA i odtworzenie](data/FINAL_ZAMROZENIE.md).
- Przygotowano treningowe wejścia 162 linii bez dni SELECT/TEST; z banku warunków brzegowych usunięto 8510 rekordów chronionych linii. Uruchomiono pierwszy z dwóch kolejnych restartów wspólnego fitu po 128 prób.
- Dodano `build-events --config`, wyłączenie dziedziczenia ról dni przez `split_file: null`, kwalifikację kohort na podstawie jakości, bramki niezmienności wejść i wybór dopiero ukończonych fitów. Parametryzowany runner obsługuje źródła, obserwacje, podział, trening i korytarz.

Decyzje:
- Użytkownik zamknął zbiór bez kolejnych dni. Okno SELECT kończy się 6.11, TEST obejmuje 7-14.11. Mniejszy zakres testu zaakceptowano przed scoringiem; dwa zwykłe dni robocze i trzy weekendowe raportujemy osobno, bez twierdzeń o szerokiej generalizacji. 10-12.11 pozostają oddzielną kohortą nietypową.
- Parametry wspólne dopasowujemy wyłącznie na CALIB, z polityką df>=5. Wyników TEST jeszcze nie obliczano; kolejnych warstw i końcowej serii scenariuszy nie oznaczamy jako ukończonych.

Sprawdzone:
- TDD odtworzyło brak flagi konfiguracji, brak obsługi `split_file: null`, błędy kwalifikacji i brak kontroli budżetu. Testy odrzucają nakładające się okna, powtórzone dni, niepełną noc i luki w dniach specjalnych. Zmiana kolumn błędów modeli nie wpływa na podział.
- Niezależny przegląd wskazał brak powiązania treningu z zamrożonymi plikami oraz problem ścieżki zewnętrznego protokołu. Oba naprawiono z regresjami RED/GREEN; działający fit zweryfikowano wobec pierwotnych SHA. Kontrole wykrywają także niezgodne pliki wcześniej utworzonego treningu.
- Pełny pytest po poprawkach: 981 testów zaliczonych w 195,38 s; testy skupione: 41 zaliczonych. Ruff oraz kontrola formatowania i linków poprawne. Wznowienie obserwacji zachowało identyczne SHA rejestru i manifestu.

Otwarte / dalej:
- Dokończenie dwóch restartów wspólnych, kontrola interakcji, fit grup, zamrożone LOO, fity lokalne i modelów odniesienia, SELECT i końcowy TEST oraz scenariusze. Lokalne materiały i fonty Unity pozostają poza zmianą.

## 2026-11-16 - plan końcowego zamrożenia danych i przeliczeń

**Kto:** Kacper Lipiec
**Commity:** `(docs) przygotuj plan końcowego zamrożenia danych`.

Zrobione:
- Przygotowano [plan wykonawczy #92](superpowers/plans/2026-11-16-final-data-freeze.md): zamrożenie źródeł i podziału, parametryzacja narzędzi, ponowna kalibracja, ocena modeli, scenariusze, publikacja i Unity. Dodano odnośniki do planu realizacji i planu badawczego oraz checklistę w M7.
- Zweryfikowano lokalne rejestry dni, protokoły, budżety, źródła modeli i treść #92. Najnowszy obejrzany rejestr przetwarzania kończy się na niepełnym 7 listopada, przy osobnych parametrach 301 i literalnych źródłach historycznych w części narzędzi.

Decyzje:
- Data graniczna i konkretne dni wymagają synchronizacji oraz audytu przed scoringiem. Końcowy TEST nie służy wyborowi wariantu ani ponownemu fitowi. Przygotowanie planu nie zamraża danych i nie uruchamia obliczeń.
- Plan obejmuje fit wszystkich kwalifikujących się linii, nie kopiowanie części parametrów. Powtarzamy eksperymenty zostające w finalnym dokumencie; studium planowych podróży do Areny może zachować własne historyczne źródła.

Sprawdzone:
- Kontrola ścieżek i odnośników w nowym planie, identyfikacja istniejących oraz dopiero proponowanych narzędzi, zgodność opisu z obserwowanymi rejestrami i protokołami. Kontrola `git diff --check`.

Otwarte / dalej:
- Zatwierdzenie daty T, faktycznych kohort, polityki ogona i zakresu analiz dodatkowych. Potem przygotowanie danych i ścieżki wykonawczej. Lokalne materiały i fonty Unity pozostają poza zmianą.

## 2026-11-12 - całe MSIP Krakowa z pełną flotą i pomiarem płynności

**Kto:** Kacper Lipiec
**Commity:** `ec6c3508` - `(feat) dodaj widok MSIP Krakowa i materiały spotkania`, branch `feature/widok-msip-miasta`.

Zrobione:
- Zbudowano i sprawdzono SHA/rozmiary 7322 paczek pięciu części MSIP (4,74 GiB), pięć korzeni i 6573 węzły końcowe. Osobna scena `Assets/LocalMsipProbe/MsipCity.unity` doczytuje całe zestawy dzieci, zachowując przodków i obsługę płaskiego korytarza. [Plan](superpowers/plans/2026-11-12-msip-city.md), [instrukcja](unity/UNITY_MSIP_CITY.md).
- Pełny DES w oknie 07:30-08:00 z 06.11.2026: 43418 oryginalnych wierszy, 539 trajektorii i 141 linii. Wspólne UI, NMT CPU i profile mostów dla floty, sieci oraz podświetlenia. Jedno źródło czasu i jedna flota.
- Poprawiono pierwszeństwo lokalnego detalu przy nakładających się obwiedniach. Importer ustawia tekstury przed pierwszym importem, przetwarza krótkie serie i zwalnia obiekty robocze. Po weryfikacji usunięto odtwarzalne pliki eksportu i staging Unity; cache źródła oraz gotowe paczki zachowano.
- Dopisano nowy widok do materiału drugiego spotkania, konspektu prezentującego i listy punktów. W materiale spotkania zamieszczono zrzut sceny przy Muzeum Narodowym; wyniki pomiarów i ograniczenia pozostają w dokumentacji technicznej.

Decyzje:
- Front eksportu do 600 m w rzucie poziomym zamiast około 39 tysięcy zasobów próby 220 m. Scena miasta ma 192 MiB geometrii, bo 96 MiB blokowało rozpoznawalny detal Muzeum razem z przodkami; tekstury 256 MiB, zasoby 256, dwa odczyty. Korytarz zachowuje swoje 96 MiB.
- Duże zestawy rodzeństwa mogą pozostać na dalszym LOD. Pokrycie MSIP nie obejmuje wszystkich podmiejskich tras; liczba trajektorii w oknie nie oznacza jednoczesnej liczby autobusów w kadrze. Paczki i scena są lokalne, dla macOS Editor.

Sprawdzone:
- Unity EditMode 255/255, Python 4/4 i Ruff poprawne. Regresje lokalnego pierwszeństwa i mostów przeszły RED/GREEN. Statyczny przegląd runtime, buildera i adaptera bez potwierdzonych usterek. Wszystkie 22 warunki UI w Play Mode poprawne; brak/zły SHA paczki zachowuje rodzica, demontaż zwalnia wszystkie AssetBundle. [Raport](benchmarks/msip_city_2026-11-12.json).
- Aktywny widok na M1 Pro/16 GiB, raportowane 2358×1701, tempo ×10, modele ×2: całe miasto mediana/p95 12,44/15,84 ms, Muzeum 5,07/6,35 ms, Nowa Huta 4,81/7,88 ms, zoom 45 s 5,79/13,43 ms. Maksimum zaakceptowanych faz 33,40 ms; bez błędów loadera i przekroczeń rezerwacji. Próby bez fokusu odrzucono.

Otwarte / dalej:
- Start 6,06 s z klatką 2320,55 ms nadal wymaga optymalizacji synchronicznego przygotowania NMT/sieci/replayu. Zaobserwowano ostrzeżenie bufora graficznego edytora; brak przypisania do klatki. Wyniki po rozgrzaniu cache nie gwarantują minimalnego FPS. Profilowanie Playera, całkowitej pamięci i innych komputerów pozostaje osobnym etapem.

## 2026-11-12 - funkcje głównej sceny miasta w pokazie MSIP

**Kto:** Kacper Lipiec
**Commity:** brak - zmiany lokalne.

Zrobione:
- Scena MSIP korzysta z istniejącego `ReplayApp` i całego standardowego interfejsu: wybór autobusu i panel informacji, podświetlenie linii, skala modeli ×1/×2/×4, szybkość ×1/×10/×60, pauza/restart/suwak, DES, kadry, etykiety i wyszukiwanie przystanków. Adapter przygotowuje NMT i maskuje niedoczytany obszar; nie tworzy drugiej floty ani zegara.
- Dodano bezpieczny punkt podłączenia przygotowanego podłoża do `ReplayApp`, standardowe metadane pochodzenia replayu oraz sieć ograniczoną do oryginalnej geometrii 179. Aktualizacja lokalnej sceny: `tools/unity/update_msip_corridor_controls.csx`. [Instrukcja](unity/UNITY_MSIP_CORRIDOR.md).

Decyzje:
- Wykorzystano wspólne komponenty miasta zamiast kopiowania ich zachowania do osobnego interfejsu. MSIP zastępuje warstwy OSM i brył LoD1; pokaz zachowuje dotychczasowy DES 179 bez nowych danych GPS/scenariuszy ani zmian kalibracji/czasów/pozycji.
- Przejście do kadru/przystanku, gest kamery lub wybór innego autobusu kończy dodatkowe śledzenie. Wcześniejsze pomiary FPS/pamięci pozostają pomiarami poprzedniego wariantu, bez nowej deklaracji wydajności HUD.

Sprawdzone:
- Nowy test integracji początkowo nie przeszedł z powodu braku podłączenia podłoża, następnie przeszedł z rzeczywistymi komponentami UI i flotą. Pełny Unity EditMode 244/244, Python 3/3 i Ruff poprawne.
- Play Mode: wybór i raycast, wszystkie skale/prędkości, pauza/wznowienie/restart, suwak, DES, wyszukiwanie i kadry po śledzeniu, pojedyncze komponenty aplikacji/floty/sterowania. Przegląd wykrył konflikt śledzenia z kadrami; odtworzono go i poprawiono, ponowny przegląd bez dalszych istotnych ustaleń. [Raport](benchmarks/msip_corridor_controls_2026-11-12.json).

Otwarte / dalej:
- Pełne miasto i odbiór płynności z flotą pozostają kolejnym etapem. Obecna paczka zawiera tylko DES korytarza 179; standardowe przełączniki nie zastępują przygotowania danych innych źródeł/scenariuszy.

## 2026-11-12 - streaming MSIP całego korytarza 179 z replayem

**Kto:** Kacper Lipiec
**Commity:** brak - zmiany lokalne.

Zrobione:
- Przygotowano osobną scenę `Assets/LocalMsipProbe/MsipCorridor179.unity`: 51 grup, 746 lokalnych paczek LZ4, natywne LOD MSIP, dwa asynchroniczne odczyty i zwalnianie niewidocznych zasobów. Korytarz obejmuje geometrię 179 z marginesem 180 m rozszerzonym do pełnych grup I3S. [Instrukcja](unity/UNITY_MSIP_CORRIDOR.md), [raport i hashe](benchmarks/msip_corridor_2026-11-12.json).
- Dodano indeks/eksport, builder z weryfikacją pochodzenia cache, manifest kosztów i SHA, politykę dopuszczania całych grup do budżetu oraz własność paczek odporną na późne ukończenie odczytu. Replay DES z 06.11.2026 zachowuje 1051 oryginalnych wierszy i 15 trajektorii linii 179 w oknie 07:30-08:00; podłoże z 36 istniejących siatek wysokości CPU.

Decyzje:
- Rozszerzenie etapami: ukończony korytarz stanowi podstawę do oceny całego miasta. Dwa poziomy, limity 256 MiB tekstur i 96 MiB siatek dotyczą jednej instancji loadera. Dalszy poziom pozostaje do gotowości całego zestawu bliższego; dane i scena pozostają lokalne oraz ignorowane.
- Nie zmieniano czasów/pozycji replayu ani kalibracji. Pomiary w edytorze bez fokusu służą kontroli pamięci i odczytów, bez deklaracji docelowego FPS. Wszystkie modele autobusów mają umowną długość 12 m.

Sprawdzone:
- Unity EditMode 243/243, w tym sześć testów LOD i własności paczek; `uv run pytest tests/viz/test_msip.py -q`: 3/3. Ruff `check src tests` i nowych narzędzi oraz formatowanie poprawne. SHA i rozmiary wszystkich 746 paczek poprawne. Powtórny eksport replayu identyczny bajtowo; droga kamery zgodna co do punktów i długości.
- Trzy kadry i przejazd kamery 10,48 km w 30 s: limity zachowane, zero błędów pomiaru/loadera, maksymalnie dwa odczyty. W przejeździe szczytowe rezerwacje 58,24 MiB tekstur i 94,69 MiB siatek; liczniki końcowe 645 wczytań i 616 zwolnień od startu sceny. Wszystkie próby `focus_valid=false`.
- Brak pliku i uszkodzenie SHA bliższego LOD wykryte, dalszy poziom nadal widoczny; po zamknięciu widoku zero załadowanych AssetBundle. Przegląd i ponowny przegląd kodu zakończone po poprawkach budżetu, własności odczytów i cache.

Otwarte / dalej:
- Odbiór płynności z aktywnym Game View lub buildem i docelową flotą. Pełne miasto wymaga dodatkowego poziomu do szerokiego kadru, eksportu i kontroli pokrycia. Datum pionowe poza próbką, deformacje fotogrametrii i dalsze udostępnianie pozostają ograniczeniami źródła.

## 2026-11-12 - przykładowa scena MSIP medium z autobusami DES

**Kto:** Kacper Lipiec
**Commity:** brak - zmiany lokalne.

Zrobione:
- Utworzono lokalną scenę `Assets/LocalMsipProbe/MsipBusDemo.unity` z pośrednim MSIP, istniejącymi modelami autobusów 12 m i wycinkiem replayu DES z 06.11.2026. Kamera z góry, pauza, przewijanie, prędkości ×1/×5/×10 oraz powrót do kadru i wybranego momentu. [Instrukcja](unity/UNITY_MSIP_BUS_DEMO.md).
- Dodano eksport okna replayu z zachowaniem wierszy źródła, pochodzenia i hashy. Scena ma sześć siatek i 13210 trójkątów otoczenia; pozostałe poziomy MSIP nie są jej częścią. Podłoże autobusów jest próbkowane z siatek MSIP, a orientacja prezentacji ze stycznej ruchu.

Decyzje:
- Wstępny GPS miał w sprawdzonych punktach przesunięcia względem GTFS około 6-19 m. Pokaz docelowy wykorzystuje istniejący replay DES po geometrii projektu, bez modyfikacji czasów i pozycji ani sztucznego zagęszczania ruchu. Nie uruchamiano ponownie modelu ani kalibracji.
- Wszystkie modele są umownym wariantem 12 m. Dane, tekstury i scena pozostają lokalne, zgodnie z zakresem próby MSIP.

Sprawdzone:
- W wybranej chwili 07:35:29: trzy autobusy linii 179, 301 i 307. W oknie czterech minut 51 trajektorii i 588 wierszy. Kontrola hashy i Play Mode bez błędów skryptów.
- Po przewinięciu o 5 s przemieszczenia wyniosły 22,05/11,45/9,68 m; kontrola pauzy, wznowienia i przyrostu czasu. Metadane oraz hashe źródła: [raport](benchmarks/msip_bus_demo_2026-11-12.json).

Otwarte / dalej:
- Streaming i LOD dla większego obszaru, pomiar wydajności docelowej floty oraz ograniczenia fotogrametrycznego podłoża. Scena nie jest benchmarkiem FPS całego miasta.

## 2026-11-12 - porównanie uproszczonych poziomów MSIP na tej samej próbce

**Kto:** Kacper Lipiec
**Commity:** brak - zmiany lokalne.

Zrobione:
- Dodano wybór przodków I3S i współdzielony cache do sondy MSIP, przycinanie wszystkich wersji do tego samego prostokąta z interpolacją UV oraz osobną scenę `Assets/LocalMsipProbe/LodComparison/MsipLodComparison.unity`. Klawisze `1/2/3` zmieniają szczegółowość bez przesuwania kamery, `V` zmienia widok.
- Porównano 202720/13210/2168 trójkątów i 119,06/8,01/2,67 MiB obiektów tekstur dla tego samego obszaru. Wersja pośrednia zachowuje rozpoznawalny wygląd z góry, lecz traci ostrość z ulicy; wersja najlżejsza deformuje i rozmywa budynki w badanym kadrze. [Raport](benchmarks/msip_lod_comparison_2026-11-12.json), [odtworzenie](unity/UNITY_MSIP_MESH_PROBE.md).

Decyzje:
- Użyto gotowych poziomów źródła MSIP, aby zachować rzeczywiste tekstury. Wspólne przycięcie eliminuje pozorną oszczędność wynikającą z porównywania innych obszarów. Dane, tekstury i sceny pozostają lokalne.
- Liczby dotyczą zasobów pojedynczych wariantów. Scena porównawcza przechowuje wszystkie warianty w pamięci; nie jest próbą streamingu ani nowym benchmarkiem FPS.

Sprawdzone:
- Sześć kadrów Unity 2560×1440: trzy warianty z góry i z ulicy przy identycznej kamerze. Zgodność liczników eksportu z siatkami Unity oraz aktywacja dokładnie jednej wersji bez zmiany transformacji kamery.
- Przycinanie: pole 0,75 m² w przypadku kontrolnym, interpolacja afinicznych UV, zachowanie geometrii wewnętrznej, odrzucenie rozłącznej i granice prostokąta dla eksportowanych siatek.

Otwarte / dalej:
- Progi przełączania LOD, buforowanie tekstur i streaming przy ruchu kamery, ocena innych fragmentów miasta oraz pomiar z flotą. Nie wyznaczono wzrostu FPS ani kosztu całego Krakowa.

## 2026-11-12 - lokalna próba teksturowanego modelu MSIP w Unity

**Kto:** Kacper Lipiec
**Commity:** brak - zmiany lokalne.

Zrobione:
- Pobrano lokalną próbkę modelu MSIP Kraków 2023 przy Muzeum Narodowym: 58 końcowych kafelków, 255442 trójkąty. Utworzono osobną scenę `Assets/LocalMsipProbe/MsipMeshProbe.unity`, widoki z góry/z ulicy/sprzed elewacji, sterowanie kamerą i nakładkę fragmentu trasy 179.
- Dodano odtwarzalną sondę I3S oraz skrypty tworzenia sceny, pomiaru i kontroli NMT w `tools/unity/`. Opis wyników i ograniczeń: [UNITY_MSIP_MESH_PROBE.md](unity/UNITY_MSIP_MESH_PROBE.md). Dane, assety oraz scena pozostają ignorowane i lokalne.

Decyzje:
- Próba techniczna pozostaje poza głównymi scenami i replayem. Wspólny mesh zawiera też grunt, drzewa i pojazdy ze zdjęć; docelowe użycie wymaga LOD/streamingu i rozwiązania nakładania z obecnym terenem.
- Nie korygowano ręcznie pozycji ani wysokości. Metadane MSIP nie podają nazwanego datum pionowego, dlatego lokalna zgodność z NMT nie oznacza zgodności całego miasta. Warunki `licenseInfo` nie pozwalają traktować publicznego endpointu jako nieograniczonej zgody na redystrybucję; nie publikowano modelu.

Sprawdzone:
- Play Mode Unity 6000.6.6f1, rosnący licznik klatek, poprawne tekstury po odwróceniu V, widoki 3D i nakładka GTFS; bez błędów/ostrzeżeń konsoli. Sonda sprawdza rozmiary buforów, schemat, liczbę wierzchołków, skończoność współrzędnych i sygnaturę JPEG oraz zapisuje SHA-256 odpowiedzi.
- Czternaście próbek wzdłuż jezdni względem `city_krakow`: MSIP minus NMT od -0,149 do -0,070 m, środkowa wartość -0,108 m; SHA manifestu i odtworzenie w instrukcji.
- Zebrano dwa powtórzenia próbek czasu klatki. Utrata fokusu oznacza `valid=false`; nie potwierdzono docelowego FPS. `ruff check src tests` i sondy oraz `ruff format --check src` poprawne; bez zmian produkcyjnego Pythona.

Otwarte / dalej:
- Ponowienie pomiaru bez utraty fokusu, pomiar z flotą/replayem, budżet tekstur, LOD/streaming, pokrycie i datum poza próbką oraz warunki dalszego udostępniania. To zakończona lokalna próba importu i wyglądu, nie integracja fotogrametrii całego Krakowa.

## 2026-11-12 - przykłady linii po podsumowaniu całej sieci

**Kto:** Kacper Lipiec
**Commity:** kontynuacja `c0017f46`; `(docs) uporządkuj porównanie modeli w materiale spotkania`.

Zrobione:
- Przeniesiono tabelę sześciu linii za podsumowanie wyników całej sieci i liczby zwycięstw modeli. Wprowadzenie opisuje całe porównanie, a tabela jest przykładem wyników poszczególnych linii.
- Wiersze tabeli i komentarz oparto na tej samej pięciodniowej ocenie co podsumowanie, korzystając z `docs/benchmarks/scheduled-refit-models-routes.csv`. Osobno wskazano daty oceny przenoszenia modelu na inne linie.

Decyzje:
- Przykłady i zliczenie zwycięstw odnoszą się do wspólnej próby z 28-30 października i 3-4 listopada 2026 r. Kryterium to RMSE przyjazdu względem GPS.

Sprawdzone:
- Sześć wierszy wygenerowano z kolumny `rmse_s` dla pięciu modeli; minima oznaczono na podstawie niezaokrąglonych wartości. W przykładach AR wygrywa na trzech liniach i DES bez wspólnych zakłóceń na trzech. Sprawdzono kolejność sekcji oraz `git diff --check`.

Otwarte / dalej:
- Ponowienie wyników po końcowym zamrożeniu danych.

## 2026-11-12 - liczba linii z najlepszym wynikiem modeli

**Kto:** Kacper Lipiec
**Commity:** kontynuacja `1928935e`; `(docs) dodaj liczbę zwycięstw modeli na liniach`.

Zrobione:
- Uzupełniono materiał spotkania o liczbę linii z najniższym RMSE, osobno dla trzech modeli i pełnego zestawu pięciu modeli odniesienia.

Decyzje:
- Zliczenie obejmuje 145 indywidualnie dopasowanych linii obecnych w ocenie z 28-30 października i 3-4 listopada 2026 r. Linie 156, 176 i 210 nie mają wyników w tej próbie. Kryterium dotyczy dokładności przyjazdu, nie odtworzenia wszystkich mechanizmów ruchu.

Sprawdzone:
- Zliczono minima `rmse_s` według linii w `docs/benchmarks/scheduled-refit-models-routes.csv`, ograniczając próbę do `accepted_routes` z JSON tej samej oceny. Dla trzech modeli: 98, 43 i 4; dla pięciu: 61, 48, 30, 4 i 2. Sumy obu zestawień wynoszą 145, bez remisów. Kontrola `git diff --check` poprawna.

Otwarte / dalej:
- Zliczenie powtórzymy po końcowym zamrożeniu danych wraz z pozostałymi wynikami.

## 2026-11-12 - aktualne parametry 301 i przeliczenie zapasu

**Kto:** Kacper Lipiec
**Commity:** kontynuacja `9434f284`; `(fix) przyjmij parametry 301 i przelicz interwencje`.

Zrobione:
- Zgodnie z decyzją użytkownika przyjęto parametry z `configs/experiments/301.yaml` w aktualnej analizie linii 301. Przeliczono trzy doby, 30 ziaren i cztery warianty przerw, łącznie 360 przebiegów.
- Zapas pięciu minut przez przesunięcie rozkładu daje średnie spóźnienie względem własnego planu 297,8 s, wobec 329,3 s bez interwencji. Faktyczny przyjazd następuje średnio o 228,2 s później. Zaktualizowano tabelę i opis w materiale spotkania oraz sprawozdaniu.
- Publikowane wyniki stabilności, wykres i CSV przedstawiają jeden model. Zachowano parametry, skróty źródeł i historii kalibracji oraz ograniczenia próby. Usunięto nieaktualny publiczny plik diagnozy i jego narzędzie.

Decyzje:
- Porównanie dotyczy rozkładu bez interwencji i rozkładu z dodatkowym zapasem. Materiał prezentuje przyjęty model linii; historię kolejnych dopasowań zachowuje Git i lokalne artefakty obliczeń.
- Parametry wspólne i obiegi pozostają ustalone. Ziarna i dane oceny są zgodne z protokołem 301, a zmiana parametrów linii ma jawny SHA w manifeście przeliczenia.

Sprawdzone:
- Wszystkie 360 przebiegów kompletne; MAE niezmienionego rozkładu 440,3 s na 6197 przyjazdach i trzech dobach. Sześć porównań pełnej sieci i projekcji obiegów dla kontroli oraz zapasu pięciu minut zgodnych z tolerancją 0,000001 s.
- Pełny pytest: 967 testów zaliczonych w 175,59 s, w tym test zastępowania parametrów wyłącznie wybranej linii. Kontrola SHA aktywnych parametrów, metryk CSV i publikacji jednego modelu poprawna. Ruff i formatowanie zmienianego kodu poprawne. Niezależny przegląd nie wskazał błędów; strony 38-39 PDF sprawdzone wizualnie.
- Odtworzenie: `uv run python tools/m6/evaluate_scheduled_301.py`, `uv run python tools/reports/summarize_scheduled_301.py`, `uv run python tools/m6/publish_tail_301.py`. Pełne przebiegi w ignorowanym `data/processed/301-current-v2`; źródła i SHA w publikowanych JSON. Sprawozdanie skompilowano lokalnym Tectonic.

Otwarte / dalej:
- Powtórzenie oceny po końcowym zamrożeniu danych. Lokalne materiały i fonty Unity pozostają poza zmianą.

## 2026-11-12 - ocena i publikacja pilotażu ogona na 301

**Kto:** Kacper Lipiec
**Commity:** `8848e485`; `(feat) opublikuj ocenę stabilności ogona 301`.

Zrobione:
- Zakończono [pilotaż stabilności 301](results/PILOT_OGONA_301.md): dwa modele na trzech późniejszych dobach i 30 zachowanych ziarnach oraz 1000 dodatkowych ziaren na 6 listopada. Łącznie zapisano 1090 par, czyli 2180 przebiegów. Wszystkie pierwotne ziarna, w tym 21, pozostały w ocenie.
- W teście 1000 nowych ziaren MAE przyjazdu zmalał z 543,2 do 463,6 s. Spośród 2 867 000 szumów odcinków na wariant dodatnich losowań ponad godzinę było 102 i zero. Wynik funkcji celu na treningu pogorszył się z 2,1402 do 2,7315.
- Opublikowano parametry kandydata, metryki wszystkich przebiegów, agregaty ze skrótami źródeł i obu historii fitu oraz wykres. Dodano wyniki i ograniczenia do szkicu sprawozdania i materiału spotkania.

Decyzje:
- Zachowano osobny wariant eksperymentalny. Główny rejestr, wyniki interwencji i replaye Unity nadal używają obecnych parametrów. Pilotaż obejmuje jedną linię; przed szerszym użyciem potrzebna jest ocena rozkładów opóźnień, zależności między kursami i innych linii oraz potwierdzenie po końcowym zamrożeniu.
- Rozkład pozostaje nieograniczony. Brak losowań ponad godzinę w teście nie jest gwarancją fizycznego limitu. Późniejsze dni były już analizowane diagnostycznie, a kolejne ziarna nie zwiększają liczby obserwacji GPS.

Sprawdzone:
- Bramka projekcji wobec pełnej sieci: oba modele, trzy doby, ziarna 0 i 21, łącznie 12 zgodnych porównań dla 301 przy tolerancji 0,000001 s. Pełne obiegi zachowują kursy innych linii i ich właściwe losowania.
- Pełny pytest po poprawce pochodzenia: 966 zaliczonych w 182,91 s. Cztery testy pilotażu obejmują także wykrywanie zmiany historii poza zwycięskim trialem; po poprawce wykonano ponowną publikację. Niezależny przegląd potwierdził obliczenia i wskazał brak SHA historii, uzupełniony w niezmiennej migawce publikacji.
- Ruff i formatowanie zmienianego kodu poprawne; wykres oraz strony 38-39 sprawozdania sprawdzone wizualnie. Istniejący PDF skompilowano lokalnym Tectonic; kompilator edytora nadal nie ma dostępu do katalogu figur poza docs/raport.
- Odtworzenie: `uv run python tools/m6/tail_301.py fit`, `uv run python tools/m6/evaluate_tail_301.py`, `uv run python tools/m6/publish_tail_301.py`; dni i SHA w [protokole](../configs/experiments/tail-301.yaml) i [agregatach](benchmarks/tail-301.json).

Otwarte / dalej:
- Końcowa ocena po zamrożeniu danych i ewentualne rozszerzenie podejścia na pozostałe linie. Lokalne materiały i fonty Unity pozostają poza zmianą.

## 2026-11-12 - osobne dopasowanie lżejszego ogona na 301

**Kto:** Kacper Lipiec
**Commity:** kontynuacja `72ad25df`; `(feat) dodaj pilotaż stabilizacji ogona na linii 301`.

Zrobione:
- Utrwalono [protokół pilotażu](../configs/experiments/tail-301.yaml): minimum 5 stopni swobody, dwa restarty po 64 próby, pięć dotychczasowych dni kalibracji, bez zmiany silnika i pozostałych linii. Wybrano model wyłącznie według treningowej funkcji celu.
- Dodano trwały fit, osobną ocenę późniejszych dni i projekcję pełnych obiegów. Losowania pozostają zgodne z pełną siecią; zachowano poprzedników z innych linii. Model operacyjny nie został podmieniony.

Decyzje:
- Rozkład t-Studenta z df co najmniej 5 ma skończony czwarty moment, ale nadal dopuszcza dowolnie duże wartości. Nie obcinamy szumu ani nie usuwamy seedów. Zmieniamy wszystkie osiem parametrów lokalnych w tym samym budżecie każdego restartu.
- Funkcja celu wybranego modelu wyniosła 2,7315 wobec 2,1402 obecnego dopasowania. Jest to strata około 27,6% według tej konkretnej miary kalibracyjnej, a nie procentowy błąd przyjazdu. Ocena GPS pozostaje osobnym etapem.

Sprawdzone:
- Pełna seria przed dodatkowym testem projekcji: 964 testy Python zaliczone. Trzy testy pilotażu zaliczone, w tym zgodność losowań i zachowanie poprzednika innej linii. Ruff dla src, tests i skryptów pilotażu poprawny.
- Dwa pełne restarty odtworzyły identyczny wybór i SHA modelu po rozdzieleniu fitu od przyspieszonej oceny. Przerwane uruchomienia techniczne zachowano osobno; nie służą do wyboru wyników.

Otwarte / dalej:
- Zakończyć sparowaną ocenę 30 seedów na trzech późniejszych dobach i dodatkowy test 1000 seedów na 6 listopada. Dopiero potem ocenić stabilność i koszt dokładności. Końcowe potwierdzenie wymaga docelowego zamrożenia danych.

## 2026-11-12 - ablacja wspólnych zakłóceń w tabeli korytarza

**Kto:** Kacper Lipiec
**Commity:** kontynuacja `9d63885c`; `(docs) dodaj ablację DES do tabeli korytarza`.

Zrobione:
- Dodano kolumnę DES bez wspólnych zakłóceń do tabeli RMSE sześciu linii w materiale spotkania. Pogrubienia wyznaczono ponownie spośród wszystkich pięciu wariantów; zaktualizowano wstęp, wnioski i konspekt.

Decyzje:
- Użyto istniejącej, ukończonej oceny dla tych samych trzech dni valid i tej samej definicji RMSE średniej prognozy. Nie łączono wyników korytarza z MAE całej sieci.

Sprawdzone:
- Porównano wszystkie komórki z summary.parquet ukończonej oceny korytarza. AR ma najniższy punktowy wynik dla czterech linii, a DES bez wspólnych zakłóceń dla 174 i 179. Kontrola Markdown i git diff --check poprawna.

Otwarte / dalej:
- Aktualizacja istniejącego PR #98. Osobna lokalna redakcja nagłówka README i zasoby Unity pozostają poza tym commitem.

## 2026-11-12 - publikacja wyników wyłącznie aktualnego modelu

**Kto:** Kacper Lipiec
**Commity:** `eb559574`; `(docs) usuń porównania z dawną regułą DES`.

Zrobione:
- Usunięto porównania dawnej reguły i wariantu bez ponownego dopasowania z aktualnego wykresu, publikowanych agregatów JSON/CSV oraz tekstu sprawozdania. W zestawieniu pozostają aktualny DES, jego ablacja, rozkład, AR i model empiryczny.
- Wycofano osobne wcześniejsze wykresy diagnoz 301 i porównania reguł wraz z ich publikatorami. Dokumenty zawierają informację o ponownym dopasowaniu po poprawce oraz odnośniki do aktualnych wyników.

Decyzje:
- Zgodnie z poleceniem użytkownika publikacja nie porównuje modeli sprzed poprawki. Lokalne migawki obliczeń zachowano do odtworzenia źródeł. Metodologiczna informacja o korekcie i ponownym dopasowaniu pozostaje w dokumentacji.

Sprawdzone:
- Wszystkie opublikowane wartości aktualnych modeli są identyczne z ukończonym obliczeniem. JSON, CSV i wykres zawierają wyłącznie bieżące warianty. Ruff i formatowanie poprawne; sprawozdanie skompilowano Tectonic i sprawdzono wykres.

Otwarte / dalej:
- Zmiana trafi do istniejącego PR #98. Lokalne materiały i fonty Unity pozostają poza zakresem.

## 2026-11-12 - redakcja materiału spotkania przed PR

**Kto:** Kacper Lipiec
**Commity:** `a83a625d`; `(docs) dołącz redakcję materiału na spotkanie`.

Zrobione:
- Dołączono lokalną redakcję materiału na spotkanie: datę 13 listopada, skrócenie opisów i odnośników, doprecyzowanie dojścia do Klubu Studio oraz osadzone wykresy zamiast samych linków. Wykresy mają osobne akapity, bez powielonego opisu.

Decyzje:
- Lokalne zmiany koloru RouteReview, mieszania ShelterGlass i atlasów TextMesh Pro pozostają poza PR dotyczącym DES. Nie usunięto ich ani nie nadpisano.

Sprawdzone:
- Przejrzano wszystkie pięć niezacommitowanych plików. Sprawdzono odnośniki i lokalne figury oraz git diff --check. Brak zmian kodu i wyników obliczeń.

Otwarte / dalej:
- Wypchnięcie brancha i otwarcie PR do main, zgodnie z poleceniem użytkownika.

## 2026-11-12 - domknięcie ponowionych skanów rezerwy, kaskad i interakcji

**Kto:** Kacper Lipiec
**Commity:** `ecb6f192`, `5d248a39`; wyniki w `(feat) opublikuj ponowione eksperymenty DES`.

Zrobione:
- Ukończono pełny skan C4: 540 jednostek i 21 600 realizacji. Bramka zgodności z nową referencją skalarną przeszła dla 54 jednostek i 28 512 wierszy metryk; maksymalna różnica 4,48e-13 s.
- Ukończono kaskady: 54 000 sparowanych szoków, 108 000 realizacji i 162 000 rekordów progów. Smoke porównany z C4 miał maksymalną różnicę 8,15e-10 s. Przy progu 30 s średnia kaskada całej sieci wyniosła 5,85/1,33/1,14 kursu dla zapasu x0,25/x1/x2.
- Ukończono 2520 przebiegów interakcji, z 1429 jawnymi odrzuceniami poza domeną. Na 179 gamma=0,01 zwiększa CV z 0,1774 do 0,1988 i udział bliskich par z 0,0139% do 0,1420%.
- Opublikowano agregaty, kontrasty, koszty planu i nowe figury w języku polskim. Dodano [raport uzupełnienia](results/PONOWIONE_EKSPERYMENTY_DES.md), nowe sekcje LaTeX, wpisy milestones oraz aktualne odnośniki w archiwalnych raportach. Materiał spotkania uzupełniono wynikiem leave-line-out.

Decyzje:
- Zachowano oryginalne dni, dawki, źródła i panel 27 linii. Wyników wcześniejszego modelu nie nadpisano. Zmiana zapasu przesuwa ofertę; przy x2 koszt obiegów rośnie średnio o 3060,97 h/dobę względem znormalizowanej kontroli x1. To ogranicza interpretację korzyści i nie jest rekomendacją podwojenia przerw.
- Niestabilne warianty gamma zachowują jawne statusy; nie wybieramy wyłącznie poprawnych przebiegów i nie wyznaczamy realistycznego punktu krytycznego. Profile Morris/Sobol wcześniejszego dopasowania pozostają historycznymi badaniami, odrębnymi od tych skanów.

Sprawdzone:
- Pełny zestaw po przeglądzie i poprawce kontroli YAML: 962/962 (200,09 s). Końcowe Ruff src/tests i formatowanie produkcji oraz zmienionego testu poprawne.
- Kontrole pełnych raportów: komplet wszystkich partycji, minimum jazdy/obrotu, brak nakładania kursów, stała dawka i zerowe kontrole. Wznowienia interakcji i referencji skalarnej pozostawiły bez zmian odpowiednio 1444 i 425 plików partycji.
- Wszystkie źródła kodu mają zgodne SHA w archiwalnych runtime: 181 plików dla C4 i obu etapów kaskad, 183 dla referencji wraz ze sterownikiem. Zweryfikowano źródła publikacji i figury według manifestu. Istniejący main.tex skompilowano Tectonic, nowe strony PDF obejrzano; bez brakujących odnośników lub cytowań.

Otwarte / dalej:
- Stabilność ciężkiego ogona ujawnionego na 301 oraz końcowe zamrożenie danych i późniejsze ponowienie badań według spójnego doboru dni. To zadania odrębne od ukończonych tutaj ocen i skanów.
- Drobna ogólna uwaga publikatora LOO pozostaje zapisana w planie; dla obu bieżących runów potwierdzono identyczny SHA obserwacji. Lokalne zmiany użytkownika w README i zasobach Unity pozostają poza commitem, podobnie jak dane i pełne replaye.

## 2026-11-12 - uruchomienie zaległych skanów na nowym modelu

**Kto:** Kacper Lipiec
**Commity:** `ecb6f192`; kontynuacja `(feat) ponawiaj pełne skany na nowym rejestrze DES`.

Zrobione:
- Dodano jawny nowy projekt skanów, nowe referencje C3/C4 z SHA i wybór projektu w runnerach kaskad oraz interakcji. Zachowano dni, dawki, mnożniki, liczby powtórzeń i historyczny panel 27 linii, niezależnie od rozmiaru nowego rejestru.
- Dodano powtarzalny sterownik obliczeń. Trwa niezależna referencja skalarna, na której nowy pełny skan macierzowy musi potwierdzić zgodność. Osobno ukończono smoke interakcji i uruchomiono pełne 30 powtórzeń dla trzech dób.

Decyzje:
- Nie porównujemy nowego modelu ze starymi trajektoriami jako bramką zgodności silników. Powstaje nowa referencja skalarna z tych samych kluczy zdarzeń i nowych parametrów. Runtime referencji oraz interakcji zachowano do odtworzenia dokładnie tych obliczeń.
- Historyczne katalogi i modele pozostają niezmienne. Po zmianie kodu lub projektu wznowienie może korzystać wyłącznie z zgodnej wersji runtime.

Sprawdzone:
- Trzy nowe regresje projektu/modelu/referencji najpierw zawiodły, następnie przeszły. Niezależny przegląd wykrył brak SHA przekazanego projektu kaskad; osobny test odtworzył akceptację zmienionego zakresu, po poprawce wznowienie go odrzuca.
- Pełny zestaw po poprawce: 962/962 testy (200,09 s). Ruff src/tests i formatowanie produkcji oraz zmienionego testu są czyste. [Plan i stan](superpowers/plans/2026-11-11-starty-des-refit.md).

Otwarte / dalej:
- Pełne obliczenia C4, kaskad i interakcji oraz ich nowe raporty pozostają w toku. Drobna uwaga publikatora leave-line-out dotyczy mocniejszej ogólnej kontroli wspólnego wsparcia; oba bieżące runy korzystają z tej samej migawki.

## 2026-11-12 - ponowna ocena przenoszenia modelu na inne linie

**Kto:** Kacper Lipiec
**Commity:** kontynuacja `2cfcf564`; `(feat) oceń przenoszenie DES po korekcie startów`.

Zrobione:
- Oceniono nowe zamrożone prognozy sześciu linii oraz lokalne dopasowania na tych samych trzech ziarnach, trzech dobach i 55 185 poprawnych przyjazdach. Opublikowano pełne metryki, profile, kontrasty, wykres i opis w sprawozdaniu.
- Zapisano [raport](results/PRZENOSZENIE_DES_NA_INNE_LINIE.md): wariant bez danych ocenianej linii ma mniejszy RMSE niż rozkład na pięciu liniach. Lokalny fit poprawia cztery, pogarsza 138 i 704.

Decyzje:
- Zachowano pierwotne prognozy sprzed lokalnych fitów; nie regenerowano ich ani nie wybierano parametrów na valid. Porównanie po lokalnym ficie ma teraz te same trzy ziarna zamiast dawnego kontrastu różnych zespołów prognoz.
- RMSE dotyczy średniej prognozy, a agregat ma równe wagi dób. Przedziały po trzech dniach są opisowe. Sąsiednie etapy skanów M5 pozostają otwarte, bez deklaracji ukończenia.

Sprawdzone:
- Ukończone partycje compare obu runów; zgodne indeksy, liczebności i wynik rozkładu. Wszystkie 182 pliki źródłowe odtworzono dokładnie według tożsamości uruchomienia; wznowienie audytu z archiwalnego runtime przeszło.
- Sprawozdanie skompilowano Tectonic. Wbudowany kompilator ma to samo ograniczenie dostępu do figur. Dane i pełne partycje pozostają poza Gitem; opublikowano małe agregaty i manifesty.

Otwarte / dalej:
- Dokończenie ponowienia pełnego C4, kaskad i interakcji na nowym rejestrze oraz kontrola stabilności ciężkiego ogona. Drobna uwaga przeglądu: publikator porównuje liczebności i indeksy metryk; bieżące runy dodatkowo mają tę samą migawkę obserwacji.

## 2026-11-12 - odbiór przeliczeń i scen po nowym dopasowaniu

**Kto:** Kacper Lipiec
**Commity:** kontynuacja `10a816f5`; `(feat) przelicz scenariusze i odśwież eksporty DES`.

Zrobione:
- Ukończono operacyjny eksperyment nowej linii: 90 jednostek doba/powtórzenie i 1170 realizacji, bez zmian trajektorii oryginalnych kursów. Opublikowano nowe figury, tabele i [raport](results/M5_S6_NOWA_LINIA.md).
- Ukończono 60 przebiegów miejskich z rozcięciem obiegów między liniami. Para 229-310 ma wynik w trzech dobach; wpływ rozcięcia na korelację jest bardzo mały (+0,0022). Zapisano agregaty i ograniczenia.
- Przeprowadzono końcowy przegląd i poprawiono jawność historycznego kontekstu scenariuszy, tożsamość kodu nowych ewaluatorów oraz zachowanie pełnego planowego postoju początkowego. Przeliczenia korelacji i 301 w katalogach v2 zachowały te same wyniki.
- Uaktualniono bieżące dokumenty, materiał na spotkanie, statusy milestone i LaTeX. Starsze raporty mają odnośniki do nowych wyników i wyraźne oznaczenie archiwum. Nazwę scenariusza 179 zmieniono na „DES po ponownym dopasowaniu”.

Decyzje:
- Nie usuwamy skrajnego losowania 301 ani nie poprawiamy parametrów na dniach oceny. Stabilność ciężkiego ogona pozostaje otwartym ograniczeniem, opisanym także w materiale na spotkanie.
- Starsze skany M5 i pełne metryki leave-line-out pozostają osobnymi etapami, bez przypisywania ich dawnych liczb nowemu rejestrowi.
- Zamrożone runtime zachowują odtwarzalność wyników. Audyt 45 migawek wykazał zerowy planowy postój początkowy, więc jego pełne zachowanie w silnikach nie zmienia ukończonych dopasowań.

Sprawdzone:
- Regresje po przeglądzie najpierw odtworzyły błędy, następnie przeszły. Pełny Python: 958/958 (216,71 s). Ruff src/tests i formatowanie src oraz zmienionych testów poprawne.
- Unity EditMode: 237/237. Play: porównanie miasta, incydent, rezerwa, oba porównania 179 i nowa linia; brak pominiętych wierszy i błędów konsoli, postęp klatek oraz zachowanie czasu przy zmianie wariantu. Edytor przywrócono do BusReplayCity poza Play. Samodzielne sceny DES współdzielą sprawdzone paczki, bez osobnego przebiegu Play.
- Ponowiono audyt liczników: o 11:58:04 GPS 322, DES 480; bez flagi postoju 250 i 254. W 123 450 sparowanych przejazdach mediana różnicy DES-GPS wyniosła +13,5 s.
- Istniejący docs/raport/main.tex skompilowany Tectonic bez ostrzeżeń o brakujących cytowaniach lub odnośnikach; wbudowany kompilator nadal blokuje dostęp do figur poza docs/raport. Nowe figury obejrzano w PDF.

Otwarte / dalej:
- Kontrola stabilności ogona przed końcowym przyjęciem parametrów i końcowe zamrożenie danych. Dokładny SHA rejestru w identyfikatorach par pokazów pozostaje drobną odłożoną uwagą; bieżące pliki wiąże z rejestrem manifest eksportów.
- Lokalne surowe i przetworzone dane, eksporty replayu, materiały Unity i wcześniejsze zmiany użytkownika w README pozostają poza commitem. [Pełny zakres odbioru](results/PRZELICZENIE_STARTOW_DES.md).

## 2026-11-11 - nowe scenariusze i eksporty po korekcie startów

**Kto:** Kacper Lipiec
**Commity:** `10a816f5` (poprzednia ocena); kontynuacja `(feat) przelicz scenariusze i odśwież eksporty DES`.

Zrobione:
- Opublikowano 148 indywidualnych dopasowań z manifestem końcowego rejestru. Przeliczono korelacje, zapas między kursami, 180 porównań lokalizacji, 1620 porównań dawek i dób oraz rezerwę dla trzech czasów reakcji.
- Zaktualizowano raporty, wykresy, szkic LaTeX i właściwą część materiału na spotkanie. Ranking skutków pośrednich zmienił się: Rondo Grunwaldzkie - Konopnickiej 12,4 dalszego kursu na próbę, Muzeum Narodowe - Jubilat 11,2.
- Ukończono 360 przebiegów 301 dla oryginalnych obiegów i przerw +2, +5, +8 min. Wykryto skrajne losowanie indywidualnego szumu ponad 41 godzin; [zapisano diagnozę i pełne wyniki](results/PRZELICZENIE_301.md).
- Odświeżono lokalne dane pięciu paczek Unity: miasta, incydentu, rezerwy i obu pokazów 179. Zachowano GPS i ścieżki scen. Dodano jawne rozpoznawanie nowego modelu w wejściach scenariuszy i rzeczywistą wersję modelu w metadanych eksportów.

Decyzje:
- Skrajne ziarno 21 pozostaje w średnich 301. W tej analizie nie zmieniamy rozkładu szumu ani nie wybieramy parametrów na odłożonych danych. Wynik ujawnia ograniczenie stabilności kalibracji.
- Nowy operacyjny eksperyment linii do Areny przechodzi osobny smoke i full. Planowe porównanie podróży, graf pieszy i geometria pozostają niezależne od korekty DES.

Sprawdzone:
- 957 testów przeszło w 150,53 s. Testy regresji eksportu i kontekstu modelu potwierdziły błąd przed zmianą oraz poprawkę po niej. Ruff src/tests i kontrola formatowania przeszły.
- Komplet 1620 porównań wrażliwości, zgodność protokołów i monotoniczność skutków względem dawki. Nowy replay miasta obejmuje 10 292 kursy i nie odrzuca żadnego; oba pokazy 179 mają po 246 kursów w wariancie, bez przedwczesnych startów.
- Obejrzano nowe figury wrażliwości i rezerwy. Smoke nowej linii ukończył wszystkie trzy doby.

Otwarte / dalej:
- Pełna nowa linia i ponowne miejskie porównanie obiegów pracują dalej. Do odbioru pozostają Play, konsola i liczniki Unity, historyczne skany oraz stabilność ciężkiego ogona. [Stan przeliczeń](results/PRZELICZENIE_STARTOW_DES.md).

## 2026-11-11 - ukończenie nowych dopasowań i ocena poza kalibracją

**Kto:** Kacper Lipiec
**Commity:** wcześniejsze etapy `e7c08753`, `ab682c5c`, `ec3929f1`; nowa ocena i publikacja w commicie o tytule `(feat) oceń ponownie dopasowany DES na odłożonych dniach`.

Zrobione:
- Ukończono 51 partii bez nieudanych dopasowań. Nowy rejestr ma 148 indywidualnych dopasowań i obejmuje 99,94% poprawnych przyjazdów treningowych. Dziesięć linii ma za małą próbę, a dwie nie mają poprawnych przyjazdów; korzystają z nowych parametrów grupowych. Zapisano [pokrycie](benchmarks/scheduled-refit-coverage.json).
- Porównano nowy DES, wariant bez wspólnych zakłóceń, rozkład, AR i model empiryczny na tych samych 704 844 przyjazdach z 28-30.10 i 3-4.11.2026. Ponownie użyto zweryfikowanej kontroli starszych parametrów. [Wyniki](results/POROWNANIE_MODELI_CALEJ_SIECI.md).
- Odtworzono walidację korytarza na 6, 8 i 14.10 oraz weekendach 10 i 11.10, bez użycia tych dni do kalibracji. Nowe tabele i figury trafiły do istniejącego sprawozdania; zaktualizowano sekcję porównania modeli w materiale na spotkanie.

Decyzje:
- Zachowujemy konfigurację wybraną według treningu. Pełny refit miał MAE 312,3 s, czyli praktycznie tyle co rozkład (312,4 s), ale o 4,9 s więcej niż stary model po samym dodaniu czekania. Dni oceny nie służą wybieraniu nowych parametrów.
- DES bez wspólnych zakłóceń uzyskał MAE 298,7 s; oba warianty DES nadal zaniżają duże odchylenia. Przedziały różnic opisują tylko pięć badanych dób i nie obejmują niepewności kalibracji.

Sprawdzone:
- 953 testy projektu przeszły (381,32 s), w tym dziesięć testów nowej oceny. Ruff src/tests i kontrola formatowania produkcyjnego kodu oraz zmienionych testów przeszły.
- Zgodność manifestów, identyczne próby i ziarna, brak przedwczesnych startów we wszystkich 514 370 początkach kursów każdego z nowych wariantów. Obejrzano nowy wykres.
- Istniejący main.tex skompilowano Tectonic. Wbudowany kompilator nadal odmawia odczytu figur przez ../figures; lokalny kompilator tego samego dokumentu działa.

Otwarte / dalej:
- Przeliczenie scenariuszy, korelacji, zapasu na pętlach, replayów i eksportów Unity. Starsze wyniki pozostają oznaczone jako historyczne; [pełna lista](results/PRZELICZENIE_STARTOW_DES.md).

## 2026-11-11 - nowe warstwy DES, prognozy odłożonych linii i kontrola reguły startu

**Kto:** Kacper Lipiec
**Commity:** `e7c08753`, `ab682c5c`.

Zrobione:
- Ukończono nowe dopasowania grupowe po 96 prób. Wybrano seed 1318, próbę 49, według celu treningowego 2,9379. Nowe warstwy oraz sześć wspólnie dopasowanych linii zapisano osobno w configs/calib/scheduled-start-v2/.
- Zamrożono nowe prognozy 123, 138, 139, 194, 494 i 704 przed ich lokalnym dopasowaniem. Sprawdzono 27 720 początków kursów, wszystkie bez odjazdu przed czasem. Uruchomiono 152 pozostałe linie w 51 partiach, z trwałym postępem i ponowieniami.
- Po korekcie początkowych odjazdów przygotowano ponowne dopasowanie parametrów i przeliczenie wyników. [Stan prac](results/PRZELICZENIE_STARTOW_DES.md).

Decyzje:
- Wyniki publikujemy dla ponownie dopasowanego modelu i oceniamy na odłożonych dobach.
- Dokładna zgodność rzeczywistych skrótów treningu ma pierwszeństwo przed odziedziczonym znacznikiem parent_training_identity. Pozostawiono dotychczasową obsługę zgodnego rodzica dla historycznego rozszerzania wsparcia. Pozwoliło to opublikować dziewięć gotowych fitów bez ponownego liczenia.
- Retry statusów failed korzysta z istniejącego warm-startu i budżetu 48 prób, wyłącznie na nowych parametrach i danych calib. Awaria całej partii wymaga najpierw zwykłego wznowienia. Stare migawki pozostają niezmienne.

Sprawdzone:
- Pełny zestaw: 943 testy przeszły (314,32 s). Nowe testy najpierw odtworzyły błędy kontroli pochodzenia, brak trybu retry i pozostawianie błędnego statusu running, a następnie potwierdziły poprawki. Ruff i formatowanie src oraz zmienionych testów są czyste.
- Przegląd niezależny nie znalazł błędu w kontroli par; wskazany brak retry uzupełniono testowaną ścieżką. Zweryfikowano komplet pięciu partycji kontroli i identyczny historyczny punkt odniesienia. Obraz obejrzano po wygenerowaniu.
- Zachowano dokładny runtime kontroli i odtworzono z niego identyczny SHA agregatu po korekcie modułu publikacji. Nowe warstwy, prognozy i dopasowania mają przypięte manifesty.

Otwarte / dalej:
- Dokończyć kolejkę wszystkich linii i retry, wykonać ocenę nowych parametrów, przeliczyć zależne scenariusze i eksporty Unity. Do tego czasu główne historyczne tabele w sprawozdaniu i materiale pozostają oznaczone do aktualizacji. Punkt kontrolny: 42 zaakceptowane linie, 12/51 partii, 65,5% zdarzeń treningowych; kolejka działa dalej.

## 2026-11-11 - czekanie na początku kursu i ponowne dopasowanie DES

**Kto:** Kacper Lipiec
**Commity:** `21a0a2a6`.

Zrobione:
- Ujednolicono zakaz przedwczesnego odjazdu na pierwszym przystanku w sześciu silnikach i dwóch algorytmach scenariuszy: siatce C4 oraz ścieżce kaskady. Reguła obejmuje korzenie obiegów, następców i granice zakresu; pozostawia przystanki pośrednie bez nowego wyrównywania do rozkładu.
- Zapisano [audyt zależności i stan przeliczeń](results/PRZELICZENIE_STARTOW_DES.md) oraz [plan](superpowers/plans/2026-11-11-starty-des-refit.md). Starsze raporty DES oznaczono jako historyczne; ranking GPS i planowe porównanie podróży pozostają niezależne od poprawki.
- Przygotowano nową migawkę treningową, zamrożony kod i manifest przyszłej oceny. Ukończono 128 prób wspólnego fitu korytarza, ponowiono kontrolę interakcji i uruchomiono dwa dopasowania grupowe. Pozostałe linie i oceny pozostają do przeliczenia.

Decyzje:
- Nowy wariant `scheduled-start-v2` jest domyślny. Jawne false służy odtworzeniu historii. Kalibracja nowej migawki używa również minimum jazdy 1 s, zgodnego z ocenianym wariantem chronologicznym.
- Zachowano pięć dni treningowych 05/07/09/12/13.10 oraz osobne dni oceny 28-30.10 i 03-04.11. Parametry startowe pochodzą z poprzedniego rejestru, ale nie kopiujemy starego fitu jako nowego wyniku. W 128 próbach najlepszy pozostał punkt startowy z celem 2,6726; nie stwierdzono poprawy celu w tym budżecie.
- Kontrola interakcji na nowym modelu nie przekroczyła istniejącego progu materialnej poprawy 2%, co pozwoliło przejść do fitu grup. Nie przenoszono dawnej decyzji do nowego wariantu.

Sprawdzone:
- Testy najpierw odtworzyły wczesne starty, a następnie potwierdziły poprawkę; 29 nowych przypadków sprawdza silniki i konfigurację. Testy siatki i kaskady porównują obie wersje reguły z pełnym rozwiązaniem, a test eksportu pokazu 179 potwierdził i następnie wykluczył regresję nazwy wariantu.
- Przeszedł pełny zestaw 929 testów projektu (170,33 s) oraz osobno nowy test niezmienności manifestu oceny. Ruff src/tests oraz kontrola formatowania src i zmienianych testów są czyste.
- Zweryfikowano SHA nowych wejść i kodu. Osiem modułów sim zamrożonego workera jest identycznych z poprawionymi źródłami; wszystkie 51 408 kursów treningowych mają zerowy planowy postój początkowy. Osobny test zabezpiecza manifest oceny przed podmianą przy wznowieniu.
- Lokalna kompilacja tego samego docs/raport/main.tex przez Tectonic zakończyła się poprawnie; wbudowany kompilator odmówił dostępu do istniejących figur w katalogu nadrzędnym.

Otwarte / dalej:
- Dokończyć fit grup, odtworzyć zamrożenie leave-line-out, ponownie dopasować pozostałe linie, przeliczyć walidację i scenariusze, a następnie zastąpić liczby i eksporty w sprawozdaniu, materiale i Unity. Szczegółowe punkty odbioru pozostają otwarte w raporcie; PR po zakończeniu uzgodnionego zakresu.

## 2026-11-11 - początki kursów i oryginalne obiegi 301

**Kto:** Kacper Lipiec
**Commity:** `(feat) sprawdź czekanie na początkach kursów 301`.

Zrobione:
- Porównano GPS i DES na 229 początkowych odjazdach, 6197 przyjazdach i 218 kursach z obydwoma końcami w dobach 20.10, 27.10 i 06.11. Wykonano 630 przebiegów siedmiu wariantów. Czekanie poprawiło MAE początkowego odjazdu z 242,3 do 205,0 s. [Wyniki i odtworzenie](results/STARTY_301.md).

Decyzje:
- Reguła czekania jest opcjonalna i domyślnie wyłączona. W oryginalnych obiegach większy zapas materializujemy przez przesunięcie kolejnych kursów, z osobną oceną spóźnienia do nowego planu i faktycznej godziny przyjazdu.

Sprawdzone:
- Dwa nowe testy najpierw wykazały brak funkcjonalności, a po zmianie przeszły. Łącznie przeszło 146 testów silnika i powiązanych mechanizmów. Przegląd poprawności nie zgłosił ustaleń. Kontrole obejmują zgodność wspólnej próby, zachowanie historycznych wyników, oryginalnych obiegów, chronologii i kompletności wszystkich replikacji.

Otwarte / dalej:
- Pozostaje średni błąd początkowego odjazdu ze znakiem -162,1 s oraz duży błąd przyrostu podczas kursu. Ponowne dopasowanie i końcowa ocena po zamrożeniu danych wymagają osobnej pracy.

## 2026-11-11 - pilotaż zapasu i skrócenia jazdy na 301

**Kto:** Kacper Lipiec
**Commity:** `(feat) porównaj zapas i skrócenie jazdy na linii 301`.

Zrobione:
- Osiem wariantów na dobach 20.10, 27.10 i 06.11, po 30 sparowanych powtórzeń. Łącznie 720 przebiegów. Wariant +8 min poprawił średnie spóźnienie o 13,2 s względem oryginalnych obiegów przy wzroście zajęcia pojazdów o 17,1 h na dobę. [Raport, źródła i odtworzenie](results/PILOT_301.md).

Decyzje:
- Większy zapas realizujemy przy zachowaniu godzin przez ponowny przydział pojazdów z kontrolą terminali. Wydzielono efekt samego przydziału, który istotnie pogarszał punkt odniesienia. Skrócenie jazdy dotyczy trzech wybranych odcinków 301 między 15:00 a 19:00.

Sprawdzone:
- Tożsamość zerowego usprawnienia, lokalność zmiany szumu, minimum jazdy 1 s i zachowanie rozkładu. Przeszło 16 testów przydziału pojazdów, przenoszenia losowań i chronologii. Kontrolowano komplet każdej partycji i obejrzano wykres.

Otwarte / dalej:
- Model często przewiduje odjazdy ponad minutę przed czasem. Ocena na tych samych obserwowanych kursach i kontrola startów poprzedzają wnioski o wdrożeniu interwencji.

## 2026-11-11 - mapa analizowanych linii i odcinków

**Kto:** Kacper Lipiec
**Commity:** `(docs) zaznacz analizowane linie i odcinki na mapie`.

Zrobione:
- Do raportu rankingu dodano przebiegi 301, 204 i 307, granicę Krakowa i pięć numerowanych par przystanków ze zbliżeniami.

Decyzje:
- Mapa wykorzystuje geometrię GTFS z 28.10.2026 i istniejący lokalny podkład OSM. Numery są wspólne dla mapy i tabeli przyrostów. Strzałki łączą przystanki w badanym kierunku.

Sprawdzone:
- Zweryfikowano źródło GTFS i obecność każdej pary w aktywnych kursach wskazanej linii. Obejrzano mapę i zapisano sumy kontrolne źródeł oraz figury w `docs/benchmarks/gps-delay-map.json`.

Otwarte / dalej:
- Dojazdy do pętli wskazane w raporcie nadal wymagają dokładniejszego sprawdzenia.

## 2026-11-11 - ranking i rozpoznanie spóźnień w GPS

**Kto:** Kacper Lipiec
**Commity:** `(feat) przeanalizuj linie z największym spóźnieniem GPS`.

Zrobione:
- Na dobach 28-30.10 i 03-04.11 wyznaczono ranking 146 linii spełniających minimum 100 kanonicznych przyjazdów w co najmniej trzech dobach. Przeanalizowano pory dnia, początki i końce kursów oraz przyrosty na odcinkach pierwszej trójki. Dane, wykres i komenda odtworzenia są w [raporcie](results/RANKING_OPOZNIEN_GPS.md).

Decyzje:
- Ranking wykorzystuje średnią dobowych średnich dodatniej części opóźnienia. Kanonizacja i wykluczenie kursów przypisanych do kilku pojazdów zmieniły czołówkę z 125/301/204 na 301/204/307. Kolejność jest opisowa dla wybranej próby.

Sprawdzone:
- Zweryfikowano źródła GTFS i zdarzeń, zgodność liczebności, filtrowanie opóźnień oraz wrażliwość na obserwacje ponad godzinę. Obejrzano wykres. Dwa największe lokalne przyrosty dla 204 i 307 dotyczą przyjazdu końcowego.

Otwarte / dalej:
- Przed interwencją sprawdzić dojazdy do pętli 204 i 307 i wybrać osobne doby do jej oceny.

## 2026-11-10 - rozszerzone porównanie modeli przyjazdów (M6)

**Kto:** Kacper Lipiec
**Commity:** `(feat) porównaj modele przyjazdów na 151 liniach`.

Zrobione:
- Porównano rozkład, AR, model empiryczny i trzy konfiguracje DES na 704 844 przyjazdach GPS z 28-30.10 i 03-04.11.2026. Uzupełniono materiał dla prowadzącego, konspekt i szkic sprawozdania.

Decyzje:
- Rozszerzono rejestr indywidualnych dopasowań. Po późniejszej korekcie początkowych odjazdów model dopasowano ponownie; [bieżące wyniki](results/POROWNANIE_MODELI_CALEJ_SIECI.md) dotyczą aktualnego rejestru.

Sprawdzone:
- Zgodność liczebności, MAE i P90 rozkładu i dwóch wariantów DES z wcześniejszą walidacją na tych samych dobach. Ruff oraz 21 testów walidacji przeszły. Sprawdzono wykres i kompilację sprawozdania.

Otwarte / dalej:
- Końcowa ocena po zamrożeniu danych w zadaniu #92.

## 2026-11-10 - porównanie modeli w materiałach na spotkanie

**Kto:** Kacper Lipiec
**Commity:** `1821d52a`, `(docs) przenieś porównanie modeli do pliku spotkania`.

Zrobione:
- Do materiału dla prowadzącego na drugie spotkanie dodano porównanie DES, rozkładu, AR i modelu empirycznego na korytarzu oraz wykres porównania rozkładu z dwoma wariantami DES dla całej sieci.

Decyzje:
- Pokazujemy osobno błąd przyjazdów i skalę dużych odchyleń. Próby korytarza i sieci mają różne dni i miary.

Sprawdzone:
- Wartości zestawiono z tabelą dni roboczych w sprawozdaniu i raportem dokładności dla całej sieci. Sprawdzono odnośniki do wyników, wykresu i scen.

Otwarte / dalej:
- Zaktualizować wartości po przeliczeniu na końcowym zestawie danych.

## 2026-11-10 - wyszukiwarka przystanków w Unity

**Kto:** Kacper Lipiec
**Commity:** `(feat) dodaj wyszukiwarkę przystanków w Unity`.

Zrobione:
- Dodano wspólne pole wyszukiwania w 12 scenach Unity. Wyniki można filtrować po nazwie bez polskich znaków lub po ID słupka. Wybór ustawia kamerę i zaznacza słupek na mapie.

Decyzje:
- Wyszukiwanie korzysta z sieci wczytanej przez bieżącą scenę. Wyniki o tej samej nazwie mają osobne wiersze z identyfikatorem słupka.

Sprawdzone:
- Zaliczone 233 testy EditMode oraz dwie próby w Play Mode na kopii projektu, dla całego miasta i linii 179. Sprawdzono ustawienie kamery, znacznik i zachowanie czasu odtwarzania.

## 2026-11-09 - pokaz autobusu rezerwowego w Unity

**Kto:** Kacper Lipiec
**Commity:** `(feat) dodaj pokaz autobusu rezerwowego w Unity`.

Zrobione:
- Dodano scenę z trzema wariantami, wspólnym zegarem, licznikami czasu od odjazdu oraz etykietą rezerwy. Eksporter przygotowuje paczkę lokalnie na podstawie przebiegu z ziarnem 5. [Uruchomienie](experiments/AUTOBUS_REZERWOWY.md#pokaz-w-unity).

Decyzje:
- Zachowano identyczne przebiegi zwykłych kursów. Dodatkowy autobus jedzie według rozkładowych czasów kursu wzorcowego i rusza o 17:02.

Sprawdzone:
- Zweryfikowano sumy kontrolne replayów, wspólne granice zegara i identyczne próbki zwykłych kursów. Przeszło 14 testów Pythona, 232 testy Unity EditMode i dodatkowa lokalna próba sceny w Play Mode, w tym zmiana wariantu przy zachowaniu czasu i pauzy.

## 2026-11-09 - czas reakcji autobusu rezerwowego

**Kto:** Kacper Lipiec
**Commity:** `636b971e`, `(docs) zapisz wyniki próby czasów reakcji rezerwy`.

Zrobione:
- Porównano odjazd rezerwy po 2, 5 i 10 min na tych samych 30 przebiegach doby 06.11.2026. Po 5 min obie reguły wysłały rezerwę we wszystkich powtórzeniach i skróciły najdłuższą przerwę o 204 s. Po 10 min żadna z przerw przewidywanych o 17:00 nie kwalifikowała się do interwencji. [Wyniki i polecenie](experiments/AUTOBUS_REZERWOWY.md#czas-reakcji-rezerwy).

Decyzje:
- Zachowano jedną decyzję o 17:00 i co najmniej minutę przewidywanego odstępu po obu stronach odjazdu rezerwy.

Sprawdzone:
- 14 testów dotyczących prognozy, zakłóceń i chronologii zaliczonych. Ruff bez uwag. Wyniki wariantu 2 min są identyczne z pilotażem, a tabele prognoz są identyczne dla wszystkich trzech czasów reakcji.

## 2026-11-09 - pilotaż autobusu rezerwowego na Os. Podwawelskim

**Kto:** Kacper Lipiec
**Commity:** `0412b061`, `9207b44a`, `(docs) zapisz wyniki pilotażu autobusu rezerwowego`.

Zrobione:
- Porównano brak interwencji, wysłanie rezerwy według prognozowanego opóźnienia i według prognozowanej długości przerwy. W 5 z 30 replikacji reguły wybrały różne linie. Dobór według przerwy skrócił najdłuższą lukę średnio o 249 s względem braku rezerwy i o 28 s względem reguły opóźnienia.
- Zapisano miary oczekiwania, czas zajęcia rezerwy i wykres pierwszego powtórzenia z różnymi decyzjami. [Protokół, wyniki i odtworzenie](experiments/AUTOBUS_REZERWOWY.md).

Decyzje:
- Użyto jednego kierunku każdej z linii 124, 300 i 708 ze wspólnego słupka. Rezerwa jest gotowa na miejscu, a prognoza korzysta wyłącznie ze zdarzeń znanych o 17:00.

Sprawdzone:
- 13 testów dotyczących prognozy, zakłóceń i chronologii zaliczonych. Ruff bez uwag. Dwa uruchomienia dały identyczne tabele i podsumowanie.

Otwarte / dalej:
- Ocena dotyczy jednego miejsca i jednej doby. Osobna analiza może sprawdzić wpływ czasu dojazdu rezerwy i powrotu po kursie.

## 2026-11-09 - opis metody w sprawozdaniu i porządek scen Unity

**Kto:** Kacper Lipiec
**Commity:** `(docs) doprecyzuj metodykę sprawozdania`, `(feat) uporządkuj sceny i objaśnij liczniki Unity`.

Zrobione:
- Doprecyzowano zbieranie i dopasowanie danych GPS, miary błędu przyjazdu, zasady obu rankingów podatności oraz odtwarzanie w Unity.
- Podlinkowano z README listę scen do pokazu i scen pomocniczych. W porównaniach GPS i DES dodano opis liczników.

Decyzje:
- Usunięto szablonową scenę `SampleScene` i jej wpisy w konfiguracji Unity. Sceny używane w demonstracjach, procedurach lub wcześniejszych pomiarach zachowano pod dotychczasowymi ścieżkami.

Sprawdzone:
- Lokalny Tectonic skompilował sprawozdanie do 44-stronicowego PDF bez ostrzeżeń. Sprawdzono odwołania do sceny szablonowej i zachowano profil renderowania współdzielony przez konfiguracje URP.
- Testy Unity EditMode: 232/232. Lista demonstracji i scen pomocniczych obejmuje wszystkie 11 zachowanych scen.

Otwarte / dalej:
- Końcowe daty, konfiguracja i liczebności zostaną uzupełnione po zamrożeniu danych w #92.

## 2026-11-09 - plan zamrożenia danych i końcowych przeliczeń (#92)

**Kto:** Kacper Lipiec
**Commity:** `(docs) doprecyzuj wyniki i plan końcowej walidacji`.

Zrobione:
- Otwarto #92, zapisano końcową serię w planie badawczym i dodano na początku sprawozdania informację o roboczym statusie wyników, tabel i wykresów.

Decyzje:
- Główne porównania powtórzymy na wspólnej migawce. Studium Areny i świeża walidacja linii 195, 301 i 610 zachowują własne protokoły.

Sprawdzone:
- Sprawdzono kompilację PDF i obecność informacji na początku rozdziału o celu i zakresie.

Otwarte / dalej:
- Ustalić szczegółowy podział dób i reguły ich kwalifikacji przed końcową oceną.

## 2026-11-09 - kontekst porównań w sprawozdaniu (#37)

**Kto:** Kacper Lipiec
**Commity:** `(docs) doprecyzuj wyniki i plan końcowej walidacji`.

Zrobione:
- Wyjaśniono dobór rejestrów, próbę dni i sposób liczenia MAE oraz 90. percentyla dla całej sieci. Oddzielono porównanie kalibracji od porównania chronologicznego DES z rozkładem.
- Dodano kontekst do opisu danych i modelu, wykresu odstępów linii 179, wariantów uproszczonych, scenariuszy zakłóceń i studium linii do Areny.

Decyzje:
- Zachowano strukturę raportu i pola wymagające nowych danych. Rozdzielono opis próby korytarza od próby całej sieci.

Sprawdzone:
- Opisy sprawdzono względem protokołów i skryptów podsumowujących wyniki. Skompilowano PDF.

Otwarte / dalej:
- Świeża walidacja oraz uzupełnienie literatury i odtwarzalności.

## 2026-11-09 - czytelność wykresu zapasu na pętli i tabel RMSE (#37)

**Kto:** Kacper Lipiec
**Commity:** `(docs) doprecyzuj wyniki i plan końcowej walidacji`.

Zrobione:
- Dodano odsetki nad słupkami, liczebności przeniesiono do tabeli pod wykresem i objaśniono sposób odczytu rysunku w sprawozdaniu. Uzasadniono osobne przeliczenie bez linii 704 i opisano tabele błędów przyjazdu dla dni roboczych i weekendu.

Decyzje:
- Odsetki zapisano z dokładnością do 0,1 punktu procentowego, a liczebności pozostawiono jako całkowitą liczbę par w grupie.

Sprawdzone:
- Wykres odtworzono z tych samych zweryfikowanych partycji. Drugi wykres, porównujący GPS i DES, jest identyczny z poprzednią wersją. Sprawozdanie skompilowano i sprawdzono układ rysunku w PDF.

Otwarte / dalej:
- Bez zmian w zakresie analizy.

## 2026-11-09 - podsumowanie czterech analiz w sprawozdaniu (#37)

**Kto:** Kacper Lipiec
**Commity:** `(docs) dodaj wyniki analiz DES do sprawozdania`.

Zrobione:
- Uzupełniono odpowiedź o zapasie między kursami oraz rozdzielono wyniki bieżących analiz od pozostałej walidacji. Do wspólnego PR zebrano cztery analizy, dane zbiorcze i polecenia odtworzenia.

Decyzje:
- W podsumowaniu wynik dla zapasu opisano jako zależność w badanym rozkładzie. Raport zachowuje osobny etap oceny na nowych dobach.

Sprawdzone:
- Sprawdzono zgodność wniosków z wynikami oraz kompilację PDF.

Otwarte / dalej:
- Świeża walidacja, porównanie z literaturą i weryfikacja na rzeczywistym incydencie, jeśli będą dostępne dane.

## 2026-11-08 - błąd DES względem rozkładu jazdy (#37)

**Kto:** Kacper Lipiec
**Commity:** `(docs) dodaj wyniki analiz DES do sprawozdania`.

Zrobione:
- Porównano rozkład, pełny DES i DES bez wspólnego składnika na tych samych 704 844 obserwacjach z pięciu dób. Wyniki, wykres i sposób odtworzenia zapisano w [opisie analizy](results/DOKLADNOSC_DES_WZGLEDEM_ROZKLADU.md) i w sprawozdaniu.

Decyzje:
- Średnie błędy ważono liczbą przyjazdów w każdej dobie. Skalę odchyleń od rozkładu opisano średnią z dobowych kwantyli. Ponownie wykorzystano protokół wspólnego składnika i rozszerzono zapis metryk w osobnej migawce.

Sprawdzone:
- Zweryfikowano 50 partycji, wspólne liczebności, wartości rozkładu bezpośrednio z GPS i zgodność wcześniejszych wyników ablacji z nową migawką. Ruff i kompilacja Tectonic przeszły.

Otwarte / dalej:
- Ocena świeżych dób według odrębnego protokołu.

## 2026-11-08 - ocena wspólnego składnika opóźnień na odcinkach (#37)

**Kto:** Kacper Lipiec
**Commity:** `(docs) dodaj wyniki analiz DES do sprawozdania`.

Zrobione:
- Porównano pełny DES i DES bez wspólnego składnika w 50 sparowanych replikacjach dla pięciu odłożonych dób. Oceniono 19 zestawień pary linii i doby oraz 704 844 obserwacje przyjazdu. Wyniki i wykres dodano do sprawozdania. [Metoda i odtworzenie](results/WSPOLNE_ZAKLOCENIA_DES.md).

Decyzje:
- Zachowano chronologiczny model, rozszerzony rejestr i wspólne losowania. Korelacje obu wariantów policzono na tych samych kluczach co GPS. Błąd korelacji i MAE przyjazdu raportowano osobno.

Sprawdzone:
- Zweryfikowano migawki wejść i 50 partycji, zgodność planu z poprawnymi zdarzeniami GPS i liczebności wspólnych komórek. Ruff oraz 36 testów dotyczących odcinków, ablacji i chronologii przeszły. Tectonic skompilował sprawozdanie.

Otwarte / dalej:
- Wnioski przestrzenne dotyczą czterech par obejmujących linię 102. Świeża walidacja czeka na komplet dób według osobnego protokołu.

## 2026-11-08 - wrażliwość sieci na zakłócenia i porównanie rankingów (#37)

**Kto:** Kacper Lipiec
**Commity:** `(docs) dodaj wyniki analiz DES do sprawozdania`.

Zrobione:
- Wykonano 1620 porównań z kontrolą dla sześciu odcinków, trzech wielkości zakłócenia i trzech dób: 30.10, 03.11 oraz 04.11. Wyniki liczbowe, wykres i opis dodano do sprawozdania oraz [dokumentacji eksperymentu](results/WRAZLIWOSC_NA_ZAKLOCENIA.md).

Decyzje:
- Przed przebiegiem zamrożono dobór odcinków, wersje GTFS, dawki i miarę zgodności rankingów. Zgodność z DES oceniono oddzielnie dla każdej doby i dawki. Dwie doby listopadowe dały identyczne wyniki przy wspólnych losowaniach.

Sprawdzone:
- Zweryfikowano 90 partycji wynikowych, monotoniczność dwóch głównych miar względem dawki i zgodność godzin rozkładowych z obserwacjami. Ruff i 27 testów dotyczących zakłóceń oraz chronologii przeszły. Tectonic skompilował sprawozdanie.

Otwarte / dalej:
- Porównanie z udokumentowanym rzeczywistym incydentem zależy od dostępności danych o zdarzeniu.

## 2026-11-08 - zapas na pętli i opóźnienie kolejnego kursu (#37)

**Kto:** Kacper Lipiec
**Commity:** `(docs) dodaj wyniki analiz DES do sprawozdania`.

Zrobione:
- Porównano 16 289 par kolejnych kursów z danych GPS z 6, 8 i 14 października. Na 1074 parach z sześciu linii zestawiono GPS z DES z zachowanymi i rozciętymi obiegami. Dwa wykresy dodano do sprawozdania.

Decyzje:
- Dwa warianty DES porównano na tych samych parach wybranych według opóźnienia przyjazdu w GPS. W analizie czułości wyłączono parę, jeśli którykolwiek z jej kursów należał do linii 704.

Sprawdzone:
- Zweryfikowano manifesty wejść, liczebności par oraz pokrycie obu wariantów w dziesięciu replikacjach. Polecenie i wyniki według długości przerwy zapisano w [opisie analizy](results/ZAPAS_NA_PETLI.md). Ruff i 20 testów dotyczących par i ablacji przeszły, Tectonic skompilował PDF.

Otwarte / dalej:
- Porównanie z literaturą, eksperyment zakłóceń dla kilku dób i wielkości zakłócenia oraz świeża walidacja po zebraniu wymaganych dób.

## 2026-11-08 - sprawozdanie i eksport wyników do LaTeX

**Kto:** Kacper Lipiec

**Commity:** `(docs) rozbuduj sprawozdanie i eksport wyników`.

Zrobione:

- Dopasowano okładkę i układ dokumentu do wzorca AGH SSD. Zapisano plan badawczy i uzupełniono opis zbierania i rekonstrukcji danych GPS, studium linii do Areny, eksperyment z zakłóceniem oraz ocenę dokładności w całej sieci.
- Eksport tabel i wykresów korzysta z nazw wariantów użytych w raporcie. Tabele i wykresy mają pozycję `[H]`, która zachowuje ich kolejność w tekście.

Decyzje:

- Wyniki przedstawiono w granicach poszczególnych eksperymentów. Miejsca wymagające końcowego doboru danych, ponownego przeliczenia lub nowych analiz oznaczono w tekście.

Sprawdzone:

- Kompilacja przez Tectonic, kontrola położenia tabel i rysunków w źródle oraz test eksportu LaTeX.

Otwarte / dalej:

- Końcowa walidacja na nowych dobach, porównanie różnych wielkości zakłóceń i rankingów podatności oraz uzupełnienie abstraktu.

## 2026-11-08 - mapa podatności sieci na zakłócenia (M6, #87)

**Kto:** Kacper Lipiec

**Commity:** `(feat) dodaj audyt GPS i mapę zakłóceń sieci`.

Zrobione:

- Zamrożono wybór sześciu skierowanych odcinków z planu GTFS, policzono 180 sparowanych porównań, zapisano [mapę, ranking i ograniczenia](results/M6_MAPA_ZAKLOCEN.md) i dodano pokaz w Unity.

Decyzje:

- Ranking porządkuje średnią liczbę dalszych kursów z opóźnieniem co najmniej 60 s. Najwyższy wynik w tej dobie i oknie dał Muzeum Narodowe → Jubilat, średnio 13,8 kursów pośrednich.

Sprawdzone:

- Kontrola z ziarnem 0 odtworzyła opóźnienia replayu M6. Dla wszystkich par zweryfikowano dawkę na zaplanowanych odcinkach i brak efektu poza osiągalnymi obiegami. Unity przełączyło oba warianty i zachowało 16:42.
- Ruff i pełna seria pytest przeszły (887 zaliczonych, 5 pominiętych).

Otwarte / dalej:

- Wynik ogranicza się do jednej doby, sześciu lokalizacji i jednego okna. Model nie obejmuje objazdów ani wpływu zakłócenia na ruch uliczny.

## 2026-11-08 - audyt liczników GPS i DES w miejskim replayu (M6, #86)

**Kto:** Kacper Lipiec

**Commity:** `(feat) dodaj audyt GPS i mapę zakłóceń sieci`.

Zrobione:

- Dodano odtwarzalny [audyt liczników GPS i DES](results/M6_AUDYT_LICZNIKOW.md) dla doby 06.11.2026, wykres, rozbicie filtrów oraz porównanie czasów na wspólnych kursach. Uzupełniono listę punktów na spotkanie.

Decyzje:

- Rozdzielono pomiar surowych raportów z ostatnich 120 s od dostępności trajektorii w Unity. Oddzielono postoje oznaczane w replayu od postojów mierzonych na przystankach w trakcie kursu.

Sprawdzone:

- Niezależne próbkowanie plików JSONL było zgodne z Unity na całej siatce 1585 minut i w oknie sekundowym. Pięć kontroli potwierdziło zgodność z licznikiem floty w Play.
- O 11:58:04 liczniki wyniosły 322 GPS i 481 DES. Różnica w pozycji z flagą postoju wyniosła 157, a w pozycji bez niej 2. Z 374 raportujących ID GPS dopasowano 372. Sparowano także 123 450 odcinków i 136 512 postojów wewnątrz kursów.

Otwarte / dalej:

- Wynik dotyczy jednej doby i nie ustala rzeczywistej liczby pojazdów w ruchu. Godzina zrzutu 326/481 pozostaje nieustalona.

## 2026-11-08 - osobne sceny DES i GPS z DES dla całego Krakowa (M6, #85)

**Kto:** Kacper Lipiec

**Commity:** `(feat) dodaj miejskie sceny DES i porównanie GPS`.

Zrobione:

- Dodano `BusReplayDesCity` i `BusReplayComparisonCity` z domyślną lokalną paczką `m6_city`. Skrypt przygotowania paczki sprawdza zgodność skrótów DES, sieci i rozkładu, a GPS eksportuje dla tej samej doby i osi czasu.
- GPS ma 965 678 próbek dla 596 pojazdów ze 155 linii. DES ma 572 trajektorie bloków dla 158 linii. W porównaniu suwak korzysta z zakresu GPS, tak jak w scenie dla linii 179.

Sprawdzone:

- Obie sceny uruchomiono w Play w lokalnym edytorze 6000.6.6f1. DES wczytał 572 trajektorie w 25,98 s. Scena porównawcza wczytała obie floty bez pominiętych wierszy w 40,47 s. Obie sceny przesuwały czas, a w porównaniu każdą warstwę dało się ukryć niezależnie, z zachowaniem pozycji zegara.
- Przeszło 20 testów eksportu obserwacji i replayu DES oraz kontrola Ruff. [Instrukcja scen](unity/UNITY_CITY.md#des-i-porównanie-gps-z-des-dla-całego-miasta).

Otwarte / dalej:

- Pomiar startu dotyczy jednego uruchomienia każdej sceny w otwartym edytorze. Pliki źródłowe i paczka replayu są lokalne.

## 2026-11-08 - dodatkowa ocena pilotażu chronologicznego (M6)

**Kto:** Kacper Lipiec

**Commity:** brak. Kod przebiegu `6c065567`.

Zrobione:

- Zweryfikowano skróty obu zestawów parametrów z pilotażu i zapisano protokół oceny na czterech kompletnych dobach 17, 18, 24 i 27.10. Daty są rozłączne z treningiem i pierwszą oceną tych parametrów. W obu wariantach użyto całej sieci, minimum 1 s na odcinek i tych samych 10 ziaren na dobę.

Sprawdzone:

- Dopasowano wszystkie 8 800 obserwacji przyjazdu, w tym 983 z 39 kursów linii 610. Średni błąd bezwzględny po ponownej kalibracji zmienił się dla 195 z 199,6 na 184,8 s, dla 301 z 369,0 na 390,5 s, a dla 610 z 716,7 na 707,4 s. Dla 301 błąd wzrósł we wszystkich czterech dobach. Dla wszystkich trzech linii wzrosła średnia różnica względem obserwowanego 90. percentyla bezwzględnego opóźnienia, odpowiednio o 16,1 s, 23,7 s i 7,9 s.
- W rozbiciu według pory błąd dla 301 wzrósł we wszystkich pięciu przedziałach, najsilniej 06:00-10:00 (+29,9 s) i 19:00-24:00 (+30,1 s). Największe wzrosty według par przystanków odnotowano na kolejnych odcinkach Muzeum Narodowe - AGH / UR - Plac Inwalidów - Nowy Kleparz (+32,9 do +36,8 s błędu przyjazdu, przy co najmniej 30 obserwacjach na odcinek). Dla 195 największy spadek błędu przypadł na 15:00-19:00 (-68,8 s).

Decyzje:

- Rozszerzenie kalibracji na kolejne linie wymaga świeżej oceny. Wynik retrospektywny potwierdził pogorszenie średniego błędu dla 301 i nie potwierdził poprawy 90. percentyla z pierwszego pilotażu.

Otwarte / dalej:

- Dane lokalne kończą się 07.11 o 20:42. Protokół oceny po zamrożeniu parametrów przewiduje pierwszych pięć kompletnych zwykłych dni roboczych i dwie kompletne zwykłe doby weekendowe od 09.11. Dla 610 interpretację uzależniono od zebrania co najmniej 30 obserwowanych kursów w co najmniej trzech dobach.
- Protokół, wyniki po dniach i diagnostyka odcinków są lokalnie w `data/processed/m6-20261107-v1/chronological-retro-v1`. [Odtworzenie oceny](results/WYNIKI_M6.md#odtworzenie).

## 2026-11-08 - replay całego miasta w Unity i pilotaż kalibracji chronologicznej (M6)

**Kto:** Kacper Lipiec

**Commity:** brak. Kod przebiegów `6c065567`.

Zrobione:

- Uruchomiono pełną dobę DES z 06.11 w `BusReplayCity` (Unity 6000.6.6f1). Unity wczytało 572 trajektorie bez pominiętych wierszy. Zmierzono przejścia suwaka po całej dobie i postęp czasu przez 180 klatek aktywnego okna z włączoną zabudową.
- Przygotowano cztery okna czasu (22-185 MiB) i sprawdzono największe w tej samej scenie. Zachowano wszystkie 1 376 610 oryginalnych próbek i dodano po jednej sąsiedniej próbce z obu stron granicy tam, gdzie oryginalny replay interpoluje ruch. Każde okno ma własny plik metadanych i SHA-256.
- Dopasowano parametry wariantu `chronological-v1` z minimalnym czasem odcinka 1 s dla linii 195, 301 i 610, po 64 próby na linię. Użyto tego samego zamrożonego treningu co dla rejestru M6. W pełnej sieci porównano chronologiczny model z odziedziczonymi parametrami indywidualnymi z tym samym modelem po dopasowaniu tych trzech linii.

Sprawdzone:

- Jedna próba startu w otwartym edytorze dla pełnego pliku 524 MiB i jedna dla największego okna 185 MiB. Czas raportowany przez `ReplayApp` wyniósł odpowiednio 25,53 s i 12,73 s. Po ustabilizowaniu mapy mediana czasu klatki wyniosła 5,33 i 4,88 ms, a 95. percentyl 6,21 i 5,32 ms. Sześć skoków do zadanej pozycji suwaka trafiło w czas z dokładnością poniżej 1 ms czasu symulacji w każdej próbie. Czas startu dotyczy inicjalizacji aplikacji, a pomiar klatek dotyczy kadru użytego w próbie.
- Ocena pilotażu obejmuje 19 092 przyjazdy z pięciu odłożonych wcześniej dni i 10 sparowanych ziaren. Średni błąd bezwzględny przyjazdu zmienił się dla 195 z 465,7 na 421,6 s, dla 301 z 386,6 na 397,7 s, dla 610 z 313,5 na 296,2 s. Różnica względem obserwowanego 90. percentyla bezwzględnego opóźnienia zmalała dla wszystkich trzech. Dla linii 195 różnica mediany wzrosła z 29,0 do 70,0 s. Sprawdzono chronologię przystanków i zgodność kluczy porównania.

Decyzje:

- Pełny plik umożliwia ciągłe przewijanie doby. Okna służą do szybszego uruchamiania fragmentów. Unity wczytuje wybrane okno jako oddzielną sesję.
- Wynik pilotażu jest mieszany i obejmuje dni, które posłużyły już do diagnozy poprzedniego rejestru. Dalszy wybór parametrów wymaga oceny na świeżych dniach.

Otwarte / dalej:

- Artefakty są w `data/processed/m6-20261107-v1`: `replay-v1/windows/manifest.json`, pomiary `unity-probe-*.json` i `chronological-pilot-v1/summary.json`. Instrukcja podłączenia plików znajduje się w [opisie sceny miasta](unity/UNITY_CITY.md).

## 2026-11-07 - kalibracja i walidacja całej sieci autobusowej (M6, #24 i #25)

**Kto:** Kacper Lipiec

**Commity:** brak. Kod przebiegów `6c065567`.

Zrobione:

- Zakończono 39 pozostałych partii i zweryfikowano 116 dopasowań po 64 próby. Dla dnia 06.11 rejestr kandydujący rozstrzyga pochodzenie parametrów wszystkich 158 aktywnych linii. Zawiera 146 modeli indywidualnych. Spośród 12 linii korzystających z parametrów grupowych 10 ma mniej niż 200 dobrych przyjazdów treningowych, a 223 i 293 nie mają takich przyjazdów w migawce. Modele indywidualne obejmują 99,71% poprawnych przyjazdów treningowych w całej migawce.
- Porównano dotychczasowy rejestr 27 modeli i kandydata na pięciu zamrożonych dniach (28-30.10 oraz 03-04.11), po 10 tych samych ziaren na rejestr i dzień. Wszystkie 704 844 poprawne obserwacje przyjazdu dopasowano po kluczach. Średni błąd bezwzględny przyjazdu, liczony z jednakową wagą dni i ziaren, wzrósł z 319,4 s do 324,1 s i wzrósł na każdym z pięciu dni. Średnia z dobowych wartości 90. percentyla bezwzględnego opóźnienia wyniosła 633,4 s w obserwacjach, 452,1 s dla rejestru bazowego i 418,6 s dla kandydata. Na czterech parach linii ze wspólnych odcinków średnia bezwzględna różnica względem obserwowanej korelacji wzrosła z 0,519 do 0,541. To porównanie w czasie, osobne od historycznej walidacji przestrzennej leave-line-out.
- Wyeksportowano dla 06.11 439 020 przyjazdów i odjazdów z modelu używanego w kalibracji oraz replay demonstracyjny z 1 376 610 próbkami pozycji, 572 blokami pojazdów, 158 widocznymi liniami i 10 292 przyjętymi kursami.

Decyzje:

- Dotychczasowy rejestr pozostaje punktem odniesienia. Rozszerzony rejestr zapisano jako kandydata, ponieważ poza treningiem nie poprawił średniego błędu i mocniej zaniżył duże opóźnienia. Do ewentualnego wyboru następnego wariantu potrzebne będą kolejne dni odłożone do oceny.
- W przebiegu bazowym doby 06.11 starszy wariant DES zapisał 3 828 kursów z przyjazdem przed odjazdem z poprzedniego przystanku. Do animacji użyto istniejącego wariantu chronologicznego z minimum 1 s jazdy na odcinku, krokiem próbkowania do 90 s i uproszczeniem geometrii z tolerancją 10 m. Parametry replayu pochodzą z kalibracji starszego wariantu. Metryki walidacji dotyczą starszego wariantu.

Sprawdzone:

- Przeszło 269 testów walidacji i eksportu. Zweryfikowano manifesty rejestrów, zgodność zamrożonych obserwacji i GTFS oraz skróty plików replayu. Replay nie odrzucił kursów, a na 36 przejściach pomiędzy różnymi przystankami końcowymi ukrywa pojazd w czasie przejazdu technicznego.
- Artefakty lokalne są w `data/processed/m6-20261107-v1`: `scaleout-remaining-v1/active-coverage.csv` i `registry/snapshot.json`, `evaluation-v1/summary.json` i tabele po dniach, liniach oraz ziarnach, `replay-v1/city-m6-replay.meta.json` i warstwa zdarzeń przystankowych. [Odtworzenie i wznowienie](results/WYNIKI_M6.md#odtworzenie).

Otwarte / dalej:

- Osobny eksperyment z kalibracją wariantu chronologicznego w skali miasta i pomiar odtwarzania paczki w Unity. Eksport JSONL ma około 524 MiB.

## 2026-11-07 - pierwsza partia kalibracji całej sieci (M6, #24)

**Kto:** Kacper Lipiec

**Commity:** brak. Kod przebiegu `6c065567`.

Zrobione:

- Zapisano protokół oceny z dniami 28-30.10 i 03-04.11 oraz skrótami plików obserwacji i rozkładów. Dzień 06.11 służy do porównania diagnostycznego, a kalibrację oparto na zamrożonych dniach 05, 07, 09, 12 i 13.10.
- Ukończono po 64 próby dla linii 195, 513 i 301. Nowy rejestr kandydujący zawiera 30 modeli indywidualnych. Wśród 158 aktywnych linii z 06.11 pozostało 116 linii spełniających próg, 10 poniżej progu i 2 bez dobrych przyjazdów w migawce treningowej.

Decyzje:

- Pierwszą partię wybrano według liczby poprawnych przyjazdów treningowych wśród aktywnych linii na parametrach grupowych. Pokrycie przyjazdów treningowych modelami indywidualnymi wzrosło z 50,36% do 54,11%.

Sprawdzone:

- Zweryfikowano manifest raportu, rejestru i zgodność skrótów wszystkich dotychczasowych modeli. Wartość funkcji celu na danych treningowych spadła względem parametrów grupowych na każdej z trzech linii. Przeszło 38 testów kolejki i rejestru.
- Ponowny przebieg diagnostyczny SimPy dla 06.11 z nowym rejestrem zachował te same 158 linii, 10 292 kursy i 219 510 zdarzeń. Przy tym samym ziarnie zmieniły się opóźnienia 7 895 zdarzeń na trzech dopasowanych liniach.
- Wyniki lokalne są w `data/processed/m6-20261107-v1/scaleout-batch-01`. Polecenie odtworzenia partii: `uv run calibrate-batch --snapshot data/processed/validation/m4-scaleout-support-v1 --registry data/processed/validation/m4-scaleout-v2/registries/batch-017 --routes 195 513 301 --output <nowy-katalog>`.

Otwarte / dalej:

- #24: kolejne partie dla 116 linii. #25: porównanie z rejestrem bazowym na zamrożonych dniach oceny i eksport do wizualizacji.

## 2026-11-07 - pełna doba bazowa DES całej sieci autobusowej (M6, #25)

**Kto:** Kacper Lipiec

**Commity:** brak; kod przebiegu `6c065567`.

Zrobione:

- Przeliczono obserwacje z nowej dostawy do 07.11 godz. 20:42 w osobnym katalogu `data/processed/m6-20261107-v1` (manifest `5f5acf3f0d1ea37d`). Zapisano zdarzenia DES, metadane i tabelę pokrycia dla wszystkich aktywnych linii z 06.11.

Decyzje:

- Użyto najnowszego kompletnego dnia roboczego, 06.11. Dzień 05.11 odpadł przez przerwy w rejestracji, a 07.11 ze względu na niepełną dobę. Przebieg diagnostyczny używa dotychczasowego rejestru `m4-scaleout-v2/registries/batch-017` i jednego seedu.

Sprawdzone:

- SimPy objął 158 linii, 10 292 kursy, 219 510 zdarzeń i 391 przejść kursów między liniami. Każdy kurs i każdy zaplanowany postój pojawił się w wyniku. Własne parametry miało 27 linii, grupowe 131. Wszystkie 143 777 dobrych obserwacji przyjazdu dopasowano po kluczach do symulacji. Mediana bezwzględnego opóźnienia na dopasowanych obserwacjach wyniosła 114 s w danych i 138,6 s w DES. Przeszły 34 testy dotyczące rejestru dni, sieci, przebiegu i pokrycia.
- [Odtworzenie na lokalnej migawce](results/WYNIKI_M6.md#odtworzenie). Wynik i skróty wejść są w `data/processed/m6-20261107-v1/2026-11-06_city_simpy_s0/run.json`. Powtórne uruchomienie wymaga pustego katalogu wynikowego.

Otwarte / dalej:

- #24: partie kalibracji i jawny status linii z parametrami grupowymi. Wśród linii grupowych 119 ma co najmniej 200 dobrych przyjazdów w dotychczasowej zamrożonej migawce treningowej. #25: walidacja na odłożonych dniach, korelacje na wspólnych odcinkach i eksport do wizualizacji.

## 2026-10-29 - przewodnik matematyczny projektu od podstaw

**Kto:** Kacper Lipiec

**Commity:** dodatek dokumentacyjny w PR M6. Baza opisu `6c065567`.

Zrobione:

- Dodano [Matematykę projektu](model/MATEMATYKA_PROJEKTU.md): 35 rozdziałów z podstawami statystyki, rekonstrukcją danych, modelem opóźnień, chronologią, pętlami, brzegami, silnikami, kalibracją, Morrisem i Sobolem, walidacją, scenariuszami oraz matematyką eksportu i Unity.
- Opisano symbole, jednostki, wyprowadzenia i przykłady liczbowe; odróżniono obserwowane zdarzenia przystankowe od przybliżenia opóźnienia w samodzielnym eksporcie GPS. Uwzględniono wyniki historyczne, kandydat 179 i niepełną walidację oraz status planowanych S4-S5.
- Dodano odnośniki w indeksach dokumentacji i oznaczono gotowy materiał pomocniczy w M7, bez zamykania zakresu raportu końcowego.

Decyzje:

- Jeden obszerny plik Markdown z odnośnikami do konkretnych funkcji, zamiast zmiany skróconego materiału dla prowadzącego. Dodatkowe wyprowadzenia oznaczono jako objaśnienia, a nie nowe zaimplementowane algorytmy.
- Zachowano historyczną tożsamość wyników M3-M5 i osobne ograniczenia nowego dopasowania 179; nie wykonywano nowych symulacji ani nie zmieniano parametrów i progów.

Sprawdzone:

- Odczyt implementacji i konfiguracji w trzech niezależnych obszarach oraz osobny przegląd matematyki modelu, celu, terenu i budynków. Dwie uwagi o indeksach przyrostu i interpretacji różnicy odstępów uwzględniono w dokumencie.
- Kontrola 224 lokalnych odnośników, w tym 162 kotwic linii kodu i źródeł oraz 35 kotwic spisu treści; 20 niezależnych kontroli rachunków przykładów, w tym SD t-Studenta, wagi celu, pętla, minimum jazdy, oczekiwanie i wyniki procentowe. Sprawdzono domknięcie zapisów matematycznych oraz białe znaki. Zmiana wyłącznie dokumentacyjna, bez ponownego uruchamiania testów obliczeń i Unity.

Otwarte / dalej:

- Materiał do uzupełniania wraz ze zmianami modelu.

## 2026-11-07 - plan, obiegi i materiał spotkaniowy pokazu Unity (#84)

**Kto:** Kacper Lipiec

**Commity:** `(feat) dodaj pokaz hipotetycznej linii w Unity`.

Zrobione:
- Eksport obu wariantów zawiera trajektorie, plan przystankowy i kolejność kursów w obiegach. Instrukcja opisuje wymagane paczki oraz odsyła do wyników podróży i kosztów.
- Uzupełniono [punkty do spotkania](materialy/PUNKTY_DO_SPOTKANIA.md) o porównanie podróży, pojazdogodziny, zrzuty i ograniczenia pokazu.

Decyzje:
- Identyfikator obiegu w CSV odpowiada pojazdowi w replayu. Zachowano czasy planowe w sekundach doby GTFS. Eksporter wymaga zgodności kodu i wersji bibliotek zapisanych w manifeście S6.

Sprawdzone:
- Odtworzono oba przebiegi. Sprawdzono SHA trajektorii i planów, kolejność w obiegach, liczbę 96 i 72 kursów oraz odpowiednio 7 i 6 obiegów. Wyliczony czas zajęcia wynosi 82,3917 oraz 69,95 pojazdogodziny dziennie. Ruff i kontrola formatowania przeszły.

Otwarte / dalej:
- Potwierdzenie warunków przejazdu i postoju pozostaje w audycie ulic.

## 2026-11-07 - zamiana kolorów w scenie nowej linii (#84)

**Kto:** Kacper Lipiec

**Commity:** `(feat) dodaj pokaz hipotetycznej linii w Unity`.

Zrobione:
- Zamieniono kolory przebiegu trasy i odcinków audytu. Zaktualizowano legendę, instrukcję i zrzuty.

Decyzje:
- Zgodnie z wyborem użytkownika pomarańczowy pokazuje przebieg trasy, a niebieski odcinki do sprawdzenia.

Sprawdzone:
- W Play potwierdzono 31 pomarańczowych i 9 niebieskich odcinków oraz zachowanie palety po zmianie podkładu.

Otwarte / dalej:
- Kontrole ulic opisane w [instrukcji sceny](unity/UNITY_S6.md).

## 2026-11-07 - rozróżnienie odcinków audytu na mapie (#84)

**Kto:** Kacper Lipiec

**Commity:** `(feat) dodaj pokaz hipotetycznej linii w Unity`.

Zrobione:
- Rozdzielono niebieski kolor przebiegu i pomarańczowy kolor odcinków do sprawdzenia. Zaktualizowano legendę i zrzuty sceny.

Decyzje:
- Oznaczenia audytu pozostają widoczne także przy nałożeniu kierunków i po wybraniu autobusu.

Sprawdzone:
- Kompilacja Unity bez błędów i ostrzeżeń. W Play potwierdzono 31 odcinków niebieskich i 9 pomarańczowych, tę samą paletę na mapie OSM i na ortofotomapie oraz widoczność oznaczeń po wybraniu autobusu.

Otwarte / dalej:
- Zakres dalszej weryfikacji ulic opisano w [instrukcji sceny](unity/UNITY_S6.md).

## 2026-11-07 - widok prezentacyjny nowej linii w Unity (#84)

**Kto:** Kacper Lipiec

**Commity:** `(feat) dodaj pokaz hipotetycznej linii w Unity`.

Zrobione:
- Zapisano scenę jako `BusReplayNowaLinia`. Napisy, przełączanie częstotliwości i panel autobusu używają nazw czytelnych dla odbiorcy prezentacji. Dopisano wyjaśnienie pomarańczowych odcinków. [Instrukcja](unity/UNITY_S6.md).

Decyzje:
- Identyfikatory przebiegów i parametry pozostają w metadanych danych replayu. Widok prezentacyjny nie pokazuje ich na ekranie.

Sprawdzone:
- Kompilacja C# w Unity, zmiana 15 → 20 → 15 min z zachowaniem pauzy i godziny, napisy po wybraniu autobusu oraz jego tablica kierunkowa. Zaktualizowano zrzuty.

Otwarte / dalej:
- Weryfikacja przejazdu i miejsca postoju zgodnie z audytem ulicznym.

## 2026-11-07 - pokaz hipotetycznej linii S6 w Unity (#84)

**Kto:** Kacper Lipiec

**Commity:** `(feat) dodaj pokaz hipotetycznej linii w Unity`.

Zrobione:
- Dodano scenę dla linii Przybyszewskiego - Miasteczko AGH - Arena z przełączaniem 15 i 20 min, umownymi słupkami, terenem miasta i oznaczeniami audytu. [Instrukcja i zrzuty](unity/UNITY_S6.md).

Decyzje:
- Odtworzono replikację 0 z 14.10.2026 i wiązkę `frequent`. Geometria v2 służy do odtwarzania pozycji, a czas przejazdu nadal pochodzi z zamrożonego S6. Wyniki #83 pozostają osobnym porównaniem pasażerskim.

Sprawdzone:
- W eksporcie zgodność z zamrożonymi statystykami i kompletność 96 oraz 72 kursów, pokrycie 15 kafelkami miasta oraz 892 testy Python i 232 testy Unity EditMode. W Play przełączono i ponownie załadowano scenariusz z zachowaniem godziny i pauzy oraz sprawdzono mapę i oznaczenia.

Otwarte / dalej:
- Oznaczenia odcinków odsyłają do otwartych spraw operacyjnych z audytu #82.

## 2026-11-07 - zamknięcie porównania pasażerskiego S6 (#83)

**Kto:** Kacper Lipiec

**Commity:** (feat) domknij porownanie czasu podrozy S83.

Zrobione:
- Zweryfikowano dojścia i zamrożono osobne grafy dla 06, 08 i 14.10. Ukończono pełne porównania dla 10, 15 i 20 min oraz zapisano raport i przykład podróży. [Wyniki](audits/S83_WYNIKI.md).

Decyzje:
- Przyjęto wspólny graf dla wariantów danej daty. Jawne przyłączenia peronów mają pierwszeństwo przed rzutem współrzędnych GTFS, żeby zachować poprawną stronę jezdni i poziom.

Sprawdzone:
- 23 328 wyników, sekwencje etapów, sparowanie, budżet i wznowienie trzech przebiegów. 892 testy oraz Ruff. [Audyt dojść](audits/S83_DOJSCIA_I_PUNKTY.md).

Otwarte / dalej:
- Recenzja wspólnego PR i pokaz Unity w #84.

## 2026-11-07 - wynik po korekcie peronów i kontrola braków (#83)

**Kto:** Kacper Lipiec

**Commity:** zmiana lokalna.

- Przeliczono 10, 15 i 20 min po korekcie peronów, w tym po rozstrzygnięciu dojścia do tunelu Politechniki. Osobno sprawdzono wpływ optymistycznych przyłączeń. Do grafu dodano cztery kolejne udokumentowane dojścia wewnątrz peronów. [Audyt dojść](audits/S83_DOJSCIA_I_PUNKTY.md).
- Przeszło 890 testów. Dla 18 zapytań na historycznych danych porównano czasy i pełne sekwencje podróży sprzed i po optymalizacji routera.

## 2026-11-07 - kontrola torów i peronów tramwajowych (#83)

**Kto:** Kacper Lipiec

**Commity:** zmiana lokalna.

- Sprawdzono 18 tramwajowych przyłączeń z pełnej siatki. Sześć punktów wsiadania przeniesiono na perony. Odłączono nierozstrzygnięty punkt Politechnika 839-04. Router ponownie używa uporządkowanej listy dojść do punktów wsiadania między zapytaniami. Przeszły 83 testy. [Audyt dojść](audits/S83_DOJSCIA_I_PUNKTY.md).

## 2026-11-07 - korekta wsiadania na peronie Areny (#83)

**Kto:** Kacper Lipiec

**Commity:** zmiana lokalna.

- Zidentyfikowano peron tramwajowy 112-01 na al. Pokoju i jego połączenie z chodnikiem. Punkt wsiadania przesunięto z GTFS na peron, żeby model nie liczył przejścia przez oś toru. Uruchomiono ponowne porównanie trzech częstotliwości. [Audyt dojść](audits/S83_DOJSCIA_I_PUNKTY.md).

## 2026-11-07 - wyniki częstotliwości na grafie próbnym (#83)

**Kto:** Kacper Lipiec

**Commity:** zmiana lokalna.

- Zestawiono wyniki pełnej siatki i budżety zajęcia pojazdów dla odstępów 10, 15 i 20 min. [Audyt dojść](audits/S83_DOJSCIA_I_PUNKTY.md).

## 2026-11-07 - wrażliwość na dojścia i częstotliwość (#83)

**Kto:** Kacper Lipiec

**Commity:** zmiana lokalna.

- Przeanalizowano 36 dodatkowych przypadków poprawy przy progu 3 m. W każdym wzrósł czas obu ofert, mocniej w bazowej. Uruchomiono przygotowanie ofert 10 i 20 min i porównanie na wspólnym grafie próbnym 5 m. [Audyt dojść](audits/S83_DOJSCIA_I_PUNKTY.md).

## 2026-11-07 - przegląd przyłączeń użytych w pełnej siatce (#83)

**Kto:** Kacper Lipiec

**Commity:** zmiana lokalna.

- Sprawdzono 68 przyłączeń z 7776 tras i wskazano 36 występujących w porównaniach z poprawą dla Studio. Przy 12 brakujących słupkach sprawdzono powiązania dróg z grafem. Uruchomiono siatkę z progiem 3 m dla automatycznych przyłączeń. [Audyt dojść](audits/S83_DOJSCIA_I_PUNKTY.md).

## 2026-11-07 - uruchomienie próbnej siatki godzin (#83)

**Kto:** Kacper Lipiec

**Commity:** zmiana lokalna.

- Dodano uruchamianie siatki pięciominutowej na grafie próbnym z podziałem na datę i wariant. Użyto grafu po dodaniu potwierdzonego dojścia przy Dworcu. [Audyt dojść](audits/S83_DOJSCIA_I_PUNKTY.md).

## 2026-11-07 - przyłączenie peronu przy Dworcu Głównym Wschód (#83)

**Kto:** Kacper Lipiec

**Commity:** zmiana lokalna.

- Na podstawie potwierdzenia użytkownika dodano dwukierunkowe dojście między słupkiem A:17840 i północnym chodnikiem w236284075. Długość modelowa wynosi 12,501 m. [Audyt dojść](audits/S83_DOJSCIA_I_PUNKTY.md).

## 2026-11-07 - kontrola geometrii przyłączeń i peronu 17840 (#83)

**Kto:** Kacper Lipiec

**Commity:** zmiana lokalna.

- Sprawdzono geometrię 35 łączników na trzech historycznych mapach i zestawiono 106 brakujących słupków według relacji. Punkt 17840 leży wewnątrz peronu 01, stanowiska 1–2. W OSM brakuje jawnego połączenia peronu z chodnikiem. [Audyt dojść](audits/S83_DOJSCIA_I_PUNKTY.md).

## 2026-11-07 - rozszerzona próba podróży do Areny (#83)

**Kto:** Kacper Lipiec

**Commity:** zmiana lokalna.

- Rozszerzono skrypt próbny na trzy daty i relacje kontrolne. Wszystkie 162 zapytania zwróciły trasy. Sprawdzono składniki czasu i zestawiono 35 przyłączeń do kontroli. Pełne porównanie czeka na odbiór grafu. [Audyt dojść](audits/S83_DOJSCIA_I_PUNKTY.md).

## 2026-11-06 - ponowienie próby po dodaniu dojść przy Studio (#83)

**Kto:** Kacper Lipiec

**Commity:** zmiana lokalna.

- Przyjęto potwierdzone przez użytkownika około 2 min dojścia do obu słupków przy Miasteczku Studenckim. Powtórzono próbę dla 06.10. Znaleziono trasę we wszystkich 18 zapytaniach i sprawdzono sumy składników czasu. [Audyt dojść](audits/S83_DOJSCIA_I_PUNKTY.md).

## 2026-11-06 - próba podróży Klub Studio - Arena (#83)

**Kto:** Kacper Lipiec

**Commity:** zmiana lokalna.

- Podłączono wejście nr 1 Areny i uruchomiono 18 zapytań dla 06.10. Próg 5 m posłużył do zbudowania próbnych przyłączeń słupków. Arena ma sześć osiągalnych słupków, a Studio zero. Wyniki wskazują na brak ciągłości dojścia od Studio.
- Przeszły 83 testy modułu journeys oraz Ruff. Do wykonania pozostaje sprawdzenie dojścia od Studio do Miasteczka Studenckiego i Kawiorów. [Audyt dojść](audits/S83_DOJSCIA_I_PUNKTY.md).

## 2026-11-06 - kandydaci przyłączeń pieszych (#83)

**Kto:** Kacper Lipiec

**Commity:** zmiana lokalna.

- Zweryfikowano komplet kafelków i pokrycie buforów dla trzech dat. Wyszukano pobliskie odcinki grafu dla słupków i sprawdzono osiągalność punktów kontrolnych. Każdego dnia 106 słupków nie ma odcinka w promieniu 30 m.
- Najbliższy odcinek dla Dworca 17840 leży na poziomie -1. Do wykonania pozostaje kontrola poziomu i łączników, a potem próbne porównanie. [Audyt dojść](audits/S83_DOJSCIA_I_PUNKTY.md).

## 2026-11-06 - ponawianie pobrania kafelków OSM (#83)

**Kto:** Kacper Lipiec

**Commity:** zmiana lokalna.

- Po przejściowym błędzie pobrania pojedynczego kafelka skrypt czeka, próbuje drugiego serwera Overpass i w razie potrzeby wraca na pierwszy. Większe partie dzieli również po przekroczeniu limitu czasu odpowiedzi.
- Sprawdzono symulację HTTP 502 i przekroczenia limitu czasu zakończoną udanym pobraniem. Wznowiono pobieranie od kafelka 61 dla 14.10. Pełny audyt tego dnia czeka na komplet odpowiedzi.

## 2026-11-06 - pobieranie partii historycznego OSM (#83)

**Kto:** Kacper Lipiec

**Commity:** (feat) dodaj wznawianie pobran OSM dla S83.

- Dodano pobieranie i scalanie kafelków z kontrolą SHA oraz podział partii po HTTP 502 lub 504. Zweryfikowano wznowienie bez sieci, odrzucenie błędnego SHA i deduplikację.
- Audyt pierwszych 8 kafelków i bazowego wycinka dla 06.10 zwrócił 119 023 węzły i 228 032 skierowane krawędzie. Zestaw dla trzech dni wymaga dalszego pobierania. [Audyt dojść](audits/S83_DOJSCIA_I_PUNKTY.md).

## 2026-11-06 - zakres uzupełnienia sieci pieszej (#83)

**Kto:** Kacper Lipiec

**Commity:** (feat) wyznacz zakres audytu pieszych dojsc.

- Dla wszystkich ofert i sześciu kierunków obliczono 1978 potencjalnych słupków. Do uzupełnienia pokrycia wskazano otoczenie 1620 słupków i wyznaczono prostokąty do pobrania OSM.
- Przesiew grupuje starty i używa dolnego ograniczenia odległości, żeby zachować możliwe przesiadki do weryfikacji. Sprawdzono przebieg na rzeczywistych ofertach oraz przypadek z dwiema przesiadkami, kierunkiem i zakazem wsiadania.
- Do wykonania pozostaje pobranie dodatkowych wycinków i weryfikacja grafu. [Audyt dojść](audits/S83_DOJSCIA_I_PUNKTY.md).

## 2026-11-06 - kontrola pokrycia i punktów dojścia (#83)

**Kto:** Kacper Lipiec
**Commity:** (docs) sprawdz pokrycie i punkty dojscia S83.

Zrobione:
- Porównano trzy wycinki historycznego OSM z rzeczywistymi ofertami. Wskazano zewnętrzny węzeł kontrolny Areny, kandydatów przy Studio i słupkach oraz konflikt poziomów przy Dworcu. [Wyniki](audits/S83_DOJSCIA_I_PUNKTY.md).

Decyzje:
- Oparcie przyłączenia o najbliższy punkt wymaga sprawdzenia strony ulicy i poziomu. Na potrzeby audytu Arena ma punkt kontrolny na zewnętrznym chodniku.

Sprawdzone:
- Ponad 3200 słupków zapisanych w każdej ofercie znajduje się poza wycinkiem. Sprawdzono identyfikatory dróg, tagi i osiągalność po istniejących krawędziach we wszystkich dniach.

Otwarte / dalej:
- Wyznaczenie potrzebnego pokrycia dla możliwych podróży, weryfikacja łączników, zamrożenie punktów i obliczenia.

## 2026-11-06 - normalizacja rzeczywistych ofert A/M/T (#83)

**Kto:** Kacper Lipiec
**Commity:** (feat) przygotuj rzeczywiste oferty A M T dla S83.

Zrobione:
- Dodano adapter zapisanych planów S6, narzędzie przygotowania i konfigurację z przypiętymi SHA źródeł. Przygotowano dziewięć ofert JSON: trzy dni i trzy warianty. Zachowano oryginalne kursy, wspólne M/T, flagi, reguły i budżet. [Audyt z wynikami](audits/S83_NORMALIZACJA_OFERT.md).
- Porównano 656506 obsług A z właściwymi archiwami: zero braków i różnic słupków/przyjazdów/odjazdów. Nie znaleziono wspólnych numerów linii A/M ani dokładnych kopii sekwencji. Dane i manifesty pozostały poza Gitem.
- Dodano kontrolę jawnych dodatkowych definicji słupków w freeze; nieudokumentowany dodatkowy słupek jest odrzucany.

Decyzje:
- Definicja 17840 jest nieobecna w A06/A08 i występuje od A12. Zachowujemy zapisany ID S6 jako jawny punkt hipotetycznej linii z metadanymi A12, bez przenoszenia późniejszych kursów do baseline. Nie zmieniamy 17840 na 01/02 i nie deklarujemy potwierdzenia operacyjnego.
- Przygotowanie ofert nie zatwierdza grafu ani punktów. Full_comparison_ready=false; nie uruchomiono siatki podróży. Wrażliwości 600/1200 s są obsługiwane przez narzędzie, ale nie zostały jeszcze wykonane.

Sprawdzone:
- uv run pytest -q: 890 passed, w tym 83 journeys. Nowe funkcje i poprawki sprawdzono testami RED/GREEN. Ruff lint src/tests/tools/journeys i kontrola formatowania zgodne.
- Wszystkie przygotowane pliki odczytano przez kontrakt konsumenta, sprawdzono zgodność z przypiętymi planami i zachowanie oryginalnej oferty między wariantami. S6 verify-s6-audit.py nadal potwierdza 40 odcinków, oba kierunki i SHA źródeł/figur/run.

Otwarte / dalej:
- Graf pieszy, punkty i przyłączenia (w tym poziomy Dworca), rzeczywisty smoke, pełna siatka i wrażliwości ofert oraz #84 na wspólnym roboczym PR #81.

## 2026-11-06 - uzupełnienie historycznych archiwów T/M (#83)

**Kto:** Kacper Lipiec
**Commity:** (docs) potwierdz historyczne archiwa T i Mobilis.

Zrobione:
- Dzięki zalogowanej historii Mobility Database pobrano T z 06.10 oraz nowsze M z 13.10 dla analizy 14.10. Zapisano publiczne URL, czas odczytu, SHA, CRC i wyniki importu poza Gitem. [Aktualny wybór źródeł](audits/S83_ZRODLA_ROZKLADOW.md).
- Zweryfikowano sześć kombinacji dzień/źródło T/M w jednolitym horyzoncie 07:00-21:00 Europe/Warsaw. Pierwszy punkt zadania 6 planu oznaczono jako wykonany; cały etap pozostaje otwarty.

Decyzje:
- M z 08.10 nie jest źródłem dla 14.10 po odnalezieniu wydania 13.10. Dostępność długiego kalendarza nie zastępuje doboru właściwej historycznej wersji.
- Manifest wyboru źródeł nie jest pełnym zamrożeniem wejść. Nie potwierdza jeszcze zgodności planów A, nakładania A/M ani kompletnego grafu pieszych. Nie pobierano tokenów konta użytkownika.

Sprawdzone:
- T06: 3710 aktywnych trip_id dnia, 3206 realizacji przecinających horyzont, 355 słupków; SHA-1 identyczny z odnalezioną wersją Transitland. M13 dla 14.10: 2590 aktywnych trip_id, 2064 realizacje w horyzoncie, 767 słupków. Oba ZIP z poprawnym CRC.
- uv run pytest tests/journeys/test_gtfs.py tests/journeys/test_inputs.py -q: 30 passed. Kod produkcyjny nie był zmieniany.

Otwarte / dalej:
- Normalizacja rzeczywistych planów A z zachowaniem flag i pochodzenia, audyt przecięcia A/M oraz przyłączenia, punkty i pokrycie grafu pieszych. Pełny wynik #83 i pokaz #84 pozostają otwarte w roboczym PR #81.

## 2026-11-06 - historyczne dane i wstępny audyt dojść pieszych (#83)

**Kto:** Kacper Lipiec
**Commity:** (feat) dodaj audyt historycznych dojsc pieszych.

Zrobione:
- Pobrano osobne historyczne OSM dla 06/08/14.10 w obszarze kampus - centrum - Arena; zapisano URL, zapytania, SHA i błędy poza Gitem. Dodano odtwarzalne narzędzia pobrania i audytu oraz moduł zachowujący topologię węzłów i zgłaszający niezamodelowane ograniczenia.
- Przygotowano i obejrzano mapę obiektów oraz wejść. Dla Areny wskazano historyczny węzeł wejścia 1. Lokalizacja ze strony Studio leży wewnątrz obrysu budynku, więc nie została zamrożona jako początek pieszego dojścia. [Audyt i komendy](audits/S83_DOJSCIA_I_PUNKTY.md).
- Odnaleziono konkretną wersję tramwajową z 06.10 w publicznych metadanych Transitland; ZIP nadal wymaga dostępu archiwalnego. Zapisano [stan źródeł](audits/S83_ZRODLA_ROZKLADOW.md).

Decyzje:
- Kandydacki graf pozostaje routing_ready=false. Nie łączymy geometrii przez samo przecięcie ani wejść/przystanków z najbliższym węzłem. Bariery, wejścia i windy wymagają kontroli; rozcięty graf nie może udawać prawidłowego braku komunikacji.
- Nie traktujemy wycinka korytarza jako pełnego pokrycia dwugodzinnych podróży. Nie uruchamiamy pełnego porównania ani nie zamykamy #83. Dostęp do archiwów nie oznacza zgody na rejestrację, zakup lub wiadomości do dostawców; takich działań nie wykonano.

Sprawdzone:
- uv run pytest -q: 875 passed, w tym 68 testów journeys. Nowe 5 testów audytu sprawdza przecięcia bez wspólnego węzła, bariery, dostęp pieszy, kierunek, geometrię i sprzeczne współrzędne. Przed wdrożeniem testy nie mogły zaimportować brakującego modułu; po wdrożeniu przeszły.
- Ruff lint src/tests/tools/journeys oraz format src/tests/journeys/tools/journeys: zgodne. Trzy rzeczywiste snapshoty przeszły audyt; źródłowe OSM, pełne JSON audytów i HTML archiwów pozostały poza Gitem.

Otwarte / dalej:
- Pobranie T06, potwierdzenie wersji GTFS, rzeczywisty punkt przed wejściem Studio, przyłączenia słupków, kontrola obszarów/chodników/barier i pokrycie poza bbox. Zadania 6-7 planu pozostają otwarte; PR #81 nadal roboczy.

## 2026-11-06 - kontrole poprawności i stan danych porównania podróży (#83)

**Kto:** Kacper Lipiec
**Commity:** f4c6bd99, 859f9dc1, 04a5add2, 05c8bbb9, c766b9b2; poprawki: (fix) zabezpiecz pochodzenie i ograniczenia podrozy S83.

Zrobione:
- Domknięto pięć uwag z niezależnego przeglądu części programowej: przypięty snapshot planów, zachowanie źródłowych reguł przesiadek, flagi obsługi oryginalnych kursów i dawców, ścisłe kalendarze oraz remis ścieżek po wspólnym oczekiwaniu. Dodano dodatni test pełnego kontraktu na małych danych syntetycznych oraz regresje błędnych wejść.
- Odnaleziono historyczne archiwa Mobilis, zapisano ich URL/SHA i wyniki importu w [audycie źródeł](audits/S83_ZRODLA_ROZKLADOW.md). Uzupełniono [instrukcję](experiments/S83_URUCHOMIENIE.md) o snapshot, lineage i politykę nowej linii.

Decyzje:
- Sam run.json nie dowodzi pochodzenia planów; każdy plan i lineage muszą zgadzać się z przypiętym snapshotem S6. Nowa hipotetyczna linia jawnie definiuje obsługę przystanków, natomiast wzmocnienia dziedziczą ograniczenia dawców.
- Nie zamykamy #83 ani nie oznaczamy PR #81 jako gotowego. Pokrycie dnia przez kalendarz Mobilis nie zastępuje potwierdzenia właściwej historycznej wersji; brak T06 i rzeczywistych dojść blokuje pełny wynik.

Sprawdzone:
- uv run pytest -q: 870 passed, w tym 63 testy journeys. uv run ruff check src tests i uv run ruff format --check src tests/journeys: zgodne. Nie formatowano pozostałych testów.
- Syntetyczny s83-engine-smoke-v3: freeze/run/report i resume bez zmiany treści lub mtime partycji. Obejrzano oba wykresy; pokazują dane testowe, nie wynik Krakowa.
- Ponowny import rzeczywistych T/M po kontroli kalendarzy. Skrypt verify-s6-audit.py potwierdził 40 odcinków, oba kierunki, liczniki terminali, SHA źródeł/figur oraz niezmieniony run S6.

Otwarte / dalej:
- Plan zadanie 6: T obejmujący 06.10, wybór historycznych wersji, normalizacja rzeczywistych planów i flag, punkty oraz audyt grafu pieszych. Zadanie 7: pełna siatka i wrażliwości ofert dopiero po komplecie wejść. #84 pozostaje osobnym dalszym etapem na wspólnym branchu.

## 2026-11-05 - raport i CLI porównania podróży (#83)

**Kto:** Kacper Lipiec
**Commity:** commit (feat) dodaj raport czasu podrozy S83.

Zrobione:
- Compare-journeys freeze/run/report, sparowane liczniki osiągalności, różnice czasów i przesiadek, samodzielne wykresy czasu i składników z CSV oraz SHA. [Instrukcja i kontrakt wejść](experiments/S83_URUCHOMIENIE.md).

Decyzje:
- Składniki czasu porównujemy na wspólnie osiągalnym zbiorze trzech ofert. Braki nie dostają zer. Tolerancja remisu jest zamrożona, zamiast odczytywana z późniejszej konfiguracji. Wykresy smoke są jawnie syntetyczne. Etykiety frequent/139/124 w S6 dotyczą opóźnień DES i współdzielą plan, więc nie tworzą trzech różnych wyników analizy planowej; wrażliwość ofert dotyczy 10/20 min.

Sprawdzone:
- RED/GREEN, 53 testy pakietu obejmują także raport i CLI, osiągalność jedno/obustronną, remisy, sekundy/minuty, sumy składników, integralność raportu i jawne smoke. Syntetyczne przebiegi CLI w data/processed/scenarios/s83-engine-smoke-v1 i v2; wykresy obejrzano. To testy techniczne, nie wyniki dla Krakowa.

Otwarte / dalej:
- Uzupełnienie T dla 06.10, przygotowanie właściwych połączeń pieszych i źródłowych planów przed pełnym porównaniem. Archiwa Mobilis odnalezione i pobrane, weryfikacja źródeł opisana w następnym wpisie.

## 2026-11-05 - zamrożenie i sparowane porównanie podróży (#83)

**Kto:** Kacper Lipiec
**Commity:** commit (feat) dodaj zamrozenie i sparowane porownanie podrozy.

Zrobione:
- Dodano jawny format pośredni, freeze_inputs/validate_inputs, query_grid i run_comparison z partycjami Parquet, SHA źródeł/kodu/konfiguracji i wznowieniem bez nadpisywania zgodnych plików.

Decyzje:
- Pełny tryb wymaga trzech dni, sześciu relacji, potwierdzonych A/M/T i audytów. Warianty muszą zachować identyczne oryginalne kursy, słupki i reguły. A dnia D jest weryfikowane względem zapisanych planów S6, wcześniejsze daty usług pozostają zgodne z GTFS. Jawny smoke nie jest wynikiem pełnym. Warstwa przygotowania rzeczywistych danych pozostaje do wykonania po ich uzupełnieniu.

Sprawdzone:
- RED/GREEN: 44 testy pakietu, w tym brak operatora/dnia, zmieniona oferta i słupek, błędny SHA, rozdział czasu lokalnego przy DST, 2592 unikalne zapytania, zgodność składników, przekroczony budżet bez dostrajania oraz zachowanie bajtów i mtime wyników przy resume. Polecenie: uv run pytest tests/journeys -q.

Otwarte / dalej:
- Raport/CLI, pozyskanie archiwów i rzeczywistego grafu, przygotowanie kompletnych wejść; bez pełnych wyników pasażerskich.

## 2026-11-05 - wyszukiwanie planowych podróży z przesiadkami (#83)

**Kto:** Kacper Lipiec
**Commity:** commit (feat) dodaj planowe wyszukiwanie podrozy z przesiadkami.

Zrobione:
- JourneyRouter i earliest_journey zachowują niedominowane etykiety czasu, marszu i przejazdów oraz tożsamość poprzedniego kursu, gdy wymaga tego reguła. Wynik ma pełne składniki walk/wait/ride i jawny brak połączenia.

Decyzje:
- Indeks odjazdów i pamięć dojść są wielokrotnego użytku. Reguły przesiadek dziedziczą się ze stacji nadrzędnej, bez tworzenia dojścia; zgodnie z GTFS wybierana jest najbardziej swoista reguła, a równorzędna niejednoznaczność daje błąd. Nie wnioskujemy pozostania w pojeździe z block_id.

Sprawdzone:
- RED/GREEN, 29 testów pakietu: granica bufora i spóźnienie 1 s, maksimum przejazdów, zakazy pickup/dropoff/transfer, minima i swoistość reguł, rodzic stacji, późniejsze etykiety z mniejszym marszem lub liczbą przesiadek, niezależny przegląd małej sieci, remisy i suma składników. Polecenie: uv run pytest tests/journeys -q.

Otwarte / dalej:
- Zamrożenie wejść, runner i raport; brak realnego grafu i części archiwów blokuje pełny wynik dla Krakowa.

## 2026-11-05 - jawny graf dojść i limity podróży (#83)

**Kto:** Kacper Lipiec
**Commity:** commit (feat) dodaj kontrolowane dojscia do porownania podrozy.

Zrobione:
- Dodano WalkingNetwork, WalkLink i Limits oraz parametry journeys.limits w configs/config.yaml, bez zmiany istniejących ustawień.

Decyzje:
- Graf jest skierowany i nie tworzy krawędzi na podstawie nazwy lub odległości przestrzennej. Węzły o różnych poziomach łączą się wyłącznie przez jawne dojście; brak węzła jest błędem wejścia.

Sprawdzone:
- RED/GREEN, 8 testów dojść: limity, kierunek, brak teleportacji, ujemne/NaN/inf długości, cykl zerowy i krótsza trasa pośrednia. Polecenie: uv run pytest tests/journeys/test_walking.py -q. Parametry konfiguracji zgodne z zaakceptowanym projektem.

Otwarte / dalej:
- Router i rzeczywisty graf pieszy; same testy grafu nie potwierdzają dojść w Krakowie.

## 2026-11-05 - importer intermodalny do porównania podróży (#83)

**Kto:** Kacper Lipiec
**Commity:** commit (feat) dodaj import rozkladow do porownania podrozy.

Zrobione:
- Użytkownik zaakceptował projekt i natywne wykonanie [planu](superpowers/plans/2026-11-05-s83-travel-times.md). Dodano odrębne kontrakty journeys i importer pojedynczej, jawnie wybranej wersji A/M/T; bez zmian starego importera lub DES.

Decyzje:
- Typ 3 w rzeczywistych archiwach wymaga jawnej polityki uzgodnienia z kierowcą, zapisywanej w metadanych. Domyślnie odrzucany, telefoniczne rezerwacje i frequencies nadal odrzucane. Czasy usług odnoszą się do lokalnego południa minus 12 h czasu rzeczywistego.

Sprawdzone:
- Cykl RED/GREEN: brak implementacji, następnie test nowej polityki, 9 nowych testów i 14 dotychczasowych kalendarzy: 23 passed. Rzeczywiste archiwa T z rozpoznania: po 3710 kursów i 355 słupków dla odpowiednio 08 i 14.10 przy jawnym allow_driver_request=True. Sprawdzono kurs poprzedniego dnia o 31:00, zmianę czasu, sekwencje 2/10, flagi i błędne dane. Polecenie: uv run pytest tests/journeys/test_gtfs.py tests/ingest/test_gtfs_versions.py -q.

Otwarte / dalej:
- Graf dojść, routing i runner; T dla 06.10 i M nadal niekompletne, brak pełnych wyników pasażerskich.

## 2026-11-05 - rozpoczęcie rozpoznania historycznych rozkładów dla #83

**Kto:** Kacper Lipiec
**Commity:** lokalne zmiany dokumentacyjne na feature/75-new-line-audit, przed commitem.

Zrobione:
- [Rozpoznanie źródeł](audits/S83_ZRODLA_ROZKLADOW.md): osiem lokalnych archiwów A, dwa pobrane historyczne T oraz lista braków do pełnego porównania podróży.

Decyzje:
- Użytkownik wybrał zachowanie 06/08/14.10 i uzupełnianie archiwów. Nie zastępujemy brakującego historycznego źródła listopadowym rozkładem. Odniesienie powinno uwzględnić również zestaw M, bez cichego pomijania części autobusów.

Sprawdzone:
- CRC obu ZIP T, typy linii (25 o route_type=900), kalendarze i wyjątki: 3710 aktywnych kursów 08.10 w wydaniu z 08.10 oraz 3710 kursów 14.10 w wydaniu pobranym 13.10. Żaden z tych plików nie daje aktywnych kursów dla 06.10.
- Metadane i SHA w data/processed/scenarios/s83-source-recon-20261105-v1; manifest SHA cc5fb8a6cdc7e52ffe0ba886e419ee1658367ed75d003ab508defc6546d37181. Bez zmian kodu produkcyjnego, DES i zamrożonych danych S6.

Otwarte / dalej:
- T dla 06.10, historyczne M i dojścia piesze pozostają otwarte; próba adresu archiwum 06.10 zwróciła 403. Użytkownik wybrał trzy relacje w obu kierunkach. [Projekt protokołu](superpowers/specs/2026-11-05-s83-travel-times-design.md) jest po przeglądzie wykonawczym, do akceptacji przed implementacją; uzupełniono etykiety routingu, rachunek budżetu i wcześniejsze daty usług. Dane nadal nie są kompletem wejść do wyników pasażerskich.

## 2026-11-05 - wspólna gałąź rozwinięć S6 i roboczy PR #81

**Kto:** Kacper Lipiec
**Commity:** commit integrujący audyt i plan rozwinięć na feature/75-new-line-audit.

Zrobione:
- Na polecenie użytkownika przeniesiono lokalne zmiany audytu #82 i plan #83/#84 na gałąź istniejącego [PR #81](https://github.com/Kapek432/Symulacja-sieci-autobusowej-Krakowa/pull/81). Obie gałęzie wskazywały cb695e73, więc przełączenie zachowało zmiany bez scalania i bez ingerencji w inne worktree.

Decyzje:
- Nie tworzymy osobnego PR dla #82. Dalsze uzgodnione prace prowadzimy na feature/75-new-line-audit; PR #81 ma być roboczy do zakończenia całego zakresu, a następnie przygotowany do końcowego odbioru. To zastępuje wcześniejsze założenie o osobnym zakresie PR dla rozwinięć.
- Zachowujemy worktree, surowe dane poza Gitem i zamrożone wyniki bazowego S6. #83/#84 pozostają zaplanowane, bez deklarowania ich wykonania.

Sprawdzone:
- Zgodność punktu wyjścia lokalnej gałęzi i zdalnego PR, integralność źródeł i eksportów audytu, kontrole Ruff; pełne regresje przed publikacją: 807 testów przeszło.

Otwarte / dalej:
- Kontynuacja prac i rozstrzygnięć audytu oraz następnie #83/#84 na tej samej gałęzi; końcowa gotowość PR dopiero po zakończeniu uzgodnionych prac.

## 2026-11-05 - rozszerzona kontrola manewrów i postojów S6 (#82)

**Kto:** Kacper Lipiec
**Commity:** zmiany na gałęzi feature/82-s6-street-audit, przed commitem.

Zrobione:
- Uzupełniono [audyt](audits/S6_ULICE_I_TERMINALE.md), zachowano screen użytkownika z Dworzec Główny Wschód 01 oraz przygotowano skrypt odtwarzania tools/geodata/audit_s6_street_checks.py.
- Kontrola wszystkich 20 relacji via-way dla 14.10: 80 par z czterema fragmentami, z dodatkową interpretacją dwóch łańcuchów kończących się łącznikiem 217157711. Nie zidentyfikowano całego zakazanego manewru w źródłowej geometrii. Jeden brakujący członek pobrany historycznie; osobny eksport geometrii s6-street-v2-audit zawiera poprawkę ronda.
- Przeliczono obecność na przerwach w 24 zestawieniach dzień/oferta/terminal dla 06/08/14.10. Wariant co 15 min: Arena szczyt 3 i 140 min ponad poziom 2; co 20 min nadal szczyt 3 na obu końcach.

Decyzje:
- Zachowujemy historyczny kod 82. Screen wspiera lokalizację przy 01, ale bez daty ważności rozkładu nie rozstrzyga równoważności oznaczeń w październiku.
- Korekta ronda jest osobnym rekomendowanym eksportem do przeglądu, bez zmiany konfiguracji i wyników S6-v1. Obecność na terminalu nie oznacza zajęcia peronu ani znanej pojemności infrastruktury.
- Audyt dostępnych danych jest gotowy do przeglądu; nie potwierdza operacyjnej wykonalności nowej linii i nie zamyka automatycznie issue.

Sprawdzone:
- Wspólne węzły i kierunki pełnych łańcuchów from-via-to, mapa zakazów, zgodność wyników postojów w trzech dniach, zachowanie 40 odcinków i 2 kierunków. Źródła i wyniki w data/processed/scenarios/s6-street-final-20261105-v1; manifest SHA 5665563f61c305cae592651d1b9e6c7066585f94176831fb07477f3dbf96adfe. Polecenie odtwarzania w raporcie; bez nowych wyników DES.

Otwarte / dalej:
- Miejsce postoju i ewentualna obwiednia skrętu, historyczne oznaczenie Dworca oraz kompletność ograniczeń/oznakowania. Do #83/#84 przekazać jawnie wybraną wersję geometrii i ograniczenia audytu.

## 2026-11-05 - akceptacja tunelu i masy na Warszawskiej przez użytkownika (#82)

**Kto:** Kacper Lipiec
**Commity:** zmiany dokumentacyjne na gałęzi feature/82-s6-street-audit, przed commitem.

Zrobione:
- Zaktualizowano bieżący status w [audycie](audits/S6_ULICE_I_TERMINALE.md), planie i M5: tunel i masa na Warszawskiej zaakceptowane dla rozpatrywanego S6.

Decyzje:
- Podstawą jest deklaracja użytkownika, w tym osobista znajomość przejazdu tunelem. Oba punkty nie blokują dalszej pracy projektowej. Nie przypisujemy deklaracji znaczenia pomiaru skrajni ani dokumentu o wyjątku od ograniczenia masy.

Sprawdzone:
- Zgodność statusu w raporcie, planie i kamieniu milowym; bez zmian danych i wyników symulacji.

Otwarte / dalej:
- Konflikt słupka 82/02, przyjęcie poprawki ronda, miejsce postoju i pełna kontrola ograniczeń pozostają otwarte.

## 2026-11-05 - dodatkowa weryfikacja źródeł ulicznych S6 (#82)

**Kto:** Kacper Lipiec
**Commity:** zmiany na gałęzi feature/82-s6-street-audit, przed commitem.

Zrobione:
- Uzupełniono [audyt](audits/S6_ULICE_I_TERMINALE.md) o oficjalną trasę 124 przez tunel od 26.09.2026 i kontrolę wspólnych węzłów oraz kierunków kandydata poprawy ronda.
- Wykryto konflikt przy Dworcu: komunikat MPK wskazuje 02 w obu kierunkach, a zamrożony GTFS powrotu używa 461-82. Lokalizacja 82 jest zgodna z inwentaryzacją 01, bez pozycji 82 w odczycie ZTP. Nie podmieniono przystanku.

Decyzje:
- Potwierdzenie trasy istniejącej 124 nie zastępuje liczbowej skrajni ani dopuszczenia taboru nowej usługi. Komunikat o rondzie z 2025 traktujemy historycznie, bez przenoszenia organizacji budowlanej na 2026.
- Ponowny odczyt kompletu relacji OSM na 06.10 nie powiódł się (502 i timeout serwera lustrzanego); zachowano metadane błędów i dotychczasowy zakres niepewności.

Sprawdzone:
- Łączność czterech dróg korekty ronda i zgodność kierunków łuków z OSM 14.10; brak dotykających ich relacji restriction w zachowanym bbox. Kontrola lokalna nie jest pełnym audytem wszystkich ograniczeń S6.
- ZTP: osiem pozycji Dworca, zgodność 461-02 z GTFS w 0,52 m; punkt GTFS 461-82 leży 0,20 m od ZTP 461-01. Odległości od powrotnego kształtu: odpowiednio 15,68 i 41,39 m. Zachowano odpowiedzi i skrypty w data/processed/scenarios/s6-street-followup-20261105-v1; manifest SHA c7f72705f1b5c9df555b33d834010858c6f23ed767c71ba260acfb912f8d0c29.

Otwarte / dalej:
- Wyjaśnienie słupka 82 w okresie S6, skrajnia i profil taboru, zakres ograniczenia masy, pojemność postoju, pełne ograniczenia i komplet historycznych relacji. Bez nowych obliczeń DES i bez zmiany S6-v1.

## 2026-11-05 - audyt ulic i terminali hipotetycznej linii S6 (#82)

**Kto:** Kacper Lipiec
**Commity:** zmiany na gałęzi feature/82-s6-street-audit, przed commitem.

Zrobione:
- [Raport audytu](audits/S6_ULICE_I_TERMINALE.md), dwie mapy oraz lokalny zestaw źródeł i geometrii: 2 kierunki, 21 przystanków na kierunek i 40 odcinków. Historyczny OSM 14.10.2026 zestawiono z GTFS i inwentaryzacją ZTP odczytaną 05.11.2026.
- Rozpoznano konflikt kształtu GTFS z kierunkiem małego ronda Pilotów/Ułanów. Osobny kandydat korekty odcinka 8296-7503 dodaje 23,42 m i zachowuje końce odcinka; nie zastosowano go do zamrożonego S6.

Decyzje:
- Audyt danych nie stanowi zatwierdzenia przejezdności ani uruchomienia. Braki obejmują pojemność postoju, profil taboru, skrajnię tunelu, zakres ograniczenia masy i pełne rozstrzygnięcie relacji wieloodcinkowych. Dla 06.10 dostępna jest kontrola wskazanych identyfikatorów, bez kompletności historycznego wycinka.
- Zachowano źródłowe geometrie i osobną propozycję korekty, aby #83 i #84 korzystały z jawnie oznaczonej wersji trasy. Nie zmieniono kodu produkcyjnego ani wyników eksperymentu.

Sprawdzone:
- Ponownie obliczono planową obecność na przerwach między kursami dla 06/08/14.10: Arena szczyt 3 pojazdy łącznie wobec 2 w baseline, Przybyszewskiego 2 wobec 2. To obecność w rejonie terminalu, nie liczba zajętych peronów.
- Zweryfikowano sekwencje 40 odcinków, 2 kierunki, niezmienione końce jedynej proponowanej korekty i SHA run.json S6 f268192dc236401275117a39b6bff73c0cbad3ad7ad07f566cbd5e110e524b21. Mapy obejrzano; nie uruchamiano ponownie DES ani pełnych testów dla zmian dokumentacyjnych.
- Artefakt poza Gitem: data/processed/scenarios/s6-street-recon-20261105-v1; manifest-sha256.json SHA a2b43cfdcc7f28cd3d791ec77694298d3279c8bdab7a7a2efa470fecc9ec0473. Lokalna kontrola: `uv run python data/processed/scenarios/s6-street-recon-20261105-v1/verify-s6-audit.py` z katalogu repozytorium.

Otwarte / dalej:
- #82: ustalenia danych zapisane, potwierdzenia operacyjne pozostają otwarte. #83 wymaga osobnego protokołu porównania podróży i źródeł tramwajowych; #84 powinno pokazać jawnie hipotetyczny przebieg z ograniczeniami audytu.

## 2026-11-05 - rozszerzenie zakresu S6 o podróże, ulice i Unity

**Kto:** Kacper Lipiec
**Commity:** zmiany dokumentacyjne na gałęzi feature/s6-extensions-plan, przed commitem.

Zrobione:
- Na polecenie użytkownika dodano wszystkie trzy rozwinięcia do planu i utworzono osobne issues: #82 audyt ulic i terminali, #83 porównanie czasu podróży, #84 pokaz hipotetycznej linii w Unity. Zadania przypisane do Kapek432, bez terminów. [Zakres i zależności](experiments/S6_ROZWINIECIA.md).

Decyzje:
- Użytkownik wybrał czas podróży bez modelu liczby pasażerów i zapełnienia. Porównanie obejmie te same punkty i pory, autobusy, tramwaje, dojścia i przesiadki; szczegółowy protokół powstanie przed implementacją i wynikami.
- Zachowujemy bazowe S6 i zakres PR #81. Najpierw rozpoznanie danych oraz ulic, potem porównanie podróży i pokaz tej samej geometrii. Rozwinięcia są otwarte, a nie wykonane.

Sprawdzone:
- W lokalnym GTFS_KRK_A_20261012_123022.zip tabela routes.txt zawiera 162 wpisy route_type=3. To archiwum nie zapewnia tramwajowego odniesienia. Loader Unity ma już metadane model_variant, scenario_pair_id i scenario_name.
- Otwarte issues sprawdzono przed utworzeniem nowych; powiązano zakres z #75, PR #81 oraz zadaniami #36/#41. Nie zmieniono kodu produkcyjnego, danych ani wyników i nie uruchamiano nowych symulacji.

Otwarte / dalej:
- Wykonać #82 oraz audyt dostępności historycznych rozkładów tramwajów w #83, następnie uzgodnić szczegółowy projekt implementacji. Dokumentacja pozostaje robocza na osobnej gałęzi, bez zmiany PR #81.

## 2026-11-05 - przygotowanie S6 do PR

**Kto:** Kacper Lipiec
**Commity:** `2e273f3d` - implementacja i testy; `f79de28f` - wyniki i dokumentacja; `75aec24a` - scalenie aktualnego main.

**PR:** [#81](https://github.com/Kapek432/Symulacja-sieci-autobusowej-Krakowa/pull/81) do main, powiązany z #75.

Zrobione:
- Na polecenie użytkownika przygotowano publikację S6 na gałęzi feature/75-new-line-audit. Scalono main po PR #80, zachowując syntezę M5 i komplet wpisów oraz wyników S6.

Decyzje:
- PR obejmuje #75, porównanie trzech ofert i pełny eksperyment z wrażliwością. Dane lokalne i duże artefakty pozostają poza Gitem. Scalenie main zmienia dokumentację, a kod i konfiguracja pozostają zgodne z SHA pełnego eksperymentu.

Sprawdzone:
- 807 testów, lint i formatowanie; zgodny smoke/full i wznowienie zachowujące 580 plików opisano w [wynikach S6](results/M5_S6_NOWA_LINIA.md). Przed wypchnięciem ponowiono kontrole na scalonym drzewie.

Otwarte / dalej:
- PR #81 otwarty do main; branch wypchnięty, 807 testów zaliczonych po scaleniu main. Decyzja o scaleniu PR pozostaje po stronie użytkownika.

## 2026-11-05 - implementacja i kontrole S6

**Kto:** Kacper Lipiec
**Commity:** `2e273f3d` - implementacja, konfiguracja, protokół i testy S6.

Zrobione:
- Wdrożono profile dawców, rozkład nowej linii, osobną flotę, dobór kosztu wzmocnienia 139/124, wspólne losowania, metryki OD, audyt/smoke/full ze wznowieniem oraz raport. [Protokół wykonawczy](experiments/M5_S6_PROTOKOL.md) i [plan](superpowers/plans/2026-11-05-s6-agh-arena.md).
- Niezależny przegląd wskazał cztery istotne braki; wszystkie odtworzono testami przed poprawieniem: zgodność JSON bramki full, obrót z postojem początkowym, zrealizowane czasy przejazdu i pełne zestawienia raportu.

Decyzje:
- Wyszukiwanie budżetu wykonuje się na podzbiorze dawców, a wybrany plan jest dopisywany do pełnego baseline. Koszt zależy wyłącznie od oddzielnych bloków dodatków, więc ograniczenie kopii oryginalnej sieci nie zmienia celu.
- Profile postoju wybieramy według przyjazdu, jazdy według planowego odjazdu. Bank losowań ma jawny słownik krawędzi, aby nowe segmenty nie przesuwały oryginalnego pola u. Nie deklarujemy legalności uruchomienia rzeczywistej linii.

Sprawdzone:
- Pełny zestaw po poprawkach i dodatkowej regresji bramki full: 807 testów zaliczonych; lint i format sprawdzone.
- Audyt s6-plan-audit-v2: wariant co 15 min daje 96 kursów, 7 bloków i 82,3917 dodatkowych zajętych pojazdogodzin/dzień. Wzmocnienie 139/124 ma 69 kursów, 9 bloków i 82,8583 h; rozbieżność około 0,5664%. Wszystkie 9 planów wzmocnienia w tolerancji 5%.
- Pierwszy smoke s6-smoke-v1 ukończył trzy dni; maksymalna różnica oryginalnych trajektorii 0 s. Po poprawkach przeglądu s6-smoke-v2 ukończył trzy dni z różnicą 0 s; ukończono zgodny full s6-full-v1 i raport. Podstawowa oferta co 15 min daje W około 7,750 / 7,559 min na pełnej relacji, przy braku bezpośrednich odjazdów baseline w badanym zbiorze. Cztery wspólne podrelacje mają większe oszacowane redukcje W niż wzmocnienie pełnych dawców, które obsługuje także inne relacje.

Otwarte / dalej:
- Pełny eksperyment i wznowienie zakończone: 90 jednostek dzień/replikacja, 1170 logicznych realizacji, zero naruszeń chronologii i zero zmiany oryginalnych trajektorii; wszystkie 580 plików partycji bez zmiany treści i mtime. [Wyniki, CI i ograniczenia](results/M5_S6_NOWA_LINIA.md). Użytkownik zlecił commit, push i PR do main. Kod i wyniki są gotowe do przeglądu; #75 zostanie powiązane z PR.

## 2026-11-05 - wybór terminalu i projekt nowej linii (S6)

**Kto:** Kacper Lipiec
**Commity:** `2e273f3d` - implementacja przyjętego projektu; dokumentacja i wyniki na gałęzi feature/75-new-line-audit.

Zrobione:
- Zapisano wybór użytkownika Przybyszewskiego - Miasteczko AGH - Arena i [projekt eksperymentu](superpowers/specs/2026-11-05-s6-agh-arena-design.md) zaakceptowany następnie przez użytkownika; uzupełniono audyt, plan, kamień milowy i punkty do dokumentu.

Decyzje:
- Start na historycznym terminalu 139 zamiast przelotowych słupków Bronowic. Dwa kierunki po 21 przystanków z fragmentów 139/124. Godziny, odstępy i modele zostały zaakceptowane przez użytkownika wraz z projektem.

Sprawdzone:
- Odczyt lokalnego audytu s6-przybyszewskiego-audit-20261105-v1: 6595 dobrych par / 8089 planowych, 40/40 pozycji z niezerowym wsparciem. short-plan-times.csv: 24 kompletne i 12 niekompletnych komórek, kompletne zakresy 40-42 / 37-39 min. Nie wykonano DES ani nowych fitów.

Otwarte / dalej:
- Użytkownik zaakceptował projekt 05.11.2026; zapisano [plan implementacji](superpowers/plans/2026-11-05-s6-agh-arena.md) do przeglądu. Dalej implementacja, smoke i zamrożenie przed pełnym porównaniem. #75 pozostaje otwarte.

## 2026-11-05 - audyt linii przez Miasteczko AGH i Arenę (S6, #75)

**Kto:** Kacper Lipiec

**Commity:** `2e273f3d` - późniejsza implementacja S6; audyt i jego ślad na gałęzi feature/75-new-line-audit, baza rozpoznania main e7b3eb0a. Synteza M5 została dostarczona osobno w PR #80.

Zrobione:

- Wykonano uzgodniony audyt wariantu Bronowice Małe-Miasteczko AGH-Arena i przedłużenia do Czyżyn Dworca. [Pełny audyt](audits/S6_MIASTECZKO_ARENA.md), schemat przystanków, aktualizacja planu, checklisty S6 i zbioru punktów.
- Sprawdzono połączenie fragmentów dawców 199/124 na tych samych słupkach Placu Inwalidów i osobne przebiegi obu kierunków. Wariant do Areny ma 24/26 przystanków; planowy szacunek na kompletnych komórkach wynosi 48-50/45-47 min, bez prognozy rzeczywistego czasu jazdy.
- Odczytano pięć dni calib przez kanoniczne normalize i sprawdzono dobry odjazd oraz przyjazd bezpośredniego następnego przystanku. Dla 48 pozycji krawędzi: 7539 dobrych par na 9784 planowe przejazdy; 47 pozycji z dodatnim wsparciem.

Decyzje:

- Wariant do Areny ma lepszą podstawę do dalszego projektu. Odcinek Bronowice Małe-Zarzecze dawcy 199 ma 0 dobrych par na 215 planowych przejazdów, a dodatkowa linia 164 daje tylko jedną parę. Dwie krawędzie powrotu 124 mają plan w jednym dniu calib i brak w 06/08.10; braki pozostają jawne zamiast imputacji zerem.
- Przedłużenie do Czyżyn wymaga wyboru stanowisk przy Arenie oraz dziennego wsparcia. Pełny historyczny słownik nazw daje około 8 min wag grafu w obu kierunkach, ale kluczowe krawędzie pochodzą tylko z nocnej 662 i innych słupków niż terminal wariantu A. Nie dopisano ich jako gotowego dziennego rozkładu.
- Najkrótszy graf był diagnostyką, nie gotową trasą uliczną. Wstępny słownik Unity zastąpiono pełnym stops.parquet właściwej migawki. Rejestr ma modele 199/124, ale brak własnej kalibracji nowej linii i reguła przeniesienia parametrów pozostają do projektu.

Sprawdzone:

- Integralność migawki sieci i rejestru, 48 skierowanych krawędzi dawców, zgodność punktów zszycia, liczebności pokrycia i źródła grafiki. 24 kompletne komórki czasu; 12 niekompletnych zachowano z NaN i liczbą brakujących krawędzi. 12 lokalnych odnośników poprawnych, akapity bez fizycznego zawijania, git diff --check bez uwag.
- Lokalny katalog data/processed/scenarios/s6-route-audit-20261105-v1 zawiera skrypty, wyniki, źródłowe SHA, logi i checks.json. Schemat położeń przystanków sprawdzono wizualnie; nie jest zweryfikowanym przebiegiem po ulicach. Nie zmieniono kodu produkcyjnego, nie wykonywano fitu, DES ani regresji symulacji.

Otwarte / dalej:

- #75 pozostaje otwarte. Przed implementacją przyjąć dokładny przebieg, terminale i przejazdy, dni i kontekst modelu, obsługę braków oraz budżet. Porównanie wymaga obecnej oferty, nowej linii i wzmocnienia istniejących połączeń, z kontrolą przebudowy i jawnymi zasobami. Audyt nie jest wynikiem poprawy oferty ani prognozą popytu.

## 2026-11-05 - synteza efektów i kosztów M5

**Kto:** Kacper Lipiec

**Commity:** `b2f8a0f6` - synteza efektów, kosztów i ograniczeń oraz aktualizacja planu i zbioru punktów; gałąź feature/m5-synthesis, baza main e7b3eb0a po scaleniu PR #79.

Zrobione:

- Dodano [syntezę M5](results/M5_SYNTEZA.md): reset na pętli, rezerwa, częstotliwość, holding i priorytet, z kosztami, CI, źródłami i granicami porównań. Rozdzielono historyczne S1-S3, nowsze warianty chronologiczne i odrębne reference/candidate.
- Uzupełniono [zbiór punktów do późniejszego materiału](materialy/PUNKTY_DO_SPOTKANIA.md) o kompromisy efekt-koszt, bez ustalania agendy lub terminu wystąpienia. Zaktualizowano plan i oznaczono wykonaną część opisową narracji M5.
- Zapisano wymagania przenoszone do eksperymentu nowej linii: wspólny kontekst, własny baseline i kontrola przebudowy, wykonalne obiegi, porównywalny budżet, jawne przeniesienie parametrów i ograniczenie wniosków bez popytu.

Decyzje:

- Nie wybrano jednej najlepszej interwencji z odrębnych modeli, zakresów i kosztów. Holding60 reference zmniejsza agregat sigma_e 179 opisowo o 12,44% przy +1,9647 h dodatkowego postoju pojazdów dziennie i +30,586 s mediany czasu kursu. To przykład kompromisu, nie wyznaczone optimum; procent jest ilorazem poziomów, bez osobnego CI procentowej zmiany.
- Historyczny reset 83,6% z M1 to redukcja ilorazu median opóźnień w wybranych parach, nie empiryczny efekt dodania rezerwy ani procent każdego kursu. Wyniki historycznego algebraicznego zapasu nie są promowane do wykonalnej interwencji.
- Synteza korzysta z istniejących wyników. Nie wykonano nowego fitu, symulacji, promocji lub refitu po ocenie; zakończenie narracji nie oznacza pełnej walidacji city-wide ani usunięcia ograniczeń jakości predykcji.

Sprawdzone:

- Migawki ośmiu analiz/eksperymentów oraz historyczny report.txt resetu, SHA manifestów i tabel, klucze kontrastów i zakresów; 52 wartości liczbowe syntezy sprawdzone względem wybranych rekordów, 23 lokalne odnośniki z kotwicami i fizyczne akapity Markdown poprawne.
- Jednostki: sekundy/3600 dla godzin postoju, osobno godziny jazdy i zajęcie bloków; opisowe procenty z wartości bazowej i wariantu. Nie odejmowano granic odrębnych CI i nie sumowano różnych jednostek kosztu.
- Lokalny audyt w data/processed/scenarios/m5-synthesis-20261105-v1: evidence.json, checks.json, skrypty i logi. Zmiany dotyczą wyłącznie dokumentacji; nie powtarzano testów symulacji.

Otwarte / dalej:

- Publikacja syntezy zatwierdzona 05.11.2026, PR do main. S6 (#75) pozostaje do przedyskutowania i zaprojektowania: cel relacji, konkretna trasa, częstotliwość, budżet i wspólny kontekst modelu wymagają ustalenia przed uruchomieniem efektów. Pełne M6 i Unity pozostają oddzielne.

## 2026-11-04 - korekta ilustracji i zbiór punktów do materiału (M5, PR #79)

**Kto:** Kacper Lipiec

**Commity:** `cc3b5798` - scalenie main i zachowanie obu stron konfliktu dziennika; korekta prezentacji na gałęzi feature/35-m5-bunching.

Zrobione:

- Rozwiązano konflikt z main w dzienniku, zachowując wpisy toru Unity i M5. Zintegrowano zmiany PR #78.
- Usunięto numery zadań GitHuba z tytułów wykresów interakcji i kaskad, poprawiono generatory i odtworzono grafiki z zapisanych tabel. Osobny renderer i sources.json wiążą ilustracje ze źródłami, bez nadpisywania zamrożonych manifestów eksperymentów.
- Zastąpiono konspekt z czasami i tekstem do powiedzenia [zbiorem punktów](materialy/PUNKTY_DO_SPOTKANIA.md), który można rozszerzać i później wykorzystać w finalnym dokumencie na spotkanie. Poprawiono odnośniki.

Decyzje:

- Data kolejnego spotkania i zakres postępu są otwarte, więc dokument zbiera wyniki, ilustracje i ograniczenia bez ustalania kolejności lub czasu wystąpienia. Numery zadań pozostają w dokumentacji technicznej, poza tytułami ilustracji.
- Korekta dotyczy prezentacji, dlatego nie wykonuje nowego fitu ani symulacji. Historyczne wyniki, źródła i SHA pozostają zapisane; aktualna tożsamość grafik jest odrębna.

Sprawdzone:

- Po scaleniu main: 761 testów zaliczonych (101,14 s), Ruff i formatowanie produkcji, zmienionych testów oraz renderera bez uwag. Wykresy kaskad i interakcji sprawdzono wizualnie. Kontrola źródeł i SHA figur w sources.json przechodzi; odnośniki poprawne, wszystkie wpisy dziennika z main zachowane, brak znaczników konfliktu.

Otwarte / dalej:

- PR #79 pozostaje do przeglądu i scalenia. Zbiór punktów uzupełniać o kolejne zakończone zadania przed przygotowaniem finalnego materiału.


## 2026-11-04 - orientacja wiat względem lokalnej łamanej GTFS (U, #43)

**Kto:** trojancoding

**Commity:** niniejszy commit - korekta konfiguracji, referencje orientacji i dokumentacja; baza `98a0564`, PR #78.

Zrobione:

- Poprawiono `yaw_deg` sześciu punktów: 12306 193,34°, 12307 12,90°, 12940 335,53°, 12941 157,82°, 11248 161,28°, 12967 338,08°. Stare demonstracyjne 0/180° odwracały m.in. oba punkty AGH tyłem do przebiegu autobusu.
- Dopasowano długą oś szablonu do najbliższej krawędzi łamanej GTFS połączonej z przystankiem; normalną otwartej strony +X skierowano od przesuniętego modelu ku łamanej. W `orientation_reference` zapisano parę przystanków, indeks krawędzi i SHA-256 wersjonowanej sieci. [Metoda i ograniczenia](unity/UNITY_STOP_EQUIPMENT.md#przybliżona-orientacja).
- Ustawiono roboczą kamerę Play przy AGH / UR 02 od otwartej strony i zatrzymano zegar replayu. Bez zapisu sceny, restartu lub przechwytywania obrazu.

Decyzje:

- Korekta dotyczy jawnej konfiguracji sześciu punktów; nie dodaje automatycznego pozycjonowania w runtime ani nie zmienia liczników ZTP. Łamana GTFS jest przybliżeniem przebiegu autobusu, nie pomiarem krawędzi peronu. Nie zmieniano przesunięć i rozstawu.

Sprawdzone:

- Kontrola numeryczna sześciu konfiguracji: składowa otwartej strony wzdłuż krawędzi poniżej 0,001 długości oraz dodatni iloczyn skalarny z kierunkiem ku łamanej. Unity MCP Play: osiem wiat ma oczekiwane kąty i wektory otwartej strony; 42 części pozostają załadowane.
- `uv run pytest -q tests/viz/test_stop_equipment.py`: 19 passed. Ponowny rzeczywisty import do `/tmp/stop_models_reimport.json` i `cmp` z wersjonowaną konfiguracją: identyczne, łącznie z orientacją i referencjami. `git diff --check` dla zmienianych plików bez uwag. Zmieniono konfigurację i dokumentację, bez zmian kodu Python/C#; nie powtarzano pełnych zestawów testów.

Otwarte / dalej:

- Dokładna orientacja, położenie i rozstaw na podstawie aktualnych referencji terenowych pozostają w #43. Lokalne edycje materiałów i fontu zachowano poza commitem.

---


## 2026-11-04 - wyposażenie przystanków oparte na ZTP (U, #43)

**Kto:** trojancoding

**Commity:** `1b15f79` - importer, modele, runtime, testy i dokumentacja; niniejszy commit - dziennik i zamknięcie checklisty. Gałąź `feature/43-unity-model-variants`, PR #78.

Zrobione:

- Zastąpiono umowny podział sześciu przystanków na słupki/wiaty licznikami inwentaryzacji ZTP: 8 wiat, 10 koszy (własne i inne), 18 gablot (suma kategorii) oraz 0 ławek poza wiatami. Dodano cztery modułowe prefaby i źródło/data/hash w konfiguracji oraz na każdej części w Inspectorze.
- Importer wymaga jawnego powiązania GTFS/BusMan, sprawdza kompletność atrybutów i geometrię względem zapisanej surowej odpowiedzi, przelicza odległość oraz odrzuca użycie jednego źródła dla dwóch punktów. Próg 5 m w `configs/config.yaml`. Nieznane liczniki pozostają -1.
- Zachowano konfiguracje legacy, wspólne siatki, LOD i aktualizację wysokości każdej części. Reinit zastępuje modele; walidacja poprzedza ich usunięcie. Nowe menu odtwarza tylko wyposażenie z istniejącej palety materiałów.
- Zaktualizowano [instrukcję wyposażenia](unity/UNITY_STOP_EQUIPMENT.md), dokumentację modeli i [tor U](milestones/U_unity_mcp.md). Opis PR obejmuje końcowy zakres: autobusy, mieszana flota i wyposażenie z ZTP.

Decyzje:

- Liczby pochodzą z inwentaryzacji; geometria, rozstaw i orientacja są umowne. Wiata nie zawiera dodatkowych koszy, gablot ani słupka. Jej wewnętrzna ławka pozostaje ilustracyjna i nie jest licznikiem ławek poza wiatą. Sześć słupków z nazwą także jest ilustracyjnych.
- Nawierzchnia, krawężnik i uwaga o zielonym przystanku pozostają metadanymi. Pas dotykowy używa jawnego `tak` z ZTP; nie rozstrzygamy rozbieżności OSM. Import nie stanowi historycznej rekonstrukcji wyposażenia na 14.10.2026.

Sprawdzone:

- `uv run pytest -q`: 748 passed; `uv run ruff check src tests tools/geodata/probe_ztp_stops.py` i `uv run ruff format --check src tests/viz/test_stop_equipment.py tools/geodata/probe_ztp_stops.py`: bez uwag. Importer 19/19; cztery regresje review potwierdzono RED/GREEN (niepełne atrybuty, zmieniona geometria, fałszywa odległość, ponowne źródło).
- Unity 6000.6.6f1: 232/232 EditMode. Kontrola MCP na rzeczywistym `StreamingAssets/data/network.json`: 6 punktów, 42 części (8 wiat, 10 koszy, 18 gablot, 6 słupków), kompletne pochodzenie na każdej. Tymczasowy obiekt usunięto; bez restartu edytora, zapisu scen i przechwytywania obrazu.
- Odtworzono konfigurację komendami z instrukcji. Odczyt ZTP `2026-11-04T13:58:58.110280+00:00`, SHA-256 surowej odpowiedzi `8312b829419e76cdcbf2fb638b657b64e55606a7c704677a9ec4e545394a4e87`. Surowe dane pozostają poza Git. Hashe lokalnych `Lime.mat` i `ShelterGlass.mat` nie zmieniły się; ich edycje oraz cache fontu wyłączono z commitów.

Otwarte / dalej:

- Aktualne zdjęcia, wymiary i dokładna orientacja konstrukcji; #43 pozostaje otwarte. Nie wykonano nowych pomiarów FPS ani eksportu całego miasta. Warunki redystrybucji surowych materiałów ZTP pozostają nieustalone; publikowana jest konfiguracja i własna geometria.

---

## 2026-11-04 - audyt wyposażenia i referencji sześciu przystanków (U, #43)

**Kto:** trojancoding

**Commity:** `b9ac22d` - sonda ZTP i audyt; niniejszy commit - dziennik. Gałąź `feature/43-unity-model-variants`, PR #78, baza `95d482c`.

Zrobione:

- Znaleziono publiczną warstwę ArcGIS ZTP `Przystanki_Komunikacji_Miejskiej_w_Krakowie/FeatureServer/0` z inwentaryzacją wiat, nawierzchni, krawężników, gablot, koszy i ławek poza wiatą. Zweryfikowano sześć punktów demonstracji z eksportu GTFS oraz odpowiadające im kody BusMan w OSM.
- Dodano sondę `tools/geodata/probe_ztp_stops.py`, która zapisuje surową odpowiedź, kandydatów, odległości, URL zapytania i czas pobrania. Nie zmienia konfiguracji Unity i nie przypisuje automatycznie elementów wyposażenia.
- Zapisano [audyt z wynikami i ograniczeniami](unity/STOP_REFERENCE_AUDIT_2026-11-04.md) oraz punkt postępu w torze U. Surowe odpowiedzi, ekstrakt OSM i jeden podgląd zdjęcia pozostają poza Git w `data/processed/stop_reference_audit/2026-11-04/`.

Decyzje:

- Źródłem liczby wiat jest oficjalny atrybut `Wiata_liczba`, a OSM służy do niezależnej kontroli kodu przystanku i obecności wiaty. Nie zliczamy wszystkich pobliskich ławek i koszy jako wyposażenia danego peronu ani nie utożsamiamy obrysu peronu z obrysem wiaty.
- Wszystkie sześć punktów ma wiaty według obu źródeł, łącznie osiem według ZTP. Trzy umowne ustawienia `pole` oraz uproszczenie AGH do jednej wiaty wymagają dalszej pracy; nie zmieniono ich w ramach audytu bez wymiarów i referencji położenia konstrukcji.
- Błędy API nie oznaczają zerowego pokrycia: sonda ZTP odrzuca błędy i ucięte wyniki, a odpowiedzi Commons `cirrussearch-too-busy-error` zapisano jako nieudane zapytania. Brak tokenu Mapillary oznacza niesprawdzone zdjęcia, nie brak zdjęć.

Sprawdzone:

- Rzeczywisty odczyt: `uv run python tools/geodata/probe_ztp_stops.py --output data/processed/stop_reference_audit/2026-11-04/official_probe`. Sześć kandydatów ZTP oddalonych o 0,155-0,647 m od punktów eksportu; kolejni kandydaci co najmniej 52,86 m dalej. Kontrola sześciu kodów względem OSM i sumy ośmiu wiat przechodzi.
- OSM z istniejącego PBF Małopolski: timestamp `2026-10-19T20:21:11Z`, SHA `8b7ac51fa675e9092ccbf9d2299e28bd7f2d8c9e3956c55585b0cf14ab21395b`; lokalny eksport sieci wskazuje GTFS `GTFS_KRK_A_20261012_123022.zip`. `shelter=yes` na każdym z sześciu właściwych punktów, ale występują niezgodności tagów nawierzchni dotykowej między źródłami.
- Commons: zapytania o promieniu 150 m dla trzech par; dwa błędy zajętego wyszukiwania i 15 kandydatów dla Muzeum Narodowego przy limicie 15. Pobrano i obejrzano jeden widok ulicy autorstwa Zygmunta Puta z 06.12.2020, CC BY-SA 4.0; niewystarczający do wiernego modelu wiaty z 2026 r. ZTP podaje `hasAttachments=false`; tokeny Mapillary nie są skonfigurowane.
- `uv run ruff check src tests tools/geodata/probe_ztp_stops.py`, `uv run ruff format --check src tools/geodata/probe_ztp_stops.py` oraz `git diff --cached --check`: bez uwag. Nie zmieniano produkcyjnego Pythona ani Unity; nie powtarzano pełnych testów symulacji i nie uruchamiano edytora.

Otwarte / dalej:

- Dokładne wymiary, orientacje i pozycje poszczególnych wiat oraz aktualne zdjęcia. Najprostszy pierwszy kandydat: Muzeum Narodowe 04, jedna wiata i znany obrys platformy. AGH / UR 02 ma dwie wiaty i uwagę o zielonym przystanku.
- Metadane itemu ZTP mają puste `licenseInfo` i `accessInformation`; warunki redystrybucji pobranych materiałów trzeba ustalić przed ich publikacją. Nie publikowano danych ani zdjęć. Nie potwierdzono zgodności historycznej całego wyposażenia z datą replayu 14.10.2026.

---

## 2026-11-04 - jawne przypisania mieszanej floty i gotowa scena demonstracyjna (U, #43)

**Kto:** trojancoding

**Commity:** `6db78ee` - implementacja, testy, scena i instrukcja; niniejszy commit - dziennik. Gałąź `feature/43-unity-model-variants`, PR #78, baza `7c57bff`.

Zrobione:

- Dodano `ReplayApp.busModels` z jawnymi parami vehicle_id/prefab. `BusFleet.Init` wybiera dokładne przypisanie, następnie wspólny `busPrefab`, następnie domyślny autobus przegubowy. Oba miejsca tworzenia flot, włącznie ze zmianą scenariusza, przekazują konfigurację.
- Cała lista jest walidowana przed utworzeniem pojazdów: brak wpisu/identyfikatora/poprawnego prefabu oraz powtórzony identyfikator kończą inicjalizację czytelnym błędem. Wpisy dla pojazdów nieobecnych w aktualnej warstwie są dozwolone.
- Panel wybranego autobusu pokazuje nominalną długość modelu i opis `wariant umowny`. Dodano `BusReplayMixedFleetDemo` na próbce repozytorium: 120 i 652 jako modele standardowe, reszta jako przegubowe; kamera zaczyna w pobliżu 652 i 662, tempo ×1.
- Uzupełniono [instrukcję](unity/UNITY_MODEL_VARIANTS.md), plan i checklistę toru U.

Decyzje:

- Identyfikatory są porównywane dokładnie, bez heurystyk, prefiksów i losowania. Przypisania w demo są arbitralne i nie potwierdzają rzeczywistego typu taboru. Dane GPS i DES nie są automatycznie łączone między różnymi systemami identyfikacji.
- Dodatkowy pojazd standardowy 652 w demo dobrano do prezentacji: na początku próbki jest około 32,39 m od 662 z modelem przegubowym, podczas gdy 120 znajduje się około 702 m od najbliższego innego autobusu. Jest to wybór kadru demonstracyjnego, nie estymacja typu pojazdu.

Sprawdzone:

- Unity 6000.6.6f1, Linux: `run_tests(mode="EditMode")` przez MCP, 213/213 (job `70552d9163614b4b868c05970a75f76b`). Przed implementacją 9/9 nowych przypadków RED: brak listy przypisań i opisu modelu. Kontrole obejmują pierwszeństwo, fallback, dokładne ID, walidację, panel i zachowanie po zmianie scenariusza.
- `uv run pytest -q`: 729 passed w 82,84 s. `uv run ruff check src tests`, `uv run ruff format --check src` oraz kontrola białych znaków kodu i dokumentacji: bez uwag. Python nie był zmieniany.
- Play Mode na `obs_peak30` z 14.10.2026 o 07:30: 537 trajektorii, dwa modele 12 m i 535 modeli 18 m. Pojazd 652 ma opis 12 m, 662 ma 18 m; panel zaznaczenia zajmuje 288,86 z dostępnych 306 pikseli wysokości. Podgląd pokazuje oba modele w tym samym replayu.
- Niezależny przegląd statyczny nie znalazł błędów. Lokalne materiały Lime i ShelterGlass zachowały hashe zapisane we wcześniejszym wpisie; nie są częścią PR.

Otwarte / dalej:

- W trakcie odzyskiwania zawieszonej kompilacji użytkownik zgłosił awarię komputera. Nie potwierdzono jej przyczyny. Po ponownym uruchomieniu Unity i Codex przez użytkownika połączenie i kompilacja działały; dalsze prace wykonano bez kolejnego restartowania edytora ani uruchamiania drugiej instancji.
- Próba zrzutu przez Unity MCP po kontroli runtime wywołała wewnętrzne ostrzeżenia Unity o rekurencyjnym PlayerLoop. Zatrzymano Play i nie ponawiano przechwytywania; nie deklarujemy czystej Console dla tej operacji. Nie wykonano benchmarku FPS.
- #43 nadal obejmuje dokładniejsze przystanki i ewentualne dane o rzeczywistym taborze. Pełne eksporty city-wide nie są potrzebne do tego demo i nie były generowane. Dynamiczny cache fontu oraz tymczasowy zrzut edytora pozostają lokalne poza PR.

---

## 2026-11-04 - standardowy autobus i jawny wybór modelu replayu (U, #43, etap 1)

**Kto:** trojancoding

**Commity:** `8acad27` - implementacja, prefaby, testy, zrzuty i instrukcja; niniejszy commit - plan i dziennik. Gałąź `feature/43-unity-model-variants`, PR #78, baza zakresu `df55874`, baza main `38204d1`.

Zrobione:

- Dodano własny umowny `KrakowStandardBus`: korpus około 12 m, dwie osie, trzy drzwi, szyby, wyświetlacz, LOD i osobne znaczniki. Istniejący autobus przegubowy pozostaje domyślny.
- `ReplayApp.busPrefab` określa model obu źródeł przed Play; `BusFleet.Init` przyjmuje opcjonalny prefab, a zmiana scenariusza zachowuje wybór. `BusAppearance.physicalLength` utrzymuje collider 12 lub 18 m z powiększeniem pod daleki znacznik.
- Menu `KrakBus/Rebuild standard bus` tworzy tylko dodatkowy model, odczytując wspólne materiały. Uzupełniono [instrukcję wariantów](unity/UNITY_MODEL_VARIANTS.md), checklistę toru U i skrypt `tools/unity/capture_bus_variants.csx` odtwarzający zrzuty bliskiego widoku oraz dalekich LOD.

Decyzje:

- Wybór jest wspólny dla floty GPS/DES i ustawiany przed Play - bez wiarygodnej tabeli vehicle_id → typ nie przypisujemy pozornej zgodności z rzeczywistym taborem. Model korzysta ze stylistyki wcześniejszej geometrii projektu; nie udaje rekonstrukcji konkretnej marki.
- Oddzielny generator standardowego autobusu zachowuje lokalne poprawki materiałów. Ich SHA-256 przed i po kontroli są identyczne: Lime `e57bc61189193eac03a4044a768198ea2f26e2f7c129628b31f18e64db8f22de`, ShelterGlass `a13b1111d8bacbee29c293e5289210da52dec7bc73f6759bfd910da46ad9f7f8`.

Sprawdzone:

- Unity 6000.6.6f1, Linux, MCP `run_tests(mode="EditMode")`: bazowo 194/194, końcowo 204/204 (job `7c818d8b08784e169addc9cac2585b72`). Nowe testy najpierw wykazały brak prefabu, brak jawnego wyboru i przywracanie collidera 18 m; po implementacji przechodzą. Kontrole obejmują geometrię, referencje, LOD, kolor bez zmiany malowania, zaznaczenie, zmianę numeru linii, obs/sim i scenariusze.
- `uv run pytest -q`: 729 passed w 74,96 s. `uv run ruff check src tests` i `uv run ruff format --check src`: bez uwag; Python i testy Pythona nie były zmieniane.
- Play Mode na próbce repozytorium z 14.10.2026 (`BusReplay`, `network.json`, `obs_peak30.jsonl`): 537 trajektorii, 513 widocznych przy 40% czasu, pojazd 120 po przewinięciu 40% → 45% przesunął się o 488,96 m i zachował wybór; wznowienie zwiększało czas i licznik klatek. Raycast po ustawieniu kamery i odświeżeniu floty trafia `Bus 120`, collider 12 m. Console po tej kontroli: bez błędów i ostrzeżeń; późniejsze testy negatywne celowo zapisują ostrzeżenia o niepoprawnych eksportach.
- Oba modele obejrzano z bliska i w dalekim LOD bez wymuszania poziomu; zrzuty w `docs/images/bus_variants*_2026-11-04.png`, odtwarzane skryptem powyżej. Oryginalną scenę `BusReplayTerrain` przywrócono bez zapisu zmian scen.
- Niezależny przegląd statyczny kodu i referencji prefabów nie znalazł błędów. `git diff --check` kodu i dokumentacji przechodzi; wygenerowany YAML Unity zawiera standardowe końcowe spacje przy pustych polach.

Otwarte / dalej:

- #43 pozostaje otwarte: dokładniejsze przystanki wymagają wyboru miejsc i referencji; przypisanie realnych typów autobusów wymaga danych o taborze.
- Nie wykonano nowego benchmarku FPS ani odtworzenia pełnych eksportów miasta. Obs/sim i zmiana scenariuszy są sprawdzone integracyjnie na syntetycznych eksportach testowych; rzeczywisty Play Mode dotyczy próbki GPS w repozytorium.
- Lokalne materiały Lime i ShelterGlass oraz `.codex/` pozostają poza PR; tymczasowe zrzuty edytora i zmieniony wyłącznie podczas kontroli cache fontu nie są częścią zmian.

---

## 2026-11-02 - zbijanie i materiał na spotkanie (M5 #35, częściowo M6 #36)

**Kto:** Kacper Lipiec

**Commity:** `d83189f1` - implementacja, konfiguracja, protokół i testy #35; gałąź feature/35-m5-bunching, baza main 38204d16 po scaleniu PR #77.

Zrobione:

- Dodano osobny chronologiczny silnik interakcji SimPy, bez zmiany historycznego M3. Jeden fizyczny zegar, pełne postoje, minimum jazdy i dostępność poprzednika; gamma=0 sprawdzane względem C1. Metryki na kohorcie z rozkładu: CV_h, udział bliskich par, ograniczony czas do pierwszej pary oraz udział przesuniętych poza okno przyjazdów.
- Zapisano [protokół z jawnymi rewizjami smoke](experiments/M5_35_PROTOKOL.md), runner audit/smoke/full z SHA i wznowieniem oraz sparowany bootstrap całych replikacji. Korytarz sześciu linii i osobna 179, oba gamma_scope, siatka 0-0.5, trzy dni i N=30. Bilans: 2520 zaplanowanych przebiegów, 1077 kompletnych trajektorii, 1443 jawnie odrzucone przez granicę domeny. [Wyniki i ograniczenia](results/M5_35_ZBIJANIE.md).
- Przygotowano [materiał na kolejne spotkanie](materialy/PUNKTY_DO_SPOTKANIA.md): rezerwa #33, kaskady #34, interakcje #35, wybrane małe wykresy oraz statyczny i animowany Marey 179. Aktualizacja planu i checklist M5/M6; częściowy zakres #36, nie zakończenie całego M6.

Decyzje:

- 179 wybrana według największej liczby kursów w planie korytarza, przed odczytem efektów. Audyt kohort zmniejszył minimum z 10 do 5 przyjazdów na dwugodzinną grupę, aby metryki obejmowały wszystkie sześć linii. Nie zmieniamy danych lub parametrów według oczekiwanego kierunku wyniku.
- Techniczny smoke wykazał eksplozję dodatniego sprzężenia. Granica opóźnienia 86400 s odrzuca cały przebieg, bez obcinania zegara; odrzucenia pozostają w mianowniku. Nawet pojedyncze odrzucenie wyłącza średnie/CI odstępów całego wariantu. Granica domeny nie jest empirycznym progiem ruchu, a pełny poprawny numerycznie przebieg też może być nierealistyczny.
- Na 179 scope=route gamma=0.01 zwiększa CV_h 0,194->0,221, bliskie pary 0,028%->0,225%. Korytarz przy 0.01 ma po 2/90 przekroczenia w obu scope, a od 0.05 dominują odrzucenia. Brak realistycznego progu jest jawnym wynikiem. Modele bez refitu/promocji; parametry z historycznego rejestru M4, nie nowego kandydata 179 ze spotkania.

Sprawdzone:

- 742 testy regresji zaliczone (102,37 s), Ruff i formatowanie bez uwag. Po poprawce wyłącznie prezentacji CI ponownie zaliczono 13 testów #35. Nowe przypadki obejmują fizykę, zgodność z C1/historycznym silnikiem w poprawnych przypadkach, bank brzegowy, odrzucenie domeny, krótkie odstępy, niezależne porównanie agregacji, bootstrap i odmowę niepełnego raportu.
- Finalny smoke v6: 84 próby i 17 zweryfikowanych partycji. Full v2: 2520 prób i 278 partycji; wznowienie zachowało mtime 1342 istniejących plików. 160 hashy kodu zgodnych, źródła i wymuszenia sprawdzone, sześć prefiksów rep=0 identycznych ze smoke. Maksymalna różnica gamma=0 względem C1 2,37e-9 s; dokładna zgodność 540 tabel v1/v2 po poprawce wyłącznie prezentacji CI. Wykresy i wybraną klatkę GIF sprawdzono wizualnie, animacja ma 61 klatek. Pełne SHA i skrypty odtworzenia w wynikach #35.

Otwarte / dalej:

- Publikacja zatwierdzona 04.11.2026; PR do main powiązany z #35 (zamknięcie po scaleniu) i częściowym zakresem #36. Synteza kosztów i interwencji w narracji M5, pełny zestaw figur #36 i rozszerzenie Unity #41 pozostają oddzielne.
- Hipotetyczna nowa linia #75 wymaga osobnego projektu, wykonalnych obiegów i porównania zasobów; ten pokaz jej nie realizuje. Surowe dane, pełne wyniki i techniczne starsze smoke są poza Gitem; cudzych zmian w głównym worktree nie przenoszono.


## 2026-11-01 - pojedyncze źródła i rozkłady kaskad (M5, #34)

**Kto:** Kacper Lipiec

**Commity:** `f4d111dc` - implementacja, konfiguracja, protokół i testy kaskad; gałąź `feature/34-m5-cascades`, baza `becd2e55`.

Zrobione:

- Zapisano [protokół #34](experiments/M5_34_PROTOKOL.md) przed odczytem efektów. Dodano dobór 100 różnych kursów na panel/dzień, następnie jednego odcinka kursu; city i network27 mają osobne populacje. Panele zachowują klucze, pochodzenie parametrów, czas kontroli i pojemność/koniec łańcucha. Progi i ustawienia w configs/config.yaml, sekcja scenarios.cascades.
- Dodano dokładne obliczanie ścieżki pojedynczego szoku gamma=0, runner audit/smoke/full z odrębnymi tożsamościami, SHA i wznowieniem oraz raport CCDF log-log/semi-log, skrzyżowany bootstrap źródeł/tła i opisowy geometryczny odpowiednik wykładniczego z pojemnością H.
- Smoke v3 ukończony: 180 par i 360 logicznych realizacji. Następnie pełne N=30/dzień, po 100 źródeł na panel/dzień, trzy dni i rezerwy 0,25/1/2: 54000 par, 108000 logicznych realizacji i 162000 rekordów trzech progów. [Pełne wyniki i odtworzenie](results/M5_34_KASKADY.md).

Decyzje:

- Źródła są losowane po kursach, aby nie zwiększać szansy długich tras przez liczbę przystanków. Przyrosty i delta reużyte z C4, źródła wspólne między rezerwami i replikacjami. Bez nowego fitu i bez wyboru źródeł po efektach.
- S obejmuje całą dostępną ścieżkę, bez ucięcia o 23:00; koniec z nadal aktywnym efektem jest oznaczony, a nie uznany za potwierdzone wygaszenie poza historią. City przy m=0,25 ma średnio 7,965 kursu kaskady, przy m=1 1,383, przy m=2 1,159. Około 79,70% ogona S>=5 ma ograniczenie historii; brak podstaw do wnioskowania o prawie potęgowym z wykresu.
- Ogon przy m=0,25 ma wystarczające wsparcie dla opisowego q (city 0,9684, network27 0,9495). Przy m=1/2 brak wymaganych przypadków/źródeł, więc fit pozostaje jawnie nieokreślony. Powtórzenia tych samych kursów nie są niezależnymi nowymi źródłami, dlatego CI używają skrzyżowanego bootstrapu z zachowaniem parowania rezerw.

Sprawdzone:

- 729 testów zaliczonych (90,66 s), Ruff i formatowanie produkcji oraz zmienionych testów. Nowe testy: pojedyncza ścieżka vs pełny silnik C4, postój początkowy, minimum jazdy, ucięcie grafu i bank, losowanie różnych kursów, odmowa rozgałęzionego grafu, geometryczna funkcja wiarygodności, powtarzane źródła, sparowany bootstrap, brakujące dane i brak naukowych CI w smoke.
- Smoke: 12 porównań pełnych trajektorii z C4, maksimum różnicy 4,66e-10 s; zerowe kontrole, dawka i niepowiększający się efekt. Pełny przebieg zgodny z prefiksem smoke. Baseline bez ujemnych jazd/nałożeń/naruszeń minimum obrotu; zachowane klucze źródeł i dawka między rezerwami.
- SHA 273 partycji pełnego eksperymentu i 12 smoke, wszystkie 162000 rekordów oraz panele zgodne z regułą doboru. Wznowienie 1063 plików pełnego przebiegu i 112 smoke bez zmiany mtime. Wykresy smoke i pełnego przebiegu obejrzane. Dane i duże artefakty poza Gitem.
- Finalne katalogi data/processed/scenarios/m5-cascades-smoke-v3 i m5-cascades-full-v1. Pełny run SHA 5deae5d100ee6947e8ae7f0d313bd4e3fca0db76afa6cfb5af6af3dbbfcb5d5f. Techniczne smoke v1/v2 zachowane oddzielnie, finalny v3 powtórzony po uzupełnieniu audytu. Suma czasów jednostek przed zapisem 98,97 s, nie cały wall-clock.

Otwarte / dalej:

- Publikacja i powiązanie PR z #34; issue na GitHubie nie zmieniano. Następna analiza #35: interakcje gamma i zbijanie w SimPy. Bez refitu/promocji i bez rekomendacji nowej oferty ZTP; wynik jest warunkowy na modelu, dniach, źródłach i skończonym grafie.

## 2026-10-31 - pełny skan rezerwy i amplitudy C4 (M5, #33)

**Kto:** Kacper Lipiec

**Commity:** `083db703` - implementacja, testy i dokumentacja etapu; gałąź `feature/33-m5-line-audit`.

Zrobione:

- Ukończono zakres obliczeniowy #33 w osobnym C4: N=30 na każdy z trzech dni, city/network27, trzy odcinki, osiem rzeczywistych rezerw i pięć amplitud A=0/60/120/300/600 s. Łącznie 540 jednostek, 21600 logicznych realizacji i 712800 wierszy metryk. [Protokół](experiments/M5_33_PELNY_C4.md), [wyniki](results/M5_33_PELNY_C4.md).
- Dodano macierzową rekursję tych samych równań co C3, bramkę zgodności, pełny runner z SHA/wznowieniem i raport z punktowymi CI, jednoczesnymi pasmami sąsiednich różnic, granicami empirycznego wygaszenia oraz pochodzeniem route/group parametrów. Wykresy obu zakresów i mapy m*A obejrzane.
- Finalny katalog data/processed/scenarios/m5-full-fixed-c4-v2, run SHA 46db5477cb5bc86d3a8fb25dcbd6a148c03804582c13353cddbdd5d2f7be769f. Techniczny v1 był samą bramką przed finalnym kodem raportu; v2 wykonał bramkę ponownie. Polecenia odtworzenia i skrypt verify_full.py w wynikach; dane poza Gitem.

Decyzje:

- Najszybszy spadek odsetka dotkniętych kursów w całej siatce przypada na 0,25-0,5. Nie ogłaszamy uniwersalnego punktu krytycznego. Empiryczne wygaszenie pośredniej propagacji zależy od źródła/A: dla 194 brak do 2; dla 494 m=1,5/1,75/2/>2 przy A=60/120/300/600 s; dla 179 m=1,75/2/>2/>2. W obu zakresach granice są takie same, mimo innego mianownika i ucięć.
- Zero w próbie nie dowodzi zerowego ryzyka. Raport zachowuje 30 niezależnych bloków trzech dni, punktową górną granicę 95% 9,50% i korektę wyboru ośmiu m 15,56%. Bootstrap CI warunkowe na modelu, źródłach i znanych dniach, bez niepewności parametrów.
- Kontrola m=1 normalizuje przerwy i przesuwa ofertę; nie klasyfikujemy rzeczywistego ZTP jako bezpiecznego ani nie rekomendujemy podwojenia rezerwy. Model bez refitu/promocji. Zakres i ograniczenia uaktualniono w planie i M5; historycznych wyników nie połączono z C4.

Sprawdzone:

- 720 testów zaliczonych (89,14 s), Ruff i formatowanie produkcji oraz zmienionych testów. Nowe testy: zgodność macierzy ze skalarnym C3 dla wszystkich amplitud, pierwszy postój, ograniczenie jazdy i bank poprzednika, kompletność, empiryczna granica z późniejszym odbiciem, jednoczesne pasma i odmowa raportu N<30/brakujących wejść.
- Wszystkie realizacje bez ujemnych jazd, nałożeń i naruszeń minimum obrotu; stałe źródła, dawka i kohorta, nieujemny szok i zero poza grafem. Wszystkie zerowe kontrole zgodne.
- Zgodność 54 jednostek i 28512 wierszy C3, maksymalna różnica 5,82e-11 s. SHA 631 partycji wykonania i osobnej analizy, 619038 kompletnych zdarzeń wybranej kontroli, wznowienie 3628 plików bez zmiany mtime. Suma czasów obliczeń jednostek przed zapisem 694,18 s, mediana 1,36 s; nie jest to pełny wall-clock.

Otwarte / dalej:

- Publikacja zmian i powiązanie PR z #33; issue na GitHubie nie zmieniano. Następne analizy #34 (kaskady) i #35 (zbijanie z gamma). Nie wykonano nowej kalibracji ani empirycznej oceny skuteczności nowej oferty ZTP.

## 2026-10-31 - stałe źródła i przyrosty tła C3 (M5, #33)

**Kto:** Kacper Lipiec

**Commity:** `083db703` - implementacja, testy i dokumentacja etapu; gałąź `feature/33-m5-line-audit`.

Zrobione:

- Dodano kontrolowany C3 ze stałymi kluczami źródłowymi kontroli C2 m=1 i identycznymi przyrostami tła. Techniczna korekta eta zachowuje wymuszenia po przesunięciu planu; to osobny eksperyment warunkowy, bez refitu. [Protokół](experiments/M5_33_STALE_ZRODLA.md), [wyniki](results/M5_33_STALE_ZRODLA.md).
- Wykonano 864 logiczne realizacje: trzy dni, N=3/dzień, city/network27, trzy źródła i osiem mnożników, A=0/300 s. Katalog data/processed/scenarios/m5-fixed-source-c3-v1 zawiera 64 partycje, zamrożone przyrosty i delta, metryki, ekspozycje, kontrole, 619038 zapisanych zdarzeń, dwa obejrzane wykresy i skrypty odtworzenia. Polecenie w dokumencie wynikowym.

Decyzje:

- C3 izoluje rezerwę od zmiany źródeł i pory wymuszeń; nie opisuje tej samej przeszkody drogowej trwającej stale 07:00-07:30. Koszt i duże przesunięcia rozkładu C2 nadal obowiązują, a bank calib pozostaje warunkową resztą względem nowego planu.
- W city m=0,25 daje średnio 67,78/53,11/102,44 dotkniętego kursu dla kotwic 194/494/179 przy progu 30 s; m=1 daje 9,11/10,89/14,00, a m=2 daje 8,44/10,00/13,33. To opis dziewięciu realizacji każdego źródła, bez CI i bez wyznaczenia progu. Niewielkiej korzyści m=2 nie traktujemy jako rekomendacji przy wielogodzinnym przesunięciu oferty.

Sprawdzone:

- 713 testów zaliczonych (158,30 s), Ruff i formatowanie produkcji oraz zmienionych testów. Nowe testy obejmują stałe wymuszenia i źródła mimo nowego czasu, niemutowanie Noise, kohortę, odmowę błędnych danych, pustą ekspozycję i ograniczenie dawki przez minimum jazdy.
- Wszystkie 864 realizacje bez ujemnej jazdy, nałożeń i naruszeń minimum obrotu. Stałe źródła, dawka nominalna i po ograniczeniu, nieujemny efekt, zero poza grafem, tożsamość A=0 i mianownik kohorty. Kontrolne 619038 zdarzeń identyczne z C2 (0 s różnicy); zgodne także 1188 wierszy metryk m=1 pierwszej replikacji wszystkich dni/źródeł. SHA 64 partycji i kodu; wznowienie 297 plików bez zmiany mtime.

Otwarte / dalej:

- Docelowy skan #33 z pełnym N=30, szerszą siatką amplitud, sparowaną niepewnością i jawną definicją progu. Nie wykonano refitu ani promocji; #33/#34/#35 pozostają otwarte.

## 2026-10-31 - sparowany smoke C2 z zakłóceniem (M5, #33)

**Kto:** Kacper Lipiec

**Commity:** `acd8d9ce` - implementacja, testy i dokumentacja etapu; gałąź `feature/33-m5-line-audit`.

Zrobione:

- Dodano runner krakbus.scenarios.reserve_smoke z nowymi planami C2, wspólnym Noise na maksymalnym horyzoncie, własnym baseline każdego mnożnika i kontrastami rzeczywistych godzin wobec kontroli m=1. Ekspozycja jest liczona z nowego rozkładu, kohorta metryk z oryginalnego planu. [Protokół](experiments/M5_33_C2_SMOKE.md), [wyniki](results/M5_33_C2_SMOKE.md).
- Wykonano 288 logicznych realizacji na trzech dniach, dwóch zakresach, trzech źródłach i ośmiu mnożnikach, A=0/300 s, N=1/dzień. Katalog data/processed/scenarios/m5-reserve-shock-c2-smoke-v1 zawiera wejścia, ekspozycje, metryki, diagnostykę, 619038 zapisanych zdarzeń wybranych kontroli oraz dwa obejrzane wykresy. Polecenie odtworzenia w wynikach.

Decyzje:

- Smoke przechodzi kontrole inżynierskie, ale nie wyznacza progu i nie uruchamia automatycznie N=30. Dla kotwicy 179 w city 06.10 przy m=1 bezpośrednio trafia 13 kursów, a przy m=2 dziewięć; dawka spada z 3900 do 2700 s. Zmiana zasięgu jest spleciona ze zmianą ekspozycji i godzin oferty.
- Większa rezerwa nie gwarantuje monotonicznego spadku zasięgu tego fizycznego szoku: dla kotwicy 194 w network27 06.10 m=1 -> m=2 zwiększa liczbę trafionych kursów z dwóch do trzech, a dotkniętych przy progu 30 s z trzech do czterech. Kolejna interpretacja wymaga stałych źródłowych kursów albo jawnego badania dawki i zmienionej oferty; samo większe N nie izoluje pochłaniania.
- Modele pozostają historyczne, bez refitu i promocji; minimum jazdy 1 s oraz przeniesienie bankowych reszt do nowego planu są jawnymi założeniami C2.

Sprawdzone:

- 706 testów zaliczonych (98,16 s), Ruff i formatowanie produkcji oraz zmienionych testów bez uwag. Pięć nowych testów obejmuje ekspozycję/zerową dawkę, stałą kohortę, kontrasty clock, uciętego poprzednika, brak wspólnego horyzontu/kolejności, jedno losowanie na najdłuższym planie, seed z N=30, wznowienie i uszkodzoną partycję.
- Wszystkie 288 realizacji bez ujemnej jazdy, nałożeń i naruszeń minimum obrotu; nieujemny efekt szoku, zero poza grafem, tożsamość A=0, kompletna kohorta i zgodna dawka. SHA 19 partycji oraz kodu, komplet kluczy zapisanych zdarzeń, wznowienie 121 plików bez zmiany mtime. Rzeczywiste komórki mają ekspozycję; przypadek bez ekspozycji sprawdzono syntetycznie.

Otwarte / dalej:

- Oddzielna analiza stałych kursów źródłowych lub interpretacja infrastrukturalna z dawką, następnie pełne N=30 i #33. #34/#35 pozostają otwarte; nie ogłaszamy progu po N=1.

## 2026-10-31 - materializacja fizycznej rezerwy C2 (M5, #33)

**Kto:** Kacper Lipiec

**Commity:** `acd8d9ce` - implementacja, testy i dokumentacja etapu; gałąź `feature/33-m5-line-audit`.

Zrobione:

- Dodano materializację rezerwy ponad max(minimum obrotu, pierwszy postój), z rzeczywistym przesuwaniem kursów i oddzielnym kosztem normalizacji. Nowy audyt CLI zapisuje źródłowe plany/modele, przesunięcia kursów, koszty obiegów i SHA. [Protokół](experiments/M5_33_ROZKLAD_C2.md), [wyniki](results/M5_33_ROZKLAD_C2.md).
- Wykonano 24 deterministyczne plany na trzech dniach i ośmiu mnożnikach; nie uruchomiono losowego skanu szoku. Wyniki: data/processed/scenarios/m5-reserve-timetable-c2-v1, polecenie odtworzenia w dokumencie wynikowym.

Decyzje:

- Kontrola C2 m=1 normalizuje 507 za krótkich przerw i dodaje 12,34 h długości obiegów dziennie. Nie nazywamy jej niezmienionym GTFS. Efekt rezerwy trzeba oddzielić od kosztu normalizacji.
- Globalne m=2 zmienia godziny kursów nawet o 11,92 h i dodaje około 3069-3070 h obiegów dziennie względem GTFS. Pełny skan wymaga jawnej oceny zmiany pory jazdy i dawki szoku. Stała liczba obiegów nie dowodzi wystarczalności floty kolejnej doby.

Sprawdzone:

- Pełna regresja: 701 testów zaliczonych (90,60 s); Ruff i kontrola formatowania produkcji oraz zmienionych testów bez uwag.
- Osiem nowych testów: bilans rzeczywistych przerw/czasu obiegów, zachowanie kluczy i oryginału, pierwszy postój i normalizacja, zgodność z kernelem C1, niezależne korzenie, mnożnik zero, odmowa błędnych wejść, archiwizacja/wznowienie i odmowa uszkodzonej partycji.
- Wszystkie 24 plany bez nakładań i naruszeń minimum obrotu; bilans zmiany przerw równy zmianie długości obiegów. SHA wszystkich 25 partycji i zgodność kodu/protokołu; wznowienie 141 plików bez zmiany mtime. Wykres kosztu obejrzany, dane poza Gitem.

Otwarte / dalej:

- Sparowany smoke C2 z szokiem oraz pełne #33, potem #34/#35. Brak refitu i promocji modelu. Wynik audytu nie jest oszacowaniem poprawy punktualności.

## 2026-10-31 - chronologiczny baseline C1 dla sieci (M5, #33)

**Kto:** Kacper Lipiec

**Commity:** `acd8d9ce` - implementacja, testy i dokumentacja etapu; gałąź `feature/33-m5-line-audit`.

Zrobione:

- Dodano osobny wektorowy kernel run_chronological i dostępność pojazdu na granicy wyboru. Minimum jazdy 1 s, minimum obrotu i planowy postój są zachowane; sztuczny layover niezgodny z rozkładem jest odrzucany. Historycznych silników i rejestru nie zastąpiono.
- Wykonano [ocenę C1](results/M5_33_BASELINE_CHRONO.md) według [osobnego protokołu](experiments/M5_33_BASELINE_CHRONO.md): trzy dni, trzy replikacje, city i network27, 18 porównań i 36 realizacji obu kontekstów. Zachowano także linie nocne bez dziennego wsparcia, z jawnymi NaN.

Decyzje:

- C1 jest zmianą założeń z historycznymi parametrami, bez nowej kalibracji i bez promocji do aktywnego rejestru. Fizyczna poprawność nie oznacza empirycznej przewagi; porównania median/p90 z obserwacjami mają mieszany wynik i charakter opisowy N=3.
- Zapas x1 stanowi baseline. Pełna stara siatka mnożników pozostaje wstrzymana: przy nieruchomym rozkładzie m*L nie tworzy dodatkowego fizycznego czasu. Kolejny protokół musi ustalić rzeczywistą zmianę rozkładu/obiegów lub odmiennie interpretowaną regułę pochłaniania; nie wystarczy dodać max z granicą fizyczną.

Sprawdzone:

- 693 testy; Ruff i format produkcji oraz zmienionych testów. Nowe testy RED/GREEN obejmują zgodność operational, pierwszy postój, brzeg poprzednika, odmowę sztucznego zapasu, nieskończony szum poza wyborem, wspólne klucze obserwacji i pustą tabelę wsparcia nocnego.
- Wszystkie 18 realizacji C1: zero ujemnych czasów jazdy, nałożeń kursów i naruszeń minimum obrotu. Rzeczywisty city zgodny z operational do 2,54e-9 s. SHA wszystkich partycji, kompletność 1857578 zapisanych zdarzeń replikacji 0 i wznowienie 106 plików partycji bez zmiany mtime.
- Finalny katalog: data/processed/scenarios/m5-chronology-baseline-c1-v4; wcześniejsze próby v1/v2/v3 zachowane, finalny przebieg po poprawkach raportowania powtórzony w całości. Polecenie odtworzenia i ograniczenia w wynikach C1.

Otwarte / dalej:

- Fizycznie zdefiniowany skan zapasu #33 i ocena parametrów w nowym kontekście. Nie wykonano N=30, refitu ani #34/#35; #33 pozostaje otwarte.

## 2026-10-31 - runner siatki i diagnostyczny smoke #33 (M5)

**Kto:** Kacper Lipiec

**Commity:** `c883de23` - implementacja, testy i dokumentacja etapu; gałąź `feature/33-m5-line-audit`.

Zrobione:

- Dodano threshold_inputs, threshold_runner, threshold_metrics i threshold_report: pełna aktywna sieć per dzień, pomocnicze network27, bank calib, CRN, siatka, dopasowany baseline, atomowy zapis, resume i bootstrap. Historyczne silniki i protokoły S1-S5 pozostały bez zmian.
- Wykonano pełny techniczny smoke N=1: 18 jednostek parowania, 738 realizacji, 114241047 zdarzeń, około 520 s. [Wyniki diagnostyczne](results/M5_33_SMOKE.md) i [uruchomienie](experiments/M5_33_URUCHOMIENIE.md) zapisano w dokumentacji.

Decyzje:

- Nie uruchomiono pełnego N=30. W historycznym baseline odsetek ujemnych czasów jazdy wynosi 2,38-2,81% w city i 1,83-2,23% w network27; mniejsze efektywne zapasy powodują też nakładanie kursów pojazdu. Bramka ma status requires_protocol_revision. Nie przycinano czasów ani nie podmieniono modeli po wynikach.
- Potrzebny jest osobny protokół chronologiczny i ponowna ocena baseline dla wspólnego kontekstu sieci. Dodanie minimum jazdy do dawnych parametrów nie jest neutralną zmianą kalibracji. Koszt kolejnych 29 replikacji oszacowano na około 3,34 h samego wykonania siatek; przyczyną wstrzymania jest chronologia, nie koszt.

Sprawdzone:

- 686 testów, w tym 11 nowych; Ruff, format produkcji i zmienionego testu, git diff --check. Testy obejmują dopasowany baseline, graf z uciętym poprzednikiem, monotoniczność dodatniego szoku, chronologię, CRN/identity, brakujące dni/CI, SHA i resume.
- SHA wszystkich partycji i analizy, kompletne unikalne klucze wszystkich realizacji, dokładna identity i zerowy efekt A=0 względem własnego m, brak dotkniętych kursów poza grafem ekspozycji i potomków. Wznowienie zachowało wszystkie mtime 160 plików partycji; checks.json i kopia weryfikatora pozostają w ignorowanym katalogu run.

Otwarte / dalej:

- Nowy projekt chronologiczny dla #33, ocena baseline, potem dopiero powtórny smoke i pełny N=30. #33 oraz #34/#35 pozostają otwarte. Bez nowych fitów, uruchomienia S6 i publikacji zmian na tym etapie.

## 2026-10-31 - protokół skanu zapasu i zakłóceń (M5, #33)

**Kto:** Kacper Lipiec

**Commity:** `c883de23` - implementacja, testy i dokumentacja etapu; gałąź `feature/33-m5-line-audit`.

Zrobione:

- Zapisano [protokół #33](experiments/M5_33_PROTOKOL.md) i maszynowo czytelną specyfikację wyborów. Zweryfikowano ekspozycję trzech odcinków we wszystkich dniach bez symulacji efektów.

Decyzje:

- Główny zakres to pełna aktywna sieć z jawnymi modelami grupowymi poza 27 fitami, a network27 jest porównaniem pomocniczym. Efekt szoku porównujemy z brakiem szoku przy tym samym zapasie, aby nie mieszać dwóch interwencji.
- Siatka m=0,25-2 co 0,25 i A=0/60/120/300/600 s, trzy źródła 194/494/179, trzy dni i N=30. Kotwica 179 nie jest czystą kontrolą bez przejść międzyliniowych, ponieważ szok u obejmuje również inne linie na jej odcinku.
- Historyczna chronologia musi mieć diagnostykę przed pełnym wykonaniem; zmiana silnika lub zakresu wymaga nowego protokołu. Nie obiecujemy ostrego progu ani pełnej indywidualnej kalibracji city.

Sprawdzone:

- Odcinki 17546 -> 8328, 18346 -> 8669 i 14166 -> 9916: 5/10/13 bezpośrednio eksponowanych kursów każdego z dni 06/08/14.10.2026. Reguła doboru opiera się na rozkładzie, bez odczytu efektów.
- Liczebność projektu: 540 jednostek parowania i 22140 logicznych realizacji, z kontrolą identity. Pełne przebiegi nie zostały uruchomione.

Otwarte / dalej:

- Implementacja runnera siatki, wejścia city z aktywnością per dzień, testy, smoke i estymacja kosztu przed pełnym N=30. #33 pozostaje otwarte.

## 2026-10-31 - audyt doboru linii do M5

**Kto:** Kacper Lipiec

**Commity:** `c883de23` - implementacja, testy i dokumentacja etapu; gałąź `feature/33-m5-line-audit`.

Zrobione:

- Audyt 160 identyfikatorów linii, 27 modeli lokalnych i pięciu migawek; odtwarzalny skrypt oraz [wnioski doboru](audits/M5_DOBOR_LINII.md). Zapisano pokrycie dni i kierunków, częstotliwości, zapasy, parametry i przejścia bloków.

Decyzje:

- Kandydaci do protokołu #33/#34: 194/494 oraz 179 jako kontrast. Do rozszerzenia S4/S5: 179/304/183/123, po osobnym ujednoliceniu chronologii i audycie punktów. Dobór bez analizy efektów interwencji.
- 27 linii zachowuje 291 z 1171 przejść między liniami; 279 to para 194/494. Podzbiór nie zastępuje city; modele grupowe i granice źródła wymagają jawnej decyzji w protokole.

Sprawdzone:

- SHA pięciu migawek, pochodzenie modeli, produkcyjny loader, klucze i pokrycie, dokładna zgodność dobrych przyjazdów calib z coverage M4. Skrypt wykonany na wszystkich dniach obu kontekstów; Ruff i format bez uwag. Bez fitów i symulacji.

Otwarte / dalej:

- Protokół #33, zakres city/subset i audyt chronologii dla rozszerzeń S4/S5. Audyt nie zamyka #33 ani #34/#35; commit i PR na osobne polecenie.

## 2026-10-30 - holding i selektywny priorytet na 179 (M5, #32)

**Kto:** Kacper Lipiec

**Commity:** `e8e53c13` - implementacja S4/S5, testy, protokoły i wyniki; gałąź `feature/32-m5-holding-priority`, baza `6c065567`.

Zrobione:

- Dodano operacyjny silnik z osobnymi przyjazdami/odjazdami, holdingiem według znanej historii oraz priorytetem skalującym eta na dwóch odcinkach. Zamrożone wejścia i modele mają kontrolę pochodzenia, SHA, CRN i wznowienia.
- Wykonano S4 i S5 dla 179 w obu kierunkach, oddzielnie reference/candidate: 06/08/14/26.10.2026, N=30/dzień, 480 par i 2160 realizacji. Wyniki, koszty, CI i instrukcje aktualizacji: [WYNIKI_M5.md](results/WYNIKI_M5.md#s4s5---holding-i-selektywny-priorytet-na-179-32), [SCENARIUSZE.md](model/SCENARIUSZE.md#s4s5---holding-i-selektywny-priorytet-32).

Decyzje:

- Dwa konteksty modelu mają osobne baseline i CI; nie aktywowano kandydata w rejestrze. Bank korzysta wyłącznie z calib, a dni oceny nie są przedstawiane jako nowy hold-out.
- Holding zachowuje planowy postój, reaguje raz przy gotowości i aktualizuje historię dopiero przy rzeczywistym odjeździe; przejścia bloków nie poprzedzają dostępności pojazdu. Priorytet zmniejsza skalę podpisanego eta, bez założenia oszczędności średniego czasu ani zmiany gamma.
- Po nowych danych zachowujemy implementację i tworzymy nowe wersje migawek/protokołów; baseline i warianty przeliczamy razem. Wyniki są warunkowe na modelu i dniach, bez popytu, pojemności i kongestii.

Sprawdzone:

- 675 testów, Ruff, format produkcji i zmienionych testów. Świeży niezależny przegląd: trzy istotne problemy odtworzone w siedmiu porażkach regresji, wszystkie naprawione przed pełnymi eksperymentami.
- Audyty i ponowione smoke wszystkich czterech protokołów; SHA wszystkich 480 partycji, kompletność kluczy wszystkich realizacji, dokładne kontrole zerowe, chronologia, przyczynowość holdingu i gotowość pojazdu. Resume wszystkich run zachował wszystkie mtime partycji; `checks.json`, `execution.log` i kopia weryfikatora są lokalnie w każdym run.
- Polecenia odtworzenia: `uv run run-scenarios --scenario configs/scenarios/s4-holding-reference.yaml --output data/processed/scenarios/m5-s4-reference-v1 --stage all` oraz odpowiedniki pozostałych trzech YAML. Źródłowe SHA i czasy są w wynikach M5.

Otwarte / dalej:

- Analizy progu, kaskad i zbijania z sekcji E M5; eksperyment nowej linii pozostaje osobnym zadaniem. Użytkownik zatwierdził commit, push i PR do main; dalej przegląd i scalenie PR.

## 2026-10-29 - zachowanie zaznaczenia autobusu poza kadrem (Unity)

**Kto:** Kacper Lipiec

**Commity:** zmiany robocze na `feature/replay-offscreen-selection`, baza `d0c321ec`.

Zrobione:

- Oddzielono dostępność próbki i włączenie warstwy floty od ukrycia samego modelu przez culling kamery. Wyjazd autobusu poza kadr zachowuje panel szczegółów, zaznaczenie i podświetlenie całej linii.
- Ramka i etykieta przy modelu pozostają ukryte poza kadrem, ponieważ transformacja ukrytego modelu nie musi odpowiadać aktualnej pozycji. Po powrocie wracają bez ponownego kliknięcia. Ukrycie warstwy i koniec dostępnych danych nadal usuwają zaznaczenie.
- Uaktualniono instrukcję prezentacji i odnośnik do `BusView.Apply` w konspekcie.

Decyzje:

- Zachowano wyłączanie modeli poza kadrem i dotychczasowy limit budowania linii; poprawka dotyczy warunku utrzymania zaznaczenia, bez dodatkowych renderowanych autobusów.

Sprawdzone:

- Dwie regresje z rzeczywistym `BusView.Apply` i płaszczyzną wykluczającą pojazd odtworzyły usuwanie wybranej linii przed poprawką. Po poprawce sprawdzają oba odświeżenia panelu, powrót modelu oraz usunięcie zaznaczenia przy braku próbki. Pełny zestaw `BusReplay.Tests`: 194/194 EditMode, w tym istniejący test wyłączania warstwy.
- Kontrola w działającym `BusReplayCity`: po odsunięciu kamery model linii 153 był wyłączony, panel i zaznaczenie pozostały aktywne, a nakładka nadal wskazywała linię 153. Po kontroli przywrócono pozycję kamery i wcześniejsze zaznaczenie. Nie wykonywano nowego pomiaru FPS.

Otwarte / dalej:

- Lokalny materiał, font i pliki odzyskiwania poza zakresem poprawki. Nie wykonywano nowego pomiaru opóźnień ani FPS; ukrywanie modeli poza kadrem i limit budowania linii pozostają aktywne.

## 2026-10-28 - usunięcie migania podświetlonej linii przy aktualizacji terenu (Unity)

**Kto:** Kacper Lipiec

**Commity:** zmiany robocze na `feature/replay-presentation-controls`, baza `3116c738`.

Zrobione:

- Potwierdzono regresją przyczynę zgłoszenia: każde zdarzenie zmiany terenu wyłączało renderer i resetowało rozpoczętą budowę. Przy serii kafelków linia pojawiała się i znikała.
- Poprzednia gotowa siatka pozostaje widoczna do podmiany na nową; seria zdarzeń dodaje najwyżej jedno oczekujące odświeżenie zamiast przerywania każdej budowy. Zmiana linii i usunięcie zaznaczenia nadal od razu ukrywają poprzedni przebieg.

Decyzje:

- Zachowano limit 32 fragmentów na aktualizację. Nie podnoszono budżetu klatki, aby ukryć objaw. Wcześniejsze pomiary A/B pozostają opisane jako wykonane przed tą poprawką, z osobnym SHA nowych źródeł w podsumowaniu.

Sprawdzone:

- Dwie regresje nie przechodziły przed poprawką, po zmianie pełny EditMode 192/192. Testy obejmują ciągłą widoczność, brak resetowania pracy, końcową wysokość, podmianę siatki oraz czyszczenie i zmianę linii.
- Działająca scena BusReplayCity: 400 klatek i 40 wymuszonych zdarzeń zmiany terenu, zero wyłączeń nakładki po pierwszym pojawieniu się. Dane próby lokalnie w unity/Logs/presentation_flicker/probe.json oraz w [podsumowaniu](benchmarks/replay_presentation_2026-10-28.json). Kontrola różnic bez błędów formatowania.

Otwarte / dalej:

- Commit/PR na polecenie użytkownika; nie powtarzano pełnego benchmarku FPS dla tej poprawki.

## 2026-10-28 - kadry kamery i czytelne zaznaczenie autobusu oraz linii (Unity)

**Kto:** Kacper Lipiec

**Commity:** zmiany robocze na `feature/replay-presentation-controls`, baza `3116c738`.

Zrobione:

- Dodano kadry wyznaczane z danych sceny: Miasto, Linia 179, Jubilat i Pętla (Kurdwanów P+R), z pominięciem nieobecnych miejsc. Przełączenie kadru działa natychmiast także pod kursorem blokującym gesty mapy.
- Kliknięty autobus dostaje ramkę oraz etykietę linii, GPS/DES i opóźnienia. Turkusowa nakładka oznacza całą linię; zachowano zmianę zaznaczenia, czyszczenie po ukryciu źródła i przełączeniu scenariusza, bez automatycznego parowania GPS/DES.
- Zintegrowano prostokąty nowych elementów z blokadą wejścia i etykietami przystanków. Etykieta omija istniejący interfejs i nie przechwytuje kliknięć. Odbudowa jednej siatki odbywa się po 32 fragmenty, z wysokościami brzegów i reakcją tylko na przecinające linię zmiany terenu.
- Dodano [instrukcję](unity/UNITY_PRESENTATION.md), [podsumowanie pomiarów](benchmarks/replay_presentation_2026-10-28.json) i skrypt A/B; odświeżono odnośniki do przesuniętych metod w notatkach spotkania.

Decyzje:

- Wyświetlana jest sieciowa geometria całej linii, nie dokładna trasa pojedynczego kursu. Maksymalnie jedna etykieta, ramka i siatka; bez dodatkowej pracy dla wszystkich autobusów i efektów pełnoekranowych.
- Pracowano w katalogu otwartego Unity na osobnej gałęzi, zachowując dotychczasowe sceny, duże dane, cache, lokalne materiały szkła/fontu i odzyskiwanie. Zrzuty i pełne logi pozostały lokalnie.

Sprawdzone:

- 190/190 EditMode. Regresje potwierdzały przed poprawkami brak komponentów, opóźnione zastosowanie kadru, kierunek trójkątów i brak unikania UI. Testy obejmują również stok, brak miejsc i linii, rozłączne odcinki, rozróżnienie źródeł i ponowne użycie geometrii.
- Niezależny przegląd wskazał kierunek trójkątów, wysokości brzegów oraz zasłanianie UI; poprawiono je i ponowny przegląd nie znalazł pozostałych blokad. Obejrzano zrzuty sceny 179; sprawdzono wszystkie kadry, warstwy, przewijanie, zmianę scenariusza i postęp zegara. W BusReplayCity sprawdzono 537 trajektorii oraz zaznaczenie linii 148.
- Sześć ważnych prób z pełnym fokusem. 179: p95 bez nakładki 17,00-17,07 ms, z nakładką 16,98-17,45 ms; rysowanie 871 -> 879 wywołań. Miasto: mediana 16,90 -> 16,94 ms, p95 18,22 -> 17,93 ms; rysowanie 7372 -> 7380. Stały kadr i pauza w obu wariantach. Nie deklarujemy przyspieszenia na podstawie zmiennych median ani braku kosztu zmiany kamery/ładowania.
- Pierwszy oddzielny pomiar sprzed zmian wykluczono: pola CameraRig nie odpowiadały rzeczywistej transformacji podczas blokady UI. Ważne porównania korzystają z natychmiastowego SetView i tego samego rzeczywistego kadru.

Otwarte / dalej:

- Commit i PR na polecenie użytkownika. Wydajność podczas skoków kadru zależy od istniejącego systemu ładowania kafelków; pomiar stałego widoku nie zastępuje testu wszystkich przejść. Podczas startu całego miasta, przed próbami A/B, wystąpiło pojedyncze ostrzeżenie Graphics Ring Buffer; ustawień bufora nie zmieniano.

## 2026-10-28 - scalenie main po PR #69 i #70 do PR #71

**Kto:** Kacper Lipiec

**Commity:** niniejszy merge `origin/main` (`d7e66e84`) do `feature/66-recalibration-179`, poprzedni commit gałęzi `17792d74`.

Zrobione:

- Rozwiązano konflikt dziennika, zachowując pełną treść wszystkich wpisów obu gałęzi: dopasowania 179 i materiałów spotkania oraz kontroli zmiany czasu, kolejki i poprawek retry.
- Odświeżono odnośnik `fit_study` w notatkach prezentera po przesunięciu funkcji przez zmiany z main. Aktualizacja M1 połączyła się automatycznie, zachowując oba zakresy.

Decyzje:

- Scalono main do gałęzi PR bez przepisywania historii i cudzych wpisów. Lokalne zmiany szkła, fontu oraz pliki odzyskiwania Unity pozostały poza scaleniem.

Sprawdzone:

- Pełny zestaw po scaleniu: `uv run --no-sync pytest -q`, 632/632 w 102,35 s. Ruff, formatowanie produkcyjnego Pythona i zmienionych testów oraz kontrola różnic zakresu zmian przechodzą.
- Porównanie bloków dziennika potwierdza zachowanie wpisów obu rodziców w całości; odnośniki materiałów spotkania i skróty chronionych plików poprawne.

Otwarte / dalej:

- Przegląd i scalenie PR #71.

## 2026-10-28 - szczegółowe objaśnienia parametrów w notatkach spotkania (M7)

**Kto:** Kacper Lipiec

**Commity:** zmiany robocze po `04e4d6c3`.

Zrobione:

- Rozwinięto [notatki prezentera](meetings/2026-10-30/KONSPEKT.md) o wszystkie osiem dopasowanych parametrów oraz stałe u, efekt dnia i gamma: jednostki, wzory, przykłady i ograniczenia interpretacji.
- Uproszczono [README dla prowadzącego](meetings/2026-10-30/README.md): usunięto rozbudowany przykład minimum 1 s i szczegóły techniczne, dodano daty obu dopasowań, krótkie objaśnienie stopni swobody oraz przykłady statystyk; wyniki i brakujące dane opisano prostszym językiem.

Decyzje:

- Szczegóły pozostają materiałem pomocniczym prezentera; nie rozszerzano tekstu dla prowadzącego ani zakresu dziesięciominutowego wystąpienia. Rozróżniono skalę i odchylenie szumu, minimum postoju i minimum jazdy oraz maksimum reguły pętli i sumowanie opóźnień.

Sprawdzone:

- Zgodność z konfiguracją kandydata i implementacją modelu, losowań i silnika; odchylenie eta około 14,19 s. Lokalne odnośniki i kotwice funkcji Python poprawne; kontrola różnic bez błędów formatowania.

Otwarte / dalej:

- Zmiana dokumentacyjna gotowa do aktualizacji PR #71.

## 2026-10-28 - diagnoza celu, nowy pokaz 179 i materiały spotkania (M3/M7)

**Kto:** Kacper Lipiec

**Commity:** zmiany robocze na `feature/66-recalibration-179`, baza `0246ab10`.

Zrobione:

- Rozłożono poprawę celu na cechy i rodziny wyłącznie na calib. Dodatkowe 10 seedów potwierdza niższą średnią odległość treningową (2,9062 -> 2,2528); około 90,53% pierwotnej poprawy pochodzi z korelacji łańcuchów i absorpcji w najdłuższym przedziale postoju. Skrypt odtworzenia: `uv run tools/calibration/diagnose_recalibration179.py --help`; szczegóły i pochodzenie w [raporcie](results/REKALIBRACJA_179_20261027.md) i [podsumowaniu gotowości](benchmarks/meeting_fit179_readiness_20261028.json).
- Przygotowano osobny pokaz `BusReplayComparison179Calibrated`: GPS i DES z 26.10, okno 07:30-08:00, z góry ustalony seed 0, 15 torów każdej warstwy. Przycięcie eksportu zachowuje próbki potrzebne do interpolacji przy granicach okna oraz dokładne identyfikatory GTFS. Oryginalne sceny pozostają dostępne.
- Po kontroli technicznej zaktualizowano [materiał dla prowadzącego](meetings/2026-10-30/README.md) i [notatki prezentera](meetings/2026-10-30/KONSPEKT.md), dodano wykres walidacji oraz przykłady zgodności i rozbieżności. Czasy, instrukcje pokazu i odnośniki do kodu pozostają w notatkach wewnętrznych.

Decyzje:

- Diagnoza wskazuje kompromis funkcji celu, bez podstaw do deklaracji poprawy całego rozkładu. Nie zmieniano celu, wag, granic ani wyboru modelu po valid; nowy model zachowuje jawny status kandydata. Pełny score valid nadal jest niedostępny (19/21 cech), a mediana i ogon dają mieszany wynik.
- Duże dane, eksporty i logi pozostają lokalnie. Pokaz całego miasta zachowuje dzień 14.10; nie sugerujemy, że przedstawia tę samą dobę co porównanie 179.

Sprawdzone:

- Pełny zestaw Python: 575/575 w 96,19 s; Unity EditMode: 183/183. Ruff i formatowanie produkcyjnego Pythona, zmienionych testów i narzędzi przechodzą.
- W działającym Unity sprawdzono zegar, pauzę, przewijanie, niezależne warstwy, skale autobusów, mapę, budynki i ponowne wczytanie kandydata. Skontrolowano także `BusReplayCity` (537 torów, 397 kafli, 91257 budynków). Brak nowych błędów lub ostrzeżeń od kursora kontrolnego; nie wykonywano nowego benchmarku FPS.
- Niezależny przegląd eksportu i sceny nie wykazał usterek. Sprawdzono hashe pochodzenia, regresje interpolacji i identyfikatorów, odnośniki materiałów oraz zachowanie chronionych konfiguracji i lokalnych zasobów użytkownika.

Otwarte / dalej:

- Próba wystąpienia z zegarkiem i decyzja o commit/PR. Dalsze badanie funkcji celu wymaga osobnego protokołu oraz kolejnych, niewykorzystanych dni walidacji.

## 2026-10-28 - ponowne dopasowanie 179 na danych do 27.10 (M3 #66)

**Kto:** Kacper Lipiec

**Commity:** zmiany robocze na `feature/66-recalibration-179`, baza `0246ab10`.

Zrobione:

- Zmieniono datę odcięcia #66 na 27.10 i przygotowano osobny eksperyment chronological-v1. Przeliczono 16 zmienionych dni events/chains; hash manifestu `743870cd691c03a9`, osiem wersji GTFS i inwentaryzacja SHA 6485 plików. Nie nadpisywano historycznych danych przetworzonych, modeli ani splitu.
- Zamrożono 11 dni calib (05/07/09/12/13/15/16/19/20/21/22.10) i 4 valid (06/08/14/26.10). Wykluczono 23.10 z luką 327,9 min, specjalny 25.10 i niekompletny 27.10. W nocnych raportach całej sieci z 25.10 wykryto przyszłe znaczniki pojazdów, w tym około godzinnego przesunięcia; brak tego problemu w odczytanych danych 179 i partycjach 26-27.10. #17 pozostaje osobną diagnozą, bez deklaracji zamknięcia.
- Dopasowano 8 parametrów lokalnych, zachowując globalne u, efekt dnia i gamma=0 z jawnym uzasadnieniem. Dwa restarty po 64 COMPLETE; wybrano trial 55 samplera 179 wyłącznie według calib. Wynik 2,560305 -> 2,080602, poprawa treningowa 18,74%; drugi restart 2,189292.
- Zapisano [raport](results/REKALIBRACJA_179_20261027.md), [podsumowanie JSON](benchmarks/recalibration_179_20261027.json), samowystarczalną konfigurację kandydata, protokół i podział w `configs/experiments/179_20261027/`, a także skrypt audytu i regresje. Duże wyniki i dane pozostają lokalnie.

Decyzje:

- Pełny wynik valid jest niedostępny: 19/21 cech ma wsparcie, ale najdłuższy przedział postoju ma tylko jedną parę wobec wymaganych 10. Zachowano `complete: false` i score null, bez zmiany celu lub wag po walidacji.
- Wynik jest mieszany. Przy 10 niezależnych seedach na valid mediana symulowanego opóźnienia pogarsza się (197,1 -> 205,6 s wobec obserwowanych 142 s), a kwantyl 0,95 poprawia (501,4 -> 561,2 s wobec 623 s). Nowy model pozostaje kandydatem, bez automatycznej aktywacji w rejestrze lub Unity. Dryf poza szczytem dochodzi do granicy, a liczba odcinków przy technicznym minimum rośnie; nie deklarujemy identyfikowalności ani zbieżności.
- Przygotowanie przyspieszono przez formatowanie unikalnych lokalnych dat, bez zmiany interpretacji epok i DST. Nie korygowano surowej anomalii z 25.10 przesunięciem wszystkich znaczników.

Sprawdzone:

- `UV_CACHE_DIR=/tmp/krakbus57-uv uv run --no-sync pytest -q`: 572/572 w 95,40 s; Ruff src/tests oraz skryptu audytu i kontrola formatowania zmienionych plików przechodzą.
- W 10 000 przypisaniach dat wyniki przed/po identyczne, czas 4,138 -> 0,01484 s; osobna operacja faktycznych dat 1,366 -> 0,00394 s. Pełne tabele 12.10 zgodne: 149 186 zdarzeń i 8984 wiersze chains. Niezależny przegląd poprawki dat bez usterek.
- Calib: 11 dni x 3 seedy; valid: 4 dni x 10 niezależnych seedów. Zero odcinków poniżej 1 s, ujemnych postojów i nakładających się sąsiednich wybranych kursów bloku. Minimum osiąga 1247/190 773 odcinków calib i 1577/231 240 valid, odpowiednio 0,654% i 0,682%.
- Fast/SimPy dla 26.10, seedu 0 i obu modeli: maksymalny błąd zapisanych epok 2,3842e-7 s. Wznowienie fitu odrzuca zmianę minimum i SHA wejść bez zmiany plików wyniku; SHA zamrożonej walidacji poprawne. Historyczne konfiguracje, TEMAT.md i oba lokalne assety Unity zachowane.
- Niezależny przegląd eksperymentu potwierdził podział bez przecieku, wybór minimum treningowego, zgodność hashy, statystyk i konfiguracji wybranego modelu; bez znalezionych blokujących usterek. Nie odtwarzał całego ingestu ani 128 triali.

Otwarte / dalej:

- Przegląd/scalenie zmian i ewentualny PR na polecenie użytkownika. Do pełniejszej oceny potrzebne są dalsze niezależne dni, zwłaszcza wsparcie rzadkich długich postojów. Nowego fitu nie należy przedstawiać jako potwierdzonej poprawy poza treningiem. Aktualizacja demonstracji pozostaje poza #66.

## 2026-10-28 - poprawki retry i publikacji po review PR #69 (N, #22, #23)

**Kto:** trojancoding

**Commity:** `fe3d663` oraz niniejszy merge `origin/main` (`66ecab8`) na `feature/22-23-n-kolejka-retry`; baza poprawek `f24b668`.

Zrobione:

- Potwierdzono testami trzy zgłoszone błędy stanu: fałszywy sukces po awarii retry, utratę publikacji po przerwaniu zapisu CSV/JSON oraz błąd ukończenia po awarii partii uruchomionej za celem pokrycia.
- Retry zapisuje `complete: false` i `retry_attempt` przed startem procesów; po awarii komenda zwraca kod 1, zapisuje wyniki diagnostyczne i wznawia to samo podejście bez ponownego fitu gotowych raportów. Zwykłe wznowienie po rozpoczętym retry jest odrzucane.
- Publikacja retry zapisuje niezmienny checkpoint `retry-NNN/publication/` z CSV i JSON, a wznowienie odtwarza go przed wyborem kolejnych linii. Obsłużono też starszy stan z nowymi wynikami w CSV i starym rejestrem w JSON.
- Awaria spekulacyjnej partii za osiągniętym celem nie zmienia ukończenia kolejki; diagnoza zostaje w dzienniku. Test pamięci dopuszcza brak odczytu, a osobne przypadki sprawdzają syntetyczne `/proc` i jego brak.
- Uzupełniono instrukcję w `docs/model/WALIDACJA.md`, checklistę toru N i plan `docs/superpowers/plans/2026-10-28-pr69-retry-publication.md`.
- Scalono aktualny `main` i rozwiązano konflikt dziennika, zachowując w całości wpis o kontroli zmiany czasu (#17) oraz wpisy kolejki i retry (#22, #23). Publikacja na gałęzi PR #69 na zlecenie użytkownika.

Decyzje:

- `result.json` jest znacznikiem ukończenia publikacji i jest atomowo podmieniany jako ostatni plik - obecność samego rejestru nie dowodzi, że opublikowano CSV i JSON. Niezmienny checkpoint pozwala powtarzać odtwarzanie po kolejnych przerwaniach.
- Dopóki całe retry nie jest gotowe, rejestr bazowy i opublikowane wyniki wcześniejszych podejść wyznaczają linie i warm-starty - częściowy sukces nie może zmienić wejść wznowienia.
- Powodzenie zwykłej kolejki wynika z opublikowanego prefiksu i jego warunku stopu - procesy uruchomione z wyprzedzeniem nie mogą zmieniać wyniku w zależności od liczby jobów.

Sprawdzone:

- `uv run pytest`: 624 passed, 59,04 s. Przed poprawką nowe regresje dały 6 failures potwierdzających zgłoszenia. Po poprawce zestaw `test_scaleout_run.py`, `test_profile.py` i `test_queue.py`: 42 passed.
- Testy przerwań po budowie rejestru, po zapisie postępu i przed JSON, dwukrotnego przerwania każdej podmiany pliku z checkpointu, starego rozjechanego CSV/JSON, awarii jednej z dwóch linii retry i niezmienności sukcesu po celu przy 1/2/4 jobach.
- `uv run ruff check src tests`, `uv run ruff format --check src` i kontrola formatowania obu zmienionych plików testów przechodzą. Test braku `/proc` działa na symulowanym odczycie bez zależności od systemu hosta.
- Niezależny przegląd lokalnych poprawek nie znalazł istotnych uwag; reviewer dodatkowo uruchomił testy `test_scaleout_run.py` i `test_profile.py`: 34 passed. `git diff --check` dla plików poprawki przechodzi.
- Po scaleniu `origin/main` (`66ecab8`): `uv run pytest` 624 passed w 62,15 s; Ruff i kontrola formatowania bez uwag. Porównanie wpisów dziennika z obiema gałęziami potwierdza zachowanie ich pełnej treści, a skróty SHA-256 obu lokalnie zmienionych materiałów Unity pozostały zgodne.

Otwarte / dalej:

- Walidacja wykonana na Linuksie; bez bezpośredniego uruchomienia na macOS i bez nowej rzeczywistej kalibracji danych. Dalszy batch i kalibracja pozostają w #24.
- Niezależne lokalne zmiany materiałów Unity i `.codex/` pozostawiono poza zakresem. Globalny `git diff --check` zgłasza istniejące białe znaki w tych materiałach; kontrola plików tej poprawki jest osobna.

---

## 2026-10-27 - równoległa kolejka linii, profil doby city, rejestr błędów i retry (N, #22, #23)

**Kto:** trojancoding

**Commity:** f2e58de, f7b3b6d, daa2eb6, 0a94603, 8260e3e, 82ed7fc, 6719f11, 4e11a58, 491a75e, bd28b80, 3ad657d na `feature/22-23-n-kolejka-retry`; projekt i plan: 2b5fd9d, a376360.

Zrobione:

- `validation/queue.py`: harmonogram procesów partii z limitem `route_jobs` i publikacją ściśle w kolejności listy; dobór `auto` z CPU i `MemAvailable`; Ctrl+C zatrzymuje wszystkie procesy partii.
- `scaleout_run`: partie równolegle (`--route-jobs N|auto`, sekcja `calibration.queue`), awaria procesu partii zapisuje `crashed` zamiast przerywać kolejkę, dziennik `failures.jsonl` tylko dopisywany, `--resume --retry-failed` z katalogami `retry-NNN/` i rejestrem `registries/retry-NNN`.
- `calib/batch.py`: dowolny wyjątek linii daje `failed` z typem, treścią i tracebackiem w `failures/route-<id>.json`; tryb retry `fit_route(..., warm_start=...)`; CLI `--warm-start`, `--attempt`. `calib/fit.py`: `RetrySpace`. `calib/warm_start.py`: wybór linii sąsiedniej po wspólnych odcinkach albo mediany korytarza.
- `validation/scaleout.py`: rejestr przyjmuje `parameter_space: route-retry` i zapisuje `attempt`; coverage rozróżnia `ok`, `ok_retry`, `low_n`, `failed`, `crashed`, `inactive`, `not_in_snapshot`, `group_only`, `no_good_arrivals`.
- `validation/profile.py`: polecenia `city` (doba city-wide, oba silniki) i `queue` (determinizm i koszt joba); wyniki w `docs/benchmarks/`. Instrukcja w `docs/model/WALIDACJA.md`, checklista w `docs/milestones/N_siec_krakow.md`.

Decyzje:

- Publikacja rejestrów w kolejności partii, a nie w kolejności kończenia - dzięki temu opublikowany rejestr i warunek celu coverage nie zależą od liczby jobów. Partie uruchomione przed osiągnięciem celu kończą się, ale nie są publikowane.
- `calibration.queue` poza tożsamością uruchomienia - to ustawienie laptopa; wznowienie na innej maszynie może użyć innej liczby jobów.
- Retry: wolne tylko dryf trzech pór, `eta.scale_s` i `loop.l_min_s`, 48 prób, seed 1517; reszta ustalona na warm-starcie. Warm-start z linii o największej liczbie wspólnych odcinków (co najmniej 3), inaczej mediana korytarza. Retry tylko na jawne żądanie; `low_n` nie jest ponawiane, bo to brak danych, a nie błąd fitu.
- Linia dopasowana poza rejestrem (po osiągnięciu celu) ma w coverage status `group_only`, bo w symulacji nadal używa fallbacku grupowego.
- Po przeglądzie całej gałęzi: retry ma osobny katalog na linię (wcześniej dwie nieudane linie z jednej partii korytarza dzieliły raport i druga ginęła); statusy i wybór retry tylko z opublikowanych partii; po awarii `result.json` ma `complete: false`, komenda zwraca kod 1, a retry jest odrzucany; zwykłe `--resume` po retry jest odrzucane; `--route-jobs` sprawdzane przed utworzeniem katalogów.
- Pomiar na migawce lokalnej, bez publikacji do rejestru. Migawka `local-m3-v1` odtworzona z `sim.yaml` sprzed 23.10 okazała się zgodna z `calibration_identity` z `global.yaml` (wszystkie pliki danych miały identyczne SHA, różnił się tylko bieżący `sim.yaml`).

Sprawdzone:

- `uv run pytest`: 611 passed (przed zmianami 567); `uv run ruff check src tests` i `uv run ruff format --check src` bez uwag. Nowe testy: harmonogram (kolejność publikacji dla 1, 2, 4 jobów, stop po celu, awaria, wznowienie, Ctrl+C), dobór `auto`, zapis awarii, retry i warm-start, statusy coverage, awaria i wznowienie kolejki, smoke `run()` ze zmutowanym warunkiem stopu.
- `profile city --date 2026-10-07 --engines fast simpy --seeds 1 2 3`: 154 linie, 10279 kursów; `fast` 0,31 s, SimPy 0,61 s, budowa sieci 14,3 s, szczyt 2,3 GiB (`docs/benchmarks/city_profile_2026-10-27.json`).
- `profile queue` na `local-m3-v1-scaleout`, linie 132, 192, 102, 6 prób: 31,0 s przy 1 jobie, 15,0 s przy 3; 9 z 9 artefaktów identycznych bajtowo; wszystkie linie `ok`; 2,23 GiB na job, stąd `memory_per_job_gib: 2.8` (`docs/benchmarks/queue_determinism_2026-10-27.json`).
- Dane: dni calib 05/07/09/12/13.10.2026 z lokalnych events i chains; split `s-2a3c21f60441e1b2`.

Otwarte / dalej:

- #24: `scaleout_run` nadal wymaga lokalnego `data/processed/calib_batch/pilot179-v1` (pilot 179 jako rejestr początkowy); na tym laptopie go nie ma. Trzeba go skopiować od Kacpra albo odtworzyć dopasowanie 179 na `local-m3-v1`. Rejestr M4 `batch-017` (27 linii) także jest tylko u Kacpra.
- Retry nie był jeszcze uruchomiony na rzeczywistej nieudanej linii; logika jest pokryta testami, pierwszy realny przypadek pojawi się w #24.
- Szacunek czasu #24 z pomiaru jest przybliżony: 1,7 s na próbę obejmuje wczytanie migawki, a linie mają różną liczbę zdarzeń.

---
## 2026-10-27 - kontrola zmiany czasu na rzeczywistych danych (#17, M1)

**Kto:** Bartosz Lech (tożsamość uwierzytelnionego konta GitHub `l3chster`).

**Commity:** niniejszy commit na `feature/17-dst-data-check`, baza `0246ab10f96a77941900fd972f2e737c4438bfd9`.

Zrobione:

- Istniejącym `build-events` przetworzono rzeczywiste dane loggera 4-27.10 oraz osiem wersji GTFS. Powstały lokalne zdarzenia, łańcuchy, `days.csv` i manifest `743870cd691c03a9`; 20 dni complete, dwa gap, jeden special i jeden provisional.
- Wykonano `events-quality` dla 24-26.10. Dodano [raport kontroli](data/DST_2026-10-25.md), [mały JSON](benchmarks/dst_audit_2026-10-27.json) oraz odtwarzalny skrypt `tools/audit_dst.py`. Zestawiono niedzielę i poniedziałek z poprzednim tygodniem, nocne kursy, oba wystąpienia 02:00, surowe timestampy i opóźnienia bez odcinania godzinowych ogonów.
- Potwierdzono brak załamania liczby zdarzeń 25-26.10, ale wykryto koncentrację +3600 s w nocnych kursach daty obsługi 24.10. W pierwszej powtarzanej godzinie surowe VP zawierają `veh_ts` około godziny w przyszłości względem pobrania. Osobno wykryto lukę 327,9 min 23.10.

Decyzje:

- #17 domyka kontrolę przez odtwarzalną diagnozę anomalii, nie deklarację poprawności całej nocy. Nie stosowano automatycznego odejmowania godziny ani zmiany istniejącego mechanizmu czasu. Wyjaśnienie lub jawne wykluczenie nocnych obserwacji 24.10 jest warunkiem ich użycia w nowym eksperymencie #66.
- 25.10 pozostaje special/excluded; zamrożony split, historyczne wyniki, parametry i surowe dane zachowano. Duże artefakty i pełny log jakości są poza Gitem. Istniejące zmiany dwóch ustawień Unity zachowano bajtowo.

Sprawdzone:

- `build-events` zakończone kodem 0; ponowne `--dry-run` wskazuje brak dni do przeliczenia. `events-quality` zakończone kodem 0: 326 065 zdarzeń, 537 pojazdów i 299 785 dopasowań TU. Hash manifestu zapisano w raporcie.
- Testy `tests/ingest/test_gtfs_versions.py`, `tests/observed/test_days.py`, `tests/observed/test_manifest.py`: 27/27. Pierwsza próba testów napotkała brak uprawnień do istniejącego katalogu tymczasowego; ponowienie z własnym `--basetemp` przeszło. Ruff i kontrola formatowania obejmują źródła, testy oraz skrypt audytu.
- Przed PR: `tests/ingest/test_gtfs_versions.py tests/observed` 43/43; pełny `pytest` zablokowany podczas kolekcji przez istniejące importy unixowego `fcntl` na Windowsie (20 błędów, 6 pominiętych). Niezależny przegląd bez istotnych uwag; doprecyzowano zakres hashy. Brak zmian w modułach wymagających `fcntl`.

Otwarte / dalej:

- Wyjaśnić anomalię nocnych timestampów i interpretację nocnego rozkładu; sam status complete dla 24.10 nie oznacza poprawności każdego zdarzenia. W #66 zapisać jawny zakres i filtry, bez modyfikowania starego splitu. Nie używać 23.10 jako kompletnego dnia ani 27.10 przed domknięciem nocy.
- Publikacja na prośbę użytkownika obejmuje raport, skrypt audytu, mały JSON oraz aktualizację dokumentacji. Istniejące lokalne zmiany Unity pozostają poza commitem i PR.

## 2026-10-26 - docstringi Google i objaśnienia obliczeń (M7)

**Kto:** Kacper Lipiec

**Commity:** niniejszy commit na `feature/google-docstrings`, baza `32a4fac9`.

Zrobione:

- Ujednolicono docstringi publicznych interfejsów produkcyjnego Pythona do stylu Google: argumenty, wyniki, wyjątki i atrybuty. Uwzględniono model, kalibrację, scenariusze, walidację, przetwarzanie danych, eksport oraz starszy eksporter `src/viz/export_unity.py`.
- Dodano komentarze objaśniające wzory i jednostki, m.in. ograniczenie czasu jazdy, propagację na pętli, dryf, szumy, normalizację celu, bootstrap, metryki scenariuszy, projekcję współrzędnych i interpolację terenu. Sformatowano źródła Ruff i włączono jego kontrolę docstringów Google.
- Odświeżono numery linii w wewnętrznym konspekcie na podstawie tożsamości funkcji; materiał dla prowadzącego zachowuje dotychczasową treść.
- Utrwalono w AGENTS.md zasady docstringów Google, opisów kontraktów i jednostek, komentarzy przy wzorach oraz formatowania i kontroli Ruff.

Decyzje:

- Zakres obejmuje dokumentację i formatowanie Pythona. Semantyka obliczeń, sygnatury, konfiguracja symulacji i C# pozostają zgodne z bazą. Historyczne fingerprinty źródeł w snapshotach nie są przepisywane, mimo zmiany fizycznych SHA plików.
- Kontrola docstringów nie obejmuje testów, narzędzi pomocniczych ani sandboxu. Lokalne zmiany materiału i fontu Unity zachowano poza zakresem.
- Użytkownik zlecił commit, push i utworzenie PR do main.

Sprawdzone:

- `UV_CACHE_DIR=/tmp/krakbus57-uv uv run --no-sync pytest -q`: 567/567, ponownie przed commitem 101,98 s. Ruff `check src tests` i `format --check src` przechodzą.
- AST 130 modułów po usunięciu docstringów jest identyczne ze stanem wyjściowym; SHA TEMAT.md oraz obu chronionych assetów Unity pozostały zgodne. Zweryfikowano 25 odnośników Python według nazw deklaracji, w tym funkcji zagnieżdżonej; 14 odnośników C# pozostaje bez zmian. `git diff --check` dla źródeł, konfiguracji Ruff i dokumentacji przechodzi.
- Niezależny przegląd wybranych objaśnień matematycznych potwierdził zgodność z kodem; poprawiono sześć zbyt ogólnych opisów słowników parametrów oraz opis konfiguracji adaptera. W przejrzanym zakresie nie zostały dalsze istotne uwagi.

Otwarte / dalej:

- Ponowna kalibracja 179 pozostaje zadaniem #66 na 28.10; ta zmiana nie dostraja parametrów ani nie aktualizuje eksportów.


## 2026-10-25 - weryfikacja materiałów i porządków przed PR (M7 #36/#39)

**Kto:** Kacper Lipiec

**Commity:** niniejszy commit na `feature/meeting-scenario-evidence`, baza `0b7a1e98`.

Zrobione:

- Przygotowano do PR uporządkowaną dokumentację z indeksami, materiał dla prowadzącego i osobny konspekt z odnośnikami do implementacji. Nowa kalibracja i jej wyniki nadal są oznaczone do uzupełnienia; #66 pozostaje osobnym zadaniem na 28.10.
- Zachowano pomocniczy wykres historycznej pary scenariuszy i jego generator; główny pokaz spotkania pomija scenariusz zakłócenia. Lokalne nagrania, duże dane oraz zmiany materiału i fontu Unity pozostają poza commitem.

Decyzje:

- PR do main obejmuje dokumentację, pomiary/wykres pomocniczy i poprawione ścieżki w kodzie/komentarzach. Nie zamyka całych #36/#39 ani zadania kalibracji. Użytkownik zlecił publikację PR.

Sprawdzone:

- Pełny `uv run pytest -q`: 567/567 w 85,29 s; Ruff src/tests i generatora bez uwag. 365 lokalnych odwołań istnieje, w tym 39 odnośników do linii kodu.
- 30 plików wzorca AGH zgodnych bajtowo z bazą. Historyczne raporty JSON i ilustracje, TEMAT.md oraz logika modułów Python i wartości YAML zachowane. SHA wejść wykresu zgodne; 6027 dopasowanych przyjazdów, 32 zmienione, kontrola kolejności/duplikatów/braków/rozkładu zaliczona.
- Świeży niezależny przegląd całości nie znalazł usterek wymagających poprawy przed PR. Kontrola Play z 24.10 jest historycznym smoke po merge #65, nie nowym pomiarem FPS ani testem bieżącego PR w Unity.

Otwarte / dalej:

- Ponowna kalibracja 179, nowy eksport i uzupełnienie wyników na 30.10; próba prezentacji z timerem.


## 2026-10-25 - odnośniki do implementacji w konspekcie spotkania (M7 #39)

**Kto:** Kacper Lipiec

**Commity:** zmiany robocze na `feature/meeting-scenario-evidence`.

Zrobione:

- Dodano 39 odnośników do konkretnych funkcji i linii kodu w wewnętrznym konspekcie: równania, minimum czasu, warunki brzegowe, dane, kalibracja/walidacja, eksport, replay i wizualizacja Unity.

Decyzje:

- Odnośniki są względne wobec repozytorium i zawierają nazwę funkcji oraz fragment `#L`. Materiał dla prowadzącego pozostaje bez tych technicznych notatek. Rozróżniono istniejącą ścieżkę kalibracji fast przy gamma=0 i referencyjny pokaz SimPy; nowy eksperyment nadal wymaga sprawdzenia w #66.

Sprawdzone:

- Każdy plik, numer linii i symbol porównano z bieżącym kodem. Bloki matematyczne oraz zwykłe znaki - zachowane. Bez zmian implementacji.

Otwarte / dalej:

- Przy zmianach kodu aktualizować numery linii; nazwy funkcji pozwalają odnaleźć implementację po przesunięciach.


## 2026-10-25 - objaśnienia minimum czasu i warunku brzegowego (M7 #39)

**Kto:** Kacper Lipiec

**Commity:** zmiany robocze na `feature/meeting-scenario-evidence`.

Zrobione:

- W obu materiałach spotkania dodano znaczenie technicznego minimum odcinka, przykład 60 s i przyrostu -80 s oraz rozróżnienie czasu przejazdu i opóźnienia. Przy powstawaniu DES wyjaśniono warunek początkowy/brzegowy i przykład poprzedniego kursu poza zakresem.

Decyzje:

- Wersja dla prowadzącego zawiera definicje, a konspekt również krótkie objaśnienia ustne. Wybór źródła warunku brzegowego nowego przebiegu pozostaje polem do uzupełnienia.

Sprawdzone:

- Reguła minimum względem opisu chronological-v1; warianty wejścia względem `src/krakbus/sim/boundary.py`. Bloki matematyczne domknięte, przykład arytmetyczny zgodny, bez nowych półpauz i zmian kodu.

Otwarte / dalej:

- Faktyczne ustawienie oraz liczba kursów brzegowych nowego eksportu po kalibracji.


## 2026-10-25 - uporządkowanie dokumentacji projektu (M7)

**Kto:** Kacper Lipiec

**Commity:** zmiany robocze na `feature/meeting-scenario-evidence`.

Zrobione:

- Przeniesiono 21 dokumentów do kategorii model, wyniki, dane, Unity i spotkania oraz 30 plików wzorca do `docs/templates/agh-ssd/`. Dodano główny indeks `docs/README.md` i indeksy kategorii.
- Materiał dla prowadzącego znajduje się w `docs/meetings/2026-10-30/README.md`, a zachowany konspekt w `docs/meetings/2026-10-30/KONSPEKT.md`. Poprawiono linki względne, odwołania w README repozytorium oraz ścieżki dokumentacji w komunikatach i komentarzach kodu.

Decyzje:

- Plan i dziennik pozostają w głównym docs. Historyczne raporty JSON, wzorzec AGH, grafiki i lokalne assety Unity zachowano; w dawnych wpisach dziennika zaktualizowano wyłącznie cele odnośników. Nowy indeks objaśnia historyczne ścieżki zapisane w raportach i opisach wpisów.

Sprawdzone:

- 326 lokalnych celów Markdown istnieje; wszystkie 51 przenosin rozliczono. SHA potwierdzają zachowanie wzorca, JSON, grafik, TEMAT.md oraz lokalnych zmian materiału i fontu Unity. Logika Pythona, wartości YAML i kod C# poza podmianą ścieżek pozostają zgodne, a przeniesione akapity zachowują fizyczne linie.
- Testy eksportu sieci i Unity: 17/17 (`uv run pytest -q tests/viz/test_export_network.py tests/viz/test_export_unity.py`); Ruff src/tests i generator wykresu bez uwag. Kontrola diff bez nowych problemów białych znaków; istniejące zmiany materiału/fontu wyłączone ze sprawdzenia.

Otwarte / dalej:

- Uzupełnienie wyników kalibracji i materiałów spotkania pozostaje osobną pracą. Bez commita, push i PR na tym etapie.


## 2026-10-25 — ustalony zakres dalszych badań w materiale spotkania (M7 #39)

**Kto:** Kacper Lipiec

**Commity:** zmiany robocze na `feature/meeting-scenario-evidence`.

Zrobione:

- W obu materiałach spotkania zastąpiono otwarte pytanie o następny krok ustalonym planem: scenariusze S1–S5, analizy zasięgu/kaskad/zbijania i rozszerzenie zakresu kalibracji oraz porównania DES/GPS.

Decyzje:

- Odróżniono wykonane eksperymenty S1–S3 dla wcześniejszego modelu od ich oceny po aktualizacji; S4–S5 opisano jako warunkowe. Brakujące wyniki nowej kalibracji pozostają do uzupełnienia.

Sprawdzone:

- Statusy i zakres względem `docs/milestones/M5_scenariusze.md` oraz `docs/milestones/N_siec_krakow.md`. Bez zmian w modelu, danych i dotychczasowych wynikach.

Otwarte / dalej:

- Wyniki po kalibracji 28.10 oraz wybór wykresu do porównania obserwacji i symulacji.


## 2026-10-24 — osobny materiał dla prowadzącego na spotkanie 30.10 (M7 #39)

**Kto:** Kacper Lipiec

**Commity:** zmiany robocze na `feature/meeting-scenario-evidence`.

Zrobione:

- Dodano `docs/SPOTKANIE_2026-10-30.md`: treść merytoryczna o celu, modelu, danych, kalibracji oraz obu widokach Unity, bez czasów, instrukcji dla prezentującego i notatek organizacyjnych.

Decyzje:

- `docs/MEETING_DEMO.md` pozostaje bez zmian jako wewnętrzny konspekt. Wyniki zależne od kalibracji 28.10 i nowego eksportu zachowano jako jawne pola do uzupełnienia, bez przypisywania starym danym statusu nowego wyniku.

Sprawdzone:

- Zgodność wzorów i treści z istniejącym konspektem, kompletność bloków matematycznych oraz zachowanie treści pliku konspektu.

Otwarte / dalej:

- Uzupełnienie zakresu danych, parametrów, wyników walidacji i przykładów GPS/DES po obliczeniach; dobór wykresu w rozmowie.


## 2026-10-24 — uzgodniony Markdown na spotkanie 30.10 (część M7 #39)

**Kto:** Kacper Lipiec

**Commity:** zmiany robocze na `feature/meeting-scenario-evidence`.

Zrobione:

- Przepisano `docs/MEETING_DEMO.md` zgodnie z ustaleniami użytkownika: 10 minut samego pokazu, cel i wzory → dane → szczegółowy proces dopasowania → całe miasto GPS → GPS/DES 179 → podsumowanie. Markdown jest głównym materiałem; scenariusze zakłóceń pominięto.

Decyzje:

- Wyniki i zakres parametrów po ponownym dostrojeniu 179 z 28.10 pozostają jawnie do uzupełnienia. Nie przedstawiamy obecnego eksportu jako nowej kalibracji. #66 obejmuje dane, kalibrację i ocenę; planowanie spotkania pozostaje w rozmowie i konspekcie.

Sprawdzone:

- Wzory względem `TEMAT.md` i `docs/DES_179_CHRONOLOGY.md`, opis dopasowania względem `docs/KALIBRACJA.md`; zachowano techniczne minimum odcinka i osobny zbiór valid. Podział czasu sumuje się do 10 minut.

Otwarte / dalej:

- Rodzaj wykresu, przykłady w Unity i uzupełnienie pól po kalibracji; próba z timerem i sprawdzenie renderowania Markdown przed spotkaniem.


## 2026-10-24 — wynik scenariusza i materiały spotkania (część M6 #36 / M7 #39)

**Kto:** Kacper Lipiec

**Commity:** zmiany robocze na `feature/meeting-scenario-evidence`, baza main `0b7a1e98` po PR #65.

Zrobione:

- Przygotowano [konspekt 4-minutowego pokazu i FAQ](meetings/2026-10-30/KONSPEKT.md), wykres PNG/PDF oraz generator z kontrolą pochodzenia istniejącej pary dwóch przebiegów DES (Bazowy i +120 s).
- Sprawdzono obie sceny po scaleniu: City ma 91257 budynków i 537 trajektorii, Comparison179 10792 budynki, dwie niezależne floty po 15 trajektorii i sześć przystanków. Seek, pauza, skala, ukrywanie i zmiana scenariusza przeszły smoke; [raport](benchmarks/meeting_smoke_2026-10-24.json).
- Nagrano lokalny film porównania 16 s / 32 próbki, 1859972 B, poza Gitem; obejrzano klatki obu wariantów. Scenę miasta przywrócono bez zapisu tymczasowych zmian.

Decyzje:

- Porównujemy te same przyjazdy po jednoznacznym kluczu, nie pozycje autobusów w tej samej chwili. Wybrany blok 179-14 ma eksponowany kurs w oknie replayu; wybór jest ilustracyjny.
- Jeden seed nie uzasadnia skuteczności statystycznej ani trafności modelu. Chronological-v1 z minimum 1 s wymaga osobnej ponownej oceny kalibracji. Krzywe mają przerwę między kursami; nie interpolują pochłaniania na pętli.

Sprawdzone:

- SHA Parquet/run.json/network względem zatwierdzonego eksportu; pełne dopasowanie 6027 przyjazdów, 32 zmienione w czterech kursach, maksimum +120 s. W kolejnych kursach każdego z czterech bloków różnica zero, raportowane osobno per blok. [Dane wykresu](benchmarks/meeting_scenario_179_2026-10-24.json).
- Generator odtworzono dwukrotnie; dopasowanie nie zależy od kolejności wierszy i odrzuca brak zdarzenia, duplikat i inny rozkład. Ruff src/tests/generator bez uwag, wykres obejrzany, przegląd po dwóch poprawkach bez pozostałych uwag. Kod produkcyjny nie zmieniony.
- Odtworzenie: `uv run python tools/presentation/plot_scenario_demo.py`; wejściowe runy `2026-10-14_179_demo_base_simpy_s0` i `2026-10-14_179_demo_plus120_simpy_s0`, pair_id i pełne SHA w raporcie.

Otwarte / dalej:

- Próba zespołowa z timerem oraz końcowe zakresy #36/#39 pozostają otwarte; przygotowany materiał dotyczy najbliższego spotkania, nie finalnego oddania. Bez nowego PR na tym etapie. Lokalne zmiany ShelterGlass.mat i fontu TMP zachowane.

## 2026-10-24 — pełny odbiór zintegrowanego demo (U, #10)

**Kto:** Kacper Lipiec

**Commity:** niniejszy commit na `feature/10-city-buildings-check`, baza `a8023009`.

Zrobione:

- Domknięto sześć kryteriów #10 w [odbiorze](unity/UNITY_DEMO_ACCEPTANCE.md): integracja miasta i 179, właściwy zoom, budżet, materiał demonstracyjny oraz odtworzenie lokalnych danych.
- Scena 179: 10792 budynki, oba źródła i sześć umownych przystanków (trzy słupki/trzy wiaty), zgodność wysokości, LOD, niezależne warstwy i zmiana scenariusza bez utraty mapy/czasu.

Decyzje:

- Odbiór gałęzi wykonujemy przed PR na bazie aktualnego main; po scaleniu wystarczy smoke integracji. Lokalny budżet p95 wynosi 16,7 ms statycznie i 33,3 ms dla opisanego zoomu, bez gwarancji stałych FPS.
- Pierwsza para zoomu została wykluczona z powodu nakładającego się IO walidacji; czystą parę zachowano osobno. Pojedyncze przycięcia pozostają jawnym ograniczeniem.

Sprawdzone:

- Zoom miasto → zbliżenie → miasto, pełne budynki vs polityka: p95 34,68→17,70 ms, max 80,68→82,80 ms; fokus 3992/3992 i 4658/4658. Mediana/panning nie potwierdzają poprawy; raport [JSON](benchmarks/issue10_acceptance_2026-10-24.json).
- Końcowe EditMode 183/183 (`f7804d8c6a7e4268a6118fab3b02fdab`), końcowa powtórka 567/567 pytest w 111,29 s i Ruff bez uwag. Przegląd bez istotnych uwag.
- `uv run --no-sync python -m krakbus.viz.city.cli --stage check`: SHA i kompletność paczki, 100% administracyjnego Krakowa. Zapis GPS `obs_20261014_0730`, 14.10.2026 07:30–07:59:59, 537 trajektorii; manifest i pochodzenie w raporcie.

Otwarte / dalej:

- PR zamknie #10 po scaleniu. Pozostają około 83 ms pojedynczej klatki, rezydentna pamięć budynków i zależność wyniku od sprzętu; pełnomiejski DES jest osobnym zakresem.

## 2026-10-24 — widoczność dalekich budynków i pełny start demo (U, #10)

**Kto:** Kacper Lipiec

**Commity:** zmiany robocze na `feature/10-city-buildings-check`, baza `a8023009`.

Zrobione:

- Dodano opcjonalną politykę renderowania do eksportu i parsera buildings.json; progi znajdują się w configs/config.yaml. BuildingsView pamięta renderery kafelków, ogranicza bryły i cienie według wysokości ekranowej oraz stosuje niezależną histerezę. Aktualizuje stan przy zmianie kamery, niezależnie od pauzy replayu, z interwałem 0,1 s. Ręczne ukrycie pozostaje nadrzędne; stare manifesty bez polityki zachowują pełny widok.
- Odtworzono lokalną paczkę 91257 budynków z niezmienioną generacją geometrii i poprawnymi SHA plików. W edytorze zapisano w BusReplayCity ładowanie buildings_krakow/buildings.json; istniejących scen fragmentu i porównania nie zmieniono.
- Dodano odtwarzalne skrypty pomiaru startu i porównania renderowania, raport `city_building_visibility_2026-10-24.json`, instrukcję oraz lokalne zrzuty i 8-sekundowy MP4. Dane i cache pozostają poza Git; lokalny ShelterGlass.mat zachowano.

Decyzje:

- Selekcja dotyczy całych scalonych kafelków około 250 m, bez nowego podziału geometrii ani zwalniania siatek. W pełnym oddaleniu szczegół budynków znika, a kontekst pozostaje na mapie. Nie deklarujemy oszczędności szczytu pamięci ani poprawy każdego rodzaju ruchu kamery.
- Do wnioskowania o starcie użyto drugiej próby z pełnym fokusem; pierwszą z utratą aktywności zachowano jako wykluczoną. Zrzuty i nagranie wykonano poza mierzonym okresem FPS. Start dotyczy otwartego edytora i rozgrzanego cache, z istniejącym DisableDomainReload.

Sprawdzone:

- RED: siedem przypadków Python nie miało obsługi rendering; sześć regresji Unity odtworzyło brak polityki i walidacji. Po wdrożeniu 183/183 EditMode, 567/567 pytest w 93,94 s, Ruff bez uwag. Jeden świeży przegląd kodu bez uwag.
- Sześć prób 30 s po 5 s rozgrzewki, pełny fokus, M1 Pro / Metal / 2560×1440: szeroki kadr mediana/p95 33,14/35,63→12,55/13,25 ms, draw calls 19071→3167; zbliżenie 4,52/5,01→4,51/5,01 ms. Przesuwanie kamery nie poprawiło p95: 4,81→5,26 ms; ograniczenie opisano jawnie.
- Pełny start przy 3456×1826: flota 5,83 s, teren ogólny 11,49 s, mapa i gotowa sieć 21,70 s, potwierdzone 30 klatkami; 1288/1288 obserwowanych klatek z fokusem. Nie jest to zimny start Unity ani bezpośrednie porównanie rozdzielczości.
- Play Mode: wybór, seek, rozmiar i zachowanie pauzy poprawne; ręcznie ukryte budynki nie wracają po ruchu kamery, a pokazane odzyskują bryły i cienie po zbliżeniu. Zrzuty obejrzano, zapis pozycji w nagraniu potwierdził ruch 26 pojazdów ponad 1 m. Brak błędów loadera; Graphics Ring Buffer nadal odnotowano.

Otwarte / dalej:

- Odbiór po scaleniu oraz kontrola pojedynczych klatek właściwego przejścia zoomu/zmiany LOD pozostają w #10. Wynik panningu nie zastępuje pomiaru tego przejścia; źródłowe JSON i ograniczenia zachowano.

## 2026-10-24 — próba LoD1 całego Krakowa w BusReplayCity (U, #10)

**Kto:** Kacper Lipiec

**Commity:** zmiany robocze na `feature/10-city-buildings-check`, baza `a8023009`.

Zrobione:

- Przygotowano oddzielną lokalną paczkę 91257 budynków z istniejących 90 arkuszy LoD1; wczytano ją w bieżącym Play Mode, sprawdzono UI, widok z bliska/daleka oraz ruch. Zachowano ustawienia zapisanej sceny i lokalny ShelterGlass.mat.
- Zapisano cztery pomiary renderowania z potwierdzonym fokusem, walidację SHA/buforów, kontrolę funkcjonalną oraz informacje o ruchu w `docs/benchmarks/city_krakow_buildings_probe_2026-10-24.json`. Zrzuty, krótki MP4 i duże dane pozostają poza Git.
- Dodano lokalne narzędzia odtworzenia: filtr rozłącznych kafelków podczas diagnostycznego eksportu oraz próbę renderowania budynków. Pierwszy pełny eksport przerwano przed publikacją ze względu na koszt przeglądania wszystkich siatek; filtr nie zmienia produkcyjnych źródeł eksportera.

Decyzje:

- Nie włączono całej zabudowy domyślnie: mediana szerokiego kadru wzrasta 14,59→35,98 ms, a wywołania rysowania 3174→19081; zbliżenie ma porównywalną medianę 4,85→4,94 ms. Kolejnym kandydatem jest ograniczenie renderowania dalekich brył i cieni. LoD1 jako format danych nie zapewnia tego automatycznie.
- Maksima z tej serii obejmują koszt dwóch zrzutów podczas każdej próby; nie służą do oceny przycięć samej warstwy. Porównanie on/off zachowuje siatki w pamięci.

Sprawdzone:

- 24/24 testy odczytu/eksportu przed próbą oraz 24/24 z filtrem diagnostycznym; Ruff `src tests` i skryptu bez uwag. Kontrolne zapytania filtra zgodne z oryginalnym minimum. SHA wszystkich plików, długości buforów i indeksy poprawne.
- Runtime: 91257 budynków, 4031 ms ładowania samej warstwy, 215996280 B pamięci siatek. Cztery pomiary z pełnym fokusem, mapa i sieć bez oczekujących przebudów na końcu. Wybór, seek, rozmiar i przełącznik budynków poprawne; 40 klatek ruchu, 26 pojazdów przemieściło się ponad 1 m. Konsola bez błędów, wcześniejsze ostrzeżenie Graphics Ring Buffer nadal obecne.

Otwarte / dalej:

- Osobny pomiar pełnego startu, ograniczenie kosztu dalekiej zabudowy, zapis docelowej konfiguracji po decyzji o zachowaniu szerokiego widoku oraz końcowy odbiór #10.

## 2026-10-24 — powiększanie autobusów w BusReplayCity (U)

**Kto:** Kacper Lipiec

**Commity:** niniejszy commit na `feature/10-demo-benchmark`.

Zrobione:

- Dodano do miejskiego replayu GPS przycisk „Autobusy ×1/×2/×4”, korzystający z istniejącego mechanizmu skalowania modeli. Przycisk zajmuje osobny wiersz nad sterowaniem odtwarzaniem.

Decyzje:

- Zachowano układ przełączników źródeł w DES i porównaniu; miejski replay obserwowany otrzymuje sam przycisk rozmiaru. Zmiana dotyczy wyłącznie wizualizacji pojazdów.

Sprawdzone:

- Test regresyjny najpierw odtworzył brak przycisku, następnie pełny zestaw EditMode przeszedł 177/177. Test sprawdza cykl ×1→×2→×4→×1, skalę modelu, etykietę, zachowanie zatrzymanego czasu i pozycji oraz granice panelu.
- Play Mode w BusReplayCity z flotą 537 pojazdów: poprawne etykiety i niezmienny zatrzymany czas w każdym kroku cyklu; kontrola zrzutu potwierdziła widoczność osobnego wiersza. Przegląd kodu bez uwag. Scenę pozostawiono uruchomioną ze skalą ×2.

Otwarte / dalej:

- Zmiana uzupełnia PR #64; dalsze wymagania pomiarowe #10 pozostają otwarte.

## 2026-10-24 — końcowa weryfikacja i publikacja optymalizacji Unity (U, #10)

**Kto:** Kacper Lipiec

**Commity:** niniejszy commit na `feature/10-demo-benchmark`; baza `aa8a1a3d`.

Zrobione:

- Domknięto zakres PR: usunięcie pustych slotów materiałów modeli, przygotowanie mapy i sieci tras w tle, etapowy upload, ochrona publikacji po zmianie kamery/terenu oraz usunięcie alokacji opcjonalnych komponentów i kluczy próbkowania.
- Końcowy przegląd wykrył wyciek nigdy nieaktywnych kandydatów kafelka. Dodano jawne, idempotentne zwalnianie własnych tekstur, siatek i materiałów przy anulowaniu i błędzie ładowania; wzmocniono dwa przypadki anulowania i dodano test całkowicie przygotowanego kandydata, obu tekstur, podwójnego Dispose oraz zachowania zewnętrznego szablonu materiału.
- Przygotowano szczegółowy opis PR z mechanizmami każdej optymalizacji, pomiarami etapów i ograniczeniami. Raporty, plan, skrypty odtworzenia i checklistę zachowano w repo; surowe logi, duże dane i cache pozostają lokalne. Lokalny ShelterGlass.mat wykluczono z commitu.

Decyzje:

- Wyników FPS z etapów sprzed końcowej poprawki zwalniania nie przepisujemy jako pomiaru nowego stanu. PR jest postępem w #10, bez zamykania issue i bez deklaracji stałych 60 FPS.

Sprawdzone:

- Testy regresyjne najpierw odtworzyły pozostawioną siatkę w obu wariantach stabilizacji kamery i pozostawioną teksturę całkowicie przygotowanego kandydata. Po poprawce pełne Unity EditMode 176/176; pytest 560/560 w 91,87 s, Ruff bez uwag; ponowny przegląd bez otwartych uwag. [Weryfikacja i SHA](benchmarks/unity_optimization_pr_verification_2026-10-24.json), [raport pomiarów](unity/UNITY_DEMO_PERFORMANCE.md).
- `origin/main` odświeżone i nadal wskazuje bazę `aa8a1a3d`; brak zmian w scenach i danych. ShelterGlass ma niezmienione SHA-256 `a13b1111d8bacbee29c293e5289210da52dec7bc73f6759bfd910da46ad9f7f8`.

Otwarte / dalej:

- Pojedyncze przycięcia około 99 ms, dalsza diagnoza uploadów/EditorLoop, pomiar pełnego startu i materiał demonstracyjny. #10 pozostaje otwarte; merge nie jest częścią tej publikacji.

## 2026-10-24 — próbkowanie wysokości i mostów bez sklejania kluczy (U, #10)

**Kto:** Kacper Lipiec

**Commity:** lokalne zmiany na `feature/10-demo-benchmark`, bez nowego commitu; baza `aa8a1a3d`.

Zrobione:

- Wewnętrzne klucze CitySurface zmieniono na pary IX/IZ; kanoniczne identyfikatory parsowane są przy publikacji, a zapytania i snapshoty nie tworzą tekstowych kluczy. Identyfikatory odcinków mostów powstają przy BindNetwork i są resetowane przy ponownym wiązaniu.
- Zachowano ujemne współrzędne, wybór prawidłowego sąsiada przy NoData, wybór najbliższego odcinka i odrzucanie niejednoznacznych mostów. Dodano testy tych przypadków i alokacji; przegląd bez uwag.

Decyzje:

- Nie zmieniano reguł wysokości ani jakości mapy. Dwie nieważne obserwacje z utratą fokusu (próba benchmarku i ślad Profilera) zachowano i wyłączono z wniosków FPS. Poprawiono odtwarzanie dalekiego kadru po nieważnej próbie w sterowniku benchmarku.

Sprawdzone:

- EditMode 175/175. RED wysokości 217088 bajtów / 1000 iteracji i mostów 368640 bajtów / 10000 zapytań; po poprawce pętle bez wzrostu sterty. W próbce aktualizacji floty pozostało 128 bajtów / 1 zdarzenie frustum, bez obu poprzednich stosów.
- Ważna para aktywnego Game View: blisko 4,86/6,38/99,25 ms, daleko 14,31/16,39/83,49 ms (mediana/p95/max). Daleki kadr nie wykazuje poprawy względem poprzedniego zakresu. Identyczne bajty CityView, 32 szczegóły blisko i 397 L3 daleko, brak oczekującej pracy mapy/sieci. [Warunki i odtworzenie](unity/UNITY_DEMO_PERFORMANCE.md), [JSON](benchmarks/demo_sampling_keys_2026-10-24.json).

Otwarte / dalej:

- Pozostaje około 99 ms pojedynczej klatki. Odczyt pikseli tekstury i EditorLoop wymagają dalszej diagnozy na aktywnym oknie; nieważny ślad nie rozstrzyga przyczyny całości. #10 nadal wymaga pełnego startu i materiału demonstracyjnego. Bez zmian w scenach, danych i cache Unity; ShelterGlass zachowany bajt w bajt; bez commitu/PR.

## 2026-10-24 — usunięcie alokacji brakującego Renderer autobusu (U, #10)

**Kto:** Kacper Lipiec

**Commity:** lokalne zmiany na `feature/10-demo-benchmark`, bez nowego commitu; baza `aa8a1a3d`.

Zrobione:

- Profiler ze stosami GC.Alloc wskazał 319510 bajtów/1074 zdarzenia na klatkę w BusView.EnsureInit przy 537 autobusach; korzeń prefabu nie ma Renderer. Zastąpiono wyszukiwanie obu opcjonalnych komponentów przez TryGetComponent, zachowując wykrywanie później dodanego komponentu i kolory.
- Dodano test alokacji rzeczywistego prefabu i test później dodanego Renderer. Izolowana pętla 1000 wywołań: RED 598016 bajtów, po poprawce bez wzrostu sterty; 171/171 EditMode, przegląd bez uwag.

Decyzje:

- Nie utrwalano informacji o braku komponentu: zachowano zachowanie przy jego późniejszym dodaniu. Koszt potwierdzono w edytorze; nie ekstrapolujemy go na Playera. Pełne stosy, warunki i ograniczenia zachowano w [raporcie](benchmarks/demo_optional_lookup_2026-10-24.json).

Sprawdzone:

- Po poprawce stos EnsureInit znika z próbki aktualizacji floty; łączna próbka 52058 zamiast 375008 bajtów, przy różnych chwilach replayu. Dwie serie aktywnego Game View: p95 blisko 7,89/7,86 ms, daleko 16,12/17,01 ms; poprzednio 14,73/14,21 oraz 22,32/21,57 ms. [Warunki i odtworzenie](unity/UNITY_DEMO_PERFORMANCE.md).
- Cztery próby kończą bez zadań mapy/sieci; identyczne bajty tekstur/geometrii CityView i liczby szczegółów. ShelterGlass zachowany bajt w bajt; sceny, dane i cache Unity nietknięte.

Otwarte / dalej:

- Pozostaje klatka 118,42 ms i ostrzeżenie Graphics Ring Buffer. Globalny licznik alokacji Unity jest wysoki po długiej sesji z Profilerem, więc nie wnioskujemy o poprawie pamięci procesu. Do sprawdzenia w świeżej sesji: pozostałe alokacje tekstowych kluczy wysokości/mostów oraz upload/grafika. #10 nadal wymaga pełnego startu i materiału demonstracyjnego. Bez commitu/PR.

## 2026-10-23 — przygotowanie sieci tras w tle (U, #10)

**Kto:** Kacper Lipiec

**Commity:** lokalne zmiany na `feature/10-demo-benchmark`, bez nowego commitu; baza `aa8a1a3d`.

Zrobione:

- Wydzielono bufory geometrii sieci i przeniesiono obliczenia do jednego zadania CPU. Upload pozostaje etapowy na głównym wątku; stary widok jest zachowany do podmiany, a rewizja terenu unieważnia stare wyniki. Zachowano synchroniczne API oraz topologię i NoData.
- Poprawiono zwalnianie siatek nieaktywnego kandydata oraz utrzymanie zajętego slotu zadania po przerwaniu przez synchroniczne odświeżenie. Dodano testy regresyjne i ponowiono przegląd bez uwag.

Decyzje:

- Nie uznano zmiany za rozwiązanie wszystkich przycięć: cztery próby wykazały podobne typowe czasy, lecz gorsze maksimum zbliżenia. Raport zachowuje wszystkie ważne próby i oddziela ręczny pomiar etapów od zwykłego FPS.

Sprawdzone:

- EditMode 169/169; test oczyszczania siatki wcześniej odtworzył wyciek. Kontrola obrazu BusReplayCity: 32 szczegóły, sieć 1724 siatki, oba sterowniki aktywne i bez oczekującej pracy. ShelterGlass zachowany bajt w bajt.
- Powtórny sterownik diagnostyczny: 216 wywołań przy oczekującej pracy sieci, max 10,39 ms z GC0 +1; przed poprawką synchroniczna przebudowa około 34–36 ms. Zwykłe przejścia blisko: max pełnego okna 232,17/153,83 ms, bez potwierdzenia poprawy maksimum całej sceny. [Warunki, ograniczenia i odtworzenie](unity/UNITY_DEMO_PERFORMANCE.md), [raporty](benchmarks/demo_async_network_2026-10-23.json).

Otwarte / dalej:

- Dalsze przycięcia, koszt GC i uploadów/grafiki wymagają śladu Profilera. #10 pozostaje otwarte: pełny start i materiał demonstracyjny. Bez zmian w scenach, danych i cache Unity; bez commitu/PR.

## 2026-10-23 — przygotowanie szczegółów miasta poza głównym wątkiem (U, #10)

**Kto:** Kacper Lipiec

**Commity:** lokalne zmiany na `feature/10-demo-benchmark`, bez nowego commitu; baza `aa8a1a3d`.

Zrobione:

- Oddzielono bufory CPU geometrii od obiektów Unity i zachowano synchroniczne API starych scen. Pliki, SHA, projekcja OSM, dane krawędzi i konwersja kolorów są przygotowywane w tle; zasoby Unity są przesyłane etapami na głównym wątku. Podmiana kafelka i krawędzi sąsiadów następuje po przygotowaniu całego zestawu.
- Dodano pojedyncze zadanie w toku, ochronę rezerwacji pamięci, odrzucanie wyników po zmianie kamery i zachowanie poprzedniego widoku przy błędzie. Poprawiono początkową stabilizację kamery, aby zaokrąglenie float nie unieważniało nieruchomego widoku. [Zakres](superpowers/plans/2026-10-23-city-detail-stalls.md), [wyniki](unity/UNITY_DEMO_PERFORMANCE.md), [JSON](benchmarks/demo_async_lod_2026-10-23.json).

Decyzje:

- Zachowano jakość i bezpieczeństwo granic LOD. Jedna operacja uploadu Unity może przekroczyć nominalne 4 ms; nie obiecujemy twardego limitu czasu każdej klatki ani całej pamięci procesu. Bufory przejściowe są ograniczone do jednego zestawu pracy.

Sprawdzone:

- RED odtworzył natychmiastową publikację szczegółu, dwie ścieżki nieaktualnego wyboru oraz zaokrąglenie czasu stabilizacji. GREEN: pełne EditMode 166/166; końcowy niezależny przegląd bez otwartych uwag.
- Dwie serie przy 2560 × 1440, 537 śladów, ×1 i aktywnym Game View: zbliżenie max 83,92/93,96 ms zamiast 1788,15 ms; oddalenie max 87,71/91,45 ms zamiast 677,33 ms. P95 wzrosło do około 14 ms blisko i 23 ms daleko, bo praca jest rozłożona na kolejne klatki. Powtórka obejmująca pełne 35 s od zmiany kamery ma max 93,96/92,11 ms; niejednoznaczny dodatkowy licznik początku pierwszej serii wyłączono z oceny pełnego przejścia.
- Końcowe 32 kafelki szczegółowe blisko i 397 L3 daleko, brak oczekującej pracy; ilość tekstur i geometrii odpowiada poprzedniemu pomiarowi. Wszystkie cztery standardowe próbki mają focus_fraction = 1. Cache i ShelterGlass.mat zachowane.

Otwarte / dalej:

- Pozostają klatki około 90 ms i brak gwarancji stałych 60 FPS. #10 wymaga jeszcze pełnego czasu startu i materiału demonstracyjnego; pamięć przejściową należy uwzględniać przy dalszym skalowaniu.


## 2026-10-23 — usunięcie pustych slotów materiałów modeli (U, #10)

**Kto:** Kacper Lipiec

**Commity:** lokalne zmiany na `feature/10-demo-benchmark`, bez nowego commitu; baza `aa8a1a3d`.

Zrobione:

- Wyizolowano koszt warstw: ukrycie sieci lub mapy daje niewielką poprawę, a wyłączenie renderowania floty skraca klatkę z około 50 do 7 ms. Tymczasowe usunięcie ośmiu pustych slotów samego Overview daje 14,64/14,73 ms, przy kontroli 49,83 ms.
- Generator zachowuje wyłącznie niepuste podsiatki i odpowiadające im materiały. Przebudowano osiem siatek oraz trzy prefaby; usunięto puste sloty autobusów i przystanków, zachowując geometrię i kolory. [Wyniki i odtworzenie](unity/UNITY_DEMO_PERFORMANCE.md), [raport JSON](benchmarks/demo_render_diagnosis_2026-10-23.json).

Decyzje:

- Poprawiamy koszt pustych slotów zamiast ukrywać całe warstwy w produkcie. Liczba draw calls sama nie wyjaśnia kosztu renderowania floty. Nie zmieniamy poziomów LOD ani oznaczeń źródeł/opóźnień.

Sprawdzone:

- RED: trzy przypadki nowego testu wskazały puste sloty prefabów. GREEN: pełne EditMode 161/161. Niezależny przegląd bez uwag. Osiem części modeli zachowuje identyczne wierzchołki, normalne i trójkąty według użytych materiałów; SHA porównania `5aea1e3224af82a52577b8b82f62eaf0319280225508adb9459b12af9ddd05a8`. ShelterGlass.mat zachowany bajt w bajt, cache nietknięty.
- Zapisane prefaby, aktywne Game View, 2560 × 1440: blisko mediana/p95 6,06/8,93 ms; daleko 15,24/19,92 ms wobec bazowych 50,73/67,94 ms. Dziesięć poprawnych prób diagnostycznych i dwa pomiary końcowe mają focus_fraction = 1; jedną próbę w tle odrzucono i zachowano w raporcie.

Otwarte / dalej:

- Przycięcia przy ładowaniu szczegółów nadal osiągają 1,79 s. Synchroniczne wczytanie L0 i dopasowanie OSM przekraczają budżet pojedynczej klatki; wymagają osobnej poprawki. Brak gwarancji stałych 60 FPS i pełnego czasu startu. #10 pozostaje otwarte; PR i commit dopiero na żądanie użytkownika.


## 2026-10-23 — pomiary wydajności pokazu Unity (U, #10)

**Kto:** Kacper Lipiec

**Commity:** pomiar bazy `aa8a1a3d`; dokumentacja i fragmenty diagnostyczne lokalnie, bez nowego commitu.

Zrobione:

- Zapisano 10 prób na pierwszym planie: 179 blisko/daleko z budynkami i bez, po dwa powtórzenia, oraz pełne miasto z nagraniem 537 pojazdów. Dodano [raport i odtworzenie](unity/UNITY_DEMO_PERFORMANCE.md), [liczby i kontekst](benchmarks/demo_performance_2026-10-23.json) oraz fragmenty diagnostyczne poza Assets.

Decyzje:

- Nie zmieniamy kodu wydajnościowego przed wyizolowaniem kosztu sieci i przycięć LOD. #10 pozostaje otwarte; p95 szerokiego miasta to 67,94 ms mimo braku budynków. Widoczność budynków nie jest pomiarem zwalniania pamięci.

Sprawdzone:

- Wszystkie 10 raportów ma dodatnią liczbę próbek, viewport 2560 × 1440, poprawne liczniki renderowania oraz context.valid i focus_fraction = 1. Zrzuty lokalne sprawdzono wizualnie. Typowy p95 sceny 179 wynosi 5,15–7,30 ms, lecz maksimum osiąga 1827,71 ms również bez budynków. Ostrzeżenie Graphics Ring Buffer wymaga dalszej diagnozy.
- Przywrócono scenę BusReplayComparison179 poza Play Mode. Cache Unity i lokalny ShelterGlass.mat zachowane.

Otwarte / dalej:

- Pomiar geometrii sieci z osobnym wyłączeniem renderowania, profilowanie przycięć, pełny czas startu, zrzut bliskiego 179 i nagranie ruchu. Dodatkowa próba bez sieci nie wystartowała po utracie aktywności okna i nie weszła do wyników.


## 2026-10-23 — budynki LoD1 w scenach DES i porównania city_179 (U, PR #61)

**Kto:** Kacper Lipiec

**Commity:** `45d686be` (integracja main z budynkami i fixami), commit z tym wpisem.

Zrobione:

- Rozszerzono eksport budynków o istniejącą paczkę miasta: sprawdzane są SHA danych NMT, zgodność układu i wysokości, faktyczny obszar wybranych kafelków oraz granice między kafelkami. Podstawy uwzględniają wszystkie LOD terenu; dachy zachowują bezwzględną wysokość LoD1.
- Dodano odczyt rozpakowanych arkuszy przez `--gml-dir`, z listą SHA źródeł w metadanych. Wykorzystano istniejące 90 arkuszy LoD1 2024 (571727933 B), bez nowej kopii ZIP. Pierwsza próba pobrania ZIP została prawidłowo odrzucona przez walidację: serwer zwrócił HTML „Request Rejected”; następnie użyto istniejących plików GML.
- Osobna paczka `buildings_city_179` zawiera 10792 budynki, w tym 109 z dziedzińcami, w 310 siatkach: 1150833 wierzchołki, 18417048 B. Obie sceny `BusReplayDes179` i `BusReplayComparison179` wskazują tę paczkę. Przycisk „Budynki” i B są niezależne od OSM, GPS/DES i scenariusza.
- Zachowano dawny wariant terrain, mały fragment miasta i osobne stare sceny. Zaktualizowano instrukcje, checklistę i [raport kontroli](benchmarks/city179_buildings_2026-10-23.json).

Decyzje:

- Wspólny eksporter brył korzysta z adaptera terenu/miasta. Paczka miasta zapisuje `surface_kind: city` i SHA `city.json`; Unity odrzuca inny rodzaj podłoża, SHA, datum lub odniesienie wysokości. Brak budynków nadal nie zatrzymuje replayu.
- Budynki w pamięci są grupowane po 250 m i korzystają z odrzucania rendererów poza kadrem; osobny streaming budynków i benchmark całego miasta pozostają poza zakresem pokazu linii 179. Przełączenie scenariusza nie przebudowuje zabudowy.

Sprawdzone:

- RED: trzy nowe testy eksportu miasta i test parsera Unity wykazały brak obsługi city; test katalogu odtworzył wcześniejsze wymaganie ZIP-a. GREEN: 27 testów ingest/eksportu budynków, pełne `uv run pytest -q` 560/560 (137,54 s), Ruff bez uwag oraz Unity EditMode 158/158.
- Play Mode w obu scenach: miasto gotowe, 10792 budynki i odpowiednio dwie/jedna warstwa replayu, działający przełącznik budynków i niezależne OSM, zachowanie obiektu zabudowy po zmianie scenariusza; porównanie zachowało flotę GPS i godzinę. Z góry/z ukosa bryły pokrywają zabudowę przy AGH i Muzeum Narodowym; polskie litery czytelne. Zrzut lokalny: `unity/Logs/city179-buildings-near.png`.
- Wszystkie 310 plików siatek mają zgodne SHA. Próbka edytora DES: 2382 postępujące klatki w 8,002 s, wysokość kamery 650 m; to kontrola działania, nie systematyczny benchmark ani gwarancja FPS na pierwszym planie. Podczas pierwszego ładowania odnotowano pojedyncze ostrzeżenie Graphics Ring Buffer; po ponownym uruchomieniu sceny konsola bez błędów i ostrzeżeń.
- Niezależny przegląd integracji: bez otwartych usterek. Lokalny `ShelterGlass.mat` poza zakresem; cache Unity i surowe dane zachowane.

Otwarte / dalej:

- #10: powtarzalny pokaz i pomiar wydajności, opcjonalnie streaming budynków. Rozszerzenie zabudowy na całe miasto nie jest częścią tego eksportu.



## 2026-10-23 — trwałe polskie znaki w interfejsie Unity (U)

**Kto:** Kacper Lipiec
**Commity:** commit z tym wpisem.

Zrobione:
- Dodano statyczny atlas `Replay UI SDF` na bazie istniejącego Liberation Sans i ustawiono go jako domyślny font TMP. Atlas zawiera 218 znaków, w tym pełny polski alfabet w obu wielkościach oraz symbole przycisków i opisów scenariuszy.
- Dodano test regresji sprawdzający obecność zapisanych glifów, ich niepuste prostokąty i rzeczywiste piksele atlasu dla polskich liter i symboli sterowania.

Decyzje:
- Polskie litery są zapisane w głównym atlasie, ponieważ dynamiczny atlas zastępczy był pusty, a komponenty nadal pamiętały odwołania do jego glifów. Statyczny atlas usuwa zależność tych napisów od dynamicznego fontu zastępczego. Zachowano istniejącą czcionkę źródłową i jej licencję.

Sprawdzone:
- Przed poprawką: 148/149 testów EditMode, nowy test wykazał brak zapisanego glifu „ą”. Po poprawce: 149/149 testów przez Unity MCP, bez pominięć.
- Ponownie uruchomiono `BusReplayComparison179` i wizualnie sprawdzono „Zakłócenie”, „Opóźnienie może”, „dalszą trasę”, „GPS — koło” oraz „Od początku”; zrzut lokalny `unity/Logs/polish-font-fixed.png`. Kontrolki używają `Replay UI SDF`.

Otwarte / dalej:
- Cache Unity pozostał nietknięty; podgląd sceny został ponownie uruchomiony.


## 2026-10-23 — porządkowanie lokalnych duplikatów i nieużywanych eksportów (U/N)

**Kto:** Kacper Lipiec

**Commity:** dokumentacja w commicie z tym wpisem; lokalne dane są ignorowane przez Git.

Zrobione:

- Po zgodzie użytkownika zdeduplikowano 6353 dodatkowe kopie identycznych plików w przetworzonych danych kalibracji, walidacji, scenariuszy i eksportów: 1851608502 bajty. Użyto kopii APFS copy-on-write, które współdzielą bloki danych, lecz zachowują niezależność późniejszych zapisów i wszystkie dotychczasowe ścieżki.
- Usunięto nieużywaną generację mapy `city_krakow/generations/6551d1a0402474440296` oraz stare JSONL/meta replayów `2026-10-14_pilot_simpy_s0` i `2026-10-14_179_m3_c1_simpy_s0`. Źródłowe zdarzenia symulacji zachowano; nagłówki usuniętych eksportów zarchiwizowano w lokalnym audycie. Aktywne sceny i katalog scenariuszy nie wskazywały tych plików.
- Pomiar wolnego miejsca przed i po operacji: wzrost o 2088960000 bajtów (około 2,1 GB); wynik obejmuje też bieżącą aktywność systemu. Podsumowanie: `docs/benchmarks/storage_cleanup_2026-10-23.json`; pełny plan, hashe i dziennik operacji: `data/processed/cleanup_audit/2026-10-23/`.

Decyzje:

- Zgodnie z doprecyzowaniem użytkownika Unity pozostało otwarte; nie usuwano `unity/Library`, `unity/Temp` ani `unity/Logs`. Zachowano także surowe dane, środowisko `.venv`, historię `.git`, aktywne generacje obu map i bieżącą parę scenariuszy.
- Współdzielenie bloków APFS zamiast twardych dowiązań zachowuje niezależne pliki raportów również przy późniejszym zapisie. Przed operacją potwierdzono działanie copy-on-write na plikach próbnych, a każdą podmianę wykonano atomowo po sprawdzeniu SHA256.

Sprawdzone:

- 6353 podmienione pliki mają tę samą zawartość SHA256 co przed operacją; żadnego nie pominięto z powodu zmiany w trakcie audytu. Hash obu aktywnych replayów i manifestów map pozostał zgodny.
- Pełne `check_coverage` obu aktywnych paczek: `city_krakow` 397 kafelków i `city_179` 21 kafelków, kompletne pliki i zgodne sumy kontrolne. Unity nadal działało w Play Mode na `BusReplayComparison179`, z gotową mapą i obiema warstwami.
- Sprawdzono 738 migawek: 734 zgodne. W czterech archiwalnych raportach M4 występował już brak `compare/pairs.csv` (corridor/weekend, final/reviewed); plików tych nie podmieniano ani nie usuwano w porządkowaniu. Nie wykryto niezgodności wprowadzonych przez tę operację.

Otwarte / dalej:

- Osobno można odtworzyć cztery brakujące CSV archiwalnych raportów M4, z kontrolą oczekiwanych SHA. Nie zmieniano manifestów ani wyników eksperymentów, aby ukryć te istniejące wcześniej braki.


## 2026-10-23 — lista wyboru i opisy scenariuszy w Unity (#44, PR #61)

**Kto:** Kacper Lipiec

**Commity:** commit z tym wpisem.

Zrobione:

- Cykliczny przycisk zastąpiono listą rozwijaną `Scenariusz do wczytania`, opisem wybranego wariantu i przyciskiem `Wczytaj`. W obu scenach 179 dodano opisy: bazowy pozostawia zwykłe opóźnienia modelu, a zakłócenie oznacza dodatkowe 120 s na odcinku Konopnickiej → Jubilat w godzinach 07:00–07:30.
- Podpis `Aktywny` i run_id odnoszą się do rzeczywiście wczytanego przebiegu, niezależnie od podglądu na liście. Wybranie aktywnego wariantu wyłącza zbędne ponowne wczytanie; błędne wczytanie zachowuje podgląd do ponowienia próby. Instrukcję zaktualizowano w [UNITY_SCENARIOS.md](unity/UNITY_SCENARIOS.md).

Decyzje:

- Sam wybór opcji pokazuje opis; dopiero jawne `Wczytaj` zmienia flotę. Pozwala to zrozumieć wariant przed kilkusekundowym wczytywaniem i odróżnić wybór od aktywnego stanu. Rozwinięta lista blokuje sterowanie światem, także przy kliknięciu poza nią w celu zamknięcia.

Sprawdzone:

- Unity EditMode: 148/148 zaliczonych, w tym nowe regresje podglądu bez zmiany floty, jawnego zastosowania, aktywnej etykiety i ponowienia po błędzie. Niezależny przegląd bez otwartych usterek.
- Play Mode `BusReplayComparison179`: widoczne obie opcje i pełny opis, wybór zakłócenia pozostawia bazowy run, a `Wczytaj` przełącza DES przy zachowaniu GPS, pauzy i godziny 07:35. Etykieta aktywnego wariantu aktualizuje się, przycisk wyłącza się po zastosowaniu; rozwinięta lista blokuje wejście mapy. Postęp klatek potwierdzony, konsola bez błędów i ostrzeżeń.
- Obie sceny mają te same opisane warianty; zmiana dotyczy UI i konfiguracji scen, bez ponownej generacji danych ani zmiany modelu. Cache fontu wygenerowany przez edytor pominięto.

Otwarte / dalej:

- #10: powtarzalny pokaz i pomiar płynności; synchroniczne wczytywanie eksportu pozostaje jak w poprzednim etapie.


## 2026-10-23 — przełączanie scenariuszy 179 bez restartu Unity (#44)

**Kto:** Kacper Lipiec

**Commity:** commit z tym wpisem.

Zrobione:

- Dodano przycisk `Scenariusz` w `BusReplayDes179` i `BusReplayComparison179`: `Bazowy` / `Zakłócenie +120 s`, podpis aktywnego runu i wymiana floty DES bez przebudowy mapy ani GPS. Kamera, pauza, prędkość, aktualna godzina, skala i widoczność DES są zachowane; zaznaczenie starego DES jest zamykane.
- Dodano odtwarzalny generator `uv run python -m krakbus.viz.scenario_demo`, dwie sparowane trajektorie chronological-v1 dla 179, dnia 14.10.2026 i seeda 0. Użyto istniejącej mechaniki S2: +120 s do u na odcinku 10560 → 11248 w oknach 07:00–07:30. Instrukcja w [UNITY_SCENARIOS.md](unity/UNITY_SCENARIOS.md), pochodzenie i wyniki w `docs/benchmarks/unity_scenarios_2026-10-23.json`.
- Dodano SHA256 JSONL przed wymianą, zgodność pary/seeda/modelu/minimum/GTFS/origin/daty/czasu oraz komunikat pozostawiający działającą flotę przy błędzie. Zakres zegara i podpisy aktualizują się; zakres wykluczający bieżącą godzinę jest odrzucany bez automatycznego przesunięcia czasu.

Decyzje:

- Scenariusz jest przygotowywany w Pythonie; C# przełącza eksporty. Historycznych wyników i rejestrów M3–M5 nie modyfikowano. Parametry M3 w wariancie chronologicznym nadal wymagają ponownej oceny; pojedyncza para służy demonstracji, nie wnioskowaniu statystycznemu.
- Dane pozostają lokalne i ignorowane przez Git; generator nie nadpisuje istniejącej pary. Nie zmieniano sceny małego fragmentu miasta.

Sprawdzone:

- Oba warianty: po 246/246 kursów, 6027 zdarzeń, 15 bloków i 212672 próbek; brak odcinków poniżej 1 s i błędów chronologii. Cztery przejazdy odcinka zostały eksponowane, zmieniły się 32 zdarzenia w czterech kursach, maksymalna różnica opóźnienia 120 s.
- `uv run pytest -q`: 533/533 zaliczonych; `uv run ruff check src tests`: bez uwag. Unity EditMode: 146/146 zaliczonych. Regresje obejmują powrót do bazowego przebiegu, zachowanie zegara/GPS, niezgodność metadanych, brak pliku, uszkodzone wiersze, ucięcie na granicy JSONL i zakres wykluczający bieżącą godzinę.
- Play Mode w obu scenach: postęp klatek, działający przycisk, zachowana godzina 07:35 i kamera, prawidłowa nazwa/run_id. W porównaniu zachowano tę samą flotę GPS i mapę, a powrót przywrócił bazową pozycję/opóźnienie. Samodzielny DES zachował flotę przy celowym braku pliku i poprawnie przełączył się po przywróceniu konfiguracji. Konsola bez błędów; oczekiwane ostrzeżenie z celowego testu braku pliku. Niezależny przegląd bez otwartych usterek po poprawce SHA.

Otwarte / dalej:

- #10: powtarzalny pokaz i pomiar płynności. Wczytanie pełnego eksportu jest synchroniczne; jedno przełączenie trwało 4952 ms na tym komputerze i chwilowo zatrzymuje odtwarzanie. To pojedynczy pomiar, bez wniosku o FPS. Przy przyszłym rozszerzeniu katalogu warto rozważyć cache lub wczytywanie w tle.


## 2026-10-23 — osobny wariant chronologiczny DES i pełny replay 179 (M2/U)

**Kto:** Kacper Lipiec

**Commity:** commit z tym wpisem.

Zrobione:

- Dodano opcjonalne `model.min_travel_s`, walidację dodatniego minimum i jawne `model_variant` w metadanych przebiegu/eksportu. Minimum działa wewnątrz SimPy, fast oraz silnika interakcji, po gamma i przed propagacją na dalsze przystanki oraz pętle.
- Utworzono `configs/replay/179_m3_chronological.yaml` z minimum 1 s i osobny run `2026-10-14_179_m3_c1_simpy_s0`. Obie sceny DES/porównania wskazują nowy plik; małego fragmentu miasta nie zmieniano. Instrukcja i pochodzenie w [DES_179_CHRONOLOGY.md](model/DES_179_CHRONOLOGY.md), hashe i liczby w `docs/benchmarks/des179_chronological_v1_2026-10-23.json`.

Decyzje:

- Wdrożono zatwierdzony przez użytkownika `chronological-v1`; 1 s jest technicznym minimum, a nie empirycznym czasem przejazdu. Dla `null` lub braku pola pozostaje legacy. Parametry M3 są punktem startowym wymagającym ponownej oceny; rejestru i zamrożonych wyników M3–M5 nie zmieniano.
- Nie poprawiamy timestampów po symulacji. Korekta zmienia dynamikę opóźnień; stare runy i pliki replayu zachowano, dane pozostają poza Gitem.

Sprawdzone:

- Dzień 14.10.2026, 179, seedy 0–4: po 246 kursów / 6027 zdarzeń / 15 bloków; zero odcinków poniżej 1 s i zero nakładających się kursów bloku. SimPy/fast: maksymalna różnica 2,3842 × 10⁻⁷ s. Odtworzenie: `uv run simulate --date 2026-10-14 --scope 179_m3_c1 --seed 0 --engine simpy --config configs/replay/179_m3_chronological.yaml` (warianty `--seed` i `--engine` zgodnie z raportem).
- Seed 0: eksport 246/246 kursów, 212672 próbki, zero niepoprawnych kursów, brakujących odcinków i rozłączonych transferów. Unity: obie sceny ładują run, postęp klatek/zegara, 14 widocznych DES o 07:30:08, 13 GPS w porównaniu; trzy przyjazdy zgadzają się z pozycjami słupków (0 m błędu float).
- `uv run pytest -q`: 532/532 zaliczonych; `uv run ruff check src tests`: bez uwag. Niezależny przegląd nie zgłosił usterek.

Otwarte / dalej:

- Ponowna ocena kalibracji/walidacji nowego wariantu i skoków animacji na odcinkach ograniczonych do 1 s. Następne zaplanowane zadanie: #44 (przełączanie scenariuszy), później #10 (powtarzalne demo/pomiar).


## 2026-10-23 — diagnoza luk DES 179 na aktualnych parametrach M3 (M2/U)

**Kto:** Kacper Lipiec

**Commity:** commit z tym wpisem.

Zrobione:

- Wygenerowano osobny przebieg `2026-10-14_pilot_m3_replay_v1_simpy_s0` z rozwiązanych warstw rejestru M3 dla 179, bez ponownego dopasowania i bez nadpisywania runu M2.
- Kontrola chronologii wykazała zmianę 46 → 15 niepoprawnych kursów; próbny eksport M3 przyjął 231/246 kursów. Opis przyczyny, pochodzenie modeli i odtworzenie w [DES_179_CHRONOLOGY.md](model/DES_179_CHRONOLOGY.md), mały raport JSON w `docs/benchmarks/`.

Decyzje:

- Nie podłączono niepoprawnego przebiegu M3 do Unity. Zegar procesu SimPy nie cofa się, lecz zapisane opóźnienia nie są dostosowane do ograniczenia zegara; szybka ścieżka odtwarza tę samą nieograniczoną rekurencję.
- Wdrożenie jawnego wariantu chronologicznego z konfigurowalnym minimum czasu przejazdu wymaga osobnej decyzji metodologicznej. Zamrożone modele i wyniki M3–M5 pozostają zachowane; nie uznajemy parametrów M3 za ponownie skalibrowane po zmianie równania.

Sprawdzone:

- M2, seed 0: 48 ujemnych odcinków / 46 kursów, minimum −408,368 s. M3, seed 0: 15 ujemnych odcinków / 15 kursów, minimum −31,859 s; wszystkie odpowiadają dodatniemu rozkładowemu czasowi 60 s, bez nakładania kursów bloku.
- M3, seedy 0–4: odpowiednio 15/21/17/13/19 niepoprawnych kursów. SimPy i fast dla seed 0: maksymalna różnica zapisanych czasów 2,3842 × 10⁻⁷ s.
- `uv run pytest -q`: bazowo 518/518 zaliczonych; ta kontrola nie obejmowała dotychczas chronologii wynikowych czasów przejazdu.

Otwarte / dalej:

- Wybór wariantu naprawy modelu, regresje chronologii i ponowna ocena wyników; do tego czasu aktualizacja plików scen i realizacja przełączania scenariuszy pozostają odłożone.

## 2026-10-23 — poprawki review budynków LoD1 (U, PR #62)

**Kto:** Kacper Lipiec

**Commity:** commit z tym wpisem; osobna gałąź `feature/4-lod1-review-fixes`, PR do `feature/4-unity-lod1`.

Zrobione:

- Nowe archiwum LoD1 przechodzi opcjonalną kontrolę SHA-256, CRC wszystkich plików, obecność GML oraz strumieniową kontrolę XML i elementu głównego CityGML 2.0 przed zastąpieniem działającego cache. Niepoprawny kandydat nie zmienia poprzedniego ZIP-a ani sidecara; pierwsze błędne pobranie nie pozostawia uszkodzonego źródła.
- NoData i minimum wysokości NMT są sprawdzane na czterech węzłach komórek przecinających faktyczny wielokąt budynku. NoData w dziedzińcu lub luce wklęsłego obrysu nie usuwa już poprawnego budynku; niski punkt poza bryłą nie obniża niepotrzebnie podstawy.
- Dodano 12 przypadków regresji i poprawiono wcześniejszy test pobierania, żeby używał prawidłowego ZIP-a zamiast dowolnych bajtów. Uaktualniono instrukcję i checklistę Unity.

Decyzje:

- Walidacja kandydata odbywa się przed atomową podmianą pliku, również przy domyślnym `zip_sha256: null`; samo obliczenie SHA nie wykrywało odpowiedzi HTML ani uszkodzenia archiwum. GML jest czytany bez wypakowywania na dysk, ze zwalnianiem treści zakończonych elementów XML.
- Do kontroli terenu wystarcza konserwatywne minimum węzłów dotkniętych komórek; zachowano odrzucanie budynków rzeczywiście przecinających komórki NoData. Nie zmieniano formatu paczki, scen ani kodu Unity.

Sprawdzone:

- RED przed zmianą kodu: 9 błędów i 14 zaliczonych przypadków. Po poprawkach: 23/23 testy `tests/ingest/test_lod1.py` i `tests/viz/test_export_buildings.py`.
- Pełne `uv run pytest -q`: 541 zaliczonych, bez pominięć (111,76 s), z istniejącym środowiskiem projektu i lokalnym statycznym GTFS podłączonym do izolowanego worktree; importy wskazywały `src` tego worktree. `uv run ruff check src tests`: bez uwag.
- Niezależny końcowy przegląd diffu i regresji: bez otwartych usterek. Główna gałąź pokazu i otwarte Unity pozostały nietknięte; nie usuwano cache ani nie generowano ponownie danych pokazu.

Otwarte / dalej:

- Scalenie poprawek do gałęzi autora, ponowna ocena PR #62 i późniejsze podłączenie budynków do scen DES/porównania opartych na `CityView`. Ten PR z poprawkami nie wykonuje tej integracji.


## 2026-10-23 — budynki LoD1 z Geoportalu na wycinku 179 (U, #4)

**Kto:** trojancoding

**Commity:** commit z tym wpisem.

Zrobione:

- `uv run --group geodata export-buildings`: pobiera archiwum LoD1 2024 powiatu Kraków (`opendata.geoportal.gov.pl/.../LOD1/2024/12/1261.zip`, ok. 29 MB) z sidecarem URL/SHA-256/czas, czyta CityGML prosto z zipa (tylko arkusze przecinające `unity_terrain.bbox`), wyciąga obrysy z dziedzińcami i wysokości podstawy/dachu, a potem zapisuje bryły w kafelkach 250 m z manifestem `buildings.json` i SHA-256 plików. Ustawienia w `unity_buildings` w `configs/config.yaml`.
- Unity: `BuildingsView` sprawdza paczkę i teren, buduje jedną siatkę na kafelek (ściany i dachy jako dwie podsiatki, matowe kopie `Bus.mat`). Przycisk „Budynki” i klawisz B przełączają bryły i atrybucję GUGiK niezależnie od „Mapa OSM” / M. `BusReplayTerrain` ma `loadBuildings=true`; brak lub zła paczka daje komunikat, a replay działa dalej.
- Instrukcja, źródło, format i ograniczenia: [UNITY_BUILDINGS.md](unity/UNITY_BUILDINGS.md).

Decyzje:

- LoD1 2024 z GUGiK zamiast budynków OSM — w obszarze każdy budynek ma zmierzoną wysokość i dokładnie dwie wysokości (podstawa, dach), więc ekstruzja obrysu odtwarza bryłę wiernie; OSM rzadko ma `height`/`building:levels`. LoD2 2017 zostaje opcją.
- Wysokości LoD1 i NMT są w EVRF2007-NH, więc Y = H − `height_origin_m` jak w terenie, bez dodawania gruntu. Podstawa LoD1 leży na najniższym punkcie NMT pod obrysem (mediana −0,02 m), więc obniżamy ją do najniższego węzła NMT pod obrysem minus 0,2 m, żeby na zboczu nie było szpary; nigdy nie podnosimy budynku.
- Budynki przecinające krawędź bbox i stojące nad dziurą NMT są pomijane z licznikiem, zamiast przycinać bryły (otwarta bryła) albo stawiać je nad brakiem terenu.
- Gotowe trójkąty 3D liczy Python, a Unity tylko je wczytuje — orientacja ścian, otwory i podstawa mają testy w pytest, bez triangulacji w C#.
- Osobny przełącznik B zamiast łączenia z M: zachowuje dotychczasowe działanie M i pozwala pokazać ortofotomapę lub mapę z budynkami i bez nich.

Sprawdzone:

- pytest: 529/529 (`--group geodata --group visualization`; `tests/validation/test_cli.py` wymaga pydeck z grupy `visualization`), w tym 11 nowych testów LoD1 i eksportu: ściany na zewnątrz także w dziedzińcu, pole dachu, podstawa względem NMT, NoData/krawędź, kafelki, SHA i generacje. `ruff check src tests` czysty.
- Unity EditMode: 140/140, w tym 7 nowych (`BuildingsTests`). Play Mode przez MCP: wczytano 703 budynki z 710 w bbox (64 na krawędzi i 7 nad NoData pominięte), 16 kafelków, 106 530 wierzchołków, 35 510 trójkątów, 1,7 MB. Na zrzutach z góry obrysy zgadzają się z ortofotomapą przy AGH i Muzeum Narodowym; z ukosa i z poziomu ulicy bez szpar i zapadania. Eksport trwa ok. 1,5 s.

Otwarte / dalej:

- Budynki w scenie całego miasta, wspólna scena i pomiar wydajności: #10.
- Część dziedzińców z ortofotomapy nie ma otworu w LoD1 (dane źródłowe).

## 2026-10-23 — kolor opóźnienia na kołach GPS i rombach DES (U, #8/#9)

**Kto:** Kacper Lipiec

**Commity:** commit z tym wpisem.

Zrobione:

- Koło GPS i romb DES pokazują teraz opóźnienie tym samym kolorem co dotychczasowy znacznik autobusu i legenda. Czarna obwódka, orientacja do kamery i minimalny rozmiar pozostają aktywne w porównaniu i samodzielnym DES.
- Kolor jest własnością renderera konkretnego autobusu; współdzielony materiał nie jest zmieniany. Zaznaczenie, pauza i seek nie zastępują koloru opóźnienia bielą, a postój i brak danych pozostają szare.

Decyzje:

- Kształt rozróżnia źródło, a barwa opóźnienie. Dzięki temu sygnał opóźnienia jest czytelny także wtedy, gdy mały znacznik na modelu jest niewidoczny; malowanie autobusu pozostaje zachowane.

Sprawdzone:

- Unity EditMode: 133/133. Dwa testy najpierw wykazały brak koloru na oznaczeniach, następnie sprawdziły GPS/DES, zielony/czerwony/niebieski, seek wstecz, szary przy postoju i braku danych, niezależność kolorów autobusów i czarną obwódkę.
- Unity Play: romb DES przy opóźnieniu 244,6 s ma kolor zgodny z legendą. Sprawdzono koło GPS oraz obie sceny, odczyt koloru z renderera i zrzuty. Konsola porównania bez błędów i ostrzeżeń.

Otwarte / dalej:

- Bliskie pozycje mogą nakładać symbole; przełączniki źródeł pozostają dostępne.

## 2026-10-23 — poprawki widoczności także w samodzielnym DES (U, #8)

**Kto:** Kacper Lipiec

**Commity:** commit z tym wpisem.

Zrobione:

- `BusReplayDes179` korzysta z tej samej paczki `city_179` co porównanie i startuje z rozmiarem ×2. Samodzielny replay DES otrzymał kontrastowe romby, licznik/przełącznik źródła i przycisk rozmiaru ×1/×2/×4.
- Startowa kamera kadruje pierwszy aktywny autobus. Dotychczasowy widok całej trasy zasłaniał pierwszy autobus dolnym panelem; po wczytaniu mapy model jest widoczny w środku kadru.

Decyzje:

- Samodzielna scena zachowuje wyłącznie DES i pełny zakres czasu przebiegu. Zmiana źródła widoku ani zakresu symulacji nie jest potrzebna do poprawy czytelności; scena porównania zachowuje widok ogólny na starcie.

Sprawdzone:

- Unity EditMode: 131/131. Dwa nowe testy najpierw wykazały brak sterowania DES i kadrowania; po poprawce weryfikują przełączniki bez comparisonFile, skalowanie floty i startową kamerę z zachowaniem widoku ogólnego porównania.
- Unity Play `BusReplayDes179`: start około 04:58, po załadowaniu 21 kafli jeden aktywny i renderowany autobus, automatycznie w środku kadru. Przy 07:30:08 aktywnych 13 autobusów, jedna flota DES, bez GPS. Konsola bez błędów i ostrzeżeń; sprawdzono zrzut startu.

Otwarte / dalej:

- Luki i pominięte kursy roboczego DES pozostają ograniczeniem danych opisanym w instrukcji eksportu.

## 2026-10-23 — czytelne koła GPS i romby DES (U, #9)

**Kto:** Kacper Lipiec

**Commity:** commit z tym wpisem.

Zrobione:

- Zastąpiono cienkie obrysy przy ziemi symbolami zwróconymi do kamery: biały kształt 3 px z ciemnym podkładem 7 px i minimalnym promieniem 14 px przed mnożnikiem rozmiaru autobusów. Koło i romb zachowują rozróżnienie źródeł, a kolor opóźnienia pozostaje na autobusie.
- Dodano shader znacznika w Resources: bez oświetlenia i testu głębokości terenu. Materiały białej linii i czarnej obwódki są współdzielone w obrębie floty i zwalniane razem z nią.

Decyzje:

- Diagnostyka potwierdziła 11/32 punktów przykładowego koła GPS pod NMT oraz stałą szerokość linii 0,6 m. Symbol jest pomocą ekranową, dlatego pozostaje nad mapą i nie jest obrysem pojazdu na powierzchni ziemi.

Sprawdzone:

- Unity EditMode: 129/129. Test przed poprawką wykazał brak kontrastowej obwódki; po zmianie sprawdza dwa obrysy, kontrast, orientację do kamery i minimalny rozmiar przy odległościach 1000 i 15000 m. Zachowano testy źródeł i powiększania obu flot.
- Unity Play: widok bliski i ogólny trasy 179 (wysokości kamery 650/900 i 5000 m), pełne koła i romby na mapie. Sprawdzono zrzuty; konsola bez błędów i ostrzeżeń.

Otwarte / dalej:

- Bliskie pozycje nadal mogą powodować nakładanie symboli; niezależne przełączniki GPS/DES pozwalają odczytać każdą warstwę osobno.

## 2026-10-23 — regulacja widoczności autobusów w porównaniu (U, #9)

**Kto:** Kacper Lipiec

**Commity:** commit z tym wpisem.

Zrobione:

- Dodano przycisk „Autobusy ×1/×2/×4” w scenie porównania GPS/DES, z domyślnym ×2 w `BusReplayComparison179`. Powiększają się modele, oznaczenia źródła i opóźnienia oraz obszary kliknięcia.
- Rozmiar dotyczy obu flot, również ukrytej warstwy; zmiana podczas pauzy zachowuje pozycje i czas. Domyślny rozmiar pozostałych scen pozostaje ×1, a skalowanie znaczników zależne od kamery działa nadal.

Decyzje:

- Wspólny mnożnik zachowuje porównywalną widoczność źródeł. ×2 i ×4 są pomocą do prezentacji; nie oznaczają rzeczywistych wymiarów pojazdów.

Sprawdzone:

- Unity EditMode: 128/128. Nowy test najpierw wykazał brak przycisku, następnie sprawdził cykl ×1→×2→×4→×1, obie floty, ukryte DES, obszar kliknięcia, romb źródła, pauzę i zachowanie pozycji/czasu.
- Unity Play: start ×2, przyciskiem ×2→×4→×1→×2, zgodny rozmiar GPS/DES i niezmienne pozycje oraz czas. Sprawdzono zrzut z czytelnymi przyciskami. Konsola bez błędów i ostrzeżeń.

Otwarte / dalej:

- Powiększone modele mogą się nakładać przy bliskich pozycjach; ×1 przywraca zwykłe wymiary modeli.

## 2026-10-23 — wycinek mapy dla porównania 179 (U, #9)

**Kto:** Kacper Lipiec

**Commity:** commit z tym wpisem.

Zrobione:

- Scena `BusReplayComparison179` korzysta z osobnej paczki `city_179`, zawierającej 21 kafli przecinających pełną trasę 179 z marginesem 300 m zamiast 397 kafli Krakowa.
- Dodano `export-city-corridor`: wybór geometrii wskazanej linii, kontrola origin, SHA i pokrycia NMT, samodzielna paczka ze wszystkimi LOD i atomowa publikacja. Instrukcja zawiera polecenie odtworzenia; dane pozostają poza Gitem.

Decyzje:

- Wykorzystano gotową paczkę miasta bez ponownego pobierania danych. Margines jest w `unity_city.corridor_margin_m`. Całe miasto i dotychczasowy mały fragment zachowują własne sceny oraz dane.
- Kopiowanie wybranych plików pozwala odtwarzać porównanie bez pełnego miasta. Nie zmieniano kodu odtwarzania Unity.

Sprawdzone:

- `uv run pytest -q`: 516/516; po rozszerzeniu testów eksportera jego osobna kontrola: 8/8. Regresje obejmują brak pokrycia, NoData, niezgodny origin, uszkodzenie pliku, samodzielność paczki i zachowanie poprzedniego indeksu przy błędzie.
- Linia 179: kompletne pokrycie korytarza; 2775 pozycji GPS i 166340 widocznych pozycji DES wewnątrz wybranych kafli. Polecenie eksportu i ścieżki w `docs/UNITY_COMPARISON.md`.
- Unity Play: 21 kafli, inicjalizacja widoku ogólnego około 362 ms w pojedynczej próbie; przy t=1791955808 GPS 13 / DES 13. Działają OSM/ortofotomapa oraz niezależne ukrywanie źródeł, konsola bez błędów i ostrzeżeń. Sprawdzono zrzut panelu i mapy.

Otwarte / dalej:

- Czas inicjalizacji nie jest pomiarem FPS ani zimnego startu. Paczkę trzeba ponownie wyeksportować po zmianie geometrii trasy.

## 2026-10-23 — mapa Krakowa w porównaniu GPS/DES (U, #9)

**Kto:** Kacper Lipiec

**Commity:** commit z tym wpisem.

Zrobione:

- Włączono `loadCity` w `BusReplayComparison179`: mapa całego Krakowa, wspólny NMT i profile mostów dla obu flot. Uzupełniono instrukcję, znaczenie liczników i zrzut widoku.

Decyzje:

- Wykorzystano istniejący zestaw `city_krakow`, obejmujący trasę 179; zachowano osobne sceny pilota i małego fragmentu.

Sprawdzone:

- Unity Play: mapa gotowa, 397 kafli, GPS 13 i DES 13 przy t=1791955808; przykładowy DES ma y=31,34 m zamiast płaskiego y=0. Działa przełączanie OSM/ortofotomapy i niezależne ukrycie DES bez zmiany zegara. Sprawdzono zrzut z panelem źródła.
- Konsola: 0 błędów, 1 ostrzeżenie Graphics Ring Buffer.

Otwarte / dalej:

- Akceptacja płynności mapy miasta pozostaje osobnym pomiarem; nie wynika z tej kontroli funkcjonalnej.

## 2026-10-23 — porównanie GPS i DES na wspólnym zegarze (U, #9)

**Kto:** Kacper Lipiec

**Commity:** eccba970 — warstwy, walidacja, sterowanie, scena i regresje; dokumentacja w commicie z tym wpisem.

Zrobione:

- Dodano opcjonalny drugi plik pozycji i dwie niezależne floty sterowane jednym zegarem, pauzą, suwakiem, restartem i prędkością. Osobna scena `BusReplayComparison179` pokazuje GPS i DES 179; pozostałe sceny pozostają bez zmian.
- Przyciski GPS/DES ukrywają tylko wybrane źródło, zachowując aktualność jego danych. Zaznaczenie ukrytej warstwy jest czyszczone. Koło GPS i romb DES są niezależne od koloru opóźnienia; panel pokazuje source, run i dzień obsługi.
- Przed porównaniem kontrolowane są źródła, origin, GTFS, dzień i przesunięcie czasu. Błędna lub brakująca warstwa nie zatrzymuje poprawnej. Dodano odrzucanie niefinitywnych wierszy i zakresów, aby nie psuły wspólnego zegara.

Decyzje:

- Oś pokazu ma zakres GPS; przy braku GPS wyznacza ją DES. Nie przesuwamy czasów na siłę. Surowe identyfikatory pojazdów są rozdzielone między floty: vehicle_id GPS nie jest utożsamiane z blokiem DES. Kurs GTFS może być punktem odniesienia, ale automatycznego parowania nie dodano.
- Scena porównania zachowuje płaskie podłoże pilota #8. Budynki i dalsze rozszerzenie obszaru nie należą do tego zadania. Szczegóły i komendy: [UNITY_COMPARISON.md](unity/UNITY_COMPARISON.md).

Sprawdzone:

- Unity EditMode: 127/127 (1,89 s), w tym północ, niezgodny dzień/origin/GTFS/source, przesunięcie czasu, niefinitywne wiersze i zakresy, identyczne ID obu źródeł, niezależne kształty, przyciski, czyszczenie zaznaczenia i seek ukrytej warstwy. Ruff src/tests bez uwag. Kod Python nie był zmieniany w #9.
- Eksport GPS 179 dla 14.10.2026, 07:30–08:00: 2775 próbek, 15 pojazdów, GTFS `GTFS_KRK_A_20261012_123022.zip`, zakres t=1791955802…1791957599. DES to run z #8, z jawnym pominięciem 46 kursów o niespójnych czasach.
- W rzeczywistym runtime przy t=1791955808 obie warstwy miały po 13 widocznych w danych pojazdów. Przycisk DES ukrywał tylko jego modele i czyścił zaznaczenie; powrót po seek przywrócił pozycję GPS 59 i DES `20261013_1|179-07` z błędem 0 m. Przy brakującym GPS działał sam DES, przy brakującym DES działało GPS. Tymczasowe ścieżki przywrócono bez zapisu.
- Sprawdzono obraz gry z panelem i kontrolkami: 8 wierszy panelu mieści się w 306 px wysokości, bez overflow; poprawny przebieg bez ostrzeżeń i błędów konsoli. Zrzut w instrukcji. Niezależny przegląd zakończony bez uwag Important/Critical po poprawce walidacji czasu i regresjach.

Otwarte / dalej:

- Przebieg DES pozostaje roboczy, a porównanie jest wizualne, bez wnioskowania o jakości końcowej kalibracji. Ograniczenia geometrii i pominiętych kursów z #8 nadal obowiązują. Przełączniki nie przeładowują plików z dysku.
- PR odłożony zgodnie z decyzją użytkownika; zmiany #8 i #9 są lokalnie na `feature/8-des-replay`. Rozszerzenie poza 179 pozostaje w #41.


## 2026-10-23 — replay DES po trasach pilota 179 (U, #8)

**Kto:** Kacper Lipiec

**Commity:** 461ea2f6 — eksport, loader, scena i regresje; dokumentacja w commicie z tym wpisem.

Zrobione:

- Dodano `export-unity --replay --sim RUN --network FILE`, generujący pozycje DES po łamanych sieci z postojami arr/dep, dokładnymi czasami zakrętów, metadanymi źródła i SHA wejść. Domyślny krok i tolerancja łączników są w `configs/config.yaml`.
- Loader obsługuje opcjonalne `visible=false`, dzięki czemu brak geometrii i niepołączone kursy nie powodują przejazdu prostą. Zachowuje run_id, seed, datę i source; stare GPS bez pola widoczności zachowują dotychczasowe zachowanie.
- Dodano osobną scenę `BusReplayDes179` na płaskim podłożu, pozostawiając pozostałe sceny bez zmian. [Komendy odtworzenia i ograniczenia](unity/EXPORT_UNITY.md).

Decyzje:

- Prędkość pomiędzy słupkami jest stała względem długości łamanej, a postoje i czasy zdarzeń pochodzą z DES. To animacja wyniku modelu, bez przenoszenia symulacji do C# i bez deklarowania rzeczywistej prędkości chwilowej.
- Kursy z odwróconą kolejnością czasów są pomijane i identyfikowane w diagnostyce; nie zmieniamy czasów wejściowych. Stan ostatniego przyjętego kursu jest zachowywany również po odrzuceniu kolejnego, aby następny kurs nie nadpisywał poprawnych próbek. Regresję dodano po niezależnym przeglądzie.

Sprawdzone:

- `uv run pytest -q`: 510/510 (110,12 s), w tym 11 nowych testów replayu. Ruff bez uwag. Unity EditMode: 113/113 (5,1 s), w tym ukryty krótki przedział i zachowanie metadanych. Niezależny ponowny przegląd bez uwag Important/Critical.
- Istniejący run `2026-10-14_pilot_simpy_s0`, seed 0, dzień 2026-10-14: z 246 kursów odrzucono 46 zawierających 48 odwróconych odcinków czasu. Dla pozostałych 200 kursów wyeksportowano 166371 próbek 15 bloków, bez brakujących odcinków geometrii. Sieć GTFS `GTFS_KRK_A_20261012_123022.zip`: 47 słupków, 47 odcinków, bez prostych zastępczych. Źródła i duże eksporty poza Gitem.
- Uruchomiono zapisaną scenę, potwierdzono postęp klatek, zegara i pozycji, pauzę, wznowienie, wybór i seek w obie strony. Przy t=1791955808 widocznych było 13 pojazdów. Trzy przyjazdy z surowych zdarzeń zgadzają się z pozycją słupka i modelu (0 m błędu przy precyzji float). Powrót do czasu odtworzył pozycję zaznaczonego bloku. Konsola bez ostrzeżeń i błędów. Testy obejmują również północ, postój, brak geometrii i nakładanie kursów.

Otwarte / dalej:

- #9: wspólny zegar obs/sim, przełączniki i oznaczenia źródeł. Rozszerzenie poza pilota pozostaje w #41. Zapisane SHA są informacją o pochodzeniu; Unity nie wymusza jeszcze ich kontroli.
- Roboczy przebieg ma parametry M2 i niespójne czasy części kursów; eksport ich nie naprawia. Nie traktować demonstracji jako końcowego wyniku kalibracji ani walidacji statystycznej. Przyczyna 48 odwróconych odcinków wymaga oddzielnej analizy modelu. Replay pozostaje przybliżeniem geometrii grafu i stałej prędkości między przystankami.


## 2026-10-22 — S3: częstotliwość 179 i przebudowa obiegów (M5, #31)

**Kto:** Kacper Lipiec

**Commity:** f51ce942d54d — implementacja S3, testy, protokoły oraz wyniki; wpis dziennika w osobnym commicie dokumentacji.

Zrobione:

- Dodano `baseline`, `reblock_control`, `fewer` i `more`, pełne plany dnia/wariantu, lineage, domknięcie oryginalnych bloków i deterministyczną przebudowę z terminalami oraz obrotem 360 s. CRN mapuje zachowane kursy i zdarzenia po ID; nowe kursy mają niezależne stabilne strumienie z lokalnymi parametrami.
- Wykonano S3 na sześciu i 27 liniach, interwencja na 179, dni 06/08/14.10.2026, N=30 na każdy dzień. Łącznie 180 sparowanych replikacji, 720 realizacji i 41 003 460 zdarzeń. Wyniki, hashe i ograniczenia: [WYNIKI_M5.md](results/WYNIKI_M5.md); komendy odtworzenia i aktualizacji: [SCENARIUSZE.md](model/SCENARIUSZE.md).

Decyzje:

- Główna referencja to kontrola przebudowy, a GTFS pokazuje efekt całkowity: samo przeplanowanie zwiększa medianę opóźnienia 179 o 26,78 s. Nie przypisujemy tego efektu samej częstotliwości. Wariant częstszy wobec kontroli skraca W o 18,70 s, ale zwiększa medianę opóźnienia o 23,90 s; przydział algorytmu rośnie z 13 do 17 bloków. To kompromis warunkowy na modelu, nie empiryczna prognoza korzyści ani optimum floty.
- Zakres 27 linii uruchomiono po technicznym pomiarze trzech dni N=1: estymacja pełnego przebiegu 989,46 s z zapasem inicjalizacji, poniżej limitu 20 min. Nie dobierano seedów ani interwencji na podstawie efektów.

Sprawdzone:

- `uv run pytest -q`: 499/499; `uv run ruff check src tests`: bez uwag. Testy obejmują oba kierunki, bloki mieszane, brak terminala/obrotu, horyzont GTFS, mapowanie CRN, własne plany, referencje, NaN, SHA i resume.
- Wszystkie 180 partycji przeszły SHA. Pełne audyty dnia/wariantu mają poprawnych poprzedników, terminale i minimalny obrót; zdarzenia pierwszej replikacji każdego dnia odpowiadają własnym planom. Wznowienie ukończonego korytarza zachowało wszystkie 90 plików zdarzeń bez ponownego zapisu. Sprawdzono raport i wykresy obu zakresów.
- Jeden niezależny przegląd całości: naprawiono po RED→GREEN audyt rezerw z niewłaściwej sieci, pomijanie dni z NaN na wykresie i etykiety pojedynczej referencji innej niż baseline; pełna regresja po poprawkach zaliczona.

Otwarte / dalej:

- S4/S5 i analizy złożoności M5 pozostają otwarte. Drobna optymalizacja: ponowna weryfikacja SHA i odczyt planów przy każdej realizacji; obecne kontrole integralności zachowane. Brak kosztów pieniężnych, pracy kierowców i zajezdni, sprzężenia popytu/pojemności/kongestii. Nowa kalibracja wymaga ponowienia całego kompletu wariantów.



## 2026-10-21 — oddzielne sceny wycinka i całego Krakowa (U, #57)

**Kto:** Kacper Lipiec

**Commity:** commit z niniejszym wpisem.

Zrobione:

- Dodano `Assets/Scenes/BusReplayCity.unity` z własnym GUID i `loadCity=true`. Dotychczasowa `BusReplayTerrain` ponownie ma `loadCity=false`, zachowując NMT, ortofotomapę i OSM małego wycinka 179. Nie trzeba ręcznie przełączać opcji. Uaktualniono instrukcje i listę demonstracji w README.

Decyzje:

- Oddzielne zasoby scen umożliwiają niezależne uruchamianie małej demonstracji i rozszerzonego miasta. Wspólny kod replayu pozostaje współdzielony; dane lokalne pozostają poza Gitem. Nie zmieniano istniejącej listy scen buildu, która nadal uruchamia podstawowy replay.

Sprawdzone:

- Uruchomiono obie zapisane sceny w Unity: `BusReplayTerrain` — `loadCity=false`, NMT i OSM załadowane, 513 pojazdów, bez CityView; `BusReplayCity` — `loadCity=true`, CityView gotowy, 397 kafelków, 432 pojazdy. W nowej scenie potwierdzono postęp klatek i zegara. Konsola bez błędów obu prób. Sceny mają różne GUID. Ponowione Unity EditMode: 111/111 zaliczonych (1,77 s).

Otwarte / dalej:

- Pozostają ograniczenia wydajności całego miasta opisane w [UNITY_CITY.md](unity/UNITY_CITY.md). Rozdzielenie scen nie zmienia wyników dotychczasowego benchmarku.


## 2026-10-21 — optymalizacja mapy miasta i floty (U, #57)

**Kto:** Kacper Lipiec

**Commity:** fd11d59a — implementacja i regresje; dokumentacja w commicie z tym wpisem.

Zrobione:

- Wypalono dalekie warstwy OSM do tekstur, dodano migrację istniejącej paczki bez PBF (`export-city --stage overview`). Lokalna generacja `a5bcd19116cabc7b2895` zachowuje 397 kafelków i pełne pokrycie; poprzednia generacja pozostaje dostępna. Nowe PNG i indeks są publikowane atomowo, z kontrolą SHA.
- Przebudowa LOD czeka na 200 ms spokoju kamery. Modele poza kadrem są ukrywane, dalekie znaczniki odświeżane rotacyjnie, a dane replayu pozostają aktualne co klatkę. Zaznaczenie, seek i zmiana powierzchni wymuszają aktualizację. Przyspieszono sampler zszytych brzegów i odrzucanie odległych profili mostów.

Decyzje:

- Zachowano geometrię bliskich poziomów i stare paczki. Tekstura mapy 256 × 256 zmniejsza geometrię i wywołania rysowania kosztem większej pamięci tekstur. Dodatkowy cache siatek odłożono: wymagałby pamięci, a bramka ruchu ograniczyła zmierzony koszt przejazdu. IO i budowanie pozostają synchroniczne.
- Rozdzielono liczbę pojazdów danych od liczby renderowanych. Model i zegar nie są ograniczane do kadru. Indeks profili mostów zachowuje reguły kontekstu odcinka i niejednoznaczności.

Sprawdzone:

- Python: 473/473 (27 testów miasta), Ruff bez uwag. Unity EditMode: 111/111. Świeży przegląd kodu bez pozostałych uwag Critical/Important po poprawce atomowego zapisu PNG; test regresji obejmuje częściowy PNG i współdzielony stary plik.
- Kontrola paczki: 100% pokrycia, 397 kafelków, brak braków. Oba style obejrzane w Unity. Pauza, wybór autobusu 516/194, seek i zmiana LOD zachowują pozycję i wysokość: przy t=1791955808 Y=4,256378 m na profilu mostu. W zbliżeniu 383 pojazdy danych i 14 renderowanych modeli.
- QHD/M1 Pro, Editor, 5 s stabilizacji +30 s: zbliżenie mediana/p95 7,0/42,8 ms, przejazd 6,2/32,4 ms (wcześniej 97,3/460,2 ms). Całe miasto 129,5/198,0 ms, czyli regresja wobec wcześniejszej serii. Geometria ogólna 121,6→22,5 MiB, trójkąty 6,91→1,99 mln, draw calls 6097→3192, tekstury 49,6→124,1 MiB. [Pełny raport i warunki](unity/UNITY_CITY.md).

Otwarte / dalej:

- Odbiór wydajności całego miasta pozostaje otwarty: niestabilny pełny widok, pojedyncza klatka przejazdu do 1195 ms i ostrzeżenie Metal Graphics Ring Buffer. Niski p95 przejazdu nie gwarantuje braku zacięć. Przebiegi miały inne czasy replayu; powtórzony przejazd zmienił wysokość, a późniejsza próba całego miasta straciła fokus — nie użyto ich do zgodnego porównania.
- Kolejny zakres: przenieść IO/obliczenia poza główny wątek i profilować pełny widok w stabilnych warunkach. Nie oznaczono całości performance jako wykonanej. Ograniczenia mostów, budynki i DES pozostają osobnymi zadaniami.


## 2026-10-21 — mapa całego administracyjnego Krakowa w Unity (U, #57)

**Kto:** Kacper Lipiec

**Commity:** f316d776, 6ce73c12, 2a85368d, 5666cef2, c39813d1, 59ec144f.

Zrobione:

- Rozszerzono wycinek 1 × 1 km na 397 kafelków NMT, ortofotomapy i OSM dla całego miasta. Gotowa lokalna generacja `6551d1a0402474440296` obejmuje 325 680 854,06 m² granicy administracyjnej; pokrycie poprawnymi źródłami wynosi 100%, bez brakujących kafelków.
- Dodano `export-city`, wznowienie z kontrolą SHA zależności i atomową publikację pełnej paczki. Unity utrzymuje widok ogólny i dobiera ograniczony szczegół LOD; wspólne wysokości aktualizują trasy, przystanki i autobusy także podczas pauzy. Zachowano starszy tryb wycinka.
- Dodano 827 przybliżonych profili mostowych z kontekstem odcinka sieci. Opis odtworzenia, źródeł, pomiarów i ograniczeń: [UNITY_CITY.md](unity/UNITY_CITY.md).

Decyzje:

- Zasięg wyznacza relacja administracyjna OSM 2768922, a nie prostokąt aglomeracji. Źródła NMT 2 m i RGB 1 m są eksportowane na zagnieżdżone siatki 257/129/65/33 i tekstury 1024/512/256/128. Lokalne Y pozostaje H−200 m.
- Budżet geometrii podniesiono do 256 MiB po pomiarze około 122 MiB dla samego widoku ogólnego; tekstury mają 256 MiB, szczegół maksymalnie 32 kafelki. Planer pozostawia pamięć na zamianę LOD, a cache uwzględnia opóźnione zwolnienie starego zasobu. Budżet 4 ms jest sprawdzany między całymi kafelkami, bez gwarancji twardego czasu pojedynczej operacji.

Sprawdzone:

- `uv run pytest -q`: 469 zaliczonych; testy miasta 23/23. `uv run ruff check src tests`: bez uwag. Unity EditMode: 104/104 po końcowych poprawkach. Niezależny przegląd bez pozostałych uwag Critical/Important.
- `uv run --group geodata export-city --stage check`: 397 kafelków, `complete=true`, `missing=[]`. Wznowiono cztery timeouty WCS; końcowy timeout to 120 s, trzy próby. Pełny widok renderuje się w scenie `BusReplayTerrain`. Sprawdzono zbliżenia centrum, Nowej Huty, zachodu i południa, pauzę/seek, oba style, zaznaczenie i rzeczywisty autobus 516/194 na profilu mostu. Zachowane tryby `BusReplay` i wycinka NMT/OSM uruchomiono bez błędów, z 512/513 widocznymi pojazdami.

Otwarte / dalej:

- Cel p95≤33,3 ms nie został osiągnięty: w aktywnym Unity p95 wyniosło 73,4 ms dla miasta, 54,9 ms dla zbliżenia oraz 460,2/420,7 ms przy pierwszym/powtórzonym ruchu kamery. Pomiary QHD na M1 Pro i ograniczenia opisano w [UNITY_CITY.md](unity/UNITY_CITY.md); odbiór wydajności pozostaje otwarty.
- 135 nierozstrzygniętych przypadków mostów pozostaje w diagnostyce. Budynki, pełny eksport DES oraz obs/sim są osobnym zakresem. Duże dane nie trafiają do Gita.


## 2026-10-21 — lokalne zakłócenie i hotspot 27 linii (M5 S2, #30)

**Kto:** Kacper Lipiec

**Commity:** fd9886ba3e08 — implementacja, testy, konfiguracje i wyniki S2.

Zrobione:

- Rozszerzono runner o lokalny skok u według stabilnych identyfikatorów przystanków, bez zmiany wspólnych losowań. Dodano ekspozycję, zasięg bezpośredni i przez bloki, macierz osiągalności między liniami, profile i jawne cenzurowanie czasu powrotu.
- Ukończono S2 korytarza i 27 linii: po 30 replikacji na dni 06/08/14.10.2026, cztery warianty, 180 par, 40 998 960 zdarzeń. Wyniki, SHA, mapy i ograniczenia: [WYNIKI_M5.md](results/WYNIKI_M5.md#s2--lokalny-skok-u-i-zasięg-przez-obiegi-30). Instrukcja: [SCENARIUSZE.md](model/SCENARIUSZE.md).

Decyzje:

- Skoki +120/+300 s przez 07:00–07:30 dotyczą czasu rozkładowego, zgodnie z istniejącym u. `independent` nie generuje automatycznej fali przestrzennej; skutki przechodzą przez kursy i symulowane obiegi. Nie nazywamy podzbioru 27 linii pełnym miastem.
- Próg dotknięcia to 30 s; powrót wymaga trzech obserwowanych okien 15-minutowych poniżej 10 s, po ostatnim obserwowanym przekroczeniu. Brak potwierdzenia to cenzura, nie zero. CI obejmuje Monte Carlo warunkowo na modelu i wybranych dniach.
- Korytarz i podzbiór mają różne miejsca wymuszenia, więc ich kontrast nie izoluje skutku samego rozszerzenia zakresu. Macierz bloków opisuje osiągalność, bez osobnego przypisywania przyczynowego wkładu źródeł.

Sprawdzone:

- 49 testów M5 (14 nowych S2), pełna regresja 446 testów zaliczona, Ruff i kontrola diffu bez uwag. Uwagę review dotyczącą SHA wejść mapy odtworzono RED i poprawiono GREEN.
- Wszystkie 180 par: poprawne SHA, wspólne klucze/seedy, dokładna tożsamość zerowego skoku, monotoniczność z tolerancją 1 µs. Wznowienie korytarza nie zmieniło 90 plików zdarzeń. Raporty i wykresy sprawdzone.
- +300 s: korytarz średnio 14,73 dotkniętego kursu, w tym 2,73 pośrednio; czas powrotu 55,67 min. Podzbiór 27 linii: 33,89 kursu, w tym 4,89 pośrednio; czas powrotu 92 min, CI [85; 102] min. Dokładne definicje i pozostałe CI są w wynikach.

Otwarte / dalej:

- #31: zmiana częstotliwości ze spójną przebudową łańcuchów. S3–S5 i analizy złożoności pozostają otwarte.
- Dane i duże artefakty pozostają lokalne; `ShelterGlass.mat` poza zakresem PR.


## 2026-10-21 — runner scenariuszy, metryki i S1 (M5, #27–#29)

**Kto:** Kacper Lipiec

**Commity:** bd1b2604a716 — implementacja, testy, konfiguracja i wyniki M5.

Zrobione:

- Dodano `run-scenarios`, walidowane YAML, wspólne losowania baseline/interwencji, atomowe partycje, wznowienie z kontrolą hashy i raportowanie bez ponownej symulacji.
- Dodano metryki opóźnień, sigma_e, pętli, wspólnych odcinków i W oraz sparowane CI Monte Carlo.
- Ukończono `m5-s1-v1`: sześć linii, rozkłady 06/08/14.10.2026, 30 replikacji na dzień, baseline i zapas ×0,5/×1/×1,5; 90 par i 8 325 000 zdarzeń. Pełne wyniki, identyfikatory i SHA: [WYNIKI_M5.md](results/WYNIKI_M5.md).

Decyzje:

- S1 zmienia efektywny zapas w regule pętli bez przebudowy GTFS; to wrażliwość modelu, nie gotowy rozkład i koszt floty. Przy skalowaniu występują także długie przerwy w blokach, co ogranicza interpretację operacyjną.
- Użyto oryginalnej zgodnej migawki `m3-a-corridor-v2` i rejestru po fitach M4 `batch-017`; nie obchodzono odmowy dla niezgodnego wsparcia scaleout.
- Nowe dane najpierw można ocenić bez ponownego fitu. Nowa kalibracja wymaga ponowienia baseline i scenariuszy na tej samej nowej wersji; starych wyników nie nadpisujemy.
- CI dotyczy Monte Carlo warunkowo na modelu i dniach, nie niepewności kalibracji; braki wsparcia metryk mają jawny status.

Sprawdzone:

- 35 testów M5, pełna regresja 432 testy zaliczone, `uv run ruff check src tests` bez uwag. Trzy uwagi przeglądu odtworzono RED i poprawiono GREEN.
- Wszystkie 90 par mają poprawne SHA i wspólne klucze/seedy; ×1 daje dokładną tożsamość, a większy zapas nie zwiększa opóźnienia żadnego zdarzenia przy tym samym szumie.
- Efekt ×1,5 na średnią dziennych median opóźnienia: od −4,51 do −29,44 s; ×0,5: od +84,48 do +309,31 s. Raport i wykresy sprawdzone; artefakty pozostają w ignorowanym `data/`.

Otwarte / dalej:

- #30: zakłócenie na korytarzu i hotspot city; #31: zmiana częstotliwości ze spójnymi łańcuchami. Reszta M5 pozostaje otwarta.
- Artefakty w `data/` pozostają lokalne. Zmiana Unity `ShelterGlass.mat` poza zakresem PR.

## 2026-10-21 — scalenie main do M4 (PR #50)

**Kto:** Kacper Lipiec **Commity:** b5778b4b (M4), 08c41bf8 (main)

Zrobione:
- Scalono aktualny main do feature/m4-validation, zachowując komplet wpisów M4, OSM i #51 w dzienniku oraz zmiany konfiguracji i zależności obu gałęzi.

Decyzje:
- Konflikt dziennika rozwiązano przez zachowanie obu zestawów wpisów; nie zastępowano jednej historii drugą. Format akapitów bez fizycznego zawijania pozostaje zachowany.

Sprawdzone:
- Wszystkie nagłówki wpisów z obu gałęzi zachowane; brak znaczników konfliktu i nierozwiązanych plików w indeksie. Pełny suite z grupami geodata/visualization: 397 passed w 65,12 s; Ruff i git diff --check bez błędów.

Otwarte / dalej:
- Scalenie PR #50 do main po kontroli CI.

## 2026-10-20 — poprawki po review OSM i scalenie main (#52, U)

**Kto:** Kacper Lipiec
**Commity:** commit scalający z niniejszym wpisem, baza OSM 078d865

Zrobione:
- Zachowano warstwy nad poprawnymi komórkami NMT na granicy NoData: komórkę trójkąta wskazuje jego środek, a współdzielone wierzchołki mogą korzystać z tej komórki, gdy standardowy sampler wybiera brakującego sąsiada.
- Odświeżanie PBF pobiera plik tymczasowy i sprawdza SHA-256 oraz nagłówek przed zastąpieniem źródła. Błędy zachowują poprzedni PBF i metadane; cache snapshotu unieważnia zmiana SHA-256.
- Scalono aktualny main, zachowując oba wpisy dziennika w konflikcie (#51 i OSM #5).

Decyzje:
- Walidacja NoData dotyczy komórki trójkąta, aby nie tworzyć dodatkowych dziur na jej współdzielonych krawędziach; trójkąty nad nieważnymi komórkami nadal są pomijane.
- Poprawki trafiają do osobnego PR kierowanego na feature/5-unity-osm, aby aktualizacja #52 była osobno przeglądalna.

Sprawdzone:
- Python: 317 passed, 5 skipped (brak lokalnych danych raw_A/static), w tym 37 testów OSM; Ruff src/tests: bez błędów. Unity EditMode BusReplay.Tests: 79/79 passed, w tym dwie nowe regresje NoData.
- Regresje odświeżania: błąd sieci, niezgodne SHA-256 i błędny nagłówek zachowują źródło i metadane; poprawne odświeżanie je aktualizuje.

Otwarte / dalej:
- Scalenie PR z poprawkami do gałęzi #52, potem #52 do main. Ocena wizualna w Play Mode nie była powtarzana.

## 2026-10-20 — warstwy OSM w replayu Unity (U, #5)

**Kto:** trojancoding
**Commity:** 5abd76e, a9d0957, e4c2b6f, 8bee6c7, d3d9bfe, ecc27e8, f499562, fa9c8c8, da9dd61 oraz poprawka po recenzji (obszary highway)

Zrobione:
- `uv run --group geodata export-osm`: lokalny PBF Geofabrik → snapshot obiektów z obszaru terenu (`data/osm/179_muzeum/`) → warstwy jezdni, obwódek, chodników, zieleni i wody w układzie replayu → siatki w kafelkach 250 m z manifestem `osm.json` w `StreamingAssets/data/osm_179/`. Projekt i plan w `docs/superpowers/specs|plans/2026-10-20-unity-osm*`.
- Unity: `OsmView` osadza warstwy na samplerze terenu w stylu mapy (przygaszona, odbarwiona ortofotomapa, białe jezdnie, zieleń, pomarańczowe trasy), przycisk „Mapa OSM” i klawisz M, atrybucja „© OpenStreetMap contributors”, nieblokujący komunikat przy braku/niezgodności paczki. Włączone w `BusReplayTerrain`; `BusReplay` bez zmian. Instrukcja, tabele i ograniczenia: [UNITY_OSM.md](unity/UNITY_OSM.md).

Decyzje:
- Geofabrik zamiast Overpass — Overpass kilkakrotnie odrzucał zapytania z powodu przeciążenia i odradza automatyczne użycie. Powtarzalna jest procedura, nie identyczne dane (`-latest` zmienia się codziennie); SHA-256 i data danych w metadanych, opcjonalne wymuszenie `unity_osm.pbf_sha256`.
- Wygląd: styl mapy wybrany z trzech makiet na prawdziwych danych (subtelny nalot, mapa, kontury) — najczytelniejszy. Szare trasy ginęły na białych jezdniach, więc przy włączonej mapie trasy są pomarańczowe (kopia materiału, asset bez zmian).
- Szerokości jezdni: `width` → `lanes` × 3 m → umowna tabela klas; tunele, `layer<0` i drogi w budowie pomijane.
- Obszar zostaje 1 km² terenu #3 (bez Wisły i mostów) zgodnie z kolejnością toru U; eksporter przyjmuje dowolny bbox i kafelkuje wynik pod #10.
- Problem z paczką OSM nie zatrzymuje replayu (w odróżnieniu od terenu); paczka pamięta SHA-256 manifestu terenu, dla którego powstała.
- Trójkąty warstw mieszczą się w trójkątach siatki NMT (przekątna SW–NE, osobne kroki x/z 3,9446/3,9557 m) — pierwsza wersja z jednym krokiem pokazywała teren przebijający przez jezdnie.

Sprawdzone:
- `uv run --group geodata pytest -q`: 310 passed, 5 skipped (brak `data/raw_A/static`); `uv run ruff check src tests`: bez błędów. Unity EditMode `BusReplay.Tests`: 77/77 (MCP run_tests).
- Dane z `2026-10-19T20:21:11Z` (PBF SHA-256 `8b7ac51fa675…`): 1953 obiekty, 98 siatek, 193 257 trójkątów; eksport z cache ok. 14 s, pierwsze pobranie z wycięciem ok. 1,5 min.
- Play Mode (Linux, Unity 6000.6.6f1): zgodność z ortofotomapą przy Al. Mickiewicza, Muzeum Narodowym i AGH; brak przebijania terenu z 35/60/220 m; widok z 2000 m czytelny; przycisk przełącza warstwy, atrybucję i teksturę w obie strony; brak `osm.json` i ponowny `export-terrain` dają komunikat, replay działa. Zrzuty w `docs/images/osm_179_*.png`. Klawisz M nie był wciskany syntetycznie (ta sama ścieżka co przycisk).

Otwarte / dalej:
- W obszarze prawie nie ma wody (jeden staw) — Wisła z rozszerzeniem terenu i mostami (#10). Inne style mapy jako dodatek do `OsmStyle`. Budynki (#4) położą się nad warstwami OSM.

## 2026-10-20 — akapity Markdown i globalna reguła agenta (M0, #51)

**Kto:** Kacper Lipiec

**Commity:** commit z niniejszym wpisem (issue #51)

Zrobione:
- Usunięto 228 zbędnych przełamań linii w 18 śledzonych plikach Markdown. Zachowano treść, listy, tabele, bloki kodu i jawne przełamania Markdown.
- Do globalnego `~/.codex/AGENTS.md` dodano zakaz fizycznego zawijania akapitów we wszystkich projektach, przy tworzeniu i edycji `.md`; formatter ma zachowywać akapity w jednej linii.
- Tę samą zasadę zapisano w repozytoryjnym `AGENTS.md`, aby otrzymali ją także pozostali agenci i członkowie zespołu po pobraniu zmian.

Decyzje:
- Reguła jest w globalnym pliku instrukcji Codex, aby obowiązywała również poza tym repozytorium. Dotychczasowe globalne instrukcje pozostawiono.
- Zmiany istniejących dokumentów ograniczono do formatowania; `TEMAT.md` pozostawiono bez zmian zgodnie z instrukcją projektu. Zachowano zastane zmiany robocze.

Sprawdzone:
- Parser CommonMark z obsługą tabel: identyczny wynik renderowania przed i po połączeniu linii dla każdego zmienionego dokumentu, z normalizacją wyłącznie miękkich przełamań do spacji. Kopie wejściowe i skrypt weryfikacji są lokalnie w `/tmp/krakbus-issue51/`.
- Aplikacja dołączyła nową globalną regułę do instrukcji bieżącej rozmowy po zapisaniu pliku.

Otwarte / dalej:
- Włączenie zmian do `main` przez PR do zgłoszenia #51. M4 jest w osobnym PR #50; stare kopie robocze usunięto przed przygotowaniem commita #51. Osobna zmiana materiału Unity pozostaje poza commitem.

## 2026-10-20 — walidacja M4, kalibracja sieci i draft AGH

**Kto:** Kacper Lipiec **Commity:** 82b79640 — walidacja M4 i kalibracja kolejnych linii

Zrobione:
- Ukończono ocenę korytarza, baseline’y, ablacje, warunkową diagnostykę efektu dnia, oryginalne LOO i porównanie historycznych interakcji. Weekendy 10–11.10 oceniono oddzielnie: 23 194 przyjazdy, obok 61 710 przyjazdów valid.
- Pełna sieć: 60 przebiegów i 13 130 120 zdarzeń; graf par blokowych, kontrole, profile wspólnych odcinków i pętle. Wyniki, w tym brak przekonującego zaniku korelacji po rozcięciu bloków, zapisano w WYNIKI_M4.md.
- Kolejka m4-scaleout-v2 ukończyła 26 nowych fitów po 64 próby i wykorzystała zweryfikowany fit 179: 27 modeli, 50,3612% z 694 572 dobrych przyjazdów calib. Nowy rejestr pozostaje w artefakcie, poza aktywnym configs/calib.
- Ocena post_route_fit objęła 209 588 przyjazdów valid. Pełnodobowy smoke city ukończył po 218 758 zdarzeń na wariant z 27 modelami lokalnymi i 133 grupowymi.
- Dodano niezmienne raporty HTML/PNG/CSV/parquet, mapy pydeck, Marey i krzywe pętli; instrukcję WALIDACJA.md oraz odświeżenie danych bez przebudowy treningu.
- Powstał draft docs/raport zgodny z ośmioma rozdziałami wzorca AGH SSD; liczby i figury eksportowane z raportu, PDF skompilowany i obejrzany.

Decyzje:
- Coverage liczy wyłącznie ukończone indywidualne fity. Wspólne dopasowanie korytarza i fallback grupowy nie zwiększają tego wskaźnika.
- Parametry global/groups i zamrożone LOO pozostają bez zmian; nowe modele mają osobną ocenę post_route_fit. Kontrast RMSE z LOO jest opisowy (3 vs 10 seedów), bez strojenia na valid.
- Proces kalibracji używa archiwum kodu i budżetu, by równoległe prace nad raportem nie zmieniały checkpointów.
- Obserwowane pętle wymagają zgodnego pojazdu; po review usunięto 11 par korytarza i 54 pary city ze zmianą autobusu. Metryki przeliczono z identycznych predykcji, bez ponownego DES/fitu. Sigma_e opisuje błąd odstępu między kursami.

Sprawdzone:
- Pełny suite: 360 passed w 53,01 s; ruff check src tests i git diff --check bez błędów.
- Niezależny review i fix pass: poprawiono wsparcie pętli, pusty zakres, niekompletny raport warunkowy oraz etykietę sigma_e; reprodukcje RED→GREEN. Ponowny przegląd nie znalazł błędów blokujących.
- Potwierdzono identyczne SHA zachowanych prognoz po rescore; poprawne wsparcie pętli: 1656 par korytarza i 16 289 city.
- Kompilacja w edytorze i Tectonic, kontrola polskich znaków, tabel i figur PDF; lokalny podgląd HTML i map. Artefakty i komendy w WYNIKI_M4.md/WALIDACJA.md.

Otwarte / dalej:
- Nowe kompletne dni out-of-time i specjalne oczekują na dane; 15.10 pozostaje provisional.
- Pozostałe fity sieci należą do M6, scenariusze do M5. Fit lokalny nie gwarantuje poprawy predykcji: RMSE sześciu dawnych linii LOO poprawiło się na 194/494, wzrosło na pozostałych czterech.

## 2026-10-20 — wejścia, artefakty i pierwsze oceny M4

**Kto:** Kacper Lipiec **Commity:** zmiany robocze na feature/m4-validation, bez commita

Zrobione:
- Dodano pakiet validation: jawny protokół, kontrolę calib/valid i GTFS, niezmienne partycje oraz CLI validate-model z etapami audit/predict/compare i wznowieniem po zgodnej tożsamości.
- Uruchomiono m4-temporal-v1 na 61 710 poprawnych przyjazdach valid dla korytarza i m4-loo-v1 na 55 185 przyjazdach sześciu chronionych linii, z oryginalnych zamrożonych predykcji. Metryki, krzywe, pętle, bootstrap dni i zmienność MC zapisano w artefaktach; szczegóły w WYNIKI_M4.md.

Decyzje:
- Protokół jawnie zawiera dni calib i wykluczenia LOO, aby również publiczne API baseline'ów mogło odmówić treningu na obcych dniach i liniach.
- W treningu zachowano poprawne odjazdy bez przyjazdu; bank początków korzysta z odjazdów calib. Punktowa ocena przyjazdów zachowuje dotychczasowe wsparcie.
- Przerwane niepełne partycje można odbudować po zachowaniu diagnostyki; gotowych lub uszkodzonych wyników nie nadpisujemy.

Sprawdzone:
- Pełny zestaw po pierwszych modułach: 314 passed (68,53 s), bez skipów po dołączeniu grupy geodata. Następne testy regresji banku początków: RED→GREEN; aktualnie 31 testów M4 passed.
- Audit, predykcja i porównanie wykonane przez CLI; freeze LOO zaakceptowany. Brak fitu na valid, brak zmian modeli M3, brak commitów data/ i TEMAT.md.

Otwarte / dalej:
- Dokończenie porównania baseline'ów po poprawce banku początków, następnie ablacje, bloki, batch sieci, wizualizacje i draft raportu. M4 pozostaje w realizacji.

## 2026-10-20 — zatwierdzona specyfikacja i plan wykonania M4

**Kto:** Kacper Lipiec **Commity:** zmiany robocze, bez commita

Zrobione:
- Użytkownik zatwierdził pisemną specyfikację M4. Zapisano [plan implementacji](superpowers/plans/2026-10-20-m4-validation.md) obejmujący dziewięć zadań, interfejsy modułów, testy i uruchomienia eksperymentów.

Decyzje:
- Wspólne kontrakty wejść i artefaktów łączą ocenę czasową, przestrzenną, baseline'y i ablacje. Rozszerzenie sieci korzysta z istniejącego runnera batch zamiast nowego mechanizmu kalibracji.
- Plan ustala przed oceną dziesięć seedów symulacji, 1000 replik bootstrapu dni i cel coverage 50%; implementacja ma zapisać te ustawienia w konfiguracji i manifestach uruchomień.

Sprawdzone:
- Pokrycie wymagań specyfikacji zadaniami planu, spójność interfejsów i obecność testów dla pięciu wskazanych ryzyk. Odczytano rzeczywiste interfejsy simulate, banku empirycznego, CalibrationAPI i batch.calibrate.
- Dokumenty nie oznaczają żadnego eksperymentu M4 jako ukończonego. Zmiana dokumentacyjna nie wymaga ponownego uruchomienia testów kodu.

Otwarte / dalej:
- Przegląd planu i wybór wykonania przez użytkownika, następnie implementacja od protokołu i wejść.

## 2026-10-20 — projekt walidacji M4

**Kto:** Kacper Lipiec **Commity:** zmiany robocze, bez commita

Zrobione:
- Po akceptacji kierunku prac zapisano [specyfikację M4](superpowers/specs/2026-10-20-m4-validation-design.md): pipeline oceny, baseline'y, ablacje, korytarz, rozszerzenie sieci i raport. Dokument oczekuje na przegląd; nie rozpoczęto implementacji ani eksperymentów M4.

Decyzje:
- Główna ocena używa losowanego efektu dnia. Efekt oszacowany z obserwacji valid służy osobnej diagnostyce warunkowej, żeby nie przedstawiać go jako prognozy bez znajomości dnia.
- Nowe kompletne dni otrzymują osobną ocenę out-of-time przy zamrożonym modelu. Wyniki przestrzennego leave-line-out pozostają oddzielone od wyników po kalibracji per linia.

Sprawdzone:
- `ModelRegistry.load(Path("configs/calib"))` i `require_loo_freeze(registry, registry.excluded_routes)` zaakceptowały zamrożenie sześciu linii. Odczytano podział `s-2a3c21f60441e1b2`, manifest `dd5a166abd0e2966`, oraz lokalne `days.csv`: valid 06/08/14.10.2026, weekendy 10–11.10, dzień 15.10 provisional.
- Przejrzano zgodność specyfikacji z API snapshotów, podziałów, rejestru, symulacji i batchy M3. Zmiany dotyczą dokumentacji; nie uruchamiano ponownie testów kodu.

Otwarte / dalej:
- Przegląd pisemnej specyfikacji, następnie szczegółowy plan implementacji. Żadnego punktu wykonania M4 nie oznaczono jako ukończonego.

## 2026-10-20 — modele autobusu i przystanków w Unity (U, #6/#7)

**Kto:** Kacper Lipiec **Commity:** 1ad436d7

Zrobione:
- Własny model przegubowego autobusu inspirowany referencją użytkownika: biało-niebieskie malowanie, zielone akcenty, koła, szyby, drzwi, lusterka i wyświetlacz aktualnej linii. Osobny wskaźnik opóźnienia i zaznaczenia zachowuje malowanie; z daleka działa uproszczony znacznik.
- Prefaby słupka oraz wiaty z szybami, ławką, tablicą i peronem. Sześć konfiguracji przy AGH / UR, Muzeum Narodowym i Jubilacie; nazwy/pozycje z GTFS, yaw/offset/wariant zapisane w JSON. Modele używają samplera NMT. Stare kółka pod wymodelowanymi przystankami wyłączono.
- Prefaby, współdzielone siatki i materiały w Resources/CityModels; oryginalny generator odtwarza je przez menu KrakBus. Minimalny zoom 12 m. Instrukcja, ograniczenia, zrzuty i pomiary w UNITY_MODELS.md; odpowiednie punkty U oznaczone jako wykonane.

Decyzje:
- Jeden umowny typ autobusu dla wszystkich pojazdów sample; przegub wizualny, bez niezależnej trajektorii tylnego członu. Zdjęcia są referencją wyglądu, nie teksturami ani źródłem danych o taborze.
- Wyposażenie i orientacja przystanków są jawnie umowne. GTFS nie potwierdza wiat; dokładne rekonstrukcje pozostają w #43. Fizyczne modele nie rosną wraz z zoomem; skaluje się znacznik i collider wyboru.
- Rozróżnienie obs/sim pozostaje w #9; kolor opóźnienia nie zmienia malowania. Domknięcie miasta i szerszy benchmark pozostają w #10.

Sprawdzone:
- Unity EditMode: 63/63 passed, job 4f2a3b4fcb4d463ea1be6102dec7c498. RED/GREEN dla brakujących modeli, zoomu, pierwszej brakującej linii (nie pokazuje przykładowej 179) i starego znacznika pod peronem (17 → 0 wierzchołków). Review po poprawkach: brak dalszych P1/P2.
- Play Mode: BusReplayTerrain, 537 tracków i 513 widocznych w 40% sample obs_peak30. Sześć modeli przystanków. Przewijanie 35% → 40% podczas pauzy przesunęło autobus 49 o około 485 m, zachowując zaznaczenie i linię 179; raycast trafia collider. Maksymalna różnica Y pivotu widocznych autobusów względem samplera: 0 m. Po wznowieniu zegar i frameCount rosną. Console bez błędów na końcu próby.
- M1 Pro, 2560 × 1440, Editor: po 120 próbek endFrameRendering, 10 rozgrzewkowych pominięto. Widok 650 m: mediana 6,24 ms, 257 draw calls, 593084 trójkąty; 18 m: 5,02 ms, 152 draw calls, 568520 trójkątów. To różne widoki całej sceny, nie porównanie przed/po ani benchmark buildu.
- `uv run --no-sync pytest -q`: 285 passed (84,12 s); `uv run --no-sync ruff check src tests`: bez błędów. Testy i sprawdzanie zmian nie wymagają nowych danych. Przywrócono ustawienie runInBackground=false i automatyczne zmiany assetów fontu; brak zmian w data/ i TEMAT.md.

Otwarte / dalej:
- Ocena wyglądu przez użytkownika i PR dla #6/#7. Przegub dynamiczny, kolejne typy taboru i dokładne modele przystanków nie należą do tej podstawy. Odtwarzanie DES po geometrii tras (#8) i warstwy obs/sim (#9).

## 2026-10-20 — teren NMT i ortofotomapa w replayu 179 (tor U, issue #3)

**Kto:** Bartosz Lech **Commity:** 0a7dacc **PR:** [#48 — teren NMT i ortofotomapa](https://github.com/Kapek432/Symulacja-sieci-autobusowej-Krakowa/pull/48)

Zrobione:
- Dodano `export-terrain`: reprojekcja GeoTIFF-ów z istniejącego `fetch-geoportal` do dokładnego układu replayu; float32 LE, konserwatywna maska NoData, PNG, georeferencja, pochodzenie i SHA-256 w manifeście.
- Dodano scenę `BusReplayTerrain`, loader i siatkę podłoża z ortofotomapą. Autobusy, trasy, znaczniki i etykiety przystanków używają wspólnego samplera wysokości. Powiększanie i zaznaczanie autobusu zachowuje styk spodu bryły z podłożem.
- Lokalnie pobrano cztery kafelki NMT oraz cztery ortofotomapy dla bbox EPSG:2180 `[565800,243600,566800,244600]` przy AGH/UR–Muzeum Narodowym–Jubilacie. Duże dane i pakiet runtime nie są w Git. Dokumentacja odtworzenia, punkty kontrolne i dwa zrzuty są w `docs/UNITY_TERRAIN.md`.

Decyzje:
- Reprojekcja do sferycznego układu `geo.to_xz`, zamiast odejmowania origin EPSG:2180 — zachowuje zgodną orientację autobusów i rastrów. Y = H_NMT − 200 m, datum PL-EVRF2007-NH.
- Podłoże jako mesh z jawnymi dziurami; sampler interpoluje te same trójkąty SW–NE. Osobna scena zachowuje podstawowe demo bez pobierania geodanych.
- Review wykrył utratę dziur mniejszych niż odstęp siatki. Regresje dla pojedynczego piksela NMT i ortho potwierdziły problem; minimum pokrycia footprintów oraz GDAL NoData −1 usuwają go bez dopisywania wysokości.
- Zastanego importu `fcntl` w kalibracji nie portowano na Windows w ramach issue terenu. Zastane ustawienia Unity pozostają poza commitami. Autor commita pochodzi z zalogowanego konta GitHub; brak lokalnego `user.name` uzupełniono jednorazowym `git -c`, bez zmiany globalnych ustawień.

Sprawdzone:
- `uv run --group geodata pytest tests/viz tests/ingest/test_geoportal.py -q`: **80 PASS**, w tym 11 testów eksportera. `uv run --group geodata ruff check src tests`: PASS.
- Unity MCP: **55/55 EditMode PASS**, brak błędów/warnings Console podczas końcowego Play; załadowano finalny pakiet po poprawce NoData.
- Trzy punkty kontrolne: błąd Unity względem H−200 poniżej 0,000002 m; niezależny test zgodności projekcji z `geo.to_xz` do 1 mm. To zgodność obliczeń, nie dokładność NMT.
- W Play zaznaczenie autobusu 49 / linia 179, przewijanie 35%→40% podczas pauzy, zachowanie panelu i styk spodu bryły z terenem; kamera blisko/daleko. Dane źródłowe miały 100% pokrycia, po obrocie prostokąta 96,798% poprawnych węzłów.
- Próba całego Pythona z `--continue-on-collection-errors --tb=short`: **238 PASS, 8 FAIL, 12 collection errors**. Wszystkie 20 problemów wskazuje `ModuleNotFoundError: fcntl` w istniejącym `calib/fit.py`; identyczny import jest na main. Nie deklarujemy całego suite jako zielonego.

Otwarte / dalej:
- Review i merge PR dla #3; nie zamykać issue automatycznie przed review.
- Budynki, otoczenie OSM, model autobusu i przystanki: #4–#7. NMT nie opisuje nawierzchni mostów; wycinek je omija. Poza wycinkiem pozostaje płaski widok sieci, z możliwym skokiem Y przy granicy.


## 2026-10-19 — wzorzec sprawozdania AGH SSD (M7)

**Kto:** Kacper Lipiec **Commity:** 856eb6af (oryginalny wzorzec AGH SSD)

Zrobione:
- Dodano 30 plików z `docs/AGH __ SSD __ dokumentacja projektu/`: źródła LaTeX, styl, parametry, bibliografię, grafiki i referencyjny PDF. Oryginalne materiały zachowano bez zmian; `.DS_Store` pozostał ignorowany.
- Przeczytano instrukcję, źródło główne, wszystkie osiem rozdziałów, styl, parametry i strony pomocnicze oraz treść referencyjnego PDF. Issue #46 opisuje teraz obowiązujący schemat, zakres adaptacji i kryteria ukończenia. M7 odsyła do wzorca; nie oznaczono treści raportu jako gotowej.

Decyzje:
- Sprawozdanie powstaje w LaTeX według ośmiu rozdziałów AGH SSD, z bibliografią. Dotychczasowe tematy M7 stają się podrozdziałami tej struktury; abstrakt pozostaje opcjonalny zgodnie z instrukcją.
- Oryginał służy jako wzorzec, a robocze sprawozdanie ma powstać w `docs/raport/`. Przykładowe metadane, data, równanie, algorytm, tabela, ilustracje i bibliografia wymagają zastąpienia materiałem projektu; data we wzorcu nie ustala terminu oddania.

Sprawdzone:
- Referencyjny PDF: 12 stron A4; odczyt tekstu wszystkich stron i wizualna kontrola spisu treści potwierdziły kolejność rozdziałów oraz podrozdziały realizacji praktycznej. Zgodność wejść `report.tex` z dostarczonymi plikami rozdziałów.
- Archiwum zawiera wymagany styl, logo AGH, pliki parametrów i bibliografię. Zmiana dokumentacyjna; bez modyfikacji modelu, danych i kodu Unity.

Otwarte / dalej:
- Issue #46: adaptacja wzorca do projektu, treść raportu, odtwarzalna kompilacja i kontrola wyglądu finalnego PDF. W tym etapie nie tworzono sprawozdania ani nie potwierdzano kompilacji źródeł wzorca.



## 2026-10-18 — sterowanie czasem replayu Unity (U, issue #2)

**Kto:** Kacper Lipiec **Commity:** c0282a30

Zrobione:
- Panel pauza/wznowienie, powrót na początek, prędkości ×1, ×10 i ×60 oraz suwak całego zakresu eksportu. Przewijanie działa w obie strony podczas pauzy i od razu odświeża flotę oraz dane zaznaczonego autobusu.
- Zegar z walidacją wejść, ograniczeniem przewijania do zakresu i obsługą eksportu z jedną chwilą. Ostatnia próbka jest dostępna przed zawinięciem pętli.
- Gest rozpoczęty nad panelem blokuje kamerę i zaznaczanie mapy również poza panelem, do klatki puszczenia przycisku. Etykiety przystanków omijają panel. Instrukcja obsługi w UNITY_MCP.md, punkt fazy 2 oznaczony jako gotowy.

Decyzje:
- Pauza i restart zachowują wybrane tempo; restart zachowuje również pauzę. Jeden zegar dla całej floty, oparty na Time.unscaledDeltaTime, bez zmiany Time.timeScale.
- UI powstaje w runtime z istniejącego uGUI i Input System. Nie zmieniano sceny, eksportów ani assetów fontu. Suwak nie zapisuje zaokrąglonej wartości z powrotem do zegara podczas samego odświeżania.

Sprawdzone:
- Unity MCP run_tests (EditMode): 47/47 testów passed, job c0ef893682cb4dd88c6ef0b494f569e4. Zakres: zegar, przewijanie w obie strony, natychmiastowa aktualizacja floty/zaznaczenia, przyciski, geometria suwaka, przejęcie gestu i blokady odbiorców wejścia.
- Play Mode w Unity 6000.6.6f1, scena BusReplay, sample obs_peak30 z repo: 537 pojazdów; po skoku na około 75% zakresu porównanie całej floty z próbkowaniem danych dało 0 rozbieżności. Kliknięcia myszy potwierdziły pauzę, ×60, suwak i zachowanie zaznaczenia. Osobne wywołanie przycisków działającej sceny potwierdziło ×1/×10/×60, restart i wznowienie.
- Review wykrył za wysoki uchwyt suwaka; poprawiono go i potwierdzono testem regresji RED/GREEN oraz obrazem Game View.
- `uv run --no-sync pytest -q`: 274 passed (76.30 s); `uv run --no-sync ruff check src tests`: bez błędów. `git diff --check`: bez błędów.

Otwarte / dalej:
- Automatyzacja natywnego przeciągania myszy nie dostarczyła wiarygodnej próby rozpoczęcia gestu na suwaku i zakończenia poza panelem; ten scenariusz pokrywają testy przejęcia gestu i blokad kamery/zaznaczenia, ale warto powtórzyć go ręcznie przed demonstracją.
- Kolejne zadania toru U: pełny eksport z DES, porównanie obs/sim, modele autobusów i przystanków oraz kontekst miasta. M4 pozostaje osobnym torem.


## 2026-10-18 — domknięcie M3: diagnostyka, grupy, batch i zamrożony leave-line-out

**Kto:** Kacper Lipiec **Commity:** dda08506b0492e823de904e5d98d597f11f637e8

Zrobione:
- Profile 48→96 z kontrolą identycznych prefiksów 18 jobów. Odtworzono wszystkie 95 nieważnych punktów Morrisa; osobny projekt dodatniej dziedziny ma 416/416 poprawnych ocen. Warunkowy Sobol: 8 parametrów, 1280/1280 ocen. Rozszerzony wspólny fit 2×128, diagnoza 30 grup MC i osobny 179 z wolnymi parametrami globalnymi. Wyniki i metody zapisano w WYNIKI_M3.md.
- Analiza FE, postoju i blokowania na czystym M1 sześciu linii treningowych; rozszerzenie SimPy o zakres route/stop i kolejkę, z zapisem odjazdów i zegarów oraz testem równoważności przy gamma=0. Cztery warunkowe fity gamma po 16 prób i porównanie wariantów blokowania.
- API per route_id, cache i trwała pula replikacji; bank empiryczny wyłącznie z treningu. Wspólny fit 16 parametrów grupowych, 2×96 prób. Rejestr global→grupa→route i batch 179×64: d spadło z 3.833190 do 2.242950.
- Warstwy opublikowane w configs/calib. Prognozy sześciu odłożonych linii na pięciu dniach calib i trzech valid, po trzy seedy: 601872 zdarzenia i wsparcie dla 48/48 par linia×dzień. RMSE, KS, ogony, sigma_e i slope zapisano po utrwaleniu prognoz. Rejestr lol_frozen sprawdza commit modeli oraz SHA prognoz i wyniku.
- Ustawienia Unity .vscode ignorowane, lokalne pliki zachowane. Nowe CLI zainstalowane; grupa geodata przywrócona po uv sync. TEMAT.md bez zmian, data/ poza Git.

Decyzje:
- Zamrażamy punkt operacyjny expanded1017 (sigma=26.944233 s, rho=0.732930, SD dnia=1.521984 s), bez twierdzenia o unikalnej identyfikacji ani CI parametrów. MC30 pokazuje niepewny ranking bardzo bliskich modeli; profile i rozrzut pozostają w raporcie.
- Bazowo gamma=0 i gain=0: największa warunkowa poprawa przez blokowanie to 1.23%, poniżej wcześniejszego progu 2%. Brak zidentyfikowanego CI gamma; 0–0.1 jest zakresem eksploracji M5. Nominalny zegar M2 pozostaje aproksymacją, a interakcje raportują korekty.
- Grupy GTFS frequent/regular mają próg 1155 s ustalony wyłącznie na treningowych sześciu liniach. Pooled fallback to mediana parametrów lokalnych, nie osobna MLE. Linie 194/494/139/138/123 i 704 wykluczono z fitu i banku; 704 przeniesiono do batcha 3 toru N.
- RMSE valid 241–418 s i zaniżone ogony (szczególnie 704) są jawnym ograniczeniem do M4. Po obejrzeniu OOS nie wybieramy nowego modelu.

Sprawdzone:
- Calib: 05/07/09/12/13.10.2026; valid: 06/08/14.10.2026; manifest dd5a166abd0e2966, split s-2a3c21f60441e1b2.
- Pełny pytest: **274 passed**; ruff i git diff --check poprawne. Końcowy review wykrył obejście blokady przez stare publiczne CLI; naprawiono je wrapperem route_cli i testem RED/GREEN. Po poprawce niezależny review: 20 testów passed, brak dalszych P1/P2.
- Komendy group_fit, batch, leave_line_out i freeze w KALIBRACJA.md. Źródła i konfiguracje eksperymentów są w niezmiennych snapshotach. Pełne SHA i commit w loo_freeze.yaml oraz WYNIKI_M3.

Otwarte / dalej:
- M4: baseline'y, ablacje, przedziały po dniach, ogony i korelacje OOS. N: batch pozostałych linii korytarza i dalsza sieć. U: osobny tor Unity. Ukończenie pipeline'u M3 nie dowodzi dobrej generalizacji modelu.


## 2026-10-18 — profile rho/efektu dnia i ignorowanie ustawień Unity (M3 C)

**Kto:** Kacper Lipiec **Commity:** eksperymenty na implementacji 7e2cac4b; aktualizacja dokumentacji i .gitignore w zmianach roboczych.

Zrobione:
- Dwa kolejne profile funkcji celu: u.rho oraz day_effect_sd_s, każdy 3 punkty × 2 restarty × 48 prób; 576 COMPLETE, zero FAIL. Projekt zapisany przed wynikami w superpowers/plans/2026-10-18-m3-global-profiles.md.
- Wyniki i ograniczenia w WYNIKI_M3.md, komendy w KALIBRACJA.md; plan i milestone odzwierciedlają ukończone pilotaże wszystkich trzech parametrów globalnych.
- Dodano unity/.vscode/ do .gitignore; lokalne pliki pozostają na dysku.

Decyzje:
- Rho: najniższy badany punkt lepszy, lecz leży na dolnej granicy lokalnego zakresu. Efekt dnia: różnica minimów środka/góry 0.04580 mniejsza od rozstępu restartów górnego punktu 0.11859; późna poprawa środka 2.20%. Brak podstaw do zamrożenia lub CI; wybrany B2 nadal refinement617-v1.
- Najpierw osobno zaplanować większy budżet przy stałej siatce, zmianę granic badać odrębnie. Nie używano valid, nie zmieniano objective ani solvera; powtarzane między profilami seedy samplerów nie są dodatkowym niezależnym dowodem.

Sprawdzone:
- `uv run --no-sync profile-calibration --snapshot data/processed/calib/m3-a-corridor-v2 --fit data/processed/calib_runs/refinement617-v1 --parameter u.rho --output data/processed/calib_profiles/u-rho-v1`; analogicznie --parameter day_effect_sd_s i --output data/processed/calib_profiles/day-effect-v1. Calib 05/07/09/12/13.10.2026, manifest dd5a166abd0e2966, DES 101/202/303, 122 cechy i 50 pozostałych parametrów, restarty 817/818.
- Minima rho 3.841460 / 3.871966 / 3.879653; efekt dnia 3.829910 / 3.778923 / 3.733120. Dane, modele i SQLite w niezmiennych raportach poza Git; oba --verify poprawne, PNG obejrzane, wspólne wejścia trzech profili zgodne.
- `uv run --no-sync pytest -q`: 228 passed (45.12 s); `uv run --no-sync ruff check src tests`: bez błędów. Reguła git check-ignore obejmuje trzy lokalne pliki unity/.vscode/.

Otwarte / dalej:
- Budżet/granice profili, dziedzina statystyk globalnych i dalsza identyfikowalność/Sobol; gamma, warstwa grupowa, batche i leave-line-out. M3 nadal In progress; bez commit/push w tym etapie.

---

## 2026-10-18 — zapis implementacji i aktualizacja stanu M3

**Kto:** Kacper Lipiec **Commity:** 7e2cac4b — implementacja kalibracji M3 i diagnostyki parametrów.

Zrobione:
- Zapisano implementację: wersjonowany split/migawki i wspólne S, fit per linia/korytarz, osobna walidacja, checkpoint/resume, ocena stabilności, Morris i porównanie MC, lokalne dopracowanie oraz profile funkcji celu.
- Uaktualniono status M3, plan i README; instrukcja w KALIBRACJA.md, wyniki i ograniczenia w WYNIKI_M3.md. Szczegółowe wcześniejsze wpisy pozostają historią kolejnych etapów przed ich zapisaniem w Git.

Decyzje:
- M3 pozostaje In progress; ukończone narzędzia i eksperymenty nie oznaczają identyfikowalności ani zamrożenia warstw. Wybrany model B2 nadal refinement617-v1, provisional.
- Kod/config/testy i dokumentacja w osobnych commitach, aby dziennik wskazywał konkretny commit implementacji. Dane i artefakty eksperymentów pozostają poza Git.

Sprawdzone:
- Świeże `uv run --no-sync pytest -q`: 228 passed (35.96 s); `uv run --no-sync ruff check src tests`: bez błędów; `git diff --check` i kontrola indeksu bez błędów.
- Wyniki badań odnoszą się do migawki m3-a-corridor-v2, manifest dd5a166abd0e2966, calib 05/07/09/12/13.10.2026. Komendy odtworzenia i ograniczenia opisane w KALIBRACJA.md i WYNIKI_M3.md.

Otwarte / dalej:
- Profile rho/efektu dnia, dziedzina statystyk globalnych, dalszy budżet/identyfikowalność i Sobol, gamma, warstwa grupowa/batche oraz leave-line-out. Brak podstaw do oznaczenia całego M3 jako Done.
- Commity lokalne na feat/m3-implementatntion; bez push. Lokalne unity/.vscode/ zachowane poza commitami.

---

## 2026-10-18 — rejestr wyników M3 i pilotaż profilu u.sigma

**Kto:** Kacper Lipiec **Commity:** zmiany robocze gałęzi `feat/m3-implementatntion`; bez nowego commitu/push.

Zrobione:
- Zbiorczy [WYNIKI_M3.md](results/WYNIKI_M3.md): dotychczasowe badania, wyniki, ograniczenia i decyzje; odnośnik w README i wskazanie aktualizacji po eksperymentach w planie.
- CLI profile-calibration i FixedSpace: stały parametr poza Optuną, ponowne dopasowanie pozostałych parametrów, checkpoint/resume, cache per worker, źródło i zakres przypięte do fitu. Raport zawiera oba restarty, minimum, wariant bez reoptymalizacji, późny postęp/granice, modele i SQLite z SHA oraz PNG/PDF.
- Pilot u.sigma w trzech punktach; aktualizacja planu, instrukcji i checklisty.

Decyzje:
- Profile funkcji celu przy skończonym budżecie, nie likelihood/CI lub dowód identyfikowalności. Pozostałe parametry dopasowane, bez przenoszenia warm-startu między punktami; modele diagnostyczne nie zastępują wybranego best B2.
- Najpierw najbardziej wpływowy globalny parametr u.sigma; profile rho i efektu dnia osobno. Nie odczytywano valid, nie zmieniano S/skal/wag lub granic; progi w configu.

Sprawdzone:
- `uv run pytest -q`: 228 passed; `uv run ruff check src tests`: czysto. RED → GREEN: parametr wyłączony z Optuny i utrzymany w modelu, analityczna syntetyka, przerwanie/resume, baseline/SQLite/model, brak publikacji winnera. Świeży review bez istotnych usterek; po przeniesieniu progów do configu uzupełniono fixture i ponowiono testy. Rzeczywisty pilot pracował na kompletnym configu.
- `uv run profile-calibration --snapshot data/processed/calib/m3-a-corridor-v2 --fit data/processed/calib_runs/refinement617-v1 --parameter u.sigma_s --output data/processed/calib_profiles/u-sigma-v1`; calib 05/07/09/12/13.10.2026, manifest dd5a166abd0e2966, DES101/202/303, 122 cechy, 50 nuisance, restarty817/818, 48 prób per job, 3 procesy. Wszystkie288 COMPLETE.
- Stałe wartości16.354138/19.328146/24.354138; minima d4.138542/3.826312/3.808539. Wariant bez reoptymalizacji4.169801/3.902795/3.876488. Rozstępy restartów0.02905/0.07631/0.06795, po4–7 parametrów blisko granic. Brak flagi poprawy >2% ostatnich12 prób nie jest dowodem zbieżności.
- Wniosek pilota: niski punkt gorszy, różnica dwóch wyższych0.01777 mniejsza od rozstępu ograniczonych restartów. Bez jednoznacznego zamrożenia u.sigma lub przedziału akceptacji.
- --verify raportu poprawne, PNG/PDF obejrzane; izolacja workerów oraz zgodność stałego parametru/modelu/baseline/SQLite sprawdzone we wszystkich6 jobach.

Otwarte / dalej:
- Profile u.rho/efektu dnia, budżet i siatka dla nuisance; identyfikowalność, dziedzina statystyk globalnych, Sobol i reszta M3 nadal otwarte. Każdy kolejny wynik aktualizuje WYNIKI_M3 oraz dziennik.
- Dane/artefakty poza Git, Unity zachowane; bez commit/push/merge.

---

## 2026-10-18 — lokalne dopracowanie dopasowania B2

**Kto:** Kacper Lipiec **Commity:** zmiany robocze gałęzi `feat/m3-implementatntion`; bez nowego commitu/push.

Zrobione:
- CLI refine-calibration: pełny źródłowy best jako nowy baseline, reuse frozen objective bez bootstrapu, zweryfikowane lokalne bounds/środek/ancestry z raportu Morrisa. Crash-safe Optuna/resume i warstwy provisional zgodne z read_run/assess-calibration.
- Dwa niezależne joby 617/618 po 96 od identycznego środka, 51 wolnych parametrów; ocena budżetu48/96, późnego postępu, parametrów i dodatkowych seedów. Docs/plan/checklista uzupełnione.

Decyzje:
- Dalszy fit w wcześniej zbadanym lokalnym zakresie zamiast automatycznej selekcji parametrów z rankingu. To ograniczony fit, nie dowód identyfikowalności całej przestrzeni. Bez valid, przenoszenia trialów lub optymalizacji na dodatkowych seedach.
- Samplery 617/618, budżet 96 i okno 24 zapisane przed wynikami. Źródło przypinane pod blokadą, zwalnianą przed nową optymalizacją; oba kontrakty zgodne poza sampler_seed.
- Warstwy pozostają provisional: poprawa dopasowania jest realna, lecz późny postęp i różne parametry przy bliskich score nie pozwalają jeszcze zamrozić global/group/route.

Sprawdzone:
- `uv run pytest -q`: 226 passed; `uv run ruff check src tests`: czysto. RED → GREEN: baseline best/frozen objective/local bounds, źródło/niekompletny raport/zmiana bounds, resume i zmiana samplera, zgodność read_run/eksportu. Świeży review bez istotnych błędów. Pierwszą asercję surowy JSON vs dataclass poprawiono na porównanie odtworzonych modeli (tuple/list, bez zmiany solvera).
- `uv run refine-calibration --snapshot data/processed/calib/m3-a-corridor-v2 --fit data/processed/calib_runs/corridor-independent-519-v2 --neighborhood data/processed/calib_sensitivity/morris-local10-v1/report --output data/processed/calib_runs/refinement617-v1 --sampler-seed 617 --trials 96`; analogicznie618. Calib 05/07/09/12/13.10.2026, manifest dd5a166abd0e2966, DES 101/202/303, 122 cechy, promień 0.1. Wszystkie 192 COMPLETE, brak wspólnych kandydatów poza baseline.
- Baseline 4.4556429746; best617=3.9027951276 (trial91), best618=3.9520427216 (trial83). Poprawa 12.41%/11.30%, rozrzut minimów1.26%. Przy48 próbach 4.1382886045/3.9520698675.
- `uv run assess-calibration --snapshot data/processed/calib/m3-a-corridor-v2 --runs data/processed/calib_runs/refinement617-v1 data/processed/calib_runs/refinement618-v1 --config data/processed/calib_stability/refinement-v1-config.yaml --output data/processed/calib_stability/refinement-v1/report`: needs_further_work, późna poprawa 617=3.64% (618≈0), rozstępy globalnych parametrów 36.96%–49.65% efektywnych lokalnych bounds; bez globalnej flagi granicy. To nie CI parametrów.
- Dodatkowe DES 404/505/606: baseline 4.5524657894, modele 4.0358049167/4.0564493209; poprawa 11.35%/10.90%, pełne cechy i ranking bez zmian. Sampler617 wybrany treningowo. SHA raportu poprawne, PNG/PDF obejrzany, poprzednie wyniki zachowane.

Otwarte / dalej:
- Dalszy budżet, granice i identyfikowalność lokalnego fitu; Sobol/profile, dziedzina statystyk globalnych, zamrożenie warstw, gamma i leave-line-out. M3 nadal w toku.
- Dane/artefakty poza Git, Unity zachowane. [Instrukcja i wyniki](model/KALIBRACJA.md#b2--lokalne-dopracowanie-najlepszego-fitu).

---

## 2026-10-18 — odporność lokalnego rankingu na ziarna DES (M3 C)

**Kto:** Kacper Lipiec **Commity:** zmiany robocze gałęzi `feat/m3-implementatntion`; bez nowego commitu/push.

Zrobione:
- Jawne --evaluation-seeds w screen-calibration: unikalne nieujemne całkowite seedy rozłączne z treningiem, osobna rekonstrukcja treningowego anchor i ocena na nowych seedach, pełna kontrola resume.
- CLI compare-sensitivity: zgodność fitu/runtime/center/bounds/wersji/dni/design/physical/objective, pełne indeksy bez brakujących parametrów/wyjść; opisowe Spearman i top-k dla d oraz sumy ważonych efektów cech. Immutable raport z tabelami, kodem i PNG/PDF.
- Druga grupa seedów na identycznym lokalnym projekcie oraz porównanie z wcześniejszą grupą; docs/plan/checklista uzupełnione.

Decyzje:
- DES 404/505/606 wobec 101/202/303, bez zmiany trajektorii, granic, środka lub objective. Brak valid/refitu/wyboru nowego modelu. Nowy score środka nie musi być równy treningowemu; oba utrwalone.
- Spearman używa średnich rang dla remisów, top-k alfabetycznej reguły przy remisie granicznym. To miary opisowe; nie ustanawiamy progu „zbieżny”, nie usuwamy parametrów i nie zamrażamy warstw na podstawie dwóch grup.
- Porównanie dopuszcza zmianę kontrolera sensitivity.py potrzebną do obsługi nadpisania seedów; historyczny kod solvera/statystyk/projektu i wszystkie dane muszą być zgodne. Nowy moduł porównania nie jest zależnością generowania wyników DES.

Sprawdzone:
- `uv run pytest -q`: 225 passed; `uv run ruff check src tests`: czysto. RED → GREEN: seedy i anchor, przerwanie/resume z dodatkowymi seedami, zmiana seedów odrzucona; rankingi/ties/stałe rangi, immutable report, zmienione punkty/runtime/wagi, nakładające seedy i brak indeksu odrzucone.
- Świeży review: bez actionable findings, niezależnie 12 testów passed. Pierwszy przebieg testów wykrył równoległą edycję pliku źródłowego; ponowiony po ustabilizowaniu źródeł poprawny.
- `uv run screen-calibration --scope local --evaluation-seeds 404 505 606 --snapshot data/processed/calib/m3-a-corridor-v2 --fit data/processed/calib_runs/corridor-independent-519-v2 --output data/processed/calib_sensitivity/morris-local10-mc2-v1`; calib 05/07/09/12/13.10.2026, manifest dd5a166abd0e2966, 51 parametrów, promień 0.1, design/bootstrap 731/732, 8 trajektorii/4 poziomy, 1000 resampli/95%, 3 procesy. Wszystkie 416 nowe punkty poprawne, 122 cechy/6477 indeksów.
- Anchor treningowy 4.455642974615088, na nowych seedach 4.552465789403881; SHA frozen objective/projektu i center/bounds/fit identyczne z referencją.
- `uv run compare-sensitivity --reports data/processed/calib_sensitivity/morris-local10-v1/report data/processed/calib_sensitivity/morris-local10-mc2-v1/report --output data/processed/calib_sensitivity/local10-mc-comparison-v1`: d Spearman=0.9186425339, top10 10/10; ważone cechy=0.9766515837, top10 9/10. Czołówka podobna w dwóch grupach, bez dowodu identyfikowalności lub uniwersalnej odporności MC.
- Nowy eksperyment diagnostyczny i porównanie --verify poprawne; PNG/PDF obejrzane, wcześniejsze raporty zachowane.

Otwarte / dalej:
- Osobny projekt pogłębionej analizy (Sobol/profile), dziedzina globalnych statystyk, identyfikowalność i ewentualne zamrożenie global/group/route. Gamma i leave-line-out nadal otwarte.
- Dane/artefakty poza Git, Unity zachowane. [Instrukcja i wyniki](model/KALIBRACJA.md#odporność-lokalnego-rankingu-na-realizacje-monte-carlo).

---

## 2026-10-18 — lokalna wrażliwość wokół najlepszego modelu (M3 C)

**Kto:** Kacper Lipiec **Commity:** zmiany robocze gałęzi `feat/m3-implementatntion`; bez nowego commitu/push.

Zrobione:
- `screen-calibration --scope local`: środek ze zweryfikowanego trialu SQLite, promień w pierwotnych współrzędnych liniowych/log, przycięcie do globalnych bounds. Scope, center, radius, anchor i oba zestawy granic utrwalone; wykres jawnie lokalny.
- Odtworzenie score środka przed trajektoriami i kontrola zgodności z fitem. Testy lokalnego resume po przerwaniu, odrzucenia zmiany promienia i błędnego anchor.
- Pełny lokalny eksperyment na 51 parametrach; instrukcja, plan i checklisty zaktualizowane.

Decyzje:
- Promień 0.1 ustalony przed wynikami: ±10% pierwotnego zakresu fitu (log dla log-parametrów), nie procent wartości parametru. Bez zawężania po pojawieniu się braków. Wybrany fit 519 według training score; bez valid/refitu/nowego wyboru modelu z punktów screeningu.
- Lokalne μ* nie są indeksami pełnej przestrzeni ani dowodem identyfikowalności. Brak NaN w skończonym projekcie nie dowodzi poprawności wszystkich punktów pudełka. Nie zamrażamy warstw ani nie usuwamy parametrów.

Sprawdzone:
- `uv run pytest -q`: 221 passed; `uv run ruff check src tests`: czysto. RED → GREEN: bounds liniowe/log/przycięcie, niepoprawny radius i center, brak mutacji wejść, local metadata/anchor/resume. Świeży review: bez istotnych błędów, niezależnie 8 testów passed.
- `uv run screen-calibration --scope local --snapshot data/processed/calib/m3-a-corridor-v2 --fit data/processed/calib_runs/corridor-independent-519-v2 --output data/processed/calib_sensitivity/morris-local10-v1`; calib 05/07/09/12/13.10.2026, manifest dd5a166abd0e2966, DES 101/202/303, design/bootstrap 731/732, 8 trajektorii, 4 poziomy, 1000 resampli/95%, 3 procesy.
- Anchor dokładnie 4.455642974615088. Wszystkie 416 punktów i 8 trajektorii poprawne, komplet 122 cech, 127 wyjść/6477 indeksów. Kontrola wszystkich punktów: promień <=0.1 z tolerancją roundoff; 4 przedziały przycięte. Frozen objective identyczne SHA jak w ficie.
- Największy ważony wpływ na cechy: u.sigma_s 1.126141, eta.scale_s linii 173/174/124/169/144: 0.802602/0.678661/0.591974/0.467652/0.464526. μ* d: drift.poza 179=0.275328 (bootstrap half-width 0.028701), eta.scale_s 173=0.254403 (0.097782). Brak zerowego ważonego efektu cech przy 1e−12.
- `screen-calibration --output data/processed/calib_sensitivity/morris-local10-v1 --verify`: SHA poprawne; PNG/PDF obejrzane. Historyczny globalny raport nadal zgodny z SHA zapisanym w osobnej diagnozie, bez nadpisania.

Otwarte / dalej:
- Ocenić odporność lokalnego rankingu na realizacje Monte Carlo przed selekcją parametrów; szerokie przedziały części indeksów ograniczają pewność kolejności. Dziedzina statystyk globalnych, pełny screening/Sobol, identyfikowalność, zamrożenie warstw, gamma i leave-line-out nadal otwarte.
- Dane/artefakty poza Git, Unity zachowane. [Szczegóły](model/KALIBRACJA.md#lokalny-eksperyment-wokół-wybranego-modelu).

---

## 2026-10-18 — narzędzie Morrisa i kontrola dziedziny statystyk (M3 C)

**Kto:** Kacper Lipiec **Commity:** zmiany robocze gałęzi `feat/m3-implementatntion`; bez nowego commitu/push.

Zrobione:
- SALib 1.6.0, CLI `screen-calibration`: deterministyczne trajektorie w [0,1], fizyczne mapowanie log/liniowe, frozen objective, osobne efekty d/rodzin/standaryzowanych cech, bootstrap μ*, niezmienny raport.
- Atomowy checkpoint każdej oceny, kontrola pełnego runtime/wersji/wejść przy resume i równoległe liczenie w 3 procesach spawn (kontekst raz per worker; checkpointy zapisuje rodzic).
- Pełny eksperyment 8 trajektorii × 52 punkty i osobna diagnoza kompletności z kodem, tabelą, PNG/PDF oraz odtworzeniem pierwszego nieważnego punktu.

Decyzje:
- Projekt na pełnych granicach B2, seed projektu 731, bootstrap 732/1000/95%, DES 101/202/303; bez valid i refitu. Morris dotyczy wybranych granic i nie dowodzi identyfikowalności; bootstrap μ* nie jest CI parametrów/danych.
- Sekwencyjny pomiar kosztu morris-v1 przerwany po 70 punktach, zachowany. Nowy morris-parallel-v2 liczy cały identyczny projekt od początku, bez migracji checkpointów lub rozluźniania kontraktu. Zmiana dotyczyła kosztu wykonania, nie wartości wyników.
- 95 nieważnych punktów oznacza incomplete_features: bez imputacji NaN i rankingu na wyselekcjonowanych trajektoriach. Etap naukowego screeningu C pozostaje otwarty; kolejne badanie wymaga jawnej decyzji o dziedzinie statystyk/zakresie, nie automatycznego zamrożenia parametrów.

Sprawdzone:
- `uv run pytest -q`: 220 passed; `uv run ruff check src tests`: czysto. Testy RED → GREEN dla projektu/log-mappingu, analitycznych efektów liniowych i zerowych, kompensacji d vs S, braków, przerwania/resume, zmiany kontraktu, uszkodzenia checkpointu, immutable report i spawn vs serial. Dodatkowa kontrola raportu incomplete_features bez indeksów.
- Świeży końcowy review implementacji i puli: bez istotnych błędów; niezależnie 7 testów passed. Przerwanie aktywnej puli nie ma osobnego testu end-to-end; wznowienie sprawdzone szeregowo, równoległość osobno.
- `uv run screen-calibration --snapshot data/processed/calib/m3-a-corridor-v2 --fit data/processed/calib_runs/corridor-independent-519-v2 --output data/processed/calib_sensitivity/morris-parallel-v2`; calib 05/07/09/12/13.10.2026, manifest dd5a166abd0e2966, 51 parametrów/122 cechy. Wybrany fit 519 według training score. Wszystkie 416 ocen wykonane: 321 kompletne, 95 nieważnych (22.84%); braki na trajektorię 0/0/0/15/30/28/17/5. Pełny ranking niewyznaczony.
- 70 wspólnych checkpointów wykonania szeregowego i równoległego identyczne bitowo. `screen-calibration --output data/processed/calib_sensitivity/morris-parallel-v2 --verify`: SHA poprawne; osobny morris-diagnosis-v1 zweryfikowany, PNG obejrzany.
- Odtworzony punkt 163: tylko zmiana drift.poza linii 173 z 4 do −12 s/min względem punktu 162. Seed101: chain/173/correlation=NaN, n=456, początki kursów zawsze 120 s (SD=0), SD końca poprzednika 298.2473511 s. Replikacje 202/303 kompletne. To przyczyna tego konkretnego braku; nie przypisujemy jej wszystkim 95 punktom bez odtworzenia.

Otwarte / dalej:
- Obsługa dziedziny nieokreślonej korelacji w analizie wrażliwości; nowy jawny eksperyment po uzasadnieniu podejścia. Morris/Sobol, identyfikowalność, warstwy global/group/route, gamma i leave-line-out nadal otwarte.
- Dane/artefakty poza Git, Unity zachowane. [Instrukcja i wyniki](model/KALIBRACJA.md#c--screening-wrażliwości-morrisa).

---

## 2026-10-18 — stabilność i budżet wspólnej kalibracji (M3 B2)

**Kto:** Kacper Lipiec **Commity:** zmiany robocze gałęzi `feat/m3-implementatntion`; bez nowego commitu/push.

Zrobione:
- CLI `assess-calibration`: kontrola kontraktów/runtime/SQLite, krzywe budżetu, rozrzut parametrów, ocena finalistów na dodatkowych seedach i niezmienny raport z PNG/PDF oraz SHA.
- Naprawione mapowanie seedów Optuny: SeedSequence[master_seed,trial_number] zamiast sumy. Wstępne restarty 518/519 współdzieliły 54 kandydatów; wyłączone z oceny niezależności, wyniki historyczne zachowane.
- Trzy nowe niezależne restarty po 64 próby, kontrola dodatkowych seedów DES i aktualizacja planu/checklisty/instrukcji.

Decyzje:
- Warstwy pozostają provisional: score podobne, ale parametry globalne różne i dwa restarty nadal poprawiają się pod koniec budżetu. Następny krok: screening wrażliwości/identyfikowalności przed zwiększaniem budżetu i zamrożeniem.
- Dodatkowe seedy nie służą do refitu ani wyboru nowego zwycięzcy. Rozrzut optymalizacji nie jest CI; nie używano valid. Diagnostyka dopuszcza późniejszą zmianę tylko własnych dwóch modułów, utrzymując ścisłą kontrolę historycznego kodu solvera/S/objective.

Sprawdzone:
- `uv run pytest -q`: 213 passed; `uv run ruff check src tests`: czysto. Testy regresji RNG i resume, raportowania budżetu/kontraktów/log-skali, immutable report. Końcowy review wykrył brak flagi przegranej z baseline na dodatkowych seedach przy stałym rankingu finalistów; poprawione, regresja RED → GREEN.
- Calib 05/07/09/12/13.10.2026, manifest dd5a166abd0e2966, linie 124/144/169/173/174/179, 51 parametrów, 122 cechy. DES 101/202/303, samplery 517/518/519, 192 COMPLETE; zero wspólnych kandydatów poza baseline między każdą parą nowych restartów.
- `uv run assess-calibration --snapshot data/processed/calib/m3-a-corridor-v2 --runs data/processed/calib_runs/corridor-independent-517-v2 data/processed/calib_runs/corridor-independent-518-v2 data/processed/calib_runs/corridor-independent-519-v2 --output data/processed/calib_stability/b2-budget64-independent-v2/report`; ta sama ścieżka z `--verify`: SHA poprawne; wykres obejrzany.
- Baseline 5.7371071; minima 517/518/519: 4.6544581 / 4.4903488 / 4.4556430 (rozrzut 4.46%). Poprawa ostatnich 16 prób: 7.76% / 10.82% / 0%. Rozstępy u.sigma/u.rho/day SD: 24.52% / 23.03% / 76.90% granic; werdykt needs_further_work.
- Dodatkowe DES 404/505/606: baseline 5.5722886; modele 5.0674764 / 4.8474417 / 4.5524658, bez zmiany rankingu i braków cech.

Otwarte / dalej:
- Wrażliwość i identyfikowalność, dalszy budżet B2, zamrożenie global/group/route, gamma i leave-line-out. Cały M3 nadal w toku.
- Dane/artefakty poza Git, lokalne pliki Unity zachowane. [Szczegóły i odtworzenie](model/KALIBRACJA.md#b2--stabilność-i-budżet).

---

## 2026-10-18 — lokalne parametry linii i wspólny fit korytarza (M3 B2)

**Kto:** Kacper Lipiec **Commity:** zmiany robocze gałęzi `feat/m3-implementatntion`; bez nowego commitu/push.

Zrobione:
- ModelParams.routes: pełne lokalne drift/eta/loop per linia, wspólne u/e_d/gamma. Domyślne modele zachowują wcześniejsze losowania i wyniki. Lokalne zmiany eta.df nie przelosowują u ani innych linii.
- Fast, SimPy i observed boundary stosują minimalny postój linii nadchodzącego kursu, także przy zmianie linii w bloku.
- Wspólna przestrzeń parametrów i CLI `calibrate-corridor`, reuse trwałego runnera/baseline/checkpointu. Jeden przebieg sieci na seed/dzień, bez składania niezależnych symulacji linii.
- Eksport pełnego best.yaml i warstw layers/global.yaml oraz layers/routes/<id>.yaml ze statusem provisional i SHA pochodzenia.
- RouteSpace naprawia lokalne dopasowanie po wczytaniu modelu routes: zmienia nadpisanie wybranej linii, a nie przesłonięty fallback globalny. Walidator rozpoznaje nowy kontrakt parameter_space=route.

Decyzje:
- Pierwszy fit korytarza pozostaje roboczy: 51 parametrów i 32 próby nie dowodzą identyfikacji ani zbieżności. Nie zastępujemy configs/calib/global.yaml i nie deklarujemy dopasowanej warstwy grupowej.
- Warm-start 179 używa wyłącznie wcześniej wybranego na calib modelu, ocenionego ponownie w jobie korytarza; bez przenoszenia trialów/skal. Pozostałe linie startują z ustawień migawki i mają własne wolne parametry. Valid nie uczestniczy w objective.
- Nowy runtime ma własny kontrakt; stare raporty pilota i valid pozostają niezmienione. Nie porównujemy bezpośrednio ich wartości d ze score korytarza o innym zestawie cech.

Sprawdzone:
- `uv run pytest -q`: 207 passed; `uv run ruff check src tests` i `git diff --check`: czysto.
- Testy RED → GREEN: bitowa zgodność legacy i jawnych default overrides; izolacja RNG; lokalny dryf, next-route loop/boundary; fast=SimPy; loader YAML i zakaz lokalnego u; wspólny runner/CLI/resume/eksport.
- Końcowy review wykrył ignorowanie parametrów lokalnego fitu po dodaniu routes. Test regresji i test odczytu/walidacji route-aware modelu potwierdzają poprawkę.
- `uv run calibrate-corridor --snapshot data/processed/calib/m3-a-corridor-v2 --output data/processed/calib_runs/corridor-v2 --warm-start 179=data/processed/calib_runs/pilot179-v2/best.yaml --trials 30`, następnie ta sama komenda `--trials 32 --resume`.
- Calib 05/07/09/12/13.10.2026, linie 124/144/169/173/174/179, 3 replikacje, 122 aktywne cechy (14 u), 51 parametrów, 32 COMPLETE. Baseline d=5.7371070979, best=4.6795010045 (trial 19); dodatkowe dwie próby nie poprawiły wyniku.
- Roboczy punkt: sigma_u=25.9948 s, rho=0.893725, SD efektu dnia=5.38136 s/odcinek; bez interpretacji jako finalne oszacowanie/CI. Weryfikacja prepared, loader best.yaml i zgodność SHA siedmiu warstw poprawne.

Otwarte / dalej:
- Stabilność/budżet B2 i ocena identyfikowalności, finalne zamrożenie warstw oraz grupowanie/batche.
- Gamma/SimPy, Morris/Sobol i leave-line-out przed dopasowaniem linii OOS. Cały M3 nadal w toku.
- Dane i wyniki poza Git; lokalne Unity zachowane, brak commit/push/merge.

---

## 2026-10-18 — osobna walidacja pilota 179 na valid (M3)

**Kto:** Kacper Lipiec **Commity:** zmiany robocze gałęzi `feat/m3-implementatntion`; bez nowego commitu/push.

Zrobione:
- CLI `validate-calibration`: przypięcie wybranego best do SQLite i kontraktu fitu, stałe klucze/skale/wagi/seedy, osobna referencja obs valid, bez optymalizacji.
- Niezmienna migawka walidacji: kopie modeli i wejść valid, sieci i SHA feedów GTFS, boundary/wsparcie, porównanie cech i raport w snapshot.json. Odtwarzanie nie wymaga już aktualnego pipeline.
- Kontrola pokrycia poprawnych kluczy przez GTFS oraz zgodności stop_id, route_id i czasów; brak kursu/przystanku nie skraca po cichu próby. Sprawdzenie runtime silnika/S i bibliotek z fitu. Partycja valid nie jest przyjmowana jako calib.
- Dokumentacja, checklista oraz kontrola readiness korytarza na calib: 14 skończonych par u po 5 dni; para 124–174 bez wsparcia pozostaje nieaktywna.

Decyzje:
- Valid nie zmienia aktywnych kluczy ani wag. Brak dowolnej wymaganej wartości unieważnia odpowiedni pełny score, zamiast sumowania po podzbiorze cech.
- Gate runtime obejmuje istniejące moduły sim i definicję S oraz zapisane wersje bibliotek; nowa obsługa walidacji/partycji ma własny zapis SHA. Zmiana równań lub statystyk wymaga zgodnego kodu, nie porównania starego fitu inną implementacją.
- Obserwowane boundary oznacza ocenę warunkową, nie prognozę pozbawioną wejść z końców innych linii. Parametrów nie zmieniano po obejrzeniu valid.
- Korytarz wymaga osobnych parametrów lokalnych linii pod wspólnym u. Nie traktujemy jednego lokalnego ModelParams dla całego zakresu jako ukończonego B2.

Sprawdzone:
- `uv run pytest -q`: 197 passed; `uv run ruff check src tests` i `git diff --check`: czysto.
- Testy RED → GREEN: obs valid zamiast calib jako referencja, zamrożone wagi, jawne braki, ochrona modelu, odczyt bez feedu, partition gate i runtime. Review wykrył inner join ignorujący brak kursu; testy usunięcia kursu, zmiany stop_id i route_id potwierdzają poprawkę.
- `uv run validate-calibration --snapshot data/processed/calib/m3-a-corridor-v2 --fit data/processed/calib_runs/pilot179-v2 --output data/processed/calib_validation/pilot179-valid-v2`: dni 06/08/14.10.2026, seedy 101/202/303, 15089 odcinków, 463 pary pętli, komplet 19 aktywnych cech. Baseline d=5.9689114010, fitted d=4.9166535499; bez refitu.
- `uv run validate-calibration --output data/processed/calib_validation/pilot179-valid-v2 --verify`: SHA poprawne. Wstępny raport v1 zachowany lokalnie; v2 ma dodatkowe kontrole GTFS/runtime i identyczny wynik liczbowy, model wybrany wcześniej pozostaje ten sam.

Otwarte / dalej:
- B2: API parametrów lokalnych per linia, wspólny fit u na calib korytarza i warstwy global/group/route; nie dobierać ich na wyniku valid pilota.
- Gamma, wrażliwość, leave-line-out i reszta M3/M4 pozostają otwarte. Dane poza Git, pliki Unity zachowane.

---

## 2026-10-18 — lokalny fit Optuny, objective i wznowienie (M3 B)

**Kto:** Kacper Lipiec **Commity:** implementacja w zmianach roboczych gałęzi `feat/m3-implementatntion`; projekt M3 z `f0465868`.

Zrobione:
- Gałąź zmieniona z `codex/m3-calibration` na `feat/m3-implementatntion` zgodnie z poleceniem użytkownika; zachowane zmiany etapu A.
- Skale z bootstrapu całych dni calib, dolne granice według jednostki, wagi rodzin i ustalone aktywne klucze. NaN/brak aktywnej cechy w dowolnej replice unieważnia trial.
- Cache kontekstu sieci/wsparcia i boundary bez odczytów w trialach; stałe seedy replikacji z odrębnymi seedami dni.
- `calibrate-route`: lokalne parametry dryfu, eta i pętli przy ustalonym u/efekcie dnia/gamma=0. Optuna SQLite, baseline jako kandydat, trwały kontrakt z SHA, jawne wznowienie i eksport best/trials/comparison.
- Instrukcja `docs/KALIBRACJA.md`, plan etapu B i checklisty. Dane/SQLite/wyniki pozostają pod ignorowanym data/.

Decyzje:
- Pierwszy fit jest warunkowym pilotem lokalnym; identyfikacja globalnego u wymaga korytarza. Rozrzut trialów nie jest CI parametrów.
- Wagi dzielone równo wewnątrz rodzin i normalizowane między aktywnymi rodzinami; pooled kwantyle przeliczane dla całych resamplowanych dni, nie pojedynczych odcinków.
- Numer trialu ustala seed samplera; wznowienie bez serializacji RNG daje tę samą sekwencję co ciągły run. Przerwane RUNNING oznaczane jako FAIL pod wyłączną blokadą.
- Końcowy review odtworzył blokadę ponowienia po przerwaniu baseline. Poprawka: staging i publikacja katalogu dopiero po kompletnym przygotowaniu; regresja RED → GREEN.

Sprawdzone:
- `uv run pytest -q`: 189 passed; `uv run ruff check src tests` i `git diff --check`: czysto.
- Testy ważenia rodzin, odległości i braków cech, powtarzalnego bootstrapu dni, seedów/cache, zmiany parametrów, nieudanych/przerwanych trialów, zgodności ciągłego i wznowionego badania oraz ochrony kontraktu.
- `uv run calibrate-route --snapshot data/processed/calib/m3-a-corridor-v2 --route 179 --output data/processed/calib_runs/pilot179-v2 --trials 20`, następnie identyczna komenda `--trials 22 --resume`: 5 dni calib (05/07/09/12/13.10), 3 replikacje, d baseline=6.0836486903, best=4.1859301224, najlepszy trial 11. Dwie dodatkowe próby nie poprawiły wyniku; bez deklaracji zbieżności.
- Ten sam job dla `--route 169 --output data/processed/calib_runs/pilot169-v2 --trials 3`: baseline=best=3.3740592152. Smoke potwierdza wspólne API; nie jest skutecznym dopasowaniem 169.
- SHA przygotowania obu eksperymentów oraz odczyt best.yaml przez load_sim_config poprawne. Valid nie uczestniczy w wyborze cech/parametrów; użyto utrwalonej migawki A v2 (manifest dd5a166abd0e2966).

Otwarte / dalej:
- Ocena budżetu i pilota, osobna walidacja bez dobierania parametrów na valid, wspólny fit korytarza B2 oraz global/group/route i batche.
- Gamma/SimPy, wrażliwość i leave-line-out pozostają otwarte; cały M3 nie jest zakończony.
- Brak commitu/push/merge; lokalne pliki Unity zachowane.

---

## 2026-10-18 — przygotowanie kalibracji: split, migawki i S (M3 A)

**Kto:** Kacper Lipiec **Commity:** f0465868 (projekt); implementacja pozostaje w zmianach roboczych gałęzi `codex/m3-calibration`.

Zrobione:
- `prepare-calibration`: podgląd bez zapisów, niezmienne wersje splitu, aktywna kopia, refresh valid i jawne rozszerzenie calib do wersji potomnej.
- Zamrożony split `s-2a3c21f60441e1b2`: calib 05/07/09/12/13.10.2026; valid 06/08/14.10.2026. Migawka `data/processed/calib/m3-a-corridor-v2` zawiera rzeczywiste wejścia, sieci i konfiguracje, wsparcie porównań, boundary, SHA oraz S; dane poza Git.
- Wspólne statystyki obs/sim na ustalonym wsparciu: kwantyle odcinków, reset na pętli, korelacje łańcuchów i wspólnych zakłóceń. Niezależne flagi arr_good/dep_good, bez skrótów przez brakujące przystanki, bez parowania po vehicle_id symulacji.
- `check-calibration`: odtwarzalny smoke fast z migawki; instrukcja `docs/KALIBRACJA.md`, checklisty i plan.

Decyzje:
- Całe wcześniej zapisane valid pozostaje chronione, również przed pierwszą oceną — konserwatywna ochrona przed przeciekiem. Koszt: daty do nowego fitu trzeba wybrać przed zapisaniem ich przez refresh jako valid.
- Aktywne dni statystyki u ustalone z obs; zerowa wariancja kandydata w takim dniu unieważnia cechę. Kontrola SHA kopii względem rewizji z inspekcji blokuje podmianę źródeł w trakcie przygotowania.
- Etap A nie jest ukończeniem M3. Pokolenie 20261010 bez osobnego valid, a dane były wcześniej eksplorowane w M1.

Sprawdzone:
- `uv run pytest -q`: 179 passed; `uv run ruff check src tests`: czysto; `git diff --check`: czysto.
- Testy regresji RED → GREEN, w tym nowe dni, provisional/status, brak pliku, idempotencja, immutable split/snapshot, zmiana źródeł, odczyt własnych kopii, równość obs/sim, zmiana kolejności, u i utrata aktywnego dnia.
- `uv run prepare-calibration --freeze --snapshot m3-a-corridor-v2` (ponowne przygotowanie istniejącego splitu); `uv run prepare-calibration --verify-snapshot m3-a-corridor-v2`: poprawne SHA. Manifest wejściowy `dd5a166abd0e2966`.
- `uv run check-calibration --snapshot data/processed/calib/m3-a-corridor-v2 --routes 179 --output data/processed/calib_checks/179-v2`: 5 dni, 30135 zdarzeń, 25249 odcinków, 791 par pętli; 19/21 skończonych cech (mało liczny przedział zapasu pozostaje NaN).
- Analogiczna komenda `--routes 169 --output data/processed/calib_checks/169-v2`: 5 dni, 16615 zdarzeń, 14243 odcinki, 185 par pętli; 19/19 skończonych cech. Są to smoke roboczego modelu, nie dopasowanie.

Otwarte / dalej:
- Etap B: ustalenie aktywnych kluczy, skal i wag na calib, objective i Optuna dla pilota; następnie korytarz, gamma, wrażliwość i leave-line-out.
- Dane i lokalne pliki Unity nie wchodzą do commitów M3; brak push/merge w tej implementacji.

---

## 2026-10-17 — przywrócenie wpisów dziennika po scaleniu gałęzi Unity (tor U)

**Kto:** Kacper Lipiec **Commity:** f596ea79; odtworzenie z `c4ada639`

Zrobione:
- Przywrócone wpisy o konfiguracji MCP dla Codex/Claude Code i implementacji Unity replay v1, pominięte przy scaleniu z `main`.

Decyzje:
- Odtworzenie oryginalnych wpisów z historii Git bez zmieniania ich treści i autorstwa; zachowane także wszystkie obecne wpisy z `main`.

Sprawdzone:
- Porównanie pełnej treści wpisów ze stanem `c4ada639` i `main`, kontrola braku duplikatów oraz `git diff --check`.
- Instrukcja MCP, plan toru U i wpisy komend w `pyproject.toml` zachowują zmiany obu gałęzi.

Otwarte / dalej:
- Brak dodatkowych zmian w kodzie; naprawa dotyczy historii dokumentacji.

---

## 2026-10-17 — wygląd autobusów i przystanków w planie Unity (tor U)

**Kto:** Kacper Lipiec **Commity:** 011ca28b

Zrobione:
- Decyzja 11 i skrót zakresu w `docs/PLAN_REALIZACJI.md`: modele autobusów, przystanków, oznaczenia opóźnień, LOD i etapowanie.
- Checklista modeli w fazie 4 toru U oraz kryterium pokazu autobusów i przystanków na uzgodnionym fragmencie miasta.
- Zachowane ustalenia o NMT, ortofotomapie, budynkach oraz ulicach/wodzie/zieleni; modele trafiają do wspólnego pokazu na fragmencie linii 179.

Decyzje:
- Najpierw jeden model autobusu i dwa warianty przystanku — wystarczy do integracji i sprawdzenia czytelności oraz wydajności; dalsze typy pojazdów i wierne rekonstrukcje przystanków później.
- Zachowujemy malowanie autobusu, a opóźnienie pokazujemy oddzielnie. Brak informacji o wyposażeniu przystanku oznacza wariant umowny, nie potwierdzenie rzeczywistej wiaty.
- Szczegółowe modele z bliska i uproszczone z daleka; geometria wizualna pozostaje niezależna od logiki symulacji.

Sprawdzone:
- Zgodność checklisty toru U z decyzjami 10–11 i dotychczasowymi ustaleniami; `git diff --check`.

Otwarte / dalej:
- Przygotowanie lub wybór modeli oraz ich integracja i pomiar wydajności; ten wpis dokumentuje plan, nie wykonanie modeli.

---

## 2026-10-17 — automatyczne pobieranie NMT i ortofotomapy dla Unity (tor U)

**Kto:** Kacper Lipiec **Commity:** 89eea0eb

Zrobione:
- Komenda `fetch-geoportal` w `src/krakbus/ingest/geoportal.py`: obszar EPSG:2180, podział na kafelki, pobieranie NMT i ortofotomapy przez WCS, konwersja do GeoTIFF i kontrola georeferencji/danych.
- Retry pustych, błędnych i przerwanych odpowiedzi, poprawne CA dla HTTPS, limit rozmiaru i liczby kafelków, zachowanie masek NoData, publikowanie zweryfikowanych plików i wznowienie po SHA-256 oraz parametrach żądania.
- Definicje warstw i progi w `configs/config.yaml`, opcjonalna grupa zależności `geodata`, instrukcja `docs/GEOPORTAL.md` i odnośnik w README.
- Decyzja 10 i uzupełnienie planu toru U: przygotowanie miasta równolegle z replayem, osobne zadania importu terenu, tekstur, budynków i geometrii OSM.

Decyzje:
- NMT pobieramy jako wysokości AAIGrid w PL-EVRF2007-NH, a nie cieniowanie WMS; obie warstwy zapisujemy jako lokalne GeoTIFF-y EPSG:2180.
- Parametry domyślne: NMT 1 m, ortofotomapa rastra 0,5 m, kafelki 500 m. Pobieranie sekwencyjne z limitami — duży obszar dzielimy na regiony lub świadomie zmieniamy konfigurację.
- Dane i metadane pozostają w ignorowanym `data/geoportal/`. URL, czas pobrania i SHA-256 dokumentują lokalną migawkę; data pomiaru/rocznik mozaiki nie są utożsamiane z czasem pobrania.

Sprawdzone:
- `uv run --group geodata pytest -q`: 124 passed, w tym 22 testy pobierania (bez internetu).
- `uv run --group geodata ruff check src tests`; `git diff --check`.
- Rzeczywisty test: `uv run --group geodata fetch-geoportal --bbox 566967 244147 567167 244347 --out data/geoportal/rasters/smoke_rynek_20261017 --overwrite`. Obszar 200 × 200 m przy Rynku, NMT 200 × 200, RGB 400 × 400; obie warstwy 100% poprawnych danych, NMT 208,81–212,62 m. Wyniki lokalne, poza commitem.
- Ponowienie bez `--overwrite`: zgodny cache; odczyt GeoTIFF-ów i weryfikacja georeferencji. `.gitignore` wyklucza wyniki i ich metadane.

Otwarte / dalej:
- Import do Unity i dopasowanie układu lokalnego/wysokości autobusów, konwersja lokalnych budynków LoD1/LoD2, pozyskanie ulic/wody/zieleni OSM.
- Wybór konkretnych roczników przez skorowidze WFS; obecne WCS udostępniają aktualizowane mozaiki. Duży obszar miasta nie był jeszcze pobierany tym narzędziem.

---

## 2026-10-17 — konfiguracja Unity MCP dla Codex i Claude Code (tor U)

**Kto:** Kacper Lipiec **Commity:** c4ada639

Zrobione:
- Rozszerzona instrukcja `docs/UNITY_MCP.md`: wspólne uruchomienie serwera HTTP, konfiguracja Codex i Claude Code, sprawdzenie odczytu sceny oraz diagnostyka.
- Wyjaśniona różnica między Unity MCP (CoplayDev) a Unity CLI/Pipeline; zaznaczona gotowość danych demonstracyjnych w repo i opcjonalność ponownego eksportu.
- Uzupełniony punkt dokumentacji w kamieniu milowym toru U.

Decyzje:
- Jeden pakiet Unity MCP dla obu klientów — wersja 10.3.0 zawiera konfigurator Codex; poprzednia instrukcja opisywała wyłącznie Claude Code.
- Konfiguracja serwera pozostaje lokalna w `~/.codex/config.toml`; dokumentacja podaje przykład bez zmiany ustawień użytkownika.

Sprawdzone:
- Dokumentacja CoplayDev przez Context7 i kod zainstalowanego pakietu 10.3.0: `CodexConfigurator`, ścieżka TOML, pozycja menu i kontrolki połączenia HTTP.
- Składnia `codex mcp add --url` w lokalnym CLI oraz oficjalna dokumentacja konfiguracji MCP w Codex.
- Przegląd diffu dokumentacji i `git diff --check`.

Otwarte / dalej:
- Próba odczytu sceny przez MCP po uruchomieniu Unity i serwera; konfiguracja klienta sama nie potwierdza połączenia. W momencie sprawdzenia serwer na `127.0.0.1:8080` nie odpowiadał.

---

## 2026-10-16 — Unity replay v1: obserwacje GPS na grafie sieci (tor U, faza 1)

**Kto:** Bartek **Commity:** 865f7fc, 9437ca8, 34ae11a, d9252bc, 0b5a3dd, 6946e53, ef484f0, 5061e92, d10ad3c, bea3938, 827821d, 070bfa5, 1265c12 (spec i plan: 3363f88, 491ab06)

Zrobione:
- Wspólny moduł `krakbus.viz.geo`, uproszczenie łamanych (Douglas-Peucker 2 m), `export-network` (przystanki i odcinki tras do `network.json`), projekt Unity z loaderami, kolorami wg `delay_s`, zegarem, sceną, HUD, panelem zaznaczenia i etykietami przystanków.
- Instrukcja uruchomienia: `docs/UNITY_MCP.md`, sekcja „Replay v1”.

Decyzje:
- Ruch z pozycji GPS, nie ze zdarzeń przystankowych — pozycje dają płynny ruch bez interpolacji między zdarzeniami (alternatywa: zdarzenia, odrzucona w v1).
- Tłem jest graf sieci (przystanki i trasy), nie mapa — zero zależności od zewnętrznych podkładów; miasto dojdzie później.
- Wspólne `krakbus.viz.geo` dla exportera pozycji i sieci — ten sam rzut współrzędnych (Rynek, equirectangular) po obu stronach.
- Rzut przystanków na łamaną programowaniem dynamicznym (monotoniczny, minimalna suma odległości) — kolejność przystanków nie cofa się wzdłuż trasy; przystanek dalej niż 100 m od kształtu daje odcinek prosty.
- Python przygotowuje pliki, Unity tylko czyta — brak logiki modelu i GTFS w C#.
- Czytelność z dystansu: linie jako siatka 1-px, skala autobusów rośnie z wysokością kamery; etykiety przystanków deduplikowane i omijają HUD.

Sprawdzone:
- Eksport sieci z prawdziwego GTFS (GTFS_KRK_A_20261012_123022.zip): 2829 przystanków, 3433 odcinków, 2 proste (trasa 270, przystanek 11701 > 100 m od kształtu), ok. 19 s; `network.json` 0,9 MB.
- `obs_peak30.jsonl` (14.10.2026 07:30–08:00, 537 pojazdów): wczytanie w Unity ok. 2,6 s, ok. 508 autobusów widocznych kilka sekund po starcie.
- Testy: Unity EditMode 27/27; Python `tests/viz` 37 passed.

Otwarte / dalej:
- Tło miasta (ortofoto/OSM/budynki), sterowanie czasem (suwak), filtr linii, odtwarzanie symulacji po łamanych z `network.json`, porównanie obs ‖ sym (fazy 2–3 toru U).

---

## 2026-10-16 — złożoność na trzech filarach: decyzja 9 (plan M3–M5)

**Kto:** Kacper Lipiec **Commity:** a421509

Zrobione:
- Decyzja 9 w `docs/PLAN_REALIZACJI.md`; zadania w `M3_kalibracja.md` (E), `M4_walidacja.md` (C2, D), `M5_scenariusze.md` (E, DoD).

Decyzje:
- Przy γ = 0 model jest sumą niezależnych pojazdów (łańcuch + zewnętrzne `u`); dowodem jest szybka ścieżka liczona sumą skumulowaną. Argument „system złożony” opieramy więc na trzech filarach zamiast na samym γ, które w danych wstępnych jest bliskie zera: (A) interakcja autobus–autobus na słupku, także między liniami, plus blokowanie na przystanku — mechanizm w modelu, siła z danych; (B) próg przejścia i rozkład kaskad względem zapasu na pętli; (C) sprzężenie pośrednie linii przez bloki międzyliniowe, sprawdzane w danych jako predykcja spoza funkcji celu.
- Odrzucone: zostawienie złożoności na łańcuchach i `u` (to wspólna przyczyna, nie interakcja; recenzent może uznać falę za propagację wstrząsu) oraz włączenie γ na siłę bez danych (zostaje testem, a scenariusz pokazuje, od jakiego γ zbijanie pojawia się samo).
- `TEMAT.md` bez zmian: rozszerzenie γ mieści się w jego opisie sprzężenia od odstępu.

Sprawdzone:
- Dane pozwalają na filar A: zdarzenia mają `arr_ts` i `dep_ts`, więc obserwowany postój istnieje, choć rozkładowy wynosi 0. Filar C: 101 bloków międzyliniowych w dniu roboczym (M1 C). Filar B: sam silnik szybkiej ścieżki liczy dobę city w 0,015 s, więc gęsty skan jest tani, o ile sieć dnia wczytuje się raz na partię (dziś ok. 16 s na komendę).

Otwarte / dalej:
- Kryteria prowadzącego co do „systemu złożonego” — zestawić z decyzją 9, gdy będą.
- Wstępny test postoju vs odstępu (M3 E) warto zrobić wcześnie: od niego zależy, czy filar A ma dodatni wynik.

---

## 2026-10-16 — DES etap 3: Marey obs ‖ sim, eksport dla Unity, M2 Done (M2 E, F; tor U)

**Kto:** Kacper Lipiec **Commity:** f8f3e30, aabe019, 3dfe585

Zrobione:
- Pakiet `src/krakbus/viz/`: `layers` (obserwacja i przebieg symulacji w jednym schemacie warstwy), `marey` (`uv run marey`, nakładka obserwacja ‖ symulacja), `export_unity` (`uv run export-unity`).
- Kontrakt eksportu v1: `docs/EXPORT_UNITY.md`. `sandbox/gtfs-experiments/marey.py` jest teraz nakładką na moduł.
- `tests/__init__.py`, żeby testy `tests/viz` korzystały z syntetycznego rozkładu z `tests/sim/conftest.py`.
- M2 oznaczony jako Done; tor U ma odhaczony kontrakt eksportu.

Decyzje:
- Rozkład w Mareyu z `Network` (etap 1) zamiast osobnego parsowania `stop_times`: jedna definicja kursów i kierunków dnia dla symulacji i wykresu.
- Jedna warstwa kolorowana wg pojazdu (jak dotąd, widać łańcuchy), dwie wg źródła z legendą (przy kolorach pojazdów nakładka byłaby nieczytelna).
- Eksport per przystanek (wiersz na przyjazd i odjazd ze współrzędnymi przystanku), Unity interpoluje. Odrzucone próbkowanie pozycji co N sekund: większe pliki i decyzja o kroku, której model nie potrzebuje. Dodatkowe kolumny względem szkicu w `U_unity_mcp.md`: `event`, `direction_id`, `stop_id`, `stop_sequence` (kolejność i rozróżnienie przyjazd/odjazd).
- Parquet albo JSON Lines (`--format`): JSONL czyta się w C# bez dodatkowej biblioteki.
- Próbki eksportu zostają lokalnie: zasada repo „bez `data/`” ma pierwszeństwo przed dopuszczeniem małej próbki w `U_unity_mcp.md`.

Sprawdzone:
- 102 testy w całym projekcie (13 nowych w `tests/viz`), ruff.
- 14.10, manifest dd5a166abd0e2966: Marey 179 sam i z przebiegiem `2026-10-14_pilot_simpy_s0` obejrzany (dwa panele, kursy monotoniczne, obserwacja 119 kursów na kierunek, symulacja 123); wykres samej obserwacji taki jak przed przeniesieniem.
- Eksport pilota: 12 054 wiersze = 2 × 6 027 zdarzeń, 15 bloków, bbox w Krakowie (lat 50,004–50,074, lon 19,923–19,961); obserwacja 179: 10 950 wierszy, 20 pojazdów.

Otwarte / dalej:
- Tor U: scena i loader na próbce pilota (faza 1).
- Marey i eksport wczytują cały rozkład (ok. 16 s); przy wielu wykresach albo batchach warto cache'ować sieć dnia.

---

## 2026-10-16 — DES etap 2: szybka ścieżka `fast` i równoważność z SimPy (M2 C2)

**Kto:** Kacper Lipiec **Commity:** 09929cd (plany etapów 2 i 3), da7814f, 0d89378

Zrobione:
- `src/krakbus/sim/fast.py`: `run_fast` z sygnaturą `run_simpy`; `uv run simulate --engine fast`.
- `run.json` ma osobno czas silnika (`engine_s`) i całego przebiegu (`elapsed_s`).

Decyzje:
- Przy γ = 0 przyrost na odcinku nie zależy od stanu sieci, więc opóźnienie na przystanku = odjazd kursu + suma przyrostów od jego początku; suma skumulowana raz dla całej sieci, pętla w Pythonie tylko po pozycji w bloku (do ok. 58 kroków). Odrzucona pętla po przystankach w numpy: tyle kroków, ile przystanków w najdłuższym kursie, bez zysku.
- Tolerancja równoważności 1e-6 s, nie równość bitowa: SimPy sumuje przyrosty po kolei, fast przez różnicę sum skumulowanych (błąd rzędu 1e-9 s przy sumach do 1e7 s).
- `fast` przy γ ≠ 0 rzuca wyjątek (decyzja 6 w planie: sprzężenie od odstępu tylko w SimPy).

Sprawdzone:
- 44 testy w `tests/sim` (13 nowych w `test_fast`, 1 w `test_run`, 3 na prawdziwym GTFS), ruff.
- Syntetyczna sieć z pętlami miała w pierwszej wersji przenoszenie opóźnienia tylko w 2 kursach na 200; zapas skrócony do 2 min, teraz 99 na 200, więc test sprawdza obie gałęzie reguły pętli.
- 14.10, manifest dd5a166abd0e2966, ziarno 0, `boundary: observed`: SimPy = fast do 1e-6 s dla pilota, korytarza (27 kursów brzegowych) i city. Czas samego silnika: pilot 0,025 / 0,013 s, city 0,30 / 0,015 s (SimPy / fast); mediany opóźnienia identyczne (70 i 67 s).

Otwarte / dalej:
- `fast` liczy przyrosty dla całej sieci dnia, nawet przy pilocie; przy kalibracji jednej linii można zawęzić do wierszy zakresu, jeśli to będzie wąskie gardło.
- Etap 3: Marey z symulacji, eksport do Unity.

---

## 2026-10-16 — DES etap 1: sieć dnia, silnik SimPy, `simulate`, decyzja o `u` (M2 A–D)

**Kto:** Kacper Lipiec **Commity:** f910361 (spec), c18f1bd, e2820dc (plan), bccab4b, 88ce472, 7041d7a, 7bdf134, af63b3a, 6fadc80, 587f4fd

Zrobione:
- Pakiet `src/krakbus/sim/`: `params` (`configs/sim.yaml`), `network` (sieć dnia z całego GTFS: kursy w kolejności bloków, zapasy na pętli, skierowane odcinki ze wspólnym `seg_id`), `noise` (szum losowany z góry), `model` (przyrost na odcinku, reguła pętli), `boundary` (warunek brzegowy), `engine` (proces SimPy na blok, opcjonalne γ), `run` (CLI `uv run simulate`).
- Wynik w `data/processed/sim/<run_id>/`: zdarzenia w schemacie zbliżonym do obserwowanych i `run.json` z parametrami, wersjami GTFS, hashem manifestu i commitem.
- Spec i plan etapu 1 w `docs/superpowers/`.

Decyzje:
- Decyzja 5 z planu: `u` = `independent` (wspólne dla linii na tym samym odcinku, niezależne między odcinkami, AR(1) po oknach 900 s). Uzasadnienie z M1: korelacja residuów między liniami na tym samym odcinku 0,29, na sąsiednim 0,04, dalej jak losowe. Odrzucone `neighbors`/`corridor`: dodatkowe parametry bez sygnału w danych.
- Cały szum (e_d, δ, η, u) losowany z góry dla całej sieci dnia w stałej kolejności: kurs dostaje ten sam szum niezależnie od zakresu, a szybka ścieżka z etapu 2 może dostać te same tablice. Odrzucone losowanie wewnątrz procesów SimPy, bo wynik zależałby od kolejności zdarzeń.
- Okno `u` i pora dryfu wg rozkładowego odjazdu z przystanku, nie faktycznego: inaczej opóźnienie przesuwałoby kurs między oknami i silniki rozjeżdżałyby się na granicach okien.
- Pojazd jedzie blok z planu (`block_id`), nie zaobserwowany łańcuch (block_id zgadza się w 99,1%); obserwacje służą tylko warunkowi brzegowemu (`boundary: observed`).
- Postój pośredni = rozkładowy (w GTFS ZTP zawsze 0), więc opóźnienie odjazdu = przyjazdu; model postoju zostaje na później, jeśli kalibracja go wymusi.

Sprawdzone:
- 72 testy (`tests/sim`: zerowy szum = rozkład, pochłanianie i przenoszenie na pętli, dryf, wzrost rozrzutu z η, niezależność łańcuchów przy γ = 0 i u = 0, γ na odstępie, warunek brzegowy; 2 testy na prawdziwym GTFS), ruff na `src tests`.
- 14.10, manifest dd5a166abd0e2966, parametry robocze z `sim.yaml`, ziarno 0: pilot 246 kursów; korytarz 844 kursy, 27 brzegowych (`observed`); city 10 279 kursów, 218 738 zdarzeń, mediana opóźnienia 67 s, na końcu kursu 125 s (p10 −23 s, p90 299 s). Silnik city 0,4 s; całość komendy ok. 16 s (wczytanie rozkładu).
- 179 z prawdziwego GTFS przy zerowym szumie odtwarza rozkład co do sekundy.

Otwarte / dalej:
- Etap 2: `sim.fast` i test równoważności z SimPy. SimPy liczy dobę city w 0,4 s, więc szybka ścieżka jest potrzebna dopiero przy tysiącach przebiegów w kalibracji; zostaje w planie, ale bez pośpiechu.
- Wczytanie rozkładu (16 s) dominuje czas; przy batchach (tor N) warto cache'ować sieć dnia.
- Etap 3: Marey z symulacji z nakładką obserwacji, eksport do Unity.
- Parametry modelu nieskalibrowane (M3); bez porównań sim vs obs.

---

## 2026-10-16 — domknięcie M1: ranking linii, podział dni, CI, struktura u, Marey (M1 D)

**Kto:** Kacper Lipiec **Commity:** d42c2e5

Zrobione:
- `uv run route-ranking` (`src/krakbus/observed/routes.py`) → `data/processed/route_ranking.csv`.
- `uv run propose-split` (`src/krakbus/observed/split.py`) → `data/processed/days_split_proposal.yaml` w formacie `days_split.yaml`; nowy próg `days.valid_fraction` = 0,34.
- `week_analysis`: filtry `arr_good`/`dep_good` zamiast własnego progu 1800 s; sekcja 12 (bootstrap klastrowy), sekcja 13 (korelacja residuów przyrostów na odcinkach).
- `sandbox/gtfs-experiments/marey.py`: Marey rozkład vs obserwacja dla linii i dnia.
- M1 oznaczony jako Done.

Decyzje:
- Ranking liczy tylko zdarzenia `arr_good` z pełnych dni roboczych; weekend to inny reżim i zaniżałby liczby linii dziennych.
- Podział dni: warstwy typ dnia × pokolenie rozkładu, dni walidacyjne rozłożone w czasie w każdej warstwie. Odrzucone „pierwsze dni → calib, ostatnie → valid”, bo walidacja wpadałaby wtedy w całości w jedno pokolenie. Warstwa jednodniowa idzie do kalibracji (weekend, 12.10).
- Dni bez statusu `complete` nie trafiają do `excluded` w propozycji: po zamrożeniu dzień `provisional` zostałby wykluczony na zawsze.
- Bootstrap: klaster = kurs w dobie (dryf) i pojazd w dobie (pętla), bo zdarzenia jednego kursu i kolejne pary jednego pojazdu nie są niezależne.
- Korelacja `u` tylko między różnymi liniami w oknie 15 min: para z tym samym autobusem dawałaby ujemną korelację z szumu wspólnego czasu przyjazdu na przystanku łączącym odcinki. Decyzja o strukturze `u` zostaje w M2; dane przemawiają za `independent` ze wspólnym `u` na odcinku dzielonym przez linie (notka w `M2_des.md`).
- Spearman liczony jako Pearson na rangach, bez dodawania scipy.

Sprawdzone:
- 45 testów (`test_routes`, `test_split`), ruff na `src tests`.
- Manifest dd5a166abd0e2966, dni robocze complete 5–9, 12–14.10: ranking 160 linii, 50% / 70% zdarzeń = 26 / 49 linii; wysoki `cross_route` 194, 169, 494 (0,36–0,42); 704 `carried` 0,96 (krótkie zapasy, zgodnie z pułapką w M1).
- Raport: kluczowe liczby jak przed zmianą filtra (dryf 59 → 204 s, reset X 0,84, OLS 0,129, block_id 0,991); KS max 0,108. CI 95%: dryf 145 s [143, 147], reset X [0,827, 0,840], OLS [0,121, 0,138].
- Korelacja residuów: ten sam odcinek 0,29 (n = 498 tys. par), k = 1: 0,04, k = 2: 0,01, k ≥ 3: 0,002–0,008, losowe 0,005.
- Marey 179 dla 14.10 obejrzany: kursy monotoniczne, obserwacja przy rozkładzie (błąd sortowania `stop_sequence` jako tekstu naprawiony przed commitem).

Otwarte / dalej:
- Po 25.10: kontrola zmiany czasu w `days.csv` i `events-quality`; w grudniu okres przedświąteczny w `special_days.yaml`.
- Propozycję podziału przeliczać po każdym wgraniu aż do zamrożenia w M3.
- Krzywa pochłaniania z `chains/` przy module kalibracji pętli (M3).

---

## 2026-10-16 — jakość zdarzeń: wrong_service_day i jeden filtr (M1 B)

**Kto:** Kacper Lipiec **Commity:** fef3271

Zrobione:
- `src/krakbus/observed/wrong_day.py`: przepinanie kursów zgłoszonych z `trip_id` innej doby na bliźniaka w usłudze aktywnej w faktycznej dobie; oryginał w `rt_trip_id`, flaga `trip_remapped`.
- Jeden filtr jakości w zdarzeniach: `delay_class` (`ok` / `outlier` / `wrong_service_day`), `arr_good`, `dep_good`. Progi w configu: `events.outlier_s` = 1800, `events.wrong_day_min_s` = 43200.
- `PIPELINE_VERSION` = 4 (pełne przeliczenie).

Decyzje:
- Faktyczna doba kursu liczona z obserwacji (`arr_ts − arr_s + 12 h`, lokalna data), a nie z kalendarza: obejmuje też usługę nieaktywną w żadnym dniu (noc 9→10.10, `20261010_4`). Per zdarzenie, bo ten sam pojazd może jechać ten sam `trip_id` w dwóch dobach okna.
- Bliźniak = ta sama linia, kierunek i start oraz identyczne `stop_times`, tylko jednoznaczne dopasowania. Dopasowanie „po godzinie” bez sprawdzenia przebiegu odrzucone, bo mogłoby podmienić wariant trasy.
- Kursy z 1–2 zdarzeniami na pętli po przepięciu mają czasem |opóźnienie| w godzinach (32 zdarzenia); zostają, bo filtr `outlier` je odcina.
- Puste godz. 2–3 w nocach granicznych pokoleń (4→5, 9→10, 12→13) to brak danych w RT, nie błąd pipeline'u; tylko linie nocne, poza `service_hours`, bez działań.

Sprawdzone:
- 41 testów (w tym usługa nieaktywna w żadnym dniu i ten sam kurs w dwóch dobach).
- `uv run build-events`, hash manifestu dd5a166abd0e2966, dni 4–15.10: przepiętych 5018 zdarzeń w 465 kursach (mediana opóźnienia 70 s, 5–95%: −234..418 s); `delay_class`: ok 1 522 975, outlier 11 086, wrong_service_day 36. Noc 9→10 godz. 0–1: 838 i 469 zdarzeń (wcześniej bez daty).

Otwarte / dalej:
- `week_analysis` nadal ma własny próg 1800 s; przejść na `arr_good` przy najbliższej zmianie raportu.
- Ranking linii pod tor N, propozycja split dni.

---

## 2026-10-16 — łańcuchy kursów pojazdów (M1 C)

**Kto:** Kacper Lipiec **Commity:** fabf091

Zrobione:
- `src/krakbus/observed/chains.py`: jeden wiersz na kurs pojazdu w dobie (`chain_idx`), z następnym kursem pojazdu, zapasem rozkładowym na pętli, opóźnieniem na końcu kursu i na odjeździe następnego, flagami `follows_block`, `cross_route`, `carried`. Zapis `data/processed/chains/D.parquet`, odczyt `store.load_chains`.
- Łańcuchy liczone w `build-events` razem ze zdarzeniami, na tym samym manifeście; odcisk obejmuje teraz też sekcję `chains` configu. `PIPELINE_VERSION` = 2.
- Plan bloków (`blk_idx`, `block_next_trip`, `start_s`, `end_s`) w `ScheduleIndex.trip_plan`.
- `events-quality` raportuje łańcuchy: zgodność z blokiem, `cross_route` per linia, reset X i przenoszenie OLS.

Decyzje:
- Łańcuch obserwowany (kolejność kursów pojazdu wg czasu), nie wzięty z `block_id` — pojazdy bywają podmieniane i zmieniają linię; plan bloku zostaje do porównania (`follows_block`). Odrzucone: łańcuch z bloku z dołączonym pojazdem (gubi podmiany i przejścia międzyliniowe, które są potrzebne do warunku brzegowego, decyzja 4).
- Odjazd z pierwszego przystanku = **ostatni** epizod postoju z `dep_ok` (właściwy odjazd po czekaniu na pętli); przyjazd na koniec = pierwszy epizod na ostatnim przystanku z `arr_ok`.
- `carried` = `arr_end_delay_s > layover_sched_s − l_min_s`, `l_min_s` = 60 s (najlepsze dopasowanie z sekcji 6 `week_analysis`); brak wartości, gdy brak opóźnienia albo następnego kursu.
- Opóźnienia w łańcuchach surowe; filtr outlierów zostaje dla M1 B (jeden spójny filtr).
- Dzień bez zdarzeń nie jest przeliczany w kółko (brak plików liczy się jako brak tylko, gdy manifest ma zdarzenia).

Sprawdzone:
- 8 dni roboczych (5–9.10, 12–14.10): ten sam pojazd na kolejnym kursie bloku 0,990 (sekcja 6: 0,991), reset X 0,84 (0,84), przenoszenie OLS 0,138 (0,13; różnica z wyboru epizodu na pierwszym przystanku). `follows_block` 0,982.
- `cross_route` 5,3% przejść; większość linii 0–2,5%, 151: 17,5%.
- 36 testów, ruff czysto; ponowne `build-events` nic nie przelicza, hash manifestu `87b84a4e18f73610`.

Otwarte / dalej:
- M1 B: flaga outlierów i klasa `wrong_service_day`.
- Krzywa pochłaniania liczona z `chains/` (dziś w sekcji 6 `week_analysis`).
- Ranking linii z udziałem `cross_route` pod tor N (`route_ranking.csv`).

## 2026-10-16 — przetwarzanie przyrostowe i pakiet `krakbus` (M1 A2, M2 A)

**Kto:** Kacper Lipiec **Commity:** 4ff3f12, fe08379

Zrobione:
- Pakiet `src/krakbus/` (uv_build), komendy `uv run build-events` i `uv run events-quality`; `gtfs_versions.py` przeniesiony do `src/krakbus/ingest/`, stary `sandbox/.../build_events.py` usunięty.
- Zdarzenia zapisywane per data obsługi: `data/processed/events/YYYY-MM-DD.parquet`; rejestr `days.csv` (status, rola, pokrycie, `calendar_stamp`); `manifest.json` z odciskiem wejść każdego dnia.
- `configs/config.yaml` (ścieżki, progi), `configs/special_days.yaml` (25.10, 31.10–2.11, 10–12.11, 24–26.12).
- `week_analysis.py` czyta przez `krakbus.observed.store.load_events` (domyślnie dni `complete`).

Decyzje:
- Dzień D liczony z partycji UTC D-1..D+1, zostają zdarzenia z `service_date == D` — partycje loggera są w UTC, a doba lokalna i kursy nocne wychodzą poza `date=D`.
- Odcisk dnia = nazwy i rozmiary plików `part-*` z okna + właściciel kalendarza dla D-1..D+1 + progi `events` + `PIPELINE_VERSION`. Rozmiar zamiast mtime, bo pobranie z Google Drive zmienia mtime.
- Status liczony od nowa przy każdym uruchomieniu ze statystyk w manifeście, więc zmiana progów `days` albo listy dni specjalnych nie wymaga przeliczania zdarzeń.
- `provisional` = brak danych do 04:00 doby D+1; `gap` = przerwa > 30 min w godzinach 5–23 albo < 500 zdarzeń. Kolejność: provisional, special, gap, complete.
- Pliki zdarzeń płaskie (`events/D.parquet`) zamiast katalogów `service_date=D/` — jeden plik na dzień, prostsze nadpisanie atomowe.
- Pliki `part-*` są niezmienne (logger zapisuje każdy raz, w całości); niepełny bywa tylko ostatni dzień wgrania. Poprawione w M0.

Sprawdzone:
- Zgodność z pełnym przeliczeniem starym skryptem: 1 531 496 zdarzeń identycznych; 14 brakujących to artefakty z datą 16.10 (opóźnienia −4,5 do −9 h, partycji 16.10 jeszcze nie ma); różnice `prev_ts`/`arr_unc` tylko tam, gdzie poprzedni raport pojazdu jest sprzed > 25 h (flagi `arr_ok`/`dep_ok` bez zmian).
- Pełne przeliczenie 12 dni ~2,5 min; ponowne bez nowych danych < 1 s; hash manifestu `d20e19462d2b1b5d` identyczny po `--full`.
- 31 testów (`uv run pytest`), ruff czysto.
- `days.csv`: 10 dni `complete` (5–14.10), 4.10 `gap`, 15.10 `provisional`. `week_analysis`: kluczowe liczby zgodne z poprzednim raportem do trzeciej cyfry (8 pełnych dni roboczych zamiast 9, bo 15.10 czeka na noc).

Otwarte / dalej:
- `vehicle_chains` per dzień z flagą `cross_route` (M1 C), na tym samym manifeście.
- Okres przedświąteczny w `special_days.yaml` — ustalić z danych.

## 2026-10-16 — dopływ danych i rutyna wgrywania (decyzja 8)

**Kto:** Kacper Lipiec **Commity:** 8d9c1c3, bf10fa1

Decyzje:
- Dane z PC loggera trafiają co jakiś czas na wspólny Google Drive; każdy pobiera i scala je u siebie ręcznie (`rsync --size-only` / `robocopy /XO`), bez usuwania. Procedura w M0.
- Do analiz tylko dni `complete`; podział dni kalibracja/walidacja zamrażany w M3 w `configs/days_split.yaml`, dni przychodzące później automatycznie `valid` (walidacja out-of-time).
- Każdy wynik kalibracji/walidacji zapisuje migawkę danych (lista dni + hash manifestu).

## 2026-10-16 — przegląd planu (PLAN_REALIZACJI, milestones)

**Kto:** Kacper Lipiec **Commity:** 94d9f2c

Decyzje (szczegóły: decyzje 1–7 w `PLAN_REALIZACJI.md`):
- Walidacja leave-line-out zamrożona w M3 przed kalibracją per linia.
- `u` kalibrowane wspólnie na korytarzu; łańcuchy międzyliniowe dostają obserwowany warunek brzegowy; struktura przestrzenna `u` do decyzji w M2.
- Szybka ścieżka numpy z testem równoważności z SimPy (tylko γ = 0); hierarchia parametrów global → grupa → linia; kalendarz dni specjalnych.

## 2026-10-16 — dopasowanie wersji GTFS i data obsługi (M1 A)

**Kto:** Kacper Lipiec **Commity:** 3fa2661

Zrobione:
- `gtfs_versions.py`: łączenie wszystkich wersji rozkładu, kalendarz efektywny, przypisanie daty obsługi; 13 testów.

Decyzje:
- Rozkład kursu z najnowszej wersji zawierającej `trip_id`; kalendarz dnia D z najnowszej wersji z wpisem na D (feed kroczący, kalendarz tylko w `calendar_dates.txt`).
- Data obsługi: kandydaci wczoraj/dziś/jutro z aktywną usługą, minimum |opóźnienia|, remis = dziś; brak kandydata = brak daty (nie cichy „wczoraj”).
- Czasy GTFS od „lokalne południe − 12 h” — poprawne przy zmianie czasu 25.10.

Sprawdzone:
- 100% zdarzeń dopasowanych do rozkładu (wcześniej ~30%), 99,8% z datą obsługi; rzekomo pusty 9.10 był błędem pipeline'u. Fakty stylizowane potwierdzone na 9 dniach roboczych (stan w `PLAN_REALIZACJI.md`).
