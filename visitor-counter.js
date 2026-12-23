(function () {
    'use strict';

    const storageKey = 'vault_unique_visited';
    const counterUrl = 'https://abacus.jasoncameron.dev';
    const counterPath = '/the-vault-of-antichrister/unique-visitors';
    let footer = document.getElementById('vault-visitor-counter');

    if (!footer) {
        footer = document.createElement('footer');
        footer.id = 'vault-visitor-counter';
        footer.className = 'vault-footer';
        footer.hidden = true;
        document.body.appendChild(footer);
    }

    const style = document.createElement('style');
    style.textContent = '.vault-footer{padding:24px 16px;text-align:center;' +
        'border-top:1px solid #30363d;background:rgba(13,17,23,.94);' +
        'color:#a89c87;font:0.8rem Georgia,serif;letter-spacing:.06em}' +
        '.vault-footer[hidden]{display:none}';
    document.head.appendChild(style);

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
            footer.textContent = 'Unika besökare: ' + data.value.toLocaleString('sv-SE');
            footer.hidden = false;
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
