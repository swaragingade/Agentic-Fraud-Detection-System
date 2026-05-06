"""
Geographic Analyst Agent - Specializes in location impossibility and travel time analysis
"""
import json
from typing import Dict
from agents.base_agent import BaseAgent


class GeographicAnalystAgent(BaseAgent):
    """Agent specialized in geographic analysis and location impossibility detection"""
    
    def __init__(self):
        super().__init__(
            name="GeographicAnalyst",
            role="Geographic & Location Intelligence Specialist",
            expertise="Location impossibility detection, travel time analysis, VPN/proxy detection, geographic risk assessment"
        )
    
    def get_responsibilities(self) -> str:
        return """- Detect geographic impossibilities (transactions from multiple locations in short time)
- Analyze travel time feasibility
- Identify VPN/proxy usage patterns
- Flag location hopping behavior
- Assess geographic risk factors
- Detect physically impossible transaction patterns"""
    
    def analyze(self, transaction: dict, context: dict = None) -> Dict:
        """
        Analyze transaction for geographic anomalies
        
        Args:
            transaction: Transaction data dictionary
            context: Streaming context with location patterns
            
        Returns:
            Dictionary with analysis results
        """
        streaming_context = context.get('streaming_context', {}) if context else {}
        velocity = streaming_context.get('velocity', {})
        
        # Get context
        unique_locs = velocity.get('unique_locations', 0)
        time_span = velocity.get('time_span_minutes', 0)
        
        # INTELLIGENT PROMPT
        transaction_history = context.get('transaction_history', 'No history available') if context else 'No history available'
        
        # Custom Logic for Shipping/Billing Mismatch
        shipping = transaction.get('shipping_city', 'Unknown')
        billing = transaction.get('billing_city', 'Unknown')
        
        prompt = f"""You are analyzing transaction location patterns.

TRANSACTION:
Location: {transaction['location']}
Shipping City: {shipping}
Billing City: {billing}

GEOGRAPHIC CONTEXT:
- Unique locations in window: {unique_locs}
- Time span: {time_span:.1f} minutes
- Transaction count: {velocity.get('transaction_count', 0)}

{transaction_history}

ANALYSIS:
Evaluate geographic risk:
1. Shipping vs Billing: Are they different? (e.g. Abu Dhabi vs New York) -> HIGH RISK
2. Impossible Travel: {unique_locs} locations in {time_span:.1f} minutes?
3. Single location = normal behavior (unless Shipping != Billing)

Return JSON with your assessment:
{{
    "score": <number 0-100>,
    "confidence": <number 0-100>,
    "analysis": "<explain your reasoning>",
    "key_findings": ["<key observation>"],
    "geographic_indicators": {{
        "location_impossibility": <true/false>,
        "shipping_billing_mismatch": <true/false>,
        "vpn_proxy_suspected": <true/false>,
        "location_hopping": <true/false>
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
            
            result = json.loads(response_clean)
            result['agent_name'] = self.name
            
            # CRITICAL OVERRIDE: Check for Mismatch
            # If cities are different and neither is 'Unknown' or None
            if shipping and billing and shipping != 'Unknown' and billing != 'Unknown':
                if shipping.lower().strip() != billing.lower().strip():
                    result['score'] = max(result.get('score', 0), 75)
                    result['analysis'] = f"High risk: Shipping city ({shipping}) differs from Billing city ({billing})"
                    if 'key_findings' not in result: result['key_findings'] = []
                    result['key_findings'].insert(0, "Shipping/Billing Address Mismatch")
                    if 'geographic_indicators' in result:
                        result['geographic_indicators']['shipping_billing_mismatch'] = True

            # CRITICAL OVERRIDE: Single location is inherently normal (ONLY if no mismatch)
            is_mismatch = (shipping and billing and shipping.lower().strip() != billing.lower().strip())
            if unique_locs <= 1 and not is_mismatch:
                result['score'] = 10
                result['confidence'] = 90
                result['analysis'] = 'Single location detected. No geographic risk.'
                result['key_findings'] = ['Single location, normal behavior']
            
            return result
            
        except json.JSONDecodeError:
            return {
                'agent_name': self.name,
                'score': 75 if (shipping and billing and shipping != billing) else 50,
                'confidence': 30,
                'analysis': response,
                'key_findings': ['Unable to parse structured response'],
                'geographic_indicators': {
                    'location_impossibility': False,
                    'shipping_billing_mismatch': True if (shipping and billing and shipping != billing) else False,
                    'vpn_proxy_suspected': False,
                    'location_hopping': False
                }
            }
