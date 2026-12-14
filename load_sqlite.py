import sqlite3, pandas as pd
df = pd.read_csv("timesheet_data_clean.csv")
con = sqlite3.connect("timesheets.db")
df.to_sql("timesheets", con, if_exists="replace", index=False)
print(con.execute("select count(*) from timesheets").fetchone())
