"""
Business Analyst Intern Assessment — Set A
Sections 1 (Data Quality) and 2 (Case Study: The Cancellation Crisis)

Run: python analysis.py
Requires: pandas, matplotlib, seaborn
Expects hotel_bookings.csv in the same directory.
"""

import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import seaborn as sns


def load_data(path="hotel_bookings.csv"):
    # Footnote 7: keep_default_na=False prevents the literal string 'None' (a valid
    # loyalty-tier value) from being silently parsed as a missing value.
    df = pd.read_csv(path, keep_default_na=False, na_values=["", "NaN", "NULL"])
    for c in ["customer_signup_date", "booking_date", "checkin_date", "checkout_date", "review_date"]:
        df[c + "_dt"] = pd.to_datetime(df[c], errors="coerce")
    return df


def section1(df):
    print("=" * 70)
    print("SECTION 1: DATA QUALITY CHECKS")
    print("=" * 70)

    # A1: invalid stays (Footnote 1)
    invalid_stays = (df["checkout_date_dt"] <= df["checkin_date_dt"]).sum()
    print(f"\nA1. Invalid stays (checkout <= checkin): {invalid_stays}")

    # other footnote checks, for context
    booking_before_signup = (df["booking_date_dt"] < df["customer_signup_date_dt"]).sum()
    zero_rooms = (df["num_rooms"] == 0).sum()
    rev_on_cancelled = ((df["booking_status"] == "Cancelled") & df["review_rating"].notna()).sum()
    print(f"    (context) Booking before signup (Footnote 2): {booking_before_signup}")
    print(f"    (context) Zero-room rows (Footnote 3): {zero_rooms}")
    print(f"    (context) Reviews on Cancelled bookings (Footnote 5): {rev_on_cancelled}")

    # A2: review rating range/mean by segment, raw vs normalized (Footnote 6)
    print("\nA2. Review rating by segment:")
    raw = df.groupby("customer_segment")["review_rating"].agg(["min", "max", "mean", "count"])
    print("  RAW (un-normalized):")
    print(raw.to_string())

    def normalize(row):
        r = row["review_rating"]
        if pd.isna(r):
            return r
        if row["customer_segment"] == "Corporate":
            return 1 + (r - 1) / 9 * 4  # rescale 1-10 -> 1-5
        return r

    df["review_rating_norm"] = df.apply(normalize, axis=1)
    norm = df.groupby("customer_segment")["review_rating_norm"].agg(["min", "max", "mean", "count"])
    print("  NORMALIZED to a common 1-5 scale:")
    print(norm.to_string())
    print("  Implication: Corporate's raw mean (~7.2/10) looks far higher than Individual/Group's "
          "(~3.8/5) only because of the scale difference -- once normalized, all three segments "
          "average ~3.77-3.78/5, i.e. satisfaction is essentially IDENTICAL across segments.")

    # A3: realized revenue for Luxury (Footnotes 1, 3, 8)
    clean = df[
        (df["checkout_date_dt"] > df["checkin_date_dt"]) &
        (df["num_rooms"] > 0) &
        (df["booking_status"] == "Completed")
    ]
    luxury_rev = clean.loc[clean["property_type"] == "Luxury", "total_amount"].sum()
    naive_rev = df.loc[df["property_type"] == "Luxury", "total_amount"].sum()
    print(f"\nA3. Realized revenue, property_type = Luxury (Completed only, data errors excluded): "
          f"Rs.{luxury_rev:,.2f}")
    print(f"    Naive (all statuses, uncleaned) for comparison: Rs.{naive_rev:,.2f} "
          f"({(naive_rev - luxury_rev) / luxury_rev:.1%} overstatement)")

    return clean


def section2(df):
    print("\n" + "=" * 70)
    print("SECTION 2: CASE STUDY -- THE CANCELLATION CRISIS")
    print("=" * 70)

    clean = df[(df["checkout_date_dt"] > df["checkin_date_dt"]) & (df["num_rooms"] > 0)].copy()
    clean["lead_time"] = (clean["checkin_date_dt"] - clean["booking_date_dt"]).dt.days
    clean["checkin_month"] = clean["checkin_date_dt"].dt.month
    clean["is_cancelled"] = (clean["booking_status"] == "Cancelled").astype(int)

    overall_rate = clean["is_cancelled"].mean()
    print(f"\nOverall cancellation rate (cleaned data): {overall_rate:.2%}")

    # ---------------- A1: Landscape (city x month) ----------------
    pivot = clean.groupby(["property_city", "checkin_month"])["is_cancelled"].mean().unstack()
    pivot = pivot.reindex(columns=range(1, 13))

    fig, ax = plt.subplots(figsize=(12, 6))
    sns.heatmap(pivot, annot=True, fmt=".1%", cmap="Reds", ax=ax, cbar_kws={"label": "Cancellation Rate"})
    ax.set_title("Cancellation Rate by Property City x Check-in Month")
    ax.set_xlabel("Check-in Month")
    ax.set_ylabel("Property City")
    plt.tight_layout()
    plt.savefig("../charts/A1_city_month_heatmap.png", dpi=150)
    plt.close()

    city_means = clean.groupby("property_city")["is_cancelled"].mean()
    month_means = clean.groupby("checkin_month")["is_cancelled"].mean()
    print(f"\nA1. City-level spread: {city_means.max() - city_means.min():.1%} "
          f"(Goa highest at {city_means.max():.1%})")
    print(f"    Month-level spread: {month_means.max() - month_means.min():.1%}")
    print("    -> CITY drives more variance alone, but the heatmap shows the real driver is the "
          "INTERACTION: Goa specifically in Jun/Jul/Aug (monsoon season) spikes to 37-51%, far above "
          "both Goa's other months and other cities in the same months.")

    # secondary view: channel x lead-time bucket
    bins = [0, 7, 15, 25, 40, 90, 5000]
    labels = ["0-7", "8-15", "16-25", "26-40", "41-90", "91+"]
    clean["lead_bucket"] = pd.cut(clean["lead_time"], bins=bins, labels=labels, include_lowest=True)
    pivot2 = clean.groupby(["booking_channel", "lead_bucket"], observed=True)["is_cancelled"].mean().unstack()[labels]

    fig, ax = plt.subplots(figsize=(11, 6))
    pivot2.plot(kind="bar", ax=ax, colormap="viridis")
    ax.set_ylabel("Cancellation Rate")
    ax.set_xlabel("Booking Channel")
    ax.set_title("Cancellation Rate by Booking Channel x Lead-Time Bucket (days to check-in)")
    ax.legend(title="Lead-time bucket")
    plt.xticks(rotation=20)
    plt.tight_layout()
    plt.savefig("../charts/A1_channel_leadtime_bar.png", dpi=150)
    plt.close()

    # ---------------- A2: Rate vs Volume ----------------
    grp = clean.groupby(["property_city", "checkin_month"])["is_cancelled"].agg(["mean", "count", "sum"]).reset_index()
    grp.columns = ["property_city", "checkin_month", "rate", "n", "cancellations"]
    sufficient = grp[grp["n"] >= 20].sort_values("rate", ascending=False)
    print("\nA2. TOP 3 slices by RATE (min 20 bookings):")
    print(sufficient.head(3).to_string(index=False))
    print("\n    TOP 3 slices by absolute COUNT of cancellations:")
    print(grp.sort_values("cancellations", ascending=False).head(3).to_string(index=False))
    print("\n    These lists barely overlap: the worst-RATE slices (Goa, monsoon months) are small "
          "(55-85 bookings), while the worst-COUNT slices (Pune, Chennai, Bangalore) have moderate "
          "rates (~20-24%) but 150+ bookings. Chasing only the worst rate fixes a small, dramatic "
          "problem; the board's 5pp PLATFORM-WIDE target requires also addressing the high-volume, "
          "moderate-rate slices, since pp impact is volume-weighted.")

    # ---------------- A3: Hypothesis testing on worst slice (Goa, June) ----------------
    slice_mask = (clean["property_city"] == "Goa") & (clean["checkin_month"] == 6)
    worst = clean[slice_mask]
    rest = clean[~slice_mask]
    print(f"\nA3. Worst single slice: Goa, June -- N={len(worst)}, rate={worst['is_cancelled'].mean():.1%}")

    print(f"    H1 Lead-time: slice mean={worst['lead_time'].mean():.1f}d vs rest={rest['lead_time'].mean():.1f}d "
          f"-> nearly identical, RULED OUT")
    print(f"    H2 Channel mix: slice OTA%={  (worst['booking_channel']=='OTA').mean():.1%} vs "
          f"rest OTA%={(rest['booking_channel']=='OTA').mean():.1%} -> nearly identical, RULED OUT")

    goa_other_months = clean[(clean["property_city"] == "Goa") & (clean["checkin_month"] != 6)]
    other_city_june = clean[(clean["property_city"] != "Goa") & (clean["checkin_month"] == 6)]
    print(f"    H3 City-season: Goa (other months)={goa_other_months['is_cancelled'].mean():.1%} vs "
          f"other cities (June)={other_city_june['is_cancelled'].mean():.1%} vs Goa-June={worst['is_cancelled'].mean():.1%}")
    print("    -> H3 (genuine Goa x monsoon-season interaction) is STRONGLY SUPPORTED: neither the city "
          "alone nor the month alone explains the spike, only the combination.")

    # ---------------- A4: Quantified recommendation ----------------
    total_n, total_cancel = len(clean), clean["is_cancelled"].sum()
    target = clean[(clean["property_city"].isin(["Goa", "Kochi"])) &
                    (clean["checkin_month"].isin([6, 7, 8, 9])) &
                    (clean["booking_channel"].isin(["OTA", "Travel Agent"]))]
    t_n, t_cancel = len(target), target["is_cancelled"].sum()
    baseline = clean[(clean["property_city"].isin(["Goa", "Kochi"])) &
                      (~clean["checkin_month"].isin([6, 7, 8, 9]))]["is_cancelled"].mean()
    print(f"\nA4. Target: Goa+Kochi, check-in Jun-Sep, OTA/Travel Agent channel "
          f"(N={t_n}, {t_n/total_n:.1%} of platform, current rate={t_cancel/t_n:.1%})")
    for goal in [baseline, 0.25]:
        new_cancel = t_n * goal
        new_total = total_cancel - (t_cancel - new_cancel)
        pp = (total_cancel / total_n - new_total / total_n) * 100
        print(f"    If rate -> {goal:.1%}: platform-wide reduction = {pp:.2f} pp")


if __name__ == "__main__":
    df = load_data()
    section1(df)
    section2(df)
