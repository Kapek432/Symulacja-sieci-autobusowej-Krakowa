# Audyt chronologii GPS i wpływu na kalibrację

Sprawdziliśmy wszystkie 40 przyjętych dób CALIB, SELECT i TEST, razem z osobnymi dobami nietypowymi. Celem było ustalenie, czy odwrócona kolejność końca i początku kolejnych kursów wynika z obliczeń czasu, niepewności pomiaru czy oznaczeń dostawcy GPS. Nie zmienialiśmy zamrożonych danych ani parametrów modelu.

## Skala problemu

Punktowy odstęp to planowana przerwa + opóźnienie odjazdu następcy - opóźnienie przyjazdu poprzednika. Dla każdej pary potwierdziliśmy dokładną zgodność tego wyniku z różnicą źródłowych czasów epizodów GPS. Nie wystąpił błąd arytmetyki ani przesunięcie strefy czasowej w tej różnicy.

Przyjazd jest przybliżony pierwszym raportem postoju, a odjazd ostatnim. Moment przyjazdu może leżeć między poprzednim raportem i pierwszym raportem postoju, a odjazdu między ostatnim raportem postoju i kolejnym raportem. Dlatego niewielkie ujemne odstępy mogą mieścić się w tych przedziałach. Przedziały są rozłączne, jeśli nawet najpóźniejszy możliwy odjazd poprzedza najwcześniejszy przyjazd; to silniejsza sprzeczność niż sama ujemna różnica punktowa.

| Kohorta | Doby | Pary tego samego pojazdu | Odwrócenia punktowe | Rozłączne przedziały | Przedziały nakładają się | Odwrócenia [%] |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| calib | 19 | 91356 | 631 | 600 | 31 | 0.69% |
| selection | 9 | 47486 | 311 | 310 | 1 | 0.65% |
| special_calib | 1 | 3197 | 33 | 33 | 0 | 1.03% |
| special_selection | 3 | 12713 | 52 | 52 | 0 | 0.41% |
| special_test | 3 | 13341 | 69 | 69 | 0 | 0.52% |
| test | 5 | 20515 | 90 | 87 | 3 | 0.44% |

`calib` oznacza 19 zwykłych dni treningowych, `selection` dziewięć zwykłych dni wyboru, `test` pięć zwykłych dni oceny. Doby `special_*` są osobne. Nie łączymy ich automatycznie z treningiem ani głównym testem.

## Co pokazują raporty źródłowe

Wybraliśmy po trzy największe odwrócenia z każdej z sześciu kohort, łącznie 18 przypadków. Dobór według luki służy diagnozie skrajności; nie jest losową próbą i nie określa częstości mechanizmów w całym zbiorze. W każdym z nich oba znaczniki epizodów występują dosłownie w surowych VehiclePositions dla odpowiedniego pojazdu, kursu, przystanku i statusu postoju.

W 14 z 18 prób numer przystanku następnego kursu cofa się w kolejnych raportach. W 7 przypadkach raport bezpośrednio po wyznaczonym odjeździe znajduje się najwyżej 5 m od jego pozycji. W 2 próbach dla tego samego czasu pojazdu występują różne stany kursu lub przystanku; samo usuwanie duplikatów nie rozstrzyga, który opis jest prawidłowy. Krótki odstęp do następnego raportu potwierdza gęstość raportowania, ale sam nie potwierdza fizycznego odjazdu autobusu. Etykiety kursów/statusów mogą zmieniać się podczas pobytu na terminalu; obecna rekonstrukcja granicy epizodu nie rozpoznaje wszystkich takich sytuacji.

![Źródłowe numery przystanków i pozycja pojazdu w największym odwróceniu TEST](../figures/final-v1/gps-source-chronology.png)

Przykład dotyczy linii 304, 2026-11-13. Różnica punktowa wynosi -1064 s. Dostawca oznacza początek kolejnego kursu, później wraca do końca poprzedniego. Na wykresie są surowe stany raportów, nie prognozy DES. Samo sortowanie zdarzeń lub podmiana strefy czasowej nie naprawi tej sprzeczności. Nie ustaliliśmy jednej przyczyny dostawcy dla wszystkich odwróceń.

## Czy problem dotyczył kalibracji

Tak. W faktycznie zapisanym wsparciu CALIB jest 91122 par. 625 ma odwrócone czasy punktowe, a 596 rozłączne przedziały niepewności. To odpowiednio 0.69% i 0.65% zapisanych par. Tabela linii wskazuje przecięcia z tym wsparciem; nie każda para trafia do każdego fitu, ponieważ lokalne konteksty ograniczają oba kursy do wybranych linii.

Nie możemy na tej podstawie twierdzić, że parametry byłyby identyczne po usunięciu tych przypadków. Mały odsetek nie jest dowodem braku wpływu na optimum. Wyniki końcowe nadal odnoszą się do jawnie zamrożonej rekonstrukcji GPS. Dodatkowa ocena porówna te same zamrożone modele na pełnej próbie, bez podejrzanych przyjazdów końcowych oraz bez obu kursów podejrzanej pary. Jest to kontrola wrażliwości oceny, nie ponowna kalibracja ani nowy niezależny TEST.

Przebudowa rekonstrukcji wymagałaby określenia i sprawdzenia reguł fizycznego przyjazdu/odjazdu na CALIB, nowej wersji zdarzeń i ponownego fitu oraz osobnego oznaczenia ponownej oceny. Nie usuwamy wybranych przypadków po cichu z istniejących wyników. W sprawozdaniu GPS opisujemy jako rekonstrukcję zdarzeń z raportów, z audytem jakości, a nie bezbłędną prawdę odniesienia.

## Odtwarzalność

Wejścia, 40 partycji i zapisane wsparcie CALIB mają manifesty SHA. Identyfikatory kursów i surowe raporty pozostają lokalnie; w repo są agregaty i anonimowe przypadki opisane datą oraz linią. Polecenia: `uv run python tools/calibration/audit_final_chronology.py` oraz `uv run python tools/reports/publish_final_chronology_audit.py`.

[Kohorty](../benchmarks/final-v1/chronology-cohorts.csv), [doby i linie](../benchmarks/final-v1/chronology-daily.csv), [przecięcie wsparcia CALIB](../benchmarks/final-v1/chronology-fit-support.csv), [18 przykładów źródłowych](../benchmarks/final-v1/chronology-source-examples.csv), [manifest publikacji](../benchmarks/final-v1/chronology-sources.json).
