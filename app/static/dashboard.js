/**
 * Dashboard JavaScript - Chart.js integration
 */

document.addEventListener('DOMContentLoaded', function() {
    const chartCanvas = document.getElementById('trendChart');
    
    if (!chartCanvas) {
        return; // No chart canvas on this page
    }
    
    // Placeholder data - replace with real API calls later
    const placeholderData = {
        labels: ['Oct 1', 'Oct 5', 'Oct 10', 'Oct 15', 'Oct 17'],
        datasets: [{
            label: 'Projects Submitted',
            data: [2, 5, 8, 12, 15],
            borderColor: 'rgb(52, 152, 219)',
            backgroundColor: 'rgba(52, 152, 219, 0.1)',
            tension: 0.4,
            fill: true
        }]
    };
    
    const config = {
        type: 'line',
        data: placeholderData,
        options: {
            responsive: true,
            maintainAspectRatio: true,
            aspectRatio: 3,
            plugins: {
                legend: {
                    display: true,
                    position: 'top'
                },
                title: {
                    display: false
                }
            },
            scales: {
                y: {
                    beginAtZero: true,
                    ticks: {
                        precision: 0
                    }
                }
            }
        }
    };
    
    new Chart(chartCanvas, config);
    
    // Future enhancement: fetch real data from API
    // fetch('/api/progress')
    //     .then(response => response.json())
    //     .then(data => {
    //         // Update chart with real data
    //     });
});