# MSIP corridor streaming implementation plan

> **For agentic workers:** Implementacja bezpośrednio w bieżącej sesji przez `superpowers:executing-plans`. Użytkownik zaakceptował rozszerzenie etapami: korytarz 179, kontrola kosztu i ruchu kamery, następnie miasto.

**Goal:** Osobna lokalna scena korytarza 179 z natywnymi LOD MSIP, asynchronicznym wczytywaniem, ograniczeniem pamięci i istniejącym replayem autobusów.

**Architecture:** Eksporter wybiera z pięciu części MSIP grupy otaczające geometrię 179. Grupa zawiera źródłowy model dalszy i komplet jego bliższych potomków. Unity ładuje lokalne AssetBundle asynchronicznie, trzyma dalszy model do gotowości całego zastępującego zestawu i zwalnia niepotrzebne paczki. NMT oraz istniejący replay dostarczają podłoże i ruch autobusów. Początkowy zakres to korytarz; nie oznacza jednoczesnego pobrania całego Krakowa.

**Tech Stack:** Python/NumPy/Shapely, format I3S MSIP 2023, Unity 6000.6, lokalne AssetBundle LZ4 i istniejący BusFleet.

**Spec:** Uzgodnienie w tej rozmowie: rzeczywisty wygląd z góry, wariant pośredni MSIP blisko kamery, uproszczenie w oddali, doczytywanie i zwalnianie danych oraz autobusy z istniejącego replayu.

## Global Constraints

- Dane, paczki i wygenerowane sceny pozostają lokalne i ignorowane; bez publikacji MSIP.
- Nie zmieniać `TEMAT.md`, istniejących scen ani wcześniejszych zmian materiałów/fontów.
- Zachować oryginalne czasy i pozycje replayu; brak powielania pojazdów.
- Pamięć tekstur i siatek podlega jawnemu limitowi; nie wolno usuwać widocznego dalszego modelu przed gotowością bliższego.
- Testować brak pliku/uszkodzenie, zmianę kadru podczas wczytywania i zwolnienie zasobów.
- Markdown: jeden akapit w jednej fizycznej linii. Python: Ruff i polskie docstringi Google w `src/`.

## Review Focus

- Uszkodzona paczka: czytelna diagnoza i pozostawiony dostępny poziom dalszy.
- Szybki ruch kamery: spóźnione wyniki nie mogą ponownie włączyć niepotrzebnego kafelka.
- Limit pamięci: preferowane zwalnianie niewidocznych danych i odmowa nadmiernego uszczegółowienia.
- Granice części MSIP: wspólny układ poziomy i poprawne pokrycie trasy.
- Zakończenie sceny: wszystkie paczki i utworzone materiały/siatki zwolnione.

## Zadania

- [x] 1. Przetestować wybór frontu przodków I3S, przygotować indeks korytarza i oszacować liczbę paczek przed pobieraniem geometrii.
- [x] 2. Przygotować lokalne paczki dwóch poziomów, manifest z hashami, granicami i wielkością zasobów; odtworzyć eksport z cache.
- [x] 3. Dodać izolowany loader i politykę LOD/cache z testami: gotowość całej grupy, presja pamięci, spóźnione wyniki, brak paczki i zwolnienie zasobów.
- [x] 4. Zbudować osobną scenę z replayem i kamerą z góry. Sprawdzić start, przejazd kamery po korytarzu, pamięć, czas klatki i konsolę. Zapisać warunki oraz ograniczenia pomiarów, dziennik i milestone.

Zmiana na całe miasto korzysta z tego samego kierunku, ale wymaga osobnego odbioru liczby poziomów i budżetu przy szerokim kadrze. Ten etap ma dostarczyć działający korytarz i dowody pozwalające ocenić rozszerzenie.

## Wynik

Ukończono lokalny korytarz: 51 grup, 746 paczek, dwa poziomy LOD i 15 trajektorii DES. Testy Unity 243/243 i Python 3/3. Brak/uszkodzenie paczki pozostawia poziom dalszy; przejazd kamery mieści się w limitach. Wszystkie pomiary wykonano bez fokusu, dlatego odbiór FPS pozostaje otwarty. [Instrukcja i ograniczenia](../../unity/UNITY_MSIP_CORRIDOR.md), [raport](../../benchmarks/msip_corridor_2026-11-12.json).

Pracę wykonano w bieżącym projekcie podłączonego edytora, w osobnej ignorowanej scenie i nowych plikach, zachowując wcześniejsze zmiany użytkownika. Przegląd poprawił dopuszczanie całych grup do budżetu, własność kończącego się odczytu i pochodzenie cache buildera; ponowny przegląd bez dalszych usterek wymagających poprawy.
