# Konspekt prezentującego - wyniki po zamrożeniu danych

Materiał pomocniczy do [szczegółowego omówienia wyników](README.md). Na spotkanie **27.11.2026** użyj [krótszego materiału dla prowadzącego](../spotkanie-3/README.md). Oba dokumenty korzystają z [końcowej serii](../../results/FINAL_WYNIKI.md): 10 zwykłych dób TEST, trzy doby nietypowe osobno, model wybrany na SELECT. Główna ocena dotyczy średniej z 30 realizacji, a Unity pokazuje pojedynczy przebieg z 9 listopada, seed 60101.

Otwórz obok Unity materiał dla prowadzącego i wykresy. Poniższy wariant pokazu zajmuje 10 minut i obejmuje trzy sceny. Rezerwę, zapas 301 i szczegóły modeli zachowaj do pytań.

## 0:00-2:15 | Cała sieć i GPS/DES

- Przed spotkaniem uruchom `BusReplayComparisonCity` w Play, poczekaj na teren i obie warstwy, ustaw całe miasto i zatrzymaj zegar na **12:00 dnia 9 listopada**. Pakiet obejmuje **155 linii, 10 280 kursów i 573 obiegi**. Liczba 155 dopasowań lokalnych dotyczy rejestru modeli, a 160 ocenialnych linii całych 10 zwykłych dób TEST. [Bieżące sceny i pakiety](../../unity/UNITY_FINAL.md#sceny-i-zakres).
- Pokaż koła GPS i romby DES na wspólnym zegarze. O 12:00 audyt podaje **325 GPS i 484 DES**, w tym **246 i 253 bez flagi przerwy między kursami**. Ta ostatnia kategoria obejmuje też postoje w trakcie kursu. Jeśli zatrzymasz zegar w innej sekundzie, podaj liczby z audytu z ich godziną. [Audyt](../../results/FINAL_AUDYT_LICZNIKOW.md#przykład-o-1200), [wykres zastępczy](../../figures/final-v1/replay-counts.png).
- Pokaż tabelę dokładności: pełny DES **235,93 s**, rozkład **257,22 s**, wariant z rozciętymi obiegami **229,09 s** średniego dobowego RMSE. Przedział różnicy pełnego DES względem rozkładu obejmuje zero; w weekendy pełny DES ma większy błąd od rozkładu. Pełny DES wybrano wcześniej na SELECT. [Ocena i rodzaje dni](../../results/FINAL_TEST_MODELI.md).
- Przy przykładach linii: AR ma najniższy RMSE na 124, 144, 169 i 174, pełny DES na 173, a DES bez wspólnych zakłóceń na 179. To wyniki z jednakową wagą przyjazdów, podczas gdy główna tabela waży doby jednakowo. [Tabela porównawcza](README.md#na-ilu-liniach-każdy-model-ma-najniższy-błąd).
- W razie pytania o modele: AR korzysta z własnego poprzedniego prognozowanego opóźnienia, a model empiryczny losuje przyrosty z CALIB. DES łączy kursy pojazdu w obieg. Ablacja bez wspólnych zakłóceń wyłącza składnik odcinka, a ablacja z rozciętymi obiegami zachowuje go i rozdziela kursy. [Definicje wariantów](README.md#2-jak-dokładnie-modele-odtwarzają-przyjazdy).
- Przy pytaniu o transfer: lokalne dopasowanie ma niższy RMSE od transferu grupowego na czterech z sześciu linii, ale przedział różnicy średnich dobowych RMSE obejmuje zero. [Wyniki transferu](../../results/FINAL_TRANSFER_LINII.md).

## 2:15-5:45 | Incydent i dalsze kursy

- Pokaż [wykres trzech dawek zakłócenia](../../figures/final-v1/disruptions-dose.png). Przy +5 min Rondo Grunwaldzkie -> Konopnickiej oraz Plac Inwalidów -> AGH / UR mają średnio po **20,8 bezpośrednio opóźnionego kursu**, ale **12,4 i 5,4 dalszego kursu** na przebieg. To średnie z 10 dób i 30 powtórzeń na dobę; próg skutku wynosi 60 s względem kontroli.
- Największy średni zasięg dalszych kursów dla +5 min ma Muzeum Narodowe -> Jubilat (**13,9**), a dla +10 min Rondo Grunwaldzkie -> Konopnickiej (**21,1**). Ranking zależy od dawki, obiegów i zapasu; nie dowodzi skutków rzeczywistego incydentu. [Wyniki i ograniczenia](../../results/FINAL_ZAKLOCENIA.md).
- W `BusReplayCityIncident` zatrzymaj zegar około 16:42. Przełącz **Bez zakłócenia** / **Z zakłóceniem** i kliknij **Wczytaj**. Oba warianty dotyczą Muzeum Narodowego -> Jubilat, +5 min, tej samej doby i losowania. Ten pokaz ilustruje jeden przebieg, a liczby zbiorcze pochodzą z raportu. [Instrukcja końcowych scen](../../unity/UNITY_FINAL.md).

## 5:45-8:45 | Nowa linia do Areny

- W `BusReplayNowaLinia` pokaż **Całą trasę**, **Miasteczko AGH** i **Arenę**. Pozostań przy takcie 15 min i parametrach grupy częstych linii. Scena odtwarza końcowy wariant z 9 listopada. [Sterowanie](../../unity/UNITY_S6.md#uruchomienie), [źródła końcowego pakietu](../../unity/UNITY_FINAL.md).
- Końcowe DES obejmuje **3900 przebiegów** w 10 dobach. Miara oczekiwania na nową bezpośrednią linię wynosi **7,7 min do Areny i 7,5 min w powrocie**; nie obejmuje dojść i przesiadek. Zajętość nowej oferty co 15 min to średnio **82,4 pojazdogodziny/dobę**, a wzmocnienia 139/124 **83,8**. [Wyniki i zakres miary](../../results/FINAL_LINIA_ARENA.md).
- Osobno pokaż historyczne porównanie podróży z **6, 8 i 14 października**: nowa linia skróciła **39,2%** z 864 zapytań, wzmocnienie **8,3%**, mediana zmiany w obu wariantach wyniosła zero. Są to planowe podróże z marszem i przesiadkami, bez opóźnień DES. [Wyniki pasażerskie](../../audits/S83_WYNIKI.md), [wykres](../../figures/s83/studio-arena-czas-podrozy.png).
- Gdy scena się ładuje, pokaż [przebieg](../../figures/s84/s6-widok-trasy.jpg) i [punkty dojścia](../../figures/s83-inputs/wejscia-osm.png). Niebieski kolor oznacza fragmenty wymagające sprawdzenia; symulacja nie zatwierdza przejezdności.

## 8:45-10:00 | Wnioski i pytania

Wróć do trzech wniosków z [materiału na 27.11](../spotkanie-3/README.md#4-trzy-główne-wnioski): dokładność średniej prognozy i propagacja po obiegach odpowiadają na różne pytania, krótkie odstępy oceniono na wybranej próbie z kompletem GPS, a zasięg incydentu zależy od dalszych zadań pojazdów. Słabe dodatnie sprzężenie sprawdzono po analizie TEST; końcowy model nadal ma gamma=0.

## Dodatkowy pokaz - widok MSIP

- Widok MSIP jest warstwą prezentacyjną miasta. [Historyczny pokaz z 6 listopada](../../unity/UNITY_MSIP_CITY.md) i jego pomiary wydajności nie są oceną końcowego DES. Przed wystąpieniem sprawdź datę i źródło replayu w otwartej scenie.
- [Zrzuty końcowego interfejsu](../../figures/unity-demo/miasto.png) i [widoku MSIP](../../figures/unity-demo/msip-panorama.png) można wykorzystać podczas wczytywania scen.

## Przygotowanie stanowiska

- Sprawdź lokalne pakiety `final_v1`, `final_v1_arena` i `final_v1_reserve` w `unity/Assets/StreamingAssets/data/` oraz mapę wymaganą przez sceny. [Przygotowanie pakietów](../../unity/UNITY_FINAL.md#odtworzenie-pakietów). Dane pozostają lokalne, poza Git.
- Przećwicz wczytanie i przełączenia wariantów oraz ustawienie daty i godziny. Zatrzymuj zegar przed omawianiem liczników. Pomiary dawnych paczek nie określają czasu startu aktualnego pokazu.
- Przy pytaniu o rezerwę zaznacz, że badanie mierzy dodatkowy odjazd z jednego terminalu, a dalsza jazda rezerwy w Unity jest ilustracją według planu. Próba zespołowa z timerem pozostaje do wykonania.
