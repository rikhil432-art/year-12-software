

if ("serviceWorker" in navigator) {
    window.addEventListener("load", () => {
        navigator.serviceWorker
            .register("/serviceworker.js")
            .then((reg) => console.log("Service worker registered, scope:", reg.scope))
            .catch((err) => console.error("Service worker failed:", err));
    });
}


const form = document.getElementById("filter-form");

if (form) {
    const searchBox = document.getElementById("search");
  
    const allowed = /^[\w\s'’:!&.,\-]*$/;

    form.querySelectorAll("select, input[type='checkbox']").forEach((control) => {
        control.addEventListener("change", () => form.requestSubmit());
    });

    form.addEventListener("submit", (event) => {
        const value = searchBox.value.trim();
        searchBox.value = value;

        if (!allowed.test(value)) {
            event.preventDefault();
            searchBox.setCustomValidity("Please use only letters, numbers, spaces and basic punctuation.");
            searchBox.reportValidity();
            return;
        }
        searchBox.setCustomValidity("");

    
        form.querySelectorAll("input, select").forEach((el) => {
            if (!el.value || (el.type === "checkbox" && !el.checked)) {
                el.disabled = true;
            }
        });
    });


    window.addEventListener("pageshow", () => {
        form.querySelectorAll("input, select").forEach((el) => (el.disabled = false));
    });

   
    searchBox.addEventListener("input", () => searchBox.setCustomValidity(""));
}


function updateOnlineStatus() {
    let banner = document.getElementById("offline-banner");
    if (!navigator.onLine) {
        if (!banner) {
            banner = document.createElement("div");
            banner.id = "offline-banner";
            banner.setAttribute("role", "status");
            banner.textContent = "You're offline - showing saved pages. Search needs a connection.";
            banner.style.cssText =
                "position:fixed;bottom:1rem;left:50%;transform:translateX(-50%);" +
                "background:#ffd23f;color:#000;padding:.6rem 1rem;border-radius:10px;" +
                "font-weight:700;z-index:50;box-shadow:0 6px 20px rgba(0,0,0,.4);";
            document.body.appendChild(banner);
        }
    } else if (banner) {
        banner.remove();
    }
}
window.addEventListener("online", updateOnlineStatus);
window.addEventListener("offline", updateOnlineStatus);
updateOnlineStatus();

document.addEventListener("keydown", (e) => {
    const typing = e.target.closest("input, select, textarea");
    if (e.key === "Escape") {
        if (typing) { e.target.blur(); return; }
        if (!document.getElementById("carousel")) window.location.href = "/";
    }
    if (e.key === "/" && !typing) {
        e.preventDefault();
        const box = document.getElementById("search");
        if (box) box.focus();
        else window.location.href = "/games#search";
    }
});

if (location.hash === "#search") {
    const box = document.getElementById("search");
    if (box) box.focus();
}
