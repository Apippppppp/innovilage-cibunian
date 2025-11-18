// static/js/script.js
const socket = io();
let waterLevelChart;

// Initialize Chart
function initializeChart() {
  const ctx = document.getElementById("waterLevelChart").getContext("2d");
  waterLevelChart = new Chart(ctx, {
    type: "line",
    data: {
      labels: [],
      datasets: [],
    },
    options: {
      responsive: true,
      plugins: {
        title: {
          display: true,
          text: "Trend Ketinggian Air",
        },
      },
      scales: {
        y: {
          beginAtZero: true,
          title: {
            display: true,
            text: "Ketinggian (cm)",
          },
        },
      },
    },
  });
}

// Update dashboard data
socket.on("dashboard_update", function (data) {
  console.log("📊 Dashboard update received:", data);
  updateStats(data);
  updateSensors(data.sensors);
  updateAlerts(data.alerts);
  updateChart(data.history_data);
  document.getElementById(
    "lastUpdate"
  ).textContent = `Terakhir diperbarui: ${new Date().toLocaleTimeString()}`;
});

// Handle real-time sensor updates
socket.on("sensor_update", function (data) {
  console.log("📡 Sensor update:", data);
});

// Handle new alerts
socket.on("new_alert", function (alert) {
  console.log("🚨 New alert:", alert);
  showAlertNotification(alert);
});

function updateStats(data) {
  console.log("📈 Updating stats with:", data);

  document.getElementById("totalSensors").textContent = data.total_sensors || 0;
  document.getElementById("normalCount").textContent = data.normal_count || 0;
  document.getElementById("waspadaCount").textContent = data.waspada_count || 0;
  document.getElementById("siagaCount").textContent = data.siaga_count || 0;
  document.getElementById("bahayaCount").textContent = data.bahaya_count || 0;
}

function updateSensors(sensors) {
  const container = document.getElementById("sensorsGrid");

  if (!sensors || sensors.length === 0) {
    container.innerHTML = `
      <div style="grid-column: 1 / -1; text-align: center; padding: 40px; color: #666;">
        <h3>⏳ Menunggu data sensor...</h3>
        <p>Data dari sensor akan muncul di sini</p>
      </div>
    `;
    return;
  }

  container.innerHTML = "";

  sensors.forEach((sensor) => {
    const statusClass = `status-${sensor.status.toLowerCase()}`;
    const card = `
      <div class="sensor-card">
        <div class="sensor-header">
          <div class="sensor-location">${sensor.location}</div>
          <div class="status-badge ${statusClass}">${sensor.status}</div>
        </div>
        <div class="water-level">${sensor.water_level} cm</div>
        <div class="sensor-info">
          <p><strong>ID:</strong> ${sensor.sensor_id}</p>
          <p><strong>Update:</strong> ${sensor.last_update}</p>
          <p><strong>Waktu:</strong> ${new Date(
            sensor.timestamp
          ).toLocaleTimeString()}</p>
        </div>
      </div>
    `;
    container.innerHTML += card;
  });
}

function updateAlerts(alerts) {
  const container = document.getElementById("alertsContainer");
  container.innerHTML = "";

  if (!alerts || alerts.length === 0) {
    container.innerHTML =
      '<p style="color: #666; text-align: center;">Tidak ada alert</p>';
    return;
  }

  alerts.reverse().forEach((alert) => {
    const alertElement = `
      <div class="alert-item">
        <strong>${alert.location}</strong> - 
        ${alert.old_status} → ${alert.new_status} - 
        ${alert.water_level}cm - 
        ${new Date(alert.timestamp).toLocaleString()}
      </div>
    `;
    container.innerHTML += alertElement;
  });
}

function updateChart(historyData) {
  if (!waterLevelChart || !historyData) {
    console.log("📊 No chart data available");
    return;
  }

  console.log("📈 History data for chart:", historyData);

  const datasets = [];
  const colors = {
    SENSOR_001: "rgba(54, 162, 235, 1)", // Biru
    SENSOR_002: "rgba(255, 99, 132, 1)", // Merah
    SENSOR_003: "rgba(75, 192, 192, 1)", // Hijau
  };

  // Pastikan semua sensor ditampilkan
  const allSensors = ["SENSOR_001", "SENSOR_002", "SENSOR_003"];

  allSensors.forEach((sensorId) => {
    const data = historyData[sensorId];
    console.log(`📊 Sensor ${sensorId} data:`, data);

    if (data && data.length > 0) {
      datasets.push({
        label: `${sensorId} - ${getSensorLocation(sensorId)}`,
        data: data.map((d) => d.water_level),
        borderColor: colors[sensorId] || "rgba(153, 102, 255, 1)",
        backgroundColor: colors[sensorId]
          ? colors[sensorId].replace("1)", "0.1)")
          : "rgba(153, 102, 255, 0.1)",
        tension: 0.4,
        borderWidth: 2,
      });
    } else {
      // Jika sensor belum ada data
      datasets.push({
        label: `${sensorId} - ${getSensorLocation(sensorId)} (No Data)`,
        data: [],
        borderColor: colors[sensorId] || "rgba(153, 102, 255, 1)",
        backgroundColor: colors[sensorId]
          ? colors[sensorId].replace("1)", "0.1)")
          : "rgba(153, 102, 255, 0.1)",
        borderWidth: 2,
        borderDash: [5, 5],
        pointRadius: 0,
      });
    }
  });

  // Buat labels dari semua data
  let allLabels = [];
  allSensors.forEach((sensorId) => {
    const data = historyData[sensorId];
    if (data && data.length > 0) {
      const sensorLabels = data.map((d) =>
        new Date(d.timestamp).toLocaleTimeString()
      );
      allLabels = [...new Set([...allLabels, ...sensorLabels])];
    }
  });

  // Urutkan labels
  allLabels.sort((a, b) => {
    return new Date("1970/01/01 " + a) - new Date("1970/01/01 " + b);
  });

  waterLevelChart.data.labels = allLabels;
  waterLevelChart.data.datasets = datasets;
  waterLevelChart.update();

  console.log("📊 Chart updated with datasets:", datasets.length);
}

function getSensorLocation(sensorId) {
  const locations = {
    SENSOR_001: "Hulu Sungai Cianten",
    SENSOR_002: "Hulu Sungai Sukabumi",
    SENSOR_003: "Titik temu kedua hulu sungai",
  };
  return locations[sensorId] || sensorId;
}

function showAlertNotification(alert) {
  if (Notification.permission === "granted") {
    new Notification(`🚨 Alert Banjir - ${alert.location}`, {
      body: `Status berubah: ${alert.old_status} → ${alert.new_status}\nKetinggian: ${alert.water_level}cm`,
    });
  }

  if (alert.new_status === "BAHAYA") {
    const audio = new Audio(
      "data:audio/wav;base64,UklGRnoGAABXQVZFZm10IBAAAAABAAEAQB8AAEAfAAABAAgAZGF0YQoGAACBhYqFbF1fdJivrJBhNjVgodDbq2EcBj+a2/LDciUFLIHO8tiJNwgZaLvt559NEAxQp+PwtmMcBjiR1/LMeSwFJHfH8N2QQAoUXrTp66hVFApGn+DyvmUgBjiN1/LMeSwFJHfH8N2QQAoUXrTp66hVFApGn+DyvmUgBjiN1/LMeSwFJHfH8N2QQAoUXrTp66hVFApGn+DyvmUgBjiN1/LMeSwFJHfH8N2QQAoUXrTp66hVFApGn+DyvmUg"
    );
    audio.play().catch((e) => console.log("Audio play failed:", e));
  }
}

// Request notification permission
if ("Notification" in window) {
  Notification.requestPermission();
}

// Initialize dashboard
initializeChart();

// Fetch initial data
fetch("/api/dashboard-data")
  .then((response) => {
    if (!response.ok) {
      throw new Error("Network response was not ok");
    }
    return response.json();
  })
  .then((data) => {
    console.log("📦 Initial data loaded:", data);
    updateStats(data);
    updateSensors(data.sensors);
    updateAlerts(data.alerts);
    updateChart(data.history_data);
  })
  .catch((error) => {
    console.error("❌ Error fetching initial data:", error);
    document.getElementById("sensorsGrid").innerHTML = `
      <div style="grid-column: 1 / -1; text-align: center; padding: 40px; color: #dc3545;">
        <h3>❌ Error loading data</h3>
        <p>${error.message}</p>
      </div>
    `;
  });

// Auto refresh every 30 seconds
setInterval(() => {
  fetch("/api/dashboard-data")
    .then((response) => response.json())
    .then((data) => {
      updateStats(data);
      updateSensors(data.sensors);
      updateAlerts(data.alerts);
    })
    .catch((error) => console.error("Auto-refresh error:", error));
}, 30000);
