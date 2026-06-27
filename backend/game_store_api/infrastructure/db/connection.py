from sqlalchemy import (
    Column,
    DateTime,
    Enum,
    ForeignKey,
    Integer,
    MetaData,
    Numeric,
    String,
    Table,
    Text,
    UniqueConstraint,
    func,
)
from sqlalchemy.ext.asyncio import create_async_engine

from game_store_api.config import Config
from game_store_api.domain.entities.payment import (
    Currency,
    PaymentMethod,
    PaymentStatus,
)
from game_store_api.domain.entities.product import Location
from game_store_api.domain.entities.user import Role

metadata = MetaData()

# Shared enum type instances. Reusing one instance per Postgres enum type means
# create_all / migrations emit a single CREATE TYPE even when (like `currency`)
# the type is referenced from more than one table. `values_callable` stores the
# enum *value* ("pending", "mada") rather than the member name, keeping the DB
# type aligned with both the API representation and the Alembic migration.
_values = lambda enum: [member.value for member in enum]  # noqa: E731
role_type = Enum(Role, name="user_role", metadata=metadata, values_callable=_values)
currency_type = Enum(
    Currency, name="currency", metadata=metadata, values_callable=_values
)
payment_method_type = Enum(
    PaymentMethod, name="payment_method", metadata=metadata, values_callable=_values
)
payment_status_type = Enum(
    PaymentStatus, name="payment_status", metadata=metadata, values_callable=_values
)

products_table = Table(
    "products",
    metadata,
    # autoincrement disabled: ids come from the source CSV, not the database.
    Column("id", Integer, primary_key=True, autoincrement=False),
    Column("title", String(255), nullable=False),
    Column("description", Text, nullable=False),
    Column("price", Numeric(10, 2), nullable=False),
    Column("location", Enum(Location, name="location"), nullable=False),
    Column("created_at", DateTime(timezone=True), server_default=func.now(), nullable=False),
)

users_table = Table(
    "users",
    metadata,
    Column("id", Integer, primary_key=True, autoincrement=True),
    Column("username", String(255), unique=True, nullable=False),
    Column("password_hash", String(255), nullable=False),
    Column("role", role_type, nullable=False, server_default=Role.USER.value),
    Column("created_at", DateTime(timezone=True), server_default=func.now(), nullable=False),
)

orders_table = Table(
    "orders",
    metadata,
    Column("id", Integer, primary_key=True, autoincrement=True),
    Column("user_id", Integer, ForeignKey("users.id"), nullable=False),
    Column("product_id", Integer, ForeignKey("products.id"), nullable=False),
    Column("price", Numeric(10, 2), nullable=False),
    # Settlement currency, snapshotted from the product's region at purchase time.
    # Nullable so pre-payments orders (and the legacy direct-order path) still work.
    Column("currency", currency_type, nullable=True),
    Column("created_at", DateTime(timezone=True), server_default=func.now(), nullable=False),
)

# A payment is the money-movement record that backs an order. It carries the
# chosen method/currency, the gateway's reference, the lifecycle status, and the
# idempotency key that makes "create payment" safe to retry.
payments_table = Table(
    "payments",
    metadata,
    Column("id", Integer, primary_key=True, autoincrement=True),
    Column("user_id", Integer, ForeignKey("users.id"), nullable=False),
    Column("product_id", Integer, ForeignKey("products.id"), nullable=False),
    Column("amount", Numeric(10, 2), nullable=False),
    Column("currency", currency_type, nullable=False),
    Column("method", payment_method_type, nullable=False),
    Column("status", payment_status_type, nullable=False),
    Column("provider", String(50), nullable=False),
    Column("provider_ref", String(255), nullable=True),
    Column("idempotency_key", String(255), nullable=True),
    Column("order_id", Integer, ForeignKey("orders.id"), nullable=True),
    Column("next_action_url", Text, nullable=True),
    Column("failure_reason", Text, nullable=True),
    Column("created_at", DateTime(timezone=True), server_default=func.now(), nullable=False),
    Column(
        "updated_at",
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
        nullable=False,
    ),
    # Replaying a request with the same key must return the original payment, so
    # the key is unique. Scoped per user to avoid cross-tenant collisions.
    UniqueConstraint("user_id", "idempotency_key", name="uq_payments_user_idem"),
)

# Append-only audit trail: one row per lifecycle transition, the backbone of
# reconciliation, dispute handling and finance reporting.
payment_events_table = Table(
    "payment_events",
    metadata,
    Column("id", Integer, primary_key=True, autoincrement=True),
    Column("payment_id", Integer, ForeignKey("payments.id"), nullable=False),
    Column("event_type", String(50), nullable=False),
    Column("from_status", String(50), nullable=True),
    Column("to_status", String(50), nullable=True),
    Column("detail", Text, nullable=True),
    Column("created_at", DateTime(timezone=True), server_default=func.now(), nullable=False),
)

# Module-level engine. The unit-of-work reads it via `connection.engine` so tests can
# swap in a test-database engine before requests are served.
engine = create_async_engine(Config.DATABASE_URL, pool_pre_ping=True)
