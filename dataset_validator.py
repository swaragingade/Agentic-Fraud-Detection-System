"""
Dataset Validator - Validates our AI agents against the UAE E-Commerce Fraud dataset
Matches scenarios from fraud_demo.py using real data from the dataset.
Updated to randomize users for each scenario.
Scenarios 5 and 6 removed per user request.
Now simulates Customer Profile Topic injection.
"""

import pandas as pd
import time
import random
import json
from datetime import datetime, timedelta
from colorama import Fore, Style, init
from models import Transaction
from production_coordinator import ProductionAgentCoordinator
import traceback
from kafka import KafkaProducer
import config

# Initialize colorama
init(autoreset=True)


class DatasetValidator:
    """Validates AI agent predictions against labeled fraud dataset using scenario-based testing"""
    
    def __init__(self, csv_path: str = "uae_ecom_fraud_100k.csv"):
        """Initialize the validator with dataset path"""
        print(f"{Fore.CYAN}{'='*80}")
        print(f"{Fore.CYAN}📊 DATASET VALIDATOR - UAE E-Commerce Fraud Dataset")
        print(f"{Fore.CYAN}{'='*80}{Style.RESET_ALL}\n")
        
        # Load dataset
        print(f"Loading dataset: {csv_path}...")
        try:
            self.df = pd.read_csv(csv_path)
        except Exception as e:
            print(f"{Fore.RED}Error loading dataset: {e}")
            self.df = pd.DataFrame()
            return
        
        # Ensure robust types
        self.df['is_fraud'] = pd.to_numeric(self.df['is_fraud'], errors='coerce').fillna(0).astype(int)
        
        # specific fix for flag columns
        flag_cols = [
            'fraud_flag_velocity', 'fraud_flag_ip', 'fraud_flag_mismatch',
            'fraud_flag_odd_hour', 'fraud_flag_new_account', 'fraud_flag_prev_cb'
        ]
        for col in flag_cols:
             if col in self.df.columns:
                 self.df[col] = pd.to_numeric(self.df[col], errors='coerce').fillna(0).astype(int)
        
        print(f"✅ Loaded {len(self.df):,} transactions")
        print(f"   Fraud cases: {self.df['is_fraud'].sum():,} ({self.df['is_fraud'].mean()*100:.2f}%)")
        print(f"   Legitimate: {len(self.df) - self.df['is_fraud'].sum():,}")
        
        # Initialize coordinator
        try:
            self.coordinator = ProductionAgentCoordinator()
        except Exception as e:
            print(f"{Fore.RED}CRITICAL ERROR initializing coordinator: {e}{Style.RESET_ALL}")
            traceback.print_exc()
            self.coordinator = None
        
        # Initialize Kafka producer for publishing transactions
        try:
            self.producer = KafkaProducer(
                bootstrap_servers=config.KAFKA_BOOTSTRAP_SERVERS,
                value_serializer=lambda v: json.dumps(v).encode('utf-8'),
                key_serializer=lambda k: k.encode('utf-8') if k else None
            )
            print(f"{Fore.GREEN}✅ Kafka producer initialized{Style.RESET_ALL}")
        except Exception as e:
            print(f"{Fore.YELLOW}⚠️  Kafka not available: {e}{Style.RESET_ALL}")
            self.producer = None
        
        # Results storage
        self.results = []
    
    def map_to_transaction(self, row: pd.Series) -> Transaction:
        """Map dataset row to our Transaction model"""
        location = f"{row['shipping_city']}, UAE"
        
        # Convert AED to INR (1 AED ≈ 22.5 INR)
        amount_inr = float(row['amount_aed']) * 22.5
        
        return Transaction(
            transaction_id=str(row['transaction_id']),
            # Handle 'Z' suffix for UTC if present (Python 3.8 workaround)
            timestamp=str(row['timestamp_utc']).replace('Z', '+00:00'),
            customer_id=str(row['user_id']),
            amount=amount_inr,
            currency="INR",
            merchant_name=f"{row['merchant_category']} Store",
            merchant_category=str(row['merchant_category']),
            location=location,
            payment_method=str(row['payment_method']),
            shipping_city=str(row['shipping_city']),
            billing_city=str(row['billing_city']),
            ip_risk_score=float(row['ip_risk_score']),
            account_age_days=int(row['user_account_age_days']),
            is_high_risk_user=bool(row['user_is_high_risk']),
            velocity_1h=int(row['transactions_last_1h']),
            is_odd_hour=bool(row['odd_hour']),
            avg_item_price=float(row['avg_item_price']) * 22.5
        )
    
    def scenario_1_normal_transaction(self):
        """
        Scenario 1: Normal Transaction
        """
        print(f"\n{Fore.CYAN}{'='*80}")
        print(f"{Fore.CYAN}📊 SCENARIO 1: NORMAL TRANSACTION (From Dataset)")
        print(f"{Fore.CYAN}{'='*80}{Style.RESET_ALL}\n")
        
        # Synthetic Normal Users (9000001-9000005)
        possible_ids = list(range(9000001, 9000006))
        random.shuffle(possible_ids)
        
        customer_txns = pd.DataFrame()
        for t in possible_ids:
            customer_txns = self.df[self.df['user_id'] == t].sort_values('timestamp_utc')
            if len(customer_txns) > 0: break
        
        if len(customer_txns) == 0:
            # Fallback to random legitimate from whole dataset
            legit_df = self.df[
                (self.df['is_fraud'] == False) & 
                (self.df['user_is_high_risk'] == False)
            ]
            if len(legit_df) > 0:
                row = legit_df.sample(1).iloc[0]
                tx = self.map_to_transaction(row)
                self._analyze_single(tx, False)
            return

        print(f"{Fore.GREEN}Description:{Style.RESET_ALL}")
        print(f"  Simulating normal user history and current transaction.")
        print(f"  Ground Truth: ✅ LEGITIMATE")
        print(f"  Expected: LOW RISK → APPROVED\n")
        
        # Pass False for expect_fraud to ensure loose spacing
        self._replay_and_analyze(customer_txns, expect_fraud=False)

    def scenario_2_high_velocity(self):
        """
        Scenario 2: High Velocity Attack
        """
        print(f"\n{Fore.CYAN}{'='*80}")
        print(f"{Fore.CYAN}📊 SCENARIO 2: HIGH VELOCITY ATTACK (From Dataset)")
        print(f"{Fore.CYAN}{'='*80}{Style.RESET_ALL}\n")
        
        # Range: 9000010 - 9000017
        possible_ids = list(range(9000010, 9000018))
        random.shuffle(possible_ids)
        
        customer_txns = pd.DataFrame()
        for t in possible_ids:
            customer_txns = self.df[self.df['user_id'] == t].sort_values('timestamp_utc')
            if len(customer_txns) > 0: break
            
        if len(customer_txns) == 0:
             # Fallback
             customer_txns = self.df[self.df['user_id'] == "TEST_USER_VELOCITY_1"].sort_values('timestamp_utc')
            
        if len(customer_txns) == 0:
            print(f"{Fore.RED}Synthetic Velocity User not found! Run augment_dataset.py first.{Style.RESET_ALL}")
            return
            
        print(f"{Fore.RED}Description:{Style.RESET_ALL}")
        print(f"  Simulated Attack: Customer {customer_txns.iloc[0]['user_id']} making {len(customer_txns)} transactions")
        print(f"  Ground Truth: 🚨 FRAUD (Velocity Attack)")
        print(f"  Expected: HIGH RISK → BLOCKED (Score should increase)\n")
        
        self._replay_and_analyze(customer_txns, True)
    
    def scenario_3_amount_spike(self):
        """
        Scenario 3: Unusual Amount Spike
        """
        print(f"\n{Fore.CYAN}{'='*80}")
        print(f"{Fore.CYAN}📊 SCENARIO 3: UNUSUAL AMOUNT SPIKE (From Dataset)")
        print(f"{Fore.CYAN}{'='*80}{Style.RESET_ALL}\n")
        
        # Range: 9000030 - 9000034
        possible_ids = list(range(9000030, 9000035))
        random.shuffle(possible_ids)
        
        customer_txns = pd.DataFrame()
        for t in possible_ids:
            customer_txns = self.df[self.df['user_id'] == t].sort_values('timestamp_utc')
            if len(customer_txns) > 0: break
        
        if len(customer_txns) == 0:
            print(f"{Fore.RED}No high-amount fraud cases found{Style.RESET_ALL}")
            return
        
        print(f"{Fore.RED}Description:{Style.RESET_ALL}")
        print(f"  User {customer_txns.iloc[0]['user_id']} history vs spike.")
        print(f"  Ground Truth: 🚨 FRAUD (Amount Spike)")
        print(f"  Expected: HIGH RISK → BLOCKED\n")
        
        self._replay_and_analyze(customer_txns, True)
    
    def scenario_4_geographic_mismatch(self):
        """
        Scenario 4: Geographic/Billing Mismatch
        """
        print(f"\n{Fore.CYAN}{'='*80}")
        print(f"{Fore.CYAN}📊 SCENARIO 4: GEOGRAPHIC MISMATCH (From Dataset)")
        print(f"{Fore.CYAN}{'='*80}{Style.RESET_ALL}\n")
        
        # Range: 9000040 - 9000044
        possible_ids = list(range(9000040, 9000045))
        random.shuffle(possible_ids)
        
        customer_txns = pd.DataFrame()
        for t in possible_ids:
            customer_txns = self.df[self.df['user_id'] == t].sort_values('timestamp_utc')
            if len(customer_txns) > 0: break
        
        if len(customer_txns) == 0:
            print(f"{Fore.RED}Mismatch fraud cases not found{Style.RESET_ALL}")
            return
        
        print(f"{Fore.RED}Description:{Style.RESET_ALL}")
        print(f"  User {customer_txns.iloc[0]['user_id']} Shipping != Billing.")
        print(f"  Ground Truth: 🚨 FRAUD (Geographic Mismatch)")
        print(f"  Expected: MEDIUM-HIGH RISK\n")
        
        self._replay_and_analyze(customer_txns, True)
    
    def scenario_5_ai_vs_ai(self):
        """
        Scenario 5: AI vs AI using dataset data
        """
        print(f"\n{Fore.CYAN}{'='*80}")
        print(f"{Fore.CYAN}🤖 SCENARIO 5: AI vs AI (Using Dataset Data)")
        print(f"{Fore.CYAN}{'='*80}{Style.RESET_ALL}\n")
        
        print(f"{Fore.MAGENTA}Description:{Style.RESET_ALL}")
        print(f"  • Red Team: 'Fraudster' AI generates attacks from dataset patterns")
        print(f"  • Blue Team: 'Production' System detects fraud")
        print(f"  • Loop: Both sides learn from each interaction")
        print(f"  Expected: Evolving attack/defense patterns\n")
        
        # Get fraud transactions from dataset
        fraud_txns = self.df[self.df['is_fraud'] == 1].copy()
        
        if len(fraud_txns) == 0:
            print(f"{Fore.RED}No fraud transactions found in dataset{Style.RESET_ALL}")
            return
        
        # Learning memory
        fraudster_learnings = []
        detector_learnings = []
        
        round_num = 0
        print(f"{Fore.YELLOW}Press Ctrl+C to stop the AI vs AI loop (or it will run 5 rounds)...{Style.RESET_ALL}\n")
        
        try:
            max_rounds = 5
            while round_num < max_rounds:
                round_num += 1
                print(f"\n{Fore.YELLOW}🥊 ROUND {round_num}/{max_rounds}: Generating Attack from Dataset...{Style.RESET_ALL}")
                
                # Fraudster adapts strategy based on learnings
                delay_multiplier = 1.0
                amount_variation = 1.0
                target_num_txns_adj = 0
                
                if fraudster_learnings:
                    print(f"{Fore.RED}Fraudster Strategy (learning from failures):{Style.RESET_ALL}")
                    for learning in fraudster_learnings[-2:]:
                        print(f"  📚 Learned: {learning}")
                        # Adapt based on what was learned
                        if "reduce velocity" in learning.lower():
                            delay_multiplier = 3.0  # Slow down attacks
                        if "fewer transactions" in learning.lower():
                            target_num_txns_adj = -2  # Use fewer txns
                        if "less progressive" in learning.lower():
                            amount_variation = 0.5  # Reduce amount jumps
                
                # Sample a random fraud user from dataset
                fraud_user_ids = fraud_txns['user_id'].unique()
                selected_user = random.choice(fraud_user_ids)
                user_txns = fraud_txns[fraud_txns['user_id'] == selected_user].sort_values('timestamp_utc')
                
                # Target 3-8 transactions (adapted by learning)
                base_num_txns = random.randint(3, 8)
                target_count = max(3, base_num_txns + target_num_txns_adj)
                
                # Prepare transaction list (mix of real and synthetic if needed)
                selected_txns_rows = []
                
                # Add real transactions
                for _, row in user_txns.head(target_count).iterrows():
                    selected_txns_rows.append(self.map_to_transaction(row))
                
                # If we don't have enough real transactions, GENERATE synthetic ones to complete the attack
                # This simulates the AI "generating" new attacks based on the pattern
                while len(selected_txns_rows) < target_count:
                    # Clone the last transaction
                    last_tx = selected_txns_rows[-1]
                    
                    # Create a new synthetic transaction based on the last one
                    new_tx = Transaction(
                        transaction_id=f"GEN_{last_tx.transaction_id}_{len(selected_txns_rows)}",
                        timestamp=datetime.now().isoformat(), # Use current time (FRESH)
                        customer_id=last_tx.customer_id,
                        amount=last_tx.amount * (0.9 + random.random() * 0.2), # Slight variation
                        currency=last_tx.currency,
                        merchant_name=last_tx.merchant_name,
                        merchant_category=last_tx.merchant_category,
                        location=last_tx.location,
                        payment_method=last_tx.payment_method,
                        shipping_city=last_tx.shipping_city,
                        billing_city=last_tx.billing_city,
                        ip_risk_score=last_tx.ip_risk_score,
                        account_age_days=last_tx.account_age_days,
                        is_high_risk_user=last_tx.is_high_risk_user,
                        velocity_1h=last_tx.velocity_1h + 1,
                        is_odd_hour=last_tx.is_odd_hour,
                        avg_item_price=last_tx.avg_item_price
                    )
                    selected_txns_rows.append(new_tx)
                
                num_txns = len(selected_txns_rows)
                print(f"\nExecuting {num_txns} transaction(s) from user {selected_user}...")
                print(f"  ({len(user_txns)} real, {num_txns - len(user_txns)} generated)")
                print(f"  Delay multiplier: {delay_multiplier}x, Amount variation: {amount_variation}x\n")
                
                base_time = datetime.now()
                amounts = []
                round_results = []
                
                for idx, tx in enumerate(selected_txns_rows):
                    # We already have Transaction objects, no need to map
                    # tx = self.map_to_transaction(row) <-- REMOVED
                    
                    # Apply learned adaptations
                    base_delay = 30 * delay_multiplier
                    tx_time = base_time + timedelta(seconds=idx * base_delay)
                    tx.timestamp = tx_time.isoformat()
                    tx.transaction_id = f"AI_R{round_num}_{idx+1:03d}"
                    
                    # Vary amounts based on learning
                    if amount_variation < 1.0:
                        tx.amount = tx.amount * (0.8 + random.random() * 0.4)  # More variation
                    
                    amounts.append(tx.amount)
                    
                    print(f"  Tx {idx+1}/{num_txns}: ₹{tx.amount:,.2f} at {tx.merchant_name} [{tx.timestamp[11:19]}]")
                    
                    # Publish to Kafka
                    self._publish_transaction(tx)
                    
                    # Analyze EVERY transaction
                    if self.coordinator:
                        print(f"    {Fore.CYAN}Analyzing...{Style.RESET_ALL}", end="\r")
                        decision, confidence = self.coordinator.analyze_transaction(tx)
                        
                        # Route decision to appropriate Kafka topic
                        self._route_decision(decision, confidence)
                        
                        detected = decision.final_score > 60
                        result_icon = "🚨" if detected else "✅"
                        print(f"    {result_icon} Score: {decision.final_score:.1f}% | {decision.decision}           ")
                        
                        round_results.append({
                            'tx': tx,
                            'decision': decision,
                            'detected': detected,
                            'score': decision.final_score
                        })
                    
                    time.sleep(0.5)
                
                # --- End of Round Learning ---
                print(f"\n{Fore.YELLOW}{'='*80}")
                print(f"🎯 ROUND {round_num} OUTCOME SUMMARY")
                print(f"{'='*80}{Style.RESET_ALL}\n")
                
                detected_count = sum(1 for r in round_results if r['detected'])
                max_score = max(r['score'] for r in round_results) if round_results else 0
                
                if detected_count > 0:
                    print(f"{Fore.RED}🚨 FRAUD DETECTED! ({detected_count}/{num_txns} transactions flagged){Style.RESET_ALL}")
                    print(f"  Max Risk Score: {max_score:.1f}%")
                    
                    # Fraudster learns from detection (find the one that got caught or highest score)
                    worst_case = max(round_results, key=lambda x: x['score'])
                    learning = self._extract_fraudster_learning(worst_case['decision'], amounts, num_txns)
                    fraudster_learnings.append(learning)
                    
                    print(f"{Fore.RED}📚 Fraudster Learning: {learning}{Style.RESET_ALL}\n")
                    
                    # Detector learns
                    detector_learning = f"Successfully detected: {detected_count}/{num_txns} txns, Peak risk: {max_score:.1f}%"
                    detector_learnings.append(detector_learning)
                    print(f"{Fore.GREEN}📚 Detector Learning: {detector_learning}{Style.RESET_ALL}\n")
                    
                    final_decision = worst_case['decision']
                else:
                    print(f"{Fore.GREEN}✅ ATTACK SUCCESSFUL (Evaded Detection){Style.RESET_ALL}")
                    print(f"  Max Risk Score: {max_score:.1f}% (Threshold: 60%)")
                    
                    # Fraudster reinforces success
                    fraudster_learnings.append("strategy successful - maintain pattern")
                    
                    detector_learning = f"Missed attack sequence of {num_txns} txns - max score {max_score:.1f}%"
                    detector_learnings.append(detector_learning)
                    print(f"{Fore.YELLOW}📚 Detector Learning: {detector_learning}{Style.RESET_ALL}\n")
                    
                    final_decision = round_results[-1]['decision'] if round_results else None
                
                # Update dashboard
                if final_decision:
                    self._publish_learning_feedback(round_num, fraudster_learnings, detector_learnings, final_decision)
                
                time.sleep(2)  # Pause between rounds
        
        except KeyboardInterrupt:
            print(f"\n\n{Fore.YELLOW}Training stopped by user after {round_num} rounds.{Style.RESET_ALL}")
        
        # Final summary
        print(f"\n{Fore.CYAN}{'='*80}")
        print(f"🏁 AI vs AI SUMMARY ({round_num} rounds)")
        print(f"{'='*80}{Style.RESET_ALL}\n")
        
        print(f"{Fore.RED}Fraudster Learnings ({len(fraudster_learnings)} total):{Style.RESET_ALL}")
        for i, learning in enumerate(fraudster_learnings, 1):
            print(f"  {i}. {learning}")
        
        print(f"\n{Fore.GREEN}Detector Learnings ({len(detector_learnings)} total):{Style.RESET_ALL}")
        for i, learning in enumerate(detector_learnings, 1):
            print(f"  {i}. {learning}")
        
        print(f"\n{Fore.YELLOW}💡 Both systems learned from real dataset patterns!{Style.RESET_ALL}\n")
    
    def _extract_fraudster_learning(self, decision, amounts, num_txns):
        """Extract what fraudster should learn from detection"""
        learnings = []
        
        if decision.final_score > 80:
            learnings.append("reduce velocity")
        if num_txns > 5:
            learnings.append("use fewer transactions")
        if len(amounts) > 1 and max(amounts) / min(amounts) > 3:
            learnings.append("make amounts less progressive")
        
        if not learnings:
            learnings.append("use different merchant categories")
        
        return ", ".join(learnings)
    
    def _route_decision(self, decision, confidence):
        """Route decision to appropriate Kafka topic"""
        if not self.producer:
            return
        
        # Helper to safely extract finding
        def extract_finding(entry):
            try:
                analysis = entry.get("analysis", {})
                if isinstance(analysis, dict):
                    findings = analysis.get("key_findings", [])
                    if isinstance(findings, list) and len(findings) > 0:
                        return str(findings[0])
                return ""
            except:
                return ""
                
        decision_data = {
            "transaction_id": decision.transaction_id,
            "timestamp": decision.timestamp,
            "final_score": decision.final_score,
            "decision": decision.decision,
            "confidence": confidence,
            "agent_insights": [
                {
                    "agent": entry.get("agent", "Unknown"),
                    "score": entry.get("analysis", {}).get("score", 0) if isinstance(entry.get("analysis"), dict) else 0,
                    "finding": extract_finding(entry)
                }
                for entry in decision.agent_discussion if isinstance(entry, dict)
            ]
        }
        
        try:
            # Route based on score
            if decision.final_score >= 70:
                topic = 'fraud-alerts'
            elif decision.final_score <= 30:
                topic = 'legitimate-transactions'
            else:
                topic = 'human-review'
            
            self.producer.send(
                topic,
                key=decision.transaction_id,
                value=decision_data
            )
            self.producer.flush()
            print(f"{Fore.CYAN}📤 Routed to Kafka topic: {topic}{Style.RESET_ALL}")
        except Exception as e:
            pass  # Silently fail
    
    def _publish_learning_feedback(self, round_num, fraudster_learnings, detector_learnings, decision):
        """Publish learnings to Kafka and GAN Dashboard"""
        # Calculate scores
        discriminator_score = decision.final_score
        generator_score = 100 - decision.final_score
        
        # Extract agent scores
        agent_scores = {}
        for entry in decision.agent_discussion:
            if isinstance(entry, dict) and 'agent' in entry:
                agent_name = entry.get('agent', 'Unknown')
                analysis = entry.get('analysis', {})
                if isinstance(analysis, dict):
                    score = analysis.get('score', 50)
                else:
                    score = 50
                try:
                    agent_scores[agent_name] = min(100, max(0, float(score)))
                except:
                    agent_scores[agent_name] = 50
        
        feedback = {
            "round": round_num,
            "timestamp": datetime.now().isoformat(),
            "fraudster_learnings": fraudster_learnings,
            "detector_learnings": detector_learnings,
            "generator_score": generator_score,
            "discriminator_score": discriminator_score,
            "agent_scores": agent_scores,
            "decision": {
                "final_score": decision.final_score,
                "decision": decision.decision
            }
        }
        
        # Publish to Kafka
        if self.producer:
            try:
                self.producer.send('analysis-feedback', value=feedback)
                self.producer.flush()
            except Exception as e:
                pass
        
        # Send to GAN Dashboard
        try:
            import requests
            dashboard_data = {
                'round': round_num,
                'generator_score': generator_score,
                'discriminator_score': discriminator_score,
                'generator_learning': fraudster_learnings[-1] if fraudster_learnings else 'No learning',
                'discriminator_learning': detector_learnings[-1] if detector_learnings else 'No learning',
                'agent_scores': agent_scores
            }
            requests.post('http://localhost:5001/api/update', json=dashboard_data, timeout=2)
            print(f"{Fore.CYAN}📊 Dashboard updated: http://localhost:5001{Style.RESET_ALL}")
        except:
            pass  # Dashboard not running
    
    
    def _replay_and_analyze(self, customer_txns, expect_fraud):
        """Helper to replay user history and analyze the last transaction"""
        print(f"Processing {len(customer_txns)} transactions for user {customer_txns.iloc[0]['user_id']}...\n")
        
        # Local aggregator for profile building
        history_agg = {
            'total_amount': 0.0,
            'count': 0,
            'categories': set(),
            'locations': set(),
            'first_seen': None
        }

        for idx, (_, row) in enumerate(customer_txns.iterrows()):
            tx = self.map_to_transaction(row)
            is_last = (idx == len(customer_txns) - 1)
            
            # ADJUST TIMESTAMPS: 
            # Check if transaction is already fresh (synthetic/recent - within 5 min)
            is_fresh = False
            try:
                tx_dt = datetime.fromisoformat(tx.timestamp.replace('Z', '+00:00'))
                if tx_dt.tzinfo is None: tx_dt = tx_dt.replace(tzinfo=None)
                if abs((datetime.now() - tx_dt).total_seconds()) < 300: # Within 5 minutes only
                    is_fresh = True
            except:
                pass

            if is_fresh:
                # Trust the existing timestamp for truly current data
                pass 
            
            else:
                # For historical data, preserve the original dates from CSV
                # Don't apply time travel - just use the dates as they are
                pass
            
            # --- Update Local Profile Stats ---
            if history_agg['first_seen'] is None:
                history_agg['first_seen'] = tx.timestamp
            
            history_agg['total_amount'] += tx.amount
            history_agg['count'] += 1
            history_agg['categories'].add(tx.merchant_category)
            history_agg['locations'].add(tx.shipping_city) # Use city as proxy for location string
            
            # In production, this runs in a separate KStream/KTable app
            # We simulate it here by injecting the updated profile
            avg_amt = history_agg['total_amount'] / history_agg['count']
            
            # Determine primary location (simple logic: mostly used city)
            # For simplicity in replay, we just use the last one or 'Dubai'
            primary_loc = tx.shipping_city if history_agg['locations'] else "Dubai"
            
            profile = {
                'customer_id': tx.customer_id,
                'average_transaction_amount': avg_amt,
                'daily_spending_limit': 100000.0, # Default
                'transaction_categories': list(history_agg['categories']),
                'primary_location': primary_loc,
                'risk_level': 'LOW', # Default, could adapt based on history
                'total_transactions': history_agg['count'],
                'first_seen': history_agg['first_seen'],
                'last_seen': tx.timestamp
            }
            
            if self.coordinator and hasattr(self.coordinator.context_store, 'add_customer_profile'):
                 self.coordinator.context_store.add_customer_profile(profile)
            
            if is_last:
                print(f"\n{Fore.YELLOW}🚀 Analyzing TARGET transaction (Tx #{idx+1})...{Style.RESET_ALL}")
                print(f"  • Amount: ₹{tx.amount:,.2f}")
                print(f"  • City: {tx.shipping_city}")
                
                # Publish to Kafka
                self._publish_transaction(tx)
                
                if self.coordinator:
                    decision, confidence = self.coordinator.analyze_transaction(tx)
                    
                    # Route decision to appropriate Kafka topic
                    self._route_decision(decision, confidence)
                    
                    self._print_result(expect_fraud, decision.final_score > 50, decision.final_score, confidence)
                else:
                    print(f"{Fore.RED}Coordinator not initialized. Skipping analysis.{Style.RESET_ALL}")
            else:
                # Add to context
                # Parse timestamp to show actual date
                try:
                    tx_dt = datetime.fromisoformat(tx.timestamp.replace('Z', '+00:00'))
                    if tx_dt.tzinfo is None: tx_dt = tx_dt.replace(tzinfo=None)
                    date_str = tx_dt.strftime('%Y-%m-%d')
                except:
                    date_str = tx.timestamp.split('T')[0]
                
                print(f"  Tx {idx+1} (History): {date_str} | ₹{tx.amount:,.2f} | {tx.shipping_city} (Avg: ₹{avg_amt:,.0f})")
                
                # Publish to Kafka
                self._publish_transaction(tx)
                
                if self.coordinator:
                    self.coordinator.context_store.add_transaction(tx.to_dict())
                time.sleep(0.01) # Fast replay

    def _publish_transaction(self, tx):
        """Publish transaction to Kafka"""
        if not self.producer:
            return
        
        tx_data = {
            "transaction_id": tx.transaction_id,
            "timestamp": tx.timestamp,
            "customer_id": tx.customer_id,
            "amount": tx.amount,
            "currency": tx.currency,
            "merchant_name": tx.merchant_name,
            "merchant_category": tx.merchant_category,
            "location": tx.location,
            "payment_method": tx.payment_method
        }
        
        try:
            self.producer.send(
                'transactions',
                key=tx.transaction_id,
                value=tx_data
            )
            self.producer.flush()
        except Exception as e:
            pass  # Silently fail if Kafka not running
    
    def _analyze_single(self, tx, expect_fraud):
        print(f"\n{Fore.YELLOW}Analyzing single transaction...{Style.RESET_ALL}")
        
        # Publish to Kafka
        self._publish_transaction(tx)
        
        if self.coordinator:
            decision, confidence = self.coordinator.analyze_transaction(tx)
            
            # Route decision to appropriate Kafka topic
            self._route_decision(decision, confidence)
            
            self._print_result(expect_fraud, decision.final_score > 50, decision.final_score, confidence)
        else:
            print(f"{Fore.RED}Coordinator not initialized.{Style.RESET_ALL}")

    def _print_result(self, actual: bool, predicted: bool, score: float, confidence: float):
        """Print comparison result"""
        print(f"\n{Fore.GREEN}{'='*80}")
        print(f"{Fore.GREEN}📊 VERDICT COMPARISON")
        print(f"{Fore.GREEN}{'='*80}{Style.RESET_ALL}\n")
        
        print(f"Ground Truth (Dataset):  {'🚨 FRAUD' if actual else '✅ LEGITIMATE'}")
        print(f"Model Prediction:        {'🚨 FRAUD' if predicted else '✅ APPROVED'} (Score: {score:.1f}%)")
        print(f"Confidence:              {confidence:.1f}%")
        
        if actual == predicted:
            if actual:
                print(f"\n{Fore.GREEN}✅ CORRECT! Model correctly identified FRAUD{Style.RESET_ALL}")
            else:
                print(f"\n{Fore.GREEN}✅ CORRECT! Model correctly approved legitimate transaction{Style.RESET_ALL}")
        else:
            if predicted and not actual:
                print(f"\n{Fore.YELLOW}❌ FALSE POSITIVE: Model flagged legitimate as fraud{Style.RESET_ALL}")
            else:
                print(f"\n{Fore.RED}❌ FALSE NEGATIVE: Model missed the fraud!{Style.RESET_ALL}")
        
        input(f"\n{Fore.CYAN}Press Enter to continue...{Style.RESET_ALL}")


def main():
    """Main entry point for dataset validation"""
    print(f"\n{Fore.CYAN}{'='*80}")
    print(f"{Fore.CYAN}🔬 UAE E-COMMERCE FRAUD DATASET VALIDATOR{Style.RESET_ALL}")
    print("="*60)
    
    # Use the main dataset
    validator = DatasetValidator("uae_ecom_fraud_100k.csv")
    
    if validator.coordinator is None:
        print(f"{Fore.RED}Validation cannot proceed due to initialization error.{Style.RESET_ALL}")
        return

    while True:
        print(f"\n{Fore.YELLOW}Choose a scenario to test:{Style.RESET_ALL}")
        print("  1. Normal Transaction (Random legitimate from dataset)")
        print("  2. High Velocity Attack (Customer with many rapid txns)")
        print("  3. Unusual Amount Spike (High-value fraud)")
        print("  4. Geographic Mismatch (Shipping ≠ Billing)")
        print(f"  {Fore.MAGENTA}5. AI vs AI (Using Dataset Data){Style.RESET_ALL}")
        print("  6. Exit")
        
        choice = input(f"\n{Fore.CYAN}Enter choice (1-6): {Style.RESET_ALL}")
        
        if choice == "1":
            validator.scenario_1_normal_transaction()
        elif choice == "2":
            validator.scenario_2_high_velocity()
        elif choice == "3":
            validator.scenario_3_amount_spike()
        elif choice == "4":
            validator.scenario_4_geographic_mismatch()
        elif choice == "5":
            validator.scenario_5_ai_vs_ai()
        elif choice == "6":
            print(f"\n{Fore.GREEN}Goodbye!{Style.RESET_ALL}")
            break
        else:
            print(f"{Fore.RED}Invalid choice{Style.RESET_ALL}")


if __name__ == "__main__":
    main()
