// PWA Installation et Service Worker pour PTDL
class PTDLPWAManager {
    constructor() {
        this.deferredPrompt = null;
        this.isInstalled = false;
        this.swRegistration = null;
        this.init();
    }

    async init() {
        // Vérifier le support PWA
        if ('serviceWorker' in navigator) {
            await this.registerServiceWorker();
        }

        // Gérer l'installation PWA
        this.setupInstallPrompt();
        
        // Vérifier si déjà installé
        this.checkInstallStatus();
        
        // Gérer les mises à jour
        this.setupUpdateHandler();
    }

    async registerServiceWorker() {
        try {
            this.swRegistration = await navigator.serviceWorker.register('/static/js/sw.js', {
                scope: '/'
            });
            
            console.log('[PWA] Service Worker enregistré:', this.swRegistration.scope);
            
            // Écouter les mises à jour
            this.swRegistration.addEventListener('updatefound', () => {
                const newWorker = this.swRegistration.installing;
                newWorker.addEventListener('statechange', () => {
                    if (newWorker.state === 'installed' && navigator.serviceWorker.controller) {
                        this.showUpdateNotification();
                    }
                });
            });
            
        } catch (error) {
            console.error('[PWA] Erreur enregistrement Service Worker:', error);
        }
    }

    setupInstallPrompt() {
        // Capturer l'événement beforeinstallprompt
        window.addEventListener('beforeinstallprompt', (e) => {
            e.preventDefault();
            this.deferredPrompt = e;
            this.showInstallButton();
        });

        // Détecter l'installation réussie
        window.addEventListener('appinstalled', () => {
            console.log('[PWA] Application installée');
            this.isInstalled = true;
            this.hideInstallButton();
            this.showSuccessMessage();
        });
    }

    showInstallButton() {
        // Créer le bouton d'installation s'il n'existe pas
        if (!document.getElementById('pwa-install-btn')) {
            const installBtn = document.createElement('button');
            installBtn.id = 'pwa-install-btn';
            installBtn.className = 'btn btn-primary btn-sm position-fixed';
            installBtn.style.cssText = 'bottom: 20px; right: 20px; z-index: 1050; border-radius: 50px;';
            installBtn.innerHTML = '<i class="fas fa-download"></i> Installer l\'app';
            
            installBtn.addEventListener('click', () => this.installPWA());
            document.body.appendChild(installBtn);
        }
    }

    hideInstallButton() {
        const installBtn = document.getElementById('pwa-install-btn');
        if (installBtn) {
            installBtn.remove();
        }
    }

    async installPWA() {
        if (!this.deferredPrompt) return;

        try {
            this.deferredPrompt.prompt();
            const { outcome } = await this.deferredPrompt.userChoice;
            
            if (outcome === 'accepted') {
                console.log('[PWA] Installation acceptée');
            } else {
                console.log('[PWA] Installation refusée');
            }
            
            this.deferredPrompt = null;
            this.hideInstallButton();
            
        } catch (error) {
            console.error('[PWA] Erreur installation:', error);
        }
    }

    checkInstallStatus() {
        // Vérifier si l'app est en mode standalone
        if (window.matchMedia('(display-mode: standalone)').matches || 
            window.navigator.standalone === true) {
            this.isInstalled = true;
            console.log('[PWA] Application en mode standalone');
        }
    }

    showUpdateNotification() {
        // Créer une notification de mise à jour
        const updateNotification = document.createElement('div');
        updateNotification.className = 'alert alert-info alert-dismissible fade show position-fixed';
        updateNotification.style.cssText = 'top: 20px; right: 20px; z-index: 1060; max-width: 300px;';
        updateNotification.innerHTML = `
            <strong>Mise à jour disponible!</strong>
            <p class="mb-2">Une nouvelle version de PTDL est disponible.</p>
            <button type="button" class="btn btn-sm btn-primary me-2" onclick="ptdlPWA.updateApp()">
                Mettre à jour
            </button>
            <button type="button" class="btn-close" data-bs-dismiss="alert"></button>
        `;
        
        document.body.appendChild(updateNotification);
        
        // Auto-hide après 10 secondes
        setTimeout(() => {
            if (updateNotification.parentNode) {
                updateNotification.remove();
            }
        }, 10000);
    }

    updateApp() {
        if (this.swRegistration && this.swRegistration.waiting) {
            this.swRegistration.waiting.postMessage({ type: 'SKIP_WAITING' });
            window.location.reload();
        }
    }

    showSuccessMessage() {
        const successMsg = document.createElement('div');
        successMsg.className = 'alert alert-success alert-dismissible fade show position-fixed';
        successMsg.style.cssText = 'top: 20px; right: 20px; z-index: 1060; max-width: 300px;';
        successMsg.innerHTML = `
            <strong>Installation réussie!</strong>
            <p class="mb-0">PTDL est maintenant installé sur votre appareil.</p>
            <button type="button" class="btn-close" data-bs-dismiss="alert"></button>
        `;
        
        document.body.appendChild(successMsg);
        
        setTimeout(() => {
            if (successMsg.parentNode) {
                successMsg.remove();
            }
        }, 5000);
    }

    // Fonctions utilitaires pour le mode hors ligne
    setupOfflineHandler() {
        window.addEventListener('online', () => {
            this.showConnectionStatus('Connexion rétablie', 'success');
            this.syncOfflineData();
        });

        window.addEventListener('offline', () => {
            this.showConnectionStatus('Mode hors ligne', 'warning');
        });
    }

    showConnectionStatus(message, type) {
        const statusAlert = document.createElement('div');
        statusAlert.className = `alert alert-${type} alert-dismissible fade show position-fixed`;
        statusAlert.style.cssText = 'top: 80px; right: 20px; z-index: 1060; max-width: 250px;';
        statusAlert.innerHTML = `
            <strong>${message}</strong>
            <button type="button" class="btn-close" data-bs-dismiss="alert"></button>
        `;
        
        document.body.appendChild(statusAlert);
        
        setTimeout(() => {
            if (statusAlert.parentNode) {
                statusAlert.remove();
            }
        }, 3000);
    }

    async syncOfflineData() {
        if ('serviceWorker' in navigator && 'sync' in window.ServiceWorkerRegistration.prototype) {
            try {
                const registration = await navigator.serviceWorker.ready;
                await registration.sync.register('background-sync');
                console.log('[PWA] Synchronisation en arrière-plan programmée');
            } catch (error) {
                console.error('[PWA] Erreur synchronisation:', error);
            }
        }
    }

    // Gestion des notifications push
    async setupPushNotifications() {
        if ('Notification' in window && 'serviceWorker' in navigator) {
            const permission = await Notification.requestPermission();
            if (permission === 'granted') {
                console.log('[PWA] Notifications autorisées');
                // Ici on pourrait s'abonner aux notifications push
            }
        }
    }
}

// Initialiser le gestionnaire PWA
const ptdlPWA = new PTDLPWAManager();

// Fonction globale pour l'installation manuelle
window.installPTDLApp = () => ptdlPWA.installPWA();

// Export pour utilisation dans d'autres scripts
if (typeof module !== 'undefined' && module.exports) {
    module.exports = PTDLPWAManager;
}
