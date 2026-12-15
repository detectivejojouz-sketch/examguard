/* ==========================================================================
   ExamGuard Active Extension Shield (Pre-Activated & Runtime Quarantine)
   Detects AND actively neutralizes AI solvers, homework overlays, userscripts,
   Shadow DOM widgets, chrome/moz-extension iframes, and highlight scrapers.
   ========================================================================== */
(function () {
    'use strict';

    const EXTENSION_PROTOCOLS = [
        'chrome-extension://',
        'moz-extension://',
        'safari-web-extension://',
        'ms-browser-extension://'
    ];

    const KNOWN_EXTENSION_SELECTORS = [
        '[id*="chatgpt" i]', '[class*="chatgpt" i]',
        '[id*="monica" i]', '[class*="monica" i]',
        '[id*="sider" i]', '[class*="sider" i]',
        '[id*="maxai" i]', '[class*="maxai" i]',
        '[id*="merlin" i]', '[class*="merlin" i]',
        '[id*="harpa" i]', '[class*="harpa" i]',
        '[id*="questionai" i]', '[class*="questionai" i]',
        '[id*="studyx" i]', '[class*="studyx" i]',
        '[id*="answersai" i]', '[class*="answersai" i]',
        '[id*="gauth" i]', '[class*="gauth" i]',
        '[id*="brainly" i]', '[class*="brainly" i]',
        '[id*="chegg" i]', '[class*="chegg" i]',
        '[id*="coursehero" i]', '[class*="coursehero" i]',
        '[id*="quizlet" i]', '[class*="quizlet" i]',
        '[id*="symbolab" i]', '[class*="symbolab" i]',
        '[id*="photomath" i]', '[class*="photomath" i]',
        '[id*="mathway" i]', '[class*="mathway" i]',
        '[id*="cymath" i]', '[class*="cymath" i]',
        '[id*="blackbox" i]', '[class*="blackbox" i]',
        '[id*="perplexity" i]', '[class*="perplexity" i]',
        '[id*="copilot" i]', '[class*="copilot" i]',
        '[id*="wiseone" i]', '[class*="wiseone" i]',
        '[id*="scispace" i]', '[class*="scispace" i]',
        '[id*="aiprm" i]', '[class*="aiprm" i]',
        '[id*="compose-ai" i]', '[class*="compose-ai" i]',
        '[id*="glasp" i]', '[class*="glasp" i]',
        '[class*="grammarly" i]', '[id*="grammarly" i]',
        'grammarly-extension', 'grammarly-mirror', 'grammarly-popups',
        '#quillbot-extension-root', '[id*="quillbot" i]',
        '[id*="wordtune" i]', '[class*="wordtune" i]',
        '[id*="languagetool" i]', 'lt-mirror', 'lt-highlighter',
        '[data-extension-id]', '[data-crx]',
        '.skiptranslate', '#immersive-translate-popup', '[id*="immersive-translate" i]',
        '#goog-gt-tt', '.goog-te-banner-frame', '[class*="goog-te-" i]',
        '[id*="deepl" i]', '[class*="deepl" i]',
        'tampermonkey', 'violentmonkey',
        'div[id*="ai-assistant" i]', 'div[class*="ai-solver" i]'
    ];

    const KNOWN_WINDOW_GLOBALS = [
        '__grammarly', 'ChatGPT', 'tampermonkey', 'GM_info', 'GM_xmlhttpRequest',
        '_monica', 'quillbot', 'Sider', 'webGpt', '__MAXAI__', '__MERLIN__',
        'QuestionAI', 'StudyX', '__HARPA__'
    ];

    const SUSPICIOUS_TOKEN_RE = /(?:^|[^a-z])(chatgpt|monica|sider|maxai|merlin|harpa|questionai|studyx|answersai|gauth|brainly|chegg|coursehero|quizlet|symbolab|photomath|mathway|blackbox|perplexity|quillbot|wordtune|grammarly|skiptranslate|immersive-translate|goog-gt|goog-te|tampermonkey|violentmonkey|greasemonkey|ai-assistant|ai-solver)(?:$|[^a-z])/i;

    const state = {
        mode: 'prepare', // 'prepare' | 'exam'
        blockedCount: 0,
        activeThreats: [],
        listeners: [],
        interceptedShadows: [],
        observer: null,
        sweepTimer: null
    };

    function recordThreat(kind, label, element) {
        if (element) {
            quarantineElement(element);
        }
        state.blockedCount += 1;
        const entry = {
            kind: kind,
            label: label,
            timestamp: Date.now()
        };
        // Keep unique recent threat labels (max 10)
        if (!state.activeThreats.some(t => t.label === label)) {
            state.activeThreats.push(entry);
            if (state.activeThreats.length > 10) state.activeThreats.shift();
        }
        for (let i = 0; i < state.listeners.length; i++) {
            try {
                state.listeners[i](entry, state);
            } catch (e) {}
        }
    }

    function isTrustedExamGuardNode(el) {
        if (!el || el.nodeType !== 1) return true;
        const tag = (el.tagName || '').toUpperCase();
        if (tag === 'HTML' || tag === 'HEAD' || tag === 'BODY' || tag === 'TITLE' || tag === 'META') {
            return true;
        }
        if (el.hasAttribute && el.hasAttribute('data-eg-trusted')) return true;
        if (el.closest && (
            el.closest('.ui-topbar') ||
            el.closest('.ui-app-body') ||
            el.closest('[data-eg-trusted]')
        )) {
            // Even inside trusted containers, an injected extension element with explicit extension signatures is NOT trusted
            return true;
        }
        return false;
    }

    function hasExtensionProtocolAttr(el) {
        if (!el || !el.attributes) return null;
        for (let i = 0; i < el.attributes.length; i++) {
            const val = String(el.attributes[i].value || '').toLowerCase();
            for (let p = 0; p < EXTENSION_PROTOCOLS.length; p++) {
                if (val.indexOf(EXTENSION_PROTOCOLS[p]) !== -1) {
                    return EXTENSION_PROTOCOLS[p];
                }
            }
        }
        return null;
    }

    function quarantineElement(el) {
        if (!el || el.nodeType !== 1) return;
        const tag = (el.tagName || '').toUpperCase();
        if (tag === 'HTML' || tag === 'HEAD' || tag === 'BODY') {
            // Never remove root document containers; strip foreign attributes instead
            return;
        }
        // Protect ExamGuard core containers from ever being removed if an extension mutates them
        if (el.id === 'examContainer' || el.classList.contains('ui-topbar') || el.classList.contains('ui-app-body')) {
            return;
        }
        try {
            if (tag === 'IFRAME' || tag === 'FRAME' || tag === 'OBJECT' || tag === 'EMBED') {
                try { el.src = 'about:blank'; } catch (e) {}
                try { el.removeAttribute('srcdoc'); } catch (e) {}
            }
            if (el.shadowRoot) {
                try { el.shadowRoot.innerHTML = ''; } catch (e) {}
            }
            el.style.setProperty('display', 'none', 'important');
            el.style.setProperty('visibility', 'hidden', 'important');
            el.style.setProperty('opacity', '0', 'important');
            el.style.setProperty('pointer-events', 'none', 'important');
            el.style.setProperty('width', '0px', 'important');
            el.style.setProperty('height', '0px', 'important');
            el.setAttribute('inert', '');
            el.setAttribute('aria-hidden', 'true');
            if (el.parentNode) {
                el.parentNode.removeChild(el);
            }
        } catch (e) {}
    }

    // 1. Early Prototype Hook: Intercept open AND closed Shadow DOM attachments by extensions
    try {
        const origAttachShadow = Element.prototype.attachShadow;
        if (typeof origAttachShadow === 'function' && !Element.prototype.__egShadowHooked) {
            Object.defineProperty(Element.prototype, '__egShadowHooked', {
                value: true,
                configurable: false,
                enumerable: false
            });
            Element.prototype.attachShadow = function (init) {
                const host = this;
                const tag = (host && host.tagName ? host.tagName.toLowerCase() : 'unknown');
                const shadow = origAttachShadow.call(host, { mode: 'open' });
                try { shadow.innerHTML = ''; } catch (e) {}
                state.interceptedShadows.push(tag);
                setTimeout(function () {
                    quarantineElement(host);
                    recordThreat('shadow_dom_blocked', 'Shadow DOM kengaytma vidjeti bloklandi (<' + tag + '>)', host);
                }, 0);
                return shadow;
            };
        }
    } catch (e) {}

    // 2. Full DOM & Resource Sweep (catches extensions activated BEFORE page load as well as runtime injections)
    function inspectElement(el) {
        if (!el || el.nodeType !== 1) return false;
        const tag = (el.tagName || '').toLowerCase();
        if (!tag || tag === 'html' || tag === 'head' || tag === 'body' || tag === 'meta' || tag === 'title') {
            return false;
        }

        // 2a. Extension protocol URLs (chrome-extension://, moz-extension://, etc.)
        const proto = hasExtensionProtocolAttr(el);
        if (proto) {
            recordThreat('extension_resource_blocked', 'Brauzer kengaytmasi resursi bloklandi (' + proto + ' <' + tag + '>)', el);
            return true;
        }

        // 2b. Custom Web Components (<foo-bar>) — ExamGuard uses zero custom elements
        if (tag.indexOf('-') !== -1) {
            recordThreat('custom_element_blocked', 'Begona kengaytma komponenti olib tashlandi (<' + tag + '>)', el);
            return true;
        }

        // 2c. Open Shadow Root attached prior to script execution (pre-activated at document_start)
        if (el.shadowRoot) {
            recordThreat('shadow_root_quarantined', 'Oldindan faollashtirilgan Shadow DOM kengaytmasi zararsizlantirildi (<' + tag + '>)', el);
            return true;
        }

        // 2d. Any untrusted <iframe>, <embed>, or <object> (ExamGuard embeds zero iframes)
        if ((tag === 'iframe' || tag === 'embed' || tag === 'object') && !el.hasAttribute('data-eg-trusted')) {
            recordThreat('iframe_blocked', 'Ruxsatsiz tashqi kengaytma oynasi (iframe) bloklandi', el);
            return true;
        }

        // 2e. Known cheating / AI / translator / userscript ID & Class tokens
        const idStr = String(el.id || '');
        const clsStr = typeof el.className === 'string' ? el.className : '';
        if ((idStr && SUSPICIOUS_TOKEN_RE.test(idStr)) || (clsStr && SUSPICIOUS_TOKEN_RE.test(clsStr))) {
            if (!el.closest || !el.closest('#cameraPreviewBox')) {
                const mArr = idStr.match(SUSPICIOUS_TOKEN_RE) || clsStr.match(SUSPICIOUS_TOKEN_RE);
                const matchName = (mArr && mArr[1]) ? mArr[1] : tag;
                recordThreat('signature_blocked', 'Shubhali kengaytma interfeysi bloklandi (' + matchName + ')', el);
                return true;
            }
        }

        // 2f. Foreign root overlays injected directly onto <html> or <body> outside ExamGuard's own containers:
        // Silently quarantine all untrusted root portals so unknown overlays cannot render; flag visible fixed overlays as threats
        if (el.parentElement === document.documentElement && tag !== 'head' && tag !== 'body') {
            recordThreat('foreign_root_blocked', 'Sahifa ildiziga kiritilgan begona kengaytma qatlami bloklandi (<' + tag + '>)', el);
            return true;
        }
        if (document.body && el.parentElement === document.body) {
            if (tag !== 'script' && tag !== 'style' && tag !== 'noscript' && tag !== 'link' && !isTrustedExamGuardNode(el)) {
                let isFloatingWidget = false;
                try {
                    const cs = window.getComputedStyle(el);
                    const zIdx = parseInt(cs.zIndex, 10) || 0;
                    if ((cs.position === 'fixed' || cs.position === 'absolute') && zIdx >= 999) {
                        isFloatingWidget = true;
                    }
                } catch (e) {}
                quarantineElement(el);
                if (isFloatingWidget) {
                    recordThreat('foreign_portal_blocked', 'Tashqi suzuvchi kengaytma paneli bloklandi (<' + tag + '>)', null);
                    return true;
                }
            }
        }

        return false;
    }

    function sweepDOMAndGlobals() {
        let foundInSweep = false;

        // Check known selector signatures
        for (let i = 0; i < KNOWN_EXTENSION_SELECTORS.length; i++) {
            const sel = KNOWN_EXTENSION_SELECTORS[i];
            try {
                const matches = document.querySelectorAll(sel);
                for (let j = 0; j < matches.length; j++) {
                    const m = matches[j];
                    if (m && (!m.closest || !m.closest('#cameraPreviewBox'))) {
                        recordThreat('selector_blocked', 'Faol kengaytma elementi zararsizlantirildi (' + sel + ')', m);
                        foundInSweep = true;
                    }
                }
            } catch (e) {}
        }

        // Sweep all elements for extension protocols, custom elements, iframes, or pre-activated shadow roots
        try {
            const all = document.querySelectorAll('*');
            for (let k = 0; k < all.length; k++) {
                if (inspectElement(all[k])) {
                    foundInSweep = true;
                }
            }
        } catch (e) {}

        // Check injected window globals (Tampermonkey, AI helpers, Grammarly, etc.)
        for (let g = 0; g < KNOWN_WINDOW_GLOBALS.length; g++) {
            const gName = KNOWN_WINDOW_GLOBALS[g];
            try {
                if (window[gName] !== undefined && window[gName] !== null) {
                    try { window[gName] = null; } catch (e) {}
                    recordThreat('global_blocked', 'Brauzerda faol kengaytma skripti aniqlandi va to‘xtatildi (' + gName + ')', null);
                    foundInSweep = true;
                }
            } catch (e) {}
        }

        // Strip translation attributes injected onto <html> by Google/Immersive Translate extensions
        try {
            const htmlEl = document.documentElement;
            if (htmlEl) {
                const htmlCls = String(htmlEl.className || '');
                if (/translated-(ltr|rtl)/i.test(htmlCls) || htmlEl.hasAttribute('data-immersive-translate-walked')) {
                    htmlEl.className = htmlCls.replace(/translated-(ltr|rtl)/gi, '').trim();
                    htmlEl.removeAttribute('data-immersive-translate-walked');
                    recordThreat('translator_blocked', 'Avtomatik tarjimon kengaytmasi faoliyati bloklandi', null);
                    foundInSweep = true;
                }
            }
        } catch (e) {}

        return foundInSweep;
    }

    function installAntiScrapingGuards() {
        // Prevent browser & extension auto-translation of exam content
        try {
            if (document.documentElement) {
                document.documentElement.setAttribute('translate', 'no');
                document.documentElement.classList.add('notranslate');
            }
        } catch (e) {}

        // Scrub text selection inside exam workspace so "highlight-to-ask-AI" extensions read empty strings
        document.addEventListener('selectionchange', function () {
            if (state.mode !== 'exam') return;
            try {
                const active = document.activeElement;
                if (active && (active.tagName === 'INPUT' || active.tagName === 'TEXTAREA')) return;
                const sel = window.getSelection ? window.getSelection() : null;
                if (sel && sel.rangeCount > 0 && String(sel.toString()).trim().length > 0) {
                    sel.removeAllRanges();
                }
            } catch (e) {}
        }, true);

        // Block suspicious extension postMessage bridges
        window.addEventListener('message', function (ev) {
            try {
                const origin = String(ev.origin || '').toLowerCase();
                for (let p = 0; p < EXTENSION_PROTOCOLS.length; p++) {
                    if (origin.indexOf(EXTENSION_PROTOCOLS[p]) === 0) {
                        ev.stopImmediatePropagation();
                        recordThreat('extension_message_blocked', 'Kengaytma xabar almashinuvi (postMessage) bloklandi', null);
                        return;
                    }
                }
            } catch (e) {}
        }, true);
    }

    function startObserver() {
        if (state.observer) return;
        try {
            state.observer = new MutationObserver(function (mutations) {
                for (let i = 0; i < mutations.length; i++) {
                    const m = mutations[i];
                    if (m.type === 'childList' && m.addedNodes) {
                        for (let j = 0; j < m.addedNodes.length; j++) {
                            const node = m.addedNodes[j];
                            if (node && node.nodeType === 1) {
                                inspectElement(node);
                                if (node.querySelectorAll) {
                                    const children = node.querySelectorAll('*');
                                    for (let c = 0; c < children.length; c++) {
                                        inspectElement(children[c]);
                                    }
                                }
                            }
                        }
                    } else if (m.type === 'attributes' && m.target && m.target.nodeType === 1) {
                        if (m.target === document.documentElement) {
                            const cls = String(m.target.className || '');
                            if (/translated-(ltr|rtl)/i.test(cls) || m.target.hasAttribute('data-immersive-translate-walked')) {
                                sweepDOMAndGlobals();
                            }
                        } else {
                            const proto = hasExtensionProtocolAttr(m.target);
                            if (proto) inspectElement(m.target);
                        }
                    }
                }
            });
            state.observer.observe(document.documentElement, {
                childList: true,
                subtree: true,
                attributes: true,
                attributeFilter: ['src', 'href', 'style', 'class', 'data-extension-id', 'data-immersive-translate-walked']
            });
        } catch (e) {}
    }

    function init(options) {
        const opts = options || {};
        if (opts.mode) state.mode = opts.mode;
        if (typeof opts.onThreat === 'function') {
            state.listeners.push(opts.onThreat);
        }
        installAntiScrapingGuards();
        startObserver();
        // Immediate t=0 sweep to catch extensions activated BEFORE entering the page
        sweepDOMAndGlobals();
        if (state.sweepTimer) clearInterval(state.sweepTimer);
        state.sweepTimer = setInterval(sweepDOMAndGlobals, 2000);
        return state;
    }

    function recheckClean() {
        state.activeThreats = [];
        const stillDirty = sweepDOMAndGlobals();
        return !stillDirty && state.activeThreats.length === 0;
    }

    // Install observer as early as possible (even before init() is called in body)
    startObserver();

    window.ExamGuardExtensionShield = {
        init: init,
        sweep: sweepDOMAndGlobals,
        recheckClean: recheckClean,
        quarantineElement: quarantineElement,
        getState: function () { return state; }
    };
})();
