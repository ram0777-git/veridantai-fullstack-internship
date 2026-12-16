fetch("/api/profile")
  .then(res => res.json())
  .then(data => {
    const skills = data.skills.map(s => `<span class="skill">${s}</span>`).join("");
    document.getElementById("profile").innerHTML = `
      <p><strong>Name:</strong> ${data.name}</p>
      <p><strong>College:</strong> ${data.college}</p>
      <p><strong>Skills:</strong><br>${skills}</p>
    `;
  })
  .catch(() => {
    document.getElementById("profile").textContent = "Could not load profile.";
  });
