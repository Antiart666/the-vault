const assert = require('node:assert/strict');
const fs = require('node:fs');
const test = require('node:test');
const vm = require('node:vm');

const script = fs.readFileSync('menu-active.js', 'utf8');

function menu(url) {
    const items = [];
    const links = [];
    const navLinks = [];
    const handlers = {};

    function link(href, text, { mobile = false, nav = false, parent = null } = {}) {
        const item = parent || { classList: {
            values: new Set(),
            add(value) { this.values.add(value); },
            remove(value) { this.values.delete(value); },
            contains(value) { return this.values.has(value); },
        } };
        if (!mobile && !items.includes(item)) items.push(item);
        const attrs = { href };
        const result = {
            href: new URL(href, url).href,
            textContent: text,
            parentElement: item,
            getAttribute: name => attrs[name] ?? null,
            setAttribute: (name, value) => { attrs[name] = value; },
            removeAttribute: name => { delete attrs[name]; },
            closest: () => mobile ? null : item,
            matches: () => mobile,
        };
        links.push(result);
        if (nav) navLinks.push(result);
        return result;
    }

    const window = { location: { href: url }, addEventListener: (name, fn) => { handlers[name] = fn; } };
    const document = { querySelectorAll: selector => {
        if (selector === '.main-nav li.is-current') return items.filter(item => item.classList.contains('is-current'));
        if (selector === '.main-nav .nav-item > a') return navLinks;
        return links;
    } };
    return { link, window, handlers, run: () => vm.runInNewContext(script, { URL, window, document }) };
}

test('marks the home page and the corresponding desktop and mobile links', () => {
    const m = menu('https://example.test/');
    const desktop = m.link('index.html', 'hem', { nav: true });
    const mobile = m.link('index.html', 'hem', { mobile: true });
    m.run();
    assert.equal(desktop.getAttribute('aria-current'), 'page');
    assert.equal(mobile.getAttribute('aria-current'), 'page');
    assert.equal(desktop.parentElement.classList.contains('is-current'), true);
});

test('marks the desktop category corresponding to the current mobile link', () => {
    const m = menu('https://example.test/category.html');
    const category = m.link('#', 'recensioner ▼', { nav: true });
    const mobile = m.link('category.html', 'recensioner', { mobile: true });
    m.run();
    assert.equal(mobile.getAttribute('aria-current'), 'page');
    assert.equal(category.parentElement.classList.contains('is-current'), true);
});

test('hover-scrolls for a mouse near the edge but not for touch', () => {
    const handlers = {};
    const frames = [];
    const menu = {
        scrollHeight: 500, clientHeight: 100, scrollTop: 0,
        matches: () => false,
        contains: () => false,
        getBoundingClientRect: () => ({ top: 0, bottom: 100 }),
        scrollBy({ top }) { this.scrollTop += top; },
    };
    const window = { innerHeight: 600, location: { href: 'https://example.test/' }, addEventListener() {} };
    const document = {
        querySelectorAll: () => [],
        addEventListener: (name, fn) => { handlers[name] = fn; },
    };
    vm.runInNewContext(script, {
        URL, window, document,
        performance: { now: () => 0 },
        requestAnimationFrame: fn => frames.push(fn),
        cancelAnimationFrame: () => { frames.length = 0; },
    });
    const move = pointerType => handlers.pointermove({ pointerType, clientY: 99, target: { closest: () => menu } });

    move('touch');
    assert.equal(frames.length, 0);
    move('mouse');
    frames.shift()(1000 / 60);
    assert.ok(menu.scrollTop >= 5);
    handlers.pointerout({ relatedTarget: null });
    assert.equal(frames.length, 0);
});

test('updates hash-specific dropdown links', () => {
    const m = menu('https://example.test/category.html#first');
    const category = m.link('#', 'recensioner ▼', { nav: true });
    const first = m.link('category.html#first', 'first', { parent: category.parentElement });
    const second = m.link('category.html#second', 'second', { parent: category.parentElement });
    m.run();
    assert.equal(first.getAttribute('aria-current'), 'page');
    assert.equal(second.getAttribute('aria-current'), null);
    assert.equal(category.parentElement.classList.contains('is-current'), true);
    m.window.location.href = 'https://example.test/category.html#second';
    m.handlers.hashchange();
    assert.equal(first.getAttribute('aria-current'), null);
    assert.equal(second.getAttribute('aria-current'), 'page');
});

test('mobile category touch previews are exclusive and require a second tap to navigate', () => {
    const handlers = {};
    const selector = '#mobileMenuOverlay .mobile-tile:not([href="index.html"]):not([href="arkiv.html"]):not([href="the_vault.html"])';
    const categories = ['artiklar', 'recensioner'].map(() => {
        const values = new Set();
        const category = {
            classList: {
                add: value => values.add(value),
                remove: value => values.delete(value),
                contains: value => values.has(value),
            },
            blur() {
                if (document.activeElement === this) document.activeElement = null;
            },
        };
        category.closest = requested => requested === selector ? category : null;
        return category;
    });
    const document = {
        activeElement: categories[0],
        querySelectorAll: requested => requested === selector ? categories : [],
        addEventListener: (name, fn) => { handlers[name] = fn; },
        elementFromPoint: () => categories[1],
    };
    const window = { location: { href: 'https://example.test/' }, addEventListener() {} };
    vm.runInNewContext(script, { URL, window, document });
    let mouseClickPrevented = false;
    handlers.click({ target: categories[0], preventDefault: () => { mouseClickPrevented = true; } });
    assert.equal(mouseClickPrevented, false);
    const tap = category => {
        handlers.touchstart({ target: category });
        let prevented = false;
        handlers.click({ target: category, preventDefault: () => { prevented = true; } });
        return prevented;
    };

    assert.equal(tap(categories[0]), true);
    assert.equal(categories[0].classList.contains('is-touch-active'), true);
    assert.equal(categories[1].classList.contains('is-touch-active'), false);

    assert.equal(tap(categories[1]), true);
    assert.equal(categories[0].classList.contains('is-touch-active'), false);
    assert.equal(categories[1].classList.contains('is-touch-active'), true);
    assert.equal(document.activeElement, null);

    assert.equal(tap(categories[1]), false);
});

test('dragging a touch preview to another mobile category prevents navigation', () => {
    const handlers = {};
    const selector = '#mobileMenuOverlay .mobile-tile:not([href="index.html"]):not([href="arkiv.html"]):not([href="the_vault.html"])';
    const categories = ['artiklar', 'recensioner'].map(() => {
        const values = new Set();
        return {
            classList: {
                add: value => values.add(value),
                remove: value => values.delete(value),
                contains: value => values.has(value),
            },
        };
    });
    categories.forEach(category => {
        category.closest = requested => requested === selector ? category : null;
    });
    const document = {
        querySelectorAll: requested => requested === selector ? categories : [],
        addEventListener: (name, fn) => { handlers[name] = fn; },
        elementFromPoint: () => categories[1],
    };
    const window = { location: { href: 'https://example.test/' }, addEventListener() {} };
    vm.runInNewContext(script, { URL, window, document });
    handlers.touchstart({ target: categories[0] });
    handlers.touchmove({ touches: [{ clientX: 10, clientY: 20 }] });

    let prevented = false;
    handlers.click({ target: categories[1], preventDefault: () => { prevented = true; } });
    assert.equal(prevented, true);
    assert.equal(categories[0].classList.contains('is-touch-active'), false);
    assert.equal(categories[1].classList.contains('is-touch-active'), true);
});
