import os

from dotenv import load_dotenv
from sqlalchemy import create_engine, text


def main() -> None:
    load_dotenv()
    db_url = os.getenv("DATABASE_URL")
    if not db_url:
        raise SystemExit("DATABASE_URL is not set")

    username = "MAG.H"
    engine = create_engine(db_url)
    with engine.begin() as conn:
        result = conn.execute(
            text("UPDATE sys_user SET role = 1 WHERE username = :username"),
            {"username": username},
        )
        row = conn.execute(
            text("SELECT username, role FROM sys_user WHERE username = :username"),
            {"username": username},
        ).fetchone()

    if not row:
        raise SystemExit(f"User not found: {username}")

    print(f"Updated rows: {result.rowcount}")
    print(f"{row[0]} role={row[1]}")


if __name__ == "__main__":
    main()

