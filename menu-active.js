function updateCurrentMenuLinks() {
    const current = new URL(window.location.href);
    if (current.pathname.endsWith('/')) current.pathname += 'index.html';

    document.querySelectorAll('.main-nav li.is-current').forEach(item => {
        item.classList.remove('is-current');
    });

    document.querySelectorAll('.main-nav a[href], #mobileMenuOverlay a[href]').forEach(link => {
        const href = link.getAttribute('href');
        if (!href || href.startsWith('#')) return;

        const target = new URL(link.href);
        const isCurrent = target.origin === current.origin &&
            target.pathname === current.pathname &&
            (!target.hash || target.hash === current.hash);

        if (isCurrent) {
            link.setAttribute('aria-current', 'page');
            const item = link.closest('.main-nav li');
            if (item) item.classList.add('is-current');
            if (link.matches('#mobileMenuOverlay .mobile-tile')) {
                const label = link.textContent.trim().toLocaleLowerCase('sv');
                document.querySelectorAll('.main-nav .nav-item > a').forEach(navLink => {
                    const navLabel = navLink.textContent.replace(/[▼▾]/g, '').trim().toLocaleLowerCase('sv');
                    if (navLabel === label) navLink.parentElement.classList.add('is-current');
                });
            }
        } else {
            link.removeAttribute('aria-current');
        }
    });
}

updateCurrentMenuLinks();
window.addEventListener('hashchange', updateCurrentMenuLinks);
