from pathlib import Path
import json
from datetime import datetime, timezone

class CostTracker:
    def __init__(self):
        self.items = []

    def add(self, stage: str, provider: str, units: float, unit_name: str, unit_cost_usd: float, note: str = ""):
        self.items.append({
            "stage": stage,
            "provider": provider,
            "units": units,
            "unit_name": unit_name,
            "unit_cost_usd": unit_cost_usd,
            "cost_usd": round(units * unit_cost_usd, 6),
            "note": note,
        })

    @property
    def total_usd(self):
        return round(sum(item["cost_usd"] for item in self.items), 6)

    def to_dict(self):
        return {
            "created_at": datetime.now(timezone.utc).isoformat(),
            "currency": "USD",
            "total_usd": self.total_usd,
            "items": self.items,
        }

    def write(self, path: Path):
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(self.to_dict(), indent=2, ensure_ascii=False), encoding="utf-8")
