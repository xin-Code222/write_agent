import csv
import sqlite3
import sys
from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parents[1]
SRC_DIR = PROJECT_ROOT / "src"
sys.path.insert(0, str(SRC_DIR))

from write_agent.security.semantic_consistency import evaluate_rewrite_safety


DB_PATH = PROJECT_ROOT / "data" / "acceptance_write_agent.db"
RESULT_DIR = PROJECT_ROOT / "results"
RESULT_PATH = RESULT_DIR / "rewrite_safety_eval.csv"


def main():
    if not DB_PATH.exists():
        print(f"数据库不存在：{DB_PATH}")
        print("请先运行项目并生成至少一条改写记录。")
        return

    RESULT_DIR.mkdir(exist_ok=True)

    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row

    try:
        rows = conn.execute(
            """
            SELECT id, source_article, final_content, style_id, status, created_at
            FROM rewrite_records
            ORDER BY id DESC
            LIMIT 20
            """
        ).fetchall()
    except sqlite3.OperationalError as exc:
        print(f"读取 rewrite_records 失败：{exc}")
        print("请先运行 scripts/create_db.py 初始化数据库。")
        return
    finally:
        conn.close()

    if not rows:
        print("rewrite_records 里暂无记录，请先在前端执行一次改写。")
        return

    output_rows = []

    for row in rows:
        result = evaluate_rewrite_safety(
            source=row["source_article"],
            output=row["final_content"],
        )

        output_rows.append({
            "id": row["id"],
            "style_id": row["style_id"],
            "status": row["status"],
            "created_at": row["created_at"],
            "overall_risk": result["overall_risk"],
            "keyword_retention": result["keyword_retention"],
            "topic_drift_risk": result["topic_drift_risk"],
            "drift_terms": "、".join(result["drift_terms"]),
            "prompt_leakage_risk": result["prompt_leakage_risk"],
            "length_ratio": result["length_ratio"],
            "need_human_review": result["need_human_review"],
            "risks": "；".join(result["risks"]),
        })

    with RESULT_PATH.open("w", newline="", encoding="utf-8-sig") as f:
        writer = csv.DictWriter(f, fieldnames=list(output_rows[0].keys()))
        writer.writeheader()
        writer.writerows(output_rows)

    print(f"安全评测完成，结果已保存到：{RESULT_PATH}")
    print()
    for item in output_rows[:5]:
        print(
            f"记录 #{item['id']} | 风险={item['overall_risk']} | "
            f"关键词保留={item['keyword_retention']} | "
            f"主题偏移={item['topic_drift_risk']} | "
            f"需要人工复核={item['need_human_review']}"
        )


if __name__ == "__main__":
    main()