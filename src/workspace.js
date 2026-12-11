const API_BASE_URL = window.location.protocol === "http:"
  && window.location.hostname === "127.0.0.1"
  && window.location.port === "8000"
  ? ""
  : "http://127.0.0.1:8000";
const token = localStorage.getItem("tutorbridge_access_token");
const errorElement = document.getElementById("workspaceError");

if (!token) {
  window.location.replace("login.html");
} else {
  initializeWorkspace();
}

async function apiRequest(path, options = {}) {
  const headers = { ...(options.headers || {}) };
  if (token) headers.Authorization = `Bearer ${token}`;
  const response = await fetch(`${API_BASE_URL}${path}`, { ...options, headers });
  const body = await response.json();
  if (!response.ok) throw new Error(body.message || "İşlem tamamlanamadı.");
  return body;
}

async function initializeWorkspace() {
  try {
    const profile = await apiRequest("/api/v1/users/me");
    document.getElementById("workspaceName").textContent = profile.name;
    document.getElementById("workspaceRole").textContent =
      profile.role === "teacher" ? "Öğretmen" : "Öğrenci";
    if (profile.role === "teacher") {
      document.getElementById("teacherWorkspace").hidden = false;
      await loadConnections("teacher");
    } else {
      document.getElementById("studentWorkspace").hidden = false;
      await loadConnections("student");
    }
  } catch (error) {
    localStorage.removeItem("tutorbridge_access_token");
    window.location.replace("login.html");
  }
}

async function loadConnections(role) {
  const target = role === "teacher" ? "teacherConnections" : "studentConnections";
  const path = role === "teacher"
    ? "/api/v1/teachers/me/students"
    : "/api/v1/students/me/teachers";
  try {
    const data = await apiRequest(path);
    const container = document.getElementById(target);
    container.replaceChildren();
    if (!data.items.length) {
      const empty = document.createElement("p");
      empty.textContent = "Henüz bağlantı yok.";
      container.appendChild(empty);
      return;
    }
    data.items.forEach((item) => {
      const row = document.createElement("div");
      row.className = "workspace-list-item";
      row.textContent = `${item.name} - ${item.email}`;
      container.appendChild(row);
    });
  } catch (error) {
    document.getElementById(target).textContent = error.message;
  }
}

document.getElementById("workspaceLogout").addEventListener("click", () => {
  localStorage.removeItem("tutorbridge_access_token");
  window.location.replace("login.html");
});

const invitationForm = document.getElementById("invitationForm");
if (invitationForm) {
  invitationForm.addEventListener("submit", async (event) => {
    event.preventDefault();
    const result = document.getElementById("invitationResult");
    result.textContent = "";
    try {
      const email = document.getElementById("studentEmail").value.trim();
      const data = await apiRequest("/api/v1/invitations", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ studentEmail: email })
      });
      result.textContent = `Davet oluşturuldu. Davet kodu: ${data.code}`;
      await loadConnections("teacher");
    } catch (error) {
      result.textContent = error.message;
    }
  });
}

const acceptInvitationForm = document.getElementById("acceptInvitationForm");
if (acceptInvitationForm) {
  acceptInvitationForm.addEventListener("submit", async (event) => {
    event.preventDefault();
    const result = document.getElementById("acceptResult");
    result.textContent = "";
    try {
      await apiRequest("/api/v1/invitations/accept", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          code: document.getElementById("invitationCode").value.trim()
        })
      });
      result.textContent = "Davet kabul edildi.";
      await loadConnections("student");
    } catch (error) {
      result.textContent = error.message;
    }
  });
}
