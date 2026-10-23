# Budynki w scenach DES i porównania 179 — plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [x]`) syntax for tracking.

**Goal:** Dodać budynki LoD1 na obecnej mapie `city_179` do obu scen pokazu i zaktualizować PR #61.

**Architecture:** Eksport współdzieli generowanie brył ze starszym wariantem terenu, ale korzysta z kafelków i wszystkich poziomów NMT paczki miasta. Podstawa pozostaje poniżej terenu również przy zmianie LOD; dach zachowuje wysokość LoD1. Osobna paczka budynków zapisuje SHA manifestu miasta i odniesienie wysokości. Unity rozróżnia paczki terrain/city i zachowuje niezależny przełącznik budynków.

**Tech Stack:** Python, NumPy, Shapely, istniejący ZIP CityGML, Unity/C#, TMP, pytest, EditMode i kontrola Play Mode.

- [x] Testy RED i adapter terenu miasta: SHA plików, granice między kafelkami, NoData/dziedzińce i wszystkie LOD; eksport do osobnego katalogu bez zmiany starego fragmentu.
- [x] Testy RED i obsługa paczki miasta w Unity: zgodność SHA/datum/wysokości, brak paczki nie zatrzymuje replayu, przycisk B/„Budynki” oraz zachowanie warstwy przy przełączaniu scenariuszy.
- [x] Wygenerować lokalny eksport dla 179, skonfigurować obie sceny przez edytor, sprawdzić widok z góry i z bliska, postęp klatek i niezależne przełączniki. Cache Unity i stare sceny pozostają dostępne.
- [x] Pełne testy Python/Unity, lint, niezależne review; dokumentacja, dziennik, milestone, commit/push i aktualizacja PR #61.

Weryfikacja: 560/560 Python, 158/158 EditMode, Ruff bez uwag, niezależny przegląd bez usterek, oba widoki sprawdzone w Play Mode.
