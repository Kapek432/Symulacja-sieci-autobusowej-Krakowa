# Dokumentacja projektu

## Najważniejsze dokumenty

- [Temat projektu](../TEMAT.md) - zakres przedstawiony prowadzącemu.
- [Plan realizacji](PLAN_REALIZACJI.md) i [kamienie milowe](milestones/README.md) - zadania, kolejność i status prac.
- [Plan oddania](PLAN_ODDANIA.md) - priorytety po spotkaniu 27.11.2026, raport, eksperymenty, prezentacja i paczka.
- [Dziennik](DZIENNIK.md) - historia zmian, decyzji i sprawdzeń.
- [Aktualny materiał na spotkanie 27.11.2026](meetings/spotkanie-3/README.md), [szczegółowe wyniki z wykresami](meetings/spotkanie-2/README.md) i [konspekt pokazu](meetings/spotkanie-2/KONSPEKT.md).
- [Końcowa seria wyników](results/FINAL_WYNIKI.md) - dane do 19.11.2026, ocena TEST i scenariusze.
- [Materiał dla prowadzącego na 30.10.2026](meetings/2026-10-30/README.md) i [wewnętrzny konspekt](meetings/2026-10-30/KONSPEKT.md).

## Instrukcje i wyniki

- [Model i eksperymenty](model/README.md) - kalibracja, walidacja, scenariusze i wariant chronologiczny.
- [Matematyka projektu od podstaw](model/MATEMATYKA_PROJEKTU.md) - obszerny przewodnik po danych, równaniach, kalibracji, walidacji, scenariuszach i geometrii wizualizacji, z przykładami oraz odnośnikami do kodu.
- [Wyniki badań](results/README.md) - końcowa seria oraz historyczne podsumowania M3-M6.
- [Dane przestrzenne](data/README.md) - zamrożenie obserwacji, odtwarzanie wyników, audyt pokrycia oraz pozyskiwanie NMT i ortofotomapy.
- [Unity](unity/README.md) - eksport, sceny, modele, budynki, odtwarzanie i wydajność.
- [Raport](raport/README.md) - robocze źródła LaTeX i generowanie wyników.
- [Wzorzec AGH SSD](templates/README.md) - oryginalne materiały do sprawozdania.

## Materiały pomocnicze

- `meetings/` - dokumenty na poszczególne spotkania; materiał dla odbiorcy i konspekt prezentującego są osobnymi plikami.
- `benchmarks/` - małe raporty pomiarowe, pochodzenie i wyniki kontroli. Dane źródłowe i duże artefakty pozostają poza Gitem.
- `images/` - zrzuty i ilustracje dokumentacji.
- `figures/` - wykresy do omówienia wyników.
- `superpowers/specs/` - specyfikacje; stan projektu sprawdzamy w kamieniach milowych i wynikach.

## Organizacja i odwołania

W głównym katalogu dokumentacji pozostają indeks, plan i dziennik. Nowe instrukcje dodajemy do odpowiedniej kategorii, a linki zapisujemy względem pliku, w którym występują. Ścieżki poleceń w przykładach odnoszą się do głównego katalogu repozytorium, o ile opis nie wskazuje inaczej.

Dokumenty przeniesione z głównego `docs/` zachowały nazwy, z wyjątkiem materiałów spotkania: `SPOTKANIE_2026-10-30.md` to teraz `meetings/2026-10-30/README.md`, a `MEETING_DEMO.md` to `meetings/2026-10-30/KONSPEKT.md`. Dawny katalog wzorca AGH znajduje się w `templates/agh-ssd/`.

Historyczne raporty JSON oraz tekstowe opisy dawnych ścieżek w dzienniku zachowują stan z chwili pomiaru lub wpisu. Aktualne lokalizacje dokumentów wskazują powyższe indeksy; nie należy interpretować starych ścieżek i hashy jako identyfikacji obecnej wersji pliku.
