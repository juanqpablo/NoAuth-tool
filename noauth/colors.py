# -*- coding: utf-8 -*-
"""Codigos ANSI de color y utilidad para desactivarlos."""


class C:
    RESET = "\033[0m"
    BOLD = "\033[1m"
    DIM = "\033[2m"
    GREEN = "\033[32m"
    RED = "\033[31m"
    YELLOW = "\033[33m"
    BLUE = "\033[34m"
    CYAN = "\033[36m"
    MAGENTA = "\033[35m"
    GREY = "\033[90m"


def disable_colors():
    """Vacia todos los atributos de color de C (para --no-color o salida no-tty)."""
    for name in dir(C):
        if not name.startswith("_") and name.isupper():
            setattr(C, name, "")
