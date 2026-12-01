import numpy as np
import pandas as pd

from ml.data.telco_loader import clean_telco_dataframe, load_and_clean_telco_data
from ml.evaluation.metrics import (
    classify_risk_band,
    compute_calibration_comparison,
    compute_classification_metrics,
    compute_threshold_sweep,
)
from ml.features.telco_features import (
    ALL_MODEL_FEATURES,
    build_telco_preprocessor,
    engineer_telco_features,
)
from ml.inference.predictor import ChurnPredictorService
from ml.monitoring.drift_detector import DataDriftDetector


def test_telco_loader_cleans_real_dataset():
    df_clean, audit = load_and_clean_telco_data(processed_path=None)
    assert audit.raw_rows == 7043
    assert audit.clean_rows == 7043
    assert audit.total_charges_coerced_nulls == 11
    assert df_clean["customerID"].is_unique
    assert df_clean["TotalCharges"].isna().sum() == 0
    assert set(df_clean["churn"].unique()) == {0, 1}


def test_clean_telco_dataframe_handles_blank_total_charges_and_dupes():
    raw = pd.DataFrame(
        [
            {
                "customerID": "0001-AAA",
                "gender": "Female",
                "SeniorCitizen": 0,
                "Partner": "Yes",
                "Dependents": "No",
                "tenure": 0,
                "PhoneService": "Yes",
                "MultipleLines": "No",
                "InternetService": "DSL",
                "OnlineSecurity": "No",
                "OnlineBackup": "No",
                "DeviceProtection": "No",
                "TechSupport": "No",
                "StreamingTV": "No",
                "StreamingMovies": "No",
                "Contract": "Two year",
                "PaperlessBilling": "No",
                "PaymentMethod": "Mailed check",
                "MonthlyCharges": 25.0,
                "TotalCharges": " ",
                "Churn": "No",
            },
            {
                "customerID": "0001-AAA",
                "gender": "Female",
                "SeniorCitizen": 0,
                "Partner": "Yes",
                "Dependents": "No",
                "tenure": 0,
                "PhoneService": "Yes",
                "MultipleLines": "No",
                "InternetService": "DSL",
                "OnlineSecurity": "No",
                "OnlineBackup": "No",
                "DeviceProtection": "No",
                "TechSupport": "No",
                "StreamingTV": "No",
                "StreamingMovies": "No",
                "Contract": "Two year",
                "PaperlessBilling": "No",
                "PaymentMethod": "Mailed check",
                "MonthlyCharges": 25.0,
                "TotalCharges": " ",
                "Churn": "No",
            },
        ]
    )
    cleaned, audit = clean_telco_dataframe(raw)
    assert len(cleaned) == 1
    assert audit.duplicates_removed == 1
    assert cleaned["TotalCharges"].iloc[0] == 0.0
    assert cleaned["total_charges_was_missing"].iloc[0] == 1


def test_feature_engineering_and_preprocessor():
    df_clean, _ = load_and_clean_telco_data(processed_path=None)
    featured = engineer_telco_features(df_clean.head(50))
    for col in ALL_MODEL_FEATURES:
        assert col in featured.columns

    preprocessor = build_telco_preprocessor()
    transformed = preprocessor.fit_transform(featured[ALL_MODEL_FEATURES])
    assert transformed.shape[0] == 50
    assert transformed.shape[1] > len(ALL_MODEL_FEATURES)


def test_risk_classification_and_metrics():
    assert classify_risk_band(0.15) == "Low"
    assert classify_risk_band(0.50) == "Medium"
    assert classify_risk_band(0.85) == "High"

    y_true = np.array([0, 0, 1, 1, 0, 1])
    y_prob = np.array([0.1, 0.2, 0.85, 0.75, 0.3, 0.9])
    metrics = compute_classification_metrics(y_true, y_prob)
    assert metrics["roc_auc"] > 0.9
    assert metrics["confusion_matrix"]["tp"] == 3


def test_predictor_and_shap_output():
    predictor = ChurnPredictorService()
    sample = {
        "customerID": "TEST-1001",
        "gender": "Female",
        "SeniorCitizen": 0,
        "Partner": "No",
        "Dependents": "No",
        "tenure": 2,
        "PhoneService": "Yes",
        "MultipleLines": "No",
        "InternetService": "Fiber optic",
        "OnlineSecurity": "No",
        "OnlineBackup": "No",
        "DeviceProtection": "No",
        "TechSupport": "No",
        "StreamingTV": "Yes",
        "StreamingMovies": "Yes",
        "Contract": "Month-to-month",
        "PaperlessBilling": "Yes",
        "PaymentMethod": "Electronic check",
        "MonthlyCharges": 95.0,
        "TotalCharges": 190.0,
    }
    res = predictor.predict_one(sample)
    assert 0.0 <= res["churn_probability"] <= 1.0
    assert res["risk_category"] in ("Low", "Medium", "High")
    assert len(res["shap_drivers"]) > 0
    assert "suggested_retention_focus" in res


def test_drift_detector_flags_shifted_distribution():
    rng = np.random.default_rng(42)
    ref = pd.DataFrame({"tenure": rng.normal(36, 12, 500), "MonthlyCharges": rng.normal(65, 20, 500)})
    shifted = pd.DataFrame({"tenure": rng.normal(8, 4, 500), "MonthlyCharges": rng.normal(95, 10, 500)})

    detector = DataDriftDetector()
    report = detector.detect_feature_drift(ref, shifted, ["tenure", "MonthlyCharges"])
    assert report["drift_detected"] is True
    assert "tenure" in report["drifted_features"]
    assert len(report["feature_details"][0]["histogram"]) > 0


def test_calibration_threshold_sweep_and_advanced_drift():
    rng = np.random.default_rng(7)
    y_val = rng.integers(0, 2, 200)
    p_val = np.clip(0.2 + 0.6 * y_val + rng.normal(0, 0.15, 200), 0.01, 0.99)
    y_test = rng.integers(0, 2, 200)
    p_test = np.clip(0.2 + 0.6 * y_test + rng.normal(0, 0.15, 200), 0.01, 0.99)

    cal = compute_calibration_comparison(y_val, p_val, y_test, p_test)
    assert len(cal["summary"]) == 3
    assert cal["recommended_calibrator"] in ("Uncalibrated", "Platt Scaling (Sigmoid)", "Isotonic Regression")

    sweep = compute_threshold_sweep(y_test, p_test, fn_cost=2000.0, fp_cost=250.0)
    assert len(sweep["sweep"]) == 17
    assert "optimal_net_savings_threshold" in sweep

    detector = DataDriftDetector()
    ref_cat = pd.DataFrame({"Contract": ["Month-to-month"] * 100 + ["Two year"] * 100})
    curr_cat = pd.DataFrame({"Contract": ["Month-to-month"] * 180 + ["Two year"] * 20})
    cat_res = detector.detect_categorical_drift(ref_cat, curr_cat, ["Contract"])
    assert cat_res[0]["drift_detected"] is True

    pred_res = detector.detect_prediction_drift(p_val, np.clip(p_test + 0.25, 0.01, 0.99))
    assert pred_res["drift_detected"] is True
    assert len(pred_res["risk_tier_shift"]) == 3


def test_next_best_action_engine_situations():
    from ml.recommendations.next_best_action import NextBestActionEngine

    engine = NextBestActionEngine()

    # 1. High churn risk + high CLV -> Priority personal outreach
    r1 = engine.recommend(
        customer_id="C1",
        churn_probability=0.84,
        monthly_charges=95.0,
        total_charges=3000.0,
        contract_type="Month-to-month",
        segment_name="High-Value At-Risk",
        shap_drivers=[{"feature": "Contract", "label": "Contract Type", "value": "Month-to-month", "direction": "increases_risk"}],
    )
    assert r1["action_code"] == "priority_personal_outreach"

    # 2. High churn risk + price sensitivity -> Targeted discount simulation
    r2 = engine.recommend(
        customer_id="C2",
        churn_probability=0.76,
        monthly_charges=105.0,
        total_charges=500.0,
        contract_type="Month-to-month",
        segment_name="High-Value At-Risk",
        shap_drivers=[{"feature": "MonthlyCharges", "label": "Monthly Charges", "value": 105.0, "direction": "increases_risk"}],
    )
    assert r2["action_code"] == "targeted_discount_simulation"

    # 3. High churn risk + service issues -> Technical support intervention
    r3 = engine.recommend(
        customer_id="C3",
        churn_probability=0.79,
        monthly_charges=85.0,
        total_charges=400.0,
        contract_type="Month-to-month",
        segment_name="Early-Tenure Growth",
        shap_drivers=[{"feature": "TechSupport", "label": "Tech Support", "value": "No", "direction": "increases_risk"}],
    )
    assert r3["action_code"] == "technical_support_intervention"

    # 4. Low churn risk + high CLV -> Loyalty and engagement campaign
    r4 = engine.recommend(
        customer_id="C4",
        churn_probability=0.14,
        monthly_charges=95.0,
        total_charges=4500.0,
        contract_type="Two year",
        segment_name="Loyal Champions",
        shap_drivers=[],
    )
    assert r4["action_code"] == "loyalty_engagement_campaign"

    # 5. High churn risk + low CLV -> Low-cost automated engagement
    r5 = engine.recommend(
        customer_id="C5",
        churn_probability=0.78,
        monthly_charges=20.0,
        total_charges=60.0,
        contract_type="Month-to-month",
        segment_name="Budget Newcomers",
        shap_drivers=[{"feature": "Contract", "label": "Contract Type", "value": "Month-to-month", "direction": "increases_risk"}],
    )
    assert r5["action_code"] == "low_cost_automated_engagement"


