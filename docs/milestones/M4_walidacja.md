# M4 — Walidacja + korytarz + start city-wide

**Najpóźniej:** 5.12.2026  
**Tor:** M + N (+ viz pydeck)  
**Wymaga:** M3 (parametry, `u` korytarza, zamrożony leave-line-out, API per-route), M1, M2

Projekt pipeline'u i protokołu oceny: [specyfikacja M4](../superpowers/specs/2026-10-20-m4-validation-design.md) (specyfikacja i [plan implementacji](../superpowers/plans/2026-10-20-m4-validation.md) zatwierdzone; wykonanie samodzielne w tym czacie). Wyniki i ograniczenia: [WYNIKI_M4.md](../results/WYNIKI_M4.md).

## Cel

Udowodnić wartość modelu poza dopasowaniem S; domknąć **korytarz**; **domknąć MVP z `TEMAT.md`** (sekcja 4) jako zobowiązanie wobec prowadzącego; równolegle odpalić **pierwsze batche kalibracji per linia** poza korytarzem (tor N). Nie czekamy z city-wide do M6.

## Wejście

- Parametry / job calib z M3, `global.yaml`, `groups.yaml`
- Zamrożone wyniki leave-line-out (`data/processed/calib/leave_line_out/`)
- Ranking linii z M1
- Lista z `TEMAT.md` (pilot, korytarz, OOS)

## Wyjście

- Tabela walidacyjna (metryki × model × dzień/linia)
- Ablacje + baseline’y
- Symulacja korytarza end-to-end
- Coverage report: korytarz 100% + pierwszy batch city (np. top 30–50 linii lub ≥X% zdarzeń sieci)
- Artefakty pydeck / heatmapy
- Draft raportu (rozdziały: dane, model, weryfikacja, kalibracja)

## Kolejność

### A. Walidacja czasowa (dni OOS) — pilot / korytarz

- [x] Model z parametrami M3 na dniach walidacyjnych
- [x] Wariant A: jawnie warunkowy, szacowany `e_d`; wariant B: `e_d` z rozkładu kalibracyjnego
- [x] RMSE, KS, korelacje kolejnych kursów; bootstrap całych dni → opisowe CI
- [x] Weekendy jako reżim dodatkowy: 10–11.10.2026, osobno od valid
- [ ] Dni specjalne (z `special_days.yaml`) raportowane osobno, nie w średniej OOS
- [ ] Walidacja out-of-time: dni `complete`, które przyszły po zamrożeniu podziału w M3 (rola `valid` z automatu), raportowane osobno od dni walidacyjnych wybranych przed kalibracją; tabela odświeżana po każdym wgraniu bez ponownej kalibracji
- [x] Każda tabela walidacyjna ma migawkę danych (lista dni + hash `manifest.json`)

### B. Walidacja przestrzenna (linie OOS) — leave-line-out

Linie walidacyjne walidujemy wynikami z M3 F (warstwa global + grupa, bez danych tej linii). To jest walidacja z TEMAT.

- [x] 194, 494, 139 (częściowo wspólne z korytarzem)
- [x] 138, 123 (zewnętrzne wg TEMAT)
- [x] 704 porównawczo (krótkie zapasy na pętli)
- [x] Sprawdzić, że wyniki pochodzą z zamrożonego configu (hash z M3 F), a nie z rejestru po batchach N
- [x] Osobno jako `post_route_fit`: te same metryki po kalibracji per linia w torze N; ocena czasowa nie jest ponowną walidacją przestrzenną

### C. Nietrywialne vs konstrukcja

| Nie jako walidacja | Testować |
|--------------------|----------|
| dryf przy a>0 | krzywa pochłaniania OOS |
| liniowy wzrost var przy η | slope σ_e, wzór dobowy OOS |
| średnia korelacja między liniami na korytarzu (jest w S warstwy `u`) | wzór dobowy korelacji między liniami; korelacje na wspólnych odcinkach poza korytarzem; ogony; γ=0 vs γ>0 |
| metryki linii po ich kalibracji per linia | metryki leave-line-out (B) |

### C2. Sprzężenie pośrednie przez bloki (decyzja 9 C)

- [x] Graf linii: wspólny odcinek i przejście bloku; 16 par połączonych tylko blokami
- [x] Korelacje po dniu i oknie, kontrole o częstościach ±20%; jawne braki wsparcia
- [x] Pełne city z M3 i porównaniem sim vs obs oraz opisowymi CI
- [x] Ablacja rozcięcia bloków wykonana; brak przekonującego zaniku korelacji na dostępnym wsparciu (szczegóły w WYNIKI_M4)

### D. Ablacje + baseline’y

- [x] Bez łańcuchów, `u`, `e_d`, bloków międzyliniowych i interakcji; γ=0 jako kontrola tożsamości, dodatnie historyczne kandydaty osobno
- [x] Baseline: rozkład, AR wzdłuż trasy, empiryczny (linia, odcinek, godzina)
- [x] Tabele vs model na OOS, bez strojenia na valid

### E. Korytarz w symulacji

`u` korytarza jest skalibrowane w M3 B2; tutaj korytarz jedzie end-to-end i jest walidowany.

- [x] 169, 174, 173, 144, 124 oraz aktywna 608 (city i post_route_fit)
- [x] Wspólne `u`, profile korelacji na wspólnych odcinkach i kontrole OOS
- [x] Łańcuchy międzyliniowe: statystyki sim vs obs, z ograniczeniami wsparcia
- [x] Przesiadki: pomijamy zgodnie z zakresem

### F. Start city-wide (tor N — obowiązkowy w M4, nie „jak będzie czas”)

- [x] Batch 2: wszystkie linie korytarza skalibrowane per route, także 608
- [x] Batch 3 i ranking: 27 zweryfikowanych modeli, 50,36% poprawnych przyjazdów calib
- [x] Coverage CSV: `m4-scaleout-v2/coverage.csv`; global/groups/LOO bez zmian
- [x] Pełna doba city po batchach: 27 modeli lokalnych, 133 grupowe; 218 758 zdarzeń na wariant

Szczegóły batchy: [N_siec_krakow.md](N_siec_krakow.md).

### G. Viz

- [x] pydeck różnic przyrostów po dniu/oknie, profile, krzywe pętli i Marey real vs sim; korelacje bez wniosku przyczynowego

### H. Draft raportu

- [x] Szkielet AGH z [M7](M7_raport.md) A: osiem rozdziałów w `docs/raport/`, PDF skompilowany i sprawdzony
- [x] Draft rozdziałów: dane, model, weryfikacja, kalibracja, walidacja i ograniczenia
- [x] Liczby i figury M4 eksportowane programowo z data/processed do ignorowanego generated/, z manifestem SHA; szerszy zestaw M1–M3 pozostaje redakcją M7

## Definition of Done

- **MVP z TEMAT sekcja 4 kompletne:** pilot + korytarz w symulacji, kalibracja na dniach roboczych, walidacja na dniach OOS i liniach spoza kalibracji (leave-line-out), ablacje, baseline'y, viz podstawowa. Scenariusze domyka M5.
- Walidacja + ablacje + baseline’y udokumentowane.
- Korytarz jeździ end-to-end ze wspólnym `u`.
- Tor N ma **więcej niż pilot**: korytarz skalibrowany per linia + kolejny batch city wystartowany / domknięty wg celu % powyżej.
- Draft raportu z rozdziałami z H.
- Brak decyzji „zostajemy przy samym korytarzu”.

## Pułapki

- Walidacja na dniach z M3 = oszustwo.
- Walidacja linii OOS po ich kalibracji per linia = to samo oszustwo w przestrzeni.
- Nie blokować batchy N na „idealnej” tabeli walidacyjnej — idą równolegle po stabilnym jobie calib (z wyjątkiem linii walidacyjnych przed M3 F).

## Ponowna ocena po korekcie startów - 12.11.2026

- [x] Ocenić zamrożone prognozy przestrzenne sześciu linii na 55 185 poprawnych przyjazdach valid.
- [x] Porównać wynik z lokalnym dopasowaniem przy tych samych trzech ziarnach i obserwacjach; opublikować pełne metryki i sparowane przedziały po dniach.

[Nowe wyniki i ograniczenia](../results/PRZENOSZENIE_DES_NA_INNE_LINIE.md). Lokalne dopasowanie poprawiło RMSE czterech linii, a pogorszyło dwóch; nie dobierano parametrów według tej próby.
