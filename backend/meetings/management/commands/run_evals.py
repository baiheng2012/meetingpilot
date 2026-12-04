"""
评测命令:对数据集里的每份转写运行提取,与标准答案比较并打分。
用法:
    python manage.py run_evals                      # 用当前 AI_PROVIDER
    python manage.py run_evals --provider mock
    python manage.py run_evals --provider anthropic # 会花钱,先确认 .env 配好
不写数据库,只调用提取函数。
"""
import json
from datetime import date
from pathlib import Path

from django.conf import settings
from django.core.management.base import BaseCommand

from meetings.ai.extraction import extract_meeting_insights

DATASET_PATH = Path(__file__).resolve().parents[2] / "evals" / "dataset.json"


def _matches(text: str, keywords: list[str]) -> bool:
    """文本包含全部关键词(忽略大小写)则视为命中。"""
    lowered = text.lower()
    return all(keyword.lower() in lowered for keyword in keywords)


def _score_items(predicted: list[str], gold: list[dict]) -> tuple[int, set[int]]:
    """
    返回 (命中的预测条数, 被覆盖的标准答案下标集合)。
    precision 用前者,recall 用后者。
    """
    covered: set[int] = set()
    correct_predictions = 0
    for text in predicted:
        hit = next((i for i, g in enumerate(gold) if _matches(text, g["keywords"])), None)
        if hit is not None:
            correct_predictions += 1
            covered.add(hit)
    return correct_predictions, covered


def _ratio(numerator: int, denominator: int) -> float:
    """分母为 0 时返回 1.0:没有需要召回/预测的东西,视为满分。"""
    return numerator / denominator if denominator else 1.0


class Command(BaseCommand):
    help = "Run extraction evals against the labeled dataset."

    def add_arguments(self, parser):
        parser.add_argument("--provider", choices=["mock", "anthropic"], default=None)

    def handle(self, *args, **options):
        if options["provider"]:
            settings.AI_PROVIDER = options["provider"]
        self.stdout.write(f"Provider: {settings.AI_PROVIDER}")

        cases = json.loads(DATASET_PATH.read_text(encoding="utf-8"))

        totals = {"pred_dec": 0, "ok_dec": 0, "gold_dec": 0, "hit_dec": 0,
                  "pred_act": 0, "ok_act": 0, "gold_act": 0, "hit_act": 0,
                  "assignee_ok": 0, "date_ok": 0, "matched_gold_act": 0}

        for case in cases:
            result = extract_meeting_insights(
                case["transcript"], date.fromisoformat(case["reference_date"])
            )
            gold_dec, gold_act = case["gold_decisions"], case["gold_action_items"]

            # ---- 决策 ----
            ok_dec, covered_dec = _score_items(result.decisions, gold_dec)
            totals["pred_dec"] += len(result.decisions)
            totals["ok_dec"] += ok_dec
            totals["gold_dec"] += len(gold_dec)
            totals["hit_dec"] += len(covered_dec)

            # ---- 待办 ----
            descriptions = [item.description for item in result.action_items]
            ok_act, covered_act = _score_items(descriptions, gold_act)
            totals["pred_act"] += len(descriptions)
            totals["ok_act"] += ok_act
            totals["gold_act"] += len(gold_act)
            totals["hit_act"] += len(covered_act)

            # ---- 负责人和日期:只在"待办被正确找到"的前提下比较 ----
            for gold_index in covered_act:
                gold = gold_act[gold_index]
                predicted = next(
                    item for item in result.action_items
                    if _matches(item.description, gold["keywords"])
                )
                totals["matched_gold_act"] += 1
                if (predicted.assignee or None) == gold["assignee"]:
                    totals["assignee_ok"] += 1
                predicted_date = predicted.due_date.isoformat() if predicted.due_date else None
                if predicted_date == gold["due_date"]:
                    totals["date_ok"] += 1

            self.stdout.write(
                f"  {case['name']}: decisions {len(result.decisions)} "
                f"(gold {len(gold_dec)}), action items {len(descriptions)} (gold {len(gold_act)})"
            )

        t = totals
        self.stdout.write("\nResults")
        self.stdout.write(f"  Decision recall:      {_ratio(t['hit_dec'], t['gold_dec']):.2f}")
        self.stdout.write(f"  Decision precision:   {_ratio(t['ok_dec'], t['pred_dec']):.2f}")
        self.stdout.write(f"  Action item recall:   {_ratio(t['hit_act'], t['gold_act']):.2f}")
        self.stdout.write(f"  Action item precision:{_ratio(t['ok_act'], t['pred_act']):.2f}")
        self.stdout.write(f"  Assignee accuracy:    {_ratio(t['assignee_ok'], t['matched_gold_act']):.2f}")
        self.stdout.write(f"  Due date accuracy:    {_ratio(t['date_ok'], t['matched_gold_act']):.2f}")
