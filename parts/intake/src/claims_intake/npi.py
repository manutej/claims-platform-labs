"""INT-1: a provider identifier must pass its check digit."""

from __future__ import annotations

PROFILE_CONSTANTS = {"production": 24, "fictional": 27}  # DATA.md section 5


def check_digit(stem: str, constant: int) -> int:
    """INT-1: Luhn over the nine-digit stem (doubling from its rightmost digit) plus the profile constant."""
    total = 0
    for index, char in enumerate(reversed(stem)):
        digit = int(char)
        if index % 2 == 0:
            digit *= 2
            if digit > 9:
                digit -= 9
        total += digit
    return (10 - (total + constant) % 10) % 10


def check_npi(npi: str, profile: str) -> bool:
    """INT-1: ten digits, starts with 1 or 2, and the tenth digit equals the check digit for the profile."""
    if len(npi) != 10 or not npi.isascii() or not npi.isdigit() or npi[0] not in "12":
        return False
    return int(npi[9]) == check_digit(npi[:9], PROFILE_CONSTANTS[profile])
