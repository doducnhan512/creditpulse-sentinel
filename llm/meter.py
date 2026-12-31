"""Token and cost meter with a hard budget cap."""
import json
from pathlib import Path


class BudgetExceeded(RuntimeError):
    pass


class Meter:
    def __init__(self, budget_usd, usd_in=0.0, usd_out=0.0, log=None):
        self.budget, self.usd_in, self.usd_out = budget_usd, usd_in, usd_out
        self.log = Path(log) if log else None
        self.tokens_in = self.tokens_out = self.calls = 0
        self.warned = set()

    @property
    def usd(self):
        return self.tokens_in / 1000 * self.usd_in + self.tokens_out / 1000 * self.usd_out

    def check_estimate(self, tin, tout):
        """Reject a call before network I/O when its bounded token allowance exceeds budget."""
        projected = self.usd + tin / 1000 * self.usd_in + tout / 1000 * self.usd_out
        if projected > self.budget:
            raise BudgetExceeded(f"estimated call cost ${projected:.6f} exceeds remaining budget ${max(0, self.budget - self.usd):.6f}")

    def add(self, tin, tout):
        self.tokens_in += tin
        self.tokens_out += tout
        self.calls += 1
        for pct in (50, 80):
            if self.budget and self.usd >= self.budget * pct / 100 and pct not in self.warned:
                self.warned.add(pct)
                print(f"[meter] WARNING: {pct}% of budget used")
        if self.log:
            self.log.parent.mkdir(parents=True, exist_ok=True)
            self.log.write_text(json.dumps(self.summary(), indent=2))
        # Keep a record of actual provider usage even when an imperfect token
        # estimate or provider-side accounting causes the hard cap to be crossed.
        if self.usd > self.budget:
            raise BudgetExceeded(f"actual usage ${self.usd:.6f} exceeded budget ${self.budget:.6f}")

    def summary(self):
        return {"calls": self.calls, "tokens_in": self.tokens_in,
                "tokens_out": self.tokens_out, "usd": round(self.usd, 6), "budget_usd": self.budget}
