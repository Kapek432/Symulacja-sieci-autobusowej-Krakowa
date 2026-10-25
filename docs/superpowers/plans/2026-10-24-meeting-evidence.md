# Materiały najbliższego spotkania — plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [x]`) syntax for tracking.

**Goal:** Sprawdzić demo po merge i pokazać jeden odtwarzalny wynik istniejącej pary scenariuszy, z konspektem 3–5 minut.

**Architecture:** Diagnostyka Unity działa w Play bez zapisu scen; wykres offline porównuje przyjazdy po jednoznacznym kluczu zdarzenia, z kontrolą pary i SHA. Źródła pozostają lokalne. Dokument opisuje interpretację jednej realizacji bez wnioskowania o kalibracji lub skuteczności statystycznej.

**Tech Stack:** istniejące pandas/matplotlib, Unity MCP; bez nowych zależności.

**Spec:** Zakres zaakceptowany w rozmowie: smoke na main → jeden wykres Bazowy/+120 s → konspekt i materiał awaryjny. Szczegół wykonawczy: pokazać blok 179-14, końcowe przystanki eksponowanego kursu i początek następnego; alternatywa agregatu całej floty rozmywa lokalne zakłócenie. Nie zmieniać symulacji ani surowych danych.

## Global Constraints

- Zachować lokalne ShelterGlass.mat i Replay UI SDF.asset, wszystkie sceny oraz cache Unity. Praca na osobnej gałęzi z aktualnego main 0b7a1e98, w checkoutcie podłączonym do Unity.
- Dane, nagrania i cache poza Gitem; małe wykresy i raport pochodzenia w docs. Markdown bez łamania akapitów. Wpis dziennika i częściowy postęp #36/#39 bez zamykania pełnych issues.

## Review Focus

- Połączenie zdarzeń one-to-one, pełne pokrycie kluczy, zgodność daty/seeda/modelu/pair_id i hashy z zatwierdzonym eksportem.
- Oddzielić dodatkowe opóźnienie od bezwzględnego; brak różnicy w następnym kursie nie oznacza zerowego opóźnienia.
- Wykres opisuje wybrane zdarzenia, nie ciągłą trajektorię ani przedział ufności.

## Kroki

- [x] Sprawdzić merged main, City i Comparison179 w Play; zapisać status i przywrócić scenę miasta.
- [x] Przygotować generator PNG/PDF i mały JSON z SHA, walidacją i efektami. Sprawdzić dopasowanie i odrzucanie błędnej pary; obejrzeć wykres.
- [x] Dodać konspekt 3–5 minut, FAQ i odnośniki do materiałów awaryjnych; aktualizować dziennik i częściowy postęp milestones.
- [x] Ruff, ponowne wygenerowanie i końcowy przegląd; bez PR do czasu decyzji użytkownika.

## Dziennik decyzji

- Ruling: wykorzystać istniejące zamrożone przebiegi i nie uruchamiać nowej kalibracji — celem jest objaśnienie pokazu, nie zmiana wyników.

- Ruling przeglądu: zakres dalszych kursów liczymy osobno dla każdego bloku; na wykresie przerwano linie przy zmianie kursu. Dwa znalezione problemy interpretacji poprawiono i sprawdzono ponownie. Ruff i kontrola dopasowania zaliczone, wykres i dwie klatki filmu obejrzane.
