# NMT i ortofotomapa

`fetch-geoportal` pobiera obrazy oraz wysokości terenu z usług WCS GUGiK. Grupa `geodata` instaluje Rasterio i certyfikaty. Przykład pobiera wycinek 200 × 200 m przy Rynku Głównym.

~~~bash
uv run --group geodata fetch-geoportal --bbox 566967 244147 567167 244347 --dry-run
uv run --group geodata fetch-geoportal --bbox 566967 244147 567167 244347 --out data/geoportal/rasters/rynek
~~~

Podaj granice jako `xmin ymin xmax ymax` w metrach, w układzie EPSG:2180. Domyślnie skrypt pobiera obie warstwy. Opcja `--layers nmt` wybiera sam model wysokości. Wyniki to pliki GeoTIFF w EPSG:2180 i metadane JSON. Rozdzielczość żądana przez skrypt wynosi domyślnie 1 m dla NMT i 0,5 m na piksel dla ortofotomapy. Wysokości NMT są w układzie PL-EVRF2007-NH.

Każdy JSON zawiera źródło zapytania, parametry rastra, czas pobrania, pokrycie i SHA-256. Data pobrania identyfikuje zapis z usługi, a wiek zdjęć i pomiarów zależy od źródła. Skrypt odrzuca odpowiedź bez danych i sprawdza granice, układ współrzędnych oraz zawartość rastra.

Po przerwaniu uruchom to samo polecenie. Poprawne pliki z tymi samymi parametrami i sumami kontrolnymi zostaną wykorzystane ponownie. Dla innego wycinka wybierz nowy katalog, a do ponownego pobrania konkretnego wycinka użyj `--overwrite`. Przy udostępnianiu wynikowych map zachowaj wskazanie GUGiK jako źródła i metadane wykorzystanych danych.

- [Usługi WCS GUGiK](https://www.geoportal.gov.pl/pl/usluga/uslugi-pobierania-wcs/)
- [Numeryczny model terenu](https://www.geoportal.gov.pl/pl/dane/numeryczny-model-terenu-nmt/)
- [Ortofotomapa](https://www.geoportal.gov.pl/pl/dane/ortofotomapa-orto/)
- [Import map i terenu do Unity](../unity/mapy.md)
