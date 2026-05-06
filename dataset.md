# --- TRANSACTION FEATURES (5) ---
# transaction_id        : Unique transaction identifier
# timestamp_utc         : Transaction timestamp in UTC format
# amount_aed            : Transaction amount in AED (UAE Dirham)
# currency              : Currency code (AED)
# payment_method        : Payment type (card, bank_transfer, apple_pay, etc.)

# --- DEVICE FEATURES (2) ---
# device_type           : User device (desktop, mobile)
# browser               : Browser used (Chrome, Safari, Firefox, etc.)

# --- MERCHANT FEATURES (3) ---
# merchant_category     : Category (Pharmacy, Groceries, Beauty, Electronics, etc.)
# items_count           : Number of items purchased
# avg_item_price        : Average price per item

# --- GEOGRAPHIC FEATURES (5) ---
# shipping_city         : Shipping destination city
# billing_city          : Billing address city
# shipping_billing_match: 1 if shipping matches billing, 0 otherwise
# ip_address            : User's IP address
# ip_risk_score         : Risk score based on IP (0-100)

# --- CARD FEATURES (4) ---
# card_present          : 1 if physical card present, 0 for online
# bin_country           : Card issuing country (AE, SA, PK, EG, etc.)
# card_age_days         : Age of card in days
# card_country_match    : 1 if card country matches billing country

# --- USER FEATURES (6) ---
# user_id               : Unique user identifier
# email_domain          : Email provider (gmail.com, outlook.com, etc.)
# user_prev_chargebacks : Number of previous chargebacks
# user_is_high_risk     : 1 if user flagged as high risk
# user_account_age_days : Age of user account in days
# data_source           : Data origin (synthetic:ecom-fraud-uae-v1)

# --- TEMPORAL FEATURES (4) ---
# transactions_last_24h : Number of transactions in last 24 hours
# transactions_last_1h  : Number of transactions in last 1 hour
# local_hour            : Local hour of transaction (0-23)
# odd_hour              : 1 if transaction at unusual hour (2-5 AM)

# --- FRAUD LABELS (7) ---
# is_fraud              : TARGET VARIABLE (0 = legit, 1 = fraud)
# fraud_flag_ip         : 1 if fraud due to suspicious IP
# fraud_flag_mismatch   : 1 if fraud due to address mismatch
# fraud_flag_velocity   : 1 if fraud due to high velocity
# fraud_flag_new_account: 1 if fraud due to new account
# fraud_flag_prev_cb    : 1 if fraud due to previous chargebacks
# fraud_flag_odd_hour   : 1 if fraud due to odd hour transaction

