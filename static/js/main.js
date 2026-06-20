function formatDateRange(start, end) {
    if (!start) return "Date not available";

    const startDate = new Date(start);
    const endDate = end ? new Date(end) : null;

    const options = { year: "numeric", month: "short", day: "numeric" };
    const startText = startDate.toLocaleDateString(undefined, options);
    const endText = endDate ? endDate.toLocaleDateString(undefined, options) : "";

    if (!endText || startText === endText) return startText;
    return `${startText} - ${endText}`;
}

function raceCardTemplate(race) {
    const image = race.circuit_image
        ? `<img src="${race.circuit_image}" alt="${race.circuit_short_name || race.meeting_name || "F1 circuit"}">`
        : `<div class="race-placeholder" aria-hidden="true"></div>`;

    const status = race.is_cancelled ? " · Cancelled" : "";

    return `
        <article class="race-card">
            ${image}
            <h3>${race.meeting_name || "Formula 1 Race"}</h3>
            <p class="race-meta">${formatDateRange(race.date_start, race.date_end)}${status}</p>
            <p class="race-meta">${race.country_name || ""}${race.location ? ` · ${race.location}` : ""}</p>
            <p class="race-meta">${race.circuit_short_name || "Circuit TBA"}</p>
        </article>
    `;
}

async function loadF1Races(section, year) {
    const status = section.querySelector("[data-f1-status]");
    const grid = section.querySelector("[data-f1-races]");

    status.textContent = "Loading race data...";
    grid.innerHTML = "";

    try {
        const response = await fetch(`/api/f1-races?year=${encodeURIComponent(year)}`);
        const data = await response.json();

        if (!response.ok) {
            throw new Error(data.error || "Request failed");
        }

        if (!data.races.length) {
            status.textContent = `No races found for ${data.year}.`;
            return;
        }

        status.textContent = `${data.count} race weekends found for ${data.year}.`;
        grid.innerHTML = data.races.map(raceCardTemplate).join("");
    } catch (error) {
        status.textContent = `Could not load F1 data: ${error.message}`;
    }
}

document.addEventListener("DOMContentLoaded", () => {
    document.querySelectorAll("[data-f1-section]").forEach((section) => {
        const form = section.querySelector("[data-year-form]");
        const input = form.querySelector("input[name='year']");

        loadF1Races(section, input.value);

        form.addEventListener("submit", (event) => {
            event.preventDefault();
            loadF1Races(section, input.value);
        });
    });
});
