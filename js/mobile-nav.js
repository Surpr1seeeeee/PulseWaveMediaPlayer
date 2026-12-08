/* Bottom navigation for phones and tablets (<= 1000px). Markup lives in index.html. */
(function () {
    'use strict';
    document.addEventListener('DOMContentLoaded', function () {
        document.querySelectorAll('.mobile-nav-btn').forEach(function (button) {
            button.addEventListener('click', function (event) {
                if (typeof navigateTo === 'function') navigateTo(button.dataset.target, event);
                window.scrollTo({ top: 0 });
            });
        });
    });
})();
