# System obliczeniowy z wizją maszynową, mikrokontrolerem i układami cyfrowymi

Praca inżynierska, Wydział Informatyki Politechniki Białostockiej (WI PB), kierunek informatyka.
Autor: [imię i nazwisko]. Promotor: dr inż. Marcin Skoczylas. Rok akademicki 2026/2027.

Kamera czyta działanie napisane ręcznie na kartce (A op B), komputer rozpoznaje symbole metodą HOG + SVM i wysyła je przez UART do mikrokontrolera STM32. Mikrokontroler tylko porównuje i przestawia dane, a sam wynik liczy układ cyfrowy zbudowany na płytkach stykowych z układów serii 74. Wynik pojawia się na wyświetlaczach 7-segmentowych. Stanowisko ma charakter dydaktyczny: diody pokazują bity liczb, a ekran OLED wyjaśnia kolejne kroki.

## Zakres działania

- Działanie: A op B, gdzie A i B to liczby całkowite od -9 do 9, a op to + albo -.
- Wynik: od -18 do 18.
- Przykłady zapisu na kartce: `4 + 2`, `-8 + 4`, `2 - -4`.
- Liczba ujemna zapisana samym minusem, bez nawiasów, symbole w jednej linii z odstępami.

## Zasada działania

1. Kamera (COMQ MT4028, 1280x720) leży na stałe nad kartką.
2. Program w Pythonie przetwarza każdą klatkę, wycina symbole, rozpoznaje je (HOG + SVM) i składa wyrażenie.
3. Po 10 jednakowych klatkach wyrażenie jest rejestrowane i wysyłane raz ramką 5 bajtów przez UART.
4. Nucleo-L476RG sprawdza ramkę, ustala znaki, w razie potrzeby zamienia A i B, przy odejmowaniu odwraca bity B i wystawia 11 bitów na PC0-PC10.
5. Układ cyfrowy (dwa sumatory 74HCT283, korekcja BCD na 74HCT08 i 74HCT32, dwa dekodery 74LS47) liczy wynik i wyświetla go.
6. Panel dydaktyczny pokazuje bity A i B na diodach oraz diodę +10, a OLED pokazuje strony z opisem decyzji mikrokontrolera.

Zasada podstawowa projektu: mikrokontroler nie liczy wyniku. Całe obliczenie wykonuje układ cyfrowy.

## Struktura repozytorium

Wszystkie pliki leżą płasko w głównym folderze repozytorium. Jedynym podfolderem jest przykładowa sesja zapisu wyników.

Program na PC (Python):
```
ustawienia.py           wszystkie stałe (kamera, progi, port COM, prędkość UART)
kamera.py               otwarcie i przygotowanie kamery
przetwarzanie.py        obraz binarny, prostokąty symboli, łączenie kawałków, wiersze, wycinek 32x32
rozpoznawanie.py        model, cechy HOG, klasyfikacja SVM, reguła minusa
wyrazenie.py            składanie wyrażenia A op B, licznik stabilności
uart.py                 budowa i wysłanie ramki
program.py              pętla główna, okno podglądu, zapis wyników
model_hog_svm.joblib    wytrenowany model (StandardScaler + SVC)
model_hog_svm_opis.txt  parametry modelu i wersje bibliotek
requirements.txt        wersje bibliotek
```

Wyniki uczenia i testów (źródło danych do pracy):
```
krzywa_uczenia.csv             dokładność dla 250-3200 próbek na klasę
wybor_parametrow.csv           siatka C x gamma na zbiorze walidacyjnym
macierz_pomylek_test_phcd.csv  macierz pomyłek na teście PHCD
macierz_pomylek_kartka.csv     macierz pomyłek testu z kamery (kartka z tabelą, 8 osób)
```

Program mikrokontrolera (projekt kalkulator, STM32CubeIDE 2.2, HAL):
```
kalkulator.ioc          konfiguracja STM32CubeMX (zegar, piny, SPI1, ADC1, USART2)
main.c                  program główny, kod własny w sekcjach USER CODE
stm32l4xx_it.c          obsługa przerwań (wygenerowany)
stm32l4xx_hal_msp.c     inicjalizacja peryferiów HAL (wygenerowany)
system_stm32l4xx.c      start zegara (wygenerowany)
syscalls.c, sysmem.c    funkcje systemowe (wygenerowane)
ssd1306.c, ssd1306_fonts.c, ssd1306.h, ssd1306_fonts.h   biblioteka OLED
ssd1306_conf.h          konfiguracja biblioteki pod ten projekt (SPI1, piny CS, DC, RES)
LICENSE_ssd1306.txt     licencja MIT biblioteki ssd1306
```

Przykładowa sesja zapisu wyników (`python program.py --zapis`), wyrażenie 5 + 6:
```
008_5_+_6/1_kamera/klatka.png
008_5_+_6/2_przetwarzanie/szary.png, tlo.png, roznica.png, binarny.png, prostokaty.png, progi.txt
008_5_+_6/3_rozpoznawanie/symbol_0.png, symbol_1.png, symbol_2.png, wycinki.png, symbole.txt
008_5_+_6/4_wyrazenie/wyrazenie.txt
```

Zbudowanie programu Nucleo z tego repozytorium: otworzyć `kalkulator.ioc` w STM32CubeMX i wygenerować projekt dla STM32CubeIDE, potem pliki `.c` skopiować do `Core/Src`, a pliki `.h` do `Core/Inc` (zastępując wygenerowane `main.c` i pliki o tych samych nazwach). Biblioteka HAL (`Drivers/`) i folder `Debug/` nie są w repozytorium, bo CubeMX i CubeIDE tworzą je same.

## Uruchomienie programu na PC

Wymagania: Python 3.10.11, OpenCV 4.13.0, NumPy 2.2.6, scikit-learn 1.7.2, joblib 1.5.3, pyserial.

```
pip install -r requirements.txt
python program.py
python program.py --zapis
```

- Bez `--zapis` program pyta przy zamknięciu, czy zapisać wyniki sesji.
- Klawisz `q` zamyka okno podglądu.
- Model działa tylko z tą samą wersją scikit-learn. Inna wersja wymaga ponownego treningu.
- Port COM7 jest stałą w `ustawienia.py`. Sprawdzić w Menedżerze urządzeń (STMicroelectronics STLink Virtual COM Port).
- Bez podłączonego Nucleo program działa dalej, tylko nie wysyła ramek.
- COM7 może być otwarty tylko przez jeden program naraz (nie razem z terminalem ani sesją debugowania).

## Protokół UART

- ST-LINK Virtual COM, po stronie MCU USART2 (PA2/PA3), 9600 b/s, 8N1.
- Prędkość musi być taka sama w `ustawienia.py` i w konfiguracji CubeMX. Przy 115200 i zegarze 4 MHz mikrokontroler gubił bajty.
- Ramka 5 bajtów: znakA, A, op, znakB, B.
- znakA, op, znakB to ASCII `+` (0x2B) albo `-` (0x2D). A i B to wartości 0-9 (nie ASCII).
- Przykład -3 + 7: `2D 03 2B 2B 07`.
- -0 jest wysyłane jako +0.
- Nucleo odbiera bajty na przerwaniach, niepełną ramkę kasuje po 50 ms, błędną ramkę odrzuca bez zmiany wyjść. Nucleo nic nie odsyła.

## Rozpoznawanie

- Zbiór treningowy: PHCD (Polish Handwritten Characters Database), klasy 0-9, + i -, razem 12 klas.
- Przetwarzanie: skala szarości, zmniejszenie do 960 px, odjęcie tła (domknięcie morfologiczne), Otsu, kontury, łączenie rozpadniętych symboli, podział na wiersze, wycinek 32x32 w formacie PHCD (symbol rozciągnięty do 20x32, wklejony od kolumny 6).
- Cechy: HOG z OpenCV (okno 32x32, blok 16x16, krok 8, komórka 8x8, 9 kierunków, 324 cechy), przed HOG rozmycie Gaussa 3x3.
- Klasyfikator: StandardScaler + SVC z jądrem RBF, C = 5, gamma = 0,003.
- Reguła minusa: minus przyjmowany tylko, gdy SVM go wskazał i symbol jest płaski (szerokość / wysokość powyżej 1,5).
- Stabilność: 10 jednakowych klatek, rejestracja tylko nowego wyrażenia, ponownie to samo dopiero po 2 s bez poprawnego wyrażenia.

## Nucleo-L476RG

- Projekt `kalkulator`: STM32CubeMX (osobny program) + STM32CubeIDE 2.2, biblioteka HAL, zegar MSI 4 MHz.
- Własny kod tylko w sekcjach `USER CODE`, bo tylko one przetrwają ponowne generowanie kodu w CubeMX.
- Wyjścia: PC0-PC3 bity A, PC4-PC7 bity B (przy odejmowaniu odwrócone), PC8 M, PC9 NM, PC10 minus. Ustawiane jednym zapisem do `GPIOC->BSRR`.
- PA0 (ADC1, kanał 5): pomiar zasilania płytek przez dzielnik 10k/15k, próg 3102 (około 2,5 V). Bez zasilania płytek wszystkie wyjścia od razu na 0.
- OLED SSD1306 przez SPI1: SCK PA5, SDA PA7, DC PA8, RES PA9, CS PB6, zasilanie 3V3. Piny PA5 i PA7 z prędkością Low.
- Przycisk B1 (PC13): zeruje wyjścia, kasuje ramkę i ponownie uruchamia OLED.
- Nie używać do innych celów: PA2, PA3 (UART), PA13, PA14 (SWD), PC14, PC15.

Logika mikrokontrolera:
1. Minus przed zerem jest pomijany.
2. Odejmowanie zamieniane na dodanie liczby przeciwnej (odwrócenie znaku B).
3. Znaki takie same: układ dodaje cyfry (M = 0), minus gdy obie liczby ujemne.
4. Znaki różne: układ odejmuje mniejszą cyfrę od większej (M = 1), w razie potrzeby zamiana A i B i zapalenie minusa. Bity B odwrócone.
5. Zawsze NM = NOT M.

## Układ cyfrowy

- Sumator 1 (74HCT283): A + NOT B + 1 przy odejmowaniu, A + B przy dodawaniu. Wejście przeniesienia CIN = M.
- Korekcja BCD: K = (C4 + S3·S2 + S3·S1) · NM, na 74HCT08 i 74HCT32. NM wyłącza korekcję przy odejmowaniu.
- Sumator 2 (74HCT283): dodaje 6 (0110), gdy K = 1.
- Dekodery 74LS47: jedności z sumatora 2, dziesiątki z sygnału K (wygaszanie zera).
- Wyświetlacze A-801E 0,8 cala ze wspólną anodą, minus na trzecim wyświetlaczu (segment g, zasilany z PC10).
- Układy HCT, bo przyjmują 3,3 V z mikrokontrolera jako stan wysoki (próg TTL 2,0 V).
- Zasilanie płytek 5 V z ładowarki USB, Nucleo z laptopa, wspólne tylko GND. Nigdy nie łączyć 5 V płytek z pinem 5V ani E5V Nucleo.
- Pull-downy 10 kΩ na liniach PC0-PC9.

## Wyniki

- Test na PHCD (12 000 próbek): 99,23%.
- Test z kamery (8 osób spoza PHCD, wyniki wstępne): segmentacja 95/96, klasyfikacja 94/95 (98,95%), cały tor rozpoznawania 94/96 (około 97,9%).
- Układ: 23 przypadki brzegowe z programu testowego poprawne.
- Pełny tor od kartki do wyniku działa.

## Stan i do zrobienia

- Test wszystkich działań skryptem z PC: 19 x 19 x 2 = 722 działania.
- Informacja o WI PB widoczna dla użytkownika (np. na OLED przy starcie).
- Pomiar liczby klatek na sekundę i czasu od położenia kartki do wyniku.
- Więcej kartek testowych od nowych osób, potwierdzenie progu minusa 1,5.
- Schemat ideowy układu.

## Informacje dla asystentów AI pracujących z tym repozytorium

- Tekst pracy pisze autor. Asystent wyjaśnia i odpowiada na pytania, nie pisze rozdziałów ani wniosków.
- Liczby i parametry brać tylko z plików repozytorium (kod, CSV, opis modelu), nie zgadywać. Przy sprzeczności zapytać autora.
- Nie uruchamiać testów na sprzęcie i nie zmieniać plików bez zgody autora. Nie robić commitów ani pushy bez potwierdzenia.
- Styl kodu Python: PEP 8, bez komentarzy w kodzie, polskie opisowe nazwy bez skrótów i bez polskich znaków, bez nazw zmiennych logicznych zaczynających się od `czy`, `sa_`, `jest_`. Pełne bloki `if` i `for`, bez lambd, wyrażeń warunkowych w jednej linii i list składanych. Najprostsze rozwiązanie, funkcja `main`.
- Wszystkie stałe programu PC są w `ustawienia.py`. Nowe stałe dodawać tam.
- Napisy w oknie podglądu i na OLED bez polskich znaków (czcionka ich nie ma).
- Kod Nucleo zmieniać tylko w sekcjach `USER CODE`. Zmiany pinów i prędkości robić w `kalkulator.ioc` przez CubeMX.
- Prędkość UART 9600 musi być zgodna po obu stronach.
- Nazwy w pracy: zawsze 74HCT283, nie 74HC283. Symbol to wszystko na kartce, znak to tylko znak liczby (+ lub -), wyrażenie to A op B.

## Źródła i licencje

- PHCD: https://cs.pollub.pl/phcd/ . Tokovarov M., Kaczorowska M., Miłosz M., Advances in Science and Technology Research Journal 14(3), 30-38, 2020, doi 10.12913/22998624/122567. Baza nie jest dołączona do repozytorium.
- Biblioteka stm32-ssd1306, Aleksander Alekseev, licencja MIT: https://github.com/afiskon/stm32-ssd1306 (plik `LICENSE_ssd1306.txt`).
