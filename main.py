'''Agent FinOps demo: org-level budget guard for multi-agent LLM automation.'''
from dataclasses import dataclass
from typing import Dict

PRICE_PER_1K = {'gpt-6.3-astra': 0.012, 'claude-opus-5': 0.015, 'gemini-4-pro': 0.007}


@dataclass
class Agent:
    name: str
    team: str
    cap_usd: float
    spent: float = 0.0


class BudgetGuard:
    def __init__(self, org_cap_usd: float, agents: Dict[str, Agent]):
        self.org_cap_usd = org_cap_usd
        self.agents = agents
        self.ledger = []

    @property
    def org_spent(self) -> float:
        return round(sum(a.spent for a in self.agents.values()), 6)

    def charge(self, agent_name: str, model: str, tokens: int) -> bool:
        agent = self.agents[agent_name]
        cost = tokens / 1000 * PRICE_PER_1K[model]
        if agent.spent + cost > agent.cap_usd:
            self.ledger.append((agent_name, model, cost, 'DENIED:agent-cap'))
            return False
        if self.org_spent + cost > self.org_cap_usd:
            self.ledger.append((agent_name, model, cost, 'DENIED:org-cap'))
            return False
        agent.spent += cost
        self.ledger.append((agent_name, model, cost, 'OK'))
        return True

    def report(self) -> str:
        lines = [f'ORG BUDGET: ${self.org_spent:.4f} / ${self.org_cap_usd:.2f}']
        for a in self.agents.values():
            pct = 100 * a.spent / a.cap_usd
            lines.append(f'  {a.team}/{a.name}: ${a.spent:.4f} / ${a.cap_usd:.2f} ({pct:.0f}%)')
        return '\n'.join(lines)


if __name__ == '__main__':
    guard = BudgetGuard(1.00, {
        'researcher': Agent('researcher', 'growth', 0.30),
        'copywriter': Agent('copywriter', 'growth', 0.30),
        'analyst': Agent('analyst', 'finops', 0.50),
    })
    calls = [
        ('researcher', 'gpt-6.3-astra', 40_000),
        ('copywriter', 'gemini-4-pro', 25_000),
        ('analyst', 'claude-opus-5', 60_000),
        ('researcher', 'gpt-6.3-astra', 80_000),  # exceeds per-agent cap
    ]
    for name, model, tokens in calls:
        ok = guard.charge(name, model, tokens)
        print(('OK  ' if ok else 'DENY'), f'{name:<11} {model:<15} {tokens:>7,} tok')
    print()
    print(guard.report())
