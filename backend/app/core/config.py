from functools import lru_cache
from pathlib import Path
from typing import Literal, Self

from pydantic import SecretStr, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

BACKEND_DIR = Path(__file__).resolve().parents[2]
ROOT_DIR = BACKEND_DIR.parent


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=ROOT_DIR / ".env", extra="ignore")

    # No default on purpose: a server that forgets ENV must not start as "local".
    env: Literal["local", "staging", "production"]
    database_url: str = f"sqlite:///{ROOT_DIR / 'var' / 'forbis.db'}"
    public_base_url: str = "http://localhost:5173"
    media_dir: Path = ROOT_DIR / "var" / "media"
    private_dir: Path = ROOT_DIR / "var" / "private"

    data_encryption_keys: SecretStr  # comma separated Fernet keys, first one writes
    nik_hmac_key: SecretStr
    otp_hmac_key: SecretStr

    email_backend: Literal["console", "smtp"] = "console"
    smtp_host: str = ""
    smtp_port: int = 587
    smtp_user: str = ""
    smtp_password: SecretStr = SecretStr("")
    email_from: str = "Forbis <no-reply@localhost>"
    admin_alert_email: str

    legal_entity_name: str = "[NAMA BADAN HUKUM]"
    legal_entity_address: str = "[ALAMAT]"
    legal_nib: str = "[NIB]"
    legal_signer_name: str = "[NAMA]"
    legal_signer_title: str = "[JABATAN]"
    infaq_recipient: str = "[LEMBAGA PENERIMA]"
    contact_email: str = "[EMAIL]"
    contact_whatsapp: str = "[NOMOR]"
    court_region: str = "[WILAYAH]"
    dpo_name: str = "[NAMA NARAHUBUNG]"
    dpo_email: str = "[EMAIL NARAHUBUNG]"
    foreign_providers: str = "[NEGARA/PENYEDIA]"

    buatqris_base_url: str = "https://api.buatqris.site"
    buatqris_account_id: str = ""
    buatqris_secret_token: SecretStr = SecretStr("")
    buatqris_signing_secret: SecretStr = SecretStr("")
    buatqris_fee_by: Literal["buyer", "user"] = "buyer"
    buatqris_test: bool = True

    @model_validator(mode="after")
    def production_is_complete(self) -> Self:
        if self.env != "production":
            return self
        problems = []
        if self.email_backend != "smtp" or not self.smtp_host:
            problems.append("EMAIL_BACKEND harus smtp dan SMTP_HOST terisi")
        if not self.public_base_url.startswith("https://"):
            problems.append("PUBLIC_BASE_URL harus https")
        if self.buatqris_fee_by != "user" or self.buatqris_test:
            problems.append("BUATQRIS_FEE_BY harus user dan BUATQRIS_TEST false")
        legal = [name for name, value in self if isinstance(value, str) and value.startswith("[")]
        if legal:
            problems.append(f"isian legal belum diisi: {', '.join(legal)}")
        if problems:
            raise ValueError("; ".join(problems))
        return self


@lru_cache
def get_settings() -> Settings:
    return Settings()
