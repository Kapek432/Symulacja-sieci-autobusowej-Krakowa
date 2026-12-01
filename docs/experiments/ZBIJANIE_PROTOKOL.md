# Wpływ sprzężenia na odstępy między autobusami

Projekt ustalony 02.11.2026 przed obliczeniem efektów. Pytanie: jak gamma zmienia regularność odstępów w chronologicznym modelu SimPy? Nie dopasowujemy nowych parametrów, nie zakładamy dodatniej gamma w danych ani obowiązkowego pojawienia się zbijania.

## Model i populacja

Korzystamy z tych samych zamrożonych źródeł co w badaniach zapasu i kaskad. Sumy są zapisane w [konfiguracji wejść](REZERWA_PROTOKOL.yaml). Zachowujemy oryginalny rozkład GTFS i jego przerwy. Czas jazdy wynosi co najmniej 1 s, a pojazd czeka na zakończenie poprzedniego kursu i odbywa pełny planowy postój. Przy gamma=0 silnik SimPy zgadza się z `run_chronological` do 1e-6 s. Nominalny przyjazd i zegar SimPy muszą być zgodne; brak technicznego cofania zegara. Wyłączone holding i blokowanie.

Korytarz 124/144/169/173/174/179 oraz osobny panel izolowanej 179. 179 wybrana z rozkładu przed odczytem efektów: 246 kursów/dzień wobec 96-128 na pozostałych pięciu liniach. Nie jest wybrana według siły zbijania. Dni valid 06/08/14.10.2026, wszystkie kursy dnia symulowane, bank calib dla poprzedników spoza zakresu. Rozcięte łańcuchy są osobnymi procesami, nie przenoszą efektów przez pominięte kursy. Wariant stop widzi wszystkie linie panelu, nie cały Kraków. Każdy parametr lokalny ma zapisane pochodzenie.

Gamma = 0/0.001/0.01/0.05/0.1/0.25/0.5. Przedział 0-0.1 pochodzi z zakresu wcześniejszego dopasowania, nie jest przedziałem ufności. 0.25/0.5 to warianty eksploracyjne. Oba gamma_scope route/stop; route oznacza tę samą linię i kierunek, stop cały przystanek w panelu. Do przyrostu opóźnienia na odcinku dodajemy iloczyn gamma i błędu odstępu. Przy gamma=0 scope nie może zmieniać trajektorii. Bank i wymuszenia wspólne dla wariantów. N=30/dzień, bazowy seed 3501, sparowane replikacje. Brak refitu, promocji lub wyboru gamma na valid.

## Miary i kontrola doboru

Kohorta ustalona wyłącznie z rozkładu: przyjazdy na wewnętrzne przystanki w [07:00,19:00), grupy linia/kierunek/przystanek/dwugodzinny przedział planowego przyjazdu. Minimum 5 zdarzeń/grupę; grupy z wielokrotnym przejazdem tego samego kursu przez ten sam przystanek w przedziale są wykluczone. Referencja h0 to mediana dodatnich planowych odstępów grupy, zamrożona przed symulacją. Rozdzielenie przedziałów ogranicza wpływ dziennych zmian częstotliwości. Nie mieszamy linii w miarach pasażerskich: stop rozszerza interakcje, nie łączy ofert niezastępowalnych linii.

W każdej grupie sortujemy rzeczywiste przyjazdy tej samej zamrożonej kohorty. Odstępy między sąsiadami tego samego pojazdu nie wchodzą do miar. Raportujemy liczebność grup i par, CV_h osobno dla grupy i średnią ważoną liczbą par, udział h<h0/4 oraz średnią h. Brak filtrowania krótkich lub zerowych rzeczywistych odstępów; są celem pomiaru. CV z odchyleniem populacyjnym ddof=0. Przyjazdy przesunięte poza okno nie są usuwane z kohorty; ich udział jest diagnostyką. Zmiana kolejności może zmieniać liczbę wykluczonych par tego samego pojazdu - mianownik zawsze zapisany.

Czas do pierwszej bliskiej pary w rzeczywistym oknie [07:00,19:00) liczony od 07:00, z czasu późniejszego przyjazdu pary. Jeśli brak, zapisujemy found=false i ograniczony czas 12 h, zamiast przypisywać zero lub nieskończoność. Raportujemy osobno prawdopodobieństwo znalezienia oraz średni ograniczony czas; nie interpretujemy go jako średniej nieobserwowanego czasu zdarzenia. Jest to pierwsza para po początku okna, nie czas od startu procesu bez historii.

## Niepewność i interpretacja

Jednostką bootstrapu jest cała sparowana replikacja obejmująca trzy dni, wszystkie gamma/scope/panele; dni mają równą wagę, nie są losowane jako reprezentatywna próba kalendarza. 1000 resampli, seed 3521, 95% CI warunkowe na modelu i dniach; dla pojedynczej próby technicznej pomijamy przedziały. Raport zawiera poziomy i sparowane różnice względem gamma=0. Zera w próbie nie oznaczają zerowego ryzyka w przyszłości.

Baseline może już zawierać bliskie pary przez szum i rozkład. Nie nazywamy pierwszej dodatniej częstości progiem spontanicznego zbijania. Wykresy pozwalają ocenić stopniowy wzrost lub brak jednoznacznej granicy; nie wyszukujemy punktu krytycznego po wynikach. Silna gamma może wywołać ogromne opóźnienia lub częste minimum jazdy; raportujemy te diagnostyki i nie traktujemy eksploracyjnego efektu jako dowodu rzeczywistych korków. Brak modelu popytu, obłożenia i zależnego od pasażerów postoju.

## Bramka wykonania i materiały

Audyt zapisuje populację i protokół. Próba techniczna obejmuje jedną replikację na dobę, całą siatkę i oba panele. Sprawdza zgodność z wariantem chronologicznym dla gamma=0 oraz kolejność i czasy zdarzeń. Pełne obliczenia wymagają zaliczonej próby na tych samych wersjach kodu, protokołu, konfiguracji i wejść. Partycje z SHA, kontrola kompletności i wznowienie bez przeliczenia poprawnych partycji. Pełne wyniki, wykresy CV_h/gamma i udziału bliskich par oraz Marey i animacja dla z góry wybranych 179, 06.10, rep=0, gamma=0/0.01/0.05, scope=route. Materiał obejmuje rozkład i symulacje z jednym zegarem; nie wybieramy najbardziej widowiskowej replikacji. Dane i duże artefakty pozostają poza Gitem.

## Granica opóźnienia dopuszczalnego w symulacji

Pierwsza próba techniczna ujawniła eksplozję dodatniego sprzężenia: zegary rzędu 1e17 s przestają zachowywać dokładność mikrosekundową. Nie rozluźniamy kontroli fizyki. Rewizja zachowuje całą siatkę gamma i ustala jawną inżynierską granicę zastosowania: opóźnienie ponad 86400 s (jedna doba) unieważnia całą realizację. Nie jest to empiryczny próg ruchowy, nie obcinamy opóźnień do limitu. Zapisujemy status i pierwsze przekroczenie, osobno estymujemy udział takich realizacji. Jeśli choć jedna realizacja danej kombinacji panel/scope/gamma jest nieważna, nie publikujemy średniej ani CI jej metryk odstępów z pozostałych realizacji. Nie zastępujemy nieważnego wyniku zerem ani nie usuwamy go z mianownika.

Pokaz z góry ograniczamy do gamma=0/0.01/0.05, czyli wartości z zakresu wcześniejszego dopasowania; jeżeli wybrana realizacja okaże się nieważna, panel ma jawny komunikat o przekroczeniu zamiast zastępczego losowania. Pierwszą próbę uznano za niezaliczoną. Przed pełnym badaniem potrzebna jest próba z tą samą granicą opóźnienia. Granica 24 h i zmiana paneli pokazu są decyzjami po diagnostyce technicznej, nie pierwotną prerejestracją.

## Pokrycie badanych linii i wybór przebiegów do pokazu

Kontrola składu kohort wykazała, że minimum 10 przyjazdów na dwugodzinną grupę kwalifikuje wyłącznie 179, więc panel korytarza nie mierzył pozostałych linii. Przed pełnym N obniżamy minimum do 5 przyjazdów (co najmniej 4 planowe odstępy), zachowując okno i dwugodzinne grupy. Raport zapisuje pokrycie wszystkich sześciu linii i rozkład liczebności; średnie CV krótkich grup pozostają opisową miarą z zależnością od liczebności. Zmiana wynika z audytu planowej populacji, nie maksymalizacji efektu gamma.

Kolejna próba wykazała także, że gamma=0.05 i 0.1 przekraczają domenę w całej dostępnej dobie przy tej replikacji. Pokaz ma teraz z góry wybrane gamma=0/0.01/0.05: baseline, wariant mniejszy oraz jawny panel przekroczenia, jeżeli wystąpi. Jest to wybór demonstracyjny po próbie technicznej, a nie niezależny test ani wybór do estymacji; pełna siatka w analizie pozostaje bez zmian. Nie przelosowujemy dnia lub replikacji w poszukiwaniu efektownego obrazu. Przed pełnymi obliczeniami trzeba potwierdzić pokrycie badanych linii.
