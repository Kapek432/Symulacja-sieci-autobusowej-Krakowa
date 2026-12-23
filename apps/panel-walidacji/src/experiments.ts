type Fact = { label: string; value: string; detail?: string };
type Bar = { label: string; value: number; baseline?: boolean };
export type Comparison = { title: string; unit?: string; scale?: number; bars: Bar[] };
type Option = {
  label: string;
  facts: Fact[];
  comparison?: Comparison;
  context?: string;
};

export type Experiment = {
  id: string;
  name: string;
  category: "Propozycje linii" | "Korekty rozkładu" | "Reakcja na zakłócenia";
  title: string;
  scope: string;
  origin: { text: string; links?: { title: string; url: string }[] };
  problem: string;
  approach: string;
  conclusion: string;
  method: string;
  control: string;
  options: Option[];
  initial?: number;
  image?: "gorka" | "arena" | "libertow";
};

const testDays = "10 zwykłych dób TEST · listopad 2026";
const fact = (label: string, value: string, detail?: string): Fact => ({ label, value, detail });

const disruptionLocations = [
  { name: "Muzeum Narodowe → Jubilat", values: [10.8, 13.9, 19.4] },
  { name: "Plac Inwalidów → AGH / UR", values: [4.0, 5.4, 8.8] },
  { name: "Rondo Grunwaldzkie → Konopnickiej", values: [7.0, 12.4, 21.1] },
  { name: "Góra Borkowska → Borek Fałęcki", values: [2.1, 3.1, 5.2] },
  { name: "Nowy Kleparz → Radio Kraków", values: [1.4, 3.0, 7.6] },
  { name: "Rondo Ofiar Katynia → Bronowice SKA", values: [3.5, 4.7, 6.5] },
];
const number = new Intl.NumberFormat("pl-PL", { maximumFractionDigits: 1 });

export const EXPERIMENTS: Experiment[] = [
  {
    id: "gorka-narodowa", name: "Górka Narodowa", category: "Propozycje linii",
    title: "Z Górki Narodowej do Parku Wodnego i Czyżyn",
    scope: "13–15 listopada 2026 · DES",
    origin: {
      text: "Zarząd Dzielnicy IV Prądnik Biały wystąpił o połączenie Górki Narodowej z Parkiem Wodnym i Czyżynami przez Dobrego Pasterza.",
      links: [{ title: "Uchwała nr 76/Z/2024 z 28 listopada 2024 r.", url: "https://www.bip.krakow.pl/zalaczniki/dokumenty/n/532330/karta" }],
    },
    problem: "Jak poprawić dojazd do Parku Wodnego i ile daje wydłużenie nowej linii do dworca Czyżyny?",
    approach: "Porównaliśmy bazę, korektę odjazdów 128 przy Rondzie Barei i dwie nowe trasy co 30 min. Krótsza kończy się na pętli Mistrzejowice, dłuższa na dworcu w Czyżynach.",
    conclusion: "Krótsza linia wystarcza, jeśli celem jest Park Wodny. Przy decyzji o trzecim autobusie liczy się popyt przy dworcu i za Parkiem Wodnym.",
    method: "Początek podróży co 5 min od 19:00 do 21:55, trzy ustawienia godzin odjazdu i dwa zestawy parametrów DES. W zakresach podano średnie różnice dla par godzin startu i losowań. Tramwaje i Mobilis uwzględniono według ich rozkładów. Korektę 128 sprawdzono również na Rondzie Barei w trzech dobach, od piątku do niedzieli.",
    image: "gorka", control: "Badana podróż", options: [
      { label: "Do Parku Wodnego", context: "Weekendowe wieczory · 14–15 listopada", facts: [
        fact("Oszczędność względem bazy", "3,5–5,5 min", "Krótsza linia, średnio w badanych wariantach"),
        fact("Krótsza linia", "2 autobusy", "Około 15,4 pojazdogodziny na dobę"),
        fact("Wydłużenie do Czyżyn", "3 autobusy", "Około 7,5 dodatkowej pojazdogodziny"),
      ] },
      { label: "Do dworca Czyżyny", context: "Weekendowe wieczory · 14–15 listopada", facts: [
        fact("Dodatkowy zysk", "1,2–5,7 min", "Dłuższa względem krótszej linii"),
        fact("Dodatkowa flota", "1 autobus", "3 pojazdy w dłuższym wariancie"),
      ] },
      { label: "Powrót z dworca", context: "Weekendowe wieczory · 14–15 listopada", facts: [
        fact("Dodatkowy zysk", "1,5–4,9 min", "Dłuższa względem krótszej linii"),
        fact("Najlepsza podróż bez przesiadki", "53–67%", "Przy dłuższej linii"),
      ] },
      { label: "Przesiadka na 128", context: "W stronę Górki Narodowej · 13–15 listopada", facts: [
        fact("Osiągalna przesiadka z planu", "96,8% → 99,2%", "600 i 615 z 620 prób"),
        fact("Od przyjazdu do osiągalnego odjazdu", "16,9 → 15,5 min", "Średni czas na Rondzie Barei"),
      ] },
    ],
  },
  {
    id: "arena", name: "AGH – Arena", category: "Propozycje linii",
    title: "Bezpośredni autobus z Miasteczka AGH do Areny", scope: testDays,
    origin: { text: "Pomysł własny zespołu. Zaproponowaliśmy bezpośrednie połączenie Miasteczka Studenckiego AGH z TAURON Areną." },
    problem: "Czy dla dojazdu do Areny lepiej uruchomić bezpośrednią linię przez Miasteczko AGH, czy wzmocnić połączenia na części trasy?",
    approach: "Zestawiliśmy bazę, nową linię z Przybyszewskiego i dodatkowe kursy 139 oraz 124 przy podobnym czasie zajęcia autobusów.",
    conclusion: "Nowa linia tworzy bezpośredni dojazd z Miasteczka AGH. Wzmocnienie 139 i 124 poprawia ofertę na części trasy, np. z Placu Inwalidów. Wybór taktu zależy od dostępnej floty i popytu.",
    method: "Oczekiwanie dotyczy bezpośrednich odjazdów w oknie 7:00–19:00, między pierwszym i ostatnim dostępnym kursem. Pokazane wartości korzystają z parametrów grupy częstych linii. Zajętość floty obejmuje obiegi i przerwy między kursami.",
    image: "arena", control: "Takt nowej linii", initial: 1, options: [
      { label: "Co 10 min", facts: [
        fact("Oczekiwanie z Miasteczka AGH", "5,2 min", "Na bezpośredni kurs do Areny"),
        fact("Flota w szczycie", "10 autobusów"), fact("Czas zajęcia floty", "118,2 pojazdogodziny", "Średnio na dobę"),
      ] },
      { label: "Co 15 min", facts: [
        fact("Oczekiwanie z Miasteczka AGH", "7,7 min", "Na bezpośredni kurs do Areny"),
        fact("Flota w szczycie", "7 autobusów"), fact("Czas zajęcia floty", "82,4 pojazdogodziny", "Średnio na dobę"),
      ] },
      { label: "Co 20 min", facts: [
        fact("Oczekiwanie z Miasteczka AGH", "10,0 min", "Na bezpośredni kurs do Areny"),
        fact("Flota w szczycie", "6 autobusów"), fact("Czas zajęcia floty", "70,0 pojazdogodzin", "Średnio na dobę"),
      ] },
    ],
  },
  {
    id: "libertow", name: "Libertów", category: "Propozycje linii",
    title: "Libertów, Borek Fałęcki i Czerwone Maki",
    scope: "13–15 listopada 2026 · DES",
    origin: {
      text: "Petycja dotyczy nowej linii przez Libertów. W odpowiedzi miasto zapowiedziało rozmowy o wzmocnieniu 235.",
      links: [
        { title: "Petycja nr 85/2026", url: "https://www.bip.krakow.pl/zalaczniki/dokumenty/n/715012/karta" },
        { title: "Odpowiedź na petycję", url: "https://www.bip.krakow.pl/zalaczniki/dokumenty/n/715528/karta" },
      ],
    },
    problem: "Gdzie dwa dodatkowe autobusy najbardziej skracają podróż mieszkańcom Libertowa?",
    approach: "Porównaliśmy nową linię przez Libertów z dodatkową ofertą 235, w tym z dopasowaniem odjazdów do przesiadek.",
    conclusion: "Nowa linia lepiej wypada w relacji do Czerwonych Maków, a częstsza 235 pomaga w dojeździe spod szkoły do Borku. Wybór zależy od celu podróży mieszkańców.",
    method: "Mediany obejmują dojścia, czekanie i ewentualną przesiadkę. Do Czerwonych Maków uwzględniono szerszą ofertę MPK, a do Borku trzy wskazane linie. Przedział dla nowej linii przedstawia dwa zestawy parametrów DES, 233 i 235.",
    image: "libertow", control: "Podróż spod szkoły w Libertowie", options: [
      { label: "Do Czerwonych Maków", facts: [
        fact("Oferta bazowa", "64,7 min", "Mediana podróży"),
        fact("235 ze zgraniem przesiadek", "53,9 min", "Mediana podróży"),
        fact("Nowa linia", "47,0–48,4 min", "Mediana podróży"),
      ] },
      { label: "Do Borku Fałęckiego", context: "Porównanie obejmuje trzy istniejące linie MPK", facts: [
        fact("Oferta bazowa", "52,3 min", "Mediana podróży"),
        fact("Dodatkowe kursy 235", "29,8 min", "Mediana podróży"),
        fact("Nowa linia", "33,0–34,4 min", "Mediana podróży"),
      ] },
    ],
  },
  {
    id: "plaszow", name: "Kraków Płaszów", category: "Propozycje linii",
    title: "Dowóz do dworca Kraków Płaszów",
    scope: "13-15 listopada 2026 · Porównanie rozkładów",
    origin: {
      text: "Podczas sesji Rady Miasta Krakowa omawiano możliwość uruchomienia nowej linii autobusowej do dworca.",
      links: [{ title: "Stenogram sesji z 21 stycznia 2026 r., s. 103", url: "https://bip.krakow.pl/plik.php?mode=shw&new=t&wer=0&zid=643816" }],
    },
    problem: "Czy autobus pod budynek dworca skróci podróż do centrum lub na lotnisko? Ile dodatkowej pracy wymagałaby taka obsługa?",
    approach: "Porównaliśmy obecną ofertę, podjazd wybranych kursów 143 i osobny dowóz z Kokotowa. Sprawdziliśmy podróże z czterech miejsc, uwzględniając również dojście lub dojazd do bliższych stacji kolejowych.",
    conclusion: "Osobny dowóz przyniósł korzyść czasową przy niewielkiej części godzin startu. To za mało, by uzasadnić stałą linię w badanym kształcie. Podjazd 143 warto rozważyć, jeśli priorytetem jest krótsze dojście do pociągu i korzystałoby z niego odpowiednio wielu pasażerów.",
    method: "Jedna próba to jedna minuta rozpoczęcia podróży między 15:00 a 18:59. Daje to 720 prób na punkt startu i cel w trzy dni. Podane wyniki korzystają z rozkładów, marszu 1,25 m/s i 3 min zapasu na przesiadkę w Płaszowie.",
    control: "Wariant obsługi dworca",
    options: [
      { label: "Podjazd 143", context: "Wykres pokazuje podróże na lotnisko. Dla każdego miejsca startu sprawdziliśmy 720 prób.", comparison: {
        title: "Próby z dojściem krótszym o co najmniej 100 m",
        scale: 720,
        bars: [
          { label: "Kabel", value: 16 },
          { label: "Prokocim Rynek", value: 247 },
          { label: "Bieżanów Szkoła", value: 285 },
          { label: "Złocieniowa", value: 327 },
        ],
      }, facts: [
        fact("Zmiana godziny dotarcia", "0 min", "We wszystkich porównaniach w głównym wariancie"),
        fact("Dalsza jazda linią 143", "+4 min", "Dla osób jadących dalej za Dworcową"),
        fact("Dodatkowa flota", "0 autobusów", "Podjazdy wykorzystują część przerw między kursami"),
      ] },
      { label: "Osobny dowóz", context: "Po zgraniu dowozu z SKA1 wynik jest taki sam dla Krakowa Głównego i lotniska. Dla każdego celu i miejsca startu sprawdziliśmy 720 prób.", comparison: {
        title: "Próby z dotarciem co najmniej minutę wcześniej",
        scale: 720,
        bars: [
          { label: "Kabel", value: 8 },
          { label: "Prokocim Rynek", value: 0 },
          { label: "Bieżanów Szkoła", value: 0 },
          { label: "Złocieniowa", value: 12 },
        ],
      }, facts: [
        fact("Średni zysk ze Złocieniowej", "30 s", "W całym badanym oknie, dla każdego celu"),
        fact("Zysk przy wcześniejszym pociągu", "30 min", "W 12 próbach ze Złocieniowej dla każdego celu"),
        fact("Dodatkowa flota", "1 autobus", "Zajęty przez prawie 4 godziny dziennie"),
      ] },
    ],
  },
  {
    id: "linia-301", name: "Linia 301", category: "Korekty rozkładu",
    title: "Krótsze przerwy między odjazdami 301", scope: testDays,
    origin: { text: "W naszym zestawieniu GPS z pięciu dni roboczych 301 miała najwyższe średnie spóźnienie. To skłoniło nas do sprawdzenia przerw między kursami." },
    problem: "Czy zmiana godzin kilku odjazdów ograniczy długie oczekiwanie przy tej samej flocie?",
    approach: "Przesunęliśmy wybrane kursy do 2 lub 5 min, z zachowaniem godzin rozpoczęcia i zakończenia pracy autobusów. Wcześniej badaliśmy też wydłużenie przerw i jego koszt.",
    conclusion: "Korekta dwóch weekendowych odjazdów z Niepołomic skróciła najdłuższy odstęp o prawie 5 min. W dni robocze z Niepołomic skróceniu najdłuższej przerwy towarzyszył wzrost średniego oczekiwania.",
    method: "Pilotaż obejmuje okno 15:00–19:00 oraz po 10 sparowanych powtórzeń na dobę. Najdłuższy odstęp jest maksimum obliczonym w każdym przebiegu, a potem uśrednionym. Oczekiwanie dotyczy równomiernych chwil przyjścia na pętlę. Wcześniejszy eksperyment z wydłużeniem przerw obejmuje przyjazdy z całej doby.",
    control: "Zakres porównania", options: [
      ...[
        { label: "Weekend z Niepołomic", base: 71, changed: 66.1, wait: "−10 s" },
        { label: "Dni robocze z Niepołomic", base: 30.2, changed: 25.4, wait: "+21 s" },
        { label: "Dni robocze z Nowego Kleparza", base: 30.3, changed: 25.4, wait: "−9 s" },
        { label: "Weekend z Nowego Kleparza", base: 62.2, changed: 62.2, wait: "0 s" },
      ].map(({ label, base, changed, wait }) => ({
        label, context: "15:00–19:00 · przesunięcie odjazdu do 5 min",
        facts: [fact("Zmiana średniego oczekiwania", wait), fact("Dodatkowy czas pracy floty", "0 h")],
        comparison: { title: "Średni najdłuższy odstęp między odjazdami", unit: "min", scale: 75, bars: [
          { label: "Rozkład bazowy", value: base, baseline: true },
          { label: "Korekta do 5 min", value: changed },
        ] },
      })),
      { label: "Wydłużenie przerw", context: "Wcześniejszy eksperyment · dodanie 5 min przed wybranymi kursami",
        facts: [fact("Faktyczny przyjazd", "+4 min 32 s", "Średnio później względem bazy"), fact("Czas zajęcia floty", "+1,5 h", "Na dobę")],
        comparison: { title: "Średnie spóźnienie względem własnego rozkładu", unit: "s", bars: [
          { label: "Rozkład bazowy", value: 110.7, baseline: true },
          { label: "Wydłużenie przerw o 5 min", value: 111.6 },
        ] },
      },
    ],
  },
  {
    id: "zaklocenia", name: "Zakłócenia na odcinkach", category: "Reakcja na zakłócenia",
    title: "Gdzie opóźnienie przechodzi na kolejne kursy?", scope: testDays,
    origin: { text: "Scenariusz opracowany przez zespół. Z rozkładu wybraliśmy odcinki obsługiwane przez kilka linii, biorąc pod uwagę liczbę przejazdów i odległość między lokalizacjami." },
    problem: "Czy odcinki o podobnej liczbie przejazdów mają podobny wpływ na resztę sieci po utrudnieniu?",
    approach: "Na jednym odcinku wybieraliśmy planowe odjazdy od 16:30 do chwili przed 17:00. Dawkę dodawaliśmy przed zastosowaniem minimum 1 s jazdy. Liczyliśmy dalsze kursy, które przejęły opóźnienie przez obieg pojazdu.",
    conclusion: "Przy wyborze odcinków do ochrony liczą się dalsze obiegi i zapas między kursami. Lider zależy od siły incydentu. Przy tej samej dawce osłabienie lub wyłączenie wspólnego tła nie zmieniło kolejności sześciu odcinków.",
    method: "Kurs zaliczaliśmy, gdy choć jeden przyjazd był co najmniej 60 s później od kontroli. Wartości oznaczają średnią z 30 sparowanych powtórzeń na dobę i równoważnych dób. Pokazujemy tylko kursy opóźnione pośrednio.",
    control: "Dodatkowy czas jazdy", initial: 1,
    options: [2, 5, 10].map((dose, index) => {
      const bars = disruptionLocations.map(({ name, values }) => ({ label: name, value: values[index] }))
        .sort((left, right) => right.value - left.value);
      return {
        label: `+${dose} min`,
        facts: [fact("Najwięcej dalszych opóźnionych kursów", number.format(bars[0].value), bars[0].label)],
        comparison: { title: "Średnia liczba kursów opóźnionych pośrednio", scale: 22, bars },
      };
    }),
  },
  {
    id: "autobus-rezerwowy", name: "Autobus rezerwowy", category: "Reakcja na zakłócenia",
    title: "Kiedy wysłać autobus rezerwowy?", scope: testDays,
    origin: {
      text: "Kontynuacja symulacji na odcinku Muzeum Narodowe - Jubilat. Po ocenie zasięgu zakłócenia sprawdziliśmy, kiedy dodatkowy odjazd może pomóc.",
      links: [{ title: "Eksperyment z zakłóceniami", url: "#eksperymenty/zaklocenia" }],
    },
    problem: "Po utrudnieniu dyspozytor ma jeden rezerwowy autobus. Kiedy dodatkowy odjazd najlepiej ogranicza długą przerwę?",
    approach: "Po zakłóceniu Muzeum Narodowe → Jubilat wybieraliśmy na Os. Podwawelskim jedną z linii 124, 300 i 708 według przewidywanego opóźnienia albo najdłuższej przerwy.",
    conclusion: "Wyjazd po 2 min najskuteczniej ograniczał największą część przerwy. Przy reakcji po 5 min średnie oczekiwanie było nieco krótsze.",
    method: "Kontrola to przebieg z incydentem bez rezerwy. Największa część przerwy dotyczy regularnych odjazdów otaczających 17:00 na badanej pętli. Ujemne zmiany oznaczają skrócenie. Oczekiwanie między 17:00 a 18:00 liczymy z równymi wagami dla trzech linii.",
    control: "Czas reakcji", options: [
      { delay: 2, mean: "−4,4 s", gap: 273.9, other: 270.4, sent: "100%" },
      { delay: 5, mean: "−5,9 s", gap: 206.8, other: 206.2, sent: "100%" },
      { delay: 10, mean: "−2,5 s", gap: 0, other: 0, sent: "17,7%" },
    ].map(({ delay, mean, gap, other, sent }) => ({
      label: `Po ${delay} min`,
      facts: [fact("Zmiana średniego oczekiwania", mean, "Reguła najdłuższej przerwy"), fact("Wysłanie rezerwy", sent, "Udział przebiegów")],
      comparison: { title: "Skrócenie największej części przerwy", unit: "s", scale: 300, bars: [
        { label: "Najdłuższa przerwa", value: gap },
        { label: "Największe opóźnienie", value: other, baseline: true },
      ] },
    })),
  },
];

export function experimentFromHash(hash: string): Experiment | null {
  const [page, id] = hash.replace(/^#/, "").split("/");
  if (page !== "eksperymenty") return null;
  return EXPERIMENTS.find((experiment) => experiment.id === id) ?? EXPERIMENTS[0];
}
