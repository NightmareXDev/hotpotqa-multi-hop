from flask import Flask, render_template_string, request, jsonify
import redis
from collections import defaultdict

app = Flask(__name__)

r = redis.Redis(
        host = "localhost",
        port = 6379,
        db = 0,
        decode_responses = True
        )

HOP_CATEGORIES = ["1-hop (Single)", "2-hop (Multi)", "3+ hop (Complex Multi-hop)", "Bridge Reasoning", "Other"]
COLORS = ["#165DFF", "#36CFC9", "#722ED1", "#FF7D00", "#F5222D"]


def parse_multi_hop_process(question) :
    q_lower = question.lower()
    hop_count = 1
    hop_type = "1-hop (Single)"
    entity_indicators = ["and", "between", "both", "which", "who", "where"]
    entity_matches = sum([1 for w in entity_indicators if w in q_lower])

    if "bridge" in q_lower or ("between" in q_lower and "and" in q_lower) :
        hop_count = 2
        hop_type = "Bridge Reasoning"
    elif entity_matches >= 2 :
        hop_count = 2
        hop_type = "2-hop (Multi)"
    elif entity_matches >= 3 :
        hop_count = 3
        hop_type = "3+ hop (Complex Multi-hop)"

    return hop_count, hop_type


def get_all_hop_data() :
    keys = r.keys("hotpot:qa:*")
    hop_data = []
    for key in keys[:400] :
        data = r.hgetall(key)
        question = data.get("question", "")
        answer = data.get("answer", "")
        hop_count, hop_type = parse_multi_hop_process(question)

        hop_data.append(
                {
                        "id" : key.split(":")[-1],
                        "question" : question,
                        "answer" : answer,
                        "hop_count" : hop_count,
                        "hop_type" : hop_type,
                        "is_multi_hop" : hop_count >= 2
                        }
                )
    return hop_data


def get_multi_hop_cluster() :
    data = get_all_hop_data()
    count = defaultdict(int)
    for item in data :
        count[item["hop_type"]] += 1
    return [
            count["1-hop (Single)"],
            count["2-hop (Multi)"],
            count["3+ hop (Complex Multi-hop)"],
            count["Bridge Reasoning"],
            count.get("Other", 0)
            ]


MAIN_PAGE = """
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>HotpotQA Multi-hop Knowledge Management System</title>
    <link href="https://cdn.jsdelivr.net/npm/bootstrap@5.3.0/dist/css/bootstrap.min.css" rel="stylesheet">
    <script src="https://cdn.jsdelivr.net/npm/chart.js@4.4.8/dist/chart.umd.min.js"></script>
    <style>
        body {
            background-color: #f0f2f5;
            font-family: 'Segoe UI', Roboto, sans-serif;
            padding: 2rem 0;
        }
        .header-bar {
            background: linear-gradient(135deg, #165DFF, #722ED1);
            color: white;
            padding: 2rem;
            border-radius: 16px;
            margin-bottom: 2rem;
            box-shadow: 0 8px 24px rgba(22, 93, 255, 0.15);
        }
        .card {
            background-color: white;
            border-radius: 12px;
            padding: 1.5rem;
            box-shadow: 0 2px 12px rgba(0, 0, 0, 0.06);
            margin-bottom: 1.5rem;
            height: 100%;
        }
        .card-title {
            font-size: 1.1rem;
            font-weight: 600;
            margin-bottom: 1rem;
            display: flex;
            align-items: center;
            gap: 8px;
        }
        .badge {
            font-size: 0.75rem;
            padding: 0.25rem 0.5rem;
            border-radius: 4px;
        }
        .form-control {
            border-radius: 8px;
            border: 1px solid #e5e6eb;
            padding: 0.75rem 1rem;
            margin-bottom: 1rem;
        }
        .btn {
            border-radius: 8px;
            padding: 0.75rem 1rem;
            font-weight: 500;
            width: 100%;
        }
        .btn-primary {
            background-color: #165DFF;
            border: none;
        }
        .btn-success {
            background-color: #00B42A;
            border: none;
        }
        .chart-wrapper {
            height: 300px;
            width: 100%;
        }
        .result-item {
            background-color: #f7f8fc;
            border-radius: 8px;
            padding: 1rem;
            margin-bottom: 1rem;
            border-left: 3px solid #165DFF;
        }
    </style>
</head>
<body>
    <div class="container">
        <div class="header-bar">
            <h1 class="display-6 fw-bold">HotpotQA Multi-hop Knowledge Management System</h1>
            <p class="opacity-75 mb-0">Powered by Redis | Multi-hop Process Query | Search | Clustering | Visualization</p>
        </div>

        <div class="row g-4 mb-4">
            <div class="col-md-6">
                <div class="card">
                    <div class="card-title">
                        <span class="badge bg-primary">Search</span>
                        Multi-hop Process Search
                    </div>
                    <form id="searchForm">
                        <input type="text" name="keyword" class="form-control" placeholder="Search multi-hop process (e.g., bridge)" required>
                        <button type="submit" class="btn btn-primary">Search</button>
                    </form>
                </div>
            </div>
            <div class="col-md-6">
                <div class="card">
                    <div class="card-title">
                        <span class="badge bg-success">Reasoning</span>
                        Multi-hop Process Query
                    </div>
                    <form id="multihopForm">
                        <input type="text" name="cond1" class="form-control" placeholder="Hop condition 1 (e.g., city)" required>
                        <input type="text" name="cond2" class="form-control" placeholder="Hop condition 2 (e.g., country)" required>
                        <button type="submit" class="btn btn-success">Run Query</button>
                    </form>
                </div>
            </div>
        </div>

        <div class="row mb-4">
            <div class="col-12">
                <div class="card">
                    <div class="card-title">
                        <span class="badge bg-info">Analysis</span>
                        Multi-hop Process Clustering Visualization
                    </div>
                    <div class="chart-wrapper">
                        <canvas id="clusterChart"></canvas>
                    </div>
                </div>
            </div>
        </div>

        <div class="row">
            <div class="col-12">
                <div class="card">
                    <div class="card-title">
                        <span class="badge bg-secondary">Results</span>
                        Multi-hop Process Display
                    </div>
                    <div id="resultArea">
                        <p class="text-muted text-center py-4 mb-0">Please perform a search or multi-hop query to view results</p>
                    </div>
                </div>
            </div>
        </div>
    </div>

    <script>
        const ctx = document.getElementById('clusterChart').getContext('2d');
        const clusterData = {{ cluster_data | tojson }};
        const categoryLabels = {{ categories | tojson }};
        const chartColors = {{ colors | tojson }};

        new Chart(ctx, {
            type: 'doughnut',
            data: {
                labels: categoryLabels,
                datasets: [{
                    data: clusterData,
                    backgroundColor: chartColors,
                    borderWidth: 0,
                    borderRadius: 8
                }]
            },
            options: {
                responsive: true,
                maintainAspectRatio: false,
                plugins: {
                    legend: { position: 'bottom', labels: { padding: 20 } },
                    title: { display: true, text: 'Multi-hop Reasoning Type Distribution', font: { size: 14 } }
                }
            }
        });

        function displayResults(results) {
            const resultArea = document.getElementById('resultArea');
            if (results.length === 0) {
                resultArea.innerHTML = '<div class="alert alert-warning">No matching data found</div>';
                return;
            }
            let html = '';
            results.forEach(item => {
                html += `
                <div class="result-item">
                    <h6 class="text-muted mb-2">ID: ${item.id} | Hop: ${item.hop_count} | Type: ${item.hop_type}</h6>
                    <p class="mb-2"><strong>Question:</strong> ${item.question}</p>
                    <p class="mb-0"><strong>Answer:</strong> ${item.answer}</p>
                </div>`;
            });
            resultArea.innerHTML = html;
        }

        document.getElementById('searchForm').addEventListener('submit', async function(e) {
            e.preventDefault();
            const keyword = new FormData(this).get('keyword');
            const res = await fetch(`/api/hop-search?keyword=${encodeURIComponent(keyword)}`);
            displayResults(await res.json());
        });

        document.getElementById('multihopForm').addEventListener('submit', async function(e) {
            e.preventDefault();
            const fd = new FormData(this);
            const res = await fetch(`/api/hop-query?cond1=${fd.get('cond1')}&cond2=${fd.get('cond2')}`);
            displayResults(await res.json());
        });
    </script>
</body>
</html>
"""


@app.route("/")
def index() :
    return render_template_string(
            MAIN_PAGE,
            cluster_data = get_multi_hop_cluster(),
            categories = HOP_CATEGORIES,
            colors = COLORS
            )


@app.route("/api/hop-search")
def api_hop_search() :
    keyword = request.args.get("keyword", "").lower()
    all_data = get_all_hop_data()
    results = [d for d in all_data if keyword in d["hop_type"].lower() or keyword in d["question"].lower()]
    return jsonify(results[:10])


@app.route("/api/hop-query")
def api_hop_query() :
    cond1 = request.args.get("cond1", "").lower()
    cond2 = request.args.get("cond2", "").lower()
    all_data = get_all_hop_data()

    results = [
            d for d in all_data
            if d["is_multi_hop"] and cond1 in d["question"].lower() and cond2 in d["question"].lower()
            ]
    return jsonify(results[:10])


if __name__ == "__main__" :
    app.run(host = "0.0.0.0", port = 5000, debug = False)