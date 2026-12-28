(() => {
  const root = document.getElementById("live");
  const isAdmin = root.dataset.isAdmin === "true";
  const $ = (id) => document.getElementById(id);
  const rows = $("rows"), message = $("message"), form = $("student-form");
  const state = { page: 1, search: "", editingId: null };
  const FIELDS = ["name", "email", "college", "branch"];
  const COLUMNS = isAdmin ? 6 : 5;
  let controller = null;
  let timer = null;

  // Everything shown on the page is inserted with textContent (safe text).
  function show(text, kind) {
    message.textContent = text;
    message.className = "flash " + kind;
    message.hidden = !text;
  }

  function messageRow(text) {
    const td = document.createElement("td");
    td.colSpan = COLUMNS;
    td.textContent = text;
    const tr = document.createElement("tr");
    tr.append(td);
    rows.replaceChildren(tr);
  }

  async function api(url, options = {}) {
    if (!["GET", "HEAD"].includes(options.method || "GET")) {
        options.headers = new Headers(options.headers);
        options.headers.set("X-CSRFToken", document.querySelector('meta[name="csrf-token"]').content);
    }
    const res = await fetch(url, { credentials: "same-origin", ...options });
    let data = null;
    if (res.status !== 204) {
      try { data = await res.json(); } catch (e) { data = null; }
    }
    if (!res.ok) throw new Error((data && data.error) || "Request failed (" + res.status + ").");
    return data;
  }

  function button(label, className, onClick) {
    const b = document.createElement("button");
    b.type = "button";
    b.className = className;
    b.textContent = label;
    b.addEventListener("click", onClick);
    return b;
  }

  function render(data) {
    $("count").textContent = data.total + " student(s) found";
    $("page-info").textContent = "Page " + data.page + " of " + (data.pages || 1);
    $("prev").disabled = data.page <= 1;
    $("next").disabled = data.page >= data.pages;
    if (data.items.length === 0) { messageRow("No students found"); return; }
    rows.replaceChildren(...data.items.map((s) => {
      const tr = document.createElement("tr");
      for (const value of [s.id, s.name, s.email, s.college, s.branch]) {
        const td = document.createElement("td");
        td.textContent = value;
        tr.append(td);
      }
      if (isAdmin) {
        const td = document.createElement("td");
        td.append(button("Edit", "btn", () => startEdit(s)),
                  " ",
                  button("Delete", "btn danger", () => remove(s)));
        tr.append(td);
      }
      return tr;
    }));
  }

  async function load() {
    if (controller) controller.abort();      // ignore older, slower responses
    const mine = controller = new AbortController();
    messageRow("Loading...");
    try {
      const params = new URLSearchParams({ page: state.page });
      if (state.search) params.set("search", state.search);
      const data = await api("/api/students?" + params, { signal: mine.signal });
      if (data.items.length === 0 && state.page > 1 && data.pages > 0) {
        state.page = data.pages;             // last row of a page was deleted
        return load();
      }
      state.page = data.page;
      render(data);
    } catch (err) {
      if (err.name === "AbortError") return;
      messageRow("Could not load students.");
      show(err.message, "error");
    }
  }

  function resetForm() {
    form.reset();
    state.editingId = null;
    $("form-title").textContent = "Add student";
    $("save").textContent = "Add student";
    $("cancel").hidden = true;
  }

  function startEdit(student) {
    state.editingId = student.id;
    for (const f of FIELDS) form.elements[f].value = student[f];
    $("form-title").textContent = "Edit student #" + student.id;
    $("save").textContent = "Save changes";
    $("cancel").hidden = false;
    show("", "");
    form.elements.name.focus();
  }

  async function remove(student) {
    if (!confirm("Delete " + student.name + "?")) return;
    try {
      await api("/api/students/" + student.id, { method: "DELETE" });
      if (state.editingId === student.id) resetForm();
      show("Student deleted.", "success");
      await load();
    } catch (err) {
      show(err.message, "error");
    }
  }

  $("search").addEventListener("input", (e) => {
    clearTimeout(timer);
    timer = setTimeout(() => {               // debounce: wait 300 ms after typing
      state.search = e.target.value.trim();
      state.page = 1;
      load();
    }, 300);
  });
  $("prev").addEventListener("click", () => { state.page -= 1; load(); });
  $("next").addEventListener("click", () => { state.page += 1; load(); });

  if (isAdmin) {
    $("cancel").addEventListener("click", () => { resetForm(); show("", ""); });
    form.addEventListener("submit", async (e) => {
      e.preventDefault();
      const body = {};
      for (const f of FIELDS) body[f] = form.elements[f].value;
      const id = state.editingId;
      $("save").disabled = true;
      try {
        await api(id ? "/api/students/" + id : "/api/students", {
          method: id ? "PUT" : "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify(body),
        });
        show(id ? "Student updated." : "Student added.", "success");
        resetForm();
        await load();
      } catch (err) {
        show(err.message, "error");          // e.g. "Please enter a valid email address."
      } finally {
        $("save").disabled = false;
      }
    });
  }

  load();
})();
