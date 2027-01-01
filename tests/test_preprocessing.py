"""Unit tests for ArthNirikshan AI Phase 2 preprocessing & feature engineering."""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

SRC_DIR = Path(__file__).resolve().parent.parent / "ml-project" / "src"
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

from config import DAYS_EMPLOYED_ANOMALY, TARGET_COL
from preprocessing.application_processing import align_categorical_columns, engineer_application_features
from preprocessing.bureau_balance_processing import (
    aggregate_bureau_balance_chunk,
    aggregate_bureau_balance_to_applicant,
    finalize_bureau_level_balance,
)
from preprocessing.bureau_processing import aggregate_bureau
from preprocessing.credit_card_processing import aggregate_credit_card_chunk, finalize_credit_card_aggregates
from preprocessing.data_validation import validate_final_datasets
from preprocessing.feature_engineering import integrate_features
from preprocessing.installments_processing import aggregate_installments_chunk, finalize_installments_aggregates
from preprocessing.pos_cash_processing import aggregate_pos_cash_chunk, finalize_pos_cash_aggregates
from preprocessing.previous_application_processing import aggregate_previous_applications
from utils.memory_optimizer import safe_divide


def test_safe_divide_handles_zero_and_nan():
    num = pd.Series([100.0, 50.0, 10.0, np.nan])
    den = pd.Series([0.0, 25.0, np.nan, 5.0])
    res = safe_divide(num, den)
    assert np.isnan(res.iloc[0])
    assert res.iloc[1] == pytest.approx(2.0)
    assert np.isnan(res.iloc[2])
    assert np.isnan(res.iloc[3])
    assert not np.isinf(res).any()


def test_employment_sentinel_and_financial_ratios():
    df = pd.DataFrame({
        "SK_ID_CURR": [1001, 1002],
        "TARGET": [0, 1],
        "DAYS_BIRTH": [-14610, -10957],
        "DAYS_EMPLOYED": [DAYS_EMPLOYED_ANOMALY, -730],
        "AMT_INCOME_TOTAL": [100000.0, 0.0],
        "AMT_CREDIT": [200000.0, 150000.0],
        "AMT_ANNUITY": [10000.0, 5000.0],
        "AMT_GOODS_PRICE": [180000.0, 150000.0],
        "CNT_FAM_MEMBERS": [2.0, 0.0],
        "EXT_SOURCE_1": [0.5, np.nan],
        "EXT_SOURCE_2": [0.7, 0.4],
        "EXT_SOURCE_3": [np.nan, np.nan],
    })
    out = engineer_application_features(df, is_train=True)

    assert out.loc[0, "EMPLOYMENT_DAYS_ANOMALY"] == 1
    assert np.isnan(out.loc[0, "EMPLOYMENT_YEARS"])
    assert np.isnan(out.loc[0, "CREDIT_TO_EMPLOYMENT"])

    assert out.loc[1, "EMPLOYMENT_DAYS_ANOMALY"] == 0
    assert out.loc[1, "EMPLOYMENT_YEARS"] == pytest.approx(730 / 365.25, rel=1e-4)
    assert np.isnan(out.loc[1, "CREDIT_TO_INCOME"])  # zero income denominator
    assert np.isnan(out.loc[1, "INCOME_PER_PERSON"])  # zero family members
    assert out.loc[0, "CREDIT_TO_INCOME"] == pytest.approx(2.0)
    assert out.loc[0, "ANNUITY_TO_INCOME"] == pytest.approx(0.1)
    assert out.loc[0, "GOODS_PRICE_TO_CREDIT"] == pytest.approx(0.9)
    assert out.loc[0, "INCOME_PER_PERSON"] == pytest.approx(50000.0)
    assert out.loc[0, "EXT_SOURCE_MEAN"] == pytest.approx(0.6)
    assert out.loc[0, "EXT_SOURCE_MISSING_COUNT"] == 1


def test_target_separation_and_categorical_alignment():
    train = pd.DataFrame({"SK_ID_CURR": [1, 2], "TARGET": [0, 1], "NAME_CONTRACT_TYPE": ["Cash loans", None]})
    test = pd.DataFrame({"SK_ID_CURR": [3], "TARGET": [1], "NAME_CONTRACT_TYPE": ["Revolving loans"]})

    train_p = engineer_application_features(train, is_train=True)
    test_p = engineer_application_features(test, is_train=False)
    train_p, test_p, _ = align_categorical_columns(train_p, test_p)

    assert TARGET_COL in train_p.columns
    assert TARGET_COL not in test_p.columns
    assert pd.isna(train_p.loc[1, "NAME_CONTRACT_TYPE"])  # missing preserved, not zero-filled


def test_bureau_and_bureau_balance_aggregation():
    bb = pd.DataFrame({
        "SK_ID_BUREAU": [10, 10, 10, 20, 20],
        "MONTHS_BALANCE": [-3, -2, -1, -2, -1],
        "STATUS": ["0", "1", "C", "0", "X"],
    })
    p1 = aggregate_bureau_balance_chunk(bb.iloc[:3])
    p2 = aggregate_bureau_balance_chunk(bb.iloc[3:])
    bureau_bb = finalize_bureau_level_balance([p1, p2])

    b10 = bureau_bb[bureau_bb["SK_ID_BUREAU"] == 10].iloc[0]
    assert b10["BB_MONTHS_COUNT"] == 3
    assert b10["BB_DPD_MONTHS_COUNT"] == 1
    assert b10["BB_DPD_RATIO"] == pytest.approx(1 / 3, rel=1e-4)

    bureau = pd.DataFrame({
        "SK_ID_CURR": [100, 100],
        "SK_ID_BUREAU": [10, 20],
        "CREDIT_ACTIVE": ["Active", "Closed"],
        "CREDIT_TYPE": ["Consumer credit", "Credit card"],
        "AMT_CREDIT_SUM": [1000.0, 2000.0],
        "AMT_CREDIT_SUM_DEBT": [500.0, 0.0],
        "AMT_CREDIT_SUM_OVERDUE": [10.0, 0.0],
        "AMT_CREDIT_MAX_OVERDUE": [20.0, 0.0],
        "CNT_CREDIT_PROLONG": [1, 0],
        "DAYS_CREDIT": [-200, -500],
        "CREDIT_DAY_OVERDUE": [5, 0],
    })
    b_agg = aggregate_bureau(bureau)
    bb_app = aggregate_bureau_balance_to_applicant(bureau_bb, bureau[["SK_ID_CURR", "SK_ID_BUREAU"]])

    assert b_agg.loc[0, "BUREAU_TOTAL_RECORDS"] == 2
    assert b_agg.loc[0, "BUREAU_ACTIVE_COUNT"] == 1
    assert b_agg.loc[0, "BUREAU_CLOSED_COUNT"] == 1
    assert b_agg.loc[0, "BUREAU_CREDIT_SUM"] == pytest.approx(3000.0)
    assert bb_app.loc[0, "BB_TOTAL_MONTHS_OBSERVED"] == 5


def test_previous_application_aggregation():
    prev = pd.DataFrame({
        "SK_ID_PREV": [1, 2, 3, 4],
        "SK_ID_CURR": [10, 10, 10, 10],
        "NAME_CONTRACT_STATUS": ["Approved", "Refused", "Canceled", "Unused offer"],
        "AMT_CREDIT": [100.0, 200.0, 300.0, 400.0],
        "AMT_APPLICATION": [100.0, 250.0, 300.0, 400.0],
        "AMT_DOWN_PAYMENT": [10.0, np.nan, 0.0, 20.0],
        "AMT_ANNUITY": [10.0, 20.0, 30.0, 40.0],
        "DAYS_DECISION": [-100, -200, -300, -400],
        "CNT_PAYMENT": [12, 24, 12, 12],
    })
    agg = aggregate_previous_applications(prev)
    assert agg.loc[0, "PREV_TOTAL_APPLICATIONS"] == 4
    assert agg.loc[0, "PREV_APPROVED_COUNT"] == 1
    assert agg.loc[0, "PREV_REFUSED_COUNT"] == 1
    assert agg.loc[0, "PREV_APPROVAL_RATE"] == pytest.approx(0.25)
    assert agg.loc[0, "PREV_REFUSAL_RATE"] == pytest.approx(0.25)


def test_installments_delay_and_ratios():
    inst = pd.DataFrame({
        "SK_ID_PREV": [1, 2, 3, 4],
        "SK_ID_CURR": [50, 50, 50, 50],
        "DAYS_INSTALMENT": [-100.0, -70.0, -40.0, -10.0],
        "DAYS_ENTRY_PAYMENT": [-95.0, -70.0, -45.0, np.nan],  # +5 late, 0 on-time, -5 early, NaN
        "AMT_INSTALMENT": [100.0, 100.0, 100.0, 100.0],
        "AMT_PAYMENT": [80.0, 100.0, 100.0, 100.0],
    })
    p1 = aggregate_installments_chunk(inst.iloc[:2])
    p2 = aggregate_installments_chunk(inst.iloc[2:])
    agg = finalize_installments_aggregates([p1, p2])

    assert agg.loc[0, "INSTALLMENT_TOTAL_RECORDS"] == 4
    assert agg.loc[0, "INSTALLMENT_LATE_COUNT"] == 1
    assert agg.loc[0, "INSTALLMENT_ON_TIME_COUNT"] == 1
    assert agg.loc[0, "INSTALLMENT_EARLY_COUNT"] == 1
    assert agg.loc[0, "INSTALLMENT_AVG_DELAY"] == pytest.approx(0.0)
    assert agg.loc[0, "INSTALLMENT_MAX_DELAY"] == pytest.approx(5.0)
    assert agg.loc[0, "INSTALLMENT_UNDERPAYMENT_COUNT"] == 1
    assert agg.loc[0, "INSTALLMENT_PAYMENT_RATIO"] == pytest.approx(380.0 / 400.0)


def test_pos_cash_and_credit_card_aggregation():
    pos = pd.DataFrame({
        "SK_ID_PREV": [1, 2],
        "SK_ID_CURR": [77, 77],
        "CNT_INSTALMENT": [12.0, 12.0],
        "CNT_INSTALMENT_FUTURE": [6.0, 0.0],
        "NAME_CONTRACT_STATUS": ["Active", "Completed"],
        "SK_DPD": [0, 4],
        "SK_DPD_DEF": [0, 2],
    })
    pos_agg = finalize_pos_cash_aggregates([aggregate_pos_cash_chunk(pos)])
    assert pos_agg.loc[0, "POS_TOTAL_RECORDS"] == 2
    assert pos_agg.loc[0, "POS_ACTIVE_COUNT"] == 1
    assert pos_agg.loc[0, "POS_COMPLETED_COUNT"] == 1
    assert pos_agg.loc[0, "POS_DPD_MEAN"] == pytest.approx(2.0)
    assert pos_agg.loc[0, "POS_DPD_DEF_COUNT"] == 1

    cc = pd.DataFrame({
        "SK_ID_PREV": [1, 2],
        "SK_ID_CURR": [77, 77],
        "AMT_BALANCE": [500.0, 100.0],
        "AMT_CREDIT_LIMIT_ACTUAL": [1000.0, 0.0],  # zero limit must be safely ignored
        "AMT_DRAWINGS_CURRENT": [200.0, 0.0],
        "AMT_PAYMENT_TOTAL_CURRENT": [150.0, 50.0],
        "AMT_INST_MIN_REGULARITY": [25.0, 15.0],
        "SK_DPD": [0, 3],
        "SK_DPD_DEF": [0, 1],
    })
    cc_agg = finalize_credit_card_aggregates([aggregate_credit_card_chunk(cc)])
    assert cc_agg.loc[0, "CC_UTILIZATION_MEAN"] == pytest.approx(0.5)
    assert cc_agg.loc[0, "CC_UTILIZATION_MAX"] == pytest.approx(0.5)
    assert cc_agg.loc[0, "CC_DPD_DEF_COUNT"] == 1


def test_integration_prevents_duplicates_and_validates_consistency():
    train_app = pd.DataFrame({"SK_ID_CURR": [1, 2], "TARGET": [0, 1], "FEAT_A": [10.0, 20.0]})
    test_app = pd.DataFrame({"SK_ID_CURR": [3], "FEAT_A": [30.0]})

    dup_aux = pd.DataFrame({"SK_ID_CURR": [1, 1], "BUREAU_TOTAL_RECORDS": [2, 3]})
    with pytest.raises(ValueError, match="duplicate"):
        integrate_features(train_app, test_app, {"bureau": dup_aux})

    valid_aux = pd.DataFrame({"SK_ID_CURR": [1, 3], "BUREAU_TOTAL_RECORDS": [2, 5]})
    train_final, test_final, _ = integrate_features(train_app, test_app, {"bureau": valid_aux})

    report = validate_final_datasets(
        train_final,
        test_final,
        expected_train_rows=2,
        expected_test_rows=1,
        check_intermediate_files=False,
        check_raw_files=False,
    )
    assert report["status"] == "PASSED"
    assert [c for c in train_final.columns if c != TARGET_COL] == list(test_final.columns)
