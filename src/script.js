
const loginForm = document.getElementById("loginForm");
const registerForm = document.getElementById("registerForm");
const API_BASE_URL = window.location.protocol === "http:"
  && window.location.hostname === "127.0.0.1"
  && window.location.port === "8000"
  ? ""
  : "http://127.0.0.1:8000";
const DARK_MODE_STORAGE_KEY = "tutorbridge_dark_mode";
const ANNOUNCEMENTS_REVIEWED_STORAGE_KEY = "tutorbridge_announcements_reviewed";
const isDashboardPage = document.body.classList.contains("body");
const dashboardPath = window.location.pathname;
const isTeacherDashboard = dashboardPath.endsWith("/teacher_main_page.html")
  || dashboardPath.endsWith("/teacher_courses.html")
  || dashboardPath.endsWith("/teacher_schedule.html")
  || dashboardPath.endsWith("/teacher_students.html")
  || dashboardPath.endsWith("/teacher_announcements.html")
  || dashboardPath.endsWith("/teacher_materials.html");
const isStudentDashboard = dashboardPath.endsWith("/student_main_page.html")
  || dashboardPath.endsWith("/courses.html")
  || dashboardPath.endsWith("/schedule.html")
  || dashboardPath.endsWith("/announcements.html")
  || dashboardPath.endsWith("/documents.html");
const expectedDashboardRole = isTeacherDashboard ? "teacher" : (isStudentDashboard ? "student" : null);
if (isDashboardPage && expectedDashboardRole) {
  const accessToken = localStorage.getItem("tutorbridge_access_token");
  if (!accessToken) {
    window.location.replace("login.html");
  }
}
const darkModeEnabled = isDashboardPage && localStorage.getItem(DARK_MODE_STORAGE_KEY) === "true";
if (isDashboardPage) document.body.classList.toggle("dark-mode", darkModeEnabled);
const isAnnouncementsPage = isDashboardPage
  && (window.location.pathname.endsWith("/announcements.html")
    || window.location.pathname.endsWith("/teacher_announcements.html"));
if (isAnnouncementsPage) localStorage.setItem(ANNOUNCEMENTS_REVIEWED_STORAGE_KEY, "true");
const announcementsReviewed = isDashboardPage
  && localStorage.getItem(ANNOUNCEMENTS_REVIEWED_STORAGE_KEY) === "true";
if (announcementsReviewed) {
  document.querySelectorAll("[data-unread-announcement-count], .notification-dot").forEach((indicator) => {
    indicator.hidden = true;
  });
}

function setupPasswordToggle(toggleId, inputId) {
  const toggle = document.getElementById(toggleId);
  const input = document.getElementById(inputId);
  if (!toggle || !input) return;

  toggle.addEventListener("click", () => {
    const isVisible = input.type === "text";
    input.type = isVisible ? "password" : "text";
    toggle.classList.toggle("visible", !isVisible);
    toggle.setAttribute("aria-label", isVisible ? "Şifreyi göster" : "Şifreyi gizle");
  });
}

setupPasswordToggle("passwordToggle", "password");
setupPasswordToggle("registerPasswordToggle", "registerPassword");

function setError(input, messageElement, message) {
  const isInvalid = Boolean(message);
  messageElement.textContent = message;
  input.setAttribute("aria-invalid", String(isInvalid));
  const inputWrap = input.closest(".input-wrap");
  if (inputWrap) inputWrap.classList.toggle("invalid", isInvalid);
}

function focusFirstInvalid(form) {
  const invalidInput = form.querySelector('input[aria-invalid="true"]');
  if (invalidInput) invalidInput.focus();
}

if (loginForm) {
  const emailInput = document.getElementById("email");
  const passwordInput = document.getElementById("password");
  const loginRoleError = document.getElementById("loginRoleError");
  const formError = document.getElementById("loginFormError");

  loginForm.addEventListener("submit", (event) => {
    event.preventDefault();
    formError.textContent = "";

    const emailError = document.getElementById("emailError");
    const passwordError = document.getElementById("passwordError");
    const email = emailInput.value.trim();
    const password = passwordInput.value;

    let isValid = true;

    if (!email) {
      setError(emailInput, emailError, "E-posta adresinizi girin.");
      isValid = false;
    } else if (!emailInput.checkValidity()) {
      setError(emailInput, emailError, "Geçerli bir e-posta adresi girin.");
      isValid = false;
    } else {
      setError(emailInput, emailError, "");
    }

    if (!password) {
      setError(passwordInput, passwordError, "Şifrenizi girin.");
      isValid = false;
    } else {
      setError(passwordInput, passwordError, "");
    }

    const selectedRole = loginForm.querySelector('input[name="loginRole"]:checked');
    loginRoleError.textContent = selectedRole ? "" : "Giriş türünü seçin.";
    if (!selectedRole) isValid = false;
    if (!isValid) {
      focusFirstInvalid(loginForm);
      return;
    }

    if (isValid) {
      const submitButton = loginForm.querySelector(".submit-button");
      submitButton.querySelector("span").textContent = "Giriş yapılıyor...";
      submitButton.disabled = true;

      fetch(`${API_BASE_URL}/api/v1/auth/login`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ email, password })
      })
        .then(async (response) => {
          const data = await response.json();
          if (!response.ok) throw new Error(data.message || "Giriş yapılamadı.");

          const accessToken = data.accessToken;
          localStorage.setItem("tutorbridge_access_token", accessToken);
          const profileResponse = await fetch(`${API_BASE_URL}/api/v1/users/me`, {
            headers: { Authorization: `Bearer ${accessToken}` }
          });
          const profile = await profileResponse.json();
          if (!profileResponse.ok) {
            throw new Error(profile.message || "Kullanıcı bilgisi alınamadı.");
          }
          if (profile.role !== selectedRole.value) {
            localStorage.removeItem("tutorbridge_access_token");
            throw new Error(selectedRole.value === "teacher"
              ? "Bu hesap öğretmen hesabı değil."
              : "Bu hesap öğrenci hesabı değil.");
          }

          submitButton.querySelector("span").textContent = "Yönlendiriliyorsunuz...";
          window.location.href = selectedRole.value === "teacher"
            ? "teacher_main_page.html"
            : "student_main_page.html";
        })
        .catch((error) => {
          submitButton.disabled = false;
          submitButton.querySelector("span").textContent = "Giriş yap";
          formError.textContent = error.message;
          formError.focus();
        });
    }
  });

  [emailInput, passwordInput].forEach((input) => {
    input.addEventListener("input", () => {
      formError.textContent = "";
      const messageElement = input === emailInput
        ? document.getElementById("emailError")
        : document.getElementById("passwordError");
      setError(input, messageElement, "");
    });
  });

  loginForm.querySelectorAll('input[name="loginRole"]').forEach((input) => {
    input.addEventListener("change", () => {
      loginRoleError.textContent = "";
    });
  });
}

if (registerForm) {
  const registerEmail = document.getElementById("registerEmail");
  const emailError = document.getElementById("registerEmailError");
  const roleInputs = registerForm.querySelectorAll('input[name="role"]');
  const roleError = document.getElementById("roleError");
  const terms = document.getElementById("terms");
  const termsError = document.getElementById("termsError");
  const formError = document.getElementById("registerFormError");

  registerForm.addEventListener("submit", (event) => {
    event.preventDefault();
    formError.textContent = "";

    let isValid = true;
    const requiredTextFields = [
      ["firstName", "firstNameError", "Adınızı girin."],
      ["lastName", "lastNameError", "Soyadınızı girin."],
      ["registerEmail", "registerEmailError", "E-posta adresinizi girin."]
    ];

    requiredTextFields.forEach(([inputId, errorId, emptyMessage]) => {
      const input = document.getElementById(inputId);
      const error = document.getElementById(errorId);
      if (!input.value.trim()) {
        setError(input, error, emptyMessage);
        isValid = false;
      } else if (input.type === "email" && !input.checkValidity()) {
        setError(input, error, "Geçerli bir e-posta adresi girin.");
        isValid = false;
      } else {
        setError(input, error, "");
      }
    });

    const role = registerForm.querySelector('input[name="role"]:checked');
    roleError.textContent = role ? "" : "Hesap türünüzü seçin.";
    roleInputs.forEach((input) => input.setAttribute("aria-invalid", String(!role)));
    if (!role) isValid = false;

    const password = document.getElementById("registerPassword");
    const confirmPassword = document.getElementById("confirmPassword");
    const passwordError = document.getElementById("registerPasswordError");
    const confirmError = document.getElementById("confirmPasswordError");

    if (!password.value) {
      setError(password, passwordError, "Şifrenizi girin.");
      isValid = false;
    } else if (password.value.length < 12) {
      setError(password, passwordError, "Şifre en az 12 karakter olmalıdır.");
      isValid = false;
    } else if (password.value.length > 128) {
      setError(password, passwordError, "Şifre en fazla 128 karakter olmalıdır.");
      isValid = false;
    } else {
      setError(password, passwordError, "");
    }

    if (!confirmPassword.value) {
      setError(confirmPassword, confirmError, "Şifrenizi tekrar girin.");
      isValid = false;
    } else if (confirmPassword.value !== password.value) {
      setError(confirmPassword, confirmError, "Şifreler eşleşmiyor.");
      isValid = false;
    } else {
      setError(confirmPassword, confirmError, "");
    }

    setError(terms, termsError, terms.checked ? "" : "Devam etmek için koşulları kabul edin.");
    if (!terms.checked) isValid = false;

    if (!isValid) {
      focusFirstInvalid(registerForm);
      return;
    }

    if (isValid) {
      const submitButton = registerForm.querySelector(".submit-button");
      submitButton.querySelector("span").textContent = "Hesap oluşturuluyor...";
      submitButton.disabled = true;

      const firstName = document.getElementById("firstName").value.trim();
      const lastName = document.getElementById("lastName").value.trim();

      fetch(`${API_BASE_URL}/api/v1/auth/register`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          name: `${firstName} ${lastName}`,
          email: document.getElementById("registerEmail").value.trim(),
          password: password.value,
          role: registerForm.querySelector('input[name="role"]:checked').value
        })
      })
        .then(async (response) => {
          const data = await response.json();
          if (!response.ok) {
            const error = new Error(data.message || "Kayıt oluşturulamadı.");
            error.code = data.code;
            throw error;
          }
          submitButton.querySelector("span").textContent = "Hesap oluşturuldu";
          setTimeout(() => window.location.href = "login.html", 700);
        })
        .catch((error) => {
          submitButton.disabled = false;
          submitButton.querySelector("span").textContent = "Hesap oluştur";
          if (error.code === "conflict") {
            setError(registerEmail, emailError, error.message);
            registerEmail.focus();
          } else {
            formError.textContent = error.message;
            formError.focus();
          }
        });
    }
  });

  registerForm.querySelectorAll("input").forEach((input) => {
    input.addEventListener("input", () => {
      formError.textContent = "";
      const errorId = input.id ? `${input.id}Error` : "";
      const error = errorId ? document.getElementById(errorId) : null;
      if (error) setError(input, error, "");
    });
  });

  roleInputs.forEach((input) => {
    input.addEventListener("change", () => {
      roleError.textContent = "";
      roleInputs.forEach((roleInput) => roleInput.setAttribute("aria-invalid", "false"));
    });
  });

  terms.addEventListener("change", () => {
    setError(terms, termsError, "");
  });
}

const menuToggle = document.getElementById("menuToggle");
const obsSidebar = document.getElementById("obsSidebar");
const sidebarBackdrop = document.getElementById("sidebarBackdrop");

if (menuToggle && obsSidebar && sidebarBackdrop) {
  const setSidebarOpen = (isOpen) => {
    obsSidebar.classList.toggle("open", isOpen);
    sidebarBackdrop.classList.toggle("visible", isOpen);
    menuToggle.setAttribute("aria-expanded", String(isOpen));
    menuToggle.setAttribute("aria-label", isOpen ? "Menüyü kapat" : "Menüyü aç");
  };

  menuToggle.addEventListener("click", () => {
    setSidebarOpen(!obsSidebar.classList.contains("open"));
  });
  sidebarBackdrop.addEventListener("click", () => setSidebarOpen(false));
  obsSidebar.querySelectorAll(".nav-link").forEach((link) => {
    link.addEventListener("click", () => setSidebarOpen(false));
  });
}

const logoutButton = document.getElementById("logoutButton");
if (logoutButton) {
  logoutButton.addEventListener("click", () => {
    localStorage.removeItem("tutorbridge_access_token");
    window.location.href = "login.html";
  });
}

const profileMenu = document.getElementById("profileMenu");
const profileButton = document.getElementById("profileButton");
const profilePopover = document.getElementById("profilePopover");
const profileCloseButton = document.getElementById("profileCloseButton");
const profileTabList = profilePopover?.querySelector('[role="tablist"]');
const profileTabs = profileTabList ? Array.from(profileTabList.querySelectorAll('[role="tab"]')) : [];
const profilePanels = profileTabs.map((tab) => document.getElementById(tab.getAttribute("aria-controls")));

if (profileMenu && profileButton && profilePopover && profileCloseButton && profileTabs.length === 2) {
  const closeProfile = (returnFocus = false) => {
    profilePopover.hidden = true;
    profileButton.setAttribute("aria-expanded", "false");
    if (returnFocus) profileButton.focus();
  };

  const selectProfileTab = (selectedTab) => {
    profileTabs.forEach((tab, index) => {
      const isSelected = tab === selectedTab;
      tab.setAttribute("aria-selected", String(isSelected));
      tab.tabIndex = isSelected ? 0 : -1;
      profilePanels[index].hidden = !isSelected;
    });
  };

  profileButton.addEventListener("click", () => {
    const isOpen = profilePopover.hidden;
    profilePopover.hidden = !isOpen;
    profileButton.setAttribute("aria-expanded", String(isOpen));
  });

  profileCloseButton.addEventListener("click", () => closeProfile(true));
  profileTabs.forEach((tab) => {
    tab.addEventListener("click", () => selectProfileTab(tab));
  });

  profileTabList.addEventListener("keydown", (event) => {
    const currentIndex = profileTabs.indexOf(document.activeElement);
    let nextIndex;
    if (event.key === "ArrowRight") nextIndex = (currentIndex + 1) % profileTabs.length;
    if (event.key === "ArrowLeft") nextIndex = (currentIndex - 1 + profileTabs.length) % profileTabs.length;
    if (event.key === "Home") nextIndex = 0;
    if (event.key === "End") nextIndex = profileTabs.length - 1;
    if (nextIndex === undefined) return;
    event.preventDefault();
    profileTabs[nextIndex].focus();
    selectProfileTab(profileTabs[nextIndex]);
  });

  document.addEventListener("click", (event) => {
    if (!profileMenu.contains(event.target)) closeProfile();
  });
  document.addEventListener("keydown", (event) => {
    if (event.key === "Escape" && !profilePopover.hidden) closeProfile(true);
  });
}

const announcementIndicatorPreference = document.getElementById("announcementIndicatorPreference");
const notificationDot = document.getElementById("notificationDot");
if (announcementIndicatorPreference && notificationDot) {
  const showIndicator = localStorage.getItem("tutorbridge_show_announcement_indicator") !== "false";
  announcementIndicatorPreference.checked = showIndicator;
  notificationDot.hidden = !showIndicator || announcementsReviewed;
  announcementIndicatorPreference.addEventListener("change", () => {
    localStorage.setItem("tutorbridge_show_announcement_indicator", String(announcementIndicatorPreference.checked));
    notificationDot.hidden = !announcementIndicatorPreference.checked || announcementsReviewed;
  });
}

const darkModePreference = document.getElementById("darkModePreference");
if (darkModePreference) {
  darkModePreference.checked = darkModeEnabled;
  darkModePreference.addEventListener("change", () => {
    const isEnabled = darkModePreference.checked;
    document.body.classList.toggle("dark-mode", isEnabled);
    localStorage.setItem(DARK_MODE_STORAGE_KEY, String(isEnabled));
  });
}

const userNameTargets = document.querySelectorAll("[data-user-name]");
if (userNameTargets.length > 0) {
  const setUserName = (name) => {
    userNameTargets.forEach((element) => {
      element.textContent = name;
    });
    const profileName = document.querySelector("[data-profile-name]");
    if (profileName) profileName.textContent = name;
    const initial = Array.from(name.trim())[0] || "Ö";
    document.querySelectorAll("[data-user-initial]").forEach((element) => {
      element.textContent = initial.toLocaleUpperCase("tr-TR");
    });
  };

  const accessToken = localStorage.getItem("tutorbridge_access_token");
  if (accessToken) {
    fetch(`${API_BASE_URL}/api/v1/users/me`, {
      headers: { Authorization: `Bearer ${accessToken}` }
    })
      .then(async (response) => {
        const data = await response.json();
        if (response.status === 401) {
          localStorage.removeItem("tutorbridge_access_token");
          window.location.href = "login.html";
          return;
        }
        if (!response.ok) throw new Error(data.message || "Kullanıcı bilgisi alınamadı.");
        if (expectedDashboardRole && data.role !== expectedDashboardRole) {
          localStorage.removeItem("tutorbridge_access_token");
          window.location.replace("login.html");
          return;
        }
        setUserName(data.name);
        const profileEmail = document.querySelector("[data-profile-email]");
        if (profileEmail) profileEmail.textContent = data.email;
        const profileRole = document.querySelector("[data-profile-role]");
        if (profileRole) profileRole.textContent = data.role === "teacher" ? "Öğretmen" : "Öğrenci";
      })
      .catch((error) => {
        const nameError = document.getElementById("userNameError");
        if (nameError) nameError.textContent = error.message;
      });
  }
}
