"""
GAN Training Dashboard - With ML Validation Metrics
"""
from flask import Flask, render_template_string, jsonify
from flask_cors import CORS

app = Flask(__name__)
CORS(app)

# Store training data
training_data = {
    'rounds': [],
    'generator_scores': [],
    'discriminator_scores': [],
    'generator_learnings': [],
    'discriminator_learnings': [],
    'agent_scores_history': [],
    'predictions': [],  # True/False for each round
    'ground_truth': []  # True/False for each round (True = fraud)
}

def calculate_metrics():
    """Calculate precision, recall, F1, accuracy"""
    if len(training_data['predictions']) == 0:
        return {'accuracy': 0, 'precision': 0, 'recall': 0, 'f1': 0, 'tp': 0, 'fp': 0, 'tn': 0, 'fn': 0}
    
    predictions = training_data['predictions']
    ground_truth = training_data['ground_truth']
    
    tp = sum(1 for p, g in zip(predictions, ground_truth) if p and g)
    fp = sum(1 for p, g in zip(predictions, ground_truth) if p and not g)
    tn = sum(1 for p, g in zip(predictions, ground_truth) if not p and not g)
    fn = sum(1 for p, g in zip(predictions, ground_truth) if not p and g)
    
    total = len(predictions)
    accuracy = (tp + tn) / total if total > 0 else 0
    precision = tp / (tp + fp) if (tp + fp) > 0 else 0
    recall = tp / (tp + fn) if (tp + fn) > 0 else 0
    f1 = 2 * (precision * recall) / (precision + recall) if (precision + recall) > 0 else 0
    
    return {
        'accuracy': accuracy * 100,
        'precision': precision * 100,
        'recall': recall * 100,
        'f1': f1 * 100,
        'tp': tp,
        'fp': fp,
        'tn': tn,
        'fn': fn
    }

HTML_TEMPLATE = '''
<!DOCTYPE html>
<html>
<head>
    <title>GAN Training Monitor</title>
    <script src="https://cdn.jsdelivr.net/npm/chart.js"></script>
    <style>
        * { margin: 0; padding: 0; box-sizing: border-box; }
        body {
            font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif;
            background: #0a0a0a;
            color: #e0e0e0;
            padding: 40px;
            min-height: 100vh;
        }
        .container { max-width: 1400px; margin: 0 auto; }
        
        header {
            border-bottom: 1px solid #222;
            padding-bottom: 20px;
            margin-bottom: 40px;
        }
        h1 {
            font-size: 1.5rem;
            font-weight: 500;
            color: #fff;
            letter-spacing: -0.5px;
        }
        .subtitle {
            color: #666;
            font-size: 0.875rem;
            margin-top: 4px;
        }
        
        .metrics {
            display: grid;
            grid-template-columns: repeat(4, 1fr);
            gap: 20px;
            margin-bottom: 40px;
        }
        .metric {
            background: #111;
            border: 1px solid #222;
            border-radius: 4px;
            padding: 20px;
        }
        .metric-label {
            font-size: 0.75rem;
            color: #666;
            text-transform: uppercase;
            letter-spacing: 0.5px;
            margin-bottom: 8px;
        }
        .metric-value {
            font-size: 2rem;
            font-weight: 600;
            font-family: 'SF Mono', Monaco, monospace;
        }
        .metric-value.red { color: #ff4444; }
        .metric-value.green { color: #44ff88; }
        .metric-value.blue { color: #44aaff; }
        .metric-value.yellow { color: #ffaa44; }
        .metric-value.white { color: #fff; }
        
        .validation-metrics {
            display: grid;
            grid-template-columns: repeat(4, 1fr);
            gap: 20px;
            margin-bottom: 40px;
        }
        
        .confusion-matrix {
            background: #111;
            border: 1px solid #222;
            border-radius: 4px;
            padding: 20px;
            margin-bottom: 40px;
        }
        .confusion-title {
            font-size: 0.875rem;
            color: #888;
            margin-bottom: 15px;
        }
        .matrix-grid {
            display: grid;
            grid-template-columns: 100px 1fr 1fr;
            gap: 10px;
            margin-top: 20px;
        }
        .matrix-cell {
            background: #0a0a0a;
            border: 1px solid #1a1a1a;
            border-radius: 4px;
            padding: 15px;
            text-align: center;
        }
        .matrix-label {
            font-size: 0.7rem;
            color: #555;
            display: flex;
            align-items: center;
            justify-content: center;
        }
        .matrix-value {
            font-size: 1.5rem;
            font-weight: 600;
            font-family: 'SF Mono', Monaco, monospace;
        }
        .matrix-value.tp { color: #44ff88; }
        .matrix-value.fp { color: #ff4444; }
        .matrix-value.tn { color: #44aaff; }
        .matrix-value.fn { color: #ffaa44; }
        
        .charts {
            display: grid;
            grid-template-columns: 1fr 1fr;
            gap: 20px;
            margin-bottom: 40px;
        }
        .chart-box {
            background: #111;
            border: 1px solid #222;
            border-radius: 4px;
            padding: 20px;
        }
        .chart-title {
            font-size: 0.875rem;
            color: #888;
            margin-bottom: 15px;
        }
        
        .agents {
            background: #111;
            border: 1px solid #222;
            border-radius: 4px;
            padding: 20px;
            margin-bottom: 40px;
        }
        .agents-title {
            font-size: 0.875rem;
            color: #888;
            margin-bottom: 15px;
        }
        .agents-grid {
            display: grid;
            grid-template-columns: repeat(5, 1fr);
            gap: 10px;
        }
        .agent {
            background: #0a0a0a;
            border: 1px solid #1a1a1a;
            border-radius: 4px;
            padding: 12px;
            text-align: center;
        }
        .agent-name {
            font-size: 0.7rem;
            color: #555;
            margin-bottom: 4px;
            white-space: nowrap;
            overflow: hidden;
            text-overflow: ellipsis;
        }
        .agent-score {
            font-size: 1.25rem;
            font-weight: 600;
            font-family: 'SF Mono', Monaco, monospace;
            color: #888;
        }
        
        .logs {
            display: grid;
            grid-template-columns: 1fr 1fr;
            gap: 20px;
        }
        .log-box {
            background: #111;
            border: 1px solid #222;
            border-radius: 4px;
            padding: 20px;
        }
        .log-title {
            font-size: 0.75rem;
            color: #666;
            text-transform: uppercase;
            letter-spacing: 0.5px;
            margin-bottom: 12px;
        }
        .log-title.red { color: #ff4444; }
        .log-title.green { color: #44ff88; }
        .log-items {
            font-size: 0.8rem;
            color: #888;
            max-height: 120px;
            overflow-y: auto;
        }
        .log-item {
            padding: 6px 0;
            border-bottom: 1px solid #1a1a1a;
        }
        .log-round {
            color: #444;
            font-family: monospace;
            margin-right: 8px;
        }
        
        .status {
            text-align: center;
            color: #444;
            font-size: 0.75rem;
            padding: 20px 0;
            border-top: 1px solid #222;
            margin-top: 40px;
        }
    </style>
</head>
<body>
    <div class="container">
        <header>
            <h1>GAN Training Monitor</h1>
            <p class="subtitle">Generator vs Discriminator • Real-time Analysis with ML Metrics</p>
        </header>
        
        <div class="metrics">
            <div class="metric">
                <div class="metric-label">Round</div>
                <div class="metric-value white" id="round">0</div>
            </div>
            <div class="metric">
                <div class="metric-label">Generator (Evasion)</div>
                <div class="metric-value red" id="gen-score">0%</div>
            </div>
            <div class="metric">
                <div class="metric-label">Discriminator (Detection)</div>
                <div class="metric-value green" id="disc-score">0%</div>
            </div>
            <div class="metric">
                <div class="metric-label">Status</div>
                <div class="metric-value white" id="status-text" style="font-size: 1rem;">Waiting</div>
            </div>
        </div>
        
        <div class="validation-metrics">
            <div class="metric">
                <div class="metric-label">Accuracy</div>
                <div class="metric-value blue" id="accuracy">0%</div>
            </div>
            <div class="metric">
                <div class="metric-label">Precision</div>
                <div class="metric-value green" id="precision">0%</div>
            </div>
            <div class="metric">
                <div class="metric-label">Recall</div>
                <div class="metric-value yellow" id="recall">0%</div>
            </div>
            <div class="metric">
                <div class="metric-label">F1-Score</div>
                <div class="metric-value white" id="f1">0%</div>
            </div>
        </div>
        
        <div class="confusion-matrix">
            <div class="confusion-title">Confusion Matrix</div>
            <div class="matrix-grid">
                <div class="matrix-cell matrix-label"></div>
                <div class="matrix-cell matrix-label">Predicted: Fraud</div>
                <div class="matrix-cell matrix-label">Predicted: Legit</div>
                
                <div class="matrix-cell matrix-label">Actual: Fraud</div>
                <div class="matrix-cell"><div style="font-size:0.7rem;color:#666;margin-bottom:4px;">TP</div><div class="matrix-value tp" id="tp">0</div></div>
                <div class="matrix-cell"><div style="font-size:0.7rem;color:#666;margin-bottom:4px;">FN</div><div class="matrix-value fn" id="fn">0</div></div>
                
                <div class="matrix-cell matrix-label">Actual: Legit</div>
                <div class="matrix-cell"><div style="font-size:0.7rem;color:#666;margin-bottom:4px;">FP</div><div class="matrix-value fp" id="fp">0</div></div>
                <div class="matrix-cell"><div style="font-size:0.7rem;color:#666;margin-bottom:4px;">TN</div><div class="matrix-value tn" id="tn">0</div></div>
            </div>
        </div>
        
        <div class="charts">
            <div class="chart-box">
                <div class="chart-title">Training Progress</div>
                <canvas id="ganChart"></canvas>
            </div>
            <div class="chart-box">
                <div class="chart-title">ML Metrics Over Time</div>
                <canvas id="metricsChart"></canvas>
            </div>
        </div>
        
        <div class="charts">
            <div class="chart-box">
                <div class="chart-title">Agent Scores</div>
                <canvas id="agentChart"></canvas>
            </div>
            <div class="chart-box">
                <div class="chart-title">Detection Performance</div>
                <canvas id="performanceChart"></canvas>
            </div>
        </div>
        
        <div class="agents">
            <div class="agents-title">Latest Agent Scores</div>
            <div class="agents-grid" id="agent-scores">
                <div class="agent"><div class="agent-name">—</div><div class="agent-score">—</div></div>
            </div>
        </div>
        
        <div class="logs">
            <div class="log-box">
                <div class="log-title red">Generator Learnings</div>
                <div class="log-items" id="gen-learnings"><em style="color:#333">No data</em></div>
            </div>
            <div class="log-box">
                <div class="log-title green">Discriminator Learnings</div>
                <div class="log-items" id="disc-learnings"><em style="color:#333">No data</em></div>
            </div>
        </div>
        
        <div class="status" id="status">Waiting for training data...</div>
    </div>
    
    <script>
        Chart.defaults.color = '#666';
        Chart.defaults.borderColor = '#222';
        
        const ganChart = new Chart(document.getElementById('ganChart'), {
            type: 'line',
            data: {
                labels: [],
                datasets: [
                    { label: 'Generator', data: [], borderColor: '#ff4444', backgroundColor: 'transparent', tension: 0.3, borderWidth: 2, pointRadius: 3 },
                    { label: 'Discriminator', data: [], borderColor: '#44ff88', backgroundColor: 'transparent', tension: 0.3, borderWidth: 2, pointRadius: 3 }
                ]
            },
            options: {
                responsive: true,
                plugins: { legend: { labels: { boxWidth: 12, font: { size: 11 } } } },
                scales: { y: { min: 0, max: 100, grid: { color: '#1a1a1a' } }, x: { grid: { color: '#1a1a1a' } } }
            }
        });
        
        const metricsChart = new Chart(document.getElementById('metricsChart'), {
            type: 'line',
            data: {
                labels: [],
                datasets: [
                    { label: 'Accuracy', data: [], borderColor: '#44aaff', backgroundColor: 'transparent', tension: 0.3, borderWidth: 2, pointRadius: 3 },
                    { label: 'Precision', data: [], borderColor: '#44ff88', backgroundColor: 'transparent', tension: 0.3, borderWidth: 2, pointRadius: 3 },
                    { label: 'Recall', data: [], borderColor: '#ffaa44', backgroundColor: 'transparent', tension: 0.3, borderWidth: 2, pointRadius: 3 },
                    { label: 'F1-Score', data: [], borderColor: '#ffffff', backgroundColor: 'transparent', tension: 0.3, borderWidth: 2, pointRadius: 3 }
                ]
            },
            options: {
                responsive: true,
                plugins: { legend: { labels: { boxWidth: 12, font: { size: 11 } } } },
                scales: { y: { min: 0, max: 100, grid: { color: '#1a1a1a' } }, x: { grid: { color: '#1a1a1a' } } }
            }
        });
        
        const agentChart = new Chart(document.getElementById('agentChart'), {
            type: 'line',
            data: { labels: [], datasets: [] },
            options: {
                responsive: true,
                plugins: { legend: { position: 'bottom', labels: { boxWidth: 8, font: { size: 10 } } } },
                scales: { y: { min: 0, max: 100, grid: { color: '#1a1a1a' } }, x: { grid: { color: '#1a1a1a' } } }
            }
        });
        
        const performanceChart = new Chart(document.getElementById('performanceChart'), {
            type: 'bar',
            data: {
                labels: ['TP', 'FP', 'TN', 'FN'],
                datasets: [{
                    label: 'Count',
                    data: [0, 0, 0, 0],
                    backgroundColor: ['#44ff88', '#ff4444', '#44aaff', '#ffaa44']
                }]
            },
            options: {
                responsive: true,
                plugins: { legend: { display: false } },
                scales: { y: { beginAtZero: true, grid: { color: '#1a1a1a' } }, x: { grid: { color: '#1a1a1a' } } }
            }
        });
        
        const colors = ['#ff4444', '#44ff88', '#ffaa44', '#44aaff', '#ff44aa', '#aaaaaa'];
        
        let metricsHistory = { accuracy: [], precision: [], recall: [], f1: [] };
        
        function update() {
            fetch('/api/training-data').then(r => r.json()).then(data => {
                if (data.rounds.length > 0) {
                    const n = data.rounds.length;
                    document.getElementById('round').textContent = data.rounds[n-1];
                    document.getElementById('gen-score').textContent = data.generator_scores[n-1].toFixed(1) + '%';
                    document.getElementById('disc-score').textContent = data.discriminator_scores[n-1].toFixed(1) + '%';
                    document.getElementById('status-text').textContent = 'Running';
                    document.getElementById('status').textContent = 'Training in progress • ' + n + ' rounds completed';
                    
                    // Update ML metrics
                    if (data.metrics) {
                        document.getElementById('accuracy').textContent = data.metrics.accuracy.toFixed(1) + '%';
                        document.getElementById('precision').textContent = data.metrics.precision.toFixed(1) + '%';
                        document.getElementById('recall').textContent = data.metrics.recall.toFixed(1) + '%';
                        document.getElementById('f1').textContent = data.metrics.f1.toFixed(1) + '%';
                        
                        document.getElementById('tp').textContent = data.metrics.tp;
                        document.getElementById('fp').textContent = data.metrics.fp;
                        document.getElementById('tn').textContent = data.metrics.tn;
                        document.getElementById('fn').textContent = data.metrics.fn;
                        
                        // Update performance chart
                        performanceChart.data.datasets[0].data = [
                            data.metrics.tp,
                            data.metrics.fp,
                            data.metrics.tn,
                            data.metrics.fn
                        ];
                        performanceChart.update('none');
                        
                        // Store metrics history
                        metricsHistory.accuracy.push(data.metrics.accuracy);
                        metricsHistory.precision.push(data.metrics.precision);
                        metricsHistory.recall.push(data.metrics.recall);
                        metricsHistory.f1.push(data.metrics.f1);
                    }
                    
                    ganChart.data.labels = data.rounds.map(r => r);
                    ganChart.data.datasets[0].data = data.generator_scores;
                    ganChart.data.datasets[1].data = data.discriminator_scores;
                    ganChart.update('none');
                    
                    // Update metrics chart
                    metricsChart.data.labels = data.rounds.map(r => r);
                    metricsChart.data.datasets[0].data = metricsHistory.accuracy;
                    metricsChart.data.datasets[1].data = metricsHistory.precision;
                    metricsChart.data.datasets[2].data = metricsHistory.recall;
                    metricsChart.data.datasets[3].data = metricsHistory.f1;
                    metricsChart.update('none');
                    
                    if (data.agent_scores_history.length > 0) {
                        const agents = new Set();
                        data.agent_scores_history.forEach(s => Object.keys(s).filter(k => !k.includes('collaboration')).forEach(k => agents.add(k)));
                        agentChart.data.labels = data.rounds.map(r => r);
                        agentChart.data.datasets = Array.from(agents).map((name, i) => ({
                            label: name.replace('Analyst', '').replace('Detector', ''),
                            data: data.agent_scores_history.map(s => s[name] || null),
                            borderColor: colors[i % colors.length],
                            backgroundColor: 'transparent',
                            tension: 0.3,
                            borderWidth: 1.5,
                            pointRadius: 2
                        }));
                        agentChart.update('none');
                        
                        const latest = data.agent_scores_history[n-1] || {};
                        document.getElementById('agent-scores').innerHTML = Object.entries(latest)
                            .map(([k,v]) => `<div class="agent"><div class="agent-name">${k}</div><div class="agent-score">${v.toFixed(0)}%</div></div>`)
                            .join('');
                    }
                    
                    document.getElementById('gen-learnings').innerHTML = data.generator_learnings
                        .map((l,i) => `<div class="log-item"><span class="log-round">${i+1}</span>${l}</div>`).join('') || '<em>None</em>';
                    document.getElementById('disc-learnings').innerHTML = data.discriminator_learnings
                        .map((l,i) => `<div class="log-item"><span class="log-round">${i+1}</span>${l}</div>`).join('') || '<em>None</em>';
                }
            });
        }
        setInterval(update, 2000);
        update();
    </script>
</body>
</html>
'''

@app.route('/')
def index():
    return render_template_string(HTML_TEMPLATE)

@app.route('/api/training-data')
def get_training_data():
    metrics = calculate_metrics()
    return jsonify({
        **training_data,
        'metrics': metrics
    })

@app.route('/api/update', methods=['POST'])
def update_training():
    from flask import request
    data = request.json
    training_data['rounds'].append(data.get('round', len(training_data['rounds']) + 1))
    training_data['generator_scores'].append(data.get('generator_score', 0))
    training_data['discriminator_scores'].append(data.get('discriminator_score', 0))
    training_data['generator_learnings'].append(data.get('generator_learning', ''))
    training_data['discriminator_learnings'].append(data.get('discriminator_learning', ''))
    training_data['agent_scores_history'].append(data.get('agent_scores', {}))
    
    # Add prediction and ground truth
    # Prediction: detected if discriminator_score > 60
    predicted_fraud = data.get('discriminator_score', 0) > 60
    # Ground truth: always fraud in AI vs AI (using real fraud data)
    actual_fraud = True
    
    training_data['predictions'].append(predicted_fraud)
    training_data['ground_truth'].append(actual_fraud)
    
    return jsonify({'status': 'ok'})

@app.route('/api/reset', methods=['POST'])
def reset_training():
    for key in training_data:
        training_data[key] = []
    return jsonify({'status': 'reset'})

if __name__ == '__main__':
    print("GAN Training Monitor with ML Metrics")
    print("→ http://localhost:5001")
    app.run(host='0.0.0.0', port=5001, debug=False, use_reloader=False)
