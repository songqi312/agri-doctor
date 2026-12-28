"""初始化数据库并写入种子数据（病害知识库 + 农资价格）。

用法：在项目根目录执行  python scripts/init_data.py
表已存在且已有数据时不会重复写入。
"""

import csv
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "app"))

from database import SessionLocal, init_db  # noqa: E402
from models import AgriPrice, Knowledge  # noqa: E402


def seed() -> None:
    init_db()

    with SessionLocal() as session:
        # 病害知识库
        if session.query(Knowledge).count() == 0:
            knowledge = json.loads(
                (ROOT / "data" / "knowledge.json").read_text(encoding="utf-8")
            )
            for row in knowledge:
                session.add(Knowledge(**row))
            session.commit()
            print(f"已写入病害知识库 {len(knowledge)} 条。")
        else:
            print("知识库已有数据，跳过。")

        # 农资价格
        if session.query(AgriPrice).count() == 0:
            prices_path = ROOT / "data" / "agri_prices.csv"
            with prices_path.open(encoding="utf-8") as f:
                rows = list(csv.DictReader(f))
            for row in rows:
                row["price"] = float(row["price"])
                session.add(AgriPrice(**row))
            session.commit()
            print(f"已写入农资价格 {len(rows)} 条。")
        else:
            print("农资价格已有数据，跳过。")


if __name__ == "__main__":
    seed()
