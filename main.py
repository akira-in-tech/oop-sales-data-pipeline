"""Entry point: builds PipelineConfig and runs SalesPipeline."""

import sys

from src.config import PipelineConfig
from src.pipeline import SalesPipeline


def main() -> int:
    config = PipelineConfig.from_env()

    try:
        summary = SalesPipeline(config).run()
    except Exception as exc:
        print(f"\nPipeline failed: {exc}", file=sys.stderr)
        return 1

    print("\n=== Run summary ===")
    print(f"total_records:     {summary.total_records}")
    print(f"valid_records:     {summary.valid_records}")
    print(f"rejected_records:  {summary.rejected_records}")
    print(f"fact_records:      {summary.fact_records}")
    print(f"rejected_csv_path: {summary.rejected_csv_path}")
    print(f"dry_run:           {summary.dry_run}")
    print(f"database_loaded:   {summary.database_loaded}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
