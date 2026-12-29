/**
 * HealthGuard Vaccination Interactive Engine
 * Handles timeline filtering, status updates, and age display.
 */

document.addEventListener("DOMContentLoaded", function () {
  setupVaccineFilters();
  setupAgeCalculator();
  setupAdministerButtons();
});

function applyVaccineFilter(filter) {
  const rows = document.querySelectorAll(".vaccine-row");
  const blocks = document.querySelectorAll(".timeline-block");

  rows.forEach(row => {
    const status = row.dataset.status;
    if (filter === "all" || status === filter) {
      row.style.display = "flex";
    } else {
      row.style.display = "none";
    }
  });

  // Hide whole blocks if all child rows are hidden
  blocks.forEach(block => {
    const visibleRows = block.querySelectorAll('.vaccine-row[style*="display: flex"]');
    if (visibleRows.length === 0 && filter !== "all") {
      block.style.display = "none";
    } else {
      block.style.display = "block";
    }
  });
}

function setupVaccineFilters() {
  const filterButtons = document.querySelectorAll(".vaccine-filter-btn");
  if (!filterButtons.length) return;

  filterButtons.forEach(btn => {
    btn.addEventListener("click", () => {
      filterButtons.forEach(b => b.classList.remove("active"));
      btn.classList.add("active");
      applyVaccineFilter(btn.dataset.filter);
    });
  });

  // Apply initial server-selected filter from ?filter= query parameter
  const group = document.getElementById("vaccineFilterGroup");
  const initialFilter = group?.dataset.initialFilter || "all";
  if (initialFilter !== "all") {
    applyVaccineFilter(initialFilter);
  }
}

function setupAdministerButtons() {
  document.querySelectorAll(".btn-open-administer").forEach(btn => {
    btn.addEventListener("click", () => {
      openAdministerModal(
        btn.dataset.recordId,
        btn.dataset.vaccineName,
        btn.dataset.targetPeriod
      );
    });
  });
}

function setupAgeCalculator() {
  const dobInput = document.getElementById("childDOBInput");
  const ageDisplay = document.getElementById("calculatedAgeDisplay");
  if (!dobInput || !ageDisplay) return;

  dobInput.addEventListener("change", function () {
    if (!this.value) {
      ageDisplay.textContent = "Please select Date of Birth";
      return;
    }

    const dob = new Date(this.value);
    const today = new Date();
    const diffTime = today - dob;

    if (diffTime < 0) {
      ageDisplay.textContent = "Date of Birth cannot be in the future";
      return;
    }

    const diffDays = Math.floor(diffTime / (1000 * 60 * 60 * 24));
    const months = Math.floor(diffDays / 30.44);
    const years = Math.floor(months / 12);

    if (years >= 1) {
      const remainingMonths = months % 12;
      ageDisplay.textContent = `${years} year${years > 1 ? "s" : ""} ${remainingMonths > 0 ? `${remainingMonths} mo` : ""}`;
    } else if (months >= 1) {
      ageDisplay.textContent = `${months} month${months > 1 ? "s" : ""}`;
    } else {
      ageDisplay.textContent = `${diffDays} day${diffDays !== 1 ? "s" : ""}`;
    }
  });
}

// Modal handler for completing a vaccine record
function openAdministerModal(recordId, vaccineName, targetPeriod) {
  const modal = document.getElementById("administerModal");
  if (!modal) return;

  document.getElementById("modalRecordId").value = recordId;
  document.getElementById("modalVaccineTitle").textContent = `${vaccineName} (${targetPeriod})`;
  document.getElementById("modalAdminDate").value = new Date().toISOString().split("T")[0];

  const bsModal = new bootstrap.Modal(modal);
  bsModal.show();
}
