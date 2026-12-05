import pytest
from decimal import Decimal
from handler import execute_action, handle_webhook

def test_calculate_optimal_liberation_window_logic():
    """Verifies D+0 vs D+14 optimization logic with standard checkout pro."""
    payload = {
        "transaction_amount": 1500.5,
        "merchant_cost_of_capital_monthly": 0.018,
        "fee_structure_id": "standard_checkout_pro",
        "is_pix_transaction": False
    }
    result = execute_action("calculate_optimal_liberation_window", payload, {})
    
    # D+0 fee: 4.99% + 2% = 6.99% -> 1500.5 * (1 - 0.0699) = 1395.6150
    # D+14 fee: 4.99% -> 1500.5 * (1 - 0.0499) = 1425.6525
    # COC D+14: 1425.6525 * ((1 + 0.018)^(14/30) - 1) approx 11.83
    assert result["optimal_window"] == "D+14"
    assert "breakdown" in result
    assert result["breakdown"]["net_d0"] == 1395.6150
    assert result["breakdown"]["opportunity_cost_d14"] > 0

def test_reconcile_net_settlement_variance_edge_cases():
    """Tests reconciliation variance detection with B2B precision."""
    # Test exact match
    payload_match = {"expected_net_payout": 1000.00, "actual_payout": 1000.005}
    res_match = execute_action("reconcile_net_settlement_variance", payload_match, {})
    assert res_match["status"] == "MATCHED"
    
    # Test discrepancy
    payload_diff = {"expected_net_payout": 1000.00, "actual_payout": 950.00}
    res_diff = execute_action("reconcile_net_settlement_variance", payload_diff, {})
    assert res_diff["status"] == "DISCREPANCY_DETECTED"
    assert res_diff["variance"] == -50.0000

def test_flag_fee_leakage_anomalies():
    """Tests fee leakage detection logic."""
    # 1000 * 0.0499 = 49.9. Paid 60.0 (Anomaly)
    payload = {
        "transaction_amount": 1000.0,
        "fee_paid": 60.0,
        "fee_structure_id": "standard_checkout_pro"
    }
    result = execute_action("flag_fee_leakage_anomalies", payload, {})
    assert result["is_anomaly"] is True
    assert result["leakage_amount"] == 10.1000

def test_handle_webhook_integration():
    """Verifies webhook classification and processing flow."""
    payload = {
        "amount": 500.0,
        "fee_paid": 50.0,
        "fee_structure_id": "standard_checkout_pro"
    }
    result = handle_webhook("invoice.payment_failed", payload, {})
    
    assert result["handled"] is True
    assert result["event_type"] == "invoice.payment_failed"
    assert "analysis" in result
    assert result["analysis"]["is_anomaly"] is True

def test_boundary_and_invalid_inputs():
    """Tests resilience against zero values and unsupported actions."""
    # Zero amount
    payload = {"transaction_amount": 0, "fee_structure_id": "unknown"}
    res = execute_action("calculate_optimal_liberation_window", payload, {})
    assert res["breakdown"]["net_d0"] == 0.0
    
    # Unsupported action
    with pytest.raises(ValueError, match="Unsupported action"):
        execute_action("invalid_action", {}, {})
        
    # Unsupported webhook
    res_hook = handle_webhook("unknown.event", {}, {})
    assert res_hook["handled"] is False
    assert res_hook["reason"] == "unsupported_event"

def test_pix_fee_structure():
    """Ensures PIX transactions use the correct 0.99% fee."""
    payload = {
        "transaction_amount": 1000.0,
        "fee_structure_id": "standard_checkout_pro",
        "is_pix_transaction": True
    }
    # D+0 fee: 0.99% + 2% = 2.99% -> 1000 * (1 - 0.0299) = 970.1
    result = execute_action("calculate_optimal_liberation_window", payload, {})
    assert result["breakdown"]["net_d0"] == 970.1000