const navToggle = document.querySelector(".nav-toggle");
const primaryNav = document.querySelector("#primary-nav");

if (navToggle && primaryNav) {
    navToggle.addEventListener("click", () => {
        const isOpen = navToggle.getAttribute("aria-expanded") === "true";
        navToggle.setAttribute("aria-expanded", String(!isOpen));
        primaryNav.classList.toggle("is-open", !isOpen);
    });

    document.addEventListener("keydown", (event) => {
        if (event.key === "Escape" && primaryNav.classList.contains("is-open")) {
            navToggle.setAttribute("aria-expanded", "false");
            primaryNav.classList.remove("is-open");
            navToggle.focus();
        }
    });
}

const filterToggle = document.querySelector(".filter-toggle");
const advancedFilters = document.querySelector("#advanced-filters");
const filterBackdrop = document.querySelector(".filter-backdrop");
const filterClose = document.querySelector(".filter-close");

if (filterToggle && advancedFilters && filterBackdrop) {
    const setFiltersOpen = (open) => {
        filterToggle.setAttribute("aria-expanded", String(open));
        advancedFilters.hidden = !open;
        filterBackdrop.hidden = !open;
        document.body.classList.toggle("filters-open", open && window.matchMedia("(max-width: 560px)").matches);

        if (open && window.matchMedia("(max-width: 560px)").matches) {
            filterClose?.focus();
        } else if (!open) {
            filterToggle.focus();
        }
    };

    filterToggle.addEventListener("click", () => {
        setFiltersOpen(filterToggle.getAttribute("aria-expanded") !== "true");
    });
    filterClose?.addEventListener("click", () => setFiltersOpen(false));
    filterBackdrop.addEventListener("click", () => setFiltersOpen(false));
    document.addEventListener("keydown", (event) => {
        if (event.key === "Escape" && filterToggle.getAttribute("aria-expanded") === "true") {
            setFiltersOpen(false);
        }
    });
}
