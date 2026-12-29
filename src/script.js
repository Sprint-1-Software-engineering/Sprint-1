"use strict";

const loginForm = document.getElementById("loginForm");
const registerForm = document.getElementById("registerForm");
const API_BASE_URL = "/api/v1";
const DARK_MODE_STORAGE_KEY = "tutorbridge_dark_mode";
const ANNOUNCEMENTS_REVIEWED_STORAGE_KEY = "tutorbridge_announcements_reviewed";
const tr = (key, vars) => (window.TB_I18N ? window.TB_I18N.t(key, vars) : key);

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

  const syncLabel = () => {
    const visible = input.type === "text";
    toggle.setAttribute("aria-pressed", String(visible));
    toggle.setAttribute("aria-label", visible ? tr("pw.hide") : tr("pw.show"));
  };

  toggle.addEventListener("click", () => {
    const isVisible = input.type === "text";
    input.type = isVisible ? "password" : "text";
    toggle.classList.toggle("visible", !isVisible);
    syncLabel();
  });

  if (window.TB_I18N) window.TB_I18N.onChange(syncLabel);
}

setupPasswordToggle("passwordToggle", "password");
setupPasswordToggle("registerPasswordToggle", "registerPassword");

function setError(input, messageElement, message, key = "") {
  const isInvalid = Boolean(message);
  messageElement.textContent = message;
  if (key) messageElement.dataset.errorKey = key;
  else delete messageElement.dataset.errorKey;
  input.setAttribute("aria-invalid", String(isInvalid));
  const inputWrap = input.closest(".input-wrap");
  if (inputWrap) inputWrap.classList.toggle("invalid", isInvalid);
}

function setFormMessage(element, key, fallback = "") {
  if (key) {
    element.dataset.errorKey = key;
    element.textContent = tr(key);
  } else {
    delete element.dataset.errorKey;
    element.textContent = fallback;
  }
}

if (window.TB_I18N) {
  window.TB_I18N.onChange(() => {
    document.querySelectorAll("[data-error-key]").forEach((el) => {
      if (el.dataset.errorKey && el.textContent) {
        el.textContent = tr(el.dataset.errorKey);
      }
    });
  });
}

function focusFirstInvalid(form, fallback) {
  const invalidInput = form.querySelector('input[aria-invalid="true"]');
  (invalidInput || fallback)?.focus();
}

function translateLoginErrorKey(status, data) {
  if (data && data.code === "approval_pending") return "login.err.approvalPending";
  if (data && data.code === "approval_rejected") return "login.err.approvalRejected";
  if (status === 429) return "login.err.throttled";
  if (status === 401) return "login.err.invalidCreds";
  return "";
}

if (loginForm) {
  const emailInput = document.getElementById("email");
  const passwordInput = document.getElementById("password");
  const loginRoleError = document.getElementById("loginRoleError");
  const formError = document.getElementById("loginFormError");

  loginForm.addEventListener("submit", (event) => {
    event.preventDefault();
    setFormMessage(formError, "");

    const emailError = document.getElementById("emailError");
    const passwordError = document.getElementById("passwordError");
    const email = emailInput.value.trim();
    const password = passwordInput.value;

    let isValid = true;

    if (!email) {
      setError(emailInput, emailError, tr("login.err.emailEmpty"), "login.err.emailEmpty");
      isValid = false;
    } else if (!emailInput.checkValidity()) {
      setError(emailInput, emailError, tr("login.err.emailInvalid"), "login.err.emailInvalid");
      isValid = false;
    } else {
      setError(emailInput, emailError, "");
    }

    if (!password) {
      setError(passwordInput, passwordError, tr("login.err.passwordEmpty"), "login.err.passwordEmpty");
      isValid = false;
    } else {
      setError(passwordInput, passwordError, "");
    }

    const selectedRole = loginForm.querySelector('input[name="loginRole"]:checked');
    setFormMessage(loginRoleError, selectedRole ? "" : "login.err.roleEmpty");
    if (!selectedRole) isValid = false;
    if (!isValid) {
      focusFirstInvalid(loginForm, loginForm.querySelector('input[name="loginRole"]'));
      return;
    }

    const submitButton = loginForm.querySelector(".submit-button");
    submitButton.querySelector("span").textContent = tr("login.submitting");
    submitButton.disabled = true;

    fetch(`${API_BASE_URL}/auth/login`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ email, password })
    })
      .then(async (response) => {
        const data = await response.json().catch(() => ({}));
        if (!response.ok) {
          const key = translateLoginErrorKey(response.status, data);
          const err = new Error(key ? tr(key) : ((data && data.message) || tr("login.err.failed")));
          err.key = key || "login.err.failed";
          throw err;
        }

        const accessToken = data.accessToken;
        const profileResponse = await fetch(`${API_BASE_URL}/users/me`, {
          headers: { Authorization: `Bearer ${accessToken}` }
        });
        const profile = await profileResponse.json().catch(() => ({}));
        if (!profileResponse.ok) {
          const err = new Error(profile.message || tr("login.err.profile"));
          err.key = "login.err.profile";
          throw err;
        }
        if (profile.role !== selectedRole.value) {
          const key = selectedRole.value === "teacher" ? "login.err.notTeacher" : "login.err.notStudent";
          const err = new Error(tr(key));
          err.key = key;
          throw err;
        }

        localStorage.setItem("tutorbridge_access_token", accessToken);
        submitButton.querySelector("span").textContent = tr("login.redirecting");
        window.location.href = "workspace.html";
      })
      .catch((error) => {
        submitButton.disabled = false;
        submitButton.querySelector("span").textContent = tr("login.submit");
        setFormMessage(formError, error.key || "", error.message);
        formError.focus();
      });
  });

  [emailInput, passwordInput].forEach((input) => {
    input.addEventListener("input", () => {
      setFormMessage(formError, "");
      const messageElement = input === emailInput
        ? document.getElementById("emailError")
        : document.getElementById("passwordError");
      setError(input, messageElement, "");
    });
  });

  loginForm.querySelectorAll('input[name="loginRole"]').forEach((input) => {
    input.addEventListener("change", () => {
      setFormMessage(loginRoleError, "");
    });
  });
}

if (registerForm) {
  const registerEmail = document.getElementById("registerEmail");
  const emailError = document.getElementById("registerEmailError");
  const roleInputs = registerForm.querySelectorAll('input[name="role"]');
  const roleError = document.getElementById("roleError");
  const teacherNotice = document.getElementById("teacherApprovalNotice");
  const submitLabel = document.getElementById("registerSubmitText");
  const terms = document.getElementById("terms");
  const termsError = document.getElementById("termsError");
  const formError = document.getElementById("registerFormError");

  const syncRoleUi = () => {
    const selected = registerForm.querySelector('input[name="role"]:checked');
    const isTeacher = Boolean(selected && selected.value === "teacher");
    if (teacherNotice) teacherNotice.hidden = !isTeacher;
    if (submitLabel && !registerForm.querySelector(".submit-button").disabled) {
      submitLabel.textContent = isTeacher ? tr("register.submitTeacher") : tr("register.submit");
    }
  };

  if (window.TB_I18N) window.TB_I18N.onChange(syncRoleUi);

  registerForm.addEventListener("submit", (event) => {
    event.preventDefault();
    formError.textContent = "";

    let isValid = true;
    const requiredTextFields = [
      ["firstName", "firstNameError", "register.err.firstName"],
      ["lastName", "lastNameError", "register.err.lastName"],
      ["registerEmail", "registerEmailError", "login.err.emailEmpty"]
    ];

    requiredTextFields.forEach(([inputId, errorId, emptyKey]) => {
      const input = document.getElementById(inputId);
      const error = document.getElementById(errorId);
      if (!input.value.trim()) {
        setError(input, error, tr(emptyKey), emptyKey);
        isValid = false;
      } else if (input.type === "email" && !input.checkValidity()) {
        setError(input, error, tr("login.err.emailInvalid"), "login.err.emailInvalid");
        isValid = false;
      } else {
        setError(input, error, "");
      }
    });

    const role = registerForm.querySelector('input[name="role"]:checked');
    setFormMessage(roleError, role ? "" : "register.err.role");
    roleInputs.forEach((input) => input.setAttribute("aria-invalid", String(!role)));
    if (!role) isValid = false;

    const password = document.getElementById("registerPassword");
    const confirmPassword = document.getElementById("confirmPassword");
    const passwordError = document.getElementById("registerPasswordError");
    const confirmError = document.getElementById("confirmPasswordError");

    if (!password.value) {
      setError(password, passwordError, tr("login.err.passwordEmpty"), "login.err.passwordEmpty");
      isValid = false;
    } else if (password.value.length < 12) {
      setError(password, passwordError, tr("register.err.passwordMin"), "register.err.passwordMin");
      isValid = false;
    } else if (password.value.length > 128) {
      setError(password, passwordError, tr("register.err.passwordMax"), "register.err.passwordMax");
      isValid = false;
    } else {
      setError(password, passwordError, "");
    }

    if (!confirmPassword.value) {
      setError(confirmPassword, confirmError, tr("register.err.confirmEmpty"), "register.err.confirmEmpty");
      isValid = false;
    } else if (confirmPassword.value !== password.value) {
      setError(confirmPassword, confirmError, tr("register.err.confirmMismatch"), "register.err.confirmMismatch");
      isValid = false;
    } else {
      setError(confirmPassword, confirmError, "");
    }

    setError(terms, termsError, terms.checked ? "" : tr("register.err.terms"), terms.checked ? "" : "register.err.terms");
    if (!terms.checked) isValid = false;

    if (!isValid) {
      focusFirstInvalid(registerForm);
      return;
    }

    const submitButton = registerForm.querySelector(".submit-button");
    const isTeacher = role.value === "teacher";
    submitButton.querySelector("span").textContent = isTeacher
      ? tr("register.submittingTeacher")
      : tr("register.submitting");
    submitButton.disabled = true;

    const firstName = document.getElementById("firstName").value.trim();
    const lastName = document.getElementById("lastName").value.trim();
    const fullName = `${firstName} ${lastName}`;
    const email = registerEmail.value.trim();

    const endpoint = isTeacher ? `${API_BASE_URL}/auth/teacher-applications` : `${API_BASE_URL}/auth/register`;
    const payload = isTeacher
      ? { name: fullName, email, password: password.value }
      : { name: fullName, email, password: password.value, role: "student" };

    fetch(endpoint, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload)
    })
      .then(async (response) => {
        const data = await response.json().catch(() => ({}));
        if (!response.ok) {
          const error = new Error(
            data.code === "conflict" ? tr("register.err.conflict") : (data.message || tr("register.err.failed"))
          );
          error.code = data.code;
          throw error;
        }
        if (isTeacher) {
          const heading = document.getElementById("registerHeading");
          const footer = document.getElementById("registerSignupFooter");
          const approvalView = document.getElementById("approvalPendingView");
          if (heading) heading.hidden = true;
          if (footer) footer.hidden = true;
          registerForm.hidden = true;
          document.getElementById("approvalApplicantName").textContent = data.name || fullName;
          document.getElementById("approvalApplicantEmail").textContent = data.email || email;
          approvalView.hidden = false;
          document.getElementById("approvalHeading")?.focus();
          return;
        }
        submitButton.querySelector("span").textContent = tr("register.created");
        setTimeout(() => { window.location.href = "login.html"; }, 700);
      })
      .catch((error) => {
        submitButton.disabled = false;
        syncRoleUi();
        if (error.code === "conflict") {
          setError(registerEmail, emailError, error.message);
          registerEmail.focus();
        } else {
          formError.textContent = error.message;
          formError.focus();
        }
      });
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
      syncRoleUi();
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
    menuToggle.setAttribute("aria-label", isOpen ? tr("nav.menuClose") : tr("nav.menuOpen"));
  };

  menuToggle.addEventListener("click", () => {
    setSidebarOpen(!obsSidebar.classList.contains("open"));
  });
  sidebarBackdrop.addEventListener("click", () => setSidebarOpen(false));
  obsSidebar.querySelectorAll(".nav-link").forEach((link) => {
    link.addEventListener("click", () => setSidebarOpen(false));
  });
  if (window.TB_I18N) {
    window.TB_I18N.onChange(() => {
      const isOpen = obsSidebar.classList.contains("open");
      menuToggle.setAttribute("aria-label", isOpen ? tr("nav.menuClose") : tr("nav.menuOpen"));
    });
  }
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
    fetch(`${API_BASE_URL}/users/me`, {
      headers: { Authorization: `Bearer ${accessToken}` }
    })
      .then(async (response) => {
        const data = await response.json();
        if (response.status === 401) {
          localStorage.removeItem("tutorbridge_access_token");
          window.location.href = "login.html";
          return;
        }
        if (!response.ok) throw new Error(data.message || tr("login.err.profile"));
        if (expectedDashboardRole && data.role !== expectedDashboardRole) {
          localStorage.removeItem("tutorbridge_access_token");
          window.location.replace("login.html");
          return;
        }
        setUserName(data.name);
        const profileEmail = document.querySelector("[data-profile-email]");
        if (profileEmail) profileEmail.textContent = data.email;
        const profileRole = document.querySelector("[data-profile-role]");
        if (profileRole) profileRole.textContent = data.role === "teacher" ? tr("role.teacher") : tr("role.student");
      })
      .catch((error) => {
        const nameError = document.getElementById("userNameError");
        if (nameError) nameError.textContent = error.message;
      });
  }
}
