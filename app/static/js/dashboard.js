/**
 * HealthGuard Analytics Dashboard
 * Chart.js Visualizations for Maternal & Child Healthcare metrics
 */

document.addEventListener("DOMContentLoaded", function () {
  initDashboardCharts();
});

function initDashboardCharts() {
  const vaccineCanvas = document.getElementById("vaccineChart");
  const ancCanvas = document.getElementById("ancChart");
  if (!vaccineCanvas || !ancCanvas) return;

  fetch("/dashboard/api/chart-data")
    .then(res => res.json())
    .then(data => {
      // 1. Vaccine Coverage Doughnut Chart
      new Chart(vaccineCanvas, {
        type: "doughnut",
        data: {
          labels: data.vaccination.labels,
          datasets: [{
            data: data.vaccination.data,
            backgroundColor: data.vaccination.colors,
            borderWidth: 2,
            borderColor: "#ffffff"
          }]
        },
        options: {
          responsive: true,
          maintainAspectRatio: false,
          plugins: {
            legend: { position: "bottom" }
          },
          cutout: "68%"
        }
      });

      // 2. Antenatal Care (ANC) Completion Bar Chart
      new Chart(ancCanvas, {
        type: "bar",
        data: {
          labels: data.anc.labels,
          datasets: [{
            label: "Completed Checkups",
            data: data.anc.data,
            backgroundColor: "#20c997",
            borderRadius: 8
          }]
        },
        options: {
          responsive: true,
          maintainAspectRatio: false,
          scales: {
            y: {
              beginAtZero: true,
              ticks: { precision: 0 }
            }
          },
          plugins: {
            legend: { display: false }
          }
        }
      });
    })
    .catch(err => console.error("Error loading chart data:", err));
}
