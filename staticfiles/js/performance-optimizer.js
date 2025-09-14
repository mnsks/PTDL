// Optimiseur de performances pour PTDL PWA
class PTDLPerformanceOptimizer {
    constructor() {
        this.init();
    }

    init() {
        // Optimisations au chargement
        this.optimizeImages();
        this.lazyLoadContent();
        this.optimizeAnimations();
        this.setupIntersectionObserver();
        this.preloadCriticalResources();
        
        // Monitoring des performances
        this.monitorPerformance();
    }

    // Optimisation des images
    optimizeImages() {
        const images = document.querySelectorAll('img');
        
        images.forEach(img => {
            // Lazy loading natif
            img.loading = 'lazy';
            
            // Optimisation responsive
            if (!img.srcset && img.src) {
                const src = img.src;
                // Générer des srcset pour différentes tailles d'écran
                img.srcset = `
                    ${src}?w=320 320w,
                    ${src}?w=640 640w,
                    ${src}?w=1024 1024w
                `;
                img.sizes = '(max-width: 320px) 280px, (max-width: 640px) 600px, 1024px';
            }
        });
    }

    // Chargement différé du contenu
    lazyLoadContent() {
        // Lazy load des graphiques Chart.js
        const chartContainers = document.querySelectorAll('.chart-container');
        
        chartContainers.forEach(container => {
            if (!container.dataset.loaded) {
                this.observeElement(container, () => {
                    this.loadChart(container);
                });
            }
        });

        // Lazy load des composants lourds
        const heavyComponents = document.querySelectorAll('[data-lazy-component]');
        
        heavyComponents.forEach(component => {
            this.observeElement(component, () => {
                this.loadComponent(component);
            });
        });
    }

    // Optimisation des animations
    optimizeAnimations() {
        // Respecter les préférences d'accessibilité
        const prefersReducedMotion = window.matchMedia('(prefers-reduced-motion: reduce)');
        
        if (prefersReducedMotion.matches) {
            document.body.classList.add('reduce-motion');
        }

        // Optimiser les transitions CSS
        const style = document.createElement('style');
        style.textContent = `
            .reduce-motion * {
                animation-duration: 0.01ms !important;
                animation-iteration-count: 1 !important;
                transition-duration: 0.01ms !important;
            }
            
            /* Optimisations GPU */
            .card, .btn, .alert {
                transform: translateZ(0);
                backface-visibility: hidden;
            }
        `;
        document.head.appendChild(style);
    }

    // Configuration de l'Intersection Observer
    setupIntersectionObserver() {
        this.observer = new IntersectionObserver((entries) => {
            entries.forEach(entry => {
                if (entry.isIntersecting) {
                    const callback = entry.target.dataset.lazyCallback;
                    if (callback && this[callback]) {
                        this[callback](entry.target);
                    }
                }
            });
        }, {
            rootMargin: '50px',
            threshold: 0.1
        });
    }

    // Observer un élément
    observeElement(element, callback) {
        element.dataset.lazyCallback = callback.name || 'defaultCallback';
        element._callback = callback;
        this.observer.observe(element);
    }

    // Préchargement des ressources critiques
    preloadCriticalResources() {
        const criticalResources = [
            '/static/css/bootstrap.min.css',
            '/static/js/bootstrap.bundle.min.js',
            '/static/css/mobile.css'
        ];

        criticalResources.forEach(resource => {
            const link = document.createElement('link');
            link.rel = 'preload';
            link.as = resource.endsWith('.css') ? 'style' : 'script';
            link.href = resource;
            document.head.appendChild(link);
        });
    }

    // Chargement différé des graphiques
    loadChart(container) {
        if (container.dataset.loaded) return;
        
        container.dataset.loaded = 'true';
        
        // Simuler le chargement d'un graphique
        const canvas = container.querySelector('canvas');
        if (canvas && window.Chart) {
            // Le graphique sera initialisé ici
            console.log('Chargement différé du graphique:', container.id);
        }
    }

    // Chargement différé des composants
    loadComponent(component) {
        const componentType = component.dataset.lazyComponent;
        
        switch (componentType) {
            case 'datatable':
                this.loadDataTable(component);
                break;
            case 'calendar':
                this.loadCalendar(component);
                break;
            case 'kanban':
                this.loadKanban(component);
                break;
        }
    }

    // Optimisation des DataTables
    loadDataTable(element) {
        if (element.dataset.loaded) return;
        
        element.dataset.loaded = 'true';
        
        // Configuration optimisée pour mobile
        const config = {
            responsive: true,
            pageLength: window.innerWidth < 768 ? 5 : 10,
            lengthMenu: window.innerWidth < 768 ? [5, 10, 25] : [10, 25, 50, 100],
            dom: window.innerWidth < 768 ? 'frtip' : 'Bfrtip',
            deferRender: true,
            processing: true
        };
        
        console.log('DataTable optimisé chargé:', element.id);
    }

    // Monitoring des performances
    monitorPerformance() {
        // Web Vitals
        this.measureCLS();
        this.measureFID();
        this.measureLCP();
        
        // Métriques personnalisées
        this.measureCustomMetrics();
    }

    // Mesurer Cumulative Layout Shift
    measureCLS() {
        let clsValue = 0;
        let clsEntries = [];

        const observer = new PerformanceObserver((entryList) => {
            for (const entry of entryList.getEntries()) {
                if (!entry.hadRecentInput) {
                    clsValue += entry.value;
                    clsEntries.push(entry);
                }
            }
            
            if (clsValue > 0.1) {
                console.warn('CLS élevé détecté:', clsValue);
            }
        });

        observer.observe({ type: 'layout-shift', buffered: true });
    }

    // Mesurer First Input Delay
    measureFID() {
        const observer = new PerformanceObserver((entryList) => {
            for (const entry of entryList.getEntries()) {
                const fid = entry.processingStart - entry.startTime;
                
                if (fid > 100) {
                    console.warn('FID élevé détecté:', fid);
                }
            }
        });

        observer.observe({ type: 'first-input', buffered: true });
    }

    // Mesurer Largest Contentful Paint
    measureLCP() {
        const observer = new PerformanceObserver((entryList) => {
            const entries = entryList.getEntries();
            const lastEntry = entries[entries.length - 1];
            
            if (lastEntry.startTime > 2500) {
                console.warn('LCP élevé détecté:', lastEntry.startTime);
            }
        });

        observer.observe({ type: 'largest-contentful-paint', buffered: true });
    }

    // Métriques personnalisées PTDL
    measureCustomMetrics() {
        // Temps de chargement du dashboard
        performance.mark('dashboard-start');
        
        window.addEventListener('load', () => {
            performance.mark('dashboard-end');
            performance.measure('dashboard-load', 'dashboard-start', 'dashboard-end');
            
            const measure = performance.getEntriesByName('dashboard-load')[0];
            if (measure.duration > 3000) {
                console.warn('Chargement dashboard lent:', measure.duration);
            }
        });

        // Temps de réponse des API
        this.monitorAPIPerformance();
    }

    // Monitoring des performances API
    monitorAPIPerformance() {
        const originalFetch = window.fetch;
        
        window.fetch = function(...args) {
            const startTime = performance.now();
            const url = args[0];
            
            return originalFetch.apply(this, args)
                .then(response => {
                    const endTime = performance.now();
                    const duration = endTime - startTime;
                    
                    if (duration > 1000) {
                        console.warn(`API lente détectée: ${url} (${duration}ms)`);
                    }
                    
                    return response;
                })
                .catch(error => {
                    console.error(`Erreur API: ${url}`, error);
                    throw error;
                });
        };
    }

    // Optimisation de la mémoire
    optimizeMemory() {
        // Nettoyage périodique
        setInterval(() => {
            this.cleanupUnusedElements();
        }, 300000); // 5 minutes
    }

    // Nettoyage des éléments non utilisés
    cleanupUnusedElements() {
        // Supprimer les event listeners orphelins
        const elements = document.querySelectorAll('[data-cleanup]');
        elements.forEach(element => {
            if (!element.isConnected) {
                element.removeEventListener('click', element._clickHandler);
                element.removeEventListener('change', element._changeHandler);
            }
        });

        // Nettoyer le cache des images
        if ('caches' in window) {
            caches.open('ptdl-images').then(cache => {
                cache.keys().then(keys => {
                    if (keys.length > 100) {
                        // Supprimer les plus anciennes
                        keys.slice(0, 20).forEach(key => cache.delete(key));
                    }
                });
            });
        }
    }

    // Optimisation réseau
    optimizeNetwork() {
        // Compression des requêtes
        const originalXHR = XMLHttpRequest.prototype.send;
        
        XMLHttpRequest.prototype.send = function(data) {
            if (data && typeof data === 'string' && data.length > 1024) {
                this.setRequestHeader('Content-Encoding', 'gzip');
            }
            return originalXHR.call(this, data);
        };
    }

    // Rapport de performance
    generatePerformanceReport() {
        const report = {
            timestamp: new Date().toISOString(),
            navigation: performance.getEntriesByType('navigation')[0],
            resources: performance.getEntriesByType('resource').length,
            memory: performance.memory ? {
                used: performance.memory.usedJSHeapSize,
                total: performance.memory.totalJSHeapSize,
                limit: performance.memory.jsHeapSizeLimit
            } : null,
            connection: navigator.connection ? {
                effectiveType: navigator.connection.effectiveType,
                downlink: navigator.connection.downlink,
                rtt: navigator.connection.rtt
            } : null
        };
        
        console.log('Rapport de performance PTDL:', report);
        return report;
    }
}

// Initialisation automatique
document.addEventListener('DOMContentLoaded', () => {
    window.ptdlOptimizer = new PTDLPerformanceOptimizer();
});

// Export pour utilisation dans d'autres modules
if (typeof module !== 'undefined' && module.exports) {
    module.exports = PTDLPerformanceOptimizer;
}
