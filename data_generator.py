import os

import numpy as np
import pandas as pd


RANDOM_SEED = 42
NUM_SAMPLES = 1000
DATA_FILE = "msme_credit_data.csv"
TEST_FILE = "test_profiles.csv"


def _clip(values: np.ndarray, low: float, high: float) -> np.ndarray:
    return np.clip(values, low, high)


def _internal_score(df: pd.DataFrame) -> np.ndarray:
    score = (
        (35 * np.where(df["dti_ratio"] < 0.40, 1.0, np.where(df["dti_ratio"] < 0.50, 0.5, 0.0)))
        + (25 * ((df["credit_score_existing"] - 500) / 350))
        + (
            15
            * np.where(
                df["credit_utilization_pct"] < 40,
                1.0,
                np.where(df["credit_utilization_pct"] < 60, 0.5, 0.0),
            )
        )
        + (10 * (df["repayment_history_pct"] / 100))
        + (
            5
            * np.where(
                df["bank_balance_avg"] > 200000,
                1.0,
                np.where(df["bank_balance_avg"] > 100000, 0.5, 0.0),
            )
        )
        + (5 * df["gst_filing_regular"])
        + (5 * np.where(df["years_in_business"] > 3, 1.0, 0.3))
    )
    return _clip(score, 0, 100)


def generate_synthetic_data(num_samples: int = NUM_SAMPLES) -> pd.DataFrame:
    np.random.seed(RANDOM_SEED)

    annual_income = np.random.lognormal(mean=13.4, sigma=0.55, size=num_samples)
    annual_income = _clip(annual_income, 300000, 5000000)
    monthly_income = annual_income / 12

    existing_loan_amount = np.random.uniform(0, annual_income * 0.6)
    zero_loan_mask = np.random.rand(num_samples) < 0.2
    existing_loan_amount[zero_loan_mask] = 0

    loan_amount_requested = np.random.uniform(100000, 5000000, num_samples)
    dti_ratio = (existing_loan_amount * 0.03) / np.maximum(monthly_income, 1)

    bank_balance_factor = np.random.uniform(0.1, 0.5, num_samples)
    bank_balance_avg = annual_income * bank_balance_factor

    credit_score_existing = np.random.normal(loc=680, scale=70, size=num_samples)
    credit_score_existing = _clip(credit_score_existing, 500, 850)

    credit_utilization_pct = np.random.triangular(left=5, mode=35, right=95, size=num_samples)

    num_hard_inquiries_6months = np.random.poisson(lam=1.5, size=num_samples)
    num_hard_inquiries_6months = _clip(num_hard_inquiries_6months, 0, 8).astype(int)

    gst_filing_regular = (np.random.rand(num_samples) < 0.65).astype(int)

    years_in_business = np.random.triangular(left=1, mode=4, right=25, size=num_samples)

    num_existing_loans = np.random.poisson(lam=1.2, size=num_samples)
    num_existing_loans = _clip(num_existing_loans, 0, 5).astype(int)

    repayment_history_pct = 50 + (np.random.beta(5.0, 2.0, num_samples) * 50)

    pending_invoice_amount = np.random.uniform(50000, 1000000, num_samples)
    pending_zero_mask = np.random.rand(num_samples) < 0.3
    pending_invoice_amount[pending_zero_mask] = 0

    monthly_revenue = monthly_income * np.random.uniform(0.8, 1.5, num_samples)

    borrower_name = [f"Borrower_{idx+1:04d}" for idx in range(num_samples)]

    df = pd.DataFrame(
        {
            "borrower_name": borrower_name,
            "annual_income": np.round(annual_income, 2),
            "monthly_income": np.round(monthly_income, 2),
            "existing_loan_amount": np.round(existing_loan_amount, 2),
            "loan_amount_requested": np.round(loan_amount_requested, 2),
            "dti_ratio": np.round(dti_ratio, 4),
            "bank_balance_avg": np.round(bank_balance_avg, 2),
            "credit_score_existing": np.round(credit_score_existing, 2),
            "credit_utilization_pct": np.round(credit_utilization_pct, 2),
            "num_hard_inquiries_6months": num_hard_inquiries_6months,
            "gst_filing_regular": gst_filing_regular,
            "years_in_business": np.round(years_in_business, 2),
            "num_existing_loans": num_existing_loans,
            "repayment_history_pct": np.round(repayment_history_pct, 2),
            "pending_invoice_amount": np.round(pending_invoice_amount, 2),
            "monthly_revenue": np.round(monthly_revenue, 2),
        }
    )

    score = _internal_score(df)
    noise = np.random.uniform(-5, 5, num_samples)
    scored = _clip(score + noise, 0, 100)
    df["loan_approved"] = (scored >= 55).astype(int)
    return df


def create_test_profiles() -> pd.DataFrame:
    records = [
        {
            "borrower_name": "Ramesh_Surat_Textiles",
            "annual_income": 600000,
            "monthly_income": 50000,
            "existing_loan_amount": 200000,
            "loan_amount_requested": 400000,
            "dti_ratio": 0.43,
            "bank_balance_avg": 150000,
            "credit_score_existing": 612,
            "credit_utilization_pct": 65,
            "num_hard_inquiries_6months": 3,
            "gst_filing_regular": 1,
            "years_in_business": 6,
            "num_existing_loans": 2,
            "repayment_history_pct": 82,
            "pending_invoice_amount": 230000,
            "monthly_revenue": 55000,
        },
        {
            "borrower_name": "Priya_Chennai_Exports",
            "annual_income": 2500000,
            "monthly_income": 208333,
            "existing_loan_amount": 300000,
            "loan_amount_requested": 1500000,
            "dti_ratio": 0.15,
            "bank_balance_avg": 800000,
            "credit_score_existing": 745,
            "credit_utilization_pct": 25,
            "num_hard_inquiries_6months": 1,
            "gst_filing_regular": 1,
            "years_in_business": 12,
            "num_existing_loans": 1,
            "repayment_history_pct": 97,
            "pending_invoice_amount": 500000,
            "monthly_revenue": 250000,
        },
        {
            "borrower_name": "Vikram_Delhi_Manufacturing",
            "annual_income": 350000,
            "monthly_income": 29167,
            "existing_loan_amount": 400000,
            "loan_amount_requested": 2000000,
            "dti_ratio": 0.58,
            "bank_balance_avg": 45000,
            "credit_score_existing": 520,
            "credit_utilization_pct": 88,
            "num_hard_inquiries_6months": 7,
            "gst_filing_regular": 0,
            "years_in_business": 1,
            "num_existing_loans": 4,
            "repayment_history_pct": 55,
            "pending_invoice_amount": 0,
            "monthly_revenue": 30000,
        },
        {
            "borrower_name": "Anita_Mumbai_Retail",
            "annual_income": 900000,
            "monthly_income": 75000,
            "existing_loan_amount": 250000,
            "loan_amount_requested": 500000,
            "dti_ratio": 0.38,
            "bank_balance_avg": 180000,
            "credit_score_existing": 640,
            "credit_utilization_pct": 55,
            "num_hard_inquiries_6months": 2,
            "gst_filing_regular": 1,
            "years_in_business": 5,
            "num_existing_loans": 1,
            "repayment_history_pct": 90,
            "pending_invoice_amount": 300000,
            "monthly_revenue": 85000,
        },
        {
            "borrower_name": "Suresh_Bangalore_Services",
            "annual_income": 700000,
            "monthly_income": 58333,
            "existing_loan_amount": 350000,
            "loan_amount_requested": 800000,
            "dti_ratio": 0.45,
            "bank_balance_avg": 120000,
            "credit_score_existing": 625,
            "credit_utilization_pct": 70,
            "num_hard_inquiries_6months": 4,
            "gst_filing_regular": 0,
            "years_in_business": 4,
            "num_existing_loans": 3,
            "repayment_history_pct": 78,
            "pending_invoice_amount": 180000,
            "monthly_revenue": 65000,
        },
    ]
    return pd.DataFrame(records)


def save_data() -> None:
    df = generate_synthetic_data(NUM_SAMPLES)
    tests = create_test_profiles()

    df.to_csv(DATA_FILE, index=False)
    tests.to_csv(TEST_FILE, index=False)

    print(f"Saved: {os.path.abspath(DATA_FILE)} ({len(df)} rows)")
    print(f"Saved: {os.path.abspath(TEST_FILE)} ({len(tests)} rows)")


if __name__ == "__main__":
    save_data()
