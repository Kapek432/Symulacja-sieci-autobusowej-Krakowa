# Nowa linia AGH - TAURON Arena

Pomysł zespołu zakłada bezpośrednią linię od Przybyszewskiego przez Miasteczko Studenckie AGH do Areny. Pytanie dla organizatora brzmi, czy warto uruchomić nową trasę, czy dodatkowe kursy 139 i 124 przyniosą podobną poprawę przy zbliżonym nakładzie. Trasa zaczyna się na Przybyszewskiego, skąd ruszają kursy 139, i łączy fragmenty 139 i 124 przy Placu Inwalidów. W obu kierunkach zaplanowano po 21 przystanków.

![Schemat trasy w obu kierunkach](../figures/arena-service/wybrana-trasa.png)

## Planowa podróż od Klubu Studio do Areny

Porównaliśmy podróże z 6, 8 i 14 października 2026 r. na historycznych rozkładach autobusowych MPK i Mobilis oraz tramwajowych. Połączenie mierzymy od Klubu Studio do wejścia nr 1 Areny, w obu kierunkach. Kontrolnie użyliśmy też początków na Przybyszewskiego i Placu Inwalidów. W każdej relacji sprawdziliśmy godziny od 07:00 do 18:55 co pięć minut. Graf pieszy pochodzi z historycznego OSM. Dla obu słupków Miasteczka do Klubu Studio przyjęto około 120 s z lokalnej obserwacji. Router szuka najwcześniejszego przyjazdu z maksymalnie dwiema przesiadkami. Dla hipotetycznej linii w dwóch wcześniejszych dobach wykorzystano definicję stanowiska Dworzec Główny Wschód z nowszego rozkładu.

[Punkty startu i dojścia przy Klubie Studio oraz Arenie](../figures/arena-journey-inputs/wejscia-osm.png).

Przy takcie co 15 min **339 z 864** zapytań w relacji Studio - Arena było szybszych względem bazy po dodaniu linii. Wzmocnienie 139/124 poprawiło **72 z 864**. Planowy nakład wyniósł odpowiednio 82,39 i 82,86 pojazdogodziny dziennie. Mediana różnicy w stosunku do bazy była zerowa dla całej relacji. Zysk zależy więc od godziny i od dostępnych przesiadek. [Wykres czasów](../figures/arena-journeys/studio-arena-czas-podrozy.png), [składowe podróży](../figures/arena-journeys/studio-arena-skladniki-czasu.png)

## Regularność kursów w listopadowym DES

W dziesięciu zwykłych dobach TEST porównaliśmy ofertę bazową, dodatkowe 139/124 i nową linię co 10, 15 lub 20 min, z trzema zestawami parametrów przeniesionych z innych linii. Miara oczekiwania dotyczy bezpośrednich kursów między słupkami. Przy takcie 15 min i parametrach grupy częstych linii wyniosła **7,7 min do Areny i 7,5 min w powrocie**. Baza i wzmocnienie dawały połączenia na fragmentach trasy, ale bez bezpośredniej relacji między tymi słupkami Miasteczka i Areny. Takt 15 min wymagał siedmiu pojazdów w szczycie i 82,4 pojazdogodziny na dobę. Przy 20 min wystarczało sześć pojazdów i 70,0 pojazdogodzin. [Wyniki relacji](../benchmarks/final-v1/arena-direct-summary.csv), [koszty](../benchmarks/final-v1/arena-resources-summary.csv), [wykres](../figures/final-v1/arena-direct-wait.png)

Wniosek zależy od celu. Jeśli priorytetem jest bezpośredni dojazd z Miasteczka, nowa linia tworzy ofertę, której samo wzmocnienie 139 i 124 nie zapewnia. Jeżeli celem jest skrócenie każdej podróży do Areny, zysk trzeba oceniać dla konkretnych godzin. Do decyzji o takcie potrzebne są dane o popycie, w tym w godzinach wydarzeń, i koszt obsługi. Przed wprowadzeniem linii trzeba potwierdzić miejsce na pętli, tory skrętów i stanowisko przy Dworcu. Komunikat MPK potwierdza przejazd 124 tunelem Kalinowskiego i obsługę słupka Arena Al. Pokoju 03 w analizowanym okresie. [Komunikat MPK](https://mpk.krakow.pl/artykul/3054/rozklady-jazdy), [scena Unity](../unity/README.md#sceny-do-pokazu)

## Odtworzenie

Listę wejściowych archiwów A/M/T, przypisania słupków i odciski przygotowanych ofert opisują [źródła porównania rozkładów](../../configs/journeys/arena_sources.yaml). Zapisane protokoły `protocol-600.yaml`, `protocol-900.yaml` i `protocol-1200.yaml` oraz wyniki są w lokalnym katalogu `data/processed/scenarios/s83-walk-tiles-20261106-v1/platforms-v10`. Przy powtórzeniu wybierz nowy katalog wyjściowy. Przykład dla taktu 15 min:

~~~bash
uv run compare-journeys freeze --protocol data/processed/scenarios/s83-walk-tiles-20261106-v1/platforms-v10/protocol-900.yaml --output data/processed/scenarios/arena-podroze-wejscia
uv run compare-journeys run --inputs data/processed/scenarios/arena-podroze-wejscia --output data/processed/scenarios/arena-podroze-nowy
uv run compare-journeys report --output data/processed/scenarios/arena-podroze-nowy
~~~

[Aktualny protokół symulacji](../experiments/ARENA_PROTOKOL.yaml), [odtworzenie raportów końcowych](../model/eksperymenty.md).
