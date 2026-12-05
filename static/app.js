// ═══════════════════════════════════════════════════
//  Auth Frontend — index.js
// ═══════════════════════════════════════════════════
const API = "http://localhost:8000";

// ── helpers ────────────────────────────────────────
function toast(text, type = "ok") {
    const el = document.createElement("div");
    el.className = `toast ${type}`;
    el.textContent = text;
    document.body.appendChild(el);
    setTimeout(() => {
        el.style.opacity = "0";
        setTimeout(() => el.remove(), 300);
    }, 3200);
}

function show(id) {
    document.querySelectorAll(".page").forEach(p => p.classList.remove("active"));
    document.getElementById("page-" + id)?.classList.add("active");
}

// ── переключение экранов ───────────────────────────
document.querySelectorAll("[data-goto]").forEach(a =>
    a.addEventListener("click", e => {
        e.preventDefault();
        show(a.dataset.goto);
    })
);

// ── 2: регистрация ─────────────────────────────────
const formRegister = document.getElementById("form-register");
formRegister.addEventListener("submit", async e => {
    e.preventDefault();
    const btn = formRegister.querySelector("button[type=submit]");
    btn.disabled = true;
    btn.innerHTML = '<span class="spinner"></span>Отправка…';
    const body = Object.fromEntries(new FormData(formRegister));
    try {
        const res = await fetch(`${API}/auth/register`, {
            method: "POST",
            headers: {"Content-Type": "application/json"},
            body: JSON.stringify(body),
        });
        if (!res.ok) {
            const d = await res.json().catch(() => ({}));
            throw new Error(d.detail || "Ошибка");
        }
        toast("Аккаунт создан!", "ok");
        show("login");
        formRegister.reset();
    } catch (err) {
        toast(err.message, "err");
    } finally {
        btn.disabled = false;
        btn.textContent = "Создать аккаунт";
    }
});

// ── 3: логин ───────────────────────────────────────
const formLogin = document.getElementById("form-login");
formLogin.addEventListener("submit", async e => {
    e.preventDefault();
    const btn = formLogin.querySelector("button[type=submit]");
    btn.disabled = true;
    btn.innerHTML = '<span class="spinner"></span>Вход…';
    const body = Object.fromEntries(new FormData(formLogin));
    try {
        const res = await fetch(`${API}/auth/login`, {
            method: "POST",
            headers: {"Content-Type": "application/json"},
            body: JSON.stringify(body),
        });
        if (!res.ok) {
            const d = await res.json().catch(() => ({}));
            throw new Error(d.detail || "Неверный логин/пароль");
        }
        const {access_token} = await res.json();
        localStorage.setItem("token", access_token);
        toast("Вы вошли", "ok");
        await loadDashboard();
    } catch (err) {
        toast(err.message, "err");
    } finally {
        btn.disabled = false;
        btn.textContent = "Войти";
    }
});

// ── 4: загрузка профиля ────────────────────────────
async function loadDashboard() {
    const token = localStorage.getItem("token");
    if (!token) {
        show("login");
        return;
    }
    try {
        const res = await fetch(`${API}/auth/me`, {
            headers: {Authorization: `Bearer ${token}`},
        });
        if (!res.ok) throw new Error("Токен недействителен");
        const u = await res.json();
        document.getElementById("pv-id").textContent = u.id;
        document.getElementById("pv-email").textContent = u.email;
        document.getElementById("pv-username").textContent = u.username;
        document.getElementById("pv-created").textContent = u.created_at;
        show("dashboard");
    } catch (err) {
        localStorage.removeItem("token");
        toast(err.message, "err");
        show("login");
    }
}

// ── 5: редактирование ──────────────────────────────
const btnEdit = document.getElementById("btn-edit");
const btnCancelEdit = document.getElementById("btn-cancel-edit");
const formEdit = document.getElementById("form-edit");
const profileView = document.getElementById("profile-view");
const profileEdit = document.getElementById("profile-edit");

btnEdit.addEventListener("click", () => {
    formEdit.username.value = document.getElementById("pv-username").textContent;
    formEdit.email.value = document.getElementById("pv-email").textContent;
    formEdit.new_password.value = "";
    profileView.classList.add("hidden");
    profileEdit.classList.remove("hidden");
});

btnCancelEdit.addEventListener("click", () => {
    profileEdit.classList.add("hidden");
    profileView.classList.remove("hidden");
});

formEdit.addEventListener("submit", async e => {
    e.preventDefault();
    const btn = formEdit.querySelector("button[type=submit]");
    btn.disabled = true;
    btn.innerHTML = '<span class="spinner"></span>…';
    const body = {};
    if (formEdit.username.value.trim()) body.username = formEdit.username.value.trim();
    if (formEdit.email.value.trim()) body.email = formEdit.email.value.trim();
    if (formEdit.new_password.value) body.new_password = formEdit.new_password.value;
    try {
        const res = await fetch(`${API}/auth/me`, {
            method: "PUT",
            headers: {"Content-Type": "application/json", Authorization: `Bearer ${localStorage.getItem("token")}`},
            body: JSON.stringify(body),
        });
        if (!res.ok) {
            const d = await res.json().catch(() => ({}));
            throw new Error(d.detail || "Ошибка");
        }
        const u = await res.json();
        document.getElementById("pv-email").textContent = u.email;
        document.getElementById("pv-username").textContent = u.username;
        toast("Сохранено", "ok");
        profileEdit.classList.add("hidden");
        profileView.classList.remove("hidden");
    } catch (err) {
        toast(err.message, "err");
    } finally {
        btn.disabled = false;
        btn.textContent = "Сохранить";
    }
});

// ── 6: logout + init ───────────────────────────────
document.getElementById("btn-logout").addEventListener("click", () => {
    localStorage.removeItem("token");
    toast("Вы вышли", "ok");
    show("login");
});

(async () => {
    if (localStorage.getItem("token")) await loadDashboard();
})();
