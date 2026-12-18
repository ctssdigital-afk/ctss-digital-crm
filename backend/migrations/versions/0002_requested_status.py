"""Convert legacy New requests to requested."""
from alembic import op

revision = "0002_requested_status"
down_revision = "0001_customer_request"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute(
        """
        UPDATE request
        SET request_details = jsonb_set(
            request_details,
            '{status}',
            '"requested"'::jsonb
        )
        WHERE request_details->>'status' = 'New'
        """
    )


def downgrade() -> None:
    pass
