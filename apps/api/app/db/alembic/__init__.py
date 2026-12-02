"""Dummy script-wrapper — real commands go through `alembic` CLI."""

def main():
    print("formnexa-db: use 'alembic' CLI directly")
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
