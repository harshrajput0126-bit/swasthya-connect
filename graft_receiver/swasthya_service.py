class SwasthyaService:

    @staticmethod
    def health_check() -> str:
        return "Swasthya Connect is connected!"

    @staticmethod
    def get_app_name() -> str:
        return "Swasthya Connect"

    @staticmethod
    def get_app_version() -> str:
        return "1.0.0"

    @staticmethod
    def get_app_info() -> str:
        return "Swasthya Connect | Version: 1.0.0 | Status: Connected"

    @staticmethod
    def validate_patient_registration(name: str, email: str, mobile: str) -> str:
        name = (name or "").strip()
        email = (email or "").strip()
        mobile = (mobile or "").strip()

        if len(name) < 2:
            return "INVALID: Name must contain at least 2 characters"

        if "@" not in email or "." not in email.split("@")[-1]:
            return "INVALID: Email format is incorrect"

        if not mobile.isdigit() or len(mobile) != 10 or mobile[0] not in "6789":
            return "INVALID: Enter a valid 10-digit Indian mobile number"

        return "VALID: Patient registration details passed validation"