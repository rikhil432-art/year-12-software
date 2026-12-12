
(function () {
    const carousel = document.getElementById("carousel");
    if (!carousel) return;

    const links = [...carousel.querySelectorAll("a")];
    const nameEl = document.getElementById("sel-name");
    const metaEl = document.getElementById("sel-meta");
    const countEl = document.getElementById("sel-count");

    let current = 0;
    try {
        const saved = Number(sessionStorage.getItem("gv-console"));
        if (saved >= 0 && saved < links.length) current = saved;
    } catch (e) { /* storage blocked - start at 0 */ }

    function spacing() {
        const w = carousel.clientWidth;
        return { gap: Math.max(90, Math.min(130, w / 9)), centreGap: Math.max(140, Math.min(200, w / 6)) };
    }

    function layout(focus) {
        const { gap, centreGap } = spacing();
        const n = links.length;
        links.forEach((link, i) => {
           
            let off = (i - current + n) % n;
            if (off > n / 2) off -= n;
            const item = link.parentElement;
            
            const prev = Number(item.dataset.off);
            if (!Number.isNaN(prev) && Math.abs(off - prev) > 1) {
                item.classList.add("no-anim");
                requestAnimationFrame(() => requestAnimationFrame(() => item.classList.remove("no-anim")));
            }
            item.dataset.off = off;
           
            const x = off === 0 ? 0 : Math.sign(off) * (centreGap + (Math.abs(off) - 1) * gap);
            item.style.setProperty("--x", x + "px");
            item.classList.toggle("is-selected", off === 0);
            item.classList.toggle("is-far", Math.abs(off) > 4);
            link.tabIndex = off === 0 ? 0 : -1;          
            link.setAttribute("aria-current", off === 0 ? "true" : "false");
        });
        const sel = links[current];
        nameEl.textContent = sel.dataset.name;
        metaEl.textContent = sel.dataset.meta;
        countEl.textContent = sel.dataset.count;
        document.querySelector(".launcher").dataset.maker = sel.parentElement.className.match(/maker-(\w+)/)[1];
        try { sessionStorage.setItem("gv-console", current); } catch (e) {}
        if (focus) sel.focus({ preventScroll: true });
    }

    function move(step) {
        current = (current + step + links.length) % links.length;   
        layout(true);
    }


    carousel.addEventListener("keydown", (e) => {
        if (e.key === "ArrowRight" || e.key === "ArrowDown") { e.preventDefault(); move(1); }
        if (e.key === "ArrowLeft" || e.key === "ArrowUp") { e.preventDefault(); move(-1); }
        if (e.key === "Home") { e.preventDefault(); current = 0; layout(true); }
        if (e.key === "End") { e.preventDefault(); current = links.length - 1; layout(true); }

    });
  
    document.addEventListener("keydown", (e) => {
        if (carousel.contains(document.activeElement)) return;
        if (e.target.closest("input, select, textarea")) return;
        if (e.key === "ArrowRight") move(1);
        if (e.key === "ArrowLeft") move(-1);
        if (e.key === "Enter" && e.target === document.body) links[current].click();
    });

    links.forEach((link, i) => link.addEventListener("click", (e) => {
        if (i !== current) { e.preventDefault(); current = i; layout(true); }
    }));

  
    document.querySelectorAll("[data-move]").forEach((btn) =>
        btn.addEventListener("click", () => move(Number(btn.dataset.move))));
    const choose = document.querySelector("[data-choose]");
    if (choose) choose.addEventListener("click", () => links[current].click());


    let startX = null;
    carousel.addEventListener("pointerdown", (e) => { startX = e.clientX; });
    carousel.addEventListener("pointerup", (e) => {
        if (startX === null) return;
        const dx = e.clientX - startX;
        startX = null;
        if (Math.abs(dx) > 40) move(dx < 0 ? 1 : -1);
    });

    window.addEventListener("resize", () => layout(false));
    layout(true);


    const clock = document.getElementById("clock");
    const net = document.getElementById("net-status");
    function tick() {
        const now = new Date();
        clock.textContent = now.toLocaleTimeString("en-AU", { hour: "numeric", minute: "2-digit" });
        clock.dateTime = now.toISOString();
    }
    function netStatus() {
        net.textContent = navigator.onLine ? "Online" : "Offline";
        net.className = "net " + (navigator.onLine ? "online" : "offline");
    }
    tick(); setInterval(tick, 15000);
    netStatus();
    window.addEventListener("online", netStatus);
    window.addEventListener("offline", netStatus);
})();
