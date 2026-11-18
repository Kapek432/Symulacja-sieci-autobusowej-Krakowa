# Końcowy audyt liczników GPS i DES

Sprawdziliśmy scenę miejską dla 9 listopada 2026 r. i seeda 60101, wybranych wcześniej jako pierwszy zwykły dzień roboczy TEST i pierwsza replikacja. Audyt nie ocenia średniej prognozy z 30 powtórzeń. Teren i mosty mają ten sam zamrożony stan pokrycia w całym pomiarze.

Pomiar obejmuje 1581 chwil minutowych na pełnej wspólnej osi oraz dodatkowe sekundy wokół ustalonej godziny 12:00, łącznie 1758 chwil. Niezależna rekonstrukcja JSONL zgadza się z VehicleTrack.Sample w Unity, także dla flag postoju. W 5 chwilach potwierdzono rzeczywisty BusFleet.VisibleCount. Paczka GPS zawiera 591 identyfikatorów, a DES 573 obiegi; nie są wspólnymi identyfikatorami pojazdów.

![Liczniki i skład postojów](../figures/final-v1/replay-counts.png)

## Przykład o 12:00

Tabela rozdziela dostępność próbki, odrzucenie pozycji przez teren/most oraz flagę przerwy między kursami. Wszystkie wiersze opisują tę samą sekundę; liczniki nie zależą od kadru.

| Składnik | GPS | DES |
| --- | ---: | ---: |
| Dostępna próbka przed filtrem terenu | 375 | 529 |
| Odrzucone przez teren/most | 50 | 45 |
| Licznik w scenie | 325 | 484 |
| Bez flagi przerwy między kursami | 246 | 253 |
| Z flagą przerwy między kursami | 79 | 231 |
| Luka próbek ponad 120 s | 173 | 0 |
| Próbka jawnie ukryta | 0 | 10 |
| Poza zakresem trajektorii | 43 | 34 |

Różnica licznika wynosi 159. W kategorii z flagą przerwy różnica wynosi 152, a bez flagi 7. DES rysuje ciągłą przerwę między kursami na tym samym słupku, a GPS nadaje flagę heurystycznie z raportów, pozycji i planu. Kategoria bez flagi obejmuje również postoje na przystankach w trakcie kursu. Nie nazywamy jej liczbą autobusów rzeczywiście jadących.

W poprzednich 120 s było 380 ID z raportem veh_ts, z czego 380 dopasowano do planu i tej doby. Raport z ostatnich 120 s oraz próbka trajektorii w konkretnej sekundzie są różnymi warunkami: interpolacja może wymagać także kolejnej próbki. Różnica tych liczników nie jest automatycznie liczbą utraconych autobusów.

W 960 minutach od 06:00 do przed 22:00 średnia różnica DES minus GPS wynosi 66.3 dla całego licznika, 77.0 z flagą przerwy i -10.7 bez niej. Są to różnice sposobu reprezentacji ruchu i dostępności pozycji, nie oszacowanie udziału błędu dopasowania.

## Czasy na tych samych kursach i przystankach

Odcinek parujemy od odjazdu do przyjazdu na następny planowy przystanek, wymagając dobrych czasów i zgodnego ID pojazdu GPS na obu końcach. Postoje porównujemy tylko wewnątrz kursu, z dobrym przyjazdem i odjazdem oraz nieujemną długością. Klucze z wieloma epizodami GPS są wykluczone. Różnica to DES minus GPS w tej samej parze; osobno podajemy mediany obu prób.

| Miara | Sparowane / dostępne | Kursy | Mediana GPS [s] | Mediana DES [s] | Mediana różnicy [s] | MAE [s] |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Jazda odcinkiem | 122325 / 209523 | 8722 | 78.0 | 100.2 | 15.9 | 49.3 |
| Postój w trakcie kursu | 135121 / 199243 | 8843 | 11.0 | 0.0 | -11.0 | 17.9 |

Wyłączono 570 kluczy z wieloma epizodami; 0 dobrych wewnętrznych postojów miało ujemny czas. W tej próbce DES daje dłuższą jazdę i krótsze postoje. Modelowe postoje wewnątrz kursu pochodzą z rozkładu, a GPS odtwarza przedział raportów postoju. Wynik jednej doby i replikacji nie potwierdza całego rozkładu czasów i nie wyjaśnia przyczynowo różnicy liczników.

## Odtworzenie i ograniczenia

W Play otwórz BusReplayComparisonCity i poczekaj na gotowość miasta. Uruchom `tools/unity/sample_final_counts.cs` przez polecenie eval_file Unity CLI; skrypt zapisuje nowy CSV i przywraca czas oraz pozycje floty. Następnie `uv run python tools/unity/audit_final_replay.py` i `uv run python tools/reports/publish_final_replay_audit.py`. Gotowy audyt jest niezmienny; ponowienie go weryfikuje. Publikacja wymaga wyłącznie jego zapisanej migawki, bez Unity i źródłowych raportów GPS.

Audyt odtwarza reguły reprezentacji. Nie ustala rzeczywistej liczby pojazdów w ruchu, odwołanych kursów ani przyczyn brakujących raportów. Przerwy na pętli i wewnętrzne postoje to osobne wielkości. Filtr terenu korzysta ze stanu pokrycia zapisanej mapy, bez zmian kadru/LOD w pomiarze. [Tabela chwil](../benchmarks/final-v1/replay-counts.csv), [podsumowanie i pochodzenie](../benchmarks/final-v1/replay-counts-complete.json).
