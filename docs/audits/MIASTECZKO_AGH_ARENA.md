# S6 - audyt kandydatów linii przez Miasteczko AGH i Arenę

Stan: 05.11.2026. Zakres uzgodniony do rozpoznania: Bronowice Małe przez Miasteczko Studenckie AGH do TAURON Areny oraz przedłużenie do Czyżyn Dworca. Miasteczko i Arena są wymaganymi punktami pośrednimi; lokalizacja końców pozostaje decyzją projektową. Dokument opisuje dane i ograniczenia przed zamrożeniem projektu, nie wyniki nowej linii.

## Wybrany wariant po sprawdzeniu terminali

Użytkownik wybrał Przybyszewskiego - Miasteczko Studenckie AGH - Arena. Zastępuje to pierwotną rekomendację startu w Bronowicach opisaną poniżej. Wybrane słupki Bronowic 10487/13385 są przelotowe, więc nie zapewniają same w sobie początku i końca obiegu. Przybyszewskiego 7423 jest historycznym terminalem 139, a Arena Al. Pokoju 11514 terminalem 124. Nie utożsamiamy obecności terminali w GTFS z potwierdzeniem pojemności pętli lub legalności nowej linii.

W nowym wariancie fragment zachodni pochodzi z 139, wschodni z 124, połączenie na tym samym słupku Placu Inwalidów pozostaje ciągłe. Oba kierunki mają po 21 przystanków. W calib znaleziono 6595 dobrych par na 8089 planowych przejazdów; każda z 40 pozycji odcinków ma co najmniej jedną dobrą parę. Odpada początkowy odcinek Bronowic bez wsparcia, lecz pozostają dwa rzadkie odcinki powrotu przy Dworcu Głównym Wschód. Kompletne szacunki planowe wynoszą 40-42 min do Areny i 37-39 min powrotu. W 12 komórkach powrotu 06/08.10 nadal brakuje dwóch krawędzi; nie zastąpiono ich zerami.

Ślad tej kontroli: `data/processed/scenarios/s6-przybyszewskiego-audit-20261105-v1`, pliki donor-pieces.json, donor-sources.json, short-plan-times.csv i short-calib-coverage.csv. [Zaakceptowany projekt S6](../superpowers/specs/2026-11-05-agh-arena-design.md) proponuje rozkład, porównanie budżetowe, modele i kontrolę losowań. Na etapie audytu nie uruchamiano DES; późniejsze [wyniki pełnego S6](../results/ARENA_NOWA_LINIA.md) są osobnym dokumentem. Poniższa ilustracja i warianty A/B dokumentują wcześniejszy audyt Bronowic i Czyżyn, nie wybrany aktualnie start.

![Schemat wybranej trasy Przybyszewskiego-Arena](../figures/arena-service/wybrana-trasa.png)

Schemat łączy historyczne współrzędne słupków, bez odwzorowania przebiegu ulic. Pochodzenie: wybrana-trasa-sources.json.

## Pierwotny wniosek audytu

Najlepiej przygotowanym do dalszego projektu kandydatem jest wariant do Areny, złożony z ciągłych fragmentów 199 i 124 połączonych na tym samym słupku Placu Inwalidów w każdym kierunku. Ma 24 przystanki w stronę Areny i 26 z powrotem. W szacunku opartym na planowych czasach dawców daje 48-50 min w stronę Areny i 45-47 min z powrotem na kompletnych komórkach audytu.

To wciąż nie jest gotowy wykonalny rozkład. Brakuje dobrego wsparcia obserwacyjnego pierwszego odcinka z Bronowic, a fragment trasy 124 zmienia się między wersjami GTFS. Konieczna jest weryfikacja terminali, skrętów i wybranego kontekstu modelu. Nie przypisano numeru rzeczywistej linii KMK.

Przedłużenie do Czyżyn pozostaje kandydatem, ale nie jest prostym dopisaniem kilku odcinków do obecnego planu. W znanym grafie autobusowym ścieżka od Areny Al. Pokoju do Czyżyn korzysta z innych słupków niż terminal wariantu A i częściowo z krawędzi obsługiwanych tylko nocą. Trzeba oddzielnie rozważyć przejazd przy Arenie, np. przez rejon Wieczystej, zamiast wymuszać obsługę pętli Al. Pokoju. Wybór miejsca obsługi Areny pozostaje otwarty.

## Źródła i znaczenie czasów

Użyto zapisanej pełnej sieci autobusowej z 06/08/14.10.2026 z `data/processed/validation/m4-evaluation-inputs-v1`. SHA manifestu: `5ac134f53fa349e584dc2983774532e904a6c8ebfebb6027ddf8114f710df6ba`. Nazwy i identyfikatory pochodzą z `stops.parquet` tej samej migawki. Dzięki temu nie utożsamiamy nazw z aktualnej mapy z historycznymi słupkami. Nie jest to audyt dzisiejszych objazdów lub aktualnej przejezdności ulic.

Wzorzec fragmentu dawcy to najczęstsza dokładna sekwencja słupków w kursach 14.10 z początkiem fragmentu w [07:00,19:00), przy remisie wybór leksykograficzny. Dla wybranej sekwencji sprawdzono trzy dni i sześć dwugodzinnych przedziałów planowej pory. Szacunek czasu to suma median planowych czasów wychodzących odcinków dawców, z ich planowym postojem. Nie jest prognozą rzeczywistego przejazdu, CI ani czasem jednej zsynchronizowanej podróży: autobus w rzeczywistości wjeżdża w kolejne odcinki o różnych porach. Nie doliczono terminalowych obrotów ani dojazdów technicznych.

Niezależne rozpoznanie grafu szukało ścieżek z zachowaniem słupków i wymaganych węzłów. Nie łączyło dwóch różnych słupków przez samą identyczną nazwę. Złożenie krawędzi używanych przez autobusy nie potwierdza legalności nowej kombinacji skrętów, obsługi peronu ani możliwości postoju. Takich ścieżek nie uznano za gotowy wariant nowej linii.

![Schemat położeń przystanków kandydata do Areny](../figures/arena-service/kandydat-arena.png)

Schemat przedstawia położenia przystanków obu kierunków wariantu A. Odcinki proste łączą punkty, nie odwzorowują dokładnego przebiegu ulic; Czyżyny zaznaczono jako cel dalszego audytu, bez sugerowania zweryfikowanego przedłużenia. Pochodzenie ilustracji i SHA źródeł zapisano w docs/figures/arena-service/sources.json.

## Wariant A - Bronowice Małe do Areny

Korytarz: Bronowice Małe, Zarzecze, Armii Krajowej, Przybyszewskiego, Miasteczko Studenckie AGH, Czarnowiejska, Plac Inwalidów, Nowy Kleparz, Dworzec Główny Wschód, Rondo Mogilskie, Pilotów, Rondo Młyńskie, Ugorek, TAURON Arena Kraków Al. Pokoju. To wariant dzienny przez znane odcinki, nie najkrótsze możliwe połączenie geograficzne.

W stronę Areny fragment 199 od Bronowic do Placu Inwalidów ma 8 przystanków i 43 kwalifikowane kursy dawców 14.10. Fragment 124 od tego samego słupka Placu do Areny ma 17 przystanków i 42 kursy. Po zszyciu wspólnego słupka otrzymujemy 24 przystanki.

Powrót korzysta z fragmentu 124 od Areny do Placu Inwalidów: 17 przystanków i 42 kursy, następnie z 199 do Bronowic: 10 przystanków i 42 kursy. Po zszyciu otrzymujemy 26 przystanków. Różne przebiegi obu kierunków są zachowane; nie odwracamy automatycznie listy przystanków.

- Planowy szacunek do Areny: 48-50 min, komplet 18 komórek dzień/przedział na trzech dniach.
- Planowy szacunek powrotny: 45-47 min, komplet tylko 6 komórek 14.10. Dwanaście komórek 06/08.10 ma jawny brak dwóch krawędzi dawcy; nie uzupełniano ich zerem ani nie publikowano częściowej sumy jako czasu całej trasy.
- W planie 14.10 kierunek do Areny zaczyna się na słupku Bronowice Małe 10487, a powrót kończy na 13385. Arena Al. Pokoju ma identyfikator 11514 w obu fragmentach. Inne słupki w tym samym terminalu nie oznaczają darmowego lub automatycznie legalnego przejazdu między nimi; trzeba sprawdzić obieg terminalowy.

## Pokrycie obserwacjami i modele dawców

Pokrycie sprawdzono na pięciu dniach calib: 05/07/09/12/13.10.2026, na surowych zdarzeniach zapisanych w tej samej migawce wejść. Zastosowano produkcyjne `normalize(obs)`: odrzucono kursy o niejednoznacznym pojeździe i wybrano kanoniczne zdarzenia. Krawędź ma dobrą obserwację tylko przy skończonym dobrym odjeździe źródłowego przystanku i dobrym przyjeździe bezpośredniego następnego przystanku w planie, jak w `prepare_support`. Nie łączono odległych dostępnych obserwacji przez pominięty przystanek.

Dla 48 pozycji krawędzi w czterech fragmentach dawców znaleziono 7539 dobrych par na 9784 zaplanowane przejazdy w oknie [07:00,19:00). To agregat diagnostyczny, nie miara jakości modelu ani udział całej nowej linii zidentyfikowany z danych. 47 pozycji ma co najmniej jedną dobrą parę w calib; jedna pozostaje bez dobrych par u wskazanego dawcy.

- Bronowice Małe 10487 do Zarzecza 18275: 0 dobrych par na 215 planowych przejazdów 199 w pięciu dniach. Na tej samej skierowanej krawędzi jest tylko jedna dobra para innej linii, 164. Samo współdzielenie krawędzi nie daje wystarczającego oszacowania jej zmienności. Potrzebna jest kontrola detekcji startu i surowych obserwacji lub jawny wariant z parametrami przeniesionymi i analizą wrażliwości.
- Dwie krawędzie powrotu, Uniwersytet Ekonomiczny do Dworca Głównego Wschód i Dworzec do Politechniki, mają plan dawcy tylko w jednym z pięciu dni calib oraz w 14.10 wśród dni valid. W calib mają odpowiednio 38 i 33 dobre pary. Nie opisujemy ich jako pięciu dni stabilnego pokrycia.
- Na pozostałych fragmentach minimum dobrych par w jednym dostępnym dniu wynosi 12-15, a najniższe udziały względem planu to około 28,6-35,7%. Wsparcie nie jest równomierne; te minima nie dotyczą odcinka z zerowym pokryciem.

199 i 124 mają indywidualne modele w rejestrze `m4-scaleout-v2/registries/batch-017`. Nie oznacza to indywidualnej kalibracji nowej linii. Trzeba ustalić sposób przenoszenia parametrów i jego wrażliwość oraz jeden wspólny chronologiczny model odniesienia dla nowej oferty i kontroli. Historyczna obecność modelu nie potwierdza jakości predykcji syntetycznej trasy.

## Wariant B - przedłużenie do Czyżyn Dworca

Punkt docelowy Czyżyny Dworzec występuje w tej sieci pod identyfikatorem 8710. Sprawdzono skierowane ścieżki autobusowe między nim i Areną Al. Pokoju, bez dopisywania przejazdu po torach tramwajowych lub nieistniejącej krawędzi.

Pełny historyczny słownik przystanków pozwala znaleźć ścieżkę przez Ogród Doświadczeń, Rondo 308. Dywizjonu, Gałczyńskiego i Rondo Czyżyńskie, z sumą median wag około 8 min w każdym kierunku. Jednak krawędzie między Areną a Ogrodem Doświadczeń i Rondem 308. Dywizjonu mają w badanym dniu wyłącznie nocną 662 jako dawcę. Nie utożsamiamy nocnego planu z czasem dziennym.

Ścieżka w stronę Czyżyn zaczyna się na słupku Arena Al. Pokoju 12887, a powrotna kończy na 12888. To inne stanowiska niż końcowe 11514 wariantu A. Zgodność samej nazwy nie zapewnia ciągłości przejazdu przy przedłużeniu; potrzebna jest weryfikacja ulic, skrętów i stanowisk albo inny wybór obsługi Areny. Nie dodajemy tych 8 min do czasu wariantu A jako zweryfikowanego rozkładu i nie wyznaczamy na tej podstawie potrzebnej floty.

Wstępne wyszukiwanie z niepełnym słownikiem nazw z eksportu Unity dawało bardziej okrężną ścieżkę 17 min. Zastąpiono je w finalnym audycie pełnym stops.parquet tej samej migawki co sieć. To korekta rozpoznania punktów, nie zmiana planu lub danych według efektu symulacji. Pokazuje również, dlaczego nazwa przystanku i najkrótsza ścieżka grafu nie wystarczają do projektu nowej linii.

Pasażerom nowej linii do Czyżyn może odpowiadać obsługa zespołu Arena Wieczysta zamiast pętli przy Al. Pokoju, lecz wymaga to sprawdzenia właściwych słupków, dojścia do Areny i dziennych danych na dalszej trasie. Nie zakładamy, że każdy przystanek zawierający nazwę Arena zapewnia taką samą dostępność celu.

## Orientacyjny rachunek zasobów wariantu A

Suma kompletnych kierunkowych szacunków mieści się w obwiedni 93-97 min. Jeżeli roboczo przyjmiemy po 6 min obrotu na każdym końcu, cykl ma 105-109 min. Sześć minut to ilustracyjne założenie do rachunku, nie empirycznie oszacowany postój nowej linii ani zaakceptowany parametr jej protokołu.

Dla takiego uproszczonego cyklu i równomiernego odstępu 15 min wzór `ceil(cykl / odstęp)` daje 7-8 pojazdów, przy górnej obwiedni 8. Nie jest to minimalna flota, gotowy grafik ani gwarancja utrzymania częstotliwości. Braków czasów w dwóch dniach nie uwzględniono jako kompletnych realizacji; nie dodano transferu między słupkami w Bronowicach, dojazdów, kosztów kierowców, rezerw na zakłócenia lub popytu. Wynik ma jedynie pokazać skalę: nawet wariant nazywany krótszym wymaga istotnych zasobów.

W pełnym eksperymencie budżet musi wynikać z rzeczywistych planów, godzin jazdy i zajęcia bloków oraz liczby kursów, z osobną kontrolą przebudowy. Nie da się uczciwie porównać wariantu B z A, dopóki B nie ma dziennego planu i obiegów. Konfiguracje 10/15/20 min lub inny budżet można rozważyć na etapie projektu, ale nie wybrano ich na podstawie wyników symulacji.

## Co ustalić przed implementacją S6

- Rekomendacja do dalszego projektu: dopracować wariant A jako pierwszy. Wariant B zachować do porównania po rozstrzygnięciu miejsca obsługi Areny i brakujących dziennych odcinków.
- Wybrać jeden stały przebieg albo jawnie wersjonowane plany dni. Nie mieszać najkrótszej ścieżki grafu, wzorca 124 z 14.10 i innej trasy 06/08.10 jako jednej identycznej linii.
- Sprawdzić terminale i ciągłość przejazdu przy zmianie dawców oraz poprawną lokalizację przystanków. Obecność obu odcinków w GTFS nie zastępuje sprawdzenia skrętów i dostępu do stanowiska.
- Ustalić cel nowej relacji i audyt oferty odniesienia. Brak jednego kursu obsługującego Miasteczko i Arenę nie dowodzi braku użytecznego połączenia z przesiadką lub tramwaju.
- Ustalić godziny kursowania i budżet przed wynikami, sposób przeniesienia parametrów oraz obsługę słabego wsparcia. Porównać obecną ofertę, nową linię i wzmocnienie obecnych połączeń przy podobnym budżecie pojazdogodzin, z kontrolą przebudowy obiegów.
- Oceniać podaż i niezawodność; bez popytu i wyboru połączeń nie deklarować liczby pasażerów, zapełnienia lub zysku z przesiadek. Analiza wydarzeniowa wymagałaby własnych założeń, zamiast dopisywania domniemanego popytu do projektu dziennego.

To zakończenie audytu kandydatów, nie zamknięcie [zadania S6](https://github.com/Kapek432/Symulacja-sieci-autobusowej-Krakowa/issues/75). Trasa, godziny, model i budżet pozostają do przyjęcia w projekcie przed uruchomieniem nowych symulacji.

## Odtworzenie i ślad kontroli

Lokalny katalog poza Gitem: `data/processed/scenarios/s6-route-audit-20261105-v1`. Zawiera skrypty rozpoznania i audytu, wybrane wzorce z identyfikatorami, planowe czasy per dzień/przedział, pokrycie calib, opis ścieżek grafu, źródłowe SHA oraz logi. Żaden plik źródeł kalibracji, rejestru lub GTFS nie został nadpisany; nie uruchomiono kalibracji ani DES.

Czasy obliczono wyłącznie z rozkładu, a obserwacje służyły kontroli pokrycia. Najkrótsza ścieżka grafu była diagnostyką i nie została użyta do strojenia efektu nowej linii. Pełna lista słupków wariantu A jest w donor-pieces.json; brakująca komórka czasu ma complete=false i NaN, a brak dobrej obserwacji pozostaje zerową liczebnością, nie zerowym opóźnieniem.
