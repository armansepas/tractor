import pandas as pd
import jdatetime

# ----------------------------
# 1. Load data
# ----------------------------
df = pd.read_csv("./data.csv")

# ----------------------------
# 2. Convert date and create Shamsi column
# ----------------------------
df["تاریخ"] = pd.to_datetime(df["تاریخ"])

def miladi_to_shamsi(miladi_ts):
    if pd.isna(miladi_ts):
        return None
    greg_date = miladi_ts.to_pydatetime()
    shamsi_date = jdatetime.datetime.fromgregorian(datetime=greg_date)
    return shamsi_date.strftime('%Y/%m/%d - %H:%M:%S')

df["تاریخ شمسی"] = df["تاریخ"].apply(miladi_to_shamsi)

# Drop columns we don't need (optional)
df.drop(columns=["شماره وندور", "تاریخ"], inplace=True, errors='ignore')

# Reorder columns if you like (put Shamsi date first)
cols = ["تاریخ شمسی"] + [c for c in df.columns if c != "تاریخ شمسی"]
df = df[cols]

# ----------------------------
# 3. Compute summary statistics
# ----------------------------
total_paid = df["مبلغ قابل پرداخت"].sum()
count = len(df)
commission_rate = 0.08
commission_amount = total_paid * commission_rate
remaining = total_paid - commission_amount

# Create summary DataFrame (for a separate sheet)
summary_data = {
    "شرح": [
        "(ریال) جمع کل مبالغ پرداختی",
        "تعداد تراکنش‌ها",
        "نرخ کمیسیون (درصد)",
        "مبلغ کمیسیون",
        "مبلغ باقی‌مانده پس از کمیسیون"
    ],
    "مقدار": [
        total_paid,
        count,
        f"{commission_rate * 100:.0f}%",   # shows "8%"
        commission_amount,
        remaining
    ]
}
summary_df = pd.DataFrame(summary_data)

# ----------------------------
# 4. Write to Excel (two sheets)
# ----------------------------
with pd.ExcelWriter("report.xlsx") as writer:
    df.to_excel(writer, sheet_name="جزئیات", index=False)
    summary_df.to_excel(writer, sheet_name="خلاصه", index=False)

print("✅ گزارش با موفقیت ساخته شد: report.xlsx")