/* -------------------------------
   INIT & THEME
--------------------------------*/
document.addEventListener("DOMContentLoaded", () => {
    // 1. Restore Theme
    if (localStorage.getItem("theme") === "dark") {
        document.body.classList.add("dark-mode");
        document.querySelector(".mode-toggle").textContent = "☀️";
    }

    // 2. Initialize 3D Tilt
    initTilt();

    // 3. Setup Form Submission Safety Check
    const form = document.getElementById("uploadForm");
    if (form) {
        form.addEventListener("submit", function(e) {
            const input = document.getElementById("fileInput");
            
            // Strict validation
            if (!input.files || input.files.length === 0) {
                e.preventDefault(); // STOP submission
                showToast("⚠️ Please select a prescription image first!", "error");
                return false;
            }

            // If valid, show loader
            document.getElementById("loaderOverlay").style.display = "flex";
        });
    }
});

/* -------------------------------
   FILE HANDLING (Robust)
--------------------------------*/
// 1. When file is selected via Browse
function handleFileSelect(input) {
    if (input.files && input.files[0]) {
        updateUI(input.files[0].name);
    }
}

// 2. Drag Over Animation
function handleDragOver(event) {
    event.preventDefault();
    document.getElementById("drop-area").style.borderColor = "var(--primary)";
}

// 3. Drop Handling
function handleDrop(event) {
    event.preventDefault();
    document.getElementById("drop-area").style.borderColor = "#cbd5e1";
    
    const files = event.dataTransfer.files;
    if (files.length > 0) {
        const input = document.getElementById("fileInput");
        // Assign files to input
        input.files = files;
        updateUI(files[0].name);
    }
}

function updateUI(fileName) {
    const dropArea = document.getElementById("drop-area");
    dropArea.innerHTML = `
        <div class="scanner-line"></div>
        <div class="icon-wrapper"><span class="upload-icon">✅</span></div>
        <p style="color:#0d6efd; font-weight:bold; font-size:18px;">${fileName}</p>
    `;
    
    // Show progress bar
    const container = document.getElementById("progressContainer");
    const bar = document.getElementById("progressBar");
    container.classList.remove("hidden");
    bar.style.width = "0%";
    setTimeout(() => bar.style.width = "100%", 200);
}

/* -------------------------------
   UI UTILITIES
--------------------------------*/
function toggleSidebar() {
    document.getElementById("sidebar").classList.toggle("collapsed");
    document.querySelector(".navbar").classList.toggle("shifted");
    document.querySelector(".main-content").classList.toggle("shifted");
}

function toggleTheme() {
    document.body.classList.toggle("dark-mode");
    const isDark = document.body.classList.contains("dark-mode");
    document.querySelector(".mode-toggle").textContent = isDark ? "☀️" : "🌙";
    localStorage.setItem("theme", isDark ? "dark" : "light");
}

function adjustValue(inputId, amount) {
    const input = document.getElementById(inputId);
    if(input) {
        let val = parseFloat(input.value) || 0;
        val = Math.max(0, val + amount);
        input.value = val;
    }
}

function initTilt() {
    const card = document.querySelector(".upload-card");
    const container = document.querySelector(".upload-section");
    if (card && container) {
        container.addEventListener("mousemove", (e) => {
            let xAxis = (window.innerWidth / 2 - e.pageX) / 25;
            let yAxis = (window.innerHeight / 2 - e.pageY) / 25;
            card.style.transform = `rotateY(${xAxis}deg) rotateX(${yAxis}deg)`;
        });
        container.addEventListener("mouseleave", () => {
            card.style.transform = `rotateY(0deg) rotateX(0deg)`;
        });
    }
}

/* -------------------------------
   TOAST NOTIFICATIONS
--------------------------------*/
function showToast(message, type = 'info') {
    const box = document.getElementById("toast-box");
    if (!box) return;
    
    const toast = document.createElement("div");
    toast.classList.add("toast", type);
    
    const icon = type === 'error' ? '❌' : '✅';
    toast.innerHTML = `<span>${icon}</span> <span>${message}</span>`;
    
    box.appendChild(toast);

    // Remove after 3 seconds
    setTimeout(() => {
        toast.style.animation = "fadeOut 0.3s ease forwards";
        setTimeout(() => toast.remove(), 300);
    }, 3000);
}