"""
Dataset Augmenter - Advanced Version
Injects specific synthetic transactions to verify fraud detection scenarios.
Updated to ensure all scenarios have history within the 5-minute velocity window.
Scenarios 5 and 6 removed per user request.
Fixed inconsistent history amounts.
"""

import pandas as pd
import random
from datetime import datetime, timedelta
import os

# Constants for Numeric ID ranges
SYNTHETIC_USER_START_ID = 9000000
SYNTHETIC_TXN_START_ID = 900000000

def augment_dataset(input_path="uae_ecom_fraud_100k.csv", output_path="uae_ecom_fraud_100k.csv"):
    if not os.path.exists(input_path):
        print(f"Error: {input_path} not found.")
        return

    print(f"Loading {input_path}...")
    df = pd.read_csv(input_path)
    
    # Pre-cleanup info
    print(f"Original Row Count: {len(df)}")
    
    # Convert IDs to maintain consistency
    df['user_id'] = pd.to_numeric(df['user_id'], errors='coerce')
    df['transaction_id'] = pd.to_numeric(df['transaction_id'], errors='coerce')
    df = df.dropna(subset=['user_id', 'transaction_id'])
    df['user_id'] = df['user_id'].astype(int)
    df['transaction_id'] = df['transaction_id'].astype(int)
    
    # Cleanup previous synthetic data
    df = df[df['user_id'] != 100002]
    df = df[df['user_id'] < SYNTHETIC_USER_START_ID]
    
    print(f"Row Count after cleanup: {len(df)}")
    
    if len(df) > 0:
        base_row = df.iloc[0].to_dict()
    else:
        print("Error: Dataset is empty after cleanup!")
        return
        
    base_time = datetime.utcnow() - timedelta(days=60)
    
    new_rows = []
    current_txn_id = SYNTHETIC_TXN_START_ID
    
    uae_cities = ["Dubai", "Abu Dhabi", "Sharjah", "Ajman", "Ras Al Khaimah", "Fujairah"]
    categories = ["Electronics", "Fashion", "Groceries", "Digital Goods", "Travel", "Jewelry"]
    
    # Helper to create a user's transactions
    def create_user_txns(user_id, count, start_amount=100.0, is_fraud=True, 
                         scenario_type="NORMAL", user_city=None, history_mode=False):
        nonlocal current_txn_id
        rows = []
        if not user_city:
            user_city = random.choice(uae_cities)
        
        for i in range(count):
            row = base_row.copy()
            
            # Default normal behavior
            amount = start_amount * random.uniform(0.9, 1.1)
            fraud_flag = 0
            cat = random.choice(categories)
            ship_city = user_city
            bill_city = user_city
            match = True
            country_match = True
            odd_hour = False
            local_hour = 14 # Afternoon
            
            # Scenario overrides
            if is_fraud and not history_mode:
                fraud_flag = 1
                if scenario_type == "VELOCITY":
                    cat = "Digital Goods"
                elif scenario_type == "SPIKE":
                    amount = start_amount 
                elif scenario_type == "MISMATCH":
                    ship_city = "London"
                    match = False
                    country_match = False
                elif scenario_type == "ODD_HOUR":
                    local_hour = 3
                    odd_hour = True
            
            row.update({
                "transaction_id": current_txn_id,
                "user_id": user_id,
                "timestamp_utc": base_time.isoformat() + "Z", # Placeholder
                "merchant_category": cat,
                "shipping_city": ship_city,
                "billing_city": bill_city,
                "shipping_billing_match": match,
                "card_country_match": country_match,
                "is_fraud": fraud_flag,
                "avg_item_price": start_amount if history_mode else amount, 
                "amount_aed": start_amount if history_mode else amount, 
                "transactions_last_1h": 0,
                "transactions_last_24h": 0,
                "fraud_flag_velocity": 1 if scenario_type == "VELOCITY" and not history_mode else 0,
                "fraud_flag_mismatch": 1 if scenario_type == "MISMATCH" and not history_mode else 0,
                "fraud_flag_ip": 1 if scenario_type == "SPIKE" and not history_mode else 0,
                "fraud_flag_odd_hour": 1 if scenario_type == "ODD_HOUR" and not history_mode else 0,
                "fraud_flag_new_account": 1 if scenario_type == "NEW_ACCOUNT" and not history_mode else 0,
                "ip_risk_score": 0.1 if history_mode or not is_fraud else 0.8,
                "user_account_age_days": 365,
                "user_is_high_risk": 0,
                "local_hour": local_hour,
                "odd_hour": odd_hour
            })
            current_txn_id += 1
            rows.append(row)
        return rows

    # ==========================================
    # 1. NORMAL TRANSACTIONS (5 Users)
    # ==========================================
    # IDs: 9000001 - 9000005
    for i in range(5):
        normal_uid = SYNTHETIC_USER_START_ID + 1 + i
        norm_rows = create_user_txns(normal_uid, 5, 200.0, is_fraud=False)
        for idx, r in enumerate(norm_rows):
            # Spread transactions naturally over time for realistic behavior
            if idx == 4:
                t = base_time # Target (NOW)
            elif idx == 3:
                t = base_time - timedelta(days=7) # 1 week ago
            elif idx == 2:
                t = base_time - timedelta(days=14) # 2 weeks ago
            elif idx == 1:
                t = base_time - timedelta(days=21) # 3 weeks ago
            else:
                t = base_time - timedelta(days=30) # 1 month ago
                
            r['timestamp_utc'] = t.isoformat() + "Z"
        new_rows.extend(norm_rows)

    # ==========================================
    # 2. HIGH VELOCITY (7-8 Users)
    # ==========================================
    # IDs: 9000010+
    for i in range(8):
        uid = SYNTHETIC_USER_START_ID + 10 + i
        
        # History
        hist_rows = create_user_txns(uid, 3, 100.0, is_fraud=False, history_mode=True)
        for h_idx, r in enumerate(hist_rows):
            t = base_time - timedelta(minutes=15 + h_idx*10) 
            r['timestamp_utc'] = t.isoformat() + "Z"
        
        # Attack
        count = random.randint(10, 15)
        attack_rows = create_user_txns(uid, count, 150.0, is_fraud=True, scenario_type="VELOCITY")
        for a_idx, r in enumerate(attack_rows):
            # Spread 15 txns over 4 minutes -> ~15s apart
            # Start at T-4m so they are all in 5min window
            t = base_time - timedelta(minutes=4) + timedelta(seconds=a_idx*15)
            r['timestamp_utc'] = t.isoformat() + "Z"
            r['transactions_last_1h'] = a_idx + 1
        
        new_rows.extend(hist_rows + attack_rows)

    # ==========================================
    # 3. AMOUNT SPIKE (5 Users)
    # ==========================================
    # IDs: 9000030+
    spike_configs = [25000.0, 18000.0, 12000.0, 9000.0, 30000.0]
    for i, amt in enumerate(spike_configs):
        uid = SYNTHETIC_USER_START_ID + 30 + i
        
        hist_rows = create_user_txns(uid, 4, 200.0, is_fraud=False, history_mode=True)
        for h_idx, r in enumerate(hist_rows):
            if h_idx == 3:
                # 1 txn in window
                t = base_time - timedelta(minutes=2)
            else:
                t = base_time - timedelta(days=3-h_idx)
            r['timestamp_utc'] = t.isoformat() + "Z"
            r['avg_item_price'] = 200.0
            
        # The SPIKE
        spike_rows = create_user_txns(uid, 1, amt, is_fraud=True, scenario_type="SPIKE")
        spike_rows[0]['timestamp_utc'] = base_time.isoformat() + "Z"
        spike_rows[0]['avg_item_price'] = 200.0
        
        new_rows.extend(hist_rows + spike_rows)

    # ==========================================
    # 4. GEOGRAPHIC MISMATCH (5 Users)
    # ==========================================
    # IDs: 9000040+
    mismatch_cities = [("Dubai", "London"), ("Abu Dhabi", "New York"), ("Sharjah", "Paris"), 
                       ("Ajman", "Riyadh"), ("Dubai", "Moscow")]
    
    for i, (ship, bill) in enumerate(mismatch_cities):
        uid = SYNTHETIC_USER_START_ID + 40 + i
        
        home_city = ship 
        hist_rows = create_user_txns(uid, 4, 300.0, is_fraud=False, history_mode=True, user_city=home_city)
        for h_idx, r in enumerate(hist_rows):
            if h_idx == 3:
                # 1 txn in window
                t = base_time - timedelta(minutes=4)
            else:
                t = base_time - timedelta(days=2) + timedelta(hours=h_idx*6)
            r['timestamp_utc'] = t.isoformat() + "Z"
            
        # The MISMATCH
        bad_rows = create_user_txns(uid, 1, 1200.0, is_fraud=True, scenario_type="MISMATCH")
        bad_row = bad_rows[0]
        bad_row['timestamp_utc'] = base_time.isoformat() + "Z"
        bad_row['shipping_city'] = ship
        bad_row['billing_city'] = bill 
        bad_row['shipping_billing_match'] = False
        bad_row['card_country_match'] = False
        
        new_rows.extend(hist_rows + bad_rows)

    # Convert and Save
    new_df = pd.DataFrame(new_rows)
    flag_cols = [c for c in new_df.columns if 'flag' in c or 'is_fraud' in c or 'user_is_high_risk' in c]
    for c in flag_cols:
        new_df[c] = new_df[c].astype(int)
        
    augmented_df = pd.concat([df, new_df], ignore_index=True)
    augmented_df.to_csv(output_path, index=False)
    
    print(f"✅ Successfully added {len(new_rows)} synthetic transactions with 5-min window history!")
    print(f"✅ Saved to {output_path}")

if __name__ == "__main__":
    augment_dataset()
