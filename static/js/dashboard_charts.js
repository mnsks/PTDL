// Chart.js loader for dashboard
// Place in static/js/dashboard_charts.js

document.addEventListener('DOMContentLoaded', function() {
    if (typeof Chart === 'undefined') return;
    // Example: Pie chart for task status
    var ctx = document.getElementById('chart-tasks-status');
    if (ctx) {
        new Chart(ctx, {
            type: 'pie',
            data: {
                labels: window.taskStatusLabels || [],
                datasets: [{
                    data: window.taskStatusCounts || [],
                    backgroundColor: [
                        '#0d6efd', '#198754', '#ffc107', '#dc3545', '#6c757d'
                    ]
                }]
            },
            options: {
                plugins: {
                    legend: { position: 'bottom' }
                }
            }
        });
    }
    // Example: Bar chart for feedback
    var ctx2 = document.getElementById('chart-feedback');
    if (ctx2) {
        new Chart(ctx2, {
            type: 'bar',
            data: {
                labels: window.feedbackLabels || [],
                datasets: [{
                    label: 'Notes',
                    data: window.feedbackCounts || [],
                    backgroundColor: '#0d6efd'
                }]
            },
            options: {
                plugins: {
                    legend: { display: false }
                },
                scales: {
                    y: { beginAtZero: true }
                }
            }
        });
    }
});
