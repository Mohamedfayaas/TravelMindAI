"""Destination-local currency lookup and labels."""
from __future__ import annotations

import re


_CURRENCY_MARKERS: tuple[tuple[str, tuple[str, ...]], ...] = (
    ("INR", ("india", "tamil nadu", "kerala", "karnataka", "chennai", "coimbatore", "madurai", "nagercoil", "tirunelveli", "sivakasi", "rajapalayam", "bengaluru", "bangalore", "mumbai", "delhi", "hyderabad", "kolkata", "jaipur", "goa", "kochi", "ooty", "mysore", "pune")),
    ("USD", ("united states", "united states of america", "usa", "u s a", "new york", "los angeles", "san francisco", "chicago", "miami", "washington dc", "california", "texas")),
    ("GBP", ("united kingdom", "great britain", "england", "scotland", "wales", "london", "edinburgh", "manchester")),
    ("EUR", ("france", "paris", "germany", "berlin", "munich", "italy", "rome", "spain", "madrid", "barcelona", "portugal", "lisbon", "netherlands", "amsterdam", "belgium", "brussels", "austria", "vienna", "greece", "athens", "ireland", "dublin", "finland", "helsinki", "croatia", "estonia", "latvia", "lithuania", "luxembourg", "cyprus", "slovakia", "slovenia", "malta")),
    ("JPY", ("japan", "tokyo", "kyoto", "osaka")),
    ("KRW", ("south korea", "republic of korea", "seoul", "busan")),
    ("IDR", ("indonesia", "bali", "jakarta")),
    ("VND", ("vietnam", "viet nam", "hanoi", "ho chi minh")),
    ("THB", ("thailand", "bangkok", "phuket", "chiang mai")),
    ("SGD", ("singapore",)),
    ("MYR", ("malaysia", "kuala lumpur", "penang")),
    ("AED", ("united arab emirates", "uae", "dubai", "abu dhabi")),
    ("CNY", ("china", "beijing", "shanghai")),
    ("LKR", ("sri lanka", "colombo", "kandy")),
    ("NPR", ("nepal", "kathmandu")),
    ("BDT", ("bangladesh", "dhaka")),
    ("PKR", ("pakistan", "islamabad", "lahore")),
    ("AUD", ("australia", "sydney", "melbourne", "brisbane")),
    ("CAD", ("canada", "toronto", "vancouver", "montreal")),
    ("NZD", ("new zealand", "auckland", "wellington")),
    ("CHF", ("switzerland", "zurich", "geneva")),
    ("SEK", ("sweden", "stockholm")),
    ("NOK", ("norway", "oslo")),
    ("DKK", ("denmark", "copenhagen")),
    ("TRY", ("turkey", "türkiye", "istanbul")),
    ("ZAR", ("south africa", "cape town", "johannesburg")),
    ("BRL", ("brazil", "rio de janeiro", "sao paulo")),
    ("MXN", ("mexico", "mexico city")),
    ("SAR", ("saudi arabia", "riyadh", "jeddah")),
    ("QAR", ("qatar", "doha")),
    ("OMR", ("oman", "muscat")),
    ("KWD", ("kuwait",)),
    ("PHP", ("philippines", "manila", "cebu")),
    ("RUB", ("russia", "moscow", "saint petersburg")),
    ("EGP", ("egypt", "cairo", "alexandria")),
    ("ARS", ("argentina", "buenos aires")),
    ("CZK", ("czechia", "czech republic", "prague")),
    ("PLN", ("poland", "warsaw", "krakow")),
    ("ILS", ("israel", "jerusalem", "tel aviv")),
    ("TWD", ("taiwan", "taipei")),
    ("HKD", ("hong kong",)),
    ("KHR", ("cambodia", "phnom penh", "siem reap")),
    ("LAK", ("laos", "vientiane", "luang prabang")),
    ("MMK", ("myanmar", "burma", "yangon")),
    ("MAD", ("morocco", "marrakech", "casablanca")),
    ("KES", ("kenya", "nairobi")),
    ("HUF", ("hungary", "budapest")),
    ("RON", ("romania", "bucharest")),
    ("ISK", ("iceland", "reykjavik")),
    ("PEN", ("peru", "lima")),
    ("COP", ("colombia", "bogota")),
    ("CLP", ("chile", "santiago")),
)

CURRENCY_SYMBOLS = {
    "INR": "₹", "USD": "$", "EUR": "€", "GBP": "£", "JPY": "¥",
    "KRW": "₩", "IDR": "Rp", "VND": "₫", "THB": "฿", "SGD": "S$",
    "MYR": "RM", "AED": "AED ", "CNY": "¥", "LKR": "Rs ",
    "NPR": "रु ", "BDT": "৳", "PKR": "Rs ", "AUD": "A$",
    "CAD": "C$", "NZD": "NZ$", "CHF": "CHF ", "SEK": "kr ",
    "NOK": "kr ", "DKK": "kr ", "TRY": "₺", "ZAR": "R",
    "BRL": "R$", "MXN": "MX$", "SAR": "SAR ", "QAR": "QAR ",
    "OMR": "OMR ", "KWD": "KWD ", "PHP": "₱", "RUB": "₽",
    "EGP": "E£", "ARS": "AR$", "CZK": "Kč ", "PLN": "zł ",
    "ILS": "₪", "TWD": "NT$", "HKD": "HK$", "KHR": "៛",
    "LAK": "₭", "MMK": "K ", "MAD": "MAD ", "KES": "KSh ",
    "HUF": "Ft ", "RON": "lei ", "ISK": "kr ", "PEN": "S/ ",
    "COP": "COL$", "CLP": "CL$",
}


def currency_code_for_destination(destination: str | None) -> str:
    normalized = re.sub(r"[^a-z0-9]+", " ", (destination or "").casefold()).strip()
    padded = f" {normalized} "
    for code, markers in _CURRENCY_MARKERS:
        if any(f" {re.sub(r'[^a-z0-9]+', ' ', marker.casefold()).strip()} " in padded for marker in markers):
            return code
    return "INR"


def currency_symbol(code: str) -> str:
    return CURRENCY_SYMBOLS.get(code.upper(), f"{code.upper()} ")
