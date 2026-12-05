/* DNS Market frontend */
const API = "";

const state = {
  token: localStorage.getItem("token") || null,
  user: null,
  cart: JSON.parse(localStorage.getItem("cart") || "[]"),
  categories: [],
  currentCategory: null,
  currentProductId: null,
};

const DELIVERY_LABELS = {
  awaiting: "Ожидает",
  packing: "Сборка",
  shipped: "В пути",
  delivered: "Доставлен",
  returned: "Возврат",
  canceled: "Отменён",
};

function toast(msg, type = "") {
  const el = document.createElement("div");
  el.className = `toast ${type}`;
  el.textContent = msg;
  document.getElementById("toasts").appendChild(el);
  setTimeout(() => el.remove(), 3500);
}

function saveCart() {
  localStorage.setItem("cart", JSON.stringify(state.cart));
  updateCartBadge();
}

function updateCartBadge() {
  const count = state.cart.reduce((s, i) => s + i.qty, 0);
  const badge = document.getElementById("cart-count");
  badge.textContent = count;
  badge.dataset.zero = count === 0 ? "1" : "0";
}

function formatPrice(kopecks) {
  return (kopecks / 100).toLocaleString("ru-RU", {
    minimumFractionDigits: 0,
    maximumFractionDigits: 0,
  }) + " ₽";
}

function stars(n) {
  const r = Math.round(n || 0);
  return "★".repeat(r) + "☆".repeat(5 - r);
}

async function api(path, opts = {}) {
  const headers = { "Content-Type": "application/json", ...(opts.headers || {}) };
  if (state.token) headers["Authorization"] = `Bearer ${state.token}`;
  const res = await fetch(API + path, { ...opts, headers });
  if (res.status === 401) {
    state.token = null;
    localStorage.removeItem("token");
    updateUserUI();
  }
  const text = await res.text();
  let data = null;
  try { data = text ? JSON.parse(text) : null; } catch { data = text; }
  if (!res.ok) {
    const detail = data?.detail || data?.message || res.statusText;
    throw new Error(typeof detail === "string" ? detail : JSON.stringify(detail));
  }
  return data;
}

function showPage(name) {
  document.querySelectorAll(".page").forEach((p) => p.classList.remove("active"));
  const page = document.getElementById(`page-${name}`);
  if (page) page.classList.add("active");
  window.scrollTo(0, 0);
  if (name === "cart") renderCart();
  if (name === "orders") renderOrders();
  if (name === "admin") loadAdmin();
  if (name === "home" && !state.currentCategory) loadHome();
}

document.addEventListener("click", (e) => {
  const link = e.target.closest("[data-page]");
  if (!link) return;
  e.preventDefault();
  const page = link.dataset.page;
  if (page === "admin" && (!state.user || state.user.role !== "admin")) {
    toast("Нужны права администратора", "error");
    showPage("login");
    return;
  }
  if (page === "orders" && !state.token) {
    showPage("login");
    return;
  }
  showPage(page);
});

function updateUserUI() {
  const label = document.getElementById("user-label");
  const nav = document.getElementById("nav-user");
  if (state.user) {
    label.textContent = state.user.username;
    nav.dataset.page = state.user.role === "admin" ? "admin" : "orders";
  } else {
    label.textContent = "Войти";
    nav.dataset.page = "login";
  }
}

async function loadMe() {
  if (!state.token) return;
  try {
    state.user = await api("/auth/me");
    updateUserUI();
  } catch {
    state.token = null;
    localStorage.removeItem("token");
    updateUserUI();
  }
}

const CAT_ICONS = ["💻", "📱", "🎧", "📺", "⌨️", "🖱️", "📷", "🎮", "🔌", "📦"];

async function loadCategories() {
  state.categories = await api("/categories");
  const nav = document.getElementById("nav-categories");
  nav.innerHTML =
    `<button class="cat-chip ${!state.currentCategory ? "active" : ""}" data-cat="">Все</button>` +
    state.categories
      .map(
        (c) =>
          `<button class="cat-chip ${state.currentCategory === c.slug ? "active" : ""}" data-cat="${c.slug}">${c.name}</button>`
      )
      .join("");
  nav.querySelectorAll(".cat-chip").forEach((btn) => {
    btn.addEventListener("click", () => {
      const slug = btn.dataset.cat;
      if (slug) openCategory(slug);
      else {
        state.currentCategory = null;
        loadHome();
        showPage("home");
      }
    });
  });
}

async function loadHome() {
  state.currentCategory = null;
  document.getElementById("catalog-title").textContent = "Каталог";
  document.getElementById("catalog-sub").textContent = "Выберите категорию или ищите товар";
  document.getElementById("categories-grid").style.display = "grid";
  document.getElementById("products-grid").style.display = "none";
  const grid = document.getElementById("categories-grid");
  grid.innerHTML = state.categories
    .map(
      (c, i) => `
    <div class="cat-card" data-slug="${c.slug}">
      <div class="cat-card-icon">${CAT_ICONS[i % CAT_ICONS.length]}</div>
      <div class="cat-card-name">${c.name}</div>
    </div>`
    )
    .join("");
  grid.querySelectorAll(".cat-card").forEach((card) => {
    card.addEventListener("click", () => openCategory(card.dataset.slug));
  });
  await loadCategories();
}

async function openCategory(slug) {
  state.currentCategory = slug;
  const cat = state.categories.find((c) => c.slug === slug);
  document.getElementById("catalog-title").textContent = cat ? cat.name : slug;
  document.getElementById("catalog-sub").textContent = "Товары в наличии";
  document.getElementById("categories-grid").style.display = "none";
  const grid = document.getElementById("products-grid");
  grid.style.display = "grid";
  grid.innerHTML = "<p class=\"loading\">Загрузка…</p>";
  showPage("home");
  await loadCategories();
  try {
    const products = await api(`/categories/${slug}/products`);
    renderProducts(products);
  } catch (e) {
    grid.innerHTML = `<p class="empty-state">${e.message}</p>`;
  }
}

function renderProducts(products) {
  const grid = document.getElementById("products-grid");
  if (!products.length) {
    grid.innerHTML = `<div class="empty-state"><div class="empty-icon">📦</div><p>Нет товаров</p></div>`;
    return;
  }
  grid.innerHTML = products
    .map((p) => {
      const hasDiscount = p.discount_percent > 0;
      const img = p.image_url
        ? `<img src="${p.image_url}" alt="${p.name}"/>`
        : `<span class="placeholder">📦</span>`;
      const rating =
        p.reviews_count > 0
          ? `<div class="product-rating"><span class="stars">${stars(p.avg_rating)}</span> <span class="rating-meta">${p.avg_rating} · ${p.reviews_count}</span></div>`
          : `<div class="product-rating muted">Нет отзывов</div>`;
      return `
      <article class="product-card" data-open="${p.id}">
        <div class="product-img">
          ${hasDiscount ? `<span class="discount-badge">−${p.discount_percent}%</span>` : ""}
          ${img}
        </div>
        <div class="product-body">
          <div class="product-name">${p.name}</div>
          ${rating}
          <div class="product-prices">
            <span class="price-final">${formatPrice(p.final_price || p.price)}</span>
            ${hasDiscount ? `<span class="price-old">${formatPrice(p.price)}</span>` : ""}
          </div>
          <div class="product-stock in-stock">В наличии: ${p.quantity} шт.</div>
          <button class="btn btn-primary btn-add" data-id="${p.id}" data-name="${p.name}" data-price="${p.final_price || p.price}" data-qty="${p.quantity}">
            В корзину
          </button>
        </div>
      </article>`;
    })
    .join("");

  grid.querySelectorAll("[data-open]").forEach((card) => {
    card.addEventListener("click", (e) => {
      if (e.target.closest(".btn-add")) return;
      openProduct(+card.dataset.open);
    });
  });
  grid.querySelectorAll(".btn-add").forEach((btn) => {
    btn.addEventListener("click", (e) => {
      e.stopPropagation();
      addToCart({
        product_id: +btn.dataset.id,
        name: btn.dataset.name,
        price: +btn.dataset.price,
        max: +btn.dataset.qty,
      });
    });
  });
}

async function openProduct(id) {
  state.currentProductId = id;
  showPage("product");
  const box = document.getElementById("product-detail");
  box.innerHTML = "<p>Загрузка…</p>";
  try {
    const p = await api(`/products/${id}`);
    const hasDiscount = p.discount_percent > 0;
    box.innerHTML = `
      <div class="product-detail-grid">
        <div class="product-detail-img">
          ${p.image_url ? `<img src="${p.image_url}" alt=""/>` : `<span class="placeholder">📦</span>`}
        </div>
        <div class="product-detail-info">
          <h1>${p.name}</h1>
          <div class="product-rating">
            <span class="stars">${stars(p.avg_rating)}</span>
            <span class="rating-meta">${p.avg_rating || "—"} · ${p.reviews_count || 0} отзывов</span>
          </div>
          <div class="product-prices big">
            <span class="price-final">${formatPrice(p.final_price || p.price)}</span>
            ${hasDiscount ? `<span class="price-old">${formatPrice(p.price)}</span> <span class="discount-badge">−${p.discount_percent}%</span>` : ""}
          </div>
          <p class="product-desc">${p.description || "Описание скоро появится."}</p>
          <p class="product-stock in-stock">В наличии: ${p.quantity} шт.</p>
          <button class="btn btn-primary btn-lg" id="detail-add"
            data-id="${p.id}" data-name="${p.name}" data-price="${p.final_price || p.price}" data-qty="${p.quantity}">
            В корзину
          </button>
        </div>
      </div>`;
    document.getElementById("detail-add").addEventListener("click", () => {
      const b = document.getElementById("detail-add");
      addToCart({
        product_id: +b.dataset.id,
        name: b.dataset.name,
        price: +b.dataset.price,
        max: +b.dataset.qty,
      });
    });
    await loadReviews(id);
  } catch (e) {
    box.innerHTML = `<p>${e.message}</p>`;
  }
}

async function loadReviews(productId) {
  const list = document.getElementById("reviews-list");
  const form = document.getElementById("form-review");
  const hint = document.getElementById("review-hint");
  try {
    const reviews = await api(`/products/${productId}/reviews`);
    if (!reviews.length) {
      list.innerHTML = `<p class="page-sub">Пока нет отзывов</p>`;
    } else {
      list.innerHTML = reviews
        .map(
          (r) => `
        <div class="review-card">
          <div class="review-head">
            <strong>${r.username || "user"}</strong>
            <span class="stars">${stars(r.rating)}</span>
            <span class="rating-meta">${new Date(r.created_at).toLocaleDateString("ru-RU")}</span>
          </div>
          <p>${r.text || ""}</p>
        </div>`
        )
        .join("");
    }
  } catch (e) {
    list.innerHTML = `<p>${e.message}</p>`;
  }

  if (state.token) {
    form.style.display = "block";
    hint.textContent = "Отзыв можно оставить после покупки товара.";
  } else {
    form.style.display = "none";
    hint.textContent = "Войдите, чтобы оставить отзыв.";
  }
}

document.getElementById("form-review").addEventListener("submit", async (e) => {
  e.preventDefault();
  if (!state.currentProductId) return;
  const fd = new FormData(e.target);
  try {
    await api(`/products/${state.currentProductId}/reviews`, {
      method: "POST",
      body: JSON.stringify({
        rating: +fd.get("rating"),
        text: fd.get("text") || "",
      }),
    });
    toast("Отзыв отправлен", "success");
    e.target.reset();
    await loadReviews(state.currentProductId);
    openProduct(state.currentProductId);
  } catch (err) {
    toast(err.message, "error");
  }
});

document.getElementById("btn-search").addEventListener("click", doSearch);
document.getElementById("search-input").addEventListener("keydown", (e) => {
  if (e.key === "Enter") doSearch();
});

async function doSearch() {
  const q = document.getElementById("search-input").value.trim();
  if (!q) return;
  state.currentCategory = null;
  document.getElementById("catalog-title").textContent = `Поиск: «${q}»`;
  document.getElementById("catalog-sub").textContent = "Результаты";
  document.getElementById("categories-grid").style.display = "none";
  const grid = document.getElementById("products-grid");
  grid.style.display = "grid";
  grid.innerHTML = "<p>Ищем…</p>";
  showPage("home");
  try {
    const products = await api(`/products?q=${encodeURIComponent(q)}`);
    renderProducts(products);
  } catch (e) {
    grid.innerHTML = `<p>${e.message}</p>`;
  }
}

function addToCart({ product_id, name, price, max }) {
  const existing = state.cart.find((i) => i.product_id === product_id);
  if (existing) {
    if (existing.qty >= max) {
      toast("Больше нет на складе", "error");
      return;
    }
    existing.qty += 1;
  } else {
    state.cart.push({ product_id, name, price, qty: 1, max });
  }
  saveCart();
  toast(`«${name}» добавлен в корзину`, "success");
}

function renderCart() {
  const list = document.getElementById("cart-items");
  const footer = document.getElementById("cart-footer");
  const empty = document.getElementById("cart-empty");
  if (!state.cart.length) {
    list.innerHTML = "";
    footer.style.display = "none";
    empty.style.display = "block";
    return;
  }
  empty.style.display = "none";
  footer.style.display = "flex";
  let total = 0;
  list.innerHTML = state.cart
    .map((item, idx) => {
      const line = item.price * item.qty;
      total += line;
      return `
      <div class="cart-item">
        <div class="cart-item-info">
          <div class="cart-item-name">${item.name}</div>
          <div class="cart-item-meta">${formatPrice(item.price)} × ${item.qty}</div>
        </div>
        <div class="cart-item-qty">
          <button data-act="dec" data-idx="${idx}">−</button>
          <span>${item.qty}</span>
          <button data-act="inc" data-idx="${idx}">+</button>
        </div>
        <div class="cart-item-price">${formatPrice(line)}</div>
        <button class="btn btn-sm btn-outline" data-act="rm" data-idx="${idx}">✕</button>
      </div>`;
    })
    .join("");
  document.getElementById("cart-total").textContent = formatPrice(total);
  list.querySelectorAll("[data-act]").forEach((btn) => {
    btn.addEventListener("click", () => {
      const idx = +btn.dataset.idx;
      const act = btn.dataset.act;
      if (act === "inc") {
        if (state.cart[idx].qty < state.cart[idx].max) state.cart[idx].qty++;
        else toast("Нет на складе", "error");
      } else if (act === "dec") {
        state.cart[idx].qty--;
        if (state.cart[idx].qty <= 0) state.cart.splice(idx, 1);
      } else if (act === "rm") state.cart.splice(idx, 1);
      saveCart();
      renderCart();
    });
  });
}

document.getElementById("btn-pay").addEventListener("click", async () => {
  if (!state.token) {
    toast("Войдите, чтобы оформить заказ", "error");
    showPage("login");
    return;
  }
  if (!state.cart.length) return;
  try {
    const body = {
      items: state.cart.map((i) => ({ product_id: i.product_id, qty: i.qty })),
      shipping_address: document.getElementById("shipping-address")?.value || "",
    };
    const res = await api("/cart/pay", { method: "POST", body: JSON.stringify(body) });
    if (res.confirmation_url) {
      state.cart = [];
      saveCart();
      toast("Перенаправляем на оплату…", "success");
      window.location.href = res.confirmation_url;
      return;
    }
    state.cart = [];
    saveCart();
    toast(res.message || "Заказ оформлен!", "success");
    showPage("orders");
  } catch (e) {
    toast(e.message, "error");
  }
});

async function renderOrders() {
  const list = document.getElementById("orders-list");
  const empty = document.getElementById("orders-empty");
  if (!state.token) {
    showPage("login");
    return;
  }
  try {
    const orders = await api("/cart/orders");
    if (!orders.length) {
      list.innerHTML = "";
      empty.style.display = "block";
      return;
    }
    empty.style.display = "none";
    list.innerHTML = orders
      .map((o) => {
        const items = (o.items || [])
          .map((i) => `${i.product_name} × ${i.quantity}`)
          .join(", ");
        const pay =
          { succeeded: "Оплачен", pending: "Ожидание оплаты", canceled: "Отменён" }[o.status] ||
          o.status;
        const del = DELIVERY_LABELS[o.delivery_status] || o.delivery_status || "—";
        return `
        <div class="order-card">
          <div class="order-head">
            <span class="order-id">Заказ #${o.id}</span>
            <div class="order-badges">
              <span class="order-status ${o.status}">${pay}</span>
              <span class="order-status delivery ${o.delivery_status || ""}">${del}</span>
            </div>
          </div>
          <div class="order-items">${items || "—"}</div>
          ${o.shipping_address ? `<div class="order-meta">📍 ${o.shipping_address}</div>` : ""}
          ${o.tracking_number ? `<div class="order-meta">🚚 Трек: ${o.tracking_number}</div>` : ""}
          <div class="order-total">${formatPrice(o.total_amount)}</div>
          <div class="order-meta">${new Date(o.created_at).toLocaleString("ru-RU")}</div>
        </div>`;
      })
      .join("");
  } catch (e) {
    list.innerHTML = `<p>${e.message}</p>`;
  }
}

// auth forms
document.getElementById("form-register").addEventListener("submit", async (e) => {
  e.preventDefault();
  const fd = new FormData(e.target);
  try {
    await api("/auth/register", {
      method: "POST",
      body: JSON.stringify({
        email: fd.get("email"),
        username: fd.get("username"),
        password: fd.get("password"),
      }),
    });
    toast("Аккаунт создан, войдите", "success");
    showPage("login");
  } catch (err) {
    toast(err.message, "error");
  }
});

document.getElementById("form-login").addEventListener("submit", async (e) => {
  e.preventDefault();
  const fd = new FormData(e.target);
  try {
    const data = await api("/auth/login", {
      method: "POST",
      body: JSON.stringify({
        username: fd.get("username"),
        password: fd.get("password"),
      }),
    });
    state.token = data.access_token;
    localStorage.setItem("token", state.token);
    await loadMe();
    toast("Добро пожаловать!", "success");
    showPage("home");
  } catch (err) {
    toast(err.message, "error");
  }
});

document.getElementById("form-forgot").addEventListener("submit", async (e) => {
  e.preventDefault();
  const fd = new FormData(e.target);
  try {
    const res = await api("/auth/forgot-password", {
      method: "POST",
      body: JSON.stringify({ email: fd.get("email") }),
    });
    toast(res.message || "Ссылка отправлена", "success");
  } catch (err) {
    toast(err.message, "error");
  }
});

document.getElementById("form-reset").addEventListener("submit", async (e) => {
  e.preventDefault();
  const fd = new FormData(e.target);
  try {
    await api("/auth/reset-password", {
      method: "POST",
      body: JSON.stringify({
        token: fd.get("token") || document.getElementById("reset-token").value,
        new_password: fd.get("new_password"),
        password_confirm: fd.get("password_confirm"),
      }),
    });
    toast("Пароль изменён", "success");
    showPage("login");
  } catch (err) {
    toast(err.message, "error");
  }
});

document.getElementById("btn-logout")?.addEventListener("click", () => {
  state.token = null;
  state.user = null;
  localStorage.removeItem("token");
  updateUserUI();
  toast("Вы вышли");
  showPage("home");
});

async function loadAdmin() {
  try {
    const allCats = await api("/categories");
    const sel = document.getElementById("admin-cat-select");
    sel.innerHTML = allCats.map((c) => `<option value="${c.id}">${c.name}</option>`).join("");
    const tbody = document.querySelector("#tbl-cats tbody");
    tbody.innerHTML = allCats
      .map(
        (c) =>
          `<tr><td>${c.name}</td><td>${c.slug}</td>
           <td><button class="btn btn-sm btn-danger" data-del-cat="${c.id}">Удалить</button></td></tr>`
      )
      .join("");
    tbody.querySelectorAll("[data-del-cat]").forEach((btn) => {
      btn.addEventListener("click", async () => {
        await api(`/admin/categories/${btn.dataset.delCat}`, { method: "DELETE" });
        toast("Удалено", "success");
        loadAdmin();
        loadCategories();
      });
    });
    const products = await api("/admin/products");
    const ptbody = document.querySelector("#tbl-products tbody");
    ptbody.innerHTML = products
      .map(
        (p) =>
          `<tr>
            <td>${p.id}</td><td>${p.name}</td>
            <td>${formatPrice(p.price)}</td>
            <td>${p.discount_percent || 0}%</td>
            <td>${p.quantity}</td>
            <td><button class="btn btn-sm btn-danger" data-del-p="${p.id}">Удалить</button></td>
          </tr>`
      )
      .join("");
    ptbody.querySelectorAll("[data-del-p]").forEach((btn) => {
      btn.addEventListener("click", async () => {
        await api(`/admin/products/${btn.dataset.delP}`, { method: "DELETE" });
        toast("Удалено", "success");
        loadAdmin();
      });
    });
  } catch (e) {
    toast(e.message, "error");
  }
}

document.getElementById("form-add-cat").addEventListener("submit", async (e) => {
  e.preventDefault();
  const fd = new FormData(e.target);
  try {
    await api("/admin/categories", {
      method: "POST",
      body: JSON.stringify({ name: fd.get("name") }),
    });
    e.target.reset();
    toast("Категория добавлена", "success");
    loadAdmin();
    loadCategories();
  } catch (err) {
    toast(err.message, "error");
  }
});

document.getElementById("form-add-product").addEventListener("submit", async (e) => {
  e.preventDefault();
  const fd = new FormData(e.target);
  try {
    await api(`/admin/products?category_id=${fd.get("category_id")}`, {
      method: "POST",
      body: JSON.stringify({
        name: fd.get("name"),
        price: +fd.get("price"),
        quantity: +fd.get("quantity"),
        discount_percent: +(fd.get("discount_percent") || 0),
        description: "",
        image_url: "",
      }),
    });
    e.target.reset();
    toast("Товар добавлен", "success");
    loadAdmin();
  } catch (err) {
    toast(err.message, "error");
  }
});

(async function init() {
  updateCartBadge();
  updateUserUI();
  const hash = location.hash || "";
  if (hash.startsWith("#reset")) {
    const params = new URLSearchParams(hash.split("?")[1] || "");
    const token = params.get("token");
    if (token) {
      document.getElementById("reset-token").value = token;
      showPage("reset");
    }
  }
  await loadMe();
  await loadCategories();
  await loadHome();
})();
