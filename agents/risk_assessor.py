"""
Risk Assessor Agent - Specializes in financial risk and amount deviation analysis
"""
import json
from typing import Dict
from agents.base_agent import BaseAgent


class RiskAssessorAgent(BaseAgent):
    """Agent specialized in financial risk assessment and amount deviation"""
    
    def __init__(self):
        super().__init__(
            name="RiskAssessor",
            role="Financial Risk Assessment Specialist",
            expertise="Amount deviation analysis, financial risk scoring, merchant category risk, spending pattern analysis"
        )
    
    def get_responsibilities(self) -> str:
        return """- Assess financial risk of transaction amount
- Calculate amount deviation from customer baseline
- Evaluate merchant category risk
- Analyze spending pattern anomalies
- Apply velocity multipliers to risk
- Detect progressive amount testing patterns"""
    
    def analyze(self, transaction: dict, context: dict = None) -> Dict:
        """
        Analyze transaction for financial risk
        
        Args:
            transaction: Transaction data dictionary
            context: Streaming context with financial metrics
            
        Returns:
            Dictionary with analysis results
        """
        streaming_context = context.get('streaming_context', {}) if context else {}
        velocity = streaming_context.get('velocity', {})
        profile = streaming_context.get('profile', {})
        
        amount = transaction['amount']
        
        # FIXED: Check baseline first (normalized), then profile
        baseline = streaming_context.get('baseline', {})
        avg_amount = baseline.get('avg_amount', 0)
        if avg_amount == 0 and profile:
            avg_amount = profile.get('average_transaction_amount', 0)
        
        # SIMPLE PROMPT FOR SMALL MODEL
        transaction_history = context.get('transaction_history', 'No history available') if context else 'No history available'
        
        prompt = f"""You are assessing financial risk.

TRANSACTION:
Amount: INR {amount:.2f}
Category: {transaction['merchant_category']}

BASELINE:
- Customer average: INR {avg_amount:.2f}
- Transactions in window: {velocity.get('transaction_count', 0)}

{transaction_history}

ANALYSIS:
Current amount: {amount:.2f}
Customer average: {avg_amount:.2f}
Ratio: {(amount / avg_amount) if avg_amount > 0 else 0:.2f}x
Deviation: {((amount / avg_amount - 1) * 100) if avg_amount > 0 else 0:.0f}%

RULES:
1. If customer avg = 0: Return score 15 (first transaction)
2. If amount is 5x or more than average: Return score 70-85 (major spike)
3. If amount is 2-5x average: Return score 50-65 (moderate spike)
4. If amount <= 2x average: Return score 15-25 (normal variation)
5. If velocity > 10: Add +20 to score (velocity multiplier)
6. LOOK AT HISTORY: Check if amounts are progressively increasing

Return JSON:
{{
    "score": <number 0-100>,
    "confidence": <number 0-100>,
    "analysis": "<one sentence>",
    "key_findings": ["<brief finding>"],
    "financial_indicators": {{
        "amount_spike": <true if >5x avg>,
        "high_merchant_risk": false,
        "unusual_payment_method": false,
        "progressive_testing": false
    }}
}}"""

        response = self.generate_response(prompt)
        
        try:
            response_clean = response.strip()
            if response_clean.startswith('```'):
                lines = response_clean.split('\n')
                response_clean = '\n'.join(lines[1:-1]) if len(lines) > 2 else response_clean
                if response_clean.startswith('json'):
                    response_clean = response_clean[4:].strip()
            
            # Use regex to find JSON
            import re
            json_match = re.search(r'\{[\s\S]*\}', response_clean)
            if json_match:
                response_clean = json_match.group(0)
            
            result = json.loads(response_clean)
            # Ensure agent_name is set
            result['agent_name'] = self.name
            
        except json.JSONDecodeError:
            result = {
                'agent_name': self.name,
                'score': 50,
                'confidence': 30,
                'analysis': response,
                'key_findings': ['Unable to parse structured response'],
                'financial_indicators': {
                    'amount_spike': False,
                    'high_merchant_risk': False,
                    'unusual_payment_method': False,
                    'progressive_testing': False
                }
            }
            
        # Post-processing overrides for BOTH success and failure cases
        deviation_pct = ((amount / avg_amount - 1) * 100) if avg_amount > 0 else 0
        tx_count = velocity.get('transaction_count', 0)
        
        # Override 1: First transaction or low deviation -> Low Risk
        if tx_count <= 1:
            result['score'] = 15
            result['analysis'] = "Single transaction - standard risk assessment."
        elif abs(deviation_pct) < 20.0:
            result['score'] = 15
            result['analysis'] = f"Normal amount variation ({deviation_pct:.1f}% deviation)"
        # Override 2: Exact match amount -> Very Low Risk
        if abs(deviation_pct) < 1.0:
            result['score'] = 10
            
        # Ensure key_findings exists and is valid
        if 'key_findings' not in result or not isinstance(result['key_findings'], list) or not result['key_findings']:
            result['key_findings'] = [result.get('analysis', 'Risk assessment based on risk analysis')]
        
        return result
