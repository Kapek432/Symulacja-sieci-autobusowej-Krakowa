# Porządkowanie dokumentacji

**Cel:** Pogrupować istniejące dokumenty i zachować działające odwołania bez zmiany modelu, danych ani wyników.

**Zakres:** W katalogu docs pozostają README.md, PLAN_REALIZACJI.md i DZIENNIK.md. Instrukcje trafiają do model/, data/ i unity/, wyniki do results/, materiały spotkania do meetings/2026-10-30/, wzorzec AGH do templates/agh-ssd/. Istniejące milestones/, raport/, benchmarks/, images/, figures/ i superpowers/ zachowują swoje role.

## Kroki

- [x] Zapisać mapę przenosin, stan początkowy linków i kopię zmienianych plików poza repozytorium.
- [x] Przenieść dokumenty i wzorzec bez zmiany treści załączników, poprawić względne linki oraz ścieżki w README, kodzie i konfiguracjach.
- [x] Dodać indeks dokumentacji oraz indeksy kategorii. Dziennik i raporty pomiarowe zachować jako historię; w starych wpisach dziennika aktualizować wyłącznie cele odnośników.
- [x] Sprawdzić istnienie celów linków, brak utraconych plików, zachowanie danych/assetów użytkownika oraz lint kodu dotkniętego zmianą referencji.
- [x] Dopisać wynik do dziennika i checklisty M7, bez commita i PR do osobnego polecenia.

## Ograniczenia

- Nie edytować TEMAT.md, danych, benchmarkowych JSON ani materiału i fontu Unity. Nie usuwać cache.
- W Markdown akapity pozostają na jednej fizycznej linii. Nowy tekst używa zwykłego znaku -.
- Obecna gałąź feature/meeting-scenario-evidence zawiera materiały z rozmowy; zachowujemy je i uwzględniamy w przenosinach. Praca jest porządkowaniem istniejących treści, bez nowych funkcji.

Wynik: 21 dokumentów i 30 plików wzorca przeniesione, 326 lokalnych celów Markdown sprawdzonych; 17/17 testów eksportu i Ruff bez uwag. Kopia stanu początkowego oraz mapa wszystkich plików pozostają w `/tmp/krakbus-docs-organization-2026-10-25/`. Dane, wyniki JSON, wzorzec, TEMAT.md i lokalne assety użytkownika zachowane.
