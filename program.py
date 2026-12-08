import argparse
import os
from datetime import datetime

import cv2 as cv
import numpy as np

from kamera import przygotuj_kamere
from przetwarzanie import przetworz_obraz
from rozpoznawanie import wczytaj_model
from rozpoznawanie import utworz_deskryptor_hog
from rozpoznawanie import rozpoznaj_symbole
from wyrazenie import odczytaj_wyrazenie
from wyrazenie import zapis_wyrazenia
from wyrazenie import LicznikStabilnosci
from uart import otworz_port
from uart import wyslij_wyrazenie
from ustawienia import FOLDER_WYNIKOW
from ustawienia import PREFIKS_FOLDERU_SESJI
from ustawienia import MAKSYMALNA_LICZBA_SYMBOLI
from ustawienia import LICZBA_JEDNAKOWYCH_KLATEK
from ustawienia import NAZWA_OKNA
from ustawienia import KOLOR_PROSTOKATA
from ustawienia import KOLOR_WYRAZENIA
from ustawienia import KOLOR_ODRZUCENIA
from ustawienia import POWIEKSZENIE_WYCINKOW


def wczytaj_argumenty():
    parser = argparse.ArgumentParser(description="Rozpoznawanie wyrażeń z kamery na żywo")
    parser.add_argument("--zapis", action="store_true", help="zapisuj wyniki od razu, bez pytania przy zamknięciu")
    return parser.parse_args()


def odczytaj_klatke(klatka, model, deskryptor):
    odczyt = przetworz_obraz(klatka)
    odczyt["klatka"] = klatka
    odczyt["rozpoznane_symbole"] = []
    odczyt["nazwy_symboli"] = []
    odczyt["wyrazenie"] = None
    odczyt["powod_odrzucenia"] = ""

    wiersze = odczyt["wiersze"]
    if len(wiersze) == 0:
        odczyt["powod_odrzucenia"] = "brak symboli"
        return odczyt
    if len(wiersze) > 1:
        odczyt["powod_odrzucenia"] = f"wierszy: {len(wiersze)}"
        return odczyt

    prostokaty_wyrazenia = wiersze[0]
    if len(prostokaty_wyrazenia) > MAKSYMALNA_LICZBA_SYMBOLI:
        odczyt["powod_odrzucenia"] = f"symboli: {len(prostokaty_wyrazenia)}"
        return odczyt

    rozpoznane_symbole = rozpoznaj_symbole(model, deskryptor, odczyt["obraz_binarny"], prostokaty_wyrazenia)
    odczyt["rozpoznane_symbole"] = rozpoznane_symbole

    regula_minusa = True
    for rozpoznany_symbol in rozpoznane_symbole:
        odczyt["nazwy_symboli"].append(rozpoznany_symbol["nazwa"])
        if not rozpoznany_symbol["regula_minusa"]:
            regula_minusa = False

    if not regula_minusa:
        odczyt["powod_odrzucenia"] = "regula minusa"
        return odczyt

    wyrazenie = odczytaj_wyrazenie(odczyt["nazwy_symboli"])
    if wyrazenie is None:
        odczyt["powod_odrzucenia"] = "zla kolejnosc symboli: " + " ".join(odczyt["nazwy_symboli"])
        return odczyt

    odczyt["wyrazenie"] = wyrazenie
    return odczyt


def narysuj_prostokat(obraz, prostokat):
    lewy, gorny, szerokosc, wysokosc = prostokat
    cv.rectangle(obraz, (lewy, gorny), (lewy + szerokosc, gorny + wysokosc), KOLOR_PROSTOKATA, 2)


def narysuj_prostokaty(odczyt):
    obraz_kolorowy = cv.cvtColor(odczyt["obraz_szary"], cv.COLOR_GRAY2BGR)

    if odczyt["rozpoznane_symbole"]:
        for rozpoznany_symbol in odczyt["rozpoznane_symbole"]:
            narysuj_prostokat(obraz_kolorowy, rozpoznany_symbol["prostokat"])
            lewy = rozpoznany_symbol["prostokat"][0]
            gorny = rozpoznany_symbol["prostokat"][1]
            podpis = f"{rozpoznany_symbol['nazwa']}  {rozpoznany_symbol['proporcja']:.2f}"
            cv.putText(obraz_kolorowy, podpis, (lewy, gorny - 6), cv.FONT_HERSHEY_SIMPLEX, 0.6, KOLOR_PROSTOKATA, 2)
        return obraz_kolorowy

    for wiersz in odczyt["wiersze"]:
        for prostokat in wiersz:
            narysuj_prostokat(obraz_kolorowy, prostokat)
    return obraz_kolorowy


def narysuj_podglad(odczyt, licznik):
    podglad = narysuj_prostokaty(odczyt)

    if odczyt["wyrazenie"] is not None:
        liczba_klatek = min(licznik.liczba_jednakowych_klatek, LICZBA_JEDNAKOWYCH_KLATEK)
        napis = f"{zapis_wyrazenia(odczyt['wyrazenie'])}   ({liczba_klatek}/{LICZBA_JEDNAKOWYCH_KLATEK})"
        kolor_napisu = KOLOR_WYRAZENIA
    else:
        napis = "odrzucone: " + odczyt["powod_odrzucenia"]
        kolor_napisu = KOLOR_ODRZUCENIA

    wysokosc_podgladu = podglad.shape[0]
    cv.putText(podglad, napis, (10, 30), cv.FONT_HERSHEY_SIMPLEX, 0.9, kolor_napisu, 2)
    cv.putText(podglad, "q - koniec", (10, wysokosc_podgladu - 12), cv.FONT_HERSHEY_SIMPLEX, 0.6, KOLOR_WYRAZENIA, 1)
    return podglad


def utworz_folder_sesji():
    znacznik_czasu = datetime.now().strftime("%Y%m%d_%H%M%S")
    folder_sesji = os.path.join(FOLDER_WYNIKOW, f"{PREFIKS_FOLDERU_SESJI}_{znacznik_czasu}")
    os.makedirs(folder_sesji)
    return folder_sesji


def zbuduj_obraz_wycinkow(rozpoznane_symbole):
    wycinki_w_ramkach = []
    for rozpoznany_symbol in rozpoznane_symbole:
        wycinki_w_ramkach.append(np.pad(rozpoznany_symbol["wycinek"], 1, mode="constant", constant_values=128))

    wycinki_obok_siebie = np.hstack(wycinki_w_ramkach)
    return cv.resize(wycinki_obok_siebie, None, fx=POWIEKSZENIE_WYCINKOW, fy=POWIEKSZENIE_WYCINKOW, interpolation=cv.INTER_NEAREST)


def zapisz_tekst(sciezka, linie):
    with open(sciezka, "w", encoding="utf-8") as plik:
        for linia in linie:
            plik.write(linia + "\n")


def zapisz_etap_kamery(folder_wyniku, odczyt):
    folder_etapu = os.path.join(folder_wyniku, "1_kamera")
    os.makedirs(folder_etapu)
    cv.imwrite(os.path.join(folder_etapu, "klatka.png"), odczyt["klatka"])


def zapisz_etap_przetwarzania(folder_wyniku, odczyt):
    folder_etapu = os.path.join(folder_wyniku, "2_przetwarzanie")
    os.makedirs(folder_etapu)
    cv.imwrite(os.path.join(folder_etapu, "szary.png"), odczyt["obraz_szary"])
    cv.imwrite(os.path.join(folder_etapu, "tlo.png"), odczyt["tlo"])
    cv.imwrite(os.path.join(folder_etapu, "roznica.png"), odczyt["roznica"])
    cv.imwrite(os.path.join(folder_etapu, "binarny.png"), odczyt["obraz_binarny"])
    cv.imwrite(os.path.join(folder_etapu, "prostokaty.png"), narysuj_prostokaty(odczyt))

    progi = [
        f"Próg Otsu: {odczyt['prog_otsu']}",
        f"Próg użyty: {odczyt['prog_uzyty']}",
    ]
    zapisz_tekst(os.path.join(folder_etapu, "progi.txt"), progi)


def zapisz_etap_rozpoznawania(folder_wyniku, odczyt):
    folder_etapu = os.path.join(folder_wyniku, "3_rozpoznawanie")
    os.makedirs(folder_etapu)

    opisy_symboli = []
    for numer_symbolu, rozpoznany_symbol in enumerate(odczyt["rozpoznane_symbole"]):
        cv.imwrite(os.path.join(folder_etapu, f"symbol_{numer_symbolu}.png"), rozpoznany_symbol["wycinek"])
        opisy_symboli.append(
            f"symbol {numer_symbolu}: {rozpoznany_symbol['nazwa']}, proporcja {rozpoznany_symbol['proporcja']:.3f}, "
            f"reguła minusa: {rozpoznany_symbol['regula_minusa']}, prostokąt {rozpoznany_symbol['prostokat']}"
        )

    cv.imwrite(os.path.join(folder_etapu, "wycinki.png"), zbuduj_obraz_wycinkow(odczyt["rozpoznane_symbole"]))
    zapisz_tekst(os.path.join(folder_etapu, "symbole.txt"), opisy_symboli)


def zapisz_etap_wyrazenia(folder_wyniku, wynik):
    folder_etapu = os.path.join(folder_wyniku, "4_wyrazenie")
    os.makedirs(folder_etapu)

    liczba_a, operator, liczba_b = wynik["odczyt"]["wyrazenie"]
    opis_wyrazenia = [
        f"Symbole: {' '.join(wynik['odczyt']['nazwy_symboli'])}",
        f"A = {liczba_a}",
        f"Działanie = {operator}",
        f"B = {liczba_b}",
        f"Jednakowe klatki: {LICZBA_JEDNAKOWYCH_KLATEK}",
        f"Czas: {wynik['czas']}",
    ]
    zapisz_tekst(os.path.join(folder_etapu, "wyrazenie.txt"), opis_wyrazenia)


def zapisz_wynik(folder_sesji, wynik):
    liczba_a, operator, liczba_b = wynik["odczyt"]["wyrazenie"]
    folder_wyniku = os.path.join(folder_sesji, f"{wynik['numer']:03d}_{liczba_a}_{operator}_{liczba_b}")
    os.makedirs(folder_wyniku)

    zapisz_etap_kamery(folder_wyniku, wynik["odczyt"])
    zapisz_etap_przetwarzania(folder_wyniku, wynik["odczyt"])
    zapisz_etap_rozpoznawania(folder_wyniku, wynik["odczyt"])
    zapisz_etap_wyrazenia(folder_wyniku, wynik)

    with open(os.path.join(folder_sesji, "wyniki.txt"), "a", encoding="utf-8") as plik:
        plik.write(f"{wynik['numer']:03d}  {wynik['czas']}  {zapis_wyrazenia(wynik['odczyt']['wyrazenie'])}\n")


def zapytaj_o_zapis(liczba_wynikow):
    odpowiedz = input(f"Zapisać wyniki ({liczba_wynikow}) do folderu? [t/n]: ")
    return odpowiedz.strip().lower() == "t"


def main():
    argumenty = wczytaj_argumenty()

    model = wczytaj_model()
    if model is None:
        return
    deskryptor = utworz_deskryptor_hog()

    kamera = przygotuj_kamere()
    if kamera is None:
        return

    port = otworz_port()

    licznik = LicznikStabilnosci()
    wyniki_niezapisane = []
    folder_sesji = None
    numer_wyniku = 0

    while True:
        klatka_pobrana, klatka = kamera.read()
        if not klatka_pobrana:
            print("Nie można pobrać klatki z kamery")
            break

        odczyt = odczytaj_klatke(klatka, model, deskryptor)
        nowe_wyrazenie = licznik.dodaj_odczyt(odczyt["wyrazenie"])

        if nowe_wyrazenie is not None:
            numer_wyniku = numer_wyniku + 1
            liczba_a, operator, liczba_b = nowe_wyrazenie
            print(f"{numer_wyniku:03d}  {zapis_wyrazenia(nowe_wyrazenie)}   A={liczba_a}  op={operator}  B={liczba_b}")
            wyslij_wyrazenie(port, nowe_wyrazenie)

            wynik = {
                "numer": numer_wyniku,
                "czas": datetime.now().strftime("%H:%M:%S"),
                "odczyt": odczyt,
            }
            if argumenty.zapis:
                if folder_sesji is None:
                    folder_sesji = utworz_folder_sesji()
                zapisz_wynik(folder_sesji, wynik)
            else:
                wyniki_niezapisane.append(wynik)

        cv.imshow(NAZWA_OKNA, narysuj_podglad(odczyt, licznik))
        if cv.waitKey(1) == ord("q"):
            break

    kamera.release()
    cv.destroyAllWindows()
    if port is not None:
        port.close()

    if wyniki_niezapisane and zapytaj_o_zapis(len(wyniki_niezapisane)):
        folder_sesji = utworz_folder_sesji()
        for wynik in wyniki_niezapisane:
            zapisz_wynik(folder_sesji, wynik)

    if folder_sesji is not None:
        print("Wyniki zapisane w", folder_sesji)


if __name__ == "__main__":
    main()
