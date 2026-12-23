const state = {
  token: localStorage.getItem("sg_token") || "",
  user: null,
  roles: [],
};

function el(tag, className, text) {
  const node = document.createElement(tag);
  if (className) node.className = className;
  if (text !== undefined && text !== null) node.textContent = String(text);
  return node;
}

function showToast(message, kind = "info") {
  const box = document.getElementById("toast-container");
  const toast = el("div", `toast ${kind}`, message);
  box.appendChild(toast);
  setTimeout(() => toast.remove(), 4000);
}

async function api(path, options = {}) {
  const headers = Object.assign({ "Content-Type": "application/json" }, options.headers || {});
  if (state.token) {
    headers["Authorization"] = `Bearer ${state.token}`;
  }
  const resp = await fetch(path, Object.assign({}, options, { headers }));
  const data = await resp.json().catch(() => ({}));
  if (!resp.ok) {
    throw new Error(data.error || `Request failed (${resp.status})`);
  }
  return data;
}

function buildTable(headers, rows) {
  const wrap = el("div", "table-wrap");
  const table = el("table");
  const thead = el("thead");
  const htr = el("tr");
  headers.forEach((h) => htr.appendChild(el("th", "", h)));
  thead.appendChild(htr);
  table.appendChild(thead);

  const tbody = el("tbody");
  if (!rows.length) {
    const tr = el("tr");
    const td = el("td", "muted", "No records found.");
    td.colSpan = headers.length;
    tr.appendChild(td);
    tbody.appendChild(tr);
  } else {
    rows.forEach((row) => {
      const tr = el("tr");
      row.forEach((cell) => {
        const td = el("td");
        if (cell instanceof Node) {
          td.appendChild(cell);
        } else {
          td.textContent = cell === null || cell === undefined ? "-" : String(cell);
        }
        tr.appendChild(td);
      });
      tbody.appendChild(tr);
    });
  }
  table.appendChild(tbody);
  wrap.appendChild(table);
  return wrap;
}

function statusBadge(status) {
  return el("span", `badge badge-${status}`, status);
}

function clearAndAppend(id, node) {
  const target = document.getElementById(id);
  target.replaceChildren(node);
}

/* ---------------- AUTHENTICATION & STARTUP ---------------- */

async function loadPublicRoles() {
  try {
    const data = await api("/api/public/roles");
    state.roles = data.roles || [];
    const reqSel = document.getElementById("req-role");
    reqSel.replaceChildren();
    state.roles.forEach((r) => {
      const opt = el("option", "", r.role_name);
      opt.value = r.role_id;
      reqSel.appendChild(opt);
    });
  } catch (err) {
    showToast(err.message, "error");
  }
}

function enterDashboard(user) {
  state.user = user;
  document.getElementById("auth-view").classList.add("hidden");
  document.getElementById("app-view").classList.remove("hidden");

  document.getElementById("user-name").textContent = `${user.full_name} (${user.employee_code})`;
  document.getElementById("user-meta").textContent = `${user.user_role} | ${user.email}`;

  document.querySelectorAll(".nav-btn").forEach((btn) => {
    const allowed = btn.dataset.roles;
    if (!allowed) {
      btn.classList.remove("hidden");
    } else {
      const allowedList = allowed.split(",");
      btn.classList.toggle("hidden", !allowedList.includes(user.user_role));
    }
  });

  const gapSel = document.getElementById("gap-target-role");
  gapSel.replaceChildren();
  state.roles.forEach((r) => {
    const opt = el("option", "", `Target: ${r.role_name}`);
    opt.value = r.role_id;
    if (r.role_id === user.role_id) opt.selected = true;
    gapSel.appendChild(opt);
  });

  activatePanel("panel-overview");
}

function exitDashboard() {
  state.token = "";
  state.user = null;
  localStorage.removeItem("sg_token");
  document.getElementById("app-view").classList.add("hidden");
  document.getElementById("auth-view").classList.remove("hidden");
}

function activatePanel(panelId) {
  document.querySelectorAll(".nav-btn").forEach((b) => {
    b.classList.toggle("active", b.dataset.panel === panelId);
  });
  document.querySelectorAll(".panel").forEach((p) => {
    p.classList.toggle("active", p.id === panelId);
  });

  if (panelId === "panel-overview") loadOverview();
  if (panelId === "panel-courses") loadCoursesAndEnrolments();
  if (panelId === "panel-manager") loadManagerView();
  if (panelId === "panel-admin") loadAdminConsole();
  if (panelId === "panel-reports") loadReports();
  if (panelId === "panel-audit") loadAuditLogs();
}

/* ---------------- PANEL 1: OVERVIEW & SKILL GAP ---------------- */

async function loadOverview() {
  try {
    const targetRoleId = document.getElementById("gap-target-role").value;
    const [gapData, skillsData] = await Promise.all([
      api(`/api/skill-gap?target_role_id=${encodeURIComponent(targetRoleId || "")}`),
      api("/api/employees/skills"),
    ]);

    const rep = gapData.report;
    const kpiBox = document.getElementById("overview-kpis");
    kpiBox.replaceChildren();
    [
      ["Current Role", rep.current_role],
      ["Target Role", rep.target_role],
      ["Total Gap Score", rep.total_gap_score],
      ["Missing Skills", rep.missing_skills.length],
    ].forEach(([label, val]) => {
      const card = el("div", "kpi-card");
      card.appendChild(el("div", "kpi-label", label));
      card.appendChild(el("div", "kpi-value", val));
      kpiBox.appendChild(card);
    });

    const barsBox = document.getElementById("skill-gap-bars");
    barsBox.replaceChildren();
    if (!rep.skills.length) {
      barsBox.appendChild(el("p", "muted", "No skill requirements mapped to this role."));
    } else {
      rep.skills.forEach((s) => {
        const item = el("div", "bar-item");
        const head = el("div", "bar-row-head");
        head.appendChild(el("span", "", s.skill_name));
        head.appendChild(
          el("span", "", `Current ${s.current_level}/5 vs Req ${s.required_level}/5 (Gap: ${s.gap})`)
        );
        const track = el("div", "bar-track");
        const fillClass = s.gap === 0 ? "success" : s.is_missing ? "danger" : "warn";
        const fill = el("div", `bar-fill ${fillClass}`);
        fill.style.width = `${Math.min(100, (s.current_level / 5) * 100)}%`;
        track.appendChild(fill);
        item.appendChild(head);
        item.appendChild(track);
        barsBox.appendChild(item);
      });
    }

    clearAndAppend(
      "my-skills-table",
      buildTable(
        ["Skill", "Category", "Level"],
        skillsData.skills.map((s) => [s.skill_name, s.category, `${s.current_level} / 5`])
      )
    );

    clearAndAppend(
      "recommended-courses-table",
      buildTable(
        ["Code", "Course Title", "Skill Covered", "Seats Left", "Action"],
        rep.recommended_courses.map((c) => {
          const btn = el("button", "btn btn-primary btn-sm", "Enrol");
          btn.onclick = () => enrolInCourse(c.course_id);
          return [c.course_code, c.title, c.skill_name, c.available_seats, btn];
        })
      )
    );
  } catch (err) {
    showToast(err.message, "error");
  }
}

/* ---------------- PANEL 2: COURSES & ENROLMENTS ---------------- */

async function enrolInCourse(courseId) {
  try {
    const res = await api("/api/enrolments/enrol", {
      method: "POST",
      body: JSON.stringify({ course_id: courseId }),
    });
    showToast(`Enrolment #${res.enrolment.enrolment_id}: ${res.enrolment.status}`, "success");
    loadCoursesAndEnrolments();
  } catch (err) {
    showToast(err.message, "error");
  }
}

async function dropEnrolment(enrolmentId) {
  try {
    const res = await api("/api/enrolments/drop", {
      method: "POST",
      body: JSON.stringify({ enrolment_id: enrolmentId }),
    });
    let msg = `Enrolment #${res.dropped.enrolment_id} dropped.`;
    if (res.promoted) {
      msg += ` FIFO promoted #${res.promoted.enrolment_id}!`;
    }
    showToast(msg, "success");
    loadCoursesAndEnrolments();
  } catch (err) {
    showToast(err.message, "error");
  }
}

async function loadCoursesAndEnrolments() {
  try {
    const [coursesData, enrData] = await Promise.all([
      api("/api/courses"),
      api("/api/enrolments/my"),
    ]);

    const grid = document.getElementById("course-cards");
    grid.replaceChildren();
    coursesData.courses.forEach((item) => {
      const c = item.course;
      const av = item.availability || { active_enrolments: 0, waitlisted_enrolments: 0, available_seats: c.capacity };
      const card = el("div", "course-card");
      card.appendChild(el("div", "course-code", c.course_code));
      card.appendChild(el("div", "course-title", c.title));
      const skillsText = item.skills.map((s) => s.skill_name).join(", ") || "No skills mapped";
      card.appendChild(el("div", "muted small", `Teaches: ${skillsText}`));

      const track = el("div", "bar-track");
      const pct = Math.min(100, (av.active_enrolments / c.capacity) * 100);
      const fill = el("div", `bar-fill ${av.available_seats <= 0 ? "danger" : "success"}`);
      fill.style.width = `${pct}%`;
      track.appendChild(fill);
      card.appendChild(track);

      card.appendChild(
        el(
          "div",
          "small muted",
          `Seats: ${av.active_enrolments}/${c.capacity} used | ${av.available_seats} left | Waitlisted: ${av.waitlisted_enrolments}`
        )
      );

      const btn = el(
        "button",
        `btn ${av.available_seats > 0 ? "btn-primary" : "btn-outline"}`,
        av.available_seats > 0 ? "Enrol Now" : "Join Waitlist (Course Full)"
      );
      btn.onclick = () => enrolInCourse(c.course_id);
      card.appendChild(btn);
      grid.appendChild(card);
    });

    clearAndAppend(
      "my-enrolments-table",
      buildTable(
        ["ID", "Course", "Title", "Status", "Enrolled At", "Action"],
        enrData.enrolments.map((e) => {
          let action = el("span", "muted", "-");
          if (e.status === "ENROLLED" || e.status === "WAITLISTED") {
            action = el("button", "btn btn-danger btn-sm", "Drop");
            action.onclick = () => dropEnrolment(e.enrolment_id);
          }
          return [
            e.enrolment_id,
            e.course_code,
            e.course_title,
            statusBadge(e.status),
            (e.enrolled_at || "").slice(0, 19).replace("T", " "),
            action,
          ];
        })
      )
    );
  } catch (err) {
    showToast(err.message, "error");
  }
}

/* ---------------- PANEL 3: MANAGER VIEW ---------------- */

async function loadManagerView() {
  try {
    const [empData, progData] = await Promise.all([
      api("/api/employees"),
      api("/api/team/progress"),
    ]);

    clearAndAppend(
      "team-employees-table",
      buildTable(
        ["ID", "Code", "Full Name", "Email", "Access Role"],
        empData.employees.map((e) => [e.employee_id, e.employee_code, e.full_name, e.email, e.user_role])
      )
    );

    clearAndAppend(
      "team-progress-table",
      buildTable(
        ["Code", "Employee", "Course", "Title", "Status"],
        progData.progress.map((p) => [
          p.employee_code,
          p.employee_name,
          p.course_code || "-",
          p.course_title || "-",
          statusBadge(p.status),
        ])
      )
    );
  } catch (err) {
    showToast(err.message, "error");
  }
}

/* ---------------- PANEL 4: L&D ADMIN CONSOLE ---------------- */

async function loadAdminConsole() {
  try {
    const [pendingData, enrData, waitData, empData, skillData] = await Promise.all([
      api("/api/employees/pending"),
      api("/api/enrolments/active"),
      api("/api/enrolments/waitlists"),
      api("/api/employees"),
      api("/api/skills"),
    ]);

    clearAndAppend(
      "pending-approvals-table",
      buildTable(
        ["Req ID", "Code", "Full Name", "Email", "Role", "Requested By", "Actions"],
        pendingData.pending.map((p) => {
          const wrap = el("div", "toolbar");
          const approveBtn = el("button", "btn btn-success btn-sm", "Approve");
          approveBtn.onclick = async () => {
            try {
              const res = await api("/api/employees/approve", {
                method: "POST",
                body: JSON.stringify({ request_id: p.request_id }),
              });
              showToast(`Approved ${res.employee.employee_code} into Employee DB!`, "success");
              loadAdminConsole();
            } catch (err) {
              showToast(err.message, "error");
            }
          };
          const rejectBtn = el("button", "btn btn-danger btn-sm", "Reject");
          rejectBtn.onclick = async () => {
            try {
              await api("/api/employees/reject", {
                method: "POST",
                body: JSON.stringify({ request_id: p.request_id }),
              });
              showToast(`Rejected request #${p.request_id}`, "info");
              loadAdminConsole();
            } catch (err) {
              showToast(err.message, "error");
            }
          };
          wrap.appendChild(approveBtn);
          wrap.appendChild(rejectBtn);
          return [p.request_id, p.employee_code, p.full_name, p.email, p.role_name, p.requested_by, wrap];
        })
      )
    );

    const activeEnrolments = enrData.enrolments.filter((e) => e.status === "ENROLLED");
    clearAndAppend(
      "admin-enrolments-table",
      buildTable(
        ["Enr ID", "Employee", "Course", "Action"],
        activeEnrolments.map((e) => {
          const btn = el("button", "btn btn-primary btn-sm", "Complete & Boost Skills");
          btn.onclick = async () => {
            try {
              const res = await api("/api/enrolments/complete", {
                method: "POST",
                body: JSON.stringify({ enrolment_id: e.enrolment_id }),
              });
              const bumped = res.skill_updates.filter((u) => u.increased).length;
              showToast(`Completed #${e.enrolment_id}; upgraded ${bumped} skill(s).`, "success");
              loadAdminConsole();
            } catch (err) {
              showToast(err.message, "error");
            }
          };
          return [e.enrolment_id, `${e.employee_code} - ${e.employee_name}`, e.course_code, btn];
        })
      )
    );

    clearAndAppend(
      "admin-waitlists-table",
      buildTable(
        ["Pos", "Course", "Employee", "Action"],
        waitData.waitlists.map((w) => {
          const btn = el("button", "btn btn-outline btn-sm", "Promote");
          btn.onclick = async () => {
            try {
              const res = await api("/api/enrolments/promote", {
                method: "POST",
                body: JSON.stringify({ course_id: w.course_id }),
              });
              showToast(`Promoted enrolment #${res.promoted.enrolment_id}!`, "success");
              loadAdminConsole();
            } catch (err) {
              showToast(err.message, "error");
            }
          };
          return [`#${w.waitlist_position}`, w.course_code, `${w.employee_code} - ${w.employee_name}`, btn];
        })
      )
    );

    const empSel = document.getElementById("skill-emp-select");
    empSel.replaceChildren();
    empData.employees.forEach((e) => {
      const opt = el("option", "", `${e.employee_code} - ${e.full_name}`);
      opt.value = e.employee_id;
      empSel.appendChild(opt);
    });

    const skillSel = document.getElementById("skill-id-select");
    skillSel.replaceChildren();
    skillData.skills.forEach((s) => {
      const opt = el("option", "", s.skill_name);
      opt.value = s.skill_id;
      skillSel.appendChild(opt);
    });
  } catch (err) {
    showToast(err.message, "error");
  }
}

/* ---------------- PANEL 5: REPORTS R1-R3 ---------------- */

async function loadReports() {
  try {
    const [r1, r2, r3] = await Promise.all([
      api("/api/reports/r1"),
      api("/api/reports/r2"),
      api("/api/reports/r3"),
    ]);

    const r2Chart = document.getElementById("r2-chart");
    r2Chart.replaceChildren();
    r2.rows.forEach((row) => {
      const item = el("div", "bar-item");
      const head = el("div", "bar-row-head");
      head.appendChild(el("span", "", `${row.course_code} - ${row.course_name}`));
      head.appendChild(el("span", "", `${row.completion_percentage}%`));
      const track = el("div", "bar-track");
      const fill = el("div", "bar-fill success");
      fill.style.width = `${Math.min(100, row.completion_percentage)}%`;
      track.appendChild(fill);
      item.appendChild(head);
      item.appendChild(track);
      r2Chart.appendChild(item);
    });

    clearAndAppend(
      "r2-table",
      buildTable(
        ["Code", "Total", "Done", "Active", "Wait", "%"],
        r2.rows.map((r) => [
          r.course_code,
          r.total_enrolments,
          r.completed_enrolments,
          r.active_enrolments,
          r.waitlisted_enrolments,
          `${r.completion_percentage}%`,
        ])
      )
    );

    const r3Chart = document.getElementById("r3-chart");
    r3Chart.replaceChildren();
    const maxRoles = Math.max(1, ...r3.rows.map((r) => r.roles_requiring_skill));
    r3.rows.forEach((row) => {
      const item = el("div", "bar-item");
      const head = el("div", "bar-row-head");
      head.appendChild(el("span", "", `#${row.skill_rank} ${row.skill_name}`));
      head.appendChild(el("span", "", `${row.roles_requiring_skill} roles (avg ${row.avg_required_proficiency})`));
      const track = el("div", "bar-track");
      const fill = el("div", "bar-fill");
      fill.style.width = `${(row.roles_requiring_skill / maxRoles) * 100}%`;
      track.appendChild(fill);
      item.appendChild(head);
      item.appendChild(track);
      r3Chart.appendChild(item);
    });

    clearAndAppend(
      "r3-table",
      buildTable(
        ["Rank", "Skill", "Category", "Roles", "Avg Req"],
        r3.rows.map((r) => [r.skill_rank, r.skill_name, r.category, r.roles_requiring_skill, r.avg_required_proficiency])
      )
    );

    clearAndAppend(
      "r1-table",
      buildTable(
        ["Code", "Employee", "Target Role", "Skill", "Current", "Required", "Gap", "Total Gap"],
        r1.rows.map((r) => [
          r.employee_code,
          r.employee_name,
          r.target_role,
          r.skill_name,
          r.current_level,
          r.required_level,
          r.gap,
          r.total_gap_score,
        ])
      )
    );
  } catch (err) {
    showToast(err.message, "error");
  }
}

/* ---------------- PANEL 6: MONGODB AUDIT LOGS ---------------- */

async function loadAuditLogs() {
  try {
    const rec = document.getElementById("audit-search-record").value.trim();
    const data = await api(`/api/audit/logs?record_id=${encodeURIComponent(rec)}`);

    const countsBox = document.getElementById("audit-counts");
    countsBox.replaceChildren();
    if (!data.counts.length) {
      countsBox.appendChild(el("span", "muted", "No audit events recorded yet."));
    } else {
      data.counts.forEach((c) => {
        const pill = el("div", "count-pill");
        pill.appendChild(el("span", "", c.operation_name));
        pill.appendChild(el("span", "count-num", c.count));
        countsBox.appendChild(pill);
      });
    }

    clearAndAppend(
      "audit-logs-table",
      buildTable(
        ["Timestamp (UTC)", "Operation", "Record ID", "Performed By", "Details"],
        data.logs.map((d) => [
          (d.timestamp || "").slice(0, 19).replace("T", " "),
          d.operation_name,
          d.record_id,
          d.performed_by,
          JSON.stringify(d.details || {}),
        ])
      )
    );
  } catch (err) {
    showToast(err.message, "error");
  }
}

/* ---------------- EVENT LISTENERS ---------------- */

document.getElementById("tab-signin").onclick = () => {
  document.getElementById("tab-signin").classList.add("active");
  document.getElementById("tab-signup").classList.remove("active");
  document.getElementById("login-form").classList.remove("hidden");
  document.getElementById("signup-form").classList.add("hidden");
};

document.getElementById("tab-signup").onclick = () => {
  document.getElementById("tab-signup").classList.add("active");
  document.getElementById("tab-signin").classList.remove("active");
  document.getElementById("signup-form").classList.remove("hidden");
  document.getElementById("login-form").classList.add("hidden");
};

document.querySelectorAll(".chip").forEach((chip) => {
  chip.onclick = () => {
    document.getElementById("login-identifier").value = chip.dataset.fill;
    document.getElementById("login-password").focus();
  };
});

document.getElementById("login-form").onsubmit = async (e) => {
  e.preventDefault();
  try {
    const identifier = document.getElementById("login-identifier").value.trim();
    const password = document.getElementById("login-password").value;
    const res = await api("/api/auth/login", {
      method: "POST",
      body: JSON.stringify({ identifier, password }),
    });
    state.token = res.token;
    localStorage.setItem("sg_token", res.token);
    document.getElementById("login-password").value = "";
    enterDashboard(res.user);
  } catch (err) {
    showToast(err.message, "error");
  }
};

document.getElementById("signup-form").onsubmit = async (e) => {
  e.preventDefault();
  try {
    const payload = {
      employee_code: document.getElementById("req-code").value.trim(),
      full_name: document.getElementById("req-name").value.trim(),
      email: document.getElementById("req-email").value.trim(),
      password: document.getElementById("req-password").value,
      role_id: Number(document.getElementById("req-role").value),
    };
    const res = await api("/api/employees/request", {
      method: "POST",
      body: JSON.stringify(payload),
    });
    showToast(
      `Request #${res.request.request_id} submitted! Pending L&D Admin approval.`,
      "success"
    );
    document.getElementById("signup-form").reset();
    document.getElementById("tab-signin").click();
  } catch (err) {
    showToast(err.message, "error");
  }
};

document.getElementById("logout-btn").onclick = async () => {
  try {
    await api("/api/auth/logout", { method: "POST" });
  } catch (_) {}
  exitDashboard();
};

document.querySelectorAll(".nav-btn").forEach((btn) => {
  btn.onclick = () => activatePanel(btn.dataset.panel);
});

document.getElementById("btn-calc-gap").onclick = loadOverview;
document.getElementById("gap-target-role").onchange = loadOverview;
document.getElementById("btn-refresh-courses").onclick = loadCoursesAndEnrolments;
document.getElementById("btn-refresh-manager").onclick = loadManagerView;
document.getElementById("btn-refresh-admin").onclick = loadAdminConsole;
document.getElementById("btn-refresh-reports").onclick = loadReports;
document.getElementById("btn-refresh-audit").onclick = loadAuditLogs;

document.getElementById("admin-create-course").onsubmit = async (e) => {
  e.preventDefault();
  try {
    const res = await api("/api/courses", {
      method: "POST",
      body: JSON.stringify({
        course_code: document.getElementById("new-crs-code").value.trim(),
        title: document.getElementById("new-crs-title").value.trim(),
        capacity: Number(document.getElementById("new-crs-cap").value),
      }),
    });
    showToast(`Created course ${res.course.course_code}`, "success");
    document.getElementById("admin-create-course").reset();
    loadAdminConsole();
  } catch (err) {
    showToast(err.message, "error");
  }
};

document.getElementById("admin-add-emp-skill").onsubmit = async (e) => {
  e.preventDefault();
  try {
    await api("/api/employees/skills", {
      method: "POST",
      body: JSON.stringify({
        employee_id: Number(document.getElementById("skill-emp-select").value),
        skill_id: Number(document.getElementById("skill-id-select").value),
        level: Number(document.getElementById("skill-level-input").value),
      }),
    });
    showToast("Baseline skill added!", "success");
    document.getElementById("skill-level-input").value = "";
  } catch (err) {
    showToast(err.message, "error");
  }
};

(async function init() {
  await loadPublicRoles();
  if (state.token) {
    try {
      const me = await api("/api/auth/me");
      enterDashboard(me.user);
    } catch (_) {
      exitDashboard();
    }
  }
})();
