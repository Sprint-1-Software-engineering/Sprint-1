"use strict";

const find = (id) => document.getElementById(id);
const tokenKey = "tutorbridge_access_token";
const sessionToken = localStorage.getItem(tokenKey);
const t = (key, vars) => (window.TB_I18N ? window.TB_I18N.t(key, vars) : key);
const currentLocale = () => (window.TB_I18N ? window.TB_I18N.locale() : "tr-TR");

let profile;
const connectionNames = new Map();
let detailRequest = 0;
let calendarRequest = 0;
let activeCancellationIds = [];

const fmtClock = () => new Intl.DateTimeFormat(currentLocale(), { hour: "2-digit", minute: "2-digit" });
const fmtFullDay = () => new Intl.DateTimeFormat(currentLocale(), { day: "numeric", month: "long", weekday: "long" });
const fmtWeekDates = () => new Intl.DateTimeFormat(currentLocale(), { day: "numeric", month: "long", year: "numeric" });
const fmtShortDate = () => new Intl.DateTimeFormat(currentLocale(), { day: "numeric", month: "short" });

async function api(path, method = "GET", body) {
  const token = localStorage.getItem(tokenKey);
  if (token !== sessionToken) {
    endSession();
    throw new Error(t("ws.sessionChanged"));
  }
  const headers = { Accept: "application/json" };
  if (token) headers.Authorization = "Bearer " + token;
  if (body && !(body instanceof FormData)) {
    headers["Content-Type"] = "application/json";
    body = JSON.stringify(body);
  }
  const response = await fetch("/api/v1" + path, { method, headers, body, cache: "no-store" });
  if (response.status === 401) {
    if (localStorage.getItem(tokenKey) === token) localStorage.removeItem(tokenKey);
    endSession();
    throw new Error(t("ws.sessionExpired"));
  }
  if (!response.ok) {
    const problem = await response.json().catch(() => ({}));
    const keyByStatus = {
      403: "ws.err.403",
      404: "ws.err.404",
      409: "ws.err.409",
      413: "ws.err.413",
      415: "ws.err.415",
      503: "ws.err.503",
    }[response.status];
    throw new Error(keyByStatus ? t(keyByStatus) : (problem.message || t("ws.err.generic", { status: response.status })));
  }
  return response;
}

async function apiVoid(path, method = "POST", body) {
  const response = await api(path, method, body);
  await response.text().catch(() => {});
}

function endSession() {
  detailRequest++;
  for (const dialog of document.querySelectorAll("dialog[open]")) dialog.close();
  find("workspace").hidden = true;
  find("display-name").textContent = "";
  find("welcome-name").textContent = "";
  find("assignment-detail").replaceChildren();
  for (const form of find("workspace").querySelectorAll("form")) form.reset();
  find("session").textContent = t("ws.sessionEnded");
  find("retry-profile").hidden = true;
  find("sign-in").hidden = false;
  find("sign-in").focus();
}

window.addEventListener("storage", () => {
  if (localStorage.getItem(tokenKey) !== sessionToken) endSession();
});

function element(tag, text) {
  const item = document.createElement(tag);
  item.textContent = text;
  return item;
}

function button(label, action, status) {
  const control = element("button", label);
  control.type = "button";
  control.addEventListener("click", async () => {
    control.disabled = true;
    try {
      await action();
    } catch (error) {
      status.textContent = error.message;
    } finally {
      control.disabled = false;
    }
  });
  return control;
}

function bindForm(id, action) {
  const form = find(id);
  const status = form.querySelector('[role="status"]');
  const error = form.querySelector('[role="alert"]');
  const submit = form.querySelector('button:not([type])');
  form.addEventListener("submit", async (event) => {
    event.preventDefault();
    if (submit.disabled) return;
    submit.disabled = true;
    status.textContent = t("ws.working");
    error.textContent = "";
    try {
      status.textContent = await action(new FormData(form), form);
    } catch (problem) {
      status.textContent = "";
      error.textContent = problem.message;
      if (!find("workspace").hidden) error.focus();
    } finally {
      submit.disabled = false;
    }
  });
}

// All three list endpoints return at most 200 records.
function countLabel(items) {
  return items.length === 200 ? "200+" : String(items.length);
}

function list(id, statusId, countId, path, render) {
  const output = find(id);
  const status = find(statusId);
  const count = find(countId);
  let latest = 0;
  return async () => {
    const request = ++latest;
    count.textContent = "…";
    status.textContent = t("ws.loading");
    try {
      const { items } = await (await api(path())).json();
      if (request !== latest || find("workspace").hidden) return;
      output.replaceChildren(...render(items));
      count.textContent = countLabel(items);
      status.textContent = items.length ? "" : t("ws.noResults");
    } catch (error) {
      if (request !== latest) return;
      count.textContent = "—";
      status.textContent = error.message;
    }
  };
}

const connectionsPath = () => profile.role === "teacher" ? "/teachers/me/students" : "/students/me/teachers";
const refreshConnections = list("connection-list", "connections-state", "connection-count", connectionsPath, (items) => {
  const teacher = profile.role === "teacher";
  const selection = teacher ? find("share").elements.studentId : find("slots").elements.teacherId;
  const current = selection.value;
  selection.replaceChildren(new Option(t("ws.conn.choose"), ""));
  connectionNames.clear();
  for (const user of items) {
    selection.add(new Option(user.name, user.id));
    connectionNames.set(user.id, user.name);
  }
  if (connectionNames.has(current)) selection.value = current;
  else if (!teacher && items.length === 1) selection.value = items[0].id;
  return items.map((user) => {
    const row = element("li", "");
    const details = element("div", user.name);
    details.append(element("small", user.email));
    row.append(details);
    return row;
  });
});

async function showAssignment(id) {
  const target = find("assignment-detail");
  const request = ++detailRequest;
  target.replaceChildren(element("p", t("ws.assign.loading")));
  try {
    const result = await api("/assignments/" + encodeURIComponent(id));
    const item = await result.json();
    if (request !== detailRequest || find("workspace").hidden) return;
    const status = element("p", "");
    status.setAttribute("role", "status");
    const download = button(t("ws.assign.download", { file: item.fileName }), async () => {
      status.textContent = t("ws.assign.downloading");
      try {
        const response = await api("/assignments/" + encodeURIComponent(id) + "/file");
        const url = URL.createObjectURL(await response.blob());
        const link = document.createElement("a");
        link.href = url;
        link.download = item.fileName;
        link.click();
        setTimeout(() => URL.revokeObjectURL(url), 1000);
        status.textContent = t("ws.assign.downloadRequested");
      } catch (error) {
        if (request === detailRequest && !find("workspace").hidden) {
          target.replaceChildren(element("p", error.message));
          find("refresh-assignments").focus();
        }
      }
    }, status);
    target.replaceChildren(element("h3", item.title), element("p", item.instructions), download, status);
  } catch (error) {
    if (request === detailRequest && !find("workspace").hidden) {
      target.replaceChildren(element("p", error.message));
    }
  }
}

const refreshAssignments = list("assignment-list", "assignments-state", "assignment-count", () => "/assignments", (items) => {
  detailRequest++;
  find("assignment-detail").replaceChildren();
  return items.map((item) => {
    const row = element("li", "");
    row.append(button(item.title, () => showAssignment(item.id), find("assignments-state")));
    return row;
  });
});

const time = (value) => new Date(value).toLocaleString(currentLocale());
const interval = (data, start, end) => {
  const from = data.get(start), to = data.get(end);
  if (from && to && new Date(from) >= new Date(to)) throw new Error(t("ws.err.range"));
  const values = {};
  if (from) values[start] = new Date(from).toISOString();
  if (to) values[end] = new Date(to).toISOString();
  return values;
};

function calendarParameters(data) {
  const params = new URLSearchParams(interval(data, "from", "to"));
  if (data.get("status")) params.set("status", data.get("status"));
  return params;
}

function statusLabel(value) {
  const map = {
    pending: "ws.lessons.statusPending",
    approved: "ws.lessons.statusApproved",
    rejected: "ws.lessons.statusRejected",
    cancelled: "ws.lessons.statusCancelled",
  };
  return t(map[value] || value);
}

async function loadCalendar(data) {
  const request = ++calendarRequest;
  const target = find("booking-list");
  const { items } = await (await api("/bookings?" + calendarParameters(data))).json();
  if (request !== calendarRequest || find("workspace").hidden) return "";
  target.replaceChildren();
  const status = find("calendar").querySelector('[role="status"]');
  const clock = fmtClock();
  for (const item of items) {
    const row = element("li", "");
    const person = connectionNames.get(profile.role === "teacher" ? item.studentId : item.teacherId);
    const start = new Date(item.startTime);
    const end = new Date(item.endTime);
    const when = element("div", "");
    when.className = "booking-time";
    when.append(element("strong", clock.formatRange(start, end)),
      element("small", start.toLocaleDateString(currentLocale(), { dateStyle: "full" })));
    const details = element("div", "");
    details.className = "booking-details";
    if (item.subject) details.append(element("strong", item.subject));
    if (person) details.append(element(item.subject ? "small" : "strong", person));
    if (item.studentNote) details.append(element("p", t("ws.lessons.studentNote", { note: item.studentNote })));
    if (item.rejectionReason) {
      const reason = element("p", t("ws.lessons.rejectReason", { reason: item.rejectionReason }));
      reason.className = "reason";
      details.append(reason);
    }
    if (item.status === "cancelled" && item.cancelledBy) {
      const by = element("p", item.cancelledBy === "student"
        ? t("ws.lessons.cancelledByStudent")
        : t("ws.lessons.cancelledByTeacher"));
      by.className = "cancelled-by";
      details.append(by);
    }
    row.append(when, details);
    const state = element("span", statusLabel(item.status));
    state.className = "booking-state " + item.status;
    row.append(state);
    const actions = [];
    const change = (next) => async () => {
      const payload = { status: next };
      if (next === "rejected") {
        const reason = await confirmRejection(item, person);
        if (reason === null) return;
        if (reason) payload.rejectionReason = reason;
      }
      for (const action of actions) action.disabled = true;
      try {
        await apiVoid("/bookings/" + encodeURIComponent(item.id) + "/status", "PATCH", payload);
      } catch (error) {
        for (const action of actions) action.disabled = false;
        throw error;
      }
      row.remove();
      void refreshNotifications();
      const message = t("ws.lessons.statusUpdated." + next);
      try {
        const result = await loadCalendar(new FormData(find("calendar")));
        if (result) status.textContent = message + " " + result;
      } catch {
        status.textContent = message + " " + t("ws.lessons.reloadHint");
      }
    };
    if (item.status === "pending" && profile.role === "teacher") {
      if (new Date(item.startTime) > new Date()) actions.push(button(t("ws.lessons.approve"), change("approved"), status));
      actions.push(button(t("ws.lessons.reject"), change("rejected"), status));
    }
    const canCancel = profile.role === "teacher"
      ? item.status === "approved"
      : ["pending", "approved"].includes(item.status);
    if (canCancel && new Date(item.startTime) > new Date()) {
      actions.push(button(t("ws.lessons.cancel"), change("cancelled"), status));
    }
    row.append(...actions);
    target.append(row);
  }
  return items.length ? t("ws.lessons.count", { count: countLabel(items) }) : t("ws.lessons.empty");
}

bindForm("invite", async (data) => {
  const result = await api("/invitations", "POST", { studentEmail: data.get("email") });
  const invitation = await result.json();
  return t("ws.conn.inviteCreated", { code: invitation.code, expires: time(invitation.expiresAt) });
});
bindForm("accept", async (data, form) => {
  await apiVoid("/invitations/accept", "POST", { code: data.get("code") });
  form.reset();
  await refreshConnections();
  return t("ws.conn.inviteAccepted");
});
bindForm("share", async (data, form) => {
  await apiVoid("/assignments", "POST", data);
  form.reset();
  await refreshAssignments();
  return t("ws.assign.shared");
});

// Use local calendar dates for week boundaries, and UTC only at the API boundary.
function dayAt(date, offset, hour = 0) {
  const day = new Date(date);
  day.setDate(day.getDate() + offset);
  day.setHours(hour, 0, 0, 0);
  return day;
}

function monday(date) {
  return dayAt(date, -((date.getDay() + 6) % 7));
}

function localDate(date) {
  return [date.getFullYear(), date.getMonth() + 1, date.getDate()]
    .map(value => String(value).padStart(2, "0")).join("-");
}

let weekStart = monday(new Date());
let weekRequest = 0;
let weekBusy = false;
let weekSnapshot = "";

function chooseWeek(date) {
  weekStart = monday(date);
  find("week-date").value = localDate(date);
  find("week-range").textContent = fmtWeekDates().formatRange(weekStart, dayAt(weekStart, 6));
  find("week-message").textContent = "";
  void loadWeek();
}

find("previous-week").onclick = () => chooseWeek(dayAt(weekStart, -7));
find("next-week").onclick = () => chooseWeek(dayAt(weekStart, 7));
find("this-week").onclick = () => chooseWeek(new Date());
find("week-date").onchange = (event) => {
  if (event.target.value) chooseWeek(new Date(event.target.value + "T12:00"));
};
find("slot-teacher").onchange = () => {
  find("week-message").textContent = "";
  void loadWeek();
};

function scheduleTeacher() {
  return profile.role === "teacher" ? profile.id : find("slot-teacher").value;
}

async function changeSlot(start, end, slot, details = {}) {
  if (weekBusy) return;
  if (start <= new Date()) {
    find("week-message").textContent = t("ws.sched.pastSlot");
    return loadWeek(true);
  }
  const teacher = profile.role === "teacher";
  if (!teacher && (!slot || slot.teacherId !== scheduleTeacher())) return;
  weekBusy = true;
  find("week-grid").setAttribute("aria-busy", "true");
  const message = find("week-message");
  message.textContent = t("ws.sched.saving");
  try {
    if (!teacher) {
      await apiVoid("/bookings", "POST", { availabilityId: slot.id, ...details });
      message.textContent = t("ws.sched.reqSent");
    } else if (slot) {
      await apiVoid("/availability/" + encodeURIComponent(slot.id), "DELETE");
      message.textContent = t("ws.sched.slotClosed");
    } else {
      await apiVoid("/availability", "POST", { startTime: start.toISOString(), endTime: end.toISOString() });
      message.textContent = t("ws.sched.slotOpened");
    }
  } catch (error) {
    message.textContent = error.message;
  } finally {
    await loadWeek(true);
    weekBusy = false;
    find("week-grid").removeAttribute("aria-busy");
  }
}

let subjectDraft = [];
let savedSubjects = [];
const subjectDialog = find("subjects-dialog");
const subjectError = subjectDialog.querySelector('[role="alert"]');
const subjectForm = find("add-subject");

function renderSubjects() {
  const listEl = find("subject-list");
  listEl.replaceChildren();
  for (const name of subjectDraft) {
    const row = element("li", name);
    const remove = button(t("ws.subj.remove"), () => {
      subjectDraft = subjectDraft.filter(value => value !== name);
      renderSubjects();
    }, subjectError);
    remove.className = "secondary";
    remove.setAttribute("aria-label", t("ws.subj.removeAria", { name }));
    row.append(remove);
    listEl.append(row);
  }
}

find("edit-subjects").onclick = async () => {
  find("edit-subjects").disabled = true;
  try {
    const result = await (await api("/subjects")).json();
    if (find("workspace").hidden || find("schedule").hidden) return;
    savedSubjects = result.subjects;
    subjectDraft = [...savedSubjects];
    subjectForm.reset();
    subjectError.textContent = "";
    renderSubjects();
    subjectDialog.showModal();
  } catch (error) {
    find("week-error").textContent = error.message;
  } finally {
    find("edit-subjects").disabled = false;
  }
};

function addSubject() {
  const input = subjectForm.elements.subject;
  const name = input.value.trim();
  subjectError.textContent = "";
  if (!name) subjectError.textContent = t("ws.subj.errEmpty");
  else if (subjectDraft.length >= 30) subjectError.textContent = t("ws.subj.errMax");
  else if (subjectDraft.some(item => item.localeCompare(name, currentLocale(), { sensitivity: "accent" }) === 0)) {
    subjectError.textContent = t("ws.subj.errDup");
  }
  if (subjectError.textContent) return false;
  subjectDraft.push(name);
  input.value = "";
  renderSubjects();
  input.focus();
  return true;
}

subjectForm.onsubmit = event => {
  event.preventDefault();
  addSubject();
};
find("cancel-subjects").onclick = () => subjectDialog.close();
find("save-subjects").onclick = async () => {
  if (subjectForm.elements.subject.value.trim() && !addSubject()) return;
  subjectDialog.inert = true;
  try {
    await apiVoid("/subjects", "POST", { subjects: subjectDraft, previous: savedSubjects });
    subjectDialog.close();
    find("week-message").textContent = t("ws.subj.saved");
  } catch (error) {
    subjectError.textContent = error.message;
  } finally {
    subjectDialog.inert = false;
  }
};

let subjectRequest = 0;

async function selectHour(start, end, slot) {
  if (weekBusy) return;
  if (profile.role === "teacher") return changeSlot(start, end, slot);
  const dialog = find("request-dialog");
  const form = find("request-form");
  const options = find("subject-options");
  const error = form.querySelector('[role="alert"]');
  const name = find("slot-teacher").selectedOptions[0].textContent;
  const clock = fmtClock();
  find("request-info").textContent = name + " · " + fmtFullDay().format(start) + ", " +
    clock.format(start) + "–" + clock.format(end);
  form.reset();
  error.textContent = "";
  options.replaceChildren();
  find("subject-choices").hidden = true;
  find("send-request").disabled = true;
  dialog.showModal();
  const request = ++subjectRequest;
  try {
    const result = await (await api("/subjects?teacherId=" + encodeURIComponent(slot.teacherId))).json();
    if (request !== subjectRequest || !dialog.open) return;
    for (const subject of result.subjects) {
      const label = document.createElement("label");
      const choice = document.createElement("input");
      choice.type = "radio";
      choice.name = "subject";
      choice.value = subject;
      choice.required = true;
      choice.checked = result.subjects.length === 1;
      label.append(choice, subject);
      options.append(label);
    }
    find("subject-choices").hidden = result.subjects.length === 0;
    find("send-request").disabled = false;
  } catch (problem) {
    if (request === subjectRequest) error.textContent = problem.message;
  }
  form.onsubmit = event => {
    event.preventDefault();
    if (find("send-request").disabled) return;
    dialog.close();
    void changeSlot(start, end, slot, Object.fromEntries(new FormData(form)));
  };
}

find("dismiss-request").onclick = () => find("request-dialog").close();

function confirmRejection(item, person) {
  const dialog = find("reject-dialog");
  const form = find("reject-form");
  const start = new Date(item.startTime);
  find("reject-info").textContent = [person, item.subject, fmtFullDay().format(start), fmtClock().format(start)]
    .filter(Boolean).join(" · ");
  form.reset();
  dialog.returnValue = "";
  form.onsubmit = event => {
    event.preventDefault();
    dialog.close("reject");
  };
  dialog.showModal();
  return new Promise(resolve => {
    dialog.addEventListener("close", () => {
      const rv = dialog.returnValue;
      dialog.returnValue = "";
      resolve(rv === "reject" ? form.elements.reason.value.trim() : null);
    }, { once: true });
  });
}
find("cancel-reject").onclick = () => find("reject-dialog").close();

function overlaps(item, start, end) {
  return Date.parse(item.startTime) < end && Date.parse(item.endTime) > start;
}

function updateHour(control, start, end, slots, bookings) {
  const teacher = profile.role === "teacher";
  const slot = slots.find(item => overlaps(item, start, end));
  const booking = bookings.find(item => overlaps(item, start, end));
  const exact = slot && Date.parse(slot.startTime) === +start && Date.parse(slot.endTime) === +end;
  const lang = window.TB_I18N ? window.TB_I18N.getLang() : "tr";
  const state = lang + ":" + (booking?.status || (start <= new Date() ? "past" : slot?.id || "closed"));
  if (control.dataset.state === state) return;
  control.dataset.state = state;
  control.className = "";
  control.textContent = "";
  control.onclick = null;
  control.disabled = true;
  const clock = fmtClock();
  let label = t("ws.sched.cellClosed");
  if (booking) {
    control.className = booking.status;
    label = booking.status === "approved" ? t("ws.sched.cellApproved") : t("ws.sched.cellPending");
    control.textContent = booking.status === "approved" ? t("ws.sched.cellApprovedShort") : t("ws.sched.cellPendingShort");
  } else if (start <= new Date()) {
    control.className = "past";
    label = t("ws.sched.cellPast");
  } else if (slot && !exact) {
    control.className = "partial";
    control.textContent = t("ws.sched.cellPartialShort");
    label = t("ws.sched.cellPartial");
  } else if (slot || teacher) {
    control.disabled = false;
    control.className = slot ? "open" : "closed";
    control.textContent = slot ? clock.format(start) : "+";
    label = !teacher ? t("ws.sched.cellOpenStudent") : slot ? t("ws.sched.cellOpenTeacher") : t("ws.sched.cellClosedTeacher");
    control.onclick = () => selectHour(start, end, slot);
  }
  control.title = fmtFullDay().format(start) + " " + clock.format(start) + "–" + clock.format(end) + " · " + label;
  control.setAttribute("aria-label", control.title);
  control.dataset.hour = localDate(start) + "T" + String(start.getHours()).padStart(2, "0") + ":00";
}

function buildWeek(days) {
  const header = document.createElement("thead");
  const headings = header.insertRow();
  headings.append(element("th", t("ws.sched.hourCol")));
  for (const day of days) {
    const heading = element("th", day.toLocaleDateString(currentLocale(), { weekday: "short" }));
    heading.scope = "col";
    heading.append(element("strong", day.getDate()));
    if (+day === +dayAt(new Date(), 0)) heading.className = "today";
    headings.append(heading);
  }

  const body = document.createElement("tbody");
  for (let hour = 10; hour < 22; hour++) {
    const row = body.insertRow();
    const heading = element("th", hour + ":00");
    heading.scope = "row";
    row.append(heading);
    for (let i = 0; i < days.length; i++) {
      const control = document.createElement("button");
      control.type = "button";
      row.insertCell().append(control);
    }
  }
  find("week-grid").replaceChildren(header, body);
}

function renderWeek(slots, bookings) {
  const grid = find("week-grid");
  const days = Array.from({ length: 7 }, (_, i) => dayAt(weekStart, i));
  const weekKey = localDate(weekStart) + ":" + currentLocale();
  if (!grid.rows.length || grid.dataset.week !== weekKey) {
    buildWeek(days);
    grid.dataset.week = weekKey;
  }
  // Keep focus, scroll position and unchanged cells intact during refreshes.
  for (const row of grid.tBodies[0].rows) {
    const hour = 10 + row.sectionRowIndex;
    days.forEach((day, i) => {
      const control = row.cells[i + 1].firstElementChild;
      updateHour(control, dayAt(day, 0, hour), dayAt(day, 0, hour + 1), slots, bookings);
    });
  }

  // Keep existing custom lengths and times outside the hourly grid accessible.
  const listEl = find("slot-list");
  listEl.replaceChildren();
  for (const slot of slots) {
    const start = new Date(slot.startTime);
    const end = new Date(slot.endTime);
    if (bookings.some(item => overlaps(item, start, end))) continue;
    const row = element("li", time(start) + " → " + time(end));
    const label = profile.role === "teacher" ? t("ws.sched.removeSlot") : t("ws.sched.requestLesson");
    row.append(button(label, () => selectHour(start, end, slot), find("week-error")));
    listEl.append(row);
  }
}

async function loadWeek(quiet = false) {
  const request = ++weekRequest;
  const teacherId = scheduleTeacher();
  const error = find("week-error");
  if (!quiet || !teacherId) {
    find("week-grid").replaceChildren();
    find("slot-list").replaceChildren();
    weekSnapshot = "";
  }
  if (!teacherId) {
    error.textContent = "";
    find("week-message").textContent = connectionNames.size
      ? t("ws.sched.chooseTeacher")
      : t("ws.sched.noTeacher");
    return;
  }
  const range = { from: weekStart.toISOString(), to: dayAt(weekStart, 7).toISOString() };
  try {
    const [availability, calendarRes] = await Promise.all([
      api("/availability?" + new URLSearchParams({ ...range, teacherId })),
      api("/bookings?" + new URLSearchParams(range)),
    ]);
    const slots = (await availability.json()).items;
    const items = (await calendarRes.json()).items;
    if (request !== weekRequest || find("schedule").hidden || find("workspace").hidden) return;
    const bookings = items.filter(item => item.status === "approved" ||
      (item.status === "pending" && item.teacherId === teacherId));
    // A teacher may have several requests for the same slot. Show the confirmed one first.
    bookings.sort((a, b) => Number(b.status === "approved") - Number(a.status === "approved"));
    error.textContent = "";
    const snapshot = JSON.stringify([currentLocale(), slots, bookings, Math.floor(Date.now() / 3600000)]);
    if (weekSnapshot !== snapshot) renderWeek(slots, bookings);
    weekSnapshot = snapshot;
  } catch (problem) {
    if (request !== weekRequest) return;
    weekSnapshot = "";
    find("week-grid").replaceChildren();
    find("slot-list").replaceChildren();
    error.textContent = problem.message;
  }
}

bindForm("publish", async (data, form) => {
  const times = interval(data, "startTime", "endTime");
  await apiVoid("/availability", "POST", times);
  form.reset();
  chooseWeek(new Date(times.startTime));
  return t("ws.sched.published");
});
bindForm("slots", async () => {
  await loadWeek();
  return "";
});

const calendar = find("calendar");
let period = "all";
let selectedDay = new Date();

function setPeriod(mode, date = selectedDay) {
  period = mode;
  selectedDay = date;
  const start = mode === "week" ? monday(date) : dayAt(date, 0);
  const end = dayAt(start, mode === "week" ? 7 : 1);
  const limited = mode === "week" || mode === "day";
  for (const btn of calendar.querySelectorAll("[data-period]")) {
    btn.setAttribute("aria-pressed", String(btn.dataset.period === mode));
  }
  find("lesson-range").hidden = !limited;
  find("period-title").textContent = fmtWeekDates().formatRange(start, dayAt(end, -1));
  find("lesson-date").value = limited ? localDate(date) : "";
  if (mode !== "custom") {
    find("custom-range").open = false;
    calendar.elements.from.value = limited ? localDate(start) + "T00:00" : "";
    calendar.elements.to.value = limited ? localDate(end) + "T00:00" : "";
  }
}

function browsePeriod(mode, date) {
  setPeriod(mode, date);
  calendar.requestSubmit();
}

for (const btn of calendar.querySelectorAll("[data-period]")) {
  btn.onclick = () => browsePeriod(btn.dataset.period);
}
find("period-today").onclick = () => browsePeriod("day", new Date());
find("period-back").onclick = () => browsePeriod(period, dayAt(selectedDay, period === "week" ? -7 : -1));
find("period-next").onclick = () => browsePeriod(period, dayAt(selectedDay, period === "week" ? 7 : 1));
find("lesson-date").onchange = event => {
  const date = event.target.value;
  if (date) browsePeriod(period === "week" ? "week" : "day", new Date(date + "T12:00"));
  else browsePeriod("all");
};
calendar.elements.status.onchange = () => calendar.requestSubmit();
find("custom-range").oninput = () => setPeriod("custom");
calendar.onsubmit = async event => {
  event.preventDefault();
  const status = calendar.querySelector('[role="status"]');
  const alert = calendar.querySelector('[role="alert"]');
  alert.textContent = "";
  const request = calendarRequest + 1;
  try {
    const message = await loadCalendar(new FormData(calendar));
    if (request === calendarRequest) status.textContent = message;
  } catch (error) {
    if (request !== calendarRequest) return;
    find("booking-list").replaceChildren();
    status.textContent = "";
    alert.textContent = error.message;
  }
};
calendar.onreset = () => setTimeout(() => {
  if (!find("workspace").hidden) browsePeriod("all", new Date());
}, 0);
find("refresh-connections").addEventListener("click", refreshConnections);
find("refresh-assignments").addEventListener("click", refreshAssignments);

let overviewRequest = 0;

async function refreshLessonCount() {
  const request = ++overviewRequest;
  const count = find("lesson-count");
  count.textContent = "…";
  const filters = new URLSearchParams({ from: new Date().toISOString(), status: "approved" });
  try {
    const { items } = await (await api("/bookings?" + filters)).json();
    if (request === overviewRequest) count.textContent = countLabel(items);
  } catch {
    if (request === overviewRequest) count.textContent = "—";
  }
}

let pendingRequest = 0;

async function refreshRequests() {
  if (!profile || profile.role !== "teacher") return;
  const request = ++pendingRequest;
  const link = find("requests");
  const params = new URLSearchParams({ status: "pending", from: new Date().toISOString() });
  try {
    const { items } = await (await api("/bookings?" + params)).json();
    if (request !== pendingRequest) return;
    link.hidden = !items.length;
    link.textContent = t("ws.notif.pending", { count: countLabel(items) });
  } catch {
    if (request === pendingRequest) link.hidden = true;
  }
}

function seenCancellationsKey() {
  return "tutorbridge_seen_cancellations_" + (profile ? profile.id : "");
}

function loadSeenCancellations() {
  try {
    return new Set(JSON.parse(localStorage.getItem(seenCancellationsKey()) || "[]"));
  } catch {
    return new Set();
  }
}

function markCancellationsSeen(ids) {
  if (!profile || !ids.length) return;
  const seen = loadSeenCancellations();
  for (const id of ids) seen.add(id);
  try {
    localStorage.setItem(seenCancellationsKey(), JSON.stringify(Array.from(seen).slice(-200)));
  } catch {}
}

let cancelRequest = 0;

async function refreshCancellations() {
  if (!profile || !["teacher", "student"].includes(profile.role)) {
    find("cancellations").hidden = true;
    return;
  }
  const request = ++cancelRequest;
  const banner = find("cancellations");
  const link = find("cancellations-link");
  const otherRole = profile.role === "teacher" ? "student" : "teacher";
  try {
    const { items } = await (await api("/bookings?status=cancelled")).json();
    if (request !== cancelRequest || find("workspace").hidden) return;
    const seen = loadSeenCancellations();
    const unseen = items
      .filter((item) => item.cancelledBy === otherRole && !seen.has(item.id))
      .sort((a, b) => String(b.cancelledAt || b.startTime).localeCompare(String(a.cancelledAt || a.startTime)));
    activeCancellationIds = unseen.map((item) => item.id);
    if (!unseen.length) {
      banner.hidden = true;
      return;
    }
    const latest = unseen[0];
    const personId = profile.role === "teacher" ? latest.studentId : latest.teacherId;
    const person = connectionNames.get(personId);
    const when = fmtShortDate().format(new Date(latest.startTime)) + " " + fmtClock().format(new Date(latest.startTime));
    const parts = [person, latest.subject, when].filter(Boolean);
    const detail = parts.length ? " (" + parts.join(" · ") + ")" : "";
    const msgKey = otherRole === "student" ? "ws.notif.cancelled" : "ws.notif.cancelledByTeacher";
    link.textContent = t(msgKey, { count: unseen.length, detail });
    banner.hidden = false;
  } catch {
    if (request === cancelRequest) banner.hidden = true;
  }
}

function refreshNotifications() {
  void refreshRequests();
  void refreshCancellations();
}

find("requests").onclick = () => {
  const form = find("calendar");
  setPeriod("all");
  form.elements.status.value = "pending";
  if (!find("lessons").hidden) form.requestSubmit();
};

find("cancellations-link").onclick = () => {
  const form = find("calendar");
  markCancellationsSeen(activeCancellationIds);
  activeCancellationIds = [];
  find("cancellations").hidden = true;
  setPeriod("all");
  form.elements.status.value = "cancelled";
  if (!find("lessons").hidden) form.requestSubmit();
};

find("dismiss-cancellations").onclick = () => {
  markCancellationsSeen(activeCancellationIds);
  activeCancellationIds = [];
  find("cancellations").hidden = true;
};

function refreshLiveData() {
  if (document.hidden || find("workspace").hidden || weekBusy || find("request-dialog").open) return;
  if (!find("schedule").hidden && find("week-grid").rows.length) void loadWeek(true);
  if (!find("overview").hidden) void refreshLessonCount();
  refreshNotifications();
}

window.addEventListener("focus", refreshLiveData);
window.setInterval(refreshLiveData, 15000);

async function showPage() {
  if (find("workspace").hidden) return;
  const links = Array.from(document.querySelectorAll(".nav-link"));
  const active = links.find((link) => link.hash === location.hash) || links[0];
  for (const link of links) {
    const current = link === active;
    find(link.hash.slice(1)).hidden = !current;
    link.classList.toggle("active", current);
    if (current) link.setAttribute("aria-current", "page");
    else link.removeAttribute("aria-current");
  }
  const title = active.textContent.trim();
  find("page-name").textContent = title;
  document.title = "TutorBridge | " + title;
  window.scrollTo(0, 0);

  for (const dialog of document.querySelectorAll("dialog[open]")) dialog.close();
  void refreshRequests();
  const connections = refreshConnections();
  connections.then(() => refreshCancellations());
  if (active.hash === "#overview") {
    void refreshAssignments();
    void refreshLessonCount();
  } else if (active.hash === "#schedule") {
    weekRequest++;
    find("week-grid").replaceChildren();
    find("slot-list").replaceChildren();
    await connections;
    if (!find("schedule").hidden && !find("workspace").hidden) chooseWeek(weekStart);
  } else if (active.hash === "#lessons") {
    await connections;
    if (!find("lessons").hidden && !find("workspace").hidden) find("calendar").requestSubmit();
  } else if (active.hash === "#assignments") {
    void refreshAssignments();
  }
}

window.addEventListener("hashchange", () => {
  showPage();
  document.querySelector("main").focus({ preventScroll: true });
});

function displayProfile(teacher) {
  const role = teacher ? t("role.teacher") : t("role.student");
  const people = teacher ? t("role.student.plural") : t("role.teacher.plural");
  const today = new Date();
  const year = today.getFullYear() - (today.getMonth() < 8 ? 1 : 0);
  find("academic-year").textContent = t("ws.academicYear", { start: year, end: year + 1 });
  find("today").textContent = today.toLocaleDateString(currentLocale(), { dateStyle: "full" });
  find("panel-name").textContent = t("ws.panelName", { role });
  find("role-name").textContent = role;
  find("menu-heading").textContent = t("ws.menuHeading", { role: role.toLocaleUpperCase(currentLocale()) });
  const mine = teacher ? t("role.student.mine") : t("role.teacher.mine");
  find("connections-label").textContent = mine;
  find("connections-title").textContent = mine;
  find("people-label").textContent = people;
  find("person-unit").textContent = teacher ? t("role.student.unit") : t("role.teacher.unit");
  find("welcome-description").textContent = teacher ? t("ws.overview.descTeacher") : t("ws.overview.descStudent");
  find("schedule-hint").textContent = teacher ? t("ws.sidebar.hoursTeacher") : t("ws.sidebar.hoursStudent");
  find("schedule-description").textContent = teacher ? t("ws.sched.descTeacher") : t("ws.sched.descStudent");
  find("slot-summary").textContent = teacher ? t("ws.sched.listTeacher") : t("ws.sched.listStudent");
  find("initial").textContent = Array.from(profile.name.trim())[0]?.toLocaleUpperCase(currentLocale()) || "";
  find("display-name").textContent = profile.name;
  find("identity-role").textContent = " · " + profile.role;
  find("welcome-name").textContent = profile.name;
}

if (window.TB_I18N) {
  window.TB_I18N.onChange(() => {
    if (!profile || find("workspace").hidden) {
      if (!find("sign-in").hidden) find("session").textContent = t("ws.sessionEnded");
      return;
    }
    displayProfile(profile.role === "teacher");
    const active = document.querySelector(".nav-link.active");
    if (active) {
      const title = active.textContent.trim();
      find("page-name").textContent = title;
      document.title = "TutorBridge | " + title;
    }
    setPeriod(period, selectedDay);
    if (!find("schedule").hidden) {
      find("week-range").textContent = fmtWeekDates().formatRange(weekStart, dayAt(weekStart, 6));
      void loadWeek(true);
    }
    if (!find("lessons").hidden) find("calendar").requestSubmit();
    if (!find("connections").hidden) void refreshConnections();
    if (!find("assignments").hidden) void refreshAssignments();
    if (subjectDialog.open) renderSubjects();
    refreshNotifications();
  });
}

async function start() {
  find("retry-profile").hidden = true;
  find("session").textContent = t("ws.loadingProfile");
  try {
    profile = await (await api("/users/me")).json();
    if (!["teacher", "student"].includes(profile.role)) throw new Error(t("ws.roleUnavailable"));
    const teacher = profile.role === "teacher";
    displayProfile(teacher);
    for (const id of ["invite", "share", "publish"]) find(id).hidden = !teacher;
    find("accept").hidden = teacher;
    find("teacher-field").hidden = teacher;
    find("edit-subjects").hidden = !teacher;
    find("session").textContent = "";
    find("workspace").hidden = false;
    showPage();
  } catch (error) {
    if (find("sign-in").hidden) {
      find("session").textContent = error.message;
      find("retry-profile").hidden = false;
    }
  }
}

find("retry-profile").addEventListener("click", start);
start();
