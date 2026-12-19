// App JS - Quartier La Grace de Dieu PWA
// Gestion réseau, validation, installation PWA

// ---------- Bannière réseau ----------
function ensureNetworkBanner() {
    if (document.getElementById('network-banner')) return;
    const el = document.createElement('div');
    el.id = 'network-banner';
    el.setAttribute('role', 'alert');
    el.innerHTML = `
        <span id="network-banner-msg">
            <i class="bi bi-wifi-off"></i> Connexion internet indisponible
        </span>
        <button type="button" class="btn btn-sm btn-light ms-2" id="network-retry-btn">
            Réessayer
        </button>
    `;
    document.body.prepend(el);
    document.getElementById('network-retry-btn').addEventListener('click', () => {
        updateNetworkStatus();
        if (navigator.onLine) {
            showToast('Connexion rétablie', 'success');
        } else {
            showToast('Toujours hors ligne', 'danger');
        }
    });
}

function setNetworkBanner(online) {
    ensureNetworkBanner();
    const banner = document.getElementById('network-banner');
    const msg = document.getElementById('network-banner-msg');
    if (online) {
        banner.classList.remove('show', 'offline');
        banner.classList.add('online-flash');
        msg.innerHTML = '<i class="bi bi-wifi"></i> Connexion rétablie';
        setTimeout(() => banner.classList.remove('online-flash'), 2500);
    } else {
        banner.classList.add('show', 'offline');
        banner.classList.remove('online-flash');
        msg.innerHTML = '<i class="bi bi-wifi-off"></i> Hors ligne — certaines fonctions sont indisponibles';
    }
}

function updateNetworkStatus() {
    setNetworkBanner(navigator.onLine);
}

window.addEventListener('online', () => {
    setNetworkBanner(true);
    showToast('Connexion internet rétablie', 'success');
});
window.addEventListener('offline', () => {
    setNetworkBanner(false);
    showToast('Vous êtes hors ligne', 'warning');
});

document.addEventListener('DOMContentLoaded', () => {
    if (!navigator.onLine) setNetworkBanner(false);
});

// ---------- Toast léger ----------
function showToast(message, type) {
    type = type || 'info';
    let container = document.getElementById('toast-container');
    if (!container) {
        container = document.createElement('div');
        container.id = 'toast-container';
        document.body.appendChild(container);
    }
    const toast = document.createElement('div');
    toast.className = 'app-toast app-toast-' + type;
    toast.textContent = message;
    container.appendChild(toast);
    requestAnimationFrame(() => toast.classList.add('show'));
    setTimeout(() => {
        toast.classList.remove('show');
        setTimeout(() => toast.remove(), 300);
    }, 3500);
}

// ---------- Fetch sécurisé (timeout + erreurs réseau) ----------
async function safeFetch(url, options) {
    options = options || {};
    const timeoutMs = options.timeout || 12000;
    const retries = options.retries != null ? options.retries : 1;
    const controller = new AbortController();
    const timer = setTimeout(() => controller.abort(), timeoutMs);

    const opts = Object.assign({}, options, {
        signal: controller.signal
    });
    delete opts.timeout;
    delete opts.retries;

    let lastError = null;
    for (let attempt = 0; attempt <= retries; attempt++) {
        try {
            if (!navigator.onLine) {
                throw new Error('OFFLINE');
            }
            const response = await fetch(url, opts);
            clearTimeout(timer);
            if (!response.ok) {
                const err = new Error('HTTP_' + response.status);
                err.status = response.status;
                throw err;
            }
            return response;
        } catch (err) {
            lastError = err;
            clearTimeout(timer);
            // Ne pas réessayer si offline ou abort volontaire
            if (err.message === 'OFFLINE' || err.name === 'AbortError') break;
            if (attempt < retries) {
                await new Promise(r => setTimeout(r, 800 * (attempt + 1)));
            }
        }
    }

    // Message utilisateur
    if (lastError) {
        if (lastError.message === 'OFFLINE' || !navigator.onLine) {
            showToast('Pas de connexion internet', 'danger');
        } else if (lastError.name === 'AbortError') {
            showToast('Délai dépassé — vérifiez votre réseau', 'warning');
        } else if (lastError.status === 401 || lastError.status === 403) {
            showToast('Session expirée — reconnectez-vous', 'warning');
        } else if (lastError.status >= 500) {
            showToast('Erreur serveur — réessayez plus tard', 'danger');
        } else {
            showToast('Erreur réseau : ' + (lastError.message || 'inconnue'), 'danger');
        }
    }
    throw lastError;
}

// Exposer globalement
window.safeFetch = safeFetch;
window.showToast = showToast;

// ---------- Validation Bootstrap ----------
(function () {
    'use strict';
    const forms = document.querySelectorAll('.needs-validation');
    Array.from(forms).forEach(form => {
        form.addEventListener('submit', event => {
            if (!form.checkValidity()) {
                event.preventDefault();
                event.stopPropagation();
            }
            form.classList.add('was-validated');
        }, false);
    });
})();

// ---------- Intercepter soumissions si offline ----------
document.addEventListener('submit', function (e) {
    const form = e.target;
    if (!(form instanceof HTMLFormElement)) return;
    // Les formulaires POST nécessitent le serveur
    if (form.method && form.method.toUpperCase() === 'POST' && !navigator.onLine) {
        e.preventDefault();
        showToast('Impossible d\'enregistrer hors ligne. Reconnectez-vous.', 'danger');
        setNetworkBanner(false);
    }
}, true);

// ---------- Installation PWA ----------
let deferredPrompt;
window.addEventListener('beforeinstallprompt', (e) => {
    e.preventDefault();
    deferredPrompt = e;
    const banner = document.getElementById('install-banner');
    if (banner) banner.classList.add('show');
});

function installPWA() {
    if (!deferredPrompt) return;
    deferredPrompt.prompt();
    deferredPrompt.userChoice.then(() => {
        deferredPrompt = null;
        const banner = document.getElementById('install-banner');
        if (banner) banner.classList.remove('show');
    });
}
window.installPWA = installPWA;
