from app.db.session import engine
from app.db.base import Base

# Import models to ensure they are registered on Base.metadata
# Add any new model modules here so their tables are discovered
from app.api.v1.modules.auth import models as auth_models  # noqa: F401
from app.api.v1.modules.websiteAnalyzer import models as analyzer_models  # noqa: F401


def create_all_tables() -> None:
    """Create all tables defined on SQLAlchemy models if they do not exist."""
    Base.metadata.create_all(bind=engine)


if __name__ == "__main__":
    create_all_tables()
    print("Database tables ensured (created if missing).")



