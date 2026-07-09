"""
Convenience entrypoint that runs both demo steps in order:
    1. Generate demo PDFs/CSVs into data/
    2. Seed the PostgreSQL database with realistic relational data

Run with:
    python -m app.utils.seed_data
After this, run ingestion separately:
    python -m app.ingestion.ingest_all
"""
from app.utils.generate_demo_files import generate_all
from app.utils.seed_database import seed_database


def main() -> None:
    generate_all()
    seed_database()


if __name__ == "__main__":
    main()
