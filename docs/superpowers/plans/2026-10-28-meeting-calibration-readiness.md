# Domknięcie modelu i pokazu przed aktualizacją materiałów

**Cel:** Najpierw zweryfikować interpretację nowego dopasowania oraz przygotować i sprawdzić pokaz GPS/DES 179, a dopiero potem zaktualizować oba dokumenty spotkania. Polecenie użytkownika z 28.10 rozszerza przygotowanie poza sam zakres #66 o demonstrację i materiały.

- [x] Rozłożyć poprawę celu na rodziny i cechy na calib; sprawdzić oba zamrożone modele na niezależnych seedach calib, bez zmiany wyboru i bez refitu po valid.
- [x] Zapisać wnioski: błąd pipeline'u albo kompromis funkcji celu; uzasadnić konfigurację do pokazu. Nie zmieniać definicji sukcesu ani usuwać brakujących cech walidacji po obejrzeniu wyniku.
- [x] Przygotować nowy, oddzielny eksport GPS i DES dla 26.10, stałego okna 07:30-08:00 i seedu 0; sprawdzić wspólny dzień/GTFS/origin, chronologię, geometrię i pochodzenie. Zachować stare sceny i dane.
- [x] Przygotować osobną scenę porównania nowego fitu z jawnym statusem kandydata, bez scenariusza zakłócenia w głównym pokazie. Sprawdzić w działającym Unity obie warstwy, zegar, skalowanie autobusów, mapę i konsolę.
- [x] Po zakończeniu kontroli uzupełnić README dla prowadzącego i KONSPEKT dla prezentera rzeczywistymi liczbami, wykresem i wskazaniem dokładnej sceny/modelu. Zachować osobno instrukcje i czasy prezentera oraz odnośniki do kodu.
- [x] Dopisać dziennik i checklistę, sprawdzić odnośniki, Ruff i właściwe regresje. Commit/PR dopiero po zleceniu.

## Kryterium gotowości

Gotowość oznacza poprawną technicznie, sprawdzoną i uczciwie opisaną demonstrację zakończonego eksperymentu. Nie oznacza wymuszania statystycznej przewagi nowego modelu. Niepełny score valid, mieszany wynik mediany/ogona i ograniczenia jednej nowej doby pozostają jawne. Nowy fit zachowuje status kandydata; oryginalny eksperyment, rejestr M3 oraz sceny bazowe pozostają dostępne.
