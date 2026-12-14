"""Step 2: clean and flag errors in the (fake) timesheet data."""
import pandas as pd, numpy as np

df = pd.read_csv("timesheet_data_raw.csv", parse_dates=["week_ending", "submitted_date", "approved_date"])
print("Raw rows:", len(df))

# 1. Duplicates
dup_mask = df.duplicated(keep="first")
print("Exact duplicates removed:", dup_mask.sum())
df = df[~dup_mask].copy()

# 2. Missing / zero hours
df["flag_missing_hours"] = df["regular_hours"].isna() | ((df["regular_hours"] == 0) & (df["ot_hours"] == 0))

# 3. Overtime and extreme hours (blank regular hours treated as 0 for totals only)
df["total_hours"] = df["regular_hours"].fillna(0) + df["ot_hours"]
df["flag_overtime"] = df["ot_hours"] > 0
df["flag_high_ot"] = df["ot_hours"] >= 8
df["flag_extreme_hours"] = df["total_hours"] > 50

# 4. Late submission: submitted more than 2 days after week ending
df["days_to_submit"] = (df["submitted_date"] - df["week_ending"]).dt.days
df["flag_late"] = df["days_to_submit"] > 2

# 5. Approval turnaround
df["turnaround_days"] = (df["approved_date"] - df["submitted_date"]).dt.days

# 6. Billing value (only approved records)
df["billed_amount"] = np.where(df["status"] == "Approved",
                               df["total_hours"] * df["bill_rate"], 0).round(2)

flag_cols = [c for c in df.columns if c.startswith("flag_")]
df["any_flag"] = df[flag_cols].any(axis=1)

# Summary tables
summary = pd.DataFrame({
    "metric": ["Total timesheets", "Rejected %", "Missing-hours %", "Overtime %", "Late submission %", "Avg turnaround (days)"],
    "value": [len(df), round((df.status == "Rejected").mean()*100, 1), round(df.flag_missing_hours.mean()*100, 1),
              round(df.flag_overtime.mean()*100, 1), round(df.flag_late.mean()*100, 1),
              round(df.turnaround_days.mean(), 2)],
})
by_portal = df.groupby("portal").agg(timesheets=("worker_id", "count"),
    rejected_pct=("status", lambda s: round((s == "Rejected").mean()*100, 1)),
    missing_hours_pct=("flag_missing_hours", lambda s: round(s.mean()*100, 1)),
    avg_turnaround=("turnaround_days", lambda s: round(s.mean(), 2))).reset_index()

df.to_csv("timesheet_data_clean.csv", index=False)
with pd.ExcelWriter("timesheet_analysis.xlsx") as xw:
    df.to_excel(xw, sheet_name="clean_data", index=False)
    df[df.any_flag].to_excel(xw, sheet_name="flagged_records", index=False)
    summary.to_excel(xw, sheet_name="summary", index=False)
    by_portal.to_excel(xw, sheet_name="by_portal", index=False)

print(summary.to_string(index=False)); print(); print(by_portal.to_string(index=False))
