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

// Hover-scroll: musen nära menyns över- eller nederkant rullar listan.
// Gäller även vid reducerad rörelse, eftersom användaren själv styr den med musen.
const hoverScrollMenus = '.main-nav .dropdown-content, #mobileMenuOverlay, .reading-room #toc';
let hoverScroll = null;

function stopHoverScroll() {
    if (hoverScroll) cancelAnimationFrame(hoverScroll.frame);
    hoverScroll = null;
}

function hoverScrollStep(time) {
    const { menu, speed, last } = hoverScroll;
    // Hela pixlar, med resten sparad, så att inget försvinner i avrundning på snabba skärmar.
    const distance = hoverScroll.rest + speed * Math.min(Math.max(time - last, 0), 50) * 60 / 1000;
    const pixels = Math.trunc(distance);
    hoverScroll.rest = distance - pixels;
    hoverScroll.last = time;
    if (pixels) menu.scrollBy({ top: pixels, behavior: 'instant' });

    const atEnd = speed > 0
        ? menu.scrollTop >= menu.scrollHeight - menu.clientHeight - 1
        : menu.scrollTop <= 0;
    if (atEnd) return stopHoverScroll();
    hoverScroll.frame = requestAnimationFrame(hoverScrollStep);
}

function updateHoverScroll(event) {
    // Touch och penna ska scrolla som vanligt.
    if (event.pointerType !== 'mouse') return;
    const menu = event.target.closest?.(hoverScrollMenus);
    if (!menu || menu.scrollHeight <= menu.clientHeight) return stopHoverScroll();

    const rect = menu.getBoundingClientRect();
    const header = menu.matches('#toc') ? document.querySelector('.main-nav')?.getBoundingClientRect().bottom || 0 : 0;
    const top = Math.max(rect.top, header);
    const at = (event.clientY - top) / (Math.min(rect.bottom, window.innerHeight) - top);
    // Djup in i zonen: 0 vid zonens gräns, 1 vid kanten.
    const depth = at > 0.7 ? (at - 0.7) / 0.3 : at < 0.25 ? (0.25 - at) / 0.25 : -1;
    if (depth < 0) return stopHoverScroll();
    const speed = (at > 0.5 ? 1 : -1) * (3 + 3 * Math.min(depth, 1)); // px per bildruta vid 60 Hz

    if (hoverScroll?.menu === menu) {
        hoverScroll.speed = speed;
        return;
    }
    stopHoverScroll();
    hoverScroll = { menu, speed, rest: 0, last: performance.now() };
    hoverScroll.frame = requestAnimationFrame(hoverScrollStep);
}

const mobileCategorySelector = '#mobileMenuOverlay .mobile-tile:not([href="index.html"]):not([href="arkiv.html"]):not([href="the_vault.html"])';
let mobileTouchPreview = null;
let mobileTouchCleanup = null;

function setMobileTouchPreview(category) {
    document.querySelectorAll(mobileCategorySelector).forEach(item => {
        if (item === category) {
            item.classList.add('is-touch-active');
            return;
        }
        item.classList.remove('is-touch-active');
        item.blur?.();
    });
}

function mobileCategoryAtTouch(event) {
    const touch = event.touches[0];
    return touch && document.elementFromPoint(touch.clientX, touch.clientY)?.closest?.(mobileCategorySelector) || null;
}

if (document.addEventListener) {
    document.addEventListener('pointermove', updateHoverScroll);
    document.addEventListener('pointerout', event => {
        if (!hoverScroll?.menu.contains(event.relatedTarget)) stopHoverScroll();
    });
    document.addEventListener('pointerdown', event => {
        stopHoverScroll();
        if (event.pointerType !== 'touch') mobileTouchPreview = null;
    }); // länken ska ligga stilla under klicket
    document.addEventListener('mouseover', fitDropdown);
    document.addEventListener('focusin', fitDropdown);
    document.addEventListener('click', toggleDetails);
    const mobileGrid = document.querySelector?.('#mobileMenuOverlay .mobile-grid');
    mobileGrid?.addEventListener('touchstart', event => {
        clearTimeout(mobileTouchCleanup);
        const category = mobileCategoryAtTouch(event);
        mobileTouchPreview = {
            category,
            wasActive: category?.classList.contains('is-touch-active') || false,
            moved: false,
        };
        setMobileTouchPreview(category);
    }, { passive: true });
    mobileGrid?.addEventListener('touchmove', event => {
        if (!mobileTouchPreview) return;
        const category = mobileCategoryAtTouch(event);
        if (category === mobileTouchPreview.category) return;
        mobileTouchPreview.category = category;
        mobileTouchPreview.wasActive = false;
        mobileTouchPreview.moved = true;
        setMobileTouchPreview(category);
    }, { passive: true });
    mobileGrid?.addEventListener('touchend', () => {
        mobileTouchCleanup = setTimeout(() => { mobileTouchPreview = null; }, 750);
    }, { passive: true });
    mobileGrid?.addEventListener('touchcancel', () => {
        mobileTouchPreview = null;
        setMobileTouchPreview(null);
    }, { passive: true });
    document.addEventListener('click', event => {
        const category = event.target.closest?.(mobileCategorySelector);
        if (category && mobileTouchPreview &&
            (mobileTouchPreview.category !== category || !mobileTouchPreview.wasActive || mobileTouchPreview.moved)) {
            event.preventDefault();
        }
        clearTimeout(mobileTouchCleanup);
        mobileTouchPreview = null;
    });
}
