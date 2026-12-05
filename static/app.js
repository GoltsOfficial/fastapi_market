// ═══════════════════════════════════════════════════════════
//  Shop Frontend — app.js
// ═══════════════════════════════════════════════════════════
const API = "http://localhost:8000";

// ── УТИЛИТЫ ────────────────────────────────────────────────
function toast(msg, type = "ok") {
    const el = document.createElement("div");
    el.className = `toast ${type}`;
    el.textContent = msg;
    document.getElementById("toasts").appendChild(el);
    setTimeout(() => el.remove(), 3500);
}

function show(page) {
    document.querySelectorAll(".page").forEach(p => p.classList.remove("active"));
    document.getElementById("page-" + page)?.classList.add("active");
}

function fmtPrice(cop) {
    return (cop / 100).toLocaleString("ru-RU") + " ₽";
}

// ── НАВИГАЦИЯ ──────────────────────────────────────────────
document.querySelectorAll("[data-page]").forEach(a => {
    a.addEventListener("click", e => {
        e.preventDefault();
        nav(a.dataset.page);
    });
});

function nav(page) {
    if (page === "admin" && !isAuth()) {
        show("login");
        toast("Войдите как админ", "err");
        return;
    }
    if (page === "home") loadHome();
    if (page === "admin") loadAdmin();
    if (page === "cart") renderCart();
    show(page);
}

// ── СОСТОЯНИЕ (корзина — localStorage) ─────────────────────
function getCart() {
    return JSON.parse(localStorage.getItem("cart") || "[]");
    // → [{ product_id, name, price, qty }]
}

function setCart(items) {
    localStorage.setItem("cart", JSON.stringify(items));
    updateCartBadge();
}

function updateCartBadge() {
    const items = getCart();
    document.getElementById("cart-count").textContent = items.reduce((s, i) => s + i.qty, 0);
}

function addToCart(product) {
    const cart = getCart();
    const existing = cart.find(i => i.product_id === product.id);
    if (existing) existing.qty++;
    else cart.push({product_id: product.id, name: product.name, price: product.price, qty: 1});
    setCart(cart);
    toast(`«${product.name}» в корзине`);
}

document.getElementById("nav-cart").addEventListener("click", e => {
    e.preventDefault();
    nav("cart");
});

// ── ШАГ 1: ГЛАВНАЯ — категории ─────────────────────────────
async function loadHome() {
    const grid = document.getElementById("categories-grid");
    grid.innerHTML = '<p class="loading">Загрузка…</p>';
    try {
        const res = await fetch(`${API}/categories`);
        if (!res.ok) throw new Error();
        const cats = await res.json();
        grid.innerHTML = cats.map(c =>
            `<div class="grid-card" data-slug="${c.slug}">
         <h4>${c.name}</h4>
       </div>`
        ).join("");
        grid.querySelectorAll("[data-slug]").forEach(card => {
            card.addEventListener("click", () => loadCategory(card.dataset.slug));
        });
    } catch {
        grid.innerHTML = '<p class="loading">Ошибка загрузки</p>';
    }
}

// ── ШАГ 2: КОРЗИНА (в категории) — товары ──────────────────
async function loadCategory(slug) {
    const grid = document.getElementById("categories-grid");
    grid.innerHTML = '<p class="loading">Загрузка товаров…</p>';
    try {
        const res = await fetch(`${API}/categories/${slug}/products`);
        if (!res.ok) throw new Error("Не найдено");
        const products = await res.json();
        if (!products.length) {
            grid.innerHTML = '<p class="loading">Товаров пока нет</p>';
            return;
        }
        grid.innerHTML = products.map(p =>
            `<div class="product-card">
         <span class="name">${p.name}</span>
         <span class="desc">${p.description || ""}</span>
         <span class="price">${fmtPrice(p.price)}</span>
         <span class="qty">Остаток: ${p.quantity}</span>
         <button data-add="${p.id}" data-name="${p.name}" data-price="${p.price}">В корзину</button>
       </div>`
        ).join("");
        grid.querySelectorAll("[data-add]").forEach(btn => {
            btn.addEventListener("click", () => {
                const p = {id: +btn.dataset.add, name: btn.dataset.name, price: +btn.dataset.price};
                addToCart(p);
            });
        });
    } catch (err) {
        grid.innerHTML = `<p class="loading">${err.message}</p>`;
    }
}

// ── ШАГ 3: РЕНДЕР КОРЗИНЫ ──────────────────────────────────
function renderCart() {
    const items = getCart();
    const box = document.getElementById("cart-items");
    if (!items.length) {
        box.innerHTML = '<p class="loading">Корзина пуста</p>';
        document.getElementById("cart-total").textContent = "0";
        return;
    }
    box.innerHTML = items.map((i, idx) =>
        `<div class="cart-item">
       <div class="info">
         <strong>${i.name}</strong>
         <div>${fmtPrice(i.price)} × ${i.qty} = ${fmtPrice(i.price * i.qty)}</div>
       </div>
       <div class="qty-ctrl">
         <button data-act="dec" data-idx="${idx}">−</button>
         <span>${i.qty}</span>
         <button data-act="inc" data-idx="${idx}">+</button>
         <button data-act="del" data-idx="${idx}" class="danger sm">✕</button>
       </div>
     </div>`
    ).join("");

    const total = items.reduce((s, i) => s + i.price * i.qty, 0);
    document.getElementById("cart-total").textContent = fmtPrice(total);

    box.querySelectorAll("[data-act]").forEach(btn => {
        btn.addEventListener("click", () => {
            const idx = +btn.dataset.idx;
            const act = btn.dataset.act;
            const cart = getCart();
            if (act === "inc") cart[idx].qty++;
            if (act === "dec" && cart[idx].qty > 1) cart[idx].qty--;
            if (act === "del") cart.splice(idx, 1);
            setCart(cart);
            renderCart();
        });
    });
}

// ── ШАГ 4: ОПЛАТА ──────────────────────────────────────────
document.getElementById("btn-pay").addEventListener("click", async () => {
    const cart = getCart();
    if (!cart.length) {
        toast("Корзина пуста", "err");
        return;
    }

    // Гость? → переадресация на регистрацию
    if (!isAuth()) {
        toast("Войдите, чтобы оплатить", "err");
        show("register");
        return;
    }

    const btn = document.getElementById("btn-pay");
    btn.disabled = true;
    btn.innerHTML = '<span class="spinner"></span>Оплата…';

    const body = {items: cart.map(i => ({product_id: i.product_id, qty: i.qty}))};

    try {
        const res = await fetch(`${API}/cart/pay`, {
            method: "POST",
            headers: {
                "Content-Type": "application/json",
                Authorization: `Bearer ${localStorage.getItem("token")}`,
            },
            body: JSON.stringify(body),
        });
        if (!res.ok) {
            const d = await res.json().catch(() => ({}));
            throw new Error(d.detail || "Ошибка оплаты");
        }
        const data = await res.json();
        toast(data.message, "ok");
        setCart([]);          // корзина очищена
        renderCart();
        nav("home");          // возвращаемся на главную
    } catch (err) {
        toast(err.message, "err");
    } finally {
        btn.disabled = false;
        btn.textContent = "Оплатить";
    }
});

// ── ШАГ 5: АВТОРИЗАЦИЯ ─────────────────────────────────────
function isAuth() {
    return !!localStorage.getItem("token");
}

function updateNavUser() {
    const el = document.getElementById("nav-user");
    el.textContent = isAuth() ? "Кабинет" : "Войти";
}

document.getElementById("nav-user").addEventListener("click", e => {
    e.preventDefault();
    if (isAuth()) toast("Вы уже авторизованы", "ok");
    else show("login");
});

// Регистрация
document.getElementById("form-register").addEventListener("submit", async e => {
    e.preventDefault();
    const body = Object.fromEntries(new FormData(e.target));
    try {
        const res = await fetch(`${API}/auth/register`, {
            method: "POST", headers: {"Content-Type": "application/json"},
            body: JSON.stringify(body),
        });
        if (!res.ok) {
            const d = await res.json();
            throw new Error(d.detail);
        }
        toast("Аккаунт создан!", "ok");
        // Сразу логиним
        const lres = await fetch(`${API}/auth/login`, {
            method: "POST", headers: {"Content-Type": "application/json"},
            body: JSON.stringify({username: body.username, password: body.password}),
        });
        const ldata = await lres.json();
        localStorage.setItem("token", ldata.access_token);
        updateNavUser();
        toast("Вы вошли. Можно оплатить!", "ok");
        nav("cart");
    } catch (err) {
        toast(err.message, "err");
    }
});

// Логин
document.getElementById("form-login").addEventListener("submit", async e => {
    e.preventDefault();
    const body = Object.fromEntries(new FormData(e.target));
    try {
        const res = await fetch(`${API}/auth/login`, {
            method: "POST", headers: {"Content-Type": "application/json"},
            body: JSON.stringify(body),
        });
        if (!res.ok) {
            const d = await res.json();
            throw new Error(d.detail);
        }
        const {access_token} = await res.json();
        localStorage.setItem("token", access_token);
        updateNavUser();
        toast("Вы вошли", "ok");
        nav("cart");
    } catch (err) {
        toast(err.message, "err");
    }
});

// Logout
document.getElementById("btn-logout").addEventListener("click", () => {
    localStorage.removeItem("token");
    updateNavUser();
    toast("Вы вышли", "ok");
    nav("home");
});

// ── ШАГ 6: АДМИН-ПАНЕЛЬ ────────────────────────────────────
async function loadAdmin() {
    await loadAdminCats();
    await loadAdminProducts();
    await fillAdminCatSelect();
}

async function loadAdminCats() {
    const res = await fetch(`${API}/admin/categories`, {
        headers: {Authorization: `Bearer ${localStorage.getItem("token")}`},
    });
    const cats = await res.json();
    const tbody = document.querySelector("#tbl-cats tbody");
    tbody.innerHTML = cats.map(c =>
        `<tr><td>${c.name}</td><td>${c.slug}</td>
      <td><button class="sm danger" data-del-cat="${c.id}">Удалить</button></td></tr>`
    ).join("");
    tbody.querySelectorAll("[data-del-cat]").forEach(b =>
        b.addEventListener("click", async () => {
            await fetch(`${API}/admin/categories/${b.dataset.delCat}`, {
                method: "DELETE",
                headers: {Authorization: `Bearer ${localStorage.getItem("token")}`},
            });
            toast("Категория удалена");
            loadAdminCats();
        })
    );
}

async function loadAdminProducts() {
    const res = await fetch(`${API}/admin/products`, {
        headers: {Authorization: `Bearer ${localStorage.getItem("token")}`},
    });
    const products = await res.json();
    const tbody = document.querySelector("#tbl-products tbody");
    tbody.innerHTML = products.map(p =>
        `<tr><td>${p.id}</td><td>${p.name}</td><td>${fmtPrice(p.price)}</td><td>${p.quantity}</td>
      <td><button class="sm danger" data-del-prod="${p.id}">Удалить</button></td></tr>`
    ).join("");
    tbody.querySelectorAll("[data-del-prod]").forEach(b =>
        b.addEventListener("click", async () => {
            await fetch(`${API}/admin/products/${b.dataset.delProd}`, {
                method: "DELETE",
                headers: {Authorization: `Bearer ${localStorage.getItem("token")}`},
            });
            toast("Товар удалён");
            loadAdminProducts();
        })
    );
}

async function fillAdminCatSelect() {
    const res = await fetch(`${API}/categories`);
    const cats = await res.json();
    const sel = document.getElementById("admin-cat-select");
    sel.innerHTML = cats.map(c => `<option value="${c.id}">${c.name}</option>`).join("");
}

// Добавление категории
document.getElementById("form-add-cat").addEventListener("submit", async e => {
    e.preventDefault();
    const name = e.target.name.value;
    try {
        const res = await fetch(`${API}/admin/categories`, {
            method: "POST",
            headers: {"Content-Type": "application/json", Authorization: `Bearer ${localStorage.getItem("token")}`},
            body: JSON.stringify({name}),
        });
        if (!res.ok) {
            const d = await res.json();
            throw new Error(d.detail);
        }
        toast("Категория создана");
        e.target.reset();
        loadAdminCats();
        fillAdminCatSelect();
    } catch (err) {
        toast(err.message, "err");
    }
});

// Добавление товара
document.getElementById("form-add-product").addEventListener("submit", async e => {
    e.preventDefault();
    const catId = +e.target.category_id.value;
    const body = {
        name: e.target.name.value,
        price: Math.round(+e.target.price.value * 100),  // рубли → копейки
        quantity: +e.target.quantity.value,
        description: "",
        image_url: "",
    };
    try {
        const res = await fetch(`${API}/admin/products?category_id=${catId}`, {
            method: "POST",
            headers: {"Content-Type": "application/json", Authorization: `Bearer ${localStorage.getItem("token")}`},
            body: JSON.stringify(body),
        });
        if (!res.ok) {
            const d = await res.json();
            throw new Error(d.detail);
        }
        toast("Товар создан");
        e.target.reset();
        loadAdminProducts();
    } catch (err) {
        toast(err.message, "err");
    }
});

// ── INIT ───────────────────────────────────────────────────
updateCartBadge();
updateNavUser();
loadHome();
