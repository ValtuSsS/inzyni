import os

import cv2 as cv
import joblib

from przetwarzanie import przygotuj_wycinek
from ustawienia import PLIK_MODELU
from ustawienia import ROZMIAR_OKNA_HOG
from ustawienia import ROZMIAR_BLOKU_HOG
from ustawienia import KROK_BLOKU_HOG
from ustawienia import ROZMIAR_KOMORKI_HOG
from ustawienia import LICZBA_KIERUNKOW_HOG
from ustawienia import ROZMIAR_ROZMYCIA_PRZED_HOG
from ustawienia import NAZWY_KLAS
from ustawienia import KLASA_MINUSA
from ustawienia import PROG_PROPORCJI_MINUSA


def wczytaj_model():
    if not os.path.exists(PLIK_MODELU):
        print("Brak pliku modelu:", PLIK_MODELU)
        return None
    return joblib.load(PLIK_MODELU)


def utworz_deskryptor_hog():
    return cv.HOGDescriptor(ROZMIAR_OKNA_HOG, ROZMIAR_BLOKU_HOG, KROK_BLOKU_HOG, ROZMIAR_KOMORKI_HOG, LICZBA_KIERUNKOW_HOG)


def policz_cechy_hog(deskryptor, wycinek):
    wycinek_rozmyty = cv.GaussianBlur(wycinek, (ROZMIAR_ROZMYCIA_PRZED_HOG, ROZMIAR_ROZMYCIA_PRZED_HOG), 0)
    cechy = deskryptor.compute(wycinek_rozmyty)
    return cechy.reshape(1, -1)


def rozpoznaj_klase(model, deskryptor, wycinek):
    cechy = policz_cechy_hog(deskryptor, wycinek)
    return int(model.predict(cechy)[0])


def policz_proporcje(prostokat):
    szerokosc = prostokat[2]
    wysokosc = prostokat[3]
    return szerokosc / wysokosc


def regula_minusa(klasa, proporcja):
    minus = klasa == KLASA_MINUSA
    plaski = proporcja > PROG_PROPORCJI_MINUSA
    return minus == plaski


def rozpoznaj_symbole(model, deskryptor, obraz_binarny, prostokaty):
    rozpoznane_symbole = []
    for prostokat in prostokaty:
        wycinek = przygotuj_wycinek(obraz_binarny, prostokat)
        klasa = rozpoznaj_klase(model, deskryptor, wycinek)
        proporcja = policz_proporcje(prostokat)

        rozpoznany_symbol = {
            "prostokat": prostokat,
            "wycinek": wycinek,
            "klasa": klasa,
            "nazwa": NAZWY_KLAS[klasa],
            "proporcja": proporcja,
            "regula_minusa": regula_minusa(klasa, proporcja),
        }
        rozpoznane_symbole.append(rozpoznany_symbol)
    return rozpoznane_symbole
