"""Create customer and service request tables."""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

revision = "0001_customer_request"
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute("CREATE SEQUENCE customer_id_seq START WITH 10000 INCREMENT BY 1 MINVALUE 10000 MAXVALUE 99999 NO CYCLE")
    op.execute("CREATE SEQUENCE request_id_seq START WITH 10000 INCREMENT BY 1 MINVALUE 10000 MAXVALUE 99999 NO CYCLE")
    op.create_table(
        "customer",
        sa.Column(
            "customer_id",
            sa.Integer(),
            server_default=sa.text("nextval('customer_id_seq'::regclass)"),
            nullable=False,
        ),
        sa.Column("customer_name", sa.Text(), nullable=False),
        sa.Column("customer_details", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.PrimaryKeyConstraint("customer_id"),
    )
    op.create_table(
        "request",
        sa.Column(
            "request_id",
            sa.Integer(),
            server_default=sa.text("nextval('request_id_seq'::regclass)"),
            nullable=False,
        ),
        sa.Column("customer_id", sa.Integer(), nullable=False),
        sa.Column("request_details", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.ForeignKeyConstraint(["customer_id"], ["customer.customer_id"]),
        sa.PrimaryKeyConstraint("request_id"),
    )
    op.create_index("ix_request_customer_id", "request", ["customer_id"])


def downgrade() -> None:
    op.drop_index("ix_request_customer_id", table_name="request")
    op.drop_table("request")
    op.drop_table("customer")
    op.execute("DROP SEQUENCE request_id_seq")
    op.execute("DROP SEQUENCE customer_id_seq")
