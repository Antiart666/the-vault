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

test('mobile links are not intercepted and touch scrolling has no custom handlers', () => {
    const handlers = {};
    const gridHandlers = {};
    const document = {
        querySelectorAll: () => [],
        querySelector: () => ({ addEventListener: name => { gridHandlers[name] = true; } }),
        addEventListener: (name, fn) => { (handlers[name] ||= []).push(fn); },
    };
    const window = { location: { href: 'https://example.test/' }, addEventListener() {} };
    vm.runInNewContext(script, { URL, window, document });
    let prevented = false;
    for (const click of handlers.click) {
        click({ target: { closest: () => null }, preventDefault: () => { prevented = true; } });
    }
    assert.equal(prevented, false);
    assert.deepEqual(gridHandlers, {});
    assert.equal(Object.keys(handlers).some(name => name.startsWith('touch')), false);
});

test('a tapped menu link lights up before navigating and is cleared on back', () => {
    const handlers = {};
    const windowHandlers = {};
    const timers = [];
    const tapped = new Set();
    const link = href => ({
        href: new URL(href, 'https://example.test/').href,
        getAttribute: () => href,
        hasAttribute: () => false,
        classList: { add() { tapped.add(href); }, remove() { tapped.delete(href); } },
    });
    const links = [link('a.html'), link('b.html')];
    const document = {
        querySelectorAll: selector => selector === '.is-tapped' ? links : [],
        getElementById: () => null,
        addEventListener: (name, fn) => { (handlers[name] ||= []).push(fn); },
    };
    const window = {
        location: { href: 'https://example.test/' },
        addEventListener: (name, fn) => { windowHandlers[name] = fn; },
        matchMedia: () => ({ matches: true }),
    };
    vm.runInNewContext(script, {
        URL, window, document,
        setTimeout: (fn, ms) => timers.push({ fn, ms }),
        clearTimeout: id => { if (id) timers[id - 1].fn = null; },
    });
    const click = (target, extra) => {
        const event = { button: 0, target: { closest: s => s.includes('#mobileMenuOverlay') ? target : null },
            preventDefault() { this.defaultPrevented = true; }, ...extra };
        handlers.click.forEach(fn => fn(event));
    };

    click(links[0], { defaultPrevented: true });
    click(link('https://elsewhere.test/'));
    assert.equal(timers.length, 0);

    click(links[0]);
    click(links[1]);
    assert.deepEqual([...tapped], ['b.html']);
    assert.equal(window.location.href, 'https://example.test/');
    assert.deepEqual(timers.map(t => [Boolean(t.fn), t.ms]), [[false, 140], [true, 140]]);
    timers[1].fn();
    assert.equal(window.location.href, 'https://example.test/b.html');

    windowHandlers.pageshow({ persisted: true });
    assert.equal(tapped.size, 0);
});

test('a summary opens and closes on successive clicks', () => {
    const handlers = {};
    const panel = { style: {}, getBoundingClientRect: () => ({ height: 100 }) };
    const details = {
        open: false, dataset: {},
        getBoundingClientRect: () => ({ top: 100, bottom: 200 }),
    };
    const summary = { parentElement: details, nextElementSibling: panel };
    const document = {
        querySelectorAll: () => [],
        querySelector: () => null,
        addEventListener: (name, fn) => { handlers[name] ||= fn; }, // toggleDetails registreras först
    };
    const window = {
        location: { href: 'https://example.test/' }, innerHeight: 600,
        addEventListener() {}, matchMedia: () => ({ matches: true }),
    };
    vm.runInNewContext(script, { URL, window, document });
    let prevented = 0;
    const click = () => handlers.click({
        target: { closest: selector => selector === 'details > summary' ? summary : null },
        preventDefault: () => { prevented++; },
    });
    click();
    assert.equal(details.open, true);
    click();
    assert.equal(details.open, false);
    assert.equal(prevented, 2);
});
