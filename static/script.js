fetch("/api/profile")
  .then(res => res.json())
  .then(data => {
    const box = document.getElementById("profile");
    const line = (label, value) => {
      const p = document.createElement("p");
      const b = document.createElement("strong");
      b.textContent = label + ":";
      p.append(b, " ", value);
      return p;
    };
    const skills = document.createElement("p");
    const b = document.createElement("strong");
    b.textContent = "Skills:";
    skills.append(b, document.createElement("br"));
    for (const name of data.skills) {
      const s = document.createElement("span");
      s.className = "skill";
      s.textContent = name;
      skills.append(s);
    }
    box.replaceChildren(line("Name", data.name), line("College", data.college), skills);
  })
  .catch(() => {
    document.getElementById("profile").textContent = "Could not load profile.";
  });
