# Planowy czas podróży do TAURON Areny

Na sprawdzonym grafie dla oferty co 15 min nowa linia skraca czas podróży między Klubem Studio i wejściem nr 1 Areny względem obecnej siatki w 339 z 864 zapytań (39,2%). Porównywalne budżetowo wzmocnienie linii 139 i 124 skraca czas w 72 zapytaniach (8,3%). W bezpośrednim porównaniu dodatków nowa linia wygrywa w 303 zapytaniach, wzmocnienie w 57, a w 504 różnica mieści się w granicy 1 s.

## Zakres

Porównanie obejmuje 6, 8 i 14 października 2026, godziny rozpoczęcia podróży od 07:00 do 18:55 co 5 min oraz trzy relacje w obu kierunkach. Relacja główna łączy Klub Studio z wejściem nr 1 Areny. Relacje kontrolne zaczynają się przy słupkach Przybyszewskiego 351-01 i Plac Inwalidów 7426. Dla każdej częstotliwości jest 2592 identycznych zapytań na wariant, w tym 864 w relacji głównej. Wszystkie zapytania zwróciły połączenie. Rozkłady autobusowe A i M oraz tramwajowe T odpowiadają badanym dniom. [Źródła rozkładów](ARENA_PODROZE_ZRODLA_ROZKLADOW.md) · [Audyt dojść](ARENA_PODROZE_DOJSCIA_I_PUNKTY.md)

Router wybiera najwcześniejsze planowe dotarcie. Dopuszcza najwyżej dwie przesiadki, dojście początkowe i końcowe do 1000 m, dojście przesiadkowe do 600 m i łącznie do 2000 m marszu. Przyjęto prędkość 1,3 m/s, bufor początkowy 30 s i bufor przesiadki 60 s oraz jawne ograniczenia z rozkładu. Z Klubem Studio powiązano oba słupki Miasteczka Studenckiego po około 120 s, zgodnie z lokalną obserwacją użytkownika. Poprawa oznacza różnicę ponad 1 s dla tej samej daty, kierunku i godziny.

## Częstotliwość i budżet

- **10 min.** Nowa linia poprawia czas w 354 z 864 zapytań Studio - Arena, wzmocnienie w 201. Bezpośrednio nowa linia wygrywa w 246 zapytaniach, wzmocnienie w 162, a 456 mieści się w tolerancji remisu. Budżety dzienne wynoszą 118,25 i 117,43 godziny zajęcia pojazdów.
- **15 min.** Nowa linia poprawia czas w 339 z 864 zapytań, wzmocnienie w 72. Budżety dzienne wynoszą 82,39 i 82,86 godziny zajęcia pojazdów.
- **20 min.** Nowa linia poprawia czas w 162 z 864 zapytań, wzmocnienie w 81. Bezpośrednio nowa linia wygrywa w 153 zapytaniach, wzmocnienie w 72, a 639 mieści się w tolerancji remisu. Budżety dzienne wynoszą 69,95 i 71,06 godziny zajęcia pojazdów.

Przy każdej częstotliwości budżety nowej linii i wzmocnienia różnią się o mniej niż 2%. Mediana różnicy sparowanej względem obecnej siatki wynosi zero w całej relacji głównej. W zapytaniach z poprawą przy 15 min mediana zysku to 2 min 32 s dla nowej linii i 5 min 50 s dla wzmocnienia. Te mediany dotyczą różnych podzbiorów zapytań. Poszczególne częstotliwości różnią się także budżetem i fazą odjazdów.

Przy 15 min nowa linia poprawia czas w 465 z 864 zapytań dla Przybyszewskiego i 75 dla Placu Inwalidów. Wzmocnienie poprawia odpowiednio 111 i 57 zapytań. Szczegóły dla kontroli zachowano osobno w zestawieniach. Siatka godzin jest równomierna i służy porównaniu ofert. Nie odtwarza rozkładu popytu. Czasy są planowe, bez opóźnień autobusów i tramwajów oraz ograniczeń zapełnienia. Audyt topologii dotyczy tras i ograniczeń tego eksperymentu. Szczegóły dostępności w terenie, takie jak przejazd wózkiem przez podniesiony krawężnik, wymagają osobnego modelu.

## Przykład podróży

6 października o 17:00 z Klubu Studio router w obecnej siatce wybiera autobus 511, przesiadkę na tramwaj 49 przy Rondzie Mogilskim oraz dojście z Wieczystej do wejścia nr 1 Areny. Całość trwa 42 min 27 s, w tym około 15 min 21 s marszu, 5 min 6 s oczekiwania i 22 min jazdy. We wzmocnieniu wybrana trasa i czas są takie same.

Przy ofercie nowej linii co 15 min router wybiera 511 i przesiadkę na nową linię przy Rondzie Mogilskim. Pasażer wysiada na przystanku TAURON Arena Kraków przy ul. Lema. Całość trwa 41 min 24 s, w tym około 4 min 54 s marszu, 4 min oczekiwania i 32 min 30 s jazdy. Skrócenie o około 62 s wynika z krótszego marszu i oczekiwania mimo dłuższego czasu w pojazdach.

## Odtworzenie i kontrola

Pełne zamrożenia oraz raporty są w lokalnym katalogu `data/processed/scenarios/s83-walk-tiles-20261106-v1/platforms-v10`. Każdy katalog `run-*` zawiera raport, CSV, dziewięć partycji, figury i manifest ich źródeł. Wszystkie 23 328 wyniki pełnych przebiegów porównano z obliczeniami na grafie użytym w audycie. Czasy i pełne sekwencje etapów zgadzają się. Trzy wznowienia zachowały SHA i czas modyfikacji wszystkich partycji. W teście optymistycznych przyłączeń nie było skrócenia powyżej 1 s w żadnej z 21 unikalnych partii.

- Co 10 min. Katalog `run-600`. Fingerprint wejść `de526192b45ed2e1aa92650fe661d4d7668a9b3ade7386aa2b0eaf2baafb3e03`. SHA256 raportu `17776d4a911eb989b92ef403f22c980704df21ff24532da4af581acf6c613f90`.
- Co 15 min. Katalog `run-900`. Fingerprint wejść `aa5e1723d92e6d9a9312d4336caf0f32c7b254157f42c09f6c9d772d1d509f69`. SHA256 raportu `9a027a6bc1f7ddf1cf1b96c64a4a31a00b97d65cfc5ef89dd72863e5d8c45c86`.
- Co 20 min. Katalog `run-1200`. Fingerprint wejść `eefda7cf7d785f9ab0a9414553a0a39653049dda46622d208c63cedd36fbe90f`. SHA256 raportu `c1e42ca0cdfc3f5dac1d1cd15c72ceb7fc57336ec2abde7e3970a3cd579331e0`.
