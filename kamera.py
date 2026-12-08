import cv2 as cv

from ustawienia import NUMER_KAMERY
from ustawienia import SZEROKOSC_OBRAZU
from ustawienia import WYSOKOSC_OBRAZU
from ustawienia import LICZBA_KLATEK_POMIJANYCH


def otworz_kamere():
    kamera = cv.VideoCapture(NUMER_KAMERY)
    if not kamera.isOpened():
        print("Nie można otworzyć kamery numer", NUMER_KAMERY)
        return None

    kamera.set(cv.CAP_PROP_FRAME_WIDTH, SZEROKOSC_OBRAZU)
    kamera.set(cv.CAP_PROP_FRAME_HEIGHT, WYSOKOSC_OBRAZU)
    return kamera


def pomin_pierwsze_klatki(kamera):
    for numer_pomijanej_klatki in range(LICZBA_KLATEK_POMIJANYCH):
        kamera.read()


def sprawdz_kamere(kamera):
    klatka_pobrana, klatka = kamera.read()
    if not klatka_pobrana:
        print("Nie można pobrać klatki z kamery")
        return False

    wysokosc_klatki = klatka.shape[0]
    szerokosc_klatki = klatka.shape[1]
    if szerokosc_klatki != SZEROKOSC_OBRAZU or wysokosc_klatki != WYSOKOSC_OBRAZU:
        print("Uwaga: kamera działa w rozdzielczości", szerokosc_klatki, "x", wysokosc_klatki)
    return True


def przygotuj_kamere():
    kamera = otworz_kamere()
    if kamera is None:
        return None

    pomin_pierwsze_klatki(kamera)

    if not sprawdz_kamere(kamera):
        kamera.release()
        return None
    return kamera
