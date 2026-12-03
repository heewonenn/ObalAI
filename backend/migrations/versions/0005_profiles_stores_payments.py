"""Add user profile fields, store types, order delivery/payment fields, and seed categories."""

from alembic import op


revision = "0005_profiles_stores_payments"
down_revision = "0004_price_history"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute(
        """
        ALTER TABLE users
            ADD COLUMN IF NOT EXISTS full_name VARCHAR(160),
            ADD COLUMN IF NOT EXISTS phone VARCHAR(32),
            ADD COLUMN IF NOT EXISTS default_delivery_address TEXT,
            ADD COLUMN IF NOT EXISTS is_active BOOLEAN NOT NULL DEFAULT true
        """
    )

    op.execute(
        """
        ALTER TABLE stores
            ADD COLUMN IF NOT EXISTS store_type VARCHAR(32) NOT NULL DEFAULT 'grocery',
            ADD COLUMN IF NOT EXISTS phone VARCHAR(32),
            ADD COLUMN IF NOT EXISTS working_hours VARCHAR(120)
        """
    )
    op.execute(
        """
        DO $$
        BEGIN
            IF NOT EXISTS (
                SELECT 1 FROM pg_constraint WHERE conname = 'ck_stores_store_type'
            ) THEN
                ALTER TABLE stores
                    ADD CONSTRAINT ck_stores_store_type
                    CHECK (store_type IN ('restaurant', 'cafe', 'bakery', 'supermarket', 'grocery', 'pastry'));
            END IF;
        END $$;
        """
    )
    op.execute(
        "CREATE INDEX IF NOT EXISTS ix_stores_type_city_active ON stores (store_type, city, is_active)"
    )

    op.execute(
        """
        ALTER TABLE orders
            ADD COLUMN IF NOT EXISTS delivery_phone VARCHAR(32),
            ADD COLUMN IF NOT EXISTS delivery_fee NUMERIC(12, 2) NOT NULL DEFAULT 0,
            ADD COLUMN IF NOT EXISTS payment_method VARCHAR(24) NOT NULL DEFAULT 'pay_on_pickup',
            ADD COLUMN IF NOT EXISTS payment_status VARCHAR(24) NOT NULL DEFAULT 'unpaid',
            ADD COLUMN IF NOT EXISTS payment_reference VARCHAR(64),
            ADD COLUMN IF NOT EXISTS paid_at TIMESTAMPTZ
        """
    )
    op.execute(
        """
        DO $$
        BEGIN
            IF NOT EXISTS (
                SELECT 1 FROM pg_constraint WHERE conname = 'ck_orders_delivery_fee_nonnegative'
            ) THEN
                ALTER TABLE orders
                    ADD CONSTRAINT ck_orders_delivery_fee_nonnegative CHECK (delivery_fee >= 0);
            END IF;
            IF NOT EXISTS (
                SELECT 1 FROM pg_constraint WHERE conname = 'ck_orders_payment_method'
            ) THEN
                ALTER TABLE orders
                    ADD CONSTRAINT ck_orders_payment_method
                    CHECK (payment_method IN ('pay_on_pickup', 'card_sandbox', 'kaspi_qr_sandbox'));
            END IF;
            IF NOT EXISTS (
                SELECT 1 FROM pg_constraint WHERE conname = 'ck_orders_payment_status'
            ) THEN
                ALTER TABLE orders
                    ADD CONSTRAINT ck_orders_payment_status
                    CHECK (payment_status IN ('unpaid', 'paid_sandbox', 'paid', 'refunded'));
            END IF;
        END $$;
        """
    )

    op.execute(
        """
        INSERT INTO categories (id, name, slug, is_active) VALUES
            ('10000000-0000-4000-8000-000000000001', 'Мейрамхана тағамдары / Ресторанные блюда', 'restaurant-meals', true),
            ('10000000-0000-4000-8000-000000000002', 'Нан және тоқаштар / Выпечка и хлеб', 'bakery', true),
            ('10000000-0000-4000-8000-000000000003', 'Десерттер мен кофе / Десерты и кофе', 'desserts-coffee', true),
            ('10000000-0000-4000-8000-000000000004', 'Дайын тағамдар / Готовая еда и салаты', 'ready-meals', true),
            ('10000000-0000-4000-8000-000000000005', 'Сүт өнімдері / Молочная продукция', 'dairy', true),
            ('10000000-0000-4000-8000-000000000006', 'Көкөністер мен жемістер / Овощи и фрукты', 'produce', true),
            ('10000000-0000-4000-8000-000000000007', 'Азық-түлік / Бакалея и супермаркет', 'groceries', true),
            ('10000000-0000-4000-8000-000000000008', 'Сюрприз-бокстар / Сюрприз-боксы', 'surprise-boxes', true)
        ON CONFLICT (slug) DO NOTHING
        """
    )


def downgrade() -> None:
    op.execute("ALTER TABLE orders DROP CONSTRAINT IF EXISTS ck_orders_payment_status")
    op.execute("ALTER TABLE orders DROP CONSTRAINT IF EXISTS ck_orders_payment_method")
    op.execute("ALTER TABLE orders DROP CONSTRAINT IF EXISTS ck_orders_delivery_fee_nonnegative")
    op.execute(
        """
        ALTER TABLE orders
            DROP COLUMN IF EXISTS paid_at,
            DROP COLUMN IF EXISTS payment_reference,
            DROP COLUMN IF EXISTS payment_status,
            DROP COLUMN IF EXISTS payment_method,
            DROP COLUMN IF EXISTS delivery_fee,
            DROP COLUMN IF EXISTS delivery_phone
        """
    )
    op.execute("DROP INDEX IF EXISTS ix_stores_type_city_active")
    op.execute("ALTER TABLE stores DROP CONSTRAINT IF EXISTS ck_stores_store_type")
    op.execute(
        """
        ALTER TABLE stores
            DROP COLUMN IF EXISTS working_hours,
            DROP COLUMN IF EXISTS phone,
            DROP COLUMN IF EXISTS store_type
        """
    )
    op.execute(
        """
        ALTER TABLE users
            DROP COLUMN IF EXISTS is_active,
            DROP COLUMN IF EXISTS default_delivery_address,
            DROP COLUMN IF EXISTS phone,
            DROP COLUMN IF EXISTS full_name
        """
    )
