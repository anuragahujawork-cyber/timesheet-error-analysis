"""Generates a FAKE timesheet dataset for portfolio use. No real data."""
import numpy as np, pandas as pd
rng = np.random.default_rng(42)

N_WORKERS, N_WEEKS = 250, 22
clients = ["Client_A", "Client_B", "Client_C", "Client_D", "Client_E", "Client_F"]
client_w = [0.28, 0.22, 0.18, 0.14, 0.10, 0.08]
approvers = {c: [f"Approver_{c[-1]}{i}" for i in (1, 2, 3)] for c in clients}

workers = pd.DataFrame({
    "worker_id": [f"W{1000+i}" for i in range(N_WORKERS)],
    "client": rng.choice(clients, N_WORKERS, p=client_w),
    "pay_rate": rng.integers(15, 45, N_WORKERS),
})
workers["bill_rate"] = (workers.pay_rate * rng.uniform(1.25, 1.5, N_WORKERS)).round(2)

weeks = pd.date_range("2026-01-02", periods=N_WEEKS, freq="W-FRI")
rows = []
for _, w in workers.iterrows():
    for wk in weeks:
        if rng.random() < 0.18:      # not every worker works every week
            continue
        reg = 40 if rng.random() < 0.8 else int(rng.choice([8, 16, 24, 32, 36]))
        ot = int(rng.choice([0, 2, 4, 6, 8, 12], p=[.62, .12, .1, .08, .05, .03])) if reg == 40 else 0
        submitted = wk + pd.Timedelta(days=int(rng.choice([0, 1, 2, 3, 4], p=[.45, .25, .15, .1, .05])))
        r = rng.random()
        status, reason, approved = "Approved", None, None
        if r < 0.115:
            status = "Rejected"
            reason = rng.choice(["Missing/zero hours", "Late submission", "Duplicate entry"], p=[.72, .17, .11])
            if reason == "Missing/zero hours":
                reg = 0; ot = 0
        elif r < 0.17:
            status = "Pending"
        if status == "Approved":
            lag = int(rng.choice([1, 2, 3, 4, 5], p=[.12, .38, .36, .10, .04]))
            approved = submitted + pd.Timedelta(days=lag)
        rows.append([w.worker_id, w.client, wk, reg, ot, w.bill_rate, w.pay_rate,
                     status, submitted, approved, rng.choice(approvers[w.client]), reason])

cols = ["worker_id","client","week_ending","regular_hours","ot_hours","bill_rate","pay_rate",
        "status","submitted_date","approved_date","approver","rejection_reason"]
df = pd.DataFrame(rows, columns=cols)

# inject real-world mess: duplicates + a few blank hours
dups = df.sample(60, random_state=1); df = pd.concat([df, dups]).sample(frac=1, random_state=2).reset_index(drop=True)
df.loc[df.sample(40, random_state=3).index, "regular_hours"] = np.nan

portal_map = {"Client_A": "Fieldglass", "Client_B": "Beeline", "Client_C": "ProWand",
              "Client_D": "VNDLY", "Client_E": "Fieldglass", "Client_F": "Beeline"}
df.insert(2, "portal", df["client"].map(portal_map))
df.to_csv("timesheet_data_raw.csv", index=False)
print(df.shape); print(df.head(8).to_string()); print(df.status.value_counts())
