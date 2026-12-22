from dataclasses import dataclass


@dataclass(frozen=True)
class LoginDTO:
    identifier: str
    password: str
    panel: str
    captcha_id: str
    captcha: str
