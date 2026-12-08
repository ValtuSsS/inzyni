import cv2 as cv
import numpy as np

from ustawienia import SZEROKOSC_PO_ZMNIEJSZENIU
from ustawienia import ROZMIAR_ELEMENTU_TLA
from ustawienia import ROZMIAR_ROZMYCIA_PRZED_PROGOWANIEM
from ustawienia import MINIMALNY_KONTRAST
from ustawienia import MINIMALNY_ROZMIAR_SYMBOLU
from ustawienia import MAKSYMALNY_ROZMIAR_SYMBOLU
from ustawienia import PRZERWA_MIEDZY_KAWALKAMI
from ustawienia import ZAPAS_OD_LINII
from ustawienia import ROZPIETOSC_DO_NACHYLENIA
from ustawienia import ROZMIAR_WYCINKA
from ustawienia import SZEROKOSC_SYMBOLU
from ustawienia import WYSOKOSC_SYMBOLU
from ustawienia import PRZESUNIECIE_SYMBOLU
from ustawienia import PROG_PO_SKALOWANIU


def zmniejsz_do_szerokosci(obraz, docelowa_szerokosc):
    wysokosc = obraz.shape[0]
    szerokosc = obraz.shape[1]
    skala = docelowa_szerokosc / szerokosc
    docelowa_wysokosc = round(wysokosc * skala)
    obraz_zmniejszony = cv.resize(obraz, (docelowa_szerokosc, docelowa_wysokosc), interpolation=cv.INTER_AREA)
    return obraz_zmniejszony


def wyznacz_tlo(obraz_szary):
    element = cv.getStructuringElement(cv.MORPH_ELLIPSE, (ROZMIAR_ELEMENTU_TLA, ROZMIAR_ELEMENTU_TLA))
    tlo = cv.morphologyEx(obraz_szary, cv.MORPH_CLOSE, element)
    return tlo


def proguj(roznica):
    roznica_rozmyta = cv.GaussianBlur(roznica, (ROZMIAR_ROZMYCIA_PRZED_PROGOWANIEM, ROZMIAR_ROZMYCIA_PRZED_PROGOWANIEM), 0)
    prog_otsu, obraz_otsu = cv.threshold(roznica_rozmyta, 0, 255, cv.THRESH_BINARY + cv.THRESH_OTSU)

    if prog_otsu >= MINIMALNY_KONTRAST:
        prog_uzyty = prog_otsu
    else:
        prog_uzyty = MINIMALNY_KONTRAST

    prog_zastosowany, obraz_binarny = cv.threshold(roznica_rozmyta, prog_uzyty, 255, cv.THRESH_BINARY)
    return obraz_binarny, prog_otsu, prog_uzyty


def pasujacy_rozmiar(prostokat):
    szerokosc = prostokat[2]
    wysokosc = prostokat[3]
    najwiekszy_wymiar = max(szerokosc, wysokosc)
    return MINIMALNY_ROZMIAR_SYMBOLU <= najwiekszy_wymiar <= MAKSYMALNY_ROZMIAR_SYMBOLU


def dotyka_krawedzi(prostokat, obraz):
    lewy, gorny, szerokosc, wysokosc = prostokat
    wysokosc_obrazu = obraz.shape[0]
    szerokosc_obrazu = obraz.shape[1]
    return lewy == 0 or gorny == 0 or lewy + szerokosc >= szerokosc_obrazu or gorny + wysokosc >= wysokosc_obrazu


def znajdz_prostokaty_symboli(obraz_binarny):
    kontury, hierarchia = cv.findContours(obraz_binarny, cv.RETR_EXTERNAL, cv.CHAIN_APPROX_SIMPLE)

    prostokaty = []
    for kontur in kontury:
        prostokat = cv.boundingRect(kontur)
        if pasujacy_rozmiar(prostokat) and not dotyka_krawedzi(prostokat, obraz_binarny):
            prostokaty.append(prostokat)
    return prostokaty


def wysokosc_najwyzszego(prostokaty):
    najwieksza_wysokosc = 0
    for prostokat in prostokaty:
        najwieksza_wysokosc = max(najwieksza_wysokosc, prostokat[3])
    return najwieksza_wysokosc


def nachodza_w_poziomie(pierwszy, drugi):
    pierwszy_lewy = pierwszy[0]
    pierwszy_prawy = pierwszy[0] + pierwszy[2]
    drugi_lewy = drugi[0]
    drugi_prawy = drugi[0] + drugi[2]
    return pierwszy_lewy < drugi_prawy and drugi_lewy < pierwszy_prawy


def przerwa_pionowa(pierwszy, drugi):
    pierwszy_gorny = pierwszy[1]
    pierwszy_dolny = pierwszy[1] + pierwszy[3]
    drugi_gorny = drugi[1]
    drugi_dolny = drugi[1] + drugi[3]
    return max(drugi_gorny - pierwszy_dolny, pierwszy_gorny - drugi_dolny)


def kawalki_jednego_symbolu(pierwszy, drugi, dozwolona_przerwa):
    return nachodza_w_poziomie(pierwszy, drugi) and przerwa_pionowa(pierwszy, drugi) <= dozwolona_przerwa


def polacz_dwa_prostokaty(pierwszy, drugi):
    lewy = min(pierwszy[0], drugi[0])
    gorny = min(pierwszy[1], drugi[1])
    prawy = max(pierwszy[0] + pierwszy[2], drugi[0] + drugi[2])
    dolny = max(pierwszy[1] + pierwszy[3], drugi[1] + drugi[3])
    return (lewy, gorny, prawy - lewy, dolny - gorny)


def znajdz_pare_do_polaczenia(prostokaty, dozwolona_przerwa):
    for numer_pierwszego in range(len(prostokaty)):
        for numer_drugiego in range(numer_pierwszego + 1, len(prostokaty)):
            if kawalki_jednego_symbolu(prostokaty[numer_pierwszego], prostokaty[numer_drugiego], dozwolona_przerwa):
                return numer_pierwszego, numer_drugiego
    return None


def polacz_kawalki_symboli(prostokaty, dozwolona_przerwa):
    prostokaty_polaczone = list(prostokaty)

    while True:
        para = znajdz_pare_do_polaczenia(prostokaty_polaczone, dozwolona_przerwa)
        if para is None:
            return prostokaty_polaczone

        numer_pierwszego, numer_drugiego = para
        polaczony = polacz_dwa_prostokaty(prostokaty_polaczone[numer_pierwszego], prostokaty_polaczone[numer_drugiego])
        del prostokaty_polaczone[numer_drugiego]
        prostokaty_polaczone[numer_pierwszego] = polaczony


def polozenie_lewej_krawedzi(prostokat):
    return prostokat[0]


def srodek_poziomy(prostokat):
    return prostokat[0] + prostokat[2] / 2


def srodek_pionowy(prostokat):
    return prostokat[1] + prostokat[3] / 2


def wysokosc_linii_wiersza(wiersz, polozenie_x, rozpietosc_do_nachylenia):
    pierwszy = wiersz[0]
    ostatni = wiersz[-1]
    rozpietosc = srodek_poziomy(ostatni) - srodek_poziomy(pierwszy)

    if rozpietosc < rozpietosc_do_nachylenia:
        return srodek_pionowy(ostatni)

    nachylenie = (srodek_pionowy(ostatni) - srodek_pionowy(pierwszy)) / rozpietosc
    return srodek_pionowy(ostatni) + nachylenie * (polozenie_x - srodek_poziomy(ostatni))


def srednia_wysokosc_wiersza(wiersz):
    suma_srodkow = 0
    for prostokat in wiersz:
        suma_srodkow = suma_srodkow + srodek_pionowy(prostokat)
    return suma_srodkow / len(wiersz)


def grupuj_w_wiersze(prostokaty, zapas_od_linii, rozpietosc_do_nachylenia):
    wiersze = []

    for prostokat in sorted(prostokaty, key=srodek_poziomy):
        najblizszy_wiersz = None
        najmniejsza_odleglosc = zapas_od_linii

        for wiersz in wiersze:
            wysokosc_linii = wysokosc_linii_wiersza(wiersz, srodek_poziomy(prostokat), rozpietosc_do_nachylenia)
            odleglosc_od_linii = abs(srodek_pionowy(prostokat) - wysokosc_linii)
            if odleglosc_od_linii <= najmniejsza_odleglosc:
                najblizszy_wiersz = wiersz
                najmniejsza_odleglosc = odleglosc_od_linii

        if najblizszy_wiersz is None:
            wiersze.append([prostokat])
        else:
            najblizszy_wiersz.append(prostokat)

    wiersze_uporzadkowane = []
    for wiersz in sorted(wiersze, key=srednia_wysokosc_wiersza):
        wiersze_uporzadkowane.append(sorted(wiersz, key=polozenie_lewej_krawedzi))
    return wiersze_uporzadkowane


def przygotuj_wycinek(obraz_binarny, prostokat):
    lewy, gorny, szerokosc, wysokosc = prostokat
    wycinek = obraz_binarny[gorny:gorny + wysokosc, lewy:lewy + szerokosc]
    wycinek_czarny_na_bialym = cv.bitwise_not(wycinek)

    symbol_rozciagniety = cv.resize(wycinek_czarny_na_bialym, (SZEROKOSC_SYMBOLU, WYSOKOSC_SYMBOLU), interpolation=cv.INTER_AREA)

    obraz_symbolu = np.full((ROZMIAR_WYCINKA, ROZMIAR_WYCINKA), 255, dtype=np.uint8)
    prawa_krawedz_symbolu = PRZESUNIECIE_SYMBOLU + SZEROKOSC_SYMBOLU
    obraz_symbolu[0:WYSOKOSC_SYMBOLU, PRZESUNIECIE_SYMBOLU:prawa_krawedz_symbolu] = symbol_rozciagniety

    prog_zastosowany, obraz_symbolu_binarny = cv.threshold(obraz_symbolu, PROG_PO_SKALOWANIU, 255, cv.THRESH_BINARY)
    return obraz_symbolu_binarny


def przetworz_obraz(klatka):
    obraz_szary = cv.cvtColor(klatka, cv.COLOR_BGR2GRAY)
    obraz_szary_zmniejszony = zmniejsz_do_szerokosci(obraz_szary, SZEROKOSC_PO_ZMNIEJSZENIU)

    tlo = wyznacz_tlo(obraz_szary_zmniejszony)
    roznica = cv.subtract(tlo, obraz_szary_zmniejszony)
    obraz_binarny, prog_otsu, prog_uzyty = proguj(roznica)

    wiersze = []
    prostokaty = znajdz_prostokaty_symboli(obraz_binarny)
    if prostokaty:
        dozwolona_przerwa = wysokosc_najwyzszego(prostokaty) * PRZERWA_MIEDZY_KAWALKAMI
        prostokaty_polaczone = polacz_kawalki_symboli(prostokaty, dozwolona_przerwa)

        wysokosc_symbolu = wysokosc_najwyzszego(prostokaty_polaczone)
        zapas_od_linii = wysokosc_symbolu * ZAPAS_OD_LINII
        rozpietosc_do_nachylenia = wysokosc_symbolu * ROZPIETOSC_DO_NACHYLENIA
        wiersze = grupuj_w_wiersze(prostokaty_polaczone, zapas_od_linii, rozpietosc_do_nachylenia)

    wynik_przetwarzania = {
        "obraz_szary": obraz_szary_zmniejszony,
        "tlo": tlo,
        "roznica": roznica,
        "obraz_binarny": obraz_binarny,
        "prog_otsu": prog_otsu,
        "prog_uzyty": prog_uzyty,
        "wiersze": wiersze,
    }
    return wynik_przetwarzania
