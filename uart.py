import serial

from ustawienia import PORT_UART
from ustawienia import PREDKOSC_UART


def otworz_port():
    try:
        port = serial.Serial(PORT_UART, PREDKOSC_UART, timeout=1)
    except serial.SerialException:
        print(f"Brak portu {PORT_UART}, wyrażenia nie będą wysyłane do Nucleo")
        return None
    return port


def znak_liczby(liczba):
    if liczba < 0:
        return "-"
    return "+"


def zbuduj_ramke(wyrazenie):
    liczba_a, operator, liczba_b = wyrazenie
    ramka = bytes([
        ord(znak_liczby(liczba_a)),
        abs(liczba_a),
        ord(operator),
        ord(znak_liczby(liczba_b)),
        abs(liczba_b),
    ])
    return ramka


def wyslij_wyrazenie(port, wyrazenie):
    if port is None:
        return

    try:
        port.write(zbuduj_ramke(wyrazenie))
    except serial.SerialException:
        print(f"Nie udało się wysłać ramki przez {PORT_UART}")
