# 1More Driver Payouts — RazorpayX

Payout driver ki eligible earnings ko 1More ke funded RazorpayX account se driver ke bank account ya UPI ID par bhejta hai. Driver wallet, admin payout controls, PostgreSQL ledger aur payout worker codebase mein hain. Live account se pehla transfer abhi verify karna hai.

## Aapko bahar se kya arrange karna hai

| Cheez             | Aapka kaam                                                                                                                                                                                                                                                                                                     |
| ----------------- | -------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| RazorpayX account | Business account activate karo, KYC/bank verification complete karo aur API payouts enable karao. Live test ke liye source account mein transfer aur applicable charges cover karne ka balance rakho.                                                                                                          |
| Live credentials  | Vercel ke API project ke **Production secrets** mein `RAZORPAY_X_KEY_ID`, `RAZORPAY_X_KEY_SECRET` aur `RAZORPAY_X_SOURCE_ACCOUNT` set karo. Source value dashboard ka woh Account Number ya Customer Identifier hai jo Payout API ke `account_number` mein jaata hai. Secrets chat ya Git mein share mat karo. |
| IP allowlist      | API ke outgoing static IPs RazorpayX mein allowlist karo. Agar hosting par static IP setup pending hai, hosting owner ko usse enable karna hoga.                                                                                                                                                               |
| Pehla live payout | Ek authorized driver/test beneficiary aur chhota test amount approve karo. Admin Payout Settings mein cadence, minimum amount aur approval rules confirm karo.                                                                                                                                                 |

[RazorpayX API setup](https://github.com/razorpay/markdown-docs/blob/master/api/x.md) · [Funding account aur allowlisting](https://github.com/razorpay/markdown-docs/blob/master/x/payouts/best-practices.md) · [Vercel Static IPs](https://vercel.com/changelog/static-ips-are-now-available-for-more-secure-connectivity)

## Main kya karunga

- Existing setup aur worker reuse karunga. API driver ke saved bank/UPI details se RazorpayX Contact aur Fund Account banayegi. Admin aur driver ko masked details aur payout status dikhenge.
- Ek hi Vercel cron **05:00 IST** par due cycle check karega. Admin daily, weekly ya monthly cadence choose karega. Ledger se eligible earnings, applicable commission aur approved adjustments calculate honge. Driver ko pehle mil chuka cash dobara transfer nahi hoga.
- API ledger mein amount hold karegi aur ek saved idempotency key se payout submit karegi. Existing worker RazorpayX status poll karega. Success par hold settle, confirmed failure/reversal par release, aur unclear result par reconciliation hoga. Pehle isolated checks, phir aapki approval ke baad live test ka amount, status aur provider reference match karunga.

## Architecture aur environments

```mermaid
flowchart LR
    subgraph test["Local / QA"]
        T["NestJS API + isolated PostgreSQL"] --> M["RazorpayX mock"]
    end
    subgraph prod["Production"]
        D["Driver wallet / Admin payouts"] --> A["NestJS API on Vercel"]
        C["Single cron · 05:00 IST"] --> A
        A <--> P["PostgreSQL ledger"]
    end
    A <-->|"Submit / check via allowlisted IP"| R["RazorpayX Live"]
    R --> B["Driver bank / UPI"]
```

Current worker live RazorpayX credentials expect karta hai. Provider Test Mode use karna ho to pehle separate test-mode support wire karunga. Current payout flow polling use karta hai, isliye payout webhook setup go-live dependency nahi hai.
