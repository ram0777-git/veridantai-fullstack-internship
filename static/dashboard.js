"use strict";
const root = document.getElementById("day6");
const authenticated = root.dataset.auth === "true";
const $ = id => document.getElementById(id);
const status = (message, failed = false) => {
    $("dash-status").textContent = message;
    $("dash-status").classList.toggle("error", failed);
};

async function api(path, method = "GET", data) {
    const options = {method};
    if (data !== undefined) {
        options.headers = {"Content-Type": "application/json"};
        options.body = JSON.stringify(data);
    }
    const response = await fetch(path, options);
    const result = response.status === 204 ? null : await response.json().catch(() => null);
    if (!response.ok) throw new Error(result?.error || "Request failed (" + response.status + ").");
    if (response.status !== 204 && result === null) throw new Error("Invalid server response.");
    return result;
}

function button(text, action) {
    const b = document.createElement("button");
    b.type = "button";
    b.className = "btn danger";
    b.textContent = text;
    b.addEventListener("click", () => run(b, action));
    return b;
}

async function run(control, action) {
    if (control.disabled) return;
    control.disabled = true;
    try { await action(); } catch (error) { status(error.message, true); }
    finally { control.disabled = false; }
}

function drawStats(data) {
    $("total-students").textContent = data.total_students;
    $("total-courses").textContent = data.total_courses;
    $("total-enrolments").textContent = data.total_enrolments;
    const chart = $("course-chart");
    chart.replaceChildren();
    if (!data.enrolments_per_course.length) {
        chart.textContent = "No courses yet.";
        return;
    }
    const max = Math.max(1, ...data.enrolments_per_course.map(c => c.count));
    for (const course of data.enrolments_per_course) {
        const row = document.createElement("div");
        row.className = "chart-row";
        const title = document.createElement("span");
        title.textContent = course.title;
        const track = document.createElement("div");
        track.className = "chart-track";
        const bar = document.createElement("div");
        bar.className = "chart-bar";
        bar.style.width = (100 * course.count / max) + "%";
        track.append(bar);
        const count = document.createElement("strong");
        count.textContent = course.count;
        row.append(title, track, count);
        chart.append(row);
    }
}

function drawCourses(courses) {
    const body = $("courses-body");
    body.replaceChildren();
    const select = $("course-select");
    const selected = select?.value;
    if (select) select.replaceChildren(new Option("Choose course", ""));
    if (!courses.length) {
        const cell = body.insertRow().insertCell();
        cell.colSpan = authenticated ? 4 : 3;
        cell.textContent = "No courses found.";
    }
    for (const c of courses) {
        const row = body.insertRow();
        for (const value of [c.id, c.title, c.description || "—"]) {
            row.insertCell().textContent = value;
        }
        if (select) select.add(new Option(c.title, c.id));
        if (authenticated) row.insertCell().append(button("Delete", async () => {
            if (!confirm("Delete this course and all its enrolments?")) return;
            await api("/api/courses/" + c.id, "DELETE");
            await refresh("Course deleted.");
        }));
    }
    if (select && courses.some(c => String(c.id) === selected)) select.value = selected;
}

let lookupId = null;
async function lookup(id) {
    const result = $("lookup-result");
    result.textContent = "Loading…";
    try {
        const courses = await api("/api/students/" + id + "/courses");
        result.replaceChildren();
        if (!courses.length) result.textContent = "No enrolled courses.";
        for (const c of courses) {
            const row = document.createElement("div");
            const title = document.createElement("span");
            title.textContent = c.title + " · Enrolment #" + c.enrolment_id;
            row.append(title);
            if (authenticated) row.append(button("Remove", async () => {
                if (!confirm("Remove this enrolment?")) return;
                await api("/api/enrolments/" + c.enrolment_id, "DELETE");
                await refresh("Enrolment removed.");
            }));
            result.append(row);
        }
    } catch (error) {
        result.textContent = error.message;
    }
}

async function refresh(message = "Dashboard up to date.") {
    status("Loading dashboard…");
    const [stats, courses] = await Promise.all([api("/api/dashboard"), api("/api/courses")]);
    drawStats(stats);
    drawCourses(courses);
    if (lookupId !== null) await lookup(lookupId);
    status(message);
}

function form(id, handler) {
    const element = $(id);
    if (!element) return;
    element.addEventListener("submit", event => {
        event.preventDefault();
        const b = element.querySelector("button");
        run(b, () => handler(new FormData(element), element));
    });
}

form("course-form", async (data, element) => {
    await api("/api/courses", "POST", {title: data.get("title"), description: data.get("description")});
    element.reset();
    await refresh("Course added.");
});
form("enrol-form", async (data, element) => {
    lookupId = Number(data.get("student_id"));
    await api("/api/enrolments", "POST", {student_id: lookupId, course_id: Number(data.get("course_id"))});
    $("lookup-form").elements.student_id.value = lookupId;
    element.reset();
    await refresh("Student enrolled successfully.");
});
form("lookup-form", async data => {
    lookupId = Number(data.get("student_id"));
    await lookup(lookupId);
});
$("refresh").addEventListener("click", () => run($("refresh"), () => refresh()));
refresh().catch(error => status(error.message, true));
