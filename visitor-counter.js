(function () {
    'use strict';

    const storageKey = 'vault_unique_visited';
    const counterUrl = 'https://abacus.jasoncameron.dev';
    const counterPath = '/the-vault-of-antichrister/unique-visitors';
    let counter = document.getElementById('vault-visitor-counter');

    if (!counter) {
        counter = document.createElement('span');
        counter.id = 'vault-visitor-counter';
        counter.hidden = true;
        (document.getElementById('vault-footer') || document.body).appendChild(counter);
    }

    async function updateCounter() {
        let isFirstVisit = false;
        try {
            isFirstVisit = !localStorage.getItem(storageKey);
            if (isFirstVisit) {
                localStorage.setItem(storageKey, '1');
            }
            const response = await fetch(
                counterUrl + (isFirstVisit ? '/hit' : '/get') + counterPath,
                { cache: 'no-store' }
            );
            if (!response.ok) throw new Error('Counter request failed');
            const data = await response.json();
            if (!Number.isSafeInteger(data.value) || data.value < 0) {
                throw new Error('Invalid counter value');
            }
            counter.textContent = 'Unika besökare: ' + data.value.toLocaleString('sv-SE');
            counter.hidden = false;
        } catch (error) {
            if (isFirstVisit) {
                try {
                    localStorage.removeItem(storageKey);
                } catch (storageError) {
                    // Storage is unavailable; leave the counter hidden.
                }
            }
        }
    }

    updateCounter();
}());
