from dataclasses import dataclass
from decimal import Decimal
from typing import Optional


@dataclass(frozen=True)
class CustomerRegisterDTO:
    full_name: str
    email: str
    phone: str
    password: str


@dataclass(frozen=True)
class VendorRegisterDTO:
    full_name: str
    email: str
    phone: str
    password: str
    restaurant_name: str
    address_line: str
    city: str
    pincode: str
    description: str = ""
    latitude: Optional[Decimal] = None
    longitude: Optional[Decimal] = None


@dataclass(frozen=True)
class DeliveryRegisterDTO:
    full_name: str
    email: str
    phone: str
    password: str
    vehicle_type: str = ""
    vehicle_registration: Optional[str] = None
    license_number: str = ""
