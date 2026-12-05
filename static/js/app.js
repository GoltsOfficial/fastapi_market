// app.js — Шаг 0: переключение экранов (SPA на чистом JS)
(function () {
    const pages = document.querySelectorAll('.page');

    function show(id) {
        pages.forEach(p => p.classList.remove('active'));
        document.getElementById('page-' + id)?.classList.add('active');
    }

    // Ссылки-переключатели
    document.querySelectorAll('[data-goto]').forEach(a => {
        a.addEventListener('click', e => {
            e.preventDefault();
            show(a.dataset.goto);
        });
    });
})();
