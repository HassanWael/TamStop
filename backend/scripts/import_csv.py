from __future__ import annotations

import argparse
import asyncio
import csv
import logging
import os
import sys
from decimal import Decimal, InvalidOperation
from typing import Any

# Allow `python scripts/import_csv.py <path>` to resolve the `game_store_api` package regardless of cwd.
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from game_store_api.domain.entities.product import Location, Product  # noqa: E402
from game_store_api.infrastructure.repo.product_repo import ProductRepo  # noqa: E402
from game_store_api.infrastructure.unit_of_work import unit_of_work  # noqa: E402

logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")
logger = logging.getLogger("import_csv")

_VALID_LOCATIONS = {location.value for location in Location}


def _parse_row(row: dict[str, str], line_no: int) -> dict[str, Any] | None:
    """Validate one CSV row, returning product fields or None (skip) with a logged reason."""
    try:
        product_id = int(row["id"])
    except (KeyError, TypeError, ValueError):
        logger.warning("line %d: invalid or missing id; skipping", line_no)
        return None

    title = (row.get("title") or "").strip()
    description = (row.get("description") or "").strip()
    if not title or not description:
        logger.warning("line %d: missing title or description; skipping", line_no)
        return None

    try:
        price = Decimal(row["price"])
    except (KeyError, TypeError, InvalidOperation):
        logger.warning("line %d: invalid price %r; skipping", line_no, row.get("price"))
        return None
    if price < 0:
        logger.warning("line %d: negative price; skipping", line_no)
        return None

    location = (row.get("location") or "").strip()
    if location not in _VALID_LOCATIONS:
        logger.warning("line %d: invalid location %r; skipping", line_no, location)
        return None

    return {
        "id": product_id,
        "title": title,
        "description": description,
        "price": price,
        "location": Location(location),
    }


async def import_csv(path: str) -> None:
    repo = ProductRepo()
    inserted = updated = skipped = 0
    async with unit_of_work() as connection:
        with open(path, newline="", encoding="utf-8") as handle:
            # start=2: header is line 1, so the first data row is line 2.
            for line_no, row in enumerate(csv.DictReader(handle), start=2):
                parsed = _parse_row(row, line_no)
                if parsed is None:
                    skipped += 1
                    continue
                if await repo.fetch(parsed["id"], connection=connection) is None:
                    await repo.insert(Product(**parsed), connection=connection)
                    inserted += 1
                else:
                    values = {k: v for k, v in parsed.items() if k != "id"}
                    await repo.update(parsed["id"], values, connection=connection)
                    updated += 1
    logger.info("done: %d inserted, %d updated, %d skipped", inserted, updated, skipped)


def main() -> None:
    parser = argparse.ArgumentParser(description="Import products from a CSV file.")
    parser.add_argument("path", help="Path to the CSV file")
    args = parser.parse_args()
    asyncio.run(import_csv(args.path))


if __name__ == "__main__":
    main()
