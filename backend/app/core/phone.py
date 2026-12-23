import phonenumbers


class InvalidPhoneError(ValueError):
    pass


def normalize_phone(raw: str, default_region: str = "BR") -> str:
    """Converte um telefone digitado (ex.: "(11) 98765-4321") para E.164 ("+5511987654321")."""
    try:
        parsed = phonenumbers.parse(raw, default_region)
    except phonenumbers.NumberParseException as exc:
        raise InvalidPhoneError("Telefone inválido.") from exc
    if not phonenumbers.is_valid_number(parsed):
        raise InvalidPhoneError("Telefone inválido.")
    return phonenumbers.format_number(parsed, phonenumbers.PhoneNumberFormat.E164)
