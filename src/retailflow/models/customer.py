
class Customer:
    def __init__(
        self,
        full_name: str,
        email: str,
        phone: str,
    ):
        self.full_name = full_name
        self.email = email
        self.phone = phone

    @property
    def full_name(self) -> str:
        return self._full_name

    @full_name.setter
    def full_name(self, value: str) -> None:
        if not isinstance(value, str):
            raise TypeError("Customer name must be a string.")

        value = value.strip()

        if not value:
            raise ValueError("Customer name cannot be empty.")

        self._full_name = value

    @property
    def email(self) -> str:
        return self._email

    @email.setter
    def email(self, value: str) -> None:
        if not isinstance(value, str):
            raise TypeError("Email must be a string.")

        value = value.strip().lower()

        if not value:
            raise ValueError("Email cannot be empty.")

        if value.count("@") != 1:
            raise ValueError("Invalid email address.")

        local_part, domain = value.split("@")

        if not local_part or not domain:
            raise ValueError("Invalid email address.")

        if "." not in domain:
            raise ValueError("Invalid email address.")

        if domain.startswith(".") or domain.endswith("."):
            raise ValueError("Invalid email address.")

        self._email = value

    @property
    def phone(self) -> str:
        return self._phone

    @phone.setter
    def phone(self, value: str) -> None:
        if not isinstance(value, str):
            raise TypeError("Phone number must be a string.")

        value = value.strip()

        if not value.isascii() or not value.isdigit():
            raise ValueError("Phone number must contain only digits.")

        if not 10 <= len(value) <= 15:
            raise ValueError(
                "Phone number must be between 10 and 15 digits."
            )

        self._phone = value
