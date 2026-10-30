# M5 — Scenariusze „co by było, gdyby”

**Najpóźniej:** 12.12.2026  
**Tor:** M  
**Wymaga:** M4 (korytarz + postęp city); parametry per linia z rejestru N w miarę dostępności

## Cel

Odpowiedzi na pytania badawcze z `TEMAT.md` przez kontrolowane eksperymenty: 3 scenariusze oparte na danych + 2 warunkowe, z replikacjami i CI. **S2/S3 także w wariancie sieciowym** (`scope=city` lub duży subset), nie tylko korytarz.

## Stan realizacji (30.10.2026)

Ukończono #27 (runner i CRN), #28 (metryki i sparowane CI Monte Carlo) oraz #29 (S1: zapas ×0,5/×1/×1,5, sześć linii, trzy dni, N=30). Wyniki i ograniczenia: [WYNIKI_M5.md](../results/WYNIKI_M5.md); użycie i aktualizacja: [SCENARIUSZE.md](../model/SCENARIUSZE.md). Ukończono także #30: S2 na korytarzu i 27 liniach, po 30 replikacji na trzy dni, z mapami, zasięgiem i czasem wygasania. Ukończono #31: S3 dla 179 na korytarzu i 27 liniach, osobne plany, przebudowa obiegów, kontrola jej wpływu i N=30 na trzy dni. Ukończono S4/S5 (#32): 179, oba kierunki, dwa osobne modele, cztery dni, N=30/dzień, 480 par i 2160 realizacji, z CI, kosztem i kontrolami chronologii. Analizy złożoności pozostają otwarte. S1 zmienia efektywny zapas w modelu i nie tworzy wykonalnego nowego rozkładu.

## Wejście

- Model korytarza + dostępny rejestr city (nawet niepełny — wtedy subset)
- Configi bazowe z M3/M4/N

## Wyjście

- `configs/scenarios/*.yaml`
- Tabele efektów (metryka × scenariusz × CI)
- Jedno zdanie „do opowiedzenia” na prezentację
- Krótki rozdział wrażliwości dla scenariuszy warunkowych

## Scenariusze

### Oparte na danych (główne)

| ID | Scenariusz | Dźwignia w modelu | Wskaźniki |
|----|------------|-------------------|-----------|
| S1 | Zapas na pętli | skaluj `L` (np. ×0.5, ×1.0, ×1.5) lub +/− stała | pochłonięte opóźnienie, rozrzut wzdłuż trasy, przenoszenie |
| S2 | Zakłócenie na korytarzu **i** hotspot city | skok / podwyższone `u` na odcinkach wspólnych przez T minut | macierz kontagionu, czas powrotu do normy |
| S3 | Częstotliwość (korytarz + wybrana linia/sieć) | usuń/dodaj kursy w łańcuchach (spójnie z block_id) | rozrzut, czas oczekiwania W |

### Warunkowe (efekt = założenie)

| ID | Scenariusz | Założenie | Wskaźniki |
|----|------------|-----------|-----------|
| S4 | Przytrzymywanie | holding według odstępu, limit 0/30/60/120 s | W z przyjazdów, rozrzut i koszt czasu pojazdu |
| S5 | Priorytet / pas | skala podpisanego eta razy 1/0,75/0,5 na dwóch odcinkach 179 | W, rozrzut, czas jazdy i częstość minimum |

Dla S4/S5: siatka 2–3 wartości założenia + wykres wrażliwości.

## Kolejność

### A. Infrastruktura eksperymentów

- [x] YAML scenariusza: nazwa, seed bazowy, N replikacji, override parametrów, linie, dzień typowy
- [x] Runner: N runów, wspólne losowe strumienie do porównań (CRN jeśli możliwe)
- [x] Agregacja → parquet wyników + tabela summary
- [x] N = 30 minimum; cel 50–100 jeśli wydajność pozwala

### B. Metryki

- [x] Opóźnienie: mediana, p90
- [x] Rozrzut / σ_e (slope jeśli liczony)
- [x] Pochłonięte opóźnienie na pętli
- [x] Kontagion (korelacje / macierz między liniami na korytarzu)
- [x] Oczekiwany czas oczekiwania: W = E[h]/2 * (1 + CV_h²)
- [x] CI (bootstrap lub percentyle z replikacji)

### C. Uruchomienia

- [x] S1 na korytarzu: `m5-s1-v1`, N=30 na każdy z trzech dni; [wyniki i ograniczenia](../results/WYNIKI_M5.md)
- [x] S2 na korytarzu: `m5-s2-corridor-v1`, N=30 na każdy z trzech dni
- [x] S3 na korytarzu: `m5-s3-corridor-v1`, cztery warianty, N=30 na trzy dni
- [x] S2 na dużym subsecie 27 linii z indywidualnymi parametrami M4: `m5-s2-network27-v1`, N=30 na trzy dni; ograniczenia `u.spatial=independent` i ucięcia obiegów opisano w wynikach
- [x] S3 na podzbiorze 27 linii: `m5-s3-network27-v1`, N=30 na trzy dni; interwencja na 179, zasoby i kontrola przebudowy opisane w wynikach
- [x] S4/S5 z wrażliwością na 179, oba kierunki, osobne konteksty reference/candidate, cztery dni i N=30; [wyniki i ograniczenia](../results/WYNIKI_M5.md#s4s5---holding-i-selektywny-priorytet-na-179-32)
- [x] Baseline = model bazowy bez interwencji (te same seed’y)

### E. Analizy złożoności (decyzja 9 B, A)

Nie są to dodatkowe interwencje, tylko pomiar zachowania zbiorowego modelu; liczone obok S1–S5 z tymi samymi replikacjami i CI.

- [ ] **Próg przejścia (rozszerzenie S1 i S2):** skan mnożnika zapasu na pętlach (np. 0,25–2,0, gęsto) i siły `u` na `scope=city` szybką ścieżką; miara zasięgu: odsetek kursów sieci z przyrostem opóźnienia powyżej progu po zaburzeniu jednego źródła vs baseline (CRN). Szukamy wartości, przy której zasięg rośnie skokowo, i podajemy, gdzie leżą dzisiejsze zapasy ZTP względem niej
- [ ] **Kaskady:** zaburzenia pojedynczych odcinków / kursów (losowane z sieci), rozkład wielkości kaskady (liczba kursów i linii dotkniętych), sprawdzenie ogona (log-log, porównanie z wykładniczym); zależność od zapasu z poprzedniego punktu
- [ ] **Zbijanie się (filar A):** SimPy na korytarzu i jednej gęstej linii, γ w przedziale zgodnym z danymi z M3 E i powyżej, oba `gamma_scope`; miary: rozkład odstępów (CV_h), odsetek par autobusów jadących w odstępie < 1/4 rozkładowego, czas do pierwszej pary; wynik „od jakiego γ zbijanie pojawia się samo” niezależnie od tego, czy dane pokazują γ > 0
- [ ] Wykresy do raportu: zasięg vs zapas, rozkład kaskad, CV_h vs γ

### D. Narracja

- [ ] Uzupełnić szablon: „Pętla resetuje X% opóźnienia; najlepsza interwencja obniża rozrzut o Y% kosztem Z”
- [x] Oddzielić scenariusze oparte na danych S1-S3 od jawnie warunkowych założeń S4-S5; wszystkie CI pozostają warunkowe na modelu

## Definition of Done

- Pięć scenariuszy policzonych z CI (korytarz).
- S2 (preferowane też S3) ma wariant na szerszej / pełnej sieci.
- Tabele + jedno zdanie prezentacyjne.
- Scenariusze warunkowe opisane jako warunkowe.
- Analizy złożoności z sekcji E policzone: próg przejścia, rozkład kaskad, zbijanie vs γ.

## Pułapki

- Zmiana częstotliwości bez przebudowy łańcuchów = niespójne block_id (także w łańcuchach międzyliniowych).
- Scenariusze w korytarzu z linią spoza scope w łańcuchu: warunek brzegowy z rozkładu empirycznego, nie z obserwacji konkretnego dnia (inaczej scenariusz „wie”, co się stało).
- Jedna replikacja = nie wyniki.
- Nie sprzedawać S4/S5 jako „empirycznie zmierzone efekty priorytetu”.
