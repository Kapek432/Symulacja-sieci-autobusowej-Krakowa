# M3 C — lokalne otoczenie najlepszego modelu

**Goal:** Sprawdzić kompletność S i lokalną wrażliwość w otoczeniu wcześniej wybranego modelu B2.
**Spec:** ../specs/2026-10-18-m3-calibration-design.md; kontynuacja zatwierdzonej w rozmowie propozycji sprawdzenia blisko najlepszego modelu.
**Execution:** Native na feat/m3-implementatntion, bez commit/push.

## Zamrożony projekt przed wynikami

- Wybór środka: corridor-independent-519-v2, najlepszy treningowy score. Bez ponownego fitu lub selekcji na valid/dodatkowych seedach.
- Dla każdego z 51 parametrów współrzędna z globalnych granic B2 (log dla log-parametrów); przedział [center−0.1, center+0.1] przycięty do [0,1]. To promień 10% pierwotnego zakresu, a nie ±10% wartości parametru.
- 8 trajektorii SALib × 52 = 416 punktów, 4 poziomy, seedy projektu/bootstrapu 731/732, 1000 resampli, 95%, 3 procesy. Calib 05/07/09/12/13.10.2026; DES 101/202/303; identyczny frozen objective i wsparcie.
- Przed punktami odtworzyć score środka i sprawdzić zgodność z wybranym trialem. Metadane zawierają globalne i efektywne lokalne bounds, center/radius/scope; nowy immutable eksperyment, bez zmieniania starego globalnego raportu.
- Żadnych zmian równań/S/warstw/wag i żadnego dobierania promienia po wyniku. Braki → incomplete_features bez wycinania trajektorii. Kompletny wynik → jawnie lokalne μ/μ*/sigma/half-width, bez twierdzenia, że problem globalny występuje wyłącznie na skrajach.
- Wynik nie dowodzi globalnej lub lokalnej identyfikowalności i nie zastępuje screeningu pełnej przestrzeni. Nie zamrażamy parametrów ani automatycznie nie wybieramy podzbioru do Sobola.

## Zadania i weryfikacja

- [x] Test RED → GREEN: bounds liniowe/log, przycięcie na granicy, brak mutacji globalnych bounds, odrzucenie środka poza bounds/NaN i niepoprawnego radius.
- [x] Dodanie --scope local/global i helpera; metadane/report/wykres jawnie rozróżniają scope. Test integracyjny: center z SQLite, lokalne bounds utrwalone, zgodność anchor score, działające resume.
- [x] Pełne 416 ocen, SHA i wykres, testy/ruff, świeży review, dokumentacja/dziennik/checklista.

## Ledger

- Ruling: pojedynczy promień 0.1 w znormalizowanej przestrzeni zamiast adaptacyjnego zawężania — wynik odpowiada pytaniu użytkownika i nie selekcjonuje wygodnego zakresu po obejrzeniu braków; koszt: nadal może ujawnić niekompletne S.
- Pre-flight: identyczna kolejność nazw między globalnymi bounds, środkiem z best_params i efektywnymi lokalnymi bounds; SALib nadal operuje na [0,1], indeksy lokalne nie są wprost porównywalne z globalnymi.

- Zadania 1–2: RED → GREEN, 8 testów modułu passed. Lokalny resume po przerwaniu i odrzucenie zmiany promienia, kontrola błędnego anchor, liniowe/log/przycięte bounds. Świeży review bez istotnych błędów, niezależnie 8 passed.
- Anchor realnego fitu odtworzony dokładnie: 4.455642974615088. Pełny lokalny projekt uruchomiony po zamrożeniu kodu; żadnych zmian S/solver/objective.

- Zadanie 3: morris-local10-v1, 416/416 poprawnych, 8/8 trajektorii, 122 cechy/127 wyjść i 6477 indeksów. Frozen objective identyczne SHA, anchor=4.455642974615088. Globalny raport nadal zgodny z historycznym SHA diagnozy.
- Maksymalne odchylenie od środka w pierwotnej współrzędnej 0.10000000000000009 (roundoff); 4 parametry z przyciętym przedziałem. PNG/PDF obejrzane, --verify poprawne.
- Największy ważony wpływ na cechy: u.sigma_s (1.126141), eta.scale_s linii 173/174/124/169/144. Największy μ* d: drift.poza 179 (0.275328, half-width 0.028701) i eta.scale_s 173 (0.254403, half-width 0.097782). Żaden ważony efekt cech nie jest zerowy przy 1e−12.
- Ruling: brak NaN dotyczy wyłącznie badanego projektu, nie całego otoczenia/globalnych ekstremów; szerokie przedziały i warunkowanie na 3 seedach nie pozwalają traktować kolejności jako pewnej. Bez refitu/zamrożenia/selekcji parametrów.
- Końcowa weryfikacja: 221 passed, ruff czysty; świeży review bez actionable findings. Dokumentacja/dziennik/checklista uzupełnione, bez commit/push.
