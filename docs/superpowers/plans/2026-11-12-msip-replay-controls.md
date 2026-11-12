# Pełne sterowanie replayem w scenie MSIP

> **For agentic workers:** Wykonanie bezpośrednie przez `superpowers:executing-plans`, z testem integracji przed zmianą kodu i końcowym przeglądem.

**Goal:** Zachować obsługę głównej sceny miasta w pokazie MSIP: wybór autobusu, panel danych i zaznaczenie linii, powiększenie ×1/×2/×4, prędkości ×1/×10/×60, pauza/restart/oś czasu, kadry i wyszukiwanie przystanków.

**Architecture:** Scena MSIP uruchamia istniejący `ReplayApp` z przygotowanym podłożem NMT. Standardowy kod tworzy cały HUD, floty i prezentację. Lokalny adapter odpowiada wyłącznie za przygotowanie podłoża, maskowanie niedoczytanego obszaru i dotychczasowe skróty. Wspólne UI nie ma drugiej implementacji.

**Tech Stack:** Istniejące komponenty C#/Unity 6000.6, TMP, Input System i lokalny eksport Python.

**Spec:** Użytkownik wskazał pełny zestaw z głównej sceny miasta, szczególnie wybór autobusu, powiększenie i szybkość. Zachowujemy dane oraz zakres korytarza 179; MSIP jest nowym otoczeniem dla dotychczasowej obsługi.

## Ograniczenia i decyzje

- Bez zmian istniejących scen miasta i wcześniejszych materiałów/fontów. Bieżąca ignorowana scena MSIP może zostać uaktualniona; bez osobnego worktree, bo jest podłączona do tego edytora.
- Dane, pozycje, czas i geometria źródłowa pozostają niezmienione. Eksport uzupełnia standardowe metadane i filtruje sieć do 179 na potrzeby pokazu.
- OSM oraz bryły LoD1 pozostają niedostępne w tej scenie: otoczenie zastępuje MSIP. Przycisk wspólnego UI pokazuje niedostępność. GPS/scenariusze działają w istniejącym mechanizmie, ale nie dodajemy nowych nieistniejących danych do pokazu DES.
- Nie traktować wcześniejszych pomiarów jako benchmarku rozszerzonego interfejsu ani całego miasta.

## Zadania

- [x] Test integracji przygotowanego podłoża z prawdziwym `ReplayApp`, panelem wyboru, skalą, szybkością i osią czasu; obserwacja RED, potem minimalny punkt podłączenia podłoża.
- [x] Adapter sceny MSIP do standardowej aplikacji, poprawne metadane i sieć korytarza, aktualizacja setupu oraz lokalnej sceny.
- [x] Pełny EditMode, Play Mode: wybór/raycast, skale, tempo/pauza/przewijanie, trasa i wyszukiwanie, brak podwójnego zegara/UI, konsola i zrzut. Końcowy przegląd, instrukcja, dziennik i milestone.

## Wynik

Test integracji RED z powodu braku podłączenia NMT, następnie GREEN; pełny EditMode 244/244. Kontrole Play z `verify_msip_corridor_controls.csx` przeszły. Przegląd wykrył konflikt śledzenia z nowym kadrem; odtworzono RED, poprawiono anulowanie po zmianie kamery/zaznaczenia i sprawdzono GREEN dla kadru oraz wyszukiwarki. Ponowny przegląd bez dalszych istotnych ustaleń. Python 3/3, Ruff i kontrola diff poprawne. Dane i scena pozostają lokalne; bez commitów.
