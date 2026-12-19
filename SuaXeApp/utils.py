# Format tiền, kiểm tra biển số, ngày giờ

from datetime import date
import re

def today_str() -> str:
    return date.today().strftime("%d/%m/%Y")

def format_vnd(amount: int) -> str:
    return f"{amount:,}".replace(",", ".") + " Đ"

def is_valid_license_plate(plate: str) -> bool:
    cleaned = plate.strip().upper()
    return bool(re.match(r"^[0-9]{2}[A-Z]{1,2}[0-9]?-?[0-9]{3,5}(\.[0-9]{2})?$", cleaned))