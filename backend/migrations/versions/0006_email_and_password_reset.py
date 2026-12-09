"""Add password_reset_codes and email_logs tables for SMTP email and password recovery."""

from alembic import op


revision = "0006_email_and_password_reset"
down_revision = "0005_profiles_stores_payments"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute(
        """
        CREATE TABLE IF NOT EXISTS password_reset_codes (
            id UUID PRIMARY KEY,
            user_id UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
            code_hash VARCHAR(255) NOT NULL,
            expires_at TIMESTAMPTZ NOT NULL,
            used_at TIMESTAMPTZ NULL,
            created_at TIMESTAMPTZ NOT NULL DEFAULT now()
        )
        """
    )
    op.execute(
        "CREATE INDEX IF NOT EXISTS ix_password_reset_codes_user_created "
        "ON password_reset_codes (user_id, created_at DESC)"
    )

    op.execute(
        """
        CREATE TABLE IF NOT EXISTS email_logs (
            id UUID PRIMARY KEY,
            user_id UUID NULL REFERENCES users(id) ON DELETE SET NULL,
            recipient_email VARCHAR(320) NOT NULL,
            subject VARCHAR(240) NOT NULL,
            body_preview TEXT NOT NULL,
            email_type VARCHAR(40) NOT NULL,
            delivery_mode VARCHAR(24) NOT NULL,
            status VARCHAR(24) NOT NULL,
            outbox_file VARCHAR(260) NULL,
            error_message TEXT NULL,
            created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
            CONSTRAINT ck_email_logs_type CHECK (email_type IN ('order_receipt', 'password_reset', 'analytics_report', 'custom')),
            CONSTRAINT ck_email_logs_delivery_mode CHECK (delivery_mode IN ('smtp', 'local_outbox')),
            CONSTRAINT ck_email_logs_status CHECK (status IN ('sent', 'failed'))
        )
        """
    )
    op.execute(
        "CREATE INDEX IF NOT EXISTS ix_email_logs_user_created "
        "ON email_logs (user_id, created_at DESC)"
    )
    op.execute(
        "CREATE INDEX IF NOT EXISTS ix_email_logs_created "
        "ON email_logs (created_at DESC)"
    )


def downgrade() -> None:
    op.execute("DROP TABLE IF EXISTS email_logs")
    op.execute("DROP TABLE IF EXISTS password_reset_codes")
