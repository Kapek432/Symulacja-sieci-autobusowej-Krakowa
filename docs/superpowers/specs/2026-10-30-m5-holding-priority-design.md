# M5 S4/S5 - holding i priorytet na odcinkach

Data: 30.10.2026. Zakres: issue #32. Status: projekt zaakceptowany przez użytkownika 30.10.2026; bez implementacji i wyników na etapie akceptacji. [Plan wykonania](../plans/2026-10-30-m5-holding-priority.md) przygotowano do osobnego przeglądu przed kodowaniem. Użytkownik zaakceptował kierunek wcześniejszej propozycji: najpierw wyrównywanie odstępów przez przytrzymywanie autobusów, następnie priorytet na odcinkach. S6 pozostaje osobnym rozszerzeniem planu.

## Cel i granice

Zmierzyć, czy ograniczone przytrzymywanie poprawia regularność i przybliżone oczekiwanie kosztem postoju oraz czasu przejazdu, a następnie zbadać wrażliwość tych samych miar na założone zmniejszenie szumu na wskazanych odcinkach. To eksperymenty warunkowe na modelu; nie estymują rzeczywistej skuteczności sygnalizacji, buspasa ani reakcji pasażerów.

Pilot obejmuje 179 w obu kierunkach. Nie przebudowujemy rozkładu, bloków, liczby kursów ani parametrów kalibracji. Nie łączymy S4 z S5 w jednym wariancie. Nie dodajemy modelu popytu, pojemności, kolejek do stanowiska ani interakcji gamma; gamma=0 nie wyłącza zależności od poprzedniego autobusu w samej regule holdingowej.

## Rozważone podejścia

Holding do rozkładu ogranicza przedwczesne odjazdy i jest prostym alternatywnym scenariuszem. Holding według odstępu reaguje na zbliżenie do poprzedniego autobusu; odpowiada zaakceptowanemu celowi wyrównywania odstępów i stanowi wybrany kierunek S4. Nie implementujemy obu polityk w tym zadaniu.

Dla S5 plan dopuszcza zmianę dryfu albo szumu. Propozycja wykonawcy: osobno zmniejszać wyłącznie skalę indywidualnego eta na jawnych odcinkach. Nie zakładamy jednocześnie oszczędności średniego czasu; pozwala to ocenić wpływ założonej poprawy regularności przy mniejszej liczbie swobodnych założeń. Zmiana dryfu pozostaje możliwym późniejszym rozszerzeniem.

## Zamrożone wejścia i modele

Dni oceny: 06/08/14/26.10.2026, po 30 sparowanych replikacji na dzień. To istniejące dni oceny, a nie nowy nieoglądany hold-out. Dni, warianty, geometria i seedy zostają ustalone przed oglądaniem efektów. Bank warunku brzegowego korzysta wyłącznie z 11 dni calib: 05/07/09/12/13/15/16/19/20/21/22.10.2026.

Propozycja wykonawcy: wykonać oba scenariusze w dwóch osobno raportowanych kontekstach modelu: `configs/experiments/179_20261027/baseline.yaml` oraz `fitted.yaml`. Pierwszy zachowuje parametry odniesienia, drugi jest kandydatem z ponownego dopasowania. Oba używają wariantu chronologicznego z minimum jazdy 1 s i gamma=0. Nie nazywamy pierwszego przebiegiem legacy M3 ani drugiego potwierdzonym lepszym modelem. Nie wybieramy modelu na podstawie korzystniejszego efektu interwencji i nie łączymy ich efektów w jeden CI. Żaden model nie zastępuje aktywnego rejestru.

Źródła: migawka calib `data/processed/recalibration179-20261027/calib/179-chronological-20261027-v1` oraz zamrożone wejścia oceny `data/processed/recalibration179-20261027/validation`. Pierwsza zawiera sieci tylko dni calib; sieci czterech dni oceny są w `validation/network/<dzień>/`. Przygotowanie nowego eksperymentu weryfikuje oba manifesty oraz zgodność z treningową tożsamością i kopiuje potrzebne sieci, plan i modele do własnego niezmiennego snapshotu. Nie odtwarza ich z aktualnego GTFS i nie dopasowuje modelu ponownie.

Dotychczasowy loader M5 oczekuje rejestru M4, więc nowy jawny tryb wejść musi obsłużyć zamrożony plik modelu i te dwa źródła bez obchodzenia kontroli tożsamości. Dotychczasowy tryb rejestru, protokoły i wyniki S1-S3 pozostają obsługiwane. Empiryczny bank jest odtwarzany z calib i jego pochodzenie jest archiwizowane; obserwacje ocenianego dnia nie sterują symulacją.

## Geometria i okno

Punkty kontroli S4: Jubilat, kierunek `0`, słupek `11248`, oraz kierunek `1`, słupek `12967`. Potwierdzono po 123 kursy 179 dla każdego punktu/kierunku w każdym z czterech dni. Wykluczamy pierwszy i ostatni przystanek kursu; nie przytrzymujemy autobusu na pętli jako osobnej interwencji. Każdy punkt kontroli może wystąpić najwyżej raz w danym kursie; audyt odrzuca wielokrotne odwiedzenie tego punktu zamiast wybierać niejawnie jedno wystąpienie. Nieobsługiwany wzorzec wymaga osobnego rozszerzenia protokołu. H i P dotyczą różnych kursów, więc autobus nie może zostać swoim własnym poprzednikiem.

Odcinki S5: `10560 -> 11248` w kierunku `0` oraz `12940 -> 12967` w kierunku `1`. Potwierdzono ich obecność w każdym dniu, bez korzystania z efektów scenariusza. Interwencje obejmują rozkładowe odjazdy w oknie [05:00, 23:00), niezależnie od opóźnionego rzeczywistego czasu. Po oknie nadal symulujemy pełną dobę i następne kursy bloku, aby nie urywać skutków. Audyt odrzuca brak słupka, kierunku lub odcinka w wymaganym dniu.

## S4 - przytrzymywanie według odstępu

Cel H dla danego kursu i punktu to dodatnia różnica rozkładowych odjazdów tego kursu i poprzedniego rozkładowego kursu 179 w tym samym kierunku na tym słupku. Przy remisach i niepoprawnym H interwencję pomijamy z jawną przyczyną; nie zastępujemy ich dowolnym stałym odstępem. Pierwszy kurs bez poprzednika rozkładowego nie jest przytrzymywany.

Przyjazd następuje o rzeczywistym czasie A. Gotowość do odjazdu R = A + (planowy odjazd - planowy przyjazd), z nieujemnym planowym postojem. Jeśli poprzedni rzeczywisty odjazd tej samej linii i kierunku z punktu miał czas P <= R, obserwowany odstęp wynosi g = R - P. Wtedy dodatkowy postój wynosi h = min(cap, max(0, H - g)). Bez wcześniej zakończonego odjazdu h=0. Decyzja korzysta wyłącznie z informacji dostępnej do R, nigdy z przyszłych przyjazdów czy odjazdów następnego autobusu.

Czasy h ustalamy raz w chwili gotowości R; nie przeliczamy ich podczas czekania. Rzeczywisty odjazd to D=R+h. Historia odjazdów aktualizuje się dopiero w D, a nie przy zaplanowaniu czekania. Jeżeli inny autobus odjedzie w trakcie oczekiwania, może zmienić historię używaną przez późniejsze decyzje. Przypadki równoczesne rozstrzygamy deterministycznie; doprecyzowanie porządku zdarzeń należy do planu implementacji i testów. Model dopuszcza wyprzedzanie i nie zakłada jednego zajętego stanowiska.

Warianty S4: `baseline` bez polityki, kontrola `hold0`, następnie maksymalny dodatkowy postój 30/60/120 s. Zmiana cap jest analizą wrażliwości, bez wybierania zwycięskiego limitu po wynikach. Holding propaguje się przez dalsze odcinki i regułę pętli do następnych kursów tego samego bloku; nie przestawiamy planowych odjazdów. Koniec kursu wykorzystuje rzeczywisty przyjazd na terminal, z minimum postoju kolejnego kursu z modelu.

## Silnik, chronologia i schemat zdarzeń

Obecny interfejs zwraca jedną tablicę opóźnienia i nadaje ją przyjazdom oraz odjazdom. S4 wymaga osobnych wyników przyjazdu i odjazdu oraz logu decyzji holdingowych. Zwykłe zwiększenie jednej tablicy przesunęłoby także przyjazd, więc zafałszowałoby oczekiwanie i czas przejazdu.

Nowa ścieżka operacyjna w SimPy zachowuje rozkładowy postój, rzeczywisty dodatkowy postój i dodatni czas jazdy. Przejazd od D do następnego przyjazdu trwa `t_s + chronological_increment(step, t_s, model)`, gdzie t_s jest rozkładowym czasem od odjazdu do kolejnego przyjazdu. Przy gamma=0 step pochodzi z tej samej bazowej tablicy przyrostów co w punkcie odniesienia. Pora driftu i okno u nadal wynikają z rozkładowego odjazdu, aby nie zmieniać równocześnie definicji modelu.

Interwencja jest wykonywana online w rzeczywistym zegarze zdarzeń, z historią rzeczywistych odjazdów. Wszystkie planowe postoje i czasy jazdy są audytowane; niespójny rozkład, ujemny postój i brak dodatniego minimum jazdy w tej ścieżce powodują błąd. Kontrole `baseline` i `hold0` przechodzą przez tę samą nową ścieżkę; bez interwencji wynik musi odpowiadać istniejącemu chronologicznemu SimPy przy gamma=0, z tolerancją 1 mikrosekundy. Stare publiczne interfejsy silników i eksportów pozostają kompatybilne; nowe zdarzenia poprawnie odróżniają arr_delay_s od dep_delay_s.

## S5 - warunkowa redukcja szumu na odcinku

Warianty S5: `baseline`, kontrola `eta1`, następnie mnożniki skali eta 0,75 i 0,5 wyłącznie na dwóch wskazanych skierowanych odcinkach i dla 179. Skalujemy te same indywidualne losowania, zachowując df, drift, efekt dnia, u, gamma, rozkład i bloki. Poza maską interwencji eta pozostaje dokładnie takie samo. Kontrola mnożnika 1 musi dawać identyczne zdarzenia.

Mnożnik dotyczy skali, nie wariancji: gdy wariancja istnieje, mnożnik q zmienia ją q² razy. Nie obcinamy ujemnych realizacji eta; techniczne minimum jazdy obowiązuje po złożeniu całego przyrostu. Zmiana częstości dotykania minimum jest diagnostyką. Efekty spowodowane tym ograniczeniem nie są dowodem zmniejszenia rzeczywistego czasu jazdy przez priorytet. Przypisanie korzyści tylko 179 jest jawnym wariantem selektywnego priorytetu, nie symulacją buspasa dla wszystkich linii.

## Miary i wnioskowanie

S4: główne W i sigma_e raportujemy osobno na trzech kolejnych przystankach po każdym punkcie kontroli, wybranych z planu przed uruchomieniem; jeśli wzorzec ma mniej niż trzy, bierzemy wszystkie dostępne i zapisujemy ich liczbę. Dodatkowo raportujemy miary całej 179, punktów kontroli i kierunków. Nie przedstawiamy mechanicznie zmienionych odjazdów na punkcie kontroli jako dowodu poprawy przyjazdów tam samych. Oba końce odstępu W muszą należeć do ustalonego okna rzeczywistych przyjazdów [05:00,23:00), tak jak w dotychczasowym M5; długość pokrytego horyzontu i liczebności są jawne.

Koszt S4 obejmuje liczbę decyzji i aktywnych przytrzymań, sumę/medianę/p90 h na kurs i dzień, różnicę czasu od pierwszego odjazdu do ostatniego przyjazdu oraz opóźnienia następnych kursów bloku. To koszt czasowy pojazdu, bez ważenia liczbą pasażerów. Dla S5 pokazujemy W, sigma_e, medianę/p90 opóźnień oraz rozkład zmian czasu jazdy po objętych odcinkach i dalej; wyniki punktów i kierunków pozostają oddzielne. Miary pętli obejmują pełną dobę.

W każdej rodzinie i kontekście modelu porównujemy warianty z własnym baseline na tych samych dniach i seedach, ze wspólnymi delta, eta, u, e_d i bankiem calib; S5 modyfikuje jedynie zamaskowane eta. Seed bazowy 406 dla S4, 407 dla S5. Minimum N=30 na dzień, 1000 bootstrapów całych sparowanych replikacji, 95% CI Monte Carlo, równe wagi dni. To nie analiza mocy dla efektu empirycznego: N kontroluje zmienność symulacji przy ustalonym modelu. Brak wsparcia dnia pozostaje NaN bez przeważania pozostałych dni. Nie łączymy dni lub wyników modeli wybiórczo po efektach.

## Artefakty, weryfikacja i kolejność

Najpierw implementacja i testy ścieżki z osobnymi przyjazdami/odjazdami, potem S4, następnie S5. Każdy nowy publiczny interfejs ma polski docstring Google opisujący jednostki, wymagane kolumny, założenia i wyjątki. Nowe komentarze i dokumentacja używają zwykłego znaku `-`; Markdown nie jest fizycznie zawijany. Formatujemy produkcję według reguł repozytorium, a testy tylko w zmienionych plikach.

Testy muszą obejmować zerowe kontrole obu rodzin, zgodność bazową silników, rozdzielenie przyjazdu i odjazdu, zachowanie planowego postoju, brak informacji z przyszłości, brak pierwszego poprzednika, remis H/zdarzeń, limit h, wyprzedzanie podczas czekania, powtarzający się przystanek w trasie, oba kierunki, koniec okna, propagację przez pętlę, CRN, maskę i skalę eta, minimum jazdy oraz metryki kosztu/NaN. Audyt sprawdza czas następnego odjazdu >= gotowość pojazdu z poprzedniego kursu, brak nakładania kursów pojazdu i chronologię każdego odcinka/postoju. Dla różnych kursów nie zakładamy zakazu wyprzedzania ani kolejki.

Archiwizujemy YAML, kopie modeli i źródeł z SHA, plany, parametry/geometryczne maski interwencji, zdarzenia, log decyzji S4, diagnostykę S5, miary i wykresy wrażliwości oraz koszt-korzyść. Run/resume i raport weryfikują tożsamość wszystkich wejść, kodu, bibliotek i protokołu. Wynik pozostaje w nowym katalogu data/, bez nadpisywania S1-S3, fitów i eksportów Unity. Dane nie trafiają do Gita.

Przed pełnymi uruchomieniami: audyt i smoke N=1 dla wszystkich dni/kontekstów, pomiar czasu oraz estymacja kosztu N=30. Liczebności i zakres nie są zmieniane po obejrzeniu efektów; przy nieakceptowalnym koszcie ustalamy nowy protokół przed pełnym eksperymentem. Pełna regresja Python, Ruff, format produkcji i zmienionych testów, świeży przegląd całości, potem wpis wyników do dokumentacji i dziennika oraz aktualizacja checklisty #32. Wcześniejsze niezacommitowane dokumenty i zmiany Unity pozostają poza zakresem. Commit, push i PR wymagają osobnego polecenia.

## Sprawdzenie projektu

Niezależny przegląd wykonawczy wykazał jeden istotny brak: semantykę ponownego odwiedzenia punktu kontroli przez ten sam kurs. Rozstrzygnięcie wykonawcy: taki wzorzec odrzucamy w audycie, ponieważ pilot 179 ma pojedyncze odwiedzenie i nie wymaga modelowania wielokrotnych przejazdów przez ten sam punkt. Zaakceptowane wraz z projektem wybory wykonawcy: dwa osobno raportowane zamrożone konteksty modelu, limity S4 30/60/120 s i redukcja wyłącznie skali eta w S5.

## Rozstrzygnięcia po implementacji

Zrealizowano zaakceptowany zakres w `feature/32-m5-holding-priority`: cztery pełne eksperymenty, 480 par i 2160 realizacji. Wyniki i ograniczenia zapisano w [WYNIKI_M5.md](../../results/WYNIKI_M5.md#s4s5---holding-i-selektywny-priorytet-na-179-32).

Doprecyzowano przejście przy dodatnim planowym postoju na pierwszym przystanku: pierwszy przyjazd następcy jest maksimum z gotowości pojazdu po terminalnym przyjeździe poprzednika i czasu wynikającego z reguły pętli. Pełny planowy postój jest zachowany, więc może dodatkowo przesunąć odjazd. Model candidate wymaga zgodnego SHA treningu w provenance; deklarowane pochodzenie każdego modelu jest sprawdzane. Kopie źródeł muszą zachować SHA zweryfikowane przed przygotowaniem tabel. Znane zerowe koszty pełnych kursów nie wymagają progu liczby par odstępów; próg wsparcia miar odstępów pozostaje bez zmian.
