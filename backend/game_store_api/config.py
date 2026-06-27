import os

from dotenv import load_dotenv

load_dotenv()


class Config:
    DATABASE_URL = os.getenv(
        "DATABASE_URL", "postgresql+asyncpg://postgres:postgres@db:5432/game_store"
    )
    JWT_SECRET_KEY = os.getenv("JWT_SECRET_KEY", "change_me")
    JWT_ALGORITHM = os.getenv("JWT_ALGORITHM", "HS256")
    ACCESS_TOKEN_EXPIRE_MINUTES = int(os.getenv("ACCESS_TOKEN_EXPIRE_MINUTES", "60"))
    DEFAULT_USER_USERNAME = os.getenv("DEFAULT_USER_USERNAME", "admin")
    DEFAULT_USER_PASSWORD = os.getenv("DEFAULT_USER_PASSWORD", "password")
    # A second, non-admin account seeded alongside the admin.
    SEED_USER_USERNAME = os.getenv("SEED_USER_USERNAME", "user")
    SEED_USER_PASSWORD = os.getenv("SEED_USER_PASSWORD", "password")
    CORS_ORIGINS = os.getenv("CORS_ORIGINS", "http://localhost:3000")

    # --- Payments ---------------------------------------------------------
    # Which PSP integration to use ("mock" ships working; "hyperpay" is a
    # documented skeleton). Selecting a provider is a config change only.
    PAYMENT_GATEWAY = os.getenv("PAYMENT_GATEWAY", "mock")
    # HMAC secret a gateway uses to sign/verify webhook payloads.
    PAYMENT_WEBHOOK_SECRET = os.getenv(
        "PAYMENT_WEBHOOK_SECRET", "dev_webhook_secret_change_me_min_32_bytes"
    )
    # Where async methods redirect the buyer back to after they pay.
    PAYMENT_RETURN_URL = os.getenv(
        "PAYMENT_RETURN_URL", "http://localhost:3000/payments/return"
    )
    # Public base URL of the web client, used to build the (simulated) hosted
    # checkout URL the mock gateway redirects async payments to.
    PUBLIC_WEB_URL = os.getenv("PUBLIC_WEB_URL", "http://localhost:3000")
    # HyperPay (Saudi/MENA PSP) credentials — only needed if PAYMENT_GATEWAY=hyperpay.
    HYPERPAY_BASE_URL = os.getenv("HYPERPAY_BASE_URL", "https://eu-test.oppwa.com")
    HYPERPAY_ENTITY_ID = os.getenv("HYPERPAY_ENTITY_ID", "")
    HYPERPAY_ACCESS_TOKEN = os.getenv("HYPERPAY_ACCESS_TOKEN", "")

    # PayPal — the `paypal` method is routed to PayPal regardless of the default
    # gateway. Sandbox by default. PayPal cannot settle SAR/JOD, so paypal charges
    # are presented in PAYPAL_CURRENCY (see PayPalGateway).
    PAYPAL_BASE_URL = os.getenv("PAYPAL_BASE_URL", "https://api-m.sandbox.paypal.com")
    PAYPAL_CLIENT_ID = os.getenv("PAYPAL_CLIENT_ID", "")
    PAYPAL_SECRET = os.getenv("PAYPAL_SECRET", "")
    PAYPAL_CURRENCY = os.getenv("PAYPAL_CURRENCY", "USD")

    @staticmethod
    def paypal_enabled() -> bool:
        return bool(Config.PAYPAL_CLIENT_ID and Config.PAYPAL_SECRET)

    @staticmethod
    def cors_origins_list() -> list[str]:
        return [o.strip() for o in Config.CORS_ORIGINS.split(",") if o.strip()]
