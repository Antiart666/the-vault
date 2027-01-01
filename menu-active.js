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

const mobileMenu = document.getElementById?.('mobileMenuOverlay');
const mobileButton = document.querySelector?.('.mobile-menu-btn');
const logoLink = document.querySelector?.('.main-nav .logo-link');
const closeButton = mobileMenu?.querySelector?.('.close-menu');
let previousOverflow = '';
let menuTrigger = mobileButton;

function updateLogoAccessibility() {
    if (!logoLink) return;
    if (window.innerWidth <= 1300) {
        logoLink.setAttribute('role', 'button');
        logoLink.setAttribute('aria-controls', 'mobileMenuOverlay');
        logoLink.setAttribute('aria-expanded', String(mobileMenu.classList.contains('is-open')));
        logoLink.setAttribute('aria-label', 'Meny');
    } else {
        logoLink.removeAttribute('role');
        logoLink.removeAttribute('aria-controls');
        logoLink.removeAttribute('aria-expanded');
        logoLink.setAttribute('aria-label', 'Meny och startsida');
    }
}

function closeMobileMenu(restoreFocus = false) {
    if (!mobileMenu?.classList.contains('is-open')) return;
    mobileMenu.classList.remove('is-open');
    mobileButton.setAttribute('aria-expanded', 'false');
    document.body.classList.remove('mobile-menu-open');
    document.body.style.overflow = previousOverflow;
    updateLogoAccessibility();
    if (restoreFocus) menuTrigger.focus();
}

if (mobileButton && closeButton) {
    function openMobileMenu(trigger) {
        menuTrigger = trigger;
        previousOverflow = document.body.style.overflow;
        mobileMenu.classList.add('is-open');
        document.body.classList.add('mobile-menu-open');
        mobileButton.setAttribute('aria-expanded', 'true');
        document.body.style.overflow = 'hidden';
        updateLogoAccessibility();
        closeButton.focus();
    }
    mobileButton.addEventListener('click', () => openMobileMenu(mobileButton));
    logoLink?.addEventListener('click', event => {
        if (window.innerWidth > 1300) {
            if (event.target !== logoLink && event.target.hasAttribute('onclick')) event.preventDefault();
            return;
        }
        if (event.button !== 0 || event.metaKey || event.ctrlKey || event.shiftKey || event.altKey) return;
        event.preventDefault();
        event.stopPropagation();
        if (mobileMenu.classList.contains('is-open')) closeMobileMenu(true);
        else openMobileMenu(logoLink);
    }, true);
    logoLink?.addEventListener('keydown', event => {
        if (window.innerWidth <= 1300 && event.key === ' ') {
            event.preventDefault();
            logoLink.click();
        }
    });
    closeButton.addEventListener('click', () => closeMobileMenu(true));
    document.addEventListener('keydown', event => {
        if (event.key === 'Escape') closeMobileMenu(true);
    });
    window.addEventListener('resize', () => {
        if (window.innerWidth > 1300) closeMobileMenu();
        updateLogoAccessibility();
    });
    updateLogoAccessibility();
}

// Bakåtknappen kan återställa sidan med menyn öppen och scrollen låst (bfcache).
window.addEventListener('pageshow', event => {
    if (event.persisted) closeMobileMenu();
});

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
const hoverScrollMenus = '.main-nav .dropdown-content, .reading-room #toc';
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

if (document.addEventListener) {
    document.addEventListener('pointermove', updateHoverScroll);
    document.addEventListener('pointerout', event => {
        if (!hoverScroll?.menu.contains(event.relatedTarget)) stopHoverScroll();
    });
    document.addEventListener('pointerdown', stopHoverScroll); // länken ska ligga stilla under klicket
    document.addEventListener('mouseover', fitDropdown);
    document.addEventListener('focusin', fitDropdown);
    document.addEventListener('click', toggleDetails);
}
