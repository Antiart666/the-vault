const assert = require('node:assert/strict');
const fs = require('node:fs');
const test = require('node:test');
const vm = require('node:vm');

const script = fs.readFileSync('visitor-counter.js', 'utf8');

async function visit(storage, fetchImpl) {
    const footer = { hidden: true };
    const calls = [];
    const context = {
        document: {
            getElementById: () => footer,
            createElement: () => ({}),
            head: { appendChild() {} },
        },
        localStorage: storage,
        fetch: async (url, options) => {
            calls.push([url, options]);
            return fetchImpl();
        },
    };
    vm.runInNewContext(script, context);
    await new Promise(resolve => setImmediate(resolve));
    return { footer, calls };
}

function storage() {
    const values = new Map();
    return {
        getItem: key => values.get(key) || null,
        setItem: (key, value) => values.set(key, value),
        removeItem: key => values.delete(key),
    };
}

test('counts a new browser once and only reads on later visits', async () => {
    const saved = storage();
    const success = () => ({ ok: true, json: async () => ({ value: 42 }) });
    const first = await visit(saved, success);
    const second = await visit(saved, success);
    assert.match(first.calls[0][0], /\/hit\/the-vault-of-antichrister\/unique-visitors$/);
    assert.match(second.calls[0][0], /\/get\/the-vault-of-antichrister\/unique-visitors$/);
    assert.equal(first.footer.textContent, 'Unika besökare: 42');
    assert.equal(second.footer.hidden, false);
    assert.equal(saved.getItem('vault_unique_visited'), '1');
});

test('hides failed or invalid responses and permits a later retry', async () => {
    const saved = storage();
    for (const response of [
        () => { throw new Error('offline'); },
        () => ({ ok: false }),
        () => ({ ok: true, json: async () => ({ value: 'bad' }) }),
    ]) {
        const result = await visit(saved, response);
        assert.equal(result.footer.hidden, true);
        assert.equal(saved.getItem('vault_unique_visited'), null);
    }
});

test('does not contact the service if storage is unavailable', async () => {
    const result = await visit({
        getItem() { throw new Error('blocked'); },
        removeItem() {},
    }, () => { throw new Error('unexpected request'); });
    assert.equal(result.calls.length, 0);
    assert.equal(result.footer.hidden, true);
});

test('a failed read does not remove an existing visitor flag', async () => {
    const saved = storage();
    saved.setItem('vault_unique_visited', '1');
    const result = await visit(saved, () => { throw new Error('offline'); });
    assert.match(result.calls[0][0], /\/get\//);
    assert.equal(result.footer.hidden, true);
    assert.equal(saved.getItem('vault_unique_visited'), '1');
});

test('another tab does not increment while the first request is pending', async () => {
    const saved = storage();
    let finish;
    const pending = new Promise(resolve => { finish = resolve; });
    const first = visit(saved, () => pending);
    const second = await visit(saved, () => ({ ok: true, json: async () => ({ value: 1 }) }));
    assert.match(second.calls[0][0], /\/get\//);
    finish({ ok: true, json: async () => ({ value: 1 }) });
    assert.match((await first).calls[0][0], /\/hit\//);
});

test('creates a missing counter inside the shared footer', async () => {
    const footer = { appendChild(element) { this.child = element; } };
    const context = {
        document: {
            getElementById: id => id === 'vault-footer' ? footer : null,
            createElement: tag => ({ tag }),
            body: { appendChild() { throw new Error('counter should be in footer'); } },
        },
        localStorage: storage(),
        fetch: async () => ({ ok: true, json: async () => ({ value: 42 }) }),
    };
    vm.runInNewContext(script, context);
    await new Promise(resolve => setImmediate(resolve));
    assert.equal(footer.child.tag, 'span');
    assert.equal(footer.child.id, 'vault-visitor-counter');
    assert.equal(footer.child.textContent, 'Unika besökare: 42');
    assert.equal(footer.child.hidden, false);
});
