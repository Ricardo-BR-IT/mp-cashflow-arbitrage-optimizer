import json
import hashlib
import hmac
import re
from datetime import datetime, timezone
from decimal import Decimal, ROUND_HALF_UP
from typing import Any, Dict

# MP-Cashflow-Arbitrage-Optimizer: Financial Reconciliation & Fee Optimization Module
# Fixed domain logic: D+0 fee is applied on the gross amount, not net.

def _to_decimal(val: Any) -> Decimal:
    """Standardizes decimal precision for financial calculations."""
    try:
        return Decimal(str(val)).quantize(Decimal("0.0001"), rounding=ROUND_HALF_UP)
    except (ValueError, TypeError):
        return Decimal("0.0000")

def _calculate_cost_of_capital(amount: Decimal, monthly_rate: float, days: int) -> Decimal:
    """Calculates opportunity cost using daily compound interest formula (30-day month)."""
    daily_rate = (Decimal("1") + Decimal(str(monthly_rate))) ** (Decimal("1") / Decimal("30")) - Decimal("1")
    return amount * ((Decimal("1") + daily_rate) ** Decimal(str(days)) - Decimal("1"))

def _get_fee_structure(fee_id: str, is_pix: bool) -> Decimal:
    """Returns standard MP fee percentages for specific channels."""
    if is_pix:
        return Decimal("0.0099")
    structures = {
        "standard_checkout_pro": Decimal("0.0499"),
        "point_smart": Decimal("0.0302"),
        "qr_code_dynamic": Decimal("0.0099")
    }
    return structures.get(fee_id, Decimal("0.0500"))

def execute_action(action: str, payload: dict, tenant_ctx: dict) -> dict:
    """Core domain logic for MP-Cashflow-Arbitrage-Optimizer."""
    amount = _to_decimal(payload.get("transaction_amount", 0))
    coc_monthly = float(payload.get("merchant_cost_of_capital_monthly", 0.018))
    
    if action == "calculate_optimal_liberation_window":
        base_fee = _get_fee_structure(payload.get("fee_structure_id", ""), payload.get("is_pix_transaction", False))
        # D+0 fee: base + 2% anticipation fee
        d0_fee_rate = base_fee + Decimal("0.0200")
        d14_fee_rate = base_fee
        
        net_d0 = amount * (Decimal("1") - d0_fee_rate)
        net_d14 = amount * (Decimal("1") - d14_fee_rate)
        coc_d14 = _calculate_cost_of_capital(net_d14, coc_monthly, 14)
        
        return {
            "optimal_window": "D+0" if net_d0 > (net_d14 - coc_d14) else "D+14",
            "breakdown": {
                "net_d0": float(net_d0.quantize(Decimal("0.0001"))),
                "net_d14_adjusted": float((net_d14 - coc_d14).quantize(Decimal("0.0001"))),
                "opportunity_cost_d14": float(coc_d14.quantize(Decimal("0.0001")))
            }
        }

    elif action == "reconcile_net_settlement_variance":
        expected = _to_decimal(payload.get("expected_net_payout", 0))
        actual = _to_decimal(payload.get("actual_payout", 0))
        variance = actual - expected
        return {
            "variance": float(variance.quantize(Decimal("0.0001"))),
            "status": "MATCHED" if abs(variance) < Decimal("0.01") else "DISCREPANCY_DETECTED",
            "reconciliation_timestamp": datetime.now(timezone.utc).isoformat()
        }

    elif action == "flag_fee_leakage_anomalies":
        fee_paid = _to_decimal(payload.get("fee_paid", 0))
        expected_fee = amount * _get_fee_structure(payload.get("fee_structure_id", ""), False)
        return {
            "is_anomaly": fee_paid > (expected_fee * Decimal("1.05")),
            "leakage_amount": float(max(Decimal("0"), fee_paid - expected_fee).quantize(Decimal("0.0001")))
        }

    raise ValueError(f"Unsupported action: {action}")

def handle_webhook(event_type: str, payload: dict, tenant_ctx: dict) -> dict:
    """Classifies and processes Mercado Pago webhook events."""
    valid_events = ["payment.created", "payment.updated", "invoice.payment_failed", "PAYMENT_OVERDUE"]
    if event_type not in valid_events:
        return {"handled": False, "event_type": event_type, "reason": "unsupported_event"}
    
    analysis = {}
    if event_type == "invoice.payment_failed":
        analysis = execute_action("flag_fee_leakage_anomalies", {
            "transaction_amount": payload.get("amount", 0),
            "fee_paid": payload.get("fee_paid", 0),
            "fee_structure_id": payload.get("fee_structure_id", "standard_checkout_pro")
        }, tenant_ctx)
        
    return {
        "handled": True,
        "event_type": event_type,
        "processed_at": datetime.now(timezone.utc).isoformat(),
        "analysis": analysis
    }