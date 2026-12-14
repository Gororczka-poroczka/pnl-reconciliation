# 🔍 Trade & P&L Reconciliation: backtest vs. exchange

![tests](https://github.com/Gororczka-poroczka/pnl-reconciliation/actions/workflows/tests.yml/badge.svg)
![Python](https://img.shields.io/badge/Python-3.10+-3776AB?logo=python&logoColor=white)
![pandas](https://img.shields.io/badge/pandas-150458?logo=pandas&logoColor=white)
![Excel report](https://img.shields.io/badge/output-Excel%20report-217346?logo=microsoftexcel&logoColor=white)

> A backtest says a strategy made money. The exchange statement says something else.
> This tool finds **which orders** are different, **why**, and **how much each reason costs**.

I built it while running automated strategies live: simulated and real results
were different, and I needed to know if the reason was the strategy or the execution.

---

## 📊 Results at a glance

<table>
<tr>
<td align="center"><b>403</b><br>orders checked</td>
<td align="center"><b>46</b><br>problems found</td>
<td align="center"><b>5 / 5</b><br>problem types caught</td>
<td align="center"><b>0.00</b><br>unexplained difference</td>
</tr>
</table>

![Problems found](images/status_counts.png)

---

## ⚙️ How it works

```mermaid
flowchart LR
    A[📄 Backtest orders<br>simulated_trades.csv] --> C{Match on<br>order_id}
    B[🏦 Exchange fills<br>exchange_fills.csv] --> P[Combine partial fills<br>VWAP price, total qty, fees] --> C
    C --> D[Give every order<br>one status]
    D --> E[Split the money difference<br>slippage + quantity + fees]
    E --> F[📗 Excel report<br>Summary · Exceptions · Positions]
```

### Every order gets exactly one status

| Status | What happened | Typical reason |
|---|---|---|
| ✅ `MATCHED` | Same quantity, small slippage, correct fee | Normal trade |
| ❌ `MISSING_ON_EXCHANGE` | Backtest traded, exchange has nothing | Order rejected or never sent |
| ⚠️ `UNEXPECTED_FILL` | Exchange has a trade the strategy never placed | Manual trade, second bot running |
| ⚠️ `PARTIAL_FILL` | Filled quantity ≠ planned quantity | Not enough liquidity |
| 🔴 `HIGH_SLIPPAGE` | Real price much worse than simulated | Market moved, thin order book |
| 🔴 `FEE_MISMATCH` | Fee differs from expected rate | Wrong fee tier, discount switched off |

---

## 💸 Where the money went

The difference between "real" and "simulated" cash for every order is split into three parts.
The three parts **always add up exactly** to the total (a test checks this):

| Part | Formula | Meaning |
|---|---|---|
| **Price effect** | `-sign × real_qty × (real_price − sim_price)` | slippage |
| **Quantity effect** | `-sign × (real_qty − sim_qty) × sim_price` | missing or partial fills |
| **Fee effect** | `−(real_fee − sim_fee)` | fee differences |

`sign` = +1 for BUY, −1 for SELL (buying spends cash).

![Cash difference by problem type](images/pnl_by_status.png)

**How to read it:**
- 🟥 **Partial fills** and **unexpected fills** make the biggest cash differences. They are *quantity* problems,
  so they also appear as **position breaks** (the bot thinks it holds X, but really holds Y).
  These go to an operations follow-up first.
- 🟦 **Missing orders** look like a "gain" in cash, but only because the money was never spent.
  The position the strategy expected simply does not exist.

### The hidden cost of execution

![Execution cost](images/execution_cost.png)

Even orders without big problems lose money on **slippage**: the backtest assumed it could
trade at the exact price, and the real market did not allow that. Over one month this was
**−417 USDT**, which is a realistic cost that should be added to the backtest.

### Slippage: normal vs. too high

![Slippage per order](images/slippage.png)

Most orders are within a few basis points. The **15 red orders** are clear outliers,
and this is the list to check first.

---

## 🚀 Run it

```bash
pip install -r requirements.txt
python generate_data.py     # sample data with known problems -> data/
python main.py              # console summary + reconciliation_report.xlsx
python make_charts.py       # charts -> images/
python -m pytest -q         # 9 tests
```

Options: `--slippage-bps 10` (limit for slippage), `--fee-tolerance 0.05` (5% fee difference allowed).

<details>
<summary><b>Console output example</b></summary>

```
P&L difference (real - simulated), USDT, by status:

                     orders  total_diff  price_effect  qty_effect  fee_effect
FEE_MISMATCH            8.0      -29.97         -6.17        0.00      -23.80
HIGH_SLIPPAGE          15.0     -181.30       -181.23       -0.00       -0.07
MATCHED               357.0     -226.45       -226.41        0.00       -0.04
MISSING_ON_EXCHANGE     8.0     1982.21          0.00     1964.96       17.25
PARTIAL_FILL           12.0    -7824.05         -2.89    -7833.09       11.93
UNEXPECTED_FILL         3.0    -2259.76          0.00    -2257.50       -2.26
TOTAL                 403.0    -8539.32       -416.70    -8125.64        3.01

46 exceptions out of 403 orders
```
</details>

<details>
<summary><b>Input file format</b></summary>

| File | Columns |
|---|---|
| `simulated_trades.csv` | `order_id, timestamp, symbol, side, qty, price, fee` |
| `exchange_fills.csv` | `order_id, fill_id, timestamp, symbol, side, qty, price, fee` |

Most exchange APIs can export these columns directly (for example Binance `myTrades`).
</details>

---

## 🧪 Tests

The data generator adds each type of problem to known orders, so the correct answer is known.

| Test | What it checks |
|---|---|
| `test_finds_all_problems` (×5) | every added problem is found **and nothing else is flagged** |
| `test_effects_add_up_to_total` | price + quantity + fee effects = total difference |
| `test_summary_total` | the summary covers every order |
| `test_vwap_of_partial_fills` | partial fills are averaged by volume |
| `test_sell_below_sim_price_is_a_loss` | the sign is correct for SELL orders |

## 📁 Files

```
generate_data.py   creates sample data with known problems
reconcile.py       matching, statuses, P&L split, position breaks
main.py            command line + Excel report
make_charts.py     charts for this README
tests/             pytest tests
```

**Stack:** Python · pandas · matplotlib · openpyxl · pytest
