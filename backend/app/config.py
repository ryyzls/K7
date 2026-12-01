from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    # Koneksi runtime aplikasi (carisehat_app — least privilege, tanpa fallback SUPERUSER)
    database_url: str = "postgresql+psycopg2://carisehat_app:CHANGE_ME_APP_PASSWORD@localhost:5433/carisehat"
    # Koneksi administratif: migrasi dan seed. Jika tidak diset, fallback ke database_url.
    database_admin_url: str = ""

    fuseki_url: str = "http://localhost:3030/hospital"
    base_uri: str = "http://localhost:8000"          # dasar URI sumber daya (/rs/{id}, dst.)
    onto_ns: str = "http://carisehat.id/ontology/"
    auto_load_rdf: bool = True                        # muat semantic/rdf/* ke Fuseki bila dataset kosong
    rdf_dir: str = "/semantic/rdf"
    frontend_dir: str = "/frontend"
    migrations_dir: str = "/database/migrations"      # folder migrasi SQL (di-mount oleh docker-compose)

    # --- API Keys Eksternal ---
    google_maps_api_key: str = ""   # Google Maps JavaScript API key
    # Optional language processing. No model is assumed to exist on the deployment.
    nara_llm_enabled: bool = False
    nara_llm_provider: str = "ollama"
    nara_llm_model: str = ""
    nara_llm_api_key: str = ""
    nara_llm_base_url: str = "http://localhost:11434/v1"
    nara_llm_timeout: float = 6.0
    nara_llm_max_tokens: int = 900
    nara_llm_response_enabled: bool = False
    booking_access_key: str = ""  # Server-side operator key; never expose in frontend

    # --- Sistem Admin (MSBD) ---
    admin_username: str = "admin"            # akun admin awal (dibuat otomatis bila tabel admin kosong)
    admin_password: str = "admin12345"       # GANTI di .env untuk selain demo lokal
    # Akun demo role 'operator' (booking, kuota kamar, jadwal, reservasi konsultasi)
    demo_operator_enabled: bool = True
    operator_username: str = "operator"
    operator_password: str = "operator12345" # GANTI di .env untuk selain demo lokal
    admin_session_hours: int = 8             # masa berlaku token login admin
    admin_max_failed_logins: int = 5         # percobaan gagal sebelum akun dikunci sementara
    admin_lock_minutes: int = 15
    # Blueprint: Idempotency-Key yang sama -> 409. Default False = replay (kembalikan booking
    # asli) agar retry jaringan di frontend aman. Set True untuk perilaku 409 ketat.
    idempotency_replay_as_409: bool = False

    @property
    def effective_admin_url(self) -> str:
        """URL koneksi administratif (migrasi/seed). Fallback ke database_url."""
        return self.database_admin_url or self.database_url


settings = Settings()
