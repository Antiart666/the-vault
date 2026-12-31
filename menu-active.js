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

// Toppmenyn sitter fast, så sidscroll flyttar den inte. Begränsa höjden i stället.
function fitDropdown(event) {
    const item = event.target.closest?.('.main-nav .nav-links > li');
    const dropdown = item?.querySelector('.dropdown-content');
    if (!dropdown) return;
    const room = window.innerHeight - dropdown.getBoundingClientRect().top - 12;
    dropdown.style.setProperty('--dropdown-room', `${Math.max(room, 80)}px`);
}

function reducedMotion() {
    return window.matchMedia('(prefers-reduced-motion: reduce)').matches;
}

// Visa så mycket som möjligt av menyn utan att rubriken hamnar bakom sidhuvudet.
function scrollIntoRoom(element) {
    const rect = element.getBoundingClientRect();
    const header = document.querySelector('.main-nav')?.getBoundingClientRect().bottom || 0;
    const top = Math.min(rect.bottom - window.innerHeight + 12, rect.top - header - 8);
    if (top > 0) window.scrollBy({ top, behavior: reducedMotion() ? 'auto' : 'smooth' });
}

function toggleDetails(event) {
    const summary = event.target.closest?.('details > summary');
    if (!summary) return;
    event.preventDefault();

    const details = summary.parentElement;
    const panel = summary.nextElementSibling;
    const opening = !details.open || details.dataset.closing === 'true';
    const from = details.open ? panel.getBoundingClientRect().height : 0;
    panel.getAnimations?.().forEach(animation => animation.cancel());
    details.dataset.closing = String(!opening);
    details.open = true;

    const finish = () => {
        details.open = opening;
        panel.style.overflow = '';
        delete details.dataset.closing;
        if (opening) scrollIntoRoom(details);
    };
    if (!panel.animate || reducedMotion()) return finish();

    const to = opening ? panel.getBoundingClientRect().height : 0;
    const closed = { height: '0px', opacity: 0, paddingTop: '0px', paddingBottom: '0px' };
    panel.style.overflow = 'hidden';
    panel.animate([
        from ? { height: `${from}px`, opacity: 1 } : closed,
        to ? { height: `${to}px`, opacity: 1 } : closed,
    ], { duration: 300, easing: 'ease' }).onfinish = finish;
}

// Hover-scroll: markören nära menyns över- eller nederkant rullar listan.
function addHoverScroll(menu) {
    const speed = 120; // px per sekund
    let direction = 0;
    let frame = 0;
    let position = 0;
    let last = 0;

    const stop = () => {
        cancelAnimationFrame(frame);
        frame = 0;
        direction = 0;
    };
    const step = time => {
        const max = menu.scrollHeight - menu.clientHeight;
        // Egen position eftersom scrollTop kan avrundas; följ med om användaren rullar själv.
        if (Math.abs(menu.scrollTop - position) > 2) position = menu.scrollTop;
        position += direction * speed * Math.min(time - last, 50) / 1000;
        position = Math.max(0, Math.min(position, max));
        last = time;
        menu.scrollTop = position;
        if (direction < 0 ? position > 0 : position < max) {
            frame = requestAnimationFrame(step);
        } else {
            frame = 0;
        }
    };

    menu.addEventListener('mousemove', event => {
        const rect = menu.getBoundingClientRect();
        const header = menu.matches('#toc') ? document.querySelector('.main-nav')?.getBoundingClientRect().bottom || 0 : 0;
        const top = Math.max(rect.top, header);
        const at = (event.clientY - top) / (Math.min(rect.bottom, window.innerHeight) - top);
        const next = at > 0.72 ? 1 : at < 0.22 ? -1 : 0;
        if (!next || menu.scrollHeight <= menu.clientHeight || reducedMotion()) return stop();
        direction = next;
        if (frame) return;
        position = menu.scrollTop;
        last = performance.now();
        frame = requestAnimationFrame(step);
    });
    menu.addEventListener('mouseleave', stop);
    menu.addEventListener('mousedown', stop); // länken ska ligga stilla under klicket
}

if (window.matchMedia?.('(hover: hover) and (pointer: fine)').matches) {
    document.querySelectorAll('.main-nav .dropdown-content, #mobileMenuOverlay, .reading-room #toc')
        .forEach(addHoverScroll);
}

if (document.addEventListener) {
    document.addEventListener('mouseover', fitDropdown);
    document.addEventListener('focusin', fitDropdown);
    document.addEventListener('click', toggleDetails);
}
