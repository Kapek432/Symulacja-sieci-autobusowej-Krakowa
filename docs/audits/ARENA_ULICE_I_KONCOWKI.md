# S6 - audyt ulic i terminali

Stan: 05.11.2026. Zakres: [#82](https://github.com/Kapek432/Symulacja-sieci-autobusowej-Krakowa/issues/82), wybrany przebieg Przybyszewskiego - Miasteczko Studenckie AGH - TAURON Arena Kraków (słupek autobusowy przy al. Pokoju). Wynik jest audytem dostępnych danych, z jawnymi konfliktami i brakami potwierdzenia. Nie stanowi operacyjnego zatwierdzenia nowej linii. [Wyniki modelowe S6-v1](../results/ARENA_NOWA_LINIA.md) pozostają zamrożone.

## Najważniejsze ustalenia

- **Potwierdzone w geometrii źródłowej:** cztery fragmenty 139/124 dają ciągłe oba kierunki, bez nowego manewru na połączeniu przy Placu Inwalidów. Długości łamanych GTFS wynoszą 11,107 km do Areny i 12,029 km powrotu.
- **Konflikt geometrii:** powrót na małym rondzie Pilotów/Ułanów pokrywa się z przeciwnym kierunkiem łuku OSM. To konflikt reprezentacji GTFS z OSM, nie dowód rzeczywistego naruszenia przez autobusy. Przygotowano osobny kandydat korekty przez właściwy kierunkowy łuk, bez zmiany obliczeń S6.
- **Brak potwierdzenia pojemności postoju:** plan co 15 min przewiduje przy Arenie do 3 pojazdów jednocześnie na przerwach między kursami, wobec 2 w baseline. Inwentaryzacja ZTP potwierdza lokalizację i typ słupka, ale nie liczbę miejsc dla oczekujących pojazdów.
- **Zaakceptowane dla projektu przez użytkownika:** przejazd tunelem i masa na Warszawskiej nie stanowią przeszkód dla rozpatrywanego S6. Podstawa: deklaracja użytkownika z 05.11.2026, w tym osobista znajomość przejazdu tunelem. Nie wyznaczono z niej liczbowej skrajni ani wyjątku prawnego od ograniczenia masy.

![Przebieg po łamanych GTFS na historycznych ulicach OSM](../figures/arena-service-street/przebieg-gtfs-osm.png)

## Rejestr kontroli

| Element | Ocena | Dowód / pozostała praca |
| --- | --- | --- |
| Oba kierunki i połączenie na Placu | Potwierdzone w źródłach | Cztery kształty GTFS, 40 odcinków, luka połączenia 0 m. |
| Plac / relacja 1981166 i Pilotów / 6804098 | Potwierdzone fałszywe ostrzeżenia dopasowania | Geometria przechodzi niemal prosto; poprzeczne lub przeciwne jezdnie są chwilowymi kandydatami. |
| Rondo Pilotów/Ułanów | Konflikt | Powrót przeciwny do łuku 19847475; osobny kandydat przez 22690908 i 19847420. |
| Relacje via-way, dostęp i warunki | Brak pełnego potwierdzenia | Brak kompletnej weryfikacji topologicznej wszystkich ograniczeń. |
| Dworzec: tunel i wiadukt | Potwierdzony błędny kandydat 2D | Brak wspólnych węzłów, różne layer; wiadukt 3,5 t nie jest potwierdzonym przebiegiem. |
| Tunel / Warszawska | Zaakceptowane przez użytkownika dla projektu | Deklaracja z 05.11.2026: autobus zmieści się w tunelu, masa na Warszawskiej nie stanowi problemu. Bez nowego pomiaru lub dokumentu. |
| Słupek 17840 | Konflikt źródeł | GTFS: 461-82; komunikat MPK: 02 w obu kierunkach. Lokalizacja 82 pokrywa się z inwentaryzacją 01. Nie podmieniono słupka. |
| Przybyszewskiego 351-01 / Arena 112-03 | Potwierdzona identyfikacja | GTFS i ZTP zgodne poniżej metra, autobusowe słupki. |
| Terminale: miejsce postoju i manewry gabarytowe | Brak potwierdzenia operacyjnego | Ciągłe kształty dawców nie potwierdzają miejsca dla dodatkowych autobusów ani obwiedni skrętu. |
| Stan historyczny 06.10 | Brak kompletnego potwierdzenia | Odczyt wybranych identyfikatorów po dwóch błędach pełniejszego zapytania. |

## Źródła i czas ich obowiązywania

GTFS: GTFS_KRK_A_20261012_123022.zip, SHA-256 `1dda9ab3ee73d929f413cc29663107af8042b891ebd6abafee38b4d6961c4c55`. Kursy aktywne 14.10 pochodzą z zamrożonej sieci m4-evaluation-inputs-v1, SHA manifestu `5ac134f53fa349e584dc2983774532e904a6c8ebfebb6027ddf8114f710df6ba`. Wybrano te same dokładne sekwencje dawców co w S6, następnie modalny shape_id w kursach z początkiem fragmentu w [07:00,19:00), przy remisie leksykograficznie. Prefiks daty w trip_id nie zastępuje kalendarza aktywności kursu.

OSM: historyczne zapytanie Overpass dla 14.10.2026, 12:00 UTC, bbox 50.06293,19.89425,50.08267,19.99051. Odpowiedź ma 23001 dróg, 173 punkty przystankowe i 148 relacji ograniczeń skrętów; SHA odpowiedzi `9e59e22cfae618e101d38c91d9aed296a95f7aea777d238162eecb997ed9206c`. Zachowano zapytanie, odpowiedź i metadane pobrania. Znaczenie historycznego parametru date określa [dokumentacja Overpass](https://wiki.openstreetmap.org/wiki/Overpass_API/Overpass_QL). Lokalne wcześniejsze features.geojson z 19.10 nie zawierało relacji skrętów; nie użyto go jako ich dowodu ani nie nadpisano cache.

Dla 08.10 dodatkowe zapytanie obejmuje wskazane drogi i wszystkie relacje restriction w bbox. W wybranym zbiorze nie znaleziono zmian tagów, węzłów i geometrii względem 14.10. Dwa pełniejsze zapytania dla 06.10 zwróciły HTTP 502; mniejsze zapytanie po ustalonych identyfikatorach dało 458 obiektów. W tym wybranym zbiorze zmienił się wyłącznie tag smoothness drogi Stanisława Lema 356970697. Zapytanie po identyfikatorach nie wyklucza innych relacji istniejących 06.10, a usuniętych przed 14.10; kompletna kontrola tego dnia pozostaje niepotwierdzona. Różnice samej obecności geometrii w formacie odpowiedzi odróżniono od zmian członków relacji.

ZTP: publiczna [warstwa przystanków](https://services-eu1.arcgis.com/svTzSt3AvH7sK6q9/arcgis/rest/services/Przystanki_Komunikacji_Miejskiej_w_Krakowie/FeatureServer/0), wskazywana przez [portal danych ZTP](https://ztp.krakow.pl/dane-otwarte), odczyt 05.11.2026. Zapytanie o oba zespoły zwróciło 7 obiektów; SHA odpowiedzi `04ffb62b8bcac2cdf0525501545c0fd74b7f243af9a19f7373316bd591918e97`. Pola validFrom/validUntil są puste, więc nie przypisujemy wszystkim atrybutom gwarantowanej ważności w październiku.

## Odtworzenie obu kierunków

Rzutowano wszystkie przystanki pełnego kursu na właściwą łamaną bez cofania po długości łuku, a dopiero potem wycięto fragment S6. Zachowano każdą krzywiznę kształtu i nie stosowano prostego łączenia przystanków ani pierwszej dowolnej geometrii wspólnej pary.

- Przybyszewskiego-Plac: shape 327855, 43/43 kwalifikowanych kursów, 2379,1 m, maksymalne odsunięcie przystanku od łamanej 7,8 m.
- Plac-Przybyszewskiego: shape 327853, 42/42 kursy, 2827,5 m, maksymalnie 8,6 m.
- Plac-Arena: shape 327742, 42/42 kursy, 8728,3 m, maksymalnie 15,6 m przy Dworcu Głównym Wschód.
- Arena-Plac: shape 327743, 42/42 kursy, 9201,3 m, maksymalnie 41,4 m przy słupku 17840 Dworca Głównego Wschód. To istotna luka dla dokładnego ustawienia pojazdu przy przystanku.

Na Placu obie pary fragmentów spotykają się w tym samym punkcie łamanej, z luką 0 m i zgodnym kierunkiem dalszej jazdy. Połączenie dawców nie wprowadza tu nowego skrętu. Syntetyczny kurs ma nadal 21 przystanków na kierunek i 40 skierowanych pozycji odcinków łącznie.

## Kontrola kierunkowości i skrętów

Diagnostyka wytypowała kandydatów dróg co 5 m, w promieniu 15 m, z filtrem zgodności osi abs(cos) >= 0,8. Różnica odległości dwóch najlepszych kandydatów poniżej 2 m oznacza niejednoznaczność. Te wartości są parametrami rozpoznania geometrii, nie progami kalibracji ani dowodem legalności. Spośród 4628 próbek 395 jest niejednoznacznych, a jedna nie ma kandydata spełniającego filtr. Nie przypisujemy pozytywnej oceny ulicznej wszystkim pozostałym próbkom.

- **Potwierdzony fałszywy kandydat skrętu, Plac Inwalidów:** relacja 1981166 zabrania konkretnego skrętu w lewo. Dopasowanie chwilowo wybiera poprzeczną drogę na skrzyżowaniu; sam przebieg GTFS ma tam zmianę kierunku około 1,5 stopnia na otoczeniu +/-15 m. To nie jest ten manewr.
- **Potwierdzony fałszywy kandydat skrętu, Pilotów:** przy relacji 6804098 pojedyncza próbka przypisana jest niejednoznacznie do jezdni o przeciwnym kierunku. Łamana przechodzi dalej niemal prosto; nie potwierdzono wykonania zabronionego manewru na tej jezdni.
- **Konflikt geometrii, rondo Pilotów/Ułanów:** dwie próbki powrotu biegną przeciwnie do łuku 19847475. [Tag junction=roundabout implikuje kierunek jednokierunkowy](https://wiki.openstreetmap.org/wiki/Tag:junction%3Droundabout). Przy źródłowej generalizacji łamanej nie można tego przedstawić jako zweryfikowanego toru przejazdu. Dotyczy odcinka 8296-7503, Spadochroniarzy-Akacjowa.
- **Brak pełnego potwierdzenia relacji wieloodcinkowych:** 20 relacji w wycinku ma via typu way; osiem ma drogę wejściową obecną w kandydatach przebiegu. Nie znaleziono całego zabronionego łańcucha w dopasowanych sekwencjach, ale ograniczona rozdzielczość i niejednoznaczność nie pozwalają uznać tego za pełną weryfikację. Zapisano je osobno w via-way-review.json.

Nie wykryto w wybranych kandydatach prostego zakazu bus/psv/access typu no/private. Brak takiej flagi nie dowodzi dopuszczenia. Nadal trzeba uwzględnić oznakowanie, wyjątki, warunki czasowe i parametry pojazdu.

## Poziomy ulic, gabaryty i dostęp

Przy Dworcu jedna próbka została przypisana do wiaduktu 25069635 z maxweight=3.5 i layer=1. Poprzednie i następne próbki leżą na tunelu 25069632 z layer=-1; obiekty nie mają wspólnych węzłów. To błędne skojarzenie w dwóch wymiarach, nie dowód wjazdu autobusu na ten wiadukt. [Znaczenie layer](https://wiki.openstreetmap.org/wiki/Key:layer) wymaga zachowania rozdziału poziomów. Eksport Unity powinien wykorzystać właściwy profil tunelu/mostu zamiast najbliższej powierzchni w rzucie poziomym.

Drogi tunelu 25069632/25069633 mają maxheight=below_default bez liczby. Wykonany audyt nie potwierdza konkretnej skrajni ani zgodności wybranego autobusu. Warszawska 19843701 ma maxweight=7.5 wraz z opisem pasa autobusowego; nie wyprowadzamy z samego pasa automatycznego wyjątku od ograniczenia masy. Potrzebne jest potwierdzenie właściwego zakresu oznakowania. Tag maxheight=default na innych drogach nie jest w tym audycie traktowany jako nowy liczbowy limit.

## Terminale i zapotrzebowanie na miejsce postoju

- **Potwierdzona identyfikacja:** Przybyszewskiego, GTFS 7423, kod 351-01. ZTP klasyfikuje go jako autobusowy i zatokę. Różnica położenia względem GTFS jest poniżej metra. Słowo „terminal” w modelu oznacza miejsce zmiany kursu w obiegu, a nie potwierdzony wydzielony plac postojowy.
- **Potwierdzona identyfikacja:** Arena, GTFS 11514, kod 112-03. ZTP oznacza słupek autobusowy na jezdni; 112-01/02 są tramwajowe i nie zostały z nim utożsamione. [Komunikat MPK z 25.09.2026](https://mpk.krakow.pl/artykul/3054/rozklady-jazdy) wskazuje 112-03 jako końcowo-początkowy linii 124. Nie podaje pojemności miejsca postoju dla dodatkowych pojazdów.
- **Potwierdzona ciągłość geometryczna, bez potwierdzenia miejsca postoju:** łamane przy Przybyszewskiego kończą się i zaczynają w tym samym punkcie, a przy Arenie różnica rzutów wynosi około 0,25 m. Zmiana kierunku stycznej to odpowiednio około 7,3 i 2,4 stopnia. Model nie wymaga nowego nawrotu w punkcie zatrzymania; obieg dojazdowy występuje w kształcie dawcy.
- **Brak potwierdzenia pojemności:** w planie co 15 min szczyt jednoczesnej obecności na przerwach między kursami wynosi przy Przybyszewskiego 2 pojazdy łącznie, w tym najwyżej 1 dodany (baseline również ma szczyt 2). Przy Arenie są to 3 łącznie, w tym najwyżej 2 dodane (baseline: 2). Wynik jest taki sam w trzech dniach S6.

Obecność policzono w półotwartych przedziałach od planowego końca poprzedniego kursu do odjazdu następnego przy zgodnym stop_id. To zapotrzebowanie na obecność w rejonie terminalu, nie dowód, że wszystkie pojazdy zajmują peron. Nie wliczono przygotowania pierwszego kursu, postoju po ostatnim kursie i dojazdu z/do zajezdni. Sześć minut minimum w planie nie gwarantuje miejsca do wykonania postoju. Dalsza ocena wymaga inwentaryzacji stanowisk, zasad użytkowania i ewentualnego postoju poza peronem.

![Terminale, poziomy ulic i konflikty geometrii](../figures/arena-service-street/punkty-kontroli.png)

## Kandydat korekty i przekazanie do kolejnych zadań

Przygotowano segments-candidate-roundabout.geojson: tylko odcinek powrotu 8296-7503 otrzymuje kierunkowe łuki OSM 22690908 i 19847420, z dojazdem 82800628 i wyjazdem 82800562. Połączenia z oryginalną łamaną są oddalone o około 0,785 i 0,127 m. Długość tego odcinka zmienia się z 402,05 do 425,47 m, czyli o 23,42 m. Zachowano identyczne końce odcinka i listę przystanków. Fioletowa przerywana linia na mapie pokazuje tę propozycję.

To osobny kandydat geometrii, oznaczony candidate_only_not_applied_to_S6. Nie zmieniono rozkładu, modeli ani wyników S6-v1. Dla #83 i #84 przekazano źródłowe route.geojson (2 kierunki) i segments.geojson (40 odcinków), z pochodzeniem i ostrzeżeniami. Nie wolno przedstawiać ich jako geometrii zatwierdzonej operacyjnie. Kandydat korekty przeszedł dodatkową kontrolę łączności i kierunkowości OSM, opisaną poniżej; nadal wymaga przeglądu przed przyjęciem; ewentualna zmiana odcinków, czasów lub obiegów wymaga osobnej wersji eksperymentu.

Przed realnym uruchomieniem lub pokazem deklarującym zweryfikowaną przejezdność pozostają: przyjęcie poprawnej geometrii ronda, doprecyzowanie położenia słupka 17840, potwierdzenie pojemności postoju na terminalach i ewentualnej obwiedni skrętu wybranego pojazdu oraz domknięcie ograniczonej kontroli relacji wieloodcinkowych. To wynik audytu, a nie pominięte pozytywne kontrole.

## Odtworzenie i weryfikacja

Artefakt lokalny poza Gitem: data/processed/scenarios/s6-street-recon-20261105-v1. Zawiera surowe odpowiedzi i metadane zapytań, kształty, kandydatów dopasowania, wybrane relacje, planową obecność na terminalach, geometrię źródłową, kandydat korekty, skrypty i manifest SHA. Metoda i parametry diagnostyki są jawne. Ponowne pobieranie źródeł wykonuje się do nowej wersji katalogu; zachowany zestaw służy odtwarzaniu analizy bez sieci.

Sprawdzono 40 odcinków i 2 kierunki, zgodność list przystanków z protokołem S6, integralność źródeł i plików figur oraz zachowanie zamrożonych wejść i wyników S6. Mapy obejrzano. Kod produkcyjny nie został zmieniony; nie wykonywano nowego DES, kalibracji ani powtórnego pełnego zestawu testów symulacji dla samego audytu danych.

## Uzupełnienie weryfikacji źródłowej - 05.11.2026

### Co udało się dodatkowo potwierdzić

**Tunel jest elementem oficjalnej trasy istniejącej linii 124.** [Komunikat MPK z 25.09.2026, część „Linie autobusowe”, punkt 124](https://mpk.krakow.pl/artykul/3054/rozklady-jazdy) prowadzi od 26.09 linię przez Pawią, tunel Kalinowskiego i Lubomirskiego. Wskazuje także końcowo-początkowy słupek Arena 03. To mocniejszy dowód funkcjonowania autobusowej trasy dawcy niż sam brak zakazu w OSM. Nie określa jednak skrajni, parametrów obsługującego pojazdu ani uprawnienia dodatkowej linii S6. Publiczny [opis wykonawcy inwentaryzacji tunelu Capnor](https://www.capnor.com/pl/realizacje/tunel-drogowy-im-sw-rafala-kalinowskiego-w-krakowie) potwierdza istnienie pomiarów i dokumentacji przekrojów, ale nie udostępnia w opisie liczbowej skrajni. Nie zastąpiono jej wysokością innego tunelu ani wysokością konstrukcji.

**Kandydat poprawy ronda jest zgodny z lokalną topologią historycznego OSM.** Ponownie sprawdzono łańcuch 82800628 -> 22690908 -> 19847420 -> 82800562: każdy kolejny element ma wspólny węzeł z poprzednim; oba łuki ronda są przechodzone w kolejności węzłów OSM, a odwrócony przejazd dojazdem i wyjazdem nie jest zabroniony ich tagiem oneway. W zachowanym wycinku nie ma relacji restriction dotykającej tych czterech dróg. Jest to kontrola zgodności z OSM 14.10, bez potwierdzenia aktualnego oznakowania, obwiedni pojazdu i kompletności tagowania. [Komunikat miejski z 28.02.2025](https://krakow.pl/getPdf?dok_id=291658) opisuje ruch okrężny oraz zawracanie 424 na skrzyżowaniu Pilotów/Akacjowej/Ułanów. Potwierdza historyczne wykorzystanie skrzyżowania przez autobusy, ale dotyczy organizacji budowlanej z 2025, więc samodzielnie nie rozstrzyga ruchu w październiku 2026.

### Nowy konkretny konflikt przy Dworcu

Ten sam komunikat MPK wskazuje Dworzec Główny Wschód 02 w obu kierunkach. Zamrożony GTFS i wybrany dawca powrotny S6 zawierają natomiast stop_id 17840, kod 461-82; kierunek do Areny używa 12070, kod 461-02. To rozbieżność identyfikacji słupka, a nie wyłącznie mała niedokładność rysunku trasy.

Odczyt inwentaryzacji ZTP dla całego zespołu zwrócił osiem obiektów: 01, jego sześć stanowisk i 02; brak w nim 82. Punkt GTFS 461-02 jest od odpowiednika ZTP oddalony o 0,52 m. Punkt GTFS 461-82 leży 0,20 m od lokalizacji ZTP 461-01 i 41,39 m od powrotnej łamanej dawcy; punkt 02 leży 15,68 m od tej łamanej. Nie wolno wywnioskować z tego, że 82 jest na pewno błędem: może reprezentować rozwiązanie tymczasowe albo niespójność źródeł, której daty nie wyjaśnia inwentaryzacja. Potrzebny jest komunikat o obsłudze 82 dla badanego okresu lub wyjaśnienie organizatora. Nie zamieniono 17840 na 12070 w zamrożonym S6. Przed #83/#84 należy jawnie rozstrzygnąć wersję obsługi tego zespołu; sama mniejsza odległość od łamanej nie wystarcza.

### Czego publiczne źródła nadal nie rozstrzygają

- Nie znaleziono potwierdzenia dostępności dodatkowych miejsc postoju na Przybyszewskiego ani przy Arenie. Oficjalny końcowo-początkowy słupek linii 124 nie oznacza wolnego miejsca dla dodatkowych autobusów. Ogólny parking autokarów obiektu Arena nie jest automatycznie zapleczem KMK.
- Nie uzyskano liczbowej skrajni tunelu ani zakresu wyjątku od tagu maxweight=7.5 na Warszawskiej. W zachowanym pełnym zestawie tagów tej drogi nie ma wyjątku masy dla bus/psv; jest bus:lanes. Na etapie kwerendy był to brak potwierdzenia, nie stwierdzony zakaz kursowania S6. Późniejsza deklaracja użytkownika przyjmuje te dwa punkty jako zaakceptowane dla projektu, zgodnie z decyzją poniżej.
- Nadal nie wybrano profilu taboru S6; nie można potwierdzić gabarytów, masy i obwiedni skrętu dowolnego autobusu na podstawie przejazdu istniejącej linii.
- Ponowne zapytanie o wszystkie relacje restriction w bbox na 06.10 zakończyło się HTTP 502, a próba na serwerze lustrzanym przekroczyła czas oczekiwania. Nie uznano zapytań za udany odczyt ani nie zastąpiono historycznych danych stanem bieżącym. Kontrola wieloodcinkowych ograniczeń i kompletności historycznej pozostaje otwarta.

Nowy zestaw dowodów poza Gitem: data/processed/scenarios/s6-street-followup-20261105-v1, manifest SHA-256 `c7f72705f1b5c9df555b33d834010858c6f23ed767c71ba260acfb912f8d0c29`. Zachowano odpowiedzi MPK, miasta, Capnor i ZTP, metadane obu nieudanych zapytań OSM, skrypty i findings.json. Poprzedni zestaw audytu i jego manifest pozostały bez zmian. Ponowne obliczenia wykonuje `uv run python data/processed/scenarios/s6-street-followup-20261105-v1/s6-followup-analyse.py`; odczytuje zachowane źródła i zapisuje wyniki lokalnego audytu.

## Decyzja użytkownika - tunel i masa na Warszawskiej

05.11.2026 użytkownik potwierdził, że autobus zmieści się w tunelu na podstawie osobistej znajomości przejazdu, oraz że masa na Warszawskiej nie stanowi problemu. Dla rozpatrywanego eksperymentu S6 przyjmujemy oba punkty jako zaakceptowane przez użytkownika i zdejmujemy je z listy blokad projektu. Źródłem tej decyzji jest deklaracja użytkownika; nie jest to nowy pomiar skrajni, identyfikacja konkretnego pojazdu ani dokument określający wyjątek od ograniczenia masy. Zachowujemy wcześniejsze wyniki kwerendy jako historię dowodów.

Otwarte pozostają: konflikt słupka 82/02 przy Dworcu, przyjęcie kandydata poprawy geometrii ronda, dostępność postoju na obu końcach oraz pełna kontrola ograniczeń i historycznych relacji. Deklaracja dotycząca tunelu i masy nie rozstrzyga tych osobnych punktów.

## Domknięcie kontroli dostępnych danych - 05.11.2026

### Dworzec: dodatkowy dowód przekazany przez użytkownika

Użytkownik przekazał zrzut rozkładu 124 w kierunku Os. Podwawelskiego. Lista pokazuje Dworzec Główny Wschód 01. To jest zgodne z lokalizacją historycznego punktu GTFS 461-82 przy inwentaryzowanym 461-01 i wspiera obserwację użytkownika o wjeździe na plac. Na zrzucie nie ma adresu strony ani daty obowiązywania rozkładu; wybrana kategoria „piątek” nie jest datą. Nie dowodzi to równoważności numerów 82 i 01 w październiku ani nie usuwa sprzeczności z komunikatem MPK wskazującym 02. Dla odtwarzania historycznego S6 zachowujemy stop_id 17840 i oryginalną nazwę/kod źródła; w przyszłym pokazie można dodać opis „przy lokalizacji 01, historyczny kod 82”, bez nadpisywania identyfikatora i bez deklarowania rozstrzygnięcia konfliktu.

[Zachowany zrzut rozkładu przekazany przez użytkownika](../figures/arena-service-followup/dworzec-124-screen.png). Pochodzenie, brak daty ważności i SHA zapisano w sources.json figur.

### Relacje via-way: cała lista zamiast tylko dopasowanych dróg wejściowych

Rozszerzono kontrolę na wszystkie 20 relacji via-way z historycznego wycinka 14.10 i wszystkie cztery fragmenty dawcy: 80 par relacja/fragment. Dla jednej relacji uzupełniono brakującego członka 206880053 osobnym historycznym zapytaniem; pozostałe źródła zachowano. Każdy łańcuch zorientowano według wspólnych węzłów from-via-to, zamiast zakładać, że kierunek węzłów wszystkich dróg jest zgodny z manewrem.

To nadal analiza łamanych, nie pełne dopasowanie topologiczne ani potwierdzenie oznakowania. Parametry diagnostyczne: próbkowanie członków łańcucha nie rzadziej niż co 2 m, otoczenie wejścia 20 m, zgodność kierunku wejścia cos >= 0,5 i wykrycie przeciwnego kierunku cos < -0,7. Tolerancja 20 m obejmuje bliskie sąsiednie jezdnie i nie jest dokładnością pomiaru. W 71 parach źródłowy przebieg nie podchodzi zgodnie do wejścia zakazanego manewru, w 7 rozchodzi się z dalszym łańcuchem, a 2 skierowano do dodatkowej interpretacji geometrycznej. Wyniki nie oznaczają 80 niezależnych ograniczeń.

Dwie ostatnie pary to relacje 13936980 i 13936985 dla east-out. Obie kończą się łącznikiem 217157711 przez rozdział jezdni przy Lema/Jana Pawła II. Łamana GTFS kontynuuje Lema, zamiast kończyć zakazany nawrót tym łącznikiem; na jego końcu zgodność kierunku z najbliższym fragmentem GTFS ma cos około 0,024. Wniosek z przeglądu mapy i kierunków: nie zidentyfikowano całego zakazanego manewru w źródłowej geometrii. Przypadki i przesłanki są zapisane osobno w manual-via-review.json. Domknięto tę kontrolę porównania źródeł dla 14.10, bez podnoszenia jej do dowodu dopuszczenia operacyjnego i bez przenoszenia na niekompletny stan 06.10.

![Kierunkowe łańcuchy zakazów i przebiegi źródłowe](../figures/arena-service-followup/zakazy-wieloodcinkowe.png)

### Postój: porównanie trzech istniejących ofert

Przeliczono zapisane plany wszystkich trzech dni S6, bez zmiany rozkładów i bez ponownego DES. Poniższe wartości są identyczne dla 06, 08 i 14.10. Czas „ponad 2” jest łącznym czasem planowanej jednoczesnej obecności więcej niż dwóch autobusów na przerwach między kursami. Liczba 2 służy porównaniu ze szczytem baseline, nie jest ustaloną pojemnością terminalu.

| Oferta | Przybyszewskiego: szczyt | Przybyszewskiego: min ponad 2 | Arena: szczyt | Arena: min ponad 2 |
| --- | --- | --- | --- | --- |
| Baseline | 2 | 0 | 2 | 0 |
| S6 co 10 min | 3 | 94,5 | 3 | 1 |
| S6 co 15 min | 2 | 0 | 3 | 140 |
| S6 co 20 min | 3 | 59 | 3 | 1 |

Rzadsza oferta nie usuwa szczytu trzech pojazdów; znaczenie ma również konstrukcja obiegów i długość przerw. Wynik nie pozwala uznać, że wariant co 10 min jest infrastrukturalnie lepszy lub że 140 minut oznacza blokowanie peronu: analizujemy obecność w rejonie końca trasy, a nie fizyczne zajęcie stanowiska. Wszystkie plany mogą wymagać ustalenia postoju poza słupkiem, korekty obiegów albo potwierdzenia wystarczającego miejsca. Nie przesuwano odjazdów na podstawie nieznanej pojemności.

### Przekazanie geometrii i stan odbioru

Zapisano route-street-v2.geojson (2 kierunki) i segments-street-v2.geojson (40 odcinków), wersja s6-street-v2-audit. To rekomendowana geometria do dalszej pracy projektowej, z korektą ronda na odcinku 8296-7503 i zachowaniem historycznych identyfikatorów przystanków. Oba końce poprawianego odcinka i wszystkie listy przystanków pozostają zgodne z S6-v1. Nie zmieniono konfiguracji, czasów, obiegów ani wyników starego eksperymentu; metadane eksportu jawnie to zaznaczają. Eksport nie stanowi zgody na uruchomienie linii i nie deklaruje dokładnego toru obsługi słupka 82.

Audyt dostępnych danych ma mapy, rejestr kontroli, jawne założenia użytkownika, eksport i odtwarzalne kontrole. Do oceny rzeczywistej wykonalności pozostają: potwierdzenie miejsca postoju i ewentualnej obwiedni skrętu taboru, wyjaśnienie historycznych numerów słupka Dworca oraz kompletność ograniczeń historycznych i oznakowania. W #83/#84 należy zachować te ograniczenia i świadomie wybrać wersję geometrii, zamiast utożsamiać skorygowany eksport z zamrożonym S6-v1. Issue pozostaje otwarte do przeglądu wyników.

Odtwarzanie: `uv run --group geodata python tools/geodata/audit_arena_street_checks.py`. Skrypt jest w repozytorium i korzysta z zachowanych lokalnych źródeł, bez sieci i bez DES. Wejściowe SHA, wyniki 80 kontroli, ręczne rozstrzygnięcia, 24 zestawienia postoju i eksporty są w data/processed/scenarios/s6-street-final-20261105-v1; manifest SHA-256 `5665563f61c305cae592651d1b9e6c7066585f94176831fb07477f3dbf96adfe`. Surowe dane nie trafiają do Gita.

## Uzupełnienie po kontroli źródeł S83 (06.11)

Porównanie lokalnych archiwów wykazało brak definicji stop_id=17840 w A z 04/06/08.10 i obecność od wydania 12.10. Zapisany plan hipotetycznej linii S6 pozostaje niezmieniony; w adaptacji S83 definicja 17840 z A12 ma jawną rolę hipotetyczną dla wcześniejszych dni. Nie dowodzi to obsługi słupka 82 w bazowych kursach 06/08.10 ani nie rozstrzyga konfliktu 82/01/02. [Pochodzenie i ograniczenia adaptacji](ARENA_PODROZE_NORMALIZACJA_OFERT.md).
