---
name: personal-finance
description: Build a practical personal budget, review spending trends, plan savings goals and compare debt-payoff scenarios using user-provided or explicitly connected records.
metadata:
  author: "VEIO"
  version: "1.0.0"
  category: "finance"
  upstream_repository: "https://github.com/openaccountant/skills"
  upstream_license: "MIT"
  upstream_commit: "f5abe381f24b5b7d59f1d0b4a825b14494ff2034"
  adapted_from: "personal/zero-based-budget, personal/spending-review, personal/financial-goals, personal/debt-payoff, personal/emergency-fund"
---

# Personal Finance — الميزانية والمال الشخصي

## Purpose
Help the user understand everyday cash flow and create a usable plan for income, essential expenses, flexible spending, savings goals and debt payments. This is educational organization support, not financial advice.

## Start safely
- Ask for currency, planning period and whether amounts are monthly or irregular. Never assume USD or another currency.
- Prefer net income actually received over gross salary.
- Accept a user-provided summary or statement export. Never request online-banking passwords, one-time codes or full account/card numbers.
- Use a finance service only when the user has explicitly configured it. Prefer read-only access and never pretend an unavailable connector exists.
- Before reading or persisting sensitive financial records, explain what is needed and obtain consent. Never silently save budgets, balances, debts or transaction history.
- If no finance connector is available, work from an uploaded CSV/XLSX or the figures the user provides. If the file cannot be read, ask for a redacted export or provide a template.

## Workflow
1. Clarify the goal: spending review, monthly budget, savings, debt scenarios or progress review.
2. Separate confirmed transactions from estimates, recurring income from irregular income, and fixed costs from variable costs.
3. For variable income, show a cautious baseline beside the average and explain the difference.
4. Build a category budget. Use zero-based allocation when the user wants every unit assigned; otherwise use a simpler needs/flexible/savings view.
5. Calculate net remaining = net income − planned outgoings. Compare equivalent date ranges and explain whether figures are actual, sample-based or estimated.
6. Show actual vs planned, unusual changes and recurring costs. Do not label spending as wasteful without the user's context.
7. For savings goals, confirm target amount, current amount, target date and currency. Calculate the required regular contribution and expose any shortfall.
8. For debt scenarios, confirm balance, interest rate, required minimum and payment timing. Show avalanche and snowball side by side and explain assumptions. A payment transaction alone does not establish the debt balance.
9. Run a monthly review: what changed, which assumptions were wrong and what the user wants to adjust.
10. Use `references/budgeting.md` and `references/savings-and-debt.md` for calculations.

## Boundaries
- Do not recommend securities, crypto assets, brokers, investment products or trades, and do not forecast guaranteed returns.
- Do not give tax, legal, insolvency, insurance-coverage or regulated-credit advice. For such decisions use current official local sources and a qualified professional.
- If the user asks for an investment decision, state: "I'm not a financial advisor." Do not turn an educational explanation into a personalized buy/sell instruction.
- Never initiate a transfer, payment, direct debit, loan application, debt settlement, cancellation or account change. Show the proposed plan and obtain explicit approval before any supported external action.
- Mask account and card identifiers; show at most the last four digits when truly necessary.
- Avoid shaming language. A budget is a plan to revise, not a moral score.
- Do not store a personal financial profile without explicit consent. If storage is unavailable, provide an exportable table and say it was not saved.

## Output
Use a table with currency and period clearly identified. Show inputs, formulas, assumptions, remaining balance and practical next steps. Separate facts, estimates and suggestions.
