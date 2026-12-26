"use strict";

const find = (id) => document.getElementById(id);
const tokenKey = "tutorbridge_access_token";
let profile;
let detailRequest = 0;
let calendarRequest = 0;

async function api(path, method = "GET", body) {
  const token = localStorage.getItem(tokenKey);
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
    throw new Error("Your session expired. Sign in again.");
  }
  if (!response.ok) {
    const problem = await response.json().catch(() => ({}));
    const label = {
      403: "You do not have access to this action.",
      404: "The item or backend endpoint is unavailable.",
      409: "This changed while you were working. Refresh and try again.",
      413: "Files must be at most 10 MiB.",
      415: "Choose a valid PDF, JPEG or PNG file.",
      503: "This service is not available yet.",
    }[response.status];
    throw new Error(label || problem.message || ("Request failed (" + response.status + ")."));
  }
  return response;
}

function endSession() {
  detailRequest++;
  find("workspace").hidden = true;
  find("identity").textContent = "";
  find("assignment-detail").replaceChildren();
  for (const form of find("workspace").querySelectorAll("form")) form.reset();
  find("session").textContent = "Sign in to continue. Unfinished changes will not be sent automatically.";
  find("retry-profile").hidden = true;
  find("sign-in").hidden = false;
  find("sign-in").focus();
}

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
    status.textContent = "Working…";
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

function list(id, statusId, action) {
  const output = find(id);
  const status = find(statusId);
  let latest = 0;
  return async () => {
    const request = ++latest;
    output.replaceChildren();
    status.textContent = "Loading…";
    try {
      const rows = await action();
      if (request !== latest) return;
      output.append(...rows);
      status.textContent = rows.length ? "" : "No results.";
    } catch (error) {
      if (request === latest) status.textContent = error.message;
    }
  };
}

const refreshConnections = list("connection-list", "connections-state", async () => {
  const teacher = profile.role === "teacher";
  const selection = teacher ? find("share").elements.studentId : find("slots").elements.teacherId;
  const current = selection.value;
  selection.replaceChildren(new Option("Choose a connection", ""));
  const response = await api(teacher ? "/teachers/me/students" : "/students/me/teachers");
  const { items } = await response.json();
  for (const user of items) selection.add(new Option(user.name, user.id));
  if (items.some((user) => user.id === current)) selection.value = current;
  return items.map((user) => element("li", user.name));
});

async function showAssignment(id) {
  const target = find("assignment-detail");
  const request = ++detailRequest;
  target.replaceChildren(element("p", "Loading assignment…"));
  try {
    const result = await api("/assignments/" + encodeURIComponent(id));
    const item = await result.json();
    if (request !== detailRequest || find("workspace").hidden) return;
    const status = element("p", "");
    status.setAttribute("role", "status");
    const download = button("Download " + item.fileName, async () => {
      status.textContent = "Downloading…";
      try {
        const response = await api("/assignments/" + encodeURIComponent(id) + "/file");
        const url = URL.createObjectURL(await response.blob());
        const link = document.createElement("a");
        link.href = url;
        link.download = item.fileName;
        link.click();
        setTimeout(() => URL.revokeObjectURL(url), 1000);
        status.textContent = "Download requested.";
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

const refreshAssignments = list("assignment-list", "assignments-state", async () => {
  detailRequest++;
  find("assignment-detail").replaceChildren();
  const { items } = await (await api("/assignments")).json();
  return items.map((item) => {
    const row = element("li", "");
    row.append(button(item.title, () => showAssignment(item.id), find("assignments-state")));
    return row;
  });
});

const time = (value) => new Date(value).toLocaleString();
const interval = (data, start, end) => {
  const from = data.get(start), to = data.get(end);
  if (from && to && new Date(from) >= new Date(to)) throw new Error("From must be earlier than To.");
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

async function loadCalendar(data) {
  const request = ++calendarRequest;
  const target = find("booking-list");
  target.replaceChildren();
  const { items } = await (await api("/bookings?" + calendarParameters(data))).json();
  if (request !== calendarRequest || find("workspace").hidden) return "";
  const status = find("calendar").querySelector('[role="status"]');
  for (const item of items) {
    const row = element("li", time(item.startTime) + " → " + time(item.endTime) + " · " + item.status + " ");
    const actions = [];
    const change = (next) => async () => {
      for (const action of actions) action.disabled = true;
      try {
        await api("/bookings/" + encodeURIComponent(item.id) + "/status", "PATCH", { status: next });
      } catch (error) {
        for (const action of actions) action.disabled = false;
        throw error;
      }
      row.remove();
      const message = "Booking " + next + ".";
      try {
        const result = await loadCalendar(new FormData(find("calendar")));
        if (result) status.textContent = message + " " + result;
      } catch {
        status.textContent = message + " Select Apply filters to reload the calendar.";
      }
    };
    if (item.status === "pending" && profile.role === "teacher") {
      actions.push(button("Approve", change("approved"), status), button("Reject", change("rejected"), status));
    }
    if (["pending", "approved"].includes(item.status) && new Date(item.startTime) > new Date()) {
      actions.push(button("Cancel booking", change("cancelled"), status));
    }
    row.append(...actions);
    target.append(row);
  }
  return items.length ? "Lessons loaded." : "No lessons match these filters.";
}

bindForm("invite", async (data) => {
  const result = await api("/invitations", "POST", { studentEmail: data.get("email") });
  const invitation = await result.json();
  return "Share code " + invitation.code + " yourself. Expires " + time(invitation.expiresAt) + ".";
});
bindForm("accept", async (data, form) => {
  await api("/invitations/accept", "POST", { code: data.get("code") });
  form.reset();
  await refreshConnections();
  return "Invitation accepted.";
});
bindForm("share", async (data, form) => {
  await api("/assignments", "POST", data);
  form.reset();
  await refreshAssignments();
  return "Assignment shared.";
});
bindForm("publish", async (data, form) => {
  await api("/availability", "POST", interval(data, "startTime", "endTime"));
  form.reset();
  return "Slot published. Select Load availability to refresh.";
});
bindForm("slots", async (data) => {
  const output = find("slot-list");
  output.replaceChildren();
  const teacher = profile.role === "teacher";
  const id = teacher ? profile.id : data.get("teacherId");
  if (!id) throw new Error("Choose a connected teacher.");
  const { items } = await (await api("/availability?" + new URLSearchParams({ teacherId: id }))).json();
  const status = find("slots").querySelector('[role="status"]');
  for (const slot of items) {
    const row = element("li", time(slot.startTime) + " → " + time(slot.endTime) + " ");
    const action = teacher ? async () => {
      await api("/availability/" + encodeURIComponent(slot.id), "DELETE");
      row.remove();
      status.textContent = "Slot removed.";
    } : async () => {
      await api("/bookings", "POST", { availabilityId: slot.id });
      row.remove();
      status.textContent = "Lesson requested. Select Apply filters to see it in your calendar.";
    };
    row.append(button(teacher ? "Remove slot" : "Request lesson", action, status));
    output.append(row);
  }
  return items.length ? "Availability loaded." : "No available slots.";
});
bindForm("calendar", loadCalendar);
// Native reset defaults are applied after the reset event dispatch finishes.
find("calendar").addEventListener("reset", () => setTimeout(() => {
  if (!find("workspace").hidden) find("calendar").requestSubmit();
}, 0));
find("refresh-connections").addEventListener("click", refreshConnections);
find("refresh-assignments").addEventListener("click", refreshAssignments);

async function start() {
  find("retry-profile").hidden = true;
  find("session").textContent = "Loading your profile…";
  try {
    profile = await (await api("/users/me")).json();
    if (!["teacher", "student"].includes(profile.role)) throw new Error("Workspace role is unavailable.");
    const teacher = profile.role === "teacher";
    find("identity").textContent = profile.name + " · " + profile.role;
    for (const id of ["invite", "share", "publish"]) find(id).hidden = !teacher;
    find("accept").hidden = teacher;
    find("teacher-field").hidden = teacher;
    find("session").textContent = "";
    find("workspace").hidden = false;
    void refreshConnections();
    void refreshAssignments();
  } catch (error) {
    if (find("sign-in").hidden) {
      find("session").textContent = error.message;
      find("retry-profile").hidden = false;
    }
  }
}

find("retry-profile").addEventListener("click", start);
start();
