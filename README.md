# MP-Cashflow-Arbitrage-Optimizer (MERCADOPAGO)

Automates the selection of optimal liberation windows (D+0 vs D+14) by calculating real-time cost-of-capital against net settlement fees, preventing margin erosion on high-volume PIX and credit transactions.

- **Live Cloud Console & OAuth Install:** https://www.cronorio.com.br/platform-hub/apps/mercadopago/mp-cashflow-arbitrage-optimizer
- **REST Execution Endpoint:** `https://www.cronorio.com.br/platform-hub/api/mercadopago/mp-cashflow-arbitrage-optimizer/execute`
- **Webhook Receiver:** `https://www.cronorio.com.br/platform-hub/webhooks/mercadopago/mp-cashflow-arbitrage-optimizer`
- **Commercial License (Stripe / PIX):** https://www.cronorio.com.br/venture-studio/apps/mp-cashflow-arbitrage-optimizer/checkout.php?plan=Pro&amount=79

## Run Tests Locally
```bash
pytest test_handler.py -v
```
