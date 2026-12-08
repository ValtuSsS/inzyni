import time

from ustawienia import LICZBA_JEDNAKOWYCH_KLATEK
from ustawienia import CZAS_BEZ_WYRAZENIA_DO_ODBLOKOWANIA


def odczytaj_liczbe(nazwy_symboli, pozycja):
    if pozycja >= len(nazwy_symboli):
        return None, pozycja

    znak_liczby = 1
    if nazwy_symboli[pozycja] == "-":
        znak_liczby = -1
        pozycja = pozycja + 1

    if pozycja >= len(nazwy_symboli):
        return None, pozycja

    cyfra = nazwy_symboli[pozycja]
    if not cyfra.isdigit():
        return None, pozycja

    return znak_liczby * int(cyfra), pozycja + 1


def odczytaj_wyrazenie(nazwy_symboli):
    liczba_a, pozycja = odczytaj_liczbe(nazwy_symboli, 0)
    if liczba_a is None:
        return None

    if pozycja >= len(nazwy_symboli):
        return None

    operator = nazwy_symboli[pozycja]
    if operator not in ("+", "-"):
        return None

    liczba_b, pozycja = odczytaj_liczbe(nazwy_symboli, pozycja + 1)
    if liczba_b is None:
        return None

    if pozycja != len(nazwy_symboli):
        return None

    return (liczba_a, operator, liczba_b)


def zapis_wyrazenia(wyrazenie):
    liczba_a, operator, liczba_b = wyrazenie
    return f"{liczba_a} {operator} {liczba_b}"


class LicznikStabilnosci:
    def __init__(self):
        self.poprzednie_wyrazenie = None
        self.liczba_jednakowych_klatek = 0
        self.ostatnio_zarejestrowane = None
        self.czas_ostatniego_wyrazenia = time.monotonic()

    def dodaj_odczyt(self, wyrazenie):
        teraz = time.monotonic()

        if wyrazenie is None:
            self.poprzednie_wyrazenie = None
            self.liczba_jednakowych_klatek = 0
            czas_bez_wyrazenia = teraz - self.czas_ostatniego_wyrazenia
            if czas_bez_wyrazenia >= CZAS_BEZ_WYRAZENIA_DO_ODBLOKOWANIA:
                self.ostatnio_zarejestrowane = None
            return None

        self.czas_ostatniego_wyrazenia = teraz

        if wyrazenie == self.poprzednie_wyrazenie:
            self.liczba_jednakowych_klatek = self.liczba_jednakowych_klatek + 1
        else:
            self.liczba_jednakowych_klatek = 1
        self.poprzednie_wyrazenie = wyrazenie

        stabilne = self.liczba_jednakowych_klatek >= LICZBA_JEDNAKOWYCH_KLATEK
        nowe = wyrazenie != self.ostatnio_zarejestrowane
        if stabilne and nowe:
            self.ostatnio_zarejestrowane = wyrazenie
            return wyrazenie
        return None
