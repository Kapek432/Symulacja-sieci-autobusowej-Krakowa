# M6 — Cały Kraków + Unity

**Najpóźniej:** 20.12.2026  
**Tory:** N + U + M  
**Wymaga:** M4–M5, tor N blisko 100% coverage, tor U fazy 1–3 ([U_unity_mcp.md](U_unity_mcp.md), [N_siec_krakow.md](N_siec_krakow.md))

## Cel

**Produkt końcowy modelu:** symulacja **całej autobusowej sieci Krakowa** z **kalibracją per linia** + pokaz Unity (replay, rzeczywistość ‖ symulacja) + spięte wizualizacje. Bez redukcji do parametrów wyłącznie zbiorczych i bez ucinania Unity.

## Checklist produktowa

### A. Sieć city-wide (tor N — obowiązkowe)

- [ ] `scope=city`: pełna doba, wszystkie aktywne linie
- [ ] Rejestr parametrów per `route_id` (coverage 100% wg [N](N_siec_krakow.md))
- [ ] Raport coverage + metryki per linia (obs vs sim)
- [ ] Walidacja sieciowa: agregaty + próbka per-route OOS (dzień hold-out); w raporcie oddzielnie: leave-line-out (walidacja przestrzenna) i fit per linia (dopasowanie)
- [ ] Wspólne `u` na współdzielonych odcinkach w skali miasta (sanity korelacji)

### B. Unity MCP — pokaz

- [ ] Replay dnia (przyspieszenie, kolor = opóźnienie)
- [ ] Rzeczywistość ‖ symulacja (fragment lub downsamplowana sieć)
- [ ] README: jak odpalić demo
- [ ] Budynki w bbox (korytarz lub centrum) — po działającym replayu
- [ ] Opcjonalnie: przełączanie `run_id` scenariusza

Szczegóły: [U_unity_mcp.md](U_unity_mcp.md).

### C. Wizualizacje podstawowe

- [ ] Mapa sieci (city lub gęsty subset) — kolor opóźnienia
- [ ] Marey obs vs sim (pilot + 1–2 inne linie)
- [ ] Heatmapa kontagionu (korytarz; opcjonalnie hotspoty city)
- [ ] Krzywa pochłaniania na pętli
- [ ] pydeck jako lekki 3D obok Unity

### D. Materiał pod M7

- [ ] `data/processed/figures/` / `docs/figures/` — finalne assety
- [ ] 5–8 figurek must-have + 1 ścieżka demo Unity
- [ ] Jedno zdanie wyniku sieciowego (opóźnienie / kontagion / efekt pętli)

## Definition of Done

- Cała aktywna sieć autobusowa jeździ w DES z parametrami per linia.
- Unity demo odtwarzalne z README.
- Wizualizacje jako pliki na dysku.
- Brak ukrytego „zostawiliśmy pół miasta na parametry globalne bez rekordu per line”.

## Pułapki

- Perf: downsampluj eksport do Unity, nie model.
- Linie `low_n`: jawny pooling w coverage, nadal w sim.
- Po 20.12 tylko poprawki pod M7 — nie nowe epiki sieci.

## Przygotowanie spotkania — 24.10.2026

- [x] Materiał na spotkanie 24.10: jeden wykres PNG/PDF Bazowy vs +120 s dla 179 z kontrolą SHA i pełnym dopasowaniem przyjazdów; częściowy zakres #36, [konspekt i ograniczenia](../meetings/2026-10-30/KONSPEKT.md). Nie zastępuje finalnych 5–8 figur ani walidacji sieciowej.

## Materiał wynikowy po pierwszym spotkaniu - przygotowanie 02.11.2026

- [x] Częściowy zakres #36: [materiał #33-#35](../materialy/PUNKTY_DO_SPOTKANIA.md), wykres rezerwy, rozkłady kaskad, CV_h/gamma i częstość wyjścia poza domenę, statyczny i animowany Marey 179. Wybrane małe assety w docs/figures/m5, pełne dane poza Gitem. Nie oznacza ukończenia finalnego zestawu M6, walidacji city-wide ani rozszerzenia Unity z #41.

## Rozwinięcia nowej linii S6

Przyjęto [osobny zakres S6](../experiments/S6_ROZWINIECIA.md): audyt ulic i terminali #82, porównanie kontrolowanych podróży bez modelu popytu #83 oraz pokaz Unity #84. Są to kolejne zadania projektu; zachowujemy rozdział od ukończonego eksperymentu S6-v1 i od pełnego city-wide. Odbiór pokazu opiera się na tej samej uzgodnionej geometrii i jawnej identyfikacji hipotetycznego wariantu.
