# Warianty modeli Unity - rozpoczęcie #43

Status: przygotowanie zakresu, implementacja jeszcze nierozpoczęta. Powiązane zgłoszenie: [#43](https://github.com/Kapek432/Symulacja-sieci-autobusowej-Krakowa/issues/43). Ten etap obejmuje dodatkowy autobus; dokładniejsza rekonstrukcja przystanków pozostaje otwarta w #43.

## Pierwszy etap

Proponowany wariant to standardowy autobus bez przegubu o długości około 12 m, uzupełniający istniejący model przegubowy około 18 m. Geometria ma powstać w istniejącym generatorze `CityModelBuilder`, z wykorzystaniem wspólnych materiałów i konwencji projektu. Jest to model umowny, a nie rekonstrukcja konkretnej marki lub pojazdu. Nie wymaga brakujących wyników kalibracji ani usług generowania modeli.

Dobór wariantu powinien być jawny i opcjonalny, z dotychczasowym autobusem jako domyślnym. Bez wiarygodnego powiązania pojazdu z typem taboru nie należy wyprowadzać typu z identyfikatora ani deklarować zgodności z rzeczywistą obsadą kursu. Pierwsza kontrola może używać tego samego wariantu dla całej warstwy replayu; mapowanie poszczególnych pojazdów wymaga osobno opisanej konfiguracji i źródeł.

## Kryteria realizacji

- [ ] Dodać osobny prefab standardowego autobusu, z dwiema osiami, szybami, drzwiami i wyświetlaczem numeru linii; unikać skalowania całego autobusu przegubowego jako zamiennika nowej geometrii.
- [ ] Zachować jednostki w metrach, pivot na gruncie, przód w lokalnym +Z oraz drzwi po stronie +X.
- [ ] Podłączyć jawny wybór prefabu do istniejącego replayu i pozostawić domyślny model zgodny z dotychczasowymi scenami.
- [ ] Zachować LOD, collider wyboru, zaznaczenie, numer linii, oznaczenie opóźnienia i rozróżnienie źródeł obs/sim.
- [ ] Sprawdzić w Unity oba modele z bliska i z daleka, wybór autobusu, przewijanie i odtwarzanie na próbce zapisanej w repozytorium.
- [ ] Uruchomić odpowiednie testy EditMode i sprawdzić Console po kompilacji; zapisać zrzuty oraz rzeczywiste wyniki kontroli.
- [ ] Zaktualizować dokumentację modeli, checklistę toru U i dziennik po zakończeniu implementacji.

## Dostępne materiały i ograniczenia

Istniejący generator, prefaby i konwencje są opisane w [UNITY_MODELS.md](UNITY_MODELS.md). Próbka `network.json`, `obs_peak30.jsonl` i `obs_peak30.meta.json` w `unity/Assets/StreamingAssets/data/` wystarcza do podstawowej kontroli replayu, bez odtwarzania pełnych eksportów miasta. Pełna kontrola obu źródeł wymaga odpowiednich lokalnych eksportów obs/sim; jeśli ich brak, trzeba oddzielić test integracji od kontroli na rzeczywistych eksportach.

Dokładniejsze przystanki wymagają wyboru konkretnych miejsc i referencji. Nie oznaczamy ich jako wiernie odtworzonych na podstawie samego GTFS. Ten draft nie kończy #43 i nie zmienia istniejących modeli ani scen.
