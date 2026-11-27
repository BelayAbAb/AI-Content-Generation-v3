"""Create AI Film Studio baseline schema including pipeline runs."""
from alembic import op
from app.database import Base
import app.models  # noqa
revision="0001_initial_schema"
down_revision=None
branch_labels=None
depends_on=None
def upgrade():
    # Metadata-driven baseline migration; safe for a fresh database.
    Base.metadata.create_all(bind=op.get_bind())
def downgrade():
    Base.metadata.drop_all(bind=op.get_bind())
