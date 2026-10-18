# M3 — osobna walidacja pilota

**Goal:** Ocenić zamrożony pilot179-v2 na valid bez dalszego doboru parametrów.
**Spec:** ../specs/2026-10-18-m3-calibration-design.md
**Execution:** Native, kontynuacja użytkownika na feat/m3-implementatntion.

## Kontrakt i decyzje

- Wybrany model sprawdzamy z SQLite/best.yaml/result.json pod blokadą badania. Migawka wejściowa musi mieć SHA zgodne z kontraktem fitu. Parametry, seedy, aktywne klucze, skale i wagi utrwalamy przed oceną valid.
- Zdarzenia i chains valid wyłącznie z kopii migawki A; sieci GTFS valid materializujemy osobno z jawnymi SHA źródłowych feedów i kodu. Nie zmieniamy list calib/valid ani istniejących artefaktów.
- Kontekst obs/sim pozostaje wspólny. Wsparcie valid dobieramy wyłącznie według jakości obserwacji/rozkładu, nigdy wyników modelu. Boundary zachowuje warunkowy charakter pilota.
- Nowy katalog walidacji to niezmienna, samowystarczalna migawka (model/baseline, objective, sieci/wsparcie valid, raport). Powtórzenie wymaga jawnego trybu verify bez odczytu aktualnych źródeł.
- Skale/wagi/klucze zawsze z calib. Wartość referencyjna pochodzi z obs valid. Brak dowolnej aktywnej wartości obs lub sim → brak pełnego score, jawny raport braków; nie sumujemy po wygodnym podzbiorze. Nigdy nie optymalizujemy na valid.
- Jeden raport nie dowodzi generalizacji ani zbieżności. Ocena może wypaść gorzej od baseline; nie dobieramy potem pilota na jej wynikach. Korytarz wymaga odrębnego fitu na calib.

## Kroki

1. RED → GREEN: scoring valid z zamrożonymi skalami i obs valid, braki i ochrona artefaktów fitu, walidacja SHA/modelu. Testy syntetyczne bez dostępnego surowego pipeline.
2. Materiał sieci valid + API kontekstu partition, CLI validate-calibration z immutable wynikiem i verify.
3. Realna walidacja 179, kontrola pokrycia korytarza na calib; testy/lint, końcowy review, wpis dziennika i checklisty. Bez zmiany parametrów w reakcji na valid.

## Ledger

- RED → GREEN: scoring z referencją valid i zamrożonymi skalami/wagami, jawne braki; oddzielny snapshot, odtwarzanie bez feedu, ochrona modelu i partition.
- Końcowy review wykrył inner join ignorujący usunięte kursy/przystanki. Testy brakującego kursu, zmienionego stop_id i route_id odtworzyły problem; kontrola pełnego pokrycia poprawnych kluczy przed wsparciem daje GREEN.
- Ruling: kontrola runtime obejmuje moduły silnika i definicji S oraz zapisane wersje bibliotek; nowy moduł walidacji i wybór partycji są osobno utrwalone. Dzięki temu dodanie API walidacji nie wymaga ponownego fitu, ale zmiana równań lub S blokuje ocenę starych parametrów inną implementacją.
- Sprawdzono readiness B2: 14 skończonych par u po pięć dni, jedna nieaktywna (124–174). Dalszy fit wymaga lokalnych parametrów per linia; nie zastępujemy ich jednym zestawem wspólnym bez uzgodnienia.

- Zakończenie: 197 testów passed, ruff i diff-check czysto. Rzeczywisty wynik v2: trzy valid, 19/19 cech, baseline 5.96891 → fitted 4.91665; SHA zweryfikowane. Wybrany model niezmieniony. Brak odroczonych usterek z końcowego review; B2 pozostaje następnym etapem, bez commit/push.
