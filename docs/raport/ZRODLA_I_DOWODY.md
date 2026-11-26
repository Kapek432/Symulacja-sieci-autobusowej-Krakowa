# Źródła przeglądu literatury i zakres ich wykorzystania

Sprawdzenie wykonano 18 listopada 2026 r. na pełnym tekście źródeł. Poniższe pozycje wspierają opis metod i kontekst; liczby wynikowe naszego projektu pochodzą z jego artefaktów. Przy porównaniu z literaturą rozdzielamy zgodność ogólnej interpretacji od potwierdzenia konkretnego mechanizmu lub wielkości efektu. Cytaty są krótkimi wskazówkami do odnalezienia ustępu.

## Regulacja odstępów i koszt zapasu

Daganzo C.F., Pilachowski J., *Reducing bunching with bus-to-bus cooperation*, UCB-ITS-VWP-2009-12, 2009. [Pełny tekst w repozytorium UC Berkeley](https://escholarship.org/content/qt0551g0zw/qt0551g0zw.pdf).

Sprawdzono wprowadzenie, fizyczna strona PDF 4, numer drukowany 2, oraz definicję modelu w sekcji 2. Krótki punkt orientacyjny: „Slack, however, reduces the buses’ commercial speed”. Źródło opisuje dodatnie sprzężenie między odstępem a obsługą pasażerów i rozważa regulację na podstawie odstępów z przodu i z tyłu. Status: potwierdzone pełnym tekstem. W raporcie cytujemy wersję working paper z 2009 r., którą rzeczywiście odczytano, bez przypisywania jej numerów stron późniejszej publikacji czasopismowej.

Zakres zastosowania: uzasadnienie rozróżnienia między regularnością i planowym zapasem. Nasz model nie symuluje popytu i wymiany pasażerów, więc wyniku 301 nie przedstawiamy jako testu proponowanej tam strategii ani potwierdzenia dynamiki zbijania.

## Podatność topologiczna i opóźnienie w obiegach

Candelieri A., Galuzzi B.G., Giordani I., Archetti F., *Vulnerability of public transportation networks against directed attacks and cascading failures*, Public Transport 11, 27-49, 2019, DOI 10.1007/s12469-018-00193-7. [Pełny tekst wydawcy](https://link.springer.com/article/10.1007/s12469-018-00193-7), [PDF](https://link.springer.com/content/pdf/10.1007/s12469-018-00193-7.pdf).

Sprawdzono pełny artykuł, w tym sekcje metod analizy grafu, usuwania węzłów i studia przypadku. Streszczenie na pierwszej stronie PDF precyzuje miary: „loss of connectivity and efficiency”. Status: potwierdzone pełnym tekstem. Oceniane sieci obejmują autobusy Florencji i sieć regionu Attyki.

Zakres zastosowania: pokazanie odrębnego podejścia do podatności. Autorzy badają niedostępność elementów grafu i skutki topologiczne. W naszym badaniu odcinek nadal działa, ale czas przejazdu rośnie, a skutek przechodzi przez obiegi. Zgodność rankingu sześciu lokalizacji z DES nie jest pomiarem odporności całego systemu ani utraty dostępności podróży.

## Weryfikacja a walidacja

Sargent R.G., *Verification and validation of simulation models*, Journal of Simulation 7, 12-24, 2013, DOI 10.1057/jos.2012.20. [Strona wydawcy](https://doi.org/10.1057/jos.2012.20), [odczytana kopia pełnego artykułu](https://ics-websites.science.uu.nl/docs/vakken/msosi/VerificationValidationSargent.pdf).

Sprawdzono sekcję 1, fizyczna strona PDF 1, drukowana 12, oraz rozdziały o jakości danych i walidacji operacyjnej. Punkt orientacyjny: „its validity determined with respect to that purpose”. Status: potwierdzone pełnym tekstem. Autor rozdziela poprawność implementacji, poprawność koncepcji, jakość danych i dokładność dla konkretnego zastosowania.

Zakres zastosowania: testy programu i kontrola Unity potwierdzają implementację, natomiast porównanie z GPS sprawdza odtwarzanie obserwacji w określonych warunkach. Sam wynik testów technicznych nie potwierdza jakości przyjazdów i scenariuszy rzeczywistych incydentów.

## Schemat opisu ODD

Grimm V. i in., *The ODD Protocol for Describing Agent-Based and Other Simulation Models: A Second Update to Improve Clarity, Replication, and Structural Realism*, JASSS 23(2), 7, 2020, DOI 10.18564/jasss.4259. [Pełny tekst wydawcy](https://www.jasss.org/23/2/7.html).

Sprawdzono sekcję „ODD’s Benefits and Current Use”. Punkt orientacyjny: „limitations for some kinds of models, e.g., discrete-event simulations”. Status: potwierdzone pełnym tekstem. Źródło wyjaśnia uporządkowanie opisu i możliwość odtwarzania modelu, a także ograniczenia przenoszenia schematu do DES.

Zakres zastosowania: nasz opis korzysta z wybranych elementów ODD jako pomocy redakcyjnej. Nie deklarujemy pełnej zgodności z protokołem ani walidacji modelu przez samo zastosowanie schematu.
