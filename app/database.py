
from sqlalchemy import create_engine, inspect, text
from sqlalchemy.orm import DeclarativeBase, sessionmaker

DATABASE_URL = "sqlite:///./trilingua.db"

engine = create_engine(
    DATABASE_URL,
    connect_args={"check_same_thread": False},
)

SessionLocal = sessionmaker(
    bind=engine,
    autoflush=False,
    autocommit=False,
)


class Base(DeclarativeBase):
    pass


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def create_tables():
    Base.metadata.create_all(bind=engine)

    existing_columns = {
        column["name"]
        for column in inspect(engine).get_columns("tickets")
    }

    migrations = {
        "resolved_at": "DATETIME",
        "language_confidence": (
            "FLOAT NOT NULL DEFAULT 0.0"
        ),
        "category_confidence": (
            "FLOAT NOT NULL DEFAULT 0.0"
        ),
        "urgency_confidence": (
            "FLOAT NOT NULL DEFAULT 0.0"
        ),
        "needs_review": (
            "BOOLEAN NOT NULL DEFAULT 0"
        ),
        "classification_source": (
            "VARCHAR(30) NOT NULL DEFAULT 'ml'"
        ),
    }

    with engine.begin() as connection:
        for column_name, column_definition in migrations.items():
            if column_name not in existing_columns:
                connection.execute(
                    text(
                        f"ALTER TABLE tickets "
                        f"ADD COLUMN {column_name} {column_definition}"
                    )
                )
