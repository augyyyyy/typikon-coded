/**
 * CANTOR DASHBOARD — THIN DECLARATIVE RESOLVED-DAY-AST VIEW SHELL
 *
 * Renders server-computed ResolvedDayAST payloads via declarative DOM primitives
 * (document.createElement, textContent, classList, setAttribute, replaceChildren).
 */

document.addEventListener("DOMContentLoaded", () => {
    /* ==========================================================================
       DECLARATIVE DOM BUILDER HELPERS
       ========================================================================== */
    function createEl(tag, opts, ...children) {
        const node = document.createElement(tag);
        if (opts) {
            if (opts.className) node.className = opts.className;
            if (opts.id) node.id = opts.id;
            if (opts.title) node.title = opts.title;
            if (opts.value !== undefined) node.value = opts.value;
            if (opts.type) node.type = opts.type;
            if (opts.open) node.open = true;
            if (opts.text !== undefined && opts.text !== null) {
                node.textContent = String(opts.text);
            }
            if (opts.style) {
                Object.entries(opts.style).forEach(([k, v]) => {
                    node.style[k] = v;
                });
            }
            if (opts.attrs) {
                Object.entries(opts.attrs).forEach(([k, v]) => {
                    if (v !== undefined && v !== null) {
                        node.setAttribute(k, String(v));
                    }
                });
            }
        }
        children.forEach(child => {
            if (child === null || child === undefined || child === false) return;
            if (typeof child === "string" || typeof child === "number") {
                node.appendChild(document.createTextNode(String(child)));
            } else if (Array.isArray(child)) {
                child.forEach(nested => {
                    if (nested !== null && nested !== undefined && nested !== false) {
                        node.appendChild(
                            typeof nested === "string" || typeof nested === "number"
                                ? document.createTextNode(String(nested))
                                : nested
                        );
                    }
                });
            } else {
                node.appendChild(child);
            }
        });
        return node;
    }

    function setChildren(parent, ...children) {
        if (!parent) return;
        const nodes = [];
        children.forEach(child => {
            if (child === null || child === undefined || child === false) return;
            if (Array.isArray(child)) {
                child.forEach(nested => {
                    if (nested !== null && nested !== undefined && nested !== false) {
                        nodes.push(
                            typeof nested === "string" || typeof nested === "number"
                                ? document.createTextNode(String(nested))
                                : nested
                        );
                    }
                });
            } else if (typeof child === "string" || typeof child === "number") {
                nodes.push(document.createTextNode(String(child)));
            } else {
                nodes.push(child);
            }
        });
        parent.replaceChildren(...nodes);
    }

    function renderPlaceholder(parent, message, styleObj) {
        if (!parent) return;
        setChildren(parent, createEl("p", { className: "placeholder-text", text: message, style: styleObj }));
    }

    /* ==========================================================================
       DECLARATIVE RESOLVED-DAY-AST SPAN & BLOCK RENDERERS
       ========================================================================== */
    function renderAstSpans(spans) {
        const frag = document.createDocumentFragment();
        if (!Array.isArray(spans)) return frag;

        spans.forEach(span => {
            if (!span) return;
            const t = span.type;
            if (t === "text") {
                frag.appendChild(document.createTextNode(span.text || ""));
            } else if (t === "rubric") {
                const elSpan = createEl("span", { className: "rubric" });
                if (Array.isArray(span.spans) && span.spans.length > 0) {
                    elSpan.appendChild(renderAstSpans(span.spans));
                } else {
                    elSpan.textContent = span.text || "";
                }
                frag.appendChild(elSpan);
            } else if (t === "sung_text") {
                frag.appendChild(createEl("span", { className: "sung-text", text: span.text || "" }));
            } else if (t === "actor") {
                frag.appendChild(createEl("span", { className: "actor", text: span.text || "" }));
            } else if (t === "provenance_pill") {
                frag.appendChild(createEl("span", { className: "provenance-pill", text: span.text || "" }));
            } else if (t === "corpus_gap") {
                const label = span.text || `[${span.kind || "TYPED_CORPUS_GAP"}: ${span.key || ""}]`;
                const gapTip = span.key ? `Corpus gap (${span.kind || "TYPED_CORPUS_GAP"}): ${span.key}` : label;
                frag.appendChild(createEl("span", {
                    className: "badge-corpus-gap",
                    title: gapTip,
                    text: label
                }));
            } else if (t === "citation") {
                frag.appendChild(createEl("sup", {
                    className: "citation-sup",
                    title: span.title || `Source Authority: ${span.text || ""}`,
                    text: span.text || ""
                }));
            } else if (t === "strong") {
                frag.appendChild(createEl("strong", { text: span.text || "" }));
            } else if (t === "em") {
                frag.appendChild(createEl("em", { text: span.text || "" }));
            } else if (t === "br") {
                frag.appendChild(document.createElement("br"));
            } else if (t === "cross_icon") {
                frag.appendChild(createEl("span", {
                    className: "cross-icon",
                    style: { fontSize: "inherit" },
                    text: span.text || "✚"
                }));
            } else if (span.text) {
                frag.appendChild(document.createTextNode(String(span.text)));
            }
        });

        return frag;
    }

    function renderAstBlocks(blocks, opts = {}) {
        const frag = document.createDocumentFragment();
        if (!Array.isArray(blocks)) return frag;

        let allowDropCap = opts.dropCap === true;

        blocks.forEach(block => {
            if (!block) return;
            const bType = block.type;

            if (bType === "hr") {
                frag.appendChild(document.createElement("hr"));
            } else if (bType === "title_large") {
                const div = createEl("div", { className: "title-large" });
                if (Array.isArray(block.spans) && block.spans.length > 0) {
                    div.appendChild(renderAstSpans(block.spans));
                } else {
                    div.textContent = block.text || "";
                }
                frag.appendChild(div);
                if (opts.dropCap) allowDropCap = true;
            } else if (bType === "title_medium") {
                const div = createEl("div", { className: "title-medium" });
                if (Array.isArray(block.spans) && block.spans.length > 0) {
                    div.appendChild(renderAstSpans(block.spans));
                } else {
                    div.textContent = block.text || "";
                }
                frag.appendChild(div);
            } else if (bType === "heading") {
                const lvl = Math.min(3, Math.max(1, parseInt(block.level, 10) || 3));
                const h = createEl(`h${lvl}`);
                if (Array.isArray(block.spans) && block.spans.length > 0) {
                    h.appendChild(renderAstSpans(block.spans));
                } else {
                    h.textContent = block.text || "";
                }
                frag.appendChild(h);
            } else if (bType === "readings_group") {
                const rg = createEl("div", { className: "readings-group" });
                (block.items || []).forEach(item => {
                    rg.appendChild(createEl("span", { className: "readings-label", text: item.label || "" }));
                    rg.appendChild(document.createTextNode(" "));
                    rg.appendChild(createEl("span", { className: "readings-value", text: item.value || "" }));
                });
                frag.appendChild(rg);
            } else if (bType === "verse") {
                const bq = createEl("blockquote", { className: "verse" });
                bq.appendChild(renderAstSpans(block.spans));
                frag.appendChild(bq);
            } else if (bType === "alert") {
                const alertEl = createEl("div", { className: "markdown-alert" },
                    createEl("div", { className: "markdown-alert-title", text: `✦ ${block.title || "Note"}` }),
                    createEl("p", null,
                        createEl("strong", { text: block.label || "Rubric" }),
                        ": ",
                        renderAstSpans(block.spans)
                    )
                );
                frag.appendChild(alertEl);
            } else if (bType === "synodal_callout") {
                const badgeClass = block.badge_class || "badge-synodal-alt";
                const callout = createEl("div", { className: "synodal-callout" },
                    createEl("div", { className: "synodal-callout-header" },
                        createEl("span", { className: "synodal-callout-icon", text: "💡" }),
                        createEl("span", { className: "synodal-callout-title" },
                            "Dolnytsky Note ",
                            createEl("sup", { className: "citation-sup", text: `[^${block.number || ""}]` })
                        ),
                        createEl("span", {
                            className: `badge-footnote-category ${badgeClass}`,
                            text: block.category || ""
                        })
                    ),
                    createEl("div", { className: "synodal-callout-body" }, renderAstSpans(block.spans))
                );
                frag.appendChild(callout);
            } else if (bType === "synodal_footnote_item") {
                const badgeClass = block.badge_class || "badge-synodal-alt";
                const fnItem = createEl("div", { className: "synodal-footnote-item" },
                    createEl("div", { className: "footnote-item-header" },
                        createEl("span", { className: "footnote-item-num", text: `[^${block.number || ""}]` }),
                        createEl("span", {
                            className: `badge-footnote-category ${badgeClass}`,
                            text: block.category || ""
                        }),
                        createEl("span", { className: "footnote-item-part", text: block.part || "" })
                    ),
                    createEl("div", { className: "footnote-item-text" }, renderAstSpans(block.spans))
                );
                frag.appendChild(fnItem);
            } else if (bType === "table") {
                const theadRow = createEl("tr");
                (block.headers || []).forEach(cellSpans => {
                    theadRow.appendChild(createEl("th", null, renderAstSpans(cellSpans)));
                });
                const tbody = createEl("tbody");
                (block.rows || []).forEach(rowCells => {
                    const tr = createEl("tr");
                    rowCells.forEach(cellSpans => {
                        tr.appendChild(createEl("td", null, renderAstSpans(cellSpans)));
                    });
                    tbody.appendChild(tr);
                });
                frag.appendChild(createEl("table", null,
                    createEl("thead", null, theadRow),
                    tbody
                ));
            } else if (bType === "list") {
                const ul = createEl("ul");
                (block.items || []).forEach(itemSpans => {
                    ul.appendChild(createEl("li", null, renderAstSpans(itemSpans)));
                });
                frag.appendChild(ul);
            } else if (bType === "blockquote") {
                frag.appendChild(createEl("blockquote", null, renderAstSpans(block.spans)));
            } else if (bType === "corpus_gap") {
                const label = block.badge || block.text || `[${block.kind || "TYPED_CORPUS_GAP"}: ${block.key || ""}]`;
                frag.appendChild(createEl("div", { className: "corpus-gap-block" },
                    createEl("span", {
                        className: "badge-corpus-gap",
                        title: block.key ? `Corpus gap (${block.kind || "TYPED_CORPUS_GAP"}): ${block.key}` : label,
                        text: label
                    })
                ));
            } else if (bType === "rubric") {
                const isCantorial = block.variant === "cantorial-directive";
                const tag = isCantorial ? "p" : "span";
                const cls = isCantorial ? "rubric cantorial-directive" : "rubric";
                const rubNode = createEl(tag, { className: cls });
                if (Array.isArray(block.spans) && block.spans.length > 0) {
                    rubNode.appendChild(renderAstSpans(block.spans));
                } else {
                    rubNode.textContent = block.text || "";
                }
                frag.appendChild(rubNode);
            } else if (bType === "sung_text") {
                frag.appendChild(createEl("span", { className: "sung-text", text: block.text || "" }));
            } else if (bType === "paragraph") {
                const spans = Array.isArray(block.spans) ? block.spans : [];
                const firstSpan = spans[0];
                const firstText = firstSpan && firstSpan.type === "text" ? String(firstSpan.text || "") : "";
                const startsActor = firstSpan && firstSpan.type === "actor";
                const isMetaLine = firstText.startsWith("DATE:") || firstText.startsWith("FEAST:") || firstText.startsWith("NOTE:") || firstText.startsWith("[");
                const useDropCap = allowDropCap && !startsActor && !isMetaLine && firstText.trim().length > 0;
                const p = createEl("p", useDropCap ? { className: "drop-cap" } : null);
                p.appendChild(renderAstSpans(spans));
                frag.appendChild(p);
                if (useDropCap) {
                    allowDropCap = false;
                }
            }
        });

        return frag;
    }

    /* ==========================================================================
       GLOBAL APPLICATION STATE
       ========================================================================== */
    const state = {
        activeTab: "calendar",
        selectedDate: new Date().toISOString().split("T")[0],
        selectedBookFilename: "",
        selectedKey: "",
        booksData: [],
        keyToFileMap: {},
        linterReport: null,
        activeLinterFile: "",
        currentBookletText: "",
        currentDigestText: "",
        currentAst: null,
        currentAstSections: [],
        currentBookletSections: [],
        groupedBookletSections: {},
        currentRawKeyData: null,
        currentCleanKeyData: null,
        // Overrides settings state
        paschalion: localStorage.getItem("cantor-opt-paschalion") || "gregorian",
        calendarRegime: localStorage.getItem("cantor-opt-calendar-regime") || "typikon_2010",
        version: (() => {
            const v = localStorage.getItem("cantor-opt-version") || "royal_doors";
            return (v === "lviv" || v === "stamford_2014" || v === "stamford") ? "royal_doors" : v;
        })(),
        splitRecensions: localStorage.getItem("cantor-opt-split-recension") === "true",
        ordinariesRecension: (() => {
            const v = localStorage.getItem("cantor-opt-ordinaries-recension") || "royal_doors";
            return (v === "stamford_2014" || v === "stamford") ? "royal_doors" : v;
        })(),
        propersRecension: (() => {
            const v = localStorage.getItem("cantor-opt-propers-recension") || "royal_doors";
            return (v === "stamford_2014" || v === "stamford") ? "royal_doors" : v;
        })(),
        strictCorpusMode: localStorage.getItem("cantor-opt-strict-corpus") === "true",
        calendarSource: localStorage.getItem("cantor-opt-calendar-source") || "default",
        templeFeast: localStorage.getItem("cantor-opt-temple-feast") || "",
        digestMode: localStorage.getItem("cantor-opt-digest-mode") || "full",
        devMode: localStorage.getItem("cantor-opt-dev-mode") === "true",
        includeCeremonial: localStorage.getItem("cantor-opt-include-ceremonial") === "true",
        // Parish Customizer State
        templeName: localStorage.getItem("cantor-opt-temple-name") || "St. Nicholas",
        templeType: localStorage.getItem("cantor-opt-temple-type") || "saint",
        eparchyPreset: localStorage.getItem("cantor-opt-eparchy-preset") || "stamford",
        popeName: localStorage.getItem("cantor-inp-pope-name") || "Francis",
        popeSedeVacante: localStorage.getItem("cantor-chk-sede-pope") === "true",
        patriarchName: localStorage.getItem("cantor-inp-patriarch-name") || "Sviatoslav",
        patriarchSedeVacante: localStorage.getItem("cantor-chk-sede-patriarch") === "true",
        metropolitanName: localStorage.getItem("cantor-inp-metro-name") || "Borys",
        metropolitanSedeVacante: localStorage.getItem("cantor-chk-sede-metro") === "true",
        bishopName: localStorage.getItem("cantor-inp-bishop-name") || "Paul",
        bishopSedeVacante: localStorage.getItem("cantor-chk-sede-bishop") === "true",
        // Profiles state
        profiles: JSON.parse(localStorage.getItem("cantor-profiles") || "{}"),
        activeProfile: localStorage.getItem("cantor-active-profile") || "default",
        // Collapsible reference panel state
        referenceOpen: localStorage.getItem("cantor-reference-open") !== "false",
        // Roadmap state
        roadmapData: null,
        activeFeastDayIndex: null
    };

    // DOM Elements Cache
    const el = {
        // Navigation
        navBtns: document.querySelectorAll(".nav-btn"),
        tabPanels: document.querySelectorAll(".tab-panel"),
        themeToggleBtn: document.getElementById("theme-toggle-btn"),

        // Tab 1: Calendar
        liturgicalDateInput: document.getElementById("liturgical-date-input"),
        resolveDateBtn: document.getElementById("resolve-date-btn"),
        quickBtns: document.querySelectorAll(".quick-btn"),
        contextSpinner: document.getElementById("context-spinner"),
        contextContent: document.getElementById("context-content"),
        traceContent: document.getElementById("trace-content"),
        docTabBtns: document.querySelectorAll(".doc-tab-btn"),
        docPanels: document.querySelectorAll(".doc-panel"),
        bookletContent: document.getElementById("booklet-content"),
        bookletServiceSelect: document.getElementById("booklet-service-select"),
        calendarRegimeSelect: document.getElementById("calendar-regime-select"),
        bookletRecensionSelect: document.getElementById("booklet-recension-select"),
        chkSplitRecension: document.getElementById("chk-split-recension"),
        splitRecensionControls: document.getElementById("split-recension-controls"),
        bookletOrdinariesSelect: document.getElementById("booklet-ordinaries-select"),
        bookletPropersSelect: document.getElementById("booklet-propers-select"),
        chkStrictCorpus: document.getElementById("chk-strict-corpus"),
        stamfordDeprecationBadge: document.getElementById("stamford-deprecation-badge"),
        cardFocusModal: document.getElementById("card-focus-modal"),
        focusModalTitle: document.getElementById("focus-modal-title"),
        focusModalIcon: document.getElementById("focus-modal-icon"),
        focusModalBadge: document.getElementById("focus-modal-badge"),
        focusModalContent: document.getElementById("focus-modal-content"),
        modalCloseBtn: document.getElementById("modal-close-btn"),
        modalCopyBtn: document.getElementById("modal-copy-btn"),
        modalPrintBtn: document.getElementById("modal-print-btn"),
        modalFontDec: document.getElementById("modal-font-dec"),
        modalFontReset: document.getElementById("modal-font-reset"),
        modalFontInc: document.getElementById("modal-font-inc"),
        serviceDigestSelect: document.getElementById("service-digest-select"),
        serviceDigestContent: document.getElementById("service-digest-content"),
        printBookletBtn: document.getElementById("print-booklet-btn"),
        copyBtns: document.querySelectorAll(".copy-btn"),
        btnToggleReference: document.getElementById("btn-toggle-reference"),
        btnCloseReference: document.getElementById("btn-close-reference"),

        // Tab 2: Book Browser
        bookSelect: document.getElementById("book-select"),
        keySearchInput: document.getElementById("key-search-input"),
        keyCount: document.getElementById("key-count"),
        keyList: document.getElementById("key-list"),
        viewerBookBadge: document.getElementById("viewer-book-badge"),
        viewerKeyId: document.getElementById("viewer-key-id"),
        copyRawBtn: document.getElementById("copy-raw-btn"),
        copyCleanBtn: document.getElementById("copy-clean-btn"),
        diffOriginalContent: document.getElementById("diff-original-content"),
        diffStandardizedContent: document.getElementById("diff-standardized-content"),

        // Tab 3: Linter
        statTotal: document.getElementById("stat-total").querySelector(".stat-num"),
        statTerminology: document.getElementById("stat-terminology").querySelector(".stat-num"),
        statPronoun: document.getElementById("stat-pronoun").querySelector(".stat-num"),
        statHieratic: document.getElementById("stat-hieratic").querySelector(".stat-num"),
        linterFileList: document.getElementById("linter-file-list"),
        linterIssueDetails: document.getElementById("linter-issue-details"),

        // Toast
        toast: document.getElementById("toast")
    };

    const API_BASE = "";
    el.liturgicalDateInput.value = state.selectedDate;

    /* ==========================================================================
       THEMING SYSTEM
       ========================================================================== */
    function renderThemeButton(isDark) {
        const mobileThemeBtn = document.getElementById("mobile-theme-toggle-btn");
        if (el.themeToggleBtn) {
            setChildren(
                el.themeToggleBtn,
                createEl("span", { className: "toggle-icon", text: isDark ? "☀️" : "🌙" }),
                isDark ? " Light Mode" : " Dark Mode"
            );
        }
        if (mobileThemeBtn) {
            mobileThemeBtn.textContent = isDark ? "☀️" : "🌙";
        }
    }

    function initTheme() {
        const savedTheme = localStorage.getItem("cantor-dashboard-theme");
        const isDark = savedTheme === "dark";
        document.body.classList.toggle("dark-theme", isDark);
        document.body.classList.toggle("light-theme", !isDark);
        renderThemeButton(isDark);
    }

    function toggleTheme() {
        const isDark = !document.body.classList.contains("dark-theme");
        document.body.classList.toggle("dark-theme", isDark);
        document.body.classList.toggle("light-theme", !isDark);
        renderThemeButton(isDark);
        localStorage.setItem("cantor-dashboard-theme", isDark ? "dark" : "light");
    }

    if (el.themeToggleBtn) {
        el.themeToggleBtn.addEventListener("click", toggleTheme);
    }
    const mobileThemeToggle = document.getElementById("mobile-theme-toggle-btn");
    if (mobileThemeToggle) {
        mobileThemeToggle.addEventListener("click", toggleTheme);
    }

    /* ==========================================================================
       TAB NAVIGATION & MOBILE NAVIGATION
       ========================================================================== */
    function switchTab(tabId) {
        state.activeTab = tabId.replace("tab-", "");

        el.navBtns.forEach(btn => {
            btn.classList.toggle("active", btn.getAttribute("data-target") === tabId);
        });

        document.querySelectorAll(".mobile-nav-btn").forEach(btn => {
            btn.classList.toggle("active", btn.getAttribute("data-target") === tabId);
        });

        el.tabPanels.forEach(panel => {
            panel.classList.toggle("active", panel.id === tabId);
        });

        if (state.activeTab === "browser" && state.booksData.length === 0) {
            loadBooks();
        } else if (state.activeTab === "linter" && !state.linterReport) {
            loadLinterReport();
        } else if (state.activeTab === "roadmap") {
            loadRoadmapData();
        }
    }

    el.navBtns.forEach(btn => {
        btn.addEventListener("click", () => {
            switchTab(btn.getAttribute("data-target"));
        });
    });

    document.querySelectorAll(".mobile-nav-btn").forEach(btn => {
        btn.addEventListener("click", () => {
            switchTab(btn.getAttribute("data-target"));
        });
    });

    el.docTabBtns.forEach(btn => {
        btn.addEventListener("click", () => {
            const targetId = btn.getAttribute("data-doc-target");
            el.docTabBtns.forEach(b => b.classList.remove("active"));
            btn.classList.add("active");
            el.docPanels.forEach(panel => {
                panel.classList.toggle("active", panel.id === targetId);
            });
        });
    });

    /* ==========================================================================
       NOTIFICATION TOAST & CLIPBOARD HELPERS
       ========================================================================== */
    let toastTimeout;
    function showToast(message) {
        el.toast.textContent = message;
        el.toast.classList.remove("hidden");
        clearTimeout(toastTimeout);
        toastTimeout = setTimeout(() => {
            el.toast.classList.add("hidden");
        }, 2000);
    }

    function copyTextToClipboard(text, successMessage = "Copied to clipboard!") {
        if (!text) return;
        navigator.clipboard.writeText(text).then(() => {
            showToast(successMessage);
        }).catch(err => {
            console.error("Clipboard copy failed: ", err);
            showToast("Failed to copy text.");
        });
    }

    function filterAstSectionsByOffice(sections, selectedOffice) {
        if (!Array.isArray(sections) || sections.length === 0) return [];
        if (selectedOffice === "all") return sections;

        const exactMatches = sections.filter(sec => sec.title === selectedOffice);
        if (exactMatches.length > 0) return exactMatches;

        return sections.filter(sec => {
            const g = sec.generic_name || sec.title || "";
            if (g === selectedOffice) return true;
            if (selectedOffice === "Hours" && g.includes("Hour")) return true;
            if ((selectedOffice === "Vespers" || selectedOffice === "Divine Liturgy") && g === "Vesperal Liturgy") {
                return true;
            }
            return false;
        });
    }

    function getBookletCardCopyText(serviceKey) {
        if (serviceKey === "All Services") {
            return state.currentBookletText || "";
        }
        const secs = state.groupedBookletSections[serviceKey] || [];
        return secs
            .map(sec => (sec.title && sec.title !== "Booklet Header" ? `--- ${sec.title} ---\n\n${sec.raw_text || ""}` : (sec.raw_text || "")))
            .filter(Boolean)
            .join("\n\n")
            .trim();
    }

    el.copyBtns.forEach(btn => {
        btn.addEventListener("click", () => {
            const sourceId = btn.getAttribute("data-clipboard-source");
            if (sourceId === "booklet-content") {
                copyTextToClipboard(state.currentBookletText, "Booklet text copied!");
            } else if (sourceId === "service-digest-content" || sourceId === "digest-content") {
                const selectedService = el.serviceDigestSelect ? el.serviceDigestSelect.value : "all";
                if (selectedService === "all") {
                    copyTextToClipboard(state.currentDigestText, "Full Digest copied!");
                } else {
                    const matched = filterAstSectionsByOffice(state.currentAstSections, selectedService);
                    if (matched.length > 0) {
                        const combined = matched
                            .map(sec => `## ${sec.title}\n\n${sec.raw_text || ""}`)
                            .join("\n\n")
                            .trim();
                        copyTextToClipboard(combined, `${selectedService} text copied!`);
                    } else {
                        showToast(`No text found for ${selectedService}`);
                    }
                }
            }
        });
    });

    if (el.serviceDigestSelect) {
        el.serviceDigestSelect.addEventListener("change", () => {
            renderServiceDigestContent();
        });
    }

    if (el.bookletServiceSelect) {
        el.bookletServiceSelect.addEventListener("change", () => {
            const selected = el.bookletServiceSelect.value;
            el.bookletContent.querySelectorAll(".service-card").forEach(card => {
                const key = card.getAttribute("data-service-key");
                card.style.display = (selected === "all" || selected === key) ? "" : "none";
            });
        });
    }

    if (el.modalCloseBtn) {
        el.modalCloseBtn.addEventListener("click", closeServiceFocusModal);
    }
    if (el.cardFocusModal) {
        el.cardFocusModal.addEventListener("click", (e) => {
            if (e.target === el.cardFocusModal) {
                closeServiceFocusModal();
            }
        });
    }
    document.addEventListener("keydown", (e) => {
        if (e.key === "Escape" && el.cardFocusModal && !el.cardFocusModal.classList.contains("hidden")) {
            closeServiceFocusModal();
        }
    });

    if (el.modalCopyBtn) {
        el.modalCopyBtn.addEventListener("click", () => {
            if (state.currentFocusService) {
                const text = getBookletCardCopyText(state.currentFocusService);
                if (text) {
                    copyTextToClipboard(text, `${state.currentFocusService} text copied!`);
                }
            }
        });
    }
    if (el.modalPrintBtn) {
        el.modalPrintBtn.addEventListener("click", () => {
            window.print();
        });
    }
    if (el.printBookletBtn) {
        el.printBookletBtn.addEventListener("click", () => {
            window.print();
        });
    }

    /* ==========================================================================
       DATE RESOLVER PANEL & CENTER PANEL RECENSION HOT-SWAP
       ========================================================================== */
    function buildParishProfilePayload() {
        return {
            profile_id: state.activeProfile,
            name: state.activeProfile,
            temple: {
                name: state.templeName || "St. Nicholas",
                type: state.templeType || "saint",
                feast_month: (state.templeFeast && state.templeFeast.length === 5) ? parseInt(state.templeFeast.split("-")[0], 10) : null,
                feast_day: (state.templeFeast && state.templeFeast.length === 5) ? parseInt(state.templeFeast.split("-")[1], 10) : null
            },
            hierarchy: {
                pope_name: state.popeName || "Francis",
                pope_sede_vacante: state.popeSedeVacante === true,
                patriarch_title: "Major Archbishop",
                patriarch_name: state.patriarchName || "Sviatoslav",
                patriarch_sede_vacante: state.patriarchSedeVacante === true,
                metropolitan_name: state.metropolitanName || "",
                metropolitan_sede_vacante: state.metropolitanSedeVacante === true,
                bishop_name: state.bishopName || "",
                bishop_sede_vacante: state.bishopSedeVacante === true
            }
        };
    }

    async function hotSwapBookletRecension() {
        const dateStr = state.selectedDate || el.liturgicalDateInput.value;
        if (!dateStr) return;

        if (el.bookletContent) {
            el.bookletContent.classList.add("booklet-hotswapping");
        }

        try {
            const profilePayload = buildParishProfilePayload();
            const paramsObj = {
                date: dateStr,
                paschalion: state.paschalion,
                calendar_regime: state.calendarRegime,
                version: state.version,
                strict_corpus_mode: String(state.strictCorpusMode === true),
                booklet_only: "true",
                calendar_source: state.calendarSource,
                temple_feast: state.templeFeast,
                temple_patron: state.templeName || "St. Nicholas",
                temple_type: state.templeType || "saint",
                include_ceremonial: state.includeCeremonial,
                parish_profile: JSON.stringify(profilePayload)
            };
            if (state.splitRecensions) {
                paramsObj.ordinaries_recension = state.ordinariesRecension || state.version;
                paramsObj.propers_recension = state.propersRecension || state.version;
            }
            const params = new URLSearchParams(paramsObj);
            const response = await fetch(`${API_BASE}/api/resolve?${params.toString()}`);
            if (!response.ok) {
                throw new Error(`HTTP error! status: ${response.status}`);
            }
            const data = await response.json();
            if (data.error) {
                showToast(`Recension error: ${data.error}`);
                return;
            }

            state.currentBookletText = data.booklet || "";
            state.currentBookletSections = Array.isArray(data.booklet_sections) ? data.booklet_sections : [];
            updateStamfordDeprecationBadge(data.recension_meta);
            renderBookletGrid();

            if (el.cardFocusModal && !el.cardFocusModal.classList.contains("hidden") && state.currentFocusService) {
                openServiceFocusModal(state.currentFocusService);
            }
        } catch (err) {
            console.error("Error hot-swapping booklet recension: ", err);
            showToast("Failed to hot-swap booklet recension.");
        } finally {
            if (el.bookletContent) {
                el.bookletContent.classList.remove("booklet-hotswapping");
            }
        }
    }

    async function resolveDate(dateStr) {
        state.selectedDate = dateStr;
        el.liturgicalDateInput.value = dateStr;

        el.contextSpinner.classList.remove("hidden");
        setChildren(el.contextContent);
        renderPlaceholder(el.traceContent, "Loading trace logs...");
        renderPlaceholder(el.bookletContent, "Loading Cantor booklet...");
        if (el.serviceDigestContent) {
            renderPlaceholder(el.serviceDigestContent, "Loading Service rubrics...");
        }

        try {
            const profilePayload = buildParishProfilePayload();
            const paramsObj = {
                date: dateStr,
                paschalion: state.paschalion,
                calendar_regime: state.calendarRegime,
                version: state.version,
                strict_corpus_mode: String(state.strictCorpusMode === true),
                calendar_source: state.calendarSource,
                temple_feast: state.templeFeast,
                temple_patron: state.templeName || "St. Nicholas",
                temple_type: state.templeType || "saint",
                digest_mode: state.digestMode,
                include_ceremonial: state.includeCeremonial,
                parish_profile: JSON.stringify(profilePayload)
            };
            if (state.splitRecensions) {
                paramsObj.ordinaries_recension = state.ordinariesRecension || state.version;
                paramsObj.propers_recension = state.propersRecension || state.version;
            }
            const params = new URLSearchParams(paramsObj);
            const response = await fetch(`${API_BASE}/api/resolve?${params.toString()}`);
            if (!response.ok) {
                throw new Error(`HTTP error! status: ${response.status}`);
            }
            const data = await response.json();

            if (data.error) {
                renderErrorState(data.error, data.traceback);
                return;
            }

            const ast = data.resolved_day_ast || null;
            state.currentAst = ast;
            state.currentAstSections = (ast && Array.isArray(ast.sections)) ? ast.sections : [];
            state.currentBookletSections = (ast && Array.isArray(ast.booklet_sections)) ? ast.booklet_sections : [];
            state.lastSeasonalRepertoire = data.seasonal_repertoire || null;
            state.lastContext = data.context;
            state.lastRubrics = data.rubrics;
            state.currentBookletText = data.booklet || "";
            state.currentDigestText = data.digest || "";

            renderLiturgicalContext(
                data.context,
                data.rubrics,
                data.fasting,
                data.ceremonial,
                data.seasonal_repertoire,
                ast
            );
            renderTraceLogs(data.rubrics ? data.rubrics.trace : []);
            updateStamfordDeprecationBadge(data.recension_meta);
            renderBookletGrid();
            renderServiceDigestDropdown();
            renderServiceDigestContent();
            updateReferenceLayout();
        } catch (err) {
            console.error("Error resolving date: ", err);
            renderErrorState(err.message, err.stack);
        } finally {
            el.contextSpinner.classList.add("hidden");
        }
    }

    function renderErrorState(message, traceback) {
        setChildren(
            el.contextContent,
            createEl("div", {
                style: { color: "var(--rubric-color)", fontWeight: "bold", padding: "12px 0" },
                text: "⚠ Error Resolving Date"
            }),
            createEl("p", {
                style: { fontSize: "0.85rem", lineHeight: "1.4" },
                text: message || "Unknown resolution error"
            })
        );
        setChildren(
            el.traceContent,
            createEl("div", {
                className: "trace-line warn",
                text: traceback || "Failed to communicate with local Typikon backend engine. Make sure python server is running on port 8080."
            })
        );
        renderPlaceholder(el.bookletContent, "Propers could not be resolved due to engine error.", { color: "var(--rubric-color)" });
        if (el.serviceDigestContent) {
            renderPlaceholder(el.serviceDigestContent, "Service digest generation failed.", { color: "var(--rubric-color)" });
        }
        state.currentAst = null;
        state.currentAstSections = [];
        state.currentBookletSections = [];
        renderServiceDigestDropdown();
    }

    function formatHumanDate(dateStr) {
        if (!dateStr) return "N/A";
        const parts = dateStr.split("-");
        if (parts.length !== 3) return dateStr;
        const months = [
            "January", "February", "March", "April", "May", "June",
            "July", "August", "September", "October", "November", "December"
        ];
        const days = [
            "Sunday", "Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday"
        ];
        const year = parseInt(parts[0], 10);
        const monthObj = parseInt(parts[1], 10) - 1;
        const day = parseInt(parts[2], 10);
        const d = new Date(Date.UTC(year, monthObj, day));
        return `${days[d.getUTCDay()]}, ${months[d.getUTCMonth()]} ${day}, ${year}`;
    }

    function cleanLiturgicalText(text) {
        if (!text) return "";
        const clean = String(text).trim();
        return clean.endsWith(".") ? clean.slice(0, -1) : clean;
    }

    function formatOutlines(outlines) {
        if (!outlines) return "Default";
        if (Array.isArray(outlines)) {
            return outlines.map(o => (typeof o === "string" ? o.replace(/"/g, "") : o)).join(", ");
        }
        if (typeof outlines === "string") {
            return outlines.replace(/"/g, "");
        }
        return JSON.stringify(outlines).replace(/"/g, "");
    }

    function createContextRow(label, valueContent, titleTooltip, valStyle) {
        const valSpan = createEl("span", { className: "context-val", style: valStyle });
        if (typeof valueContent === "string" || typeof valueContent === "number") {
            valSpan.textContent = String(valueContent);
        } else if (valueContent) {
            valSpan.appendChild(valueContent);
        }
        return createEl("div", { className: "context-row", title: titleTooltip },
            createEl("span", { className: "context-label", text: label }),
            valSpan
        );
    }

    function buildRankBadgeNode(ast, ctx) {
        const rb = ast && ast.rank_badge;
        if (rb && rb.code) {
            return createEl("span", {
                className: `badge-rank ${rb.css_class || "rank-minor"}`,
                title: rb.tooltip || "",
                text: rb.code
            });
        }
        const fallbackCode = (ctx && (ctx.rank_code || ctx.dolnytsky_rank_code || ctx.fixed_rank_code)) || "N/A";
        return createEl("span", {
            className: "badge-rank rank-minor",
            text: fallbackCode
        });
    }

    function buildFastingBadgeNode(fasting, ast) {
        if (!fasting) {
            return createEl("span", {
                className: "badge-fast fast-no_fast",
                title: (ast && ast.fasting_summary) || "No fasting restrictions",
                text: "No Fast"
            });
        }
        const type = fasting.type || "no_fast";
        const note = fasting.note || (ast && ast.fasting_summary) || "No fasting restrictions";
        const citation = fasting.citation || "";
        const typeLabel = type
            .replace(/_/g, " ")
            .split(" ")
            .map(w => w.charAt(0).toUpperCase() + w.slice(1))
            .join(" ");
        const titleText = citation ? `${note} (${citation})` : note;
        return createEl("span", {
            className: `badge-fast fast-${type}`,
            title: titleText,
            text: typeLabel
        });
    }

    function buildColorBadgeNode(vestment, ast) {
        if (!vestment) {
            return createEl("span", {
                className: "badge-color color-gold",
                title: (ast && ast.vestment_line) || "",
                text: "Gold"
            });
        }
        const color = vestment.color || "gold";
        const alt = vestment.alt || "";
        const citation = vestment.citation || (ast && ast.vestment_line) || "";
        let label = color
            .replace(/_/g, " ")
            .split(" ")
            .map(w => w.charAt(0).toUpperCase() + w.slice(1))
            .join(" ");
        if (alt) {
            const altLabel = alt
                .replace(/_/g, " ")
                .split(" ")
                .map(w => w.charAt(0).toUpperCase() + w.slice(1))
                .join(" ");
            label += ` / ${altLabel}`;
        }
        return createEl("span", {
            className: `badge-color color-${color}`,
            title: citation,
            text: label
        });
    }

    function buildProstrationsNode(prostrations) {
        if (!prostrations) return document.createTextNode("Allowed");
        if (prostrations.forbidden) {
            return createEl("span", {
                style: { color: "var(--text-muted)", fontSize: "0.85rem" },
                title: prostrations.reason || "",
                text: "Forbidden"
            });
        }
        return createEl("span", {
            style: { color: "var(--text-primary)", fontWeight: "500", fontSize: "0.85rem" },
            title: prostrations.reason || "",
            text: "Allowed"
        });
    }

    function getLiturgicalBookInfo(ctx) {
        return {
            triodion: ctx.triodion_book || "N/A",
            menaion: ctx.menaion_book || "N/A",
            menaionDetail: ctx.menaion_class || ctx.solemnity_class || ""
        };
    }

    function renderLiturgicalContext(ctx, rubrics, fasting, ceremonial, seasonalRepertoire, ast) {
        const nodes = [];

        // Calendar Instance
        nodes.push(createEl("div", { className: "context-section-header", text: "Calendar Instance" }));
        nodes.push(createContextRow(
            "Civil Date",
            formatHumanDate(ctx.date),
            "Standard civil calendar date (Gregorian) used to map the fixed Menaion cycle."
        ));

        const seasonVal = ctx.season || "ordinary";
        const seasonClean = seasonVal.replace("_", " ");
        nodes.push(createContextRow(
            "Liturgical Season",
            createEl("span", { className: `badge-season season-${seasonVal}`, text: seasonClean }),
            "Dolnytsky Typik Part V: Represents the seasonal periods of the liturgical year (Ordinary, Lenten, Paschal/Floral)."
        ));

        // Seasonal Katavasia Row (driven exclusively by server-side ast.katavasia_policy)
        const katPolicy = ast && ast.katavasia_policy;
        if (katPolicy && katPolicy.appointed) {
            nodes.push(createContextRow(
                "Seasonal Katavasia",
                createEl("span", {
                    className: "badge-katavasia",
                    style: { cursor: "help" },
                    title: katPolicy.tooltip || "",
                    text: katPolicy.display_label || "Seasonal Katavasia"
                }),
                "Dolnytsky Typik Part I §11 & Parts IV–V: Appointed Seasonal Katavasia for Sunday / Festal Matins."
            ));
        }

        const toneNode = (ctx.tone !== undefined && ctx.tone !== null)
            ? createEl("span", { className: "badge-tone", text: `Tone ${ctx.tone}` })
            : createEl("span", { style: { color: "var(--text-muted)" }, text: "None" });
        nodes.push(createContextRow(
            "Octoechos Tone",
            toneNode,
            "Ordo §14: The weekly Resurrection Tone from the Octoechos (8-tone cycle) used to select service music."
        ));

        const eothNode = ctx.eothinon_number
            ? createEl("span", { className: "badge-eothinon", text: `Eothinon ${ctx.eothinon_number}` })
            : createEl("span", { style: { color: "var(--text-muted)" }, text: "None" });
        nodes.push(createContextRow(
            "Eothinon Gospel",
            eothNode,
            "Ordo §78 / Orthros: The Resurrection Gospel readings assigned sequentially to Sunday Matins."
        ));

        nodes.push(createContextRow(
            "Fasting Discipline",
            buildFastingBadgeNode(fasting, ast),
            (ast && ast.fasting_summary)
                ? `Particular Law of the UGCC (Can. 115): ${ast.fasting_summary}`
                : "Particular Law of the UGCC (Can. 115): Fasting regulations and abstinence for the eparchy."
        ));

        // Source Books & Classification
        nodes.push(createEl("div", { className: "context-section-header", text: "Source Books & Classification" }));
        const bookInfo = getLiturgicalBookInfo(ctx);
        if (bookInfo.triodion !== "N/A") {
            nodes.push(createContextRow(
                "Triodion",
                bookInfo.triodion,
                "Dolnytsky Typik Part III / Lenten and Floral Books: Movable cycle service book."
            ));
        }
        nodes.push(createContextRow(
            "Menaion",
            bookInfo.menaion,
            "Dolnytsky Typik Part III: Fixed cycle saint commemorations (General vs Festal Menaion)."
        ));

        // Commemoration & Class
        nodes.push(createEl("div", { className: "context-section-header", text: "Commemoration & Class" }));
        nodes.push(createContextRow(
            "Rank Code",
            buildRankBadgeNode(ast, ctx),
            "Dolnytsky Typik Part III: Canonical rank code indicating the liturgical solemnity of the saint."
        ));
        nodes.push(createContextRow(
            "Class",
            bookInfo.menaionDetail,
            "UGCC Liturgical Directory: Solemnity class (Class I-V) governing Vespers, Matins, and Liturgy."
        ));

        const caseLabel = (ast && ast.paradigm_label) || ctx.paradigm_title || String(ctx.paradigm_id || "Standard");
        nodes.push(createContextRow(
            "Rubrics Case",
            caseLabel,
            "Resolved collision paradigm from Dolnytsky Part V governing Octoechos and Menaion combination."
        ));

        const commVal = cleanLiturgicalText(ctx.dolnytsky_commemoration || "None");
        const titleVal = ctx.service_title || "Standard Daily Services";
        nodes.push(createContextRow(
            "Service Title",
            titleVal,
            "Dolnytsky Typik Part V: Official liturgical title of the day's celebration.",
            { maxWidth: "65%", wordBreak: "break-word" }
        ));

        if (commVal === "None") {
            nodes.push(createContextRow(
                "Commemorations",
                createEl("span", { style: { color: "var(--text-muted)" }, text: "None" }),
                "Menaion Fixed Cycle: List of saints commemorated today."
            ));
        } else {
            const parts = (ctx.commemoration_parts && ctx.commemoration_parts.length > 0)
                ? ctx.commemoration_parts
                : commVal.replace(/\.$/, "")
                    .split(/;|(?<!\bSt)(?<!\bSts)(?<!\bVen)(?<!\bBp)(?<!\bAp)(?<!\bAps)(?<!\bMetr)(?<!\bArchbp)(?<!\bPatr)(?<!\bMart)(?<!\bProp)\.\s+/i)
                    .map(p => p.trim())
                    .filter(p => p.length > 0);

            const count = parts.length;
            const getCat = (idx) => (ctx.saint_categories && ctx.saint_categories[idx]) || "Saint";

            nodes.push(createContextRow(
                count > 1 ? "Commemorations" : "Commemoration",
                String(count),
                "Total count of active saint commemorations resolved for this service."
            ));

            parts.forEach((partName, idx) => {
                const rowLabel = idx === 0 ? "Primary" : (idx === 1 ? "Secondary" : `Saint ${idx + 1}`);
                const rowTip = idx === 0
                    ? "Primary saint commemoration of the day."
                    : (idx === 1 ? "Secondary saint commemoration of the day." : "Additional saint commemoration.");
                const frag = document.createDocumentFragment();
                frag.appendChild(createEl("span", { text: partName }));
                frag.appendChild(createEl("span", { className: "badge badge-category", text: getCat(idx) }));
                nodes.push(createContextRow(rowLabel, frag, rowTip, {
                    maxWidth: "65%",
                    wordBreak: "break-word",
                    display: "flex",
                    alignItems: "center",
                    justifyContent: "flex-end"
                }));
            });
        }

        // Ceremonial Settings
        if (ceremonial) {
            nodes.push(createEl("div", { className: "context-section-header", text: "Ceremonial Settings" }));
            nodes.push(createContextRow(
                "Liturgical Color",
                buildColorBadgeNode(ceremonial.vestment, ast),
                (ast && ast.vestment_line)
                    ? `Ordo §22–§24 / Dolnytsky Part I, Ch. 5: ${ast.vestment_line}`
                    : "Ordo §22–§24 / Dolnytsky Part I, Ch. 5: Canonical vestment color."
            ));
            nodes.push(createContextRow(
                "Prostrations",
                buildProstrationsNode(ceremonial.prostrations),
                "Ordo §12 / Dolnytsky Part I, Ch. 12: Regulates full bows."
            ));
            const variantLabel = ceremonial.clergy_variant ? ceremonial.clergy_variant.label : "Standard";
            const variantRef = ceremonial.clergy_variant
                ? `Ordo ${ceremonial.clergy_variant.ordo_ref}${ceremonial.clergy_variant.ordo_range ? ` (${ceremonial.clergy_variant.ordo_range})` : ""}`
                : "";
            nodes.push(createContextRow(
                "Clergy Variant",
                variantLabel,
                `Ordo §28: Normative liturgical variant. Reference: ${variantRef}`,
                { fontSize: "0.85rem" }
            ));
        }

        // Seasonal Chant Repertoire (WO-01 to WO-05)
        let jumpRepBtn = null;
        if (seasonalRepertoire && seasonalRepertoire.cycle_id) {
            nodes.push(createEl("div", { className: "context-section-header", text: "Seasonal Chant Repertoire" }));
            const cid = seasonalRepertoire.cycle_id;
            const cname = seasonalRepertoire.cycle_name || cid;
            const pnum = seasonalRepertoire.primary_phase || 1;
            const pname = seasonalRepertoire.primary_phase_name || `Phase ${pnum}`;
            const countVal = seasonalRepertoire.appointed_items_count || 0;

            nodes.push(createContextRow(
                "Chant Cycle",
                createEl("span", { className: "badge-tone", title: cname, text: cid }),
                "Canonical Kyivan/Galician seasonal chant cycle resolved for this liturgical date."
            ));
            nodes.push(createContextRow(
                "Seasonal Phase",
                pname,
                `Liturgical phase within ${cid} (${cname}).`,
                { maxWidth: "65%", textAlign: "right", fontSize: "0.82rem" }
            ));
            if (seasonalRepertoire.dogmatikon_of_the_tone) {
                const dogm = seasonalRepertoire.dogmatikon_of_the_tone;
                nodes.push(createContextRow(
                    "Tone Dogmatikon",
                    `${dogm.title_en} (${dogm.title_cyr})`,
                    "Master Octoechos Dogmatikon of St. John Damascene appointed for the weekly Tone.",
                    { maxWidth: "65%", textAlign: "right", fontSize: "0.82rem" }
                ));
            }
            jumpRepBtn = createEl("button", {
                className: "btn btn-secondary btn-sm",
                id: "btn-jump-seasonal-repertoire",
                attrs: { "data-cycle": cid, "data-phase": String(pnum) },
                style: { padding: "2px 8px", fontSize: "0.75rem" },
                text: "Explore ▶"
            });
            const chantsFrag = document.createDocumentFragment();
            chantsFrag.appendChild(createEl("span", { text: `${countVal} Chants` }));
            chantsFrag.appendChild(jumpRepBtn);
            nodes.push(createContextRow(
                "Appointed Chants",
                chantsFrag,
                "Total canonical chants appointed for this seasonal phase and Tone.",
                { display: "flex", alignItems: "center", gap: "8px" }
            ));
        }

        // Rubrics Resolution Outcomes (driven by server-side ast.service_combination & slot_provenance_summary)
        nodes.push(createEl("div", { className: "context-section-header", text: "Rubrics Outcomes" }));
        const comboLabel = (ast && ast.service_combination && ast.service_combination.label)
            || formatOutlines((rubrics && rubrics.overrides && rubrics.overrides.outlines) || (rubrics && rubrics.variables && rubrics.variables.outlines));
        nodes.push(createContextRow(
            "Selected Outlines",
            comboLabel,
            "Server-resolved canonical service combination and structural outlines.",
            { fontFamily: "var(--font-mono)", fontSize: "0.8rem" }
        ));

        const provSummary = ast && ast.slot_provenance_summary;
        if (provSummary && provSummary.typed_corpus_gap_count > 0) {
            const gapKeys = Array.isArray(provSummary.typed_corpus_gap_keys) ? provSummary.typed_corpus_gap_keys : [];
            const previewList = gapKeys.slice(0, 8).join("\n") + (gapKeys.length > 8 ? `\n… +${gapKeys.length - 8} more` : "");
            nodes.push(createContextRow(
                "Corpus Gaps",
                createEl("span", {
                    className: "badge-corpus-gap",
                    title: previewList || "Unresolved canonical corpus gaps",
                    text: `${provSummary.typed_corpus_gap_count} Gaps`
                }),
                "Slots with explicit typed corpus gaps in the active recension."
            ));
        }

        setChildren(el.contextContent, nodes);

        if (jumpRepBtn) {
            jumpRepBtn.addEventListener("click", async () => {
                const targetCycle = jumpRepBtn.getAttribute("data-cycle") || "ALL";
                const targetPhase = jumpRepBtn.getAttribute("data-phase") || "ALL";
                switchTab("tab-roadmap");
                await loadSeasonalRepertoires(targetCycle, targetPhase);
                const explorerCard = document.getElementById("repertoire-explorer-card");
                if (explorerCard) {
                    explorerCard.scrollIntoView({ behavior: "smooth", block: "start" });
                }
            });
        }
    }

    function renderTraceLogs(trace) {
        if (!trace || trace.length === 0) {
            renderPlaceholder(el.traceContent, "No engine trace logs emitted for this resolution.");
            return;
        }

        const nodes = trace.map(line => {
            let className = "info";
            const lower = String(line).toLowerCase();
            if (lower.includes("warn") || lower.includes("fail") || lower.includes("error")) {
                className = "warn";
            } else if (lower.includes("debug") || lower.includes("resolving") || lower.includes("loading")) {
                className = "debug";
            }
            return createEl("div", { className: `trace-line ${className}`, text: String(line) });
        });
        setChildren(el.traceContent, nodes);
        el.traceContent.scrollTop = 0;
    }

    /* ==========================================================================
       CANTOR SERVICE BOOKLET 4x2 GRID & FOCUS MODAL (DECLARATIVE AST)
       ========================================================================== */
    const SERVICE_CARD_DEFS = [
        { key: "General Info", title: "General Info", defaultBadge: "Propers" },
        { key: "Vespers", title: "Vespers", defaultBadge: "Evening" },
        { key: "Compline", title: "Compline", defaultBadge: "Night" },
        { key: "Midnight Office", title: "Midnight Office", defaultBadge: "Nocturn" },
        { key: "Matins", title: "Matins", defaultBadge: "Morning" },
        { key: "Hours", title: "Hours", defaultBadge: "Daytime" },
        { key: "Divine Liturgy", title: "Divine Liturgy", defaultBadge: "Eucharist" },
        { key: "All Services", title: "All Services", defaultBadge: "Full Cycle" }
    ];

    function groupBookletSections(bookletSections) {
        const grouped = {
            "General Info": [],
            "Vespers": [],
            "Compline": [],
            "Midnight Office": [],
            "Matins": [],
            "Hours": [],
            "Divine Liturgy": [],
            "All Services": []
        };
        if (!Array.isArray(bookletSections)) return grouped;

        bookletSections.forEach(sec => {
            const cardKey = sec.service_card_key || "General Info";
            if (!grouped[cardKey]) {
                grouped[cardKey] = [];
            }
            grouped[cardKey].push(sec);
            grouped["All Services"].push(sec);
        });
        return grouped;
    }

    function renderBookletSectionsFragment(sectionsList) {
        const frag = document.createDocumentFragment();
        if (!Array.isArray(sectionsList) || sectionsList.length === 0) return frag;

        sectionsList.forEach(sec => {
            if (sec.title && sec.title !== "Booklet Header") {
                frag.appendChild(createEl("div", { className: "title-large", text: sec.title }));
            }
            if (Array.isArray(sec.blocks) && sec.blocks.length > 0) {
                frag.appendChild(renderAstBlocks(sec.blocks, { dropCap: true }));
            } else if (sec.raw_text) {
                frag.appendChild(createEl("p", { text: sec.raw_text }));
            }
        });
        return frag;
    }

    function getSubtypeBadgeLabel(serviceKey, defaultBadge) {
        const combo = state.currentAst && state.currentAst.service_combination;
        if (serviceKey === "General Info" && state.lastContext && state.lastContext.tone) {
            return `Tone ${state.lastContext.tone}`;
        }
        if (combo) {
            if (serviceKey === "Vespers" && combo.vespers_label) return combo.vespers_label;
            if (serviceKey === "Matins" && combo.matins_label) return combo.matins_label;
            if (serviceKey === "Hours" && combo.hours_label) return combo.hours_label;
            if (serviceKey === "Divine Liturgy" && combo.liturgy_label) return combo.liturgy_label;
        }
        return defaultBadge;
    }

    function renderBookletGrid() {
        if (!el.bookletContent) return;
        const hasSections = Array.isArray(state.currentBookletSections) && state.currentBookletSections.length > 0;
        if (!hasSections && !state.currentBookletText) {
            renderPlaceholder(el.bookletContent, "Propers and service texts will load here...");
            return;
        }

        const effectiveSections = hasSections
            ? state.currentBookletSections
            : [{ id: "booklet", title: "Booklet", service_card_key: "General Info", raw_text: state.currentBookletText, blocks: [] }];

        state.groupedBookletSections = groupBookletSections(effectiveSections);
        const selectedFilter = el.bookletServiceSelect ? el.bookletServiceSelect.value : "all";
        const gridEl = createEl("div", { className: "booklet-grid", id: "booklet-cards-grid" });

        SERVICE_CARD_DEFS.forEach(def => {
            const serviceKey = def.key;
            const secs = state.groupedBookletSections[serviceKey] || [];
            const hasContent = secs.some(s => (Array.isArray(s.blocks) && s.blocks.length > 0) || Boolean(s.raw_text));
            const isSuppressed = !hasContent;
            const statusBadgeText = isSuppressed ? "Suppressed" : "Appointed";
            const statusBadgeClass = isSuppressed ? "status-suppressed" : "status-appointed";
            const subtypeBadge = getSubtypeBadgeLabel(serviceKey, def.defaultBadge);

            const focusBtn = createEl("button", {
                className: "btn btn-secondary btn-sm btn-card-focus",
                attrs: { "data-service": serviceKey },
                title: "Focus Service View",
                text: "Focus"
            });
            focusBtn.addEventListener("click", (e) => {
                e.stopPropagation();
                openServiceFocusModal(serviceKey);
            });

            const copyBtn = createEl("button", {
                className: "btn btn-secondary btn-sm btn-card-copy",
                attrs: { "data-service": serviceKey },
                title: "Copy Service Text",
                text: "Copy"
            });
            copyBtn.addEventListener("click", (e) => {
                e.stopPropagation();
                const copyText = getBookletCardCopyText(serviceKey);
                if (copyText) {
                    copyTextToClipboard(copyText, `${serviceKey} text copied!`);
                } else {
                    showToast(`No text available for ${serviceKey}`);
                }
            });

            const bodyEl = createEl("div", { className: "service-card-body scrollable" });
            if (isSuppressed) {
                bodyEl.appendChild(createEl("p", {
                    className: "placeholder-text",
                    text: `${def.title} is not appointed or is suppressed on this day.`
                }));
            } else {
                bodyEl.appendChild(renderBookletSectionsFragment(secs));
            }

            const isVisible = selectedFilter === "all" || selectedFilter === serviceKey;
            const cardEl = createEl("div", {
                className: `service-card glass-container${isSuppressed ? " suppressed" : ""}`,
                attrs: { "data-service-key": serviceKey },
                style: isVisible ? null : { display: "none" }
            },
                createEl("div", { className: "service-card-header" },
                    createEl("div", { className: "service-card-title-group" },
                        createEl("span", { className: "cross-icon", style: { fontSize: "0.95rem" }, text: "✚" }),
                        createEl("h4", { className: "service-card-title", text: def.title })
                    ),
                    createEl("div", { className: "service-card-badges" },
                        createEl("span", { className: "service-badge", text: subtypeBadge })
                    ),
                    createEl("div", { className: "service-card-actions" }, focusBtn, copyBtn)
                ),
                bodyEl,
                createEl("div", { className: "service-card-footer" },
                    createEl("span", { className: "footer-tag", text: def.title }),
                    createEl("span", { className: `service-badge ${statusBadgeClass}`, text: statusBadgeText })
                )
            );

            cardEl.addEventListener("dblclick", () => {
                openServiceFocusModal(serviceKey);
            });

            gridEl.appendChild(cardEl);
        });

        setChildren(el.bookletContent, gridEl);
        el.bookletContent.scrollTop = 0;
    }

    function openServiceFocusModal(serviceKey) {
        if (!el.cardFocusModal) return;

        const def = SERVICE_CARD_DEFS.find(d => d.key === serviceKey) || {
            key: serviceKey,
            title: serviceKey,
            defaultBadge: "Service"
        };

        state.currentFocusService = serviceKey;
        const secs = (state.groupedBookletSections && state.groupedBookletSections[serviceKey]) || [];

        if (el.focusModalTitle) el.focusModalTitle.textContent = `${def.title} — Cantor Service Booklet`;
        if (el.focusModalBadge) el.focusModalBadge.textContent = getSubtypeBadgeLabel(serviceKey, def.defaultBadge);

        if (el.focusModalContent) {
            if (secs.length > 0) {
                setChildren(el.focusModalContent, renderBookletSectionsFragment(secs));
            } else {
                renderPlaceholder(el.focusModalContent, `${def.title} is not appointed or suppressed on this day.`);
            }
            el.focusModalContent.scrollTop = 0;
        }

        el.cardFocusModal.classList.remove("hidden");
    }

    function closeServiceFocusModal() {
        if (el.cardFocusModal) {
            el.cardFocusModal.classList.add("hidden");
        }
    }

    /* ==========================================================================
       SERVICE RUBRICS DIGEST PANEL (DECLARATIVE AST)
       ========================================================================== */
    function renderServiceDigestDropdown() {
        if (!el.serviceDigestSelect) return;
        if (!el.serviceDigestSelect.value) {
            el.serviceDigestSelect.value = "all";
        }
    }

    function createDigestSectionCard(sec) {
        const badgeNodes = [];
        if (sec.vestment) {
            badgeNodes.push(createEl("span", { className: "metadata-badge vestment", text: `Vestment: ${sec.vestment}` }));
        }
        if (sec.fasting) {
            badgeNodes.push(createEl("span", { className: "metadata-badge fasting", text: `Fasting: ${sec.fasting}` }));
        }
        const badgeRow = badgeNodes.length > 0
            ? createEl("div", { className: "metadata-badge-container" }, badgeNodes)
            : null;

        const bodyEl = createEl("div", { className: "service-section-body" });
        bodyEl.appendChild(renderAstBlocks(sec.blocks || []));

        return createEl("div", {
            className: "service-digest-section glass-container",
            style: { marginBottom: "24px", padding: "20px", borderRadius: "8px" }
        },
            createEl("h4", {
                className: "service-section-title",
                style: {
                    fontFamily: "var(--font-heading)",
                    color: "var(--gold-accent)",
                    borderBottom: "1px solid var(--card-border)",
                    paddingBottom: "8px",
                    marginBottom: "12px",
                    fontSize: "1.1rem",
                    textTransform: "uppercase"
                },
                text: sec.title || "General Info"
            }),
            badgeRow,
            bodyEl
        );
    }

    function renderServiceDigestContent() {
        if (!el.serviceDigestSelect || !el.serviceDigestContent) return;

        const selected = el.serviceDigestSelect.value;
        const matched = filterAstSectionsByOffice(state.currentAstSections, selected);

        if (matched.length === 0) {
            const emptyMsg = selected === "all"
                ? "No service rubrics found."
                : (selected === "Synodal Footnotes"
                    ? "No Synodal footnotes or collision notes are appointed on this day."
                    : `${selected} is not served on this day.`);
            renderPlaceholder(el.serviceDigestContent, emptyMsg, selected === "all" ? null : {
                fontFamily: "var(--font-heading)",
                color: "var(--text-secondary)",
                textAlign: "center",
                marginTop: "40px",
                fontSize: "1.1rem"
            });
            return;
        }

        const cards = matched.map(sec => createDigestSectionCard(sec));
        setChildren(el.serviceDigestContent, cards);
        el.serviceDigestContent.scrollTop = 0;
    }

    // Resolve date button & quick jump clicks
    el.resolveDateBtn.addEventListener("click", () => {
        resolveDate(el.liturgicalDateInput.value);
    });

    el.quickBtns.forEach(btn => {
        btn.addEventListener("click", () => {
            const targetDate = btn.getAttribute("data-date");
            resolveDate(targetDate);
        });
    });

    // Run initialization & initial resolution
    initSettings();
    initProfiles();
    initReferencePanel();
    initReferenceResize();
    resolveDate(state.selectedDate);

    /* ==========================================================================
       TAB 2: BOOK BROWSER & KEY INSPECTOR
       ========================================================================== */
    async function loadBooks() {
        setChildren(el.bookSelect, createEl("option", { value: "", text: "Loading books..." }));
        try {
            const response = await fetch(`${API_BASE}/api/books`);
            if (!response.ok) throw new Error("Failed to fetch books list");
            const data = await response.json();

            state.booksData = data;
            state.keyToFileMap = {};
            data.forEach(book => {
                book.keys.forEach(kObj => {
                    state.keyToFileMap[kObj.key] = book.filename;
                });
            });

            const opts = [createEl("option", { value: "", text: "-- Choose a Liturgical Book --" })];
            data.forEach(book => {
                opts.push(createEl("option", {
                    value: book.filename,
                    text: `${book.name} (${book.key_count} keys)`
                }));
            });
            setChildren(el.bookSelect, opts);
        } catch (err) {
            console.error("Error loading books: ", err);
            setChildren(el.bookSelect, createEl("option", { value: "", text: "Error loading books" }));
        }
    }

    function renderKeysList() {
        const bookFilename = el.bookSelect.value;
        const searchQuery = el.keySearchInput.value.toLowerCase().trim();

        setChildren(el.keyList);
        state.selectedBookFilename = bookFilename;

        if (!bookFilename) {
            el.keyCount.textContent = "0";
            setChildren(el.keyList, createEl("li", {
                className: "placeholder-text",
                style: { padding: "20px 0" },
                text: "Please select a liturgical book above."
            }));
            return;
        }

        const book = state.booksData.find(b => b.filename === bookFilename);
        if (!book) return;

        const filteredKeys = book.keys.filter(kObj => {
            const matchesKey = kObj.key.toLowerCase().includes(searchQuery);
            const matchesTitle = kObj.title.toLowerCase().includes(searchQuery);
            const matchesPreview = kObj.preview.toLowerCase().includes(searchQuery);
            return matchesKey || matchesTitle || matchesPreview;
        });

        el.keyCount.textContent = String(filteredKeys.length);

        if (filteredKeys.length === 0) {
            setChildren(el.keyList, createEl("li", {
                className: "placeholder-text",
                style: { padding: "20px 0" },
                text: "No matching keys found."
            }));
            return;
        }

        const items = filteredKeys.map(kObj => {
            const isActive = state.selectedKey === kObj.key;
            const li = createEl("li", {
                className: `key-item${isActive ? " active" : ""}`,
                attrs: { "data-key": kObj.key }
            },
                createEl("div", { className: "key-item-name", text: kObj.key }),
                createEl("div", { className: "key-item-preview", text: kObj.preview })
            );
            li.addEventListener("click", () => selectKey(kObj.key));
            return li;
        });
        setChildren(el.keyList, items);
    }

    function buildRubricsBadgesNode(rubrics) {
        if (!rubrics || rubrics.length === 0) return null;
        return createEl("div", {
            style: { marginBottom: "12px", display: "flex", flexWrap: "wrap", gap: "6px" }
        }, rubrics.map(rubric => createEl("span", {
            className: "badge",
            style: {
                fontSize: "0.7rem",
                borderColor: "var(--rubric-color)",
                color: "var(--rubric-color)",
                background: "rgba(144,0,0,0.05)",
                textTransform: "none"
            },
            text: String(rubric)
        })));
    }

    function buildDiffPaneNodes(entry, diffFrag) {
        const nodes = [];
        const rubricsNode = buildRubricsBadgesNode(entry._rubrics);
        if (rubricsNode) nodes.push(rubricsNode);
        if (entry.title) {
            nodes.push(createEl("div", {
                className: "title-medium",
                style: { textAlign: "left", marginTop: "0" },
                text: entry.title
            }));
        }
        if (entry.verse) {
            nodes.push(createEl("div", {
                style: { fontSize: "0.95rem", fontStyle: "italic", marginBottom: "12px" },
                text: entry.verse
            }));
        }
        nodes.push(createEl("div", null, diffFrag));
        if (entry.source) {
            nodes.push(createEl("div", {
                style: { fontSize: "0.8rem", color: "var(--text-muted)", marginTop: "16px", fontFamily: "var(--font-ui)" },
                text: `Source: ${entry.source}`
            }));
        }
        return nodes;
    }

    async function selectKey(key) {
        state.selectedKey = key;

        el.keyList.querySelectorAll(".key-item").forEach(item => {
            item.classList.toggle("active", item.getAttribute("data-key") === key);
        });

        el.viewerBookBadge.textContent = "Loading...";
        el.viewerKeyId.textContent = key;
        setChildren(el.diffOriginalContent, createEl("div", { className: "spinner" }));
        setChildren(el.diffStandardizedContent, createEl("div", { className: "spinner" }));

        try {
            const response = await fetch(`${API_BASE}/api/text?key=${encodeURIComponent(key)}`);
            if (!response.ok) throw new Error(`HTTP error ${response.status}`);
            const data = await response.json();

            el.viewerBookBadge.textContent = data.filename;

            const orig = data.original || {};
            const std = data.standardized || {};
            state.currentRawKeyData = std;

            const diffResult = diffWordsNodes(orig.content || "", std.content || "");
            setChildren(el.diffOriginalContent, buildDiffPaneNodes(orig, diffResult.oldFrag));
            setChildren(el.diffStandardizedContent, buildDiffPaneNodes(std, diffResult.newFrag));

            state.currentCleanKeyData = std.content || "";
        } catch (err) {
            console.error("Error loading key content: ", err);
            renderPlaceholder(el.diffOriginalContent, "Failed to load draft content.", { color: "var(--rubric-color)" });
            renderPlaceholder(el.diffStandardizedContent, "Failed to load standardized content.", { color: "var(--rubric-color)" });
            el.viewerBookBadge.textContent = "Error";
        }
    }

    el.bookSelect.addEventListener("change", () => {
        state.selectedKey = "";
        renderKeysList();
    });

    let searchTimeout;
    el.keySearchInput.addEventListener("input", () => {
        clearTimeout(searchTimeout);
        searchTimeout = setTimeout(() => {
            renderKeysList();
        }, 300);
    });

    el.copyRawBtn.addEventListener("click", () => {
        if (!state.currentRawKeyData) return;
        copyTextToClipboard(JSON.stringify(state.currentRawKeyData, null, 2), "Raw JSON object copied!");
    });

    el.copyCleanBtn.addEventListener("click", () => {
        if (!state.currentCleanKeyData) return;
        copyTextToClipboard(state.currentCleanKeyData, "Clean standardized text copied!");
    });

    /* ==========================================================================
       DECLARATIVE LCS WORD-LEVEL DIFFERENCE ALGORITHM
       ========================================================================== */
    function appendTextWithBreaks(frag, text, wrapperTag) {
        const lines = String(text).split("\n");
        lines.forEach((seg, idx) => {
            if (seg.length > 0) {
                if (wrapperTag) {
                    frag.appendChild(createEl(wrapperTag, { text: seg }));
                } else {
                    frag.appendChild(document.createTextNode(seg));
                }
            }
            if (idx < lines.length - 1) {
                frag.appendChild(document.createElement("br"));
            }
        });
    }

    function diffWordsNodes(oldStr, newStr) {
        const oldFrag = document.createDocumentFragment();
        const newFrag = document.createDocumentFragment();
        if (!oldStr && !newStr) return { oldFrag, newFrag };
        if (!oldStr) {
            appendTextWithBreaks(newFrag, newStr, "ins");
            return { oldFrag, newFrag };
        }
        if (!newStr) {
            appendTextWithBreaks(oldFrag, oldStr, "del");
            return { oldFrag, newFrag };
        }

        const oldWords = oldStr.split(/(\s+)/);
        const newWords = newStr.split(/(\s+)/);
        const dp = Array(oldWords.length + 1).fill(null).map(() => Array(newWords.length + 1).fill(0));

        for (let i = 1; i <= oldWords.length; i++) {
            for (let j = 1; j <= newWords.length; j++) {
                if (oldWords[i - 1] === newWords[j - 1]) {
                    dp[i][j] = dp[i - 1][j - 1] + 1;
                } else {
                    dp[i][j] = Math.max(dp[i - 1][j], dp[i][j - 1]);
                }
            }
        }

        let i = oldWords.length;
        let j = newWords.length;
        const oldTokens = [];
        const newTokens = [];

        while (i > 0 || j > 0) {
            if (i > 0 && j > 0 && oldWords[i - 1] === newWords[j - 1]) {
                oldTokens.unshift({ text: oldWords[i - 1], tag: null });
                newTokens.unshift({ text: oldWords[i - 1], tag: null });
                i--;
                j--;
            } else if (j > 0 && (i === 0 || dp[i][j - 1] >= dp[i - 1][j])) {
                const word = newWords[j - 1];
                newTokens.unshift({ text: word, tag: word.trim() === "" ? null : "ins" });
                j--;
            } else if (i > 0 && (j === 0 || dp[i][j - 1] < dp[i - 1][j])) {
                const word = oldWords[i - 1];
                oldTokens.unshift({ text: word, tag: word.trim() === "" ? null : "del" });
                i--;
            }
        }

        oldTokens.forEach(tok => appendTextWithBreaks(oldFrag, tok.text, tok.tag));
        newTokens.forEach(tok => appendTextWithBreaks(newFrag, tok.text, tok.tag));
        return { oldFrag, newFrag };
    }

    /* ==========================================================================
       TAB 3: LINGUISTIC AUDITOR (LINTER)
       ========================================================================== */
    async function loadLinterReport() {
        setChildren(el.linterFileList, createEl("li", null, createEl("div", { className: "spinner" })));
        renderPlaceholder(el.linterIssueDetails, "Loading linter report database...");

        try {
            const response = await fetch(`${API_BASE}/api/lint`);
            if (!response.ok) throw new Error("Failed to fetch linter report");
            const data = await response.json();

            state.linterReport = data;
            el.statTotal.textContent = String(data.summary.total_issues);
            el.statTerminology.textContent = String(data.summary.total_terminology_issues);
            el.statPronoun.textContent = String(data.summary.total_pronoun_issues);
            el.statHieratic.textContent = String(data.summary.total_hieratic_issues);

            renderLinterFileList();
        } catch (err) {
            console.error("Error loading linter report: ", err);
            setChildren(el.linterFileList, createEl("li", {
                className: "placeholder-text",
                style: { color: "var(--rubric-color)" },
                text: "Error loading report."
            }));
            renderPlaceholder(el.linterIssueDetails, "Failed to load linguistic deviations from backend.", { color: "var(--rubric-color)" });
        }
    }

    function renderLinterFileList() {
        const filesObj = state.linterReport.files || {};
        const items = Object.keys(filesObj).map(filename => {
            const fileIssues = filesObj[filename];
            const issueCount =
                (fileIssues.terminology ? fileIssues.terminology.length : 0) +
                (fileIssues.pronoun ? fileIssues.pronoun.length : 0) +
                (fileIssues.hieratic ? fileIssues.hieratic.length : 0) +
                (fileIssues.typography ? fileIssues.typography.length : 0);

            const badgeClass = issueCount > 0 ? "has-errors" : "clean";
            const isActive = state.activeLinterFile === filename;

            const li = createEl("li", {
                className: `linter-file-item${isActive ? " active" : ""}`,
                attrs: { "data-file": filename }
            },
                createEl("span", { className: "linter-file-name", text: filename }),
                createEl("span", { className: `linter-file-badge ${badgeClass}`, text: String(issueCount) })
            );
            li.addEventListener("click", () => selectLinterFile(filename));
            return li;
        });

        setChildren(el.linterFileList, items);
    }

    function buildHighlightedSnippetNode(snippet, pronoun) {
        const box = createEl("div", { className: "issue-ctx-box" });
        if (!pronoun) {
            box.textContent = snippet;
            return box;
        }
        const escapedPronoun = String(pronoun).replace(/[.*+?^${}()|[\]\\]/g, "\\$&");
        const reg = new RegExp(`(\\b${escapedPronoun}\\b)`, "gi");
        const parts = String(snippet).split(reg);
        parts.forEach((part, idx) => {
            if (!part) return;
            if (idx % 2 === 1) {
                box.appendChild(createEl("del", {
                    style: { textDecoration: "none", fontWeight: "bold" },
                    text: part
                }));
            } else {
                box.appendChild(document.createTextNode(part));
            }
        });
        return box;
    }

    function selectLinterFile(filename) {
        state.activeLinterFile = filename;

        el.linterFileList.querySelectorAll(".linter-file-item").forEach(item => {
            item.classList.toggle("active", item.getAttribute("data-file") === filename);
        });

        const fileIssues = state.linterReport.files[filename] || {};
        const issueNodes = [];

        const addIssues = (issuesArray, type) => {
            if (!issuesArray || issuesArray.length === 0) return;
            issuesArray.forEach(issue => {
                const keySpan = createEl("span", {
                    className: "issue-key",
                    attrs: { "data-key": issue.key, "data-file": filename },
                    text: issue.key
                });
                keySpan.addEventListener("click", () => {
                    jumpToKeyInBrowser(filename, issue.key);
                });

                const snippetNode = issue.snippet
                    ? buildHighlightedSnippetNode(issue.snippet, issue.pronoun)
                    : null;
                const confNode = issue.confidence
                    ? createEl("div", {
                        style: { fontSize: "0.75rem", color: "var(--text-muted)", fontStyle: "italic" },
                        text: `Confidence: ${issue.confidence}`
                    })
                    : null;

                issueNodes.push(createEl("div", { className: "issue-item" },
                    createEl("div", { className: "issue-header-row" },
                        keySpan,
                        createEl("span", { className: "issue-type-badge", text: type })
                    ),
                    createEl("div", {
                        className: "issue-description",
                        text: issue.message || "Linguistic deviation detected."
                    }),
                    snippetNode,
                    confNode
                ));
            });
        };

        addIssues(fileIssues.terminology, "Terminology Drift");
        addIssues(fileIssues.pronoun, "Deity Pronoun");
        addIssues(fileIssues.hieratic, "Holy Object");
        addIssues(fileIssues.typography, "Typography");

        if (issueNodes.length === 0) {
            renderPlaceholder(
                el.linterIssueDetails,
                "✓ This database file contains zero deviations! Completely compliant.",
                { color: "var(--status-ok-text)" }
            );
            return;
        }

        setChildren(el.linterIssueDetails, issueNodes);
    }

    function jumpToKeyInBrowser(filename, key) {
        switchTab("tab-browser");
        el.bookSelect.value = filename;
        state.selectedBookFilename = filename;
        state.selectedKey = key;
        el.keySearchInput.value = "";
        renderKeysList();
        selectKey(key);

        setTimeout(() => {
            const activeItem = el.keyList.querySelector(".key-item.active");
            if (activeItem) {
                activeItem.scrollIntoView({ behavior: "smooth", block: "center" });
            }
        }, 100);

        showToast(`Jumped to browser for key: ${key}`);
    }

    /* ==========================================================================
       RECENSION & CALENDAR REGIME TOOLBAR CONTROLS
       ========================================================================== */
    function updateStamfordDeprecationBadge(recensionMeta) {
        const badge = el.stamfordDeprecationBadge;
        if (!badge) return;
        const isDeprecatedFallback = Boolean(
            recensionMeta && (
                recensionMeta.deprecation_status === "DEPRECATED_WITNESS_ONLY"
                || (recensionMeta.provenance_summary && recensionMeta.provenance_summary.has_stamford_fallback)
            )
        );
        badge.textContent = "[DEPRECATED 2014 STAMFORD FALLBACK]";
        badge.classList.toggle("hidden", !isDeprecatedFallback);
    }

    function updateRecensionBadge() {
        const badge = document.querySelector(".recension-badge");
        if (!badge) return;
        const labelMap = {
            "royal_doors": "Royal Doors",
            "st_sergius": "St. Sergius",
            "sheptytsky_2021": "Sheptytsky 2021"
        };
        if (state.splitRecensions) {
            const ordLbl = labelMap[state.ordinariesRecension] || state.ordinariesRecension;
            const propLbl = labelMap[state.propersRecension] || state.propersRecension;
            badge.textContent = `${ordLbl} / ${propLbl}`;
        } else {
            const recLbl = labelMap[state.version] || "Royal Doors";
            badge.textContent = `${recLbl} Recension`;
        }
    }

    function syncRecensionToolbarControls() {
        const optVersion = document.getElementById("opt-version");
        const lblBookletRecension = document.getElementById("lbl-booklet-recension");
        if (optVersion) optVersion.value = state.version;
        if (el.calendarRegimeSelect) el.calendarRegimeSelect.value = state.calendarRegime;
        if (el.bookletRecensionSelect) {
            el.bookletRecensionSelect.value = state.version;
            el.bookletRecensionSelect.classList.toggle("hidden", state.splitRecensions);
        }
        if (lblBookletRecension) {
            lblBookletRecension.classList.toggle("hidden", state.splitRecensions);
        }
        if (el.chkSplitRecension) el.chkSplitRecension.checked = state.splitRecensions;
        if (el.splitRecensionControls) {
            el.splitRecensionControls.classList.toggle("hidden", !state.splitRecensions);
        }
        if (el.bookletOrdinariesSelect) el.bookletOrdinariesSelect.value = state.ordinariesRecension || state.version;
        if (el.bookletPropersSelect) el.bookletPropersSelect.value = state.propersRecension || state.version;
        if (el.chkStrictCorpus) el.chkStrictCorpus.checked = state.strictCorpusMode;
        updateRecensionBadge();
    }

    /* ==========================================================================
       LITURGICAL PARAMETERS SYSTEM
       ========================================================================== */
    function initSettings() {
        syncRecensionToolbarControls();
        const optPaschalionGreg = document.getElementById("opt-paschalion-gregorian");
        const optPaschalionJul = document.getElementById("opt-paschalion-julian");
        const optVersion = document.getElementById("opt-version");
        const optCalendarSource = document.getElementById("opt-calendar-source");
        const optTempleFeast = document.getElementById("opt-temple-feast");
        const optDigestFull = document.getElementById("opt-digest-full");
        const optDigestQuick = document.getElementById("opt-digest-quick");
        const chkDevMode = document.getElementById("chk-dev-mode");
        const optIncludeCeremonial = document.getElementById("opt-include-ceremonial");

        if (state.paschalion === "julian") {
            if (optPaschalionJul) optPaschalionJul.checked = true;
        } else {
            if (optPaschalionGreg) optPaschalionGreg.checked = true;
        }

        if (optVersion) optVersion.value = state.version;
        if (optCalendarSource) optCalendarSource.value = state.calendarSource;
        if (optTempleFeast) optTempleFeast.value = state.templeFeast;

        if (state.digestMode === "quick") {
            if (optDigestQuick) optDigestQuick.checked = true;
        } else {
            if (optDigestFull) optDigestFull.checked = true;
        }

        if (chkDevMode) {
            chkDevMode.checked = state.devMode;
        }
        document.body.classList.toggle("dev-mode-active", state.devMode);

        if (optIncludeCeremonial) {
            optIncludeCeremonial.checked = state.includeCeremonial;
        }

        const saveRadioSetting = (name, stateKey, storageKey) => {
            document.querySelectorAll(`input[name="${name}"]`).forEach(input => {
                input.addEventListener("change", (e) => {
                    state[stateKey] = e.target.value;
                    localStorage.setItem(storageKey, e.target.value);
                    if (state.selectedDate) {
                        resolveDate(state.selectedDate);
                    }
                });
            });
        };

        saveRadioSetting("opt-paschalion", "paschalion", "cantor-opt-paschalion");
        saveRadioSetting("opt-digest-mode", "digestMode", "cantor-opt-digest-mode");

        if (el.calendarRegimeSelect) {
            el.calendarRegimeSelect.addEventListener("change", (e) => {
                state.calendarRegime = e.target.value || "typikon_2010";
                localStorage.setItem("cantor-opt-calendar-regime", state.calendarRegime);
                if (state.selectedDate) {
                    resolveDate(state.selectedDate);
                }
            });
        }

        if (optVersion) {
            optVersion.addEventListener("change", (e) => {
                state.version = e.target.value;
                localStorage.setItem("cantor-opt-version", e.target.value);
                if (!state.splitRecensions) {
                    state.ordinariesRecension = e.target.value;
                    state.propersRecension = e.target.value;
                    localStorage.setItem("cantor-opt-ordinaries-recension", e.target.value);
                    localStorage.setItem("cantor-opt-propers-recension", e.target.value);
                }
                syncRecensionToolbarControls();
                hotSwapBookletRecension();
            });
        }

        if (el.bookletRecensionSelect) {
            el.bookletRecensionSelect.addEventListener("change", (e) => {
                state.version = e.target.value;
                state.ordinariesRecension = e.target.value;
                state.propersRecension = e.target.value;
                localStorage.setItem("cantor-opt-version", e.target.value);
                localStorage.setItem("cantor-opt-ordinaries-recension", e.target.value);
                localStorage.setItem("cantor-opt-propers-recension", e.target.value);
                syncRecensionToolbarControls();
                hotSwapBookletRecension();
            });
        }

        if (el.chkSplitRecension) {
            el.chkSplitRecension.addEventListener("change", (e) => {
                state.splitRecensions = e.target.checked;
                localStorage.setItem("cantor-opt-split-recension", String(e.target.checked));
                if (!state.splitRecensions) {
                    state.ordinariesRecension = state.version;
                    state.propersRecension = state.version;
                }
                syncRecensionToolbarControls();
                hotSwapBookletRecension();
            });
        }

        if (el.bookletOrdinariesSelect) {
            el.bookletOrdinariesSelect.addEventListener("change", (e) => {
                state.ordinariesRecension = e.target.value;
                localStorage.setItem("cantor-opt-ordinaries-recension", e.target.value);
                syncRecensionToolbarControls();
                hotSwapBookletRecension();
            });
        }

        if (el.bookletPropersSelect) {
            el.bookletPropersSelect.addEventListener("change", (e) => {
                state.propersRecension = e.target.value;
                localStorage.setItem("cantor-opt-propers-recension", e.target.value);
                syncRecensionToolbarControls();
                hotSwapBookletRecension();
            });
        }

        if (el.chkStrictCorpus) {
            el.chkStrictCorpus.addEventListener("change", (e) => {
                state.strictCorpusMode = e.target.checked;
                localStorage.setItem("cantor-opt-strict-corpus", String(e.target.checked));
                syncRecensionToolbarControls();
                hotSwapBookletRecension();
            });
        }

        if (optCalendarSource) {
            optCalendarSource.addEventListener("change", (e) => {
                state.calendarSource = e.target.value;
                localStorage.setItem("cantor-opt-calendar-source", e.target.value);
                if (state.selectedDate) {
                    resolveDate(state.selectedDate);
                }
            });
        }

        if (optTempleFeast) {
            optTempleFeast.addEventListener("input", (e) => {
                let val = e.target.value;
                if (val.length === 2 && !val.includes("-") && e.inputType !== "deleteContentBackward") {
                    val = val + "-";
                    optTempleFeast.value = val;
                }
                state.templeFeast = val;
                localStorage.setItem("cantor-opt-temple-feast", val);

                if (val.length === 5 || val.length === 0) {
                    if (state.selectedDate) {
                        resolveDate(state.selectedDate);
                    }
                }
            });
        }

        if (optIncludeCeremonial) {
            optIncludeCeremonial.addEventListener("change", (e) => {
                state.includeCeremonial = e.target.checked;
                localStorage.setItem("cantor-opt-include-ceremonial", e.target.checked);
                if (state.selectedDate) {
                    resolveDate(state.selectedDate);
                }
            });
        }

        if (chkDevMode) {
            chkDevMode.addEventListener("change", (e) => {
                state.devMode = e.target.checked;
                localStorage.setItem("cantor-opt-dev-mode", e.target.checked);
                document.body.classList.toggle("dev-mode-active", e.target.checked);

                if (!state.devMode && state.activeTab === "linter") {
                    switchTab("tab-calendar");
                }
            });
        }

        const optEparchyPreset = document.getElementById("opt-eparchy-preset");
        const optTempleType = document.getElementById("opt-temple-type");
        const optTempleName = document.getElementById("opt-temple-name");
        const inpPopeName = document.getElementById("inp-pope-name");
        const chkSedePope = document.getElementById("chk-sede-pope");
        const inpPatriarchName = document.getElementById("inp-patriarch-name");
        const chkSedePatriarch = document.getElementById("chk-sede-patriarch");
        const inpMetroName = document.getElementById("inp-metro-name");
        const chkSedeMetro = document.getElementById("chk-sede-metro");
        const inpBishopName = document.getElementById("inp-bishop-name");
        const chkSedeBishop = document.getElementById("chk-sede-bishop");

        if (optEparchyPreset) optEparchyPreset.value = state.eparchyPreset;
        if (optTempleType) optTempleType.value = state.templeType;
        if (optTempleName) optTempleName.value = state.templeName;
        if (inpPopeName) inpPopeName.value = state.popeName;
        if (chkSedePope) chkSedePope.checked = state.popeSedeVacante;
        if (inpPatriarchName) inpPatriarchName.value = state.patriarchName;
        if (chkSedePatriarch) chkSedePatriarch.checked = state.patriarchSedeVacante;
        if (inpMetroName) inpMetroName.value = state.metropolitanName;
        if (chkSedeMetro) chkSedeMetro.checked = state.metropolitanSedeVacante;
        if (inpBishopName) inpBishopName.value = state.bishopName;
        if (chkSedeBishop) chkSedeBishop.checked = state.bishopSedeVacante;

        const EPARCHY_PRESETS = {
            stamford: { pope: "Francis", patriarch: "Sviatoslav", metro: "Borys", bishop: "Paul" },
            philadelphia: { pope: "Francis", patriarch: "Sviatoslav", metro: "Borys", bishop: "Borys" },
            chicago: { pope: "Francis", patriarch: "Sviatoslav", metro: "Borys", bishop: "Benedict" },
            parma: { pope: "Francis", patriarch: "Sviatoslav", metro: "Borys", bishop: "Bohdan" },
            toronto: { pope: "Francis", patriarch: "Sviatoslav", metro: "Lawrence", bishop: "Bryan" },
            edmonton: { pope: "Francis", patriarch: "Sviatoslav", metro: "Lawrence", bishop: "David" }
        };

        if (optEparchyPreset) {
            optEparchyPreset.addEventListener("change", (e) => {
                const val = e.target.value;
                state.eparchyPreset = val;
                localStorage.setItem("cantor-opt-eparchy-preset", val);
                if (val !== "custom" && EPARCHY_PRESETS[val]) {
                    const p = EPARCHY_PRESETS[val];
                    state.popeName = p.pope;
                    state.popeSedeVacante = false;
                    state.patriarchName = p.patriarch;
                    state.patriarchSedeVacante = false;
                    state.metropolitanName = p.metro;
                    state.metropolitanSedeVacante = false;
                    state.bishopName = p.bishop;
                    state.bishopSedeVacante = false;

                    if (inpPopeName) inpPopeName.value = p.pope;
                    if (chkSedePope) chkSedePope.checked = false;
                    if (inpPatriarchName) inpPatriarchName.value = p.patriarch;
                    if (chkSedePatriarch) chkSedePatriarch.checked = false;
                    if (inpMetroName) inpMetroName.value = p.metro;
                    if (chkSedeMetro) chkSedeMetro.checked = false;
                    if (inpBishopName) inpBishopName.value = p.bishop;
                    if (chkSedeBishop) chkSedeBishop.checked = false;

                    localStorage.setItem("cantor-inp-pope-name", p.pope);
                    localStorage.setItem("cantor-chk-sede-pope", "false");
                    localStorage.setItem("cantor-inp-patriarch-name", p.patriarch);
                    localStorage.setItem("cantor-chk-sede-patriarch", "false");
                    localStorage.setItem("cantor-inp-metro-name", p.metro);
                    localStorage.setItem("cantor-chk-sede-metro", "false");
                    localStorage.setItem("cantor-inp-bishop-name", p.bishop);
                    localStorage.setItem("cantor-chk-sede-bishop", "false");
                }
                if (state.selectedDate) resolveDate(state.selectedDate);
            });
        }

        if (optTempleType) {
            optTempleType.addEventListener("change", (e) => {
                state.templeType = e.target.value;
                localStorage.setItem("cantor-opt-temple-type", e.target.value);
                if (state.selectedDate) resolveDate(state.selectedDate);
            });
        }

        if (optTempleName) {
            optTempleName.addEventListener("input", (e) => {
                state.templeName = e.target.value;
                localStorage.setItem("cantor-opt-temple-name", e.target.value);
            });
            optTempleName.addEventListener("change", (e) => {
                state.templeName = e.target.value;
                localStorage.setItem("cantor-opt-temple-name", e.target.value);
                if (state.selectedDate) resolveDate(state.selectedDate);
            });
        }

        const bindHierarchInput = (element, stateKey, storageKey) => {
            if (!element) return;
            element.addEventListener("change", (e) => {
                const val = element.type === "checkbox" ? e.target.checked : e.target.value;
                state[stateKey] = val;
                localStorage.setItem(storageKey, String(val));
                if (optEparchyPreset && optEparchyPreset.value !== "custom") {
                    optEparchyPreset.value = "custom";
                    state.eparchyPreset = "custom";
                    localStorage.setItem("cantor-opt-eparchy-preset", "custom");
                }
                if (state.selectedDate) resolveDate(state.selectedDate);
            });
        };

        bindHierarchInput(inpPopeName, "popeName", "cantor-inp-pope-name");
        bindHierarchInput(chkSedePope, "popeSedeVacante", "cantor-chk-sede-pope");
        bindHierarchInput(inpPatriarchName, "patriarchName", "cantor-inp-patriarch-name");
        bindHierarchInput(chkSedePatriarch, "patriarchSedeVacante", "cantor-chk-sede-patriarch");
        bindHierarchInput(inpMetroName, "metropolitanName", "cantor-inp-metro-name");
        bindHierarchInput(chkSedeMetro, "metropolitanSedeVacante", "cantor-chk-sede-metro");
        bindHierarchInput(inpBishopName, "bishopName", "cantor-inp-bishop-name");
        bindHierarchInput(chkSedeBishop, "bishopSedeVacante", "cantor-chk-sede-bishop");
    }

    /* ==========================================================================
       ROADMAP & HEALTH EXPLORER
       ========================================================================== */
    let feastSelectBound = false;

    async function loadRoadmapData() {
        const wingsContainer = document.getElementById("wings-progress-container");
        const matrixContainer = document.getElementById("matrix-grid-container");
        const gatesContainer = document.getElementById("gates-table-body");
        const gapsContainer = document.getElementById("gaps-list-container");
        const timelineContainer = document.getElementById("feast-timeline-container");

        if (!wingsContainer || !matrixContainer || !gatesContainer || !gapsContainer || !timelineContainer) {
            return;
        }

        renderPlaceholder(wingsContainer, "Loading wings progress...");
        renderPlaceholder(timelineContainer, "Loading feast timeline...");

        try {
            const currentYear = state.selectedDate ? new Date(state.selectedDate).getFullYear() : new Date().getFullYear();
            const params = new URLSearchParams({
                year: currentYear,
                paschalion: state.paschalion,
                calendar_regime: state.calendarRegime,
                version: state.version,
                calendar_source: state.calendarSource,
                temple_feast: state.templeFeast
            });
            const response = await fetch(`${API_BASE}/api/roadmap?${params.toString()}`);
            if (!response.ok) {
                throw new Error(`HTTP error! status: ${response.status}`);
            }
            const data = await response.json();
            state.roadmapData = data;

            const wingNodes = Object.entries(data.wings || {}).map(([wing, percent]) => {
                const wingLabel = wing.charAt(0).toUpperCase() + wing.slice(1);
                return createEl("div", { className: "wing-progress-item" },
                    createEl("div", { className: "wing-progress-label" },
                        createEl("span", { text: `${wingLabel} Wing` }),
                        createEl("span", { className: "percentage", text: `${percent}%` })
                    ),
                    createEl("div", { className: "progress-bar-bg" },
                        createEl("div", { className: "progress-bar-fill", style: { width: `${percent}%` } })
                    )
                );
            });
            setChildren(wingsContainer, wingNodes);

            const matrixNodes = Object.entries(data.variant_matrix || {}).map(([variant, status]) => {
                const prettyName = variant.split("_").map(w => w.charAt(0).toUpperCase() + w.slice(1)).join(" ");
                let statusClass = "status-incomplete";
                if (status === "completed") statusClass = "status-success";
                else if (status === "stubbed") statusClass = "status-warning";

                return createEl("div", { className: `matrix-card-item ${statusClass}` },
                    createEl("div", { className: "matrix-name", text: prettyName }),
                    createEl("span", { className: "status-badge", text: String(status).toUpperCase() })
                );
            });
            setChildren(matrixContainer, matrixNodes);

            const gateRows = (data.matins_gates || []).map(gate => {
                let statusClass = "status-incomplete";
                let icon = "❌";
                if (gate.status === "completed") {
                    statusClass = "gate-success";
                    icon = "✅";
                } else if (gate.status === "stubbed") {
                    statusClass = "gate-warning";
                    icon = "⚠️";
                }
                return createEl("tr", { className: statusClass },
                    createEl("td", { text: `Gate ${gate.gate}` }),
                    createEl("td", { text: gate.name }),
                    createEl("td", null,
                        createEl("span", { className: "status-text", text: `${icon} ${String(gate.status).toUpperCase()}` })
                    )
                );
            });
            setChildren(gatesContainer, gateRows);

            const gapNodes = (data.unresolved_gaps || []).map(gap => createEl("div", { className: "gap-item alert-warning" },
                createEl("span", { className: "gap-icon", text: "⚠️" }),
                createEl("span", { className: "gap-text", text: String(gap) })
            ));
            setChildren(gapsContainer, gapNodes);

            const feastSelect = document.getElementById("feast-cycle-select");
            if (feastSelect && !feastSelectBound) {
                feastSelectBound = true;
                feastSelect.addEventListener("change", () => {
                    state.activeFeastDayIndex = null;
                    renderFeastTimeline();
                });
            }

            renderFeastTimeline();
            await loadSeasonalRepertoires();
        } catch (err) {
            console.error("Error loading roadmap: ", err);
            renderPlaceholder(wingsContainer, `Error loading: ${err.message}`, { color: "var(--rubric-color)" });
        }
    }

    let repertoireControlsBound = false;

    async function loadSeasonalRepertoires(initialCycle = null, initialPhase = null) {
        const container = document.getElementById("repertoire-items-container");
        const cycleSelect = document.getElementById("repertoire-cycle-select");
        const phaseSelect = document.getElementById("repertoire-phase-select");
        const searchInput = document.getElementById("repertoire-search-input");
        if (!container) return;

        if (!state.repertoiresCatalog) {
            renderPlaceholder(container, "Loading seasonal chant repertoires...");
            try {
                const res = await fetch(`${API_BASE}/api/repertoires`);
                if (!res.ok) throw new Error(`HTTP ${res.status}`);
                state.repertoiresCatalog = await res.json();
            } catch (err) {
                console.error("Error loading seasonal repertoires:", err);
                renderPlaceholder(container, `Error loading seasonal repertoires: ${err.message}`, { color: "var(--rubric-color)" });
                return;
            }
        }

        if (initialCycle && cycleSelect) {
            cycleSelect.value = initialCycle;
        }
        syncRepertoirePhaseOptions();
        if (initialPhase && phaseSelect) {
            phaseSelect.value = String(initialPhase);
        }

        if (!repertoireControlsBound) {
            repertoireControlsBound = true;
            if (cycleSelect) {
                cycleSelect.addEventListener("change", () => {
                    syncRepertoirePhaseOptions();
                    renderSeasonalRepertoireExplorer();
                });
            }
            if (phaseSelect) {
                phaseSelect.addEventListener("change", () => {
                    renderSeasonalRepertoireExplorer();
                });
            }
            if (searchInput) {
                searchInput.addEventListener("input", () => {
                    renderSeasonalRepertoireExplorer();
                });
            }
        }

        renderSeasonalRepertoireExplorer();
    }

    function syncRepertoirePhaseOptions() {
        const cycleSelect = document.getElementById("repertoire-cycle-select");
        const phaseSelect = document.getElementById("repertoire-phase-select");
        if (!cycleSelect || !phaseSelect || !state.repertoiresCatalog) return;

        const selectedCycle = cycleSelect.value;
        const previousPhase = phaseSelect.value;
        const opts = [createEl("option", { value: "ALL", text: "All Phases (1–6)" })];

        if (selectedCycle !== "ALL") {
            const cycleObj = (state.repertoiresCatalog.cycles || []).find(c => c.cycle_id === selectedCycle);
            if (cycleObj && Array.isArray(cycleObj.phases)) {
                cycleObj.phases.forEach(p => {
                    opts.push(createEl("option", {
                        value: String(p.phase),
                        text: `Phase ${p.phase} — ${p.phase_name} (${p.item_count})`
                    }));
                });
            }
        } else {
            for (let p = 1; p <= 6; p++) {
                opts.push(createEl("option", { value: String(p), text: `Phase ${p}` }));
            }
        }
        setChildren(phaseSelect, opts);
        if ([...phaseSelect.options].some(o => o.value === previousPhase)) {
            phaseSelect.value = previousPhase;
        } else {
            phaseSelect.value = "ALL";
        }
    }

    function renderSeasonalRepertoireExplorer() {
        const container = document.getElementById("repertoire-items-container");
        const cycleSelect = document.getElementById("repertoire-cycle-select");
        const phaseSelect = document.getElementById("repertoire-phase-select");
        const searchInput = document.getElementById("repertoire-search-input");
        const summaryBadges = document.getElementById("repertoire-summary-badges");
        if (!container || !state.repertoiresCatalog) return;

        const selectedCycle = cycleSelect ? cycleSelect.value : "ALL";
        const selectedPhase = phaseSelect ? phaseSelect.value : "ALL";
        const queryText = (searchInput ? searchInput.value : "").trim().toLowerCase();

        const matchedItems = [];
        (state.repertoiresCatalog.cycles || []).forEach(cycle => {
            if (selectedCycle !== "ALL" && cycle.cycle_id !== selectedCycle) return;
            (cycle.items || []).forEach(item => {
                if (selectedPhase !== "ALL" && String(item.phase) !== String(selectedPhase)) return;
                if (queryText) {
                    const haystack = [
                        item.id,
                        item.title_en,
                        item.title_cyr,
                        item.genre,
                        item.tone,
                        item.station,
                        item.phase_name
                    ].filter(Boolean).join(" ").toLowerCase();
                    if (!haystack.includes(queryText)) return;
                }
                matchedItems.push(item);
            });
        });

        if (summaryBadges) {
            setChildren(
                summaryBadges,
                createEl("span", {
                    className: "badge-tone",
                    text: `${matchedItems.length} / ${state.repertoiresCatalog.total_canonical_items || 140} Chants Shown`
                }),
                createEl("span", {
                    className: "badge-eothinon",
                    text: `${state.repertoiresCatalog.total_cycles || 5} Cycles (30 Phases)`
                })
            );
        }

        if (matchedItems.length === 0) {
            renderPlaceholder(container, "No seasonal chants match the current filter criteria.");
            return;
        }

        const cards = matchedItems.map((item, idx) => {
            const isOpen = idx === 0 && matchedItems.length <= 8;
            const phaseName = item.phase_name || `Phase ${item.phase}`;

            const bodyChildren = [
                createEl("div", null,
                    createEl("strong", { text: "Liturgical Station:" }),
                    ` ${item.station || ""} — `,
                    createEl("em", { text: phaseName })
                )
            ];
            if (item.why_picked) {
                bodyChildren.push(createEl("div", null,
                    createEl("strong", { text: "Selection Rationale:" }),
                    ` ${item.why_picked}`
                ));
            }
            if (item.epistemic_badge) {
                bodyChildren.push(createEl("div", null,
                    createEl("strong", { text: "Tradition Witness Category:" }),
                    ` ${item.epistemic_badge}`
                ));
            }

            bodyChildren.push(
                createEl("div", { className: "repertoire-pillar-box" },
                    createEl("div", { className: "repertoire-pillar-title", text: "Pillar 1 — Typikon Rubrics (2010 Lviv & 1899 Dolnytsky)" }),
                    createEl("div", { text: item.typikon_rubrics || "" })
                ),
                createEl("div", { className: "repertoire-pillar-box" },
                    createEl("div", { className: "repertoire-pillar-title", text: "Pillar 2 — Manuscript Witnesses & Print Benchmarks (1598–1904)" }),
                    createEl("div", null, createEl("strong", { text: "Primary Exemplar:" }), ` ${item.primary_exemplar || ""}`),
                    createEl("div", null, createEl("strong", { text: "Parallel Witnesses:" }), ` ${item.parallel_witnesses || ""}`),
                    createEl("div", null, createEl("strong", { text: "Print Benchmarks:" }), ` ${item.print_benchmarks || ""}`)
                ),
                createEl("div", { className: "repertoire-pillar-box" },
                    createEl("div", { className: "repertoire-pillar-title", text: "Pillar 3 — Performance Practice & Reference Editions" }),
                    createEl("div", { text: item.discography_and_scores || "" })
                )
            );

            return createEl("details", { className: "repertoire-item-card", open: isOpen },
                createEl("summary", { className: "repertoire-item-summary" },
                    createEl("div", { className: "repertoire-item-title-block" },
                        createEl("span", { className: "badge-rank rank-major", text: item.id || "" }),
                        createEl("span", { text: item.title_en || item.id || "" }),
                        item.title_cyr ? createEl("span", { className: "repertoire-item-cyr", text: `(${item.title_cyr})` }) : null
                    ),
                    createEl("div", { className: "repertoire-item-meta-badges" },
                        createEl("span", { className: "badge badge-category", text: item.genre || "Chant" }),
                        item.tone ? createEl("span", { className: "badge-tone", text: item.tone }) : null,
                        createEl("span", { className: "badge-eothinon", text: `Phase ${item.phase}` })
                    )
                ),
                createEl("div", { className: "repertoire-item-body" }, bodyChildren)
            );
        });

        setChildren(container, cards);
    }

    function renderFeastTimeline() {
        const timelineContainer = document.getElementById("feast-timeline-container");
        const detailsPane = document.getElementById("feast-details-pane");
        const feastSelect = document.getElementById("feast-cycle-select");

        if (!timelineContainer || !state.roadmapData) return;

        const activeFeastKey = feastSelect ? feastSelect.value : "nativity_theotokos";
        const feastCycle = state.roadmapData.feast_cycles && state.roadmapData.feast_cycles[activeFeastKey];
        if (!feastCycle) return;

        const blocks = (feastCycle.days || []).map((day, index) => {
            const isFeast = day.type === "feast";
            const activeClass = state.activeFeastDayIndex === index ? " active" : "";
            const shortName = String(day.name || "")
                .replace("Nativity of the ", "")
                .replace("Apodosis (Leave-taking) of the ", "")
                .replace("Most Holy ", "");

            const blockEl = createEl("div", {
                className: `timeline-block ${day.type}${isFeast ? " feast-day" : ""}${activeClass}`,
                attrs: { "data-index": String(index) }
            },
                createEl("div", { className: "timeline-label", text: day.label || "" }),
                createEl("div", { className: "timeline-name-short", text: shortName }),
                createEl("div", { className: "timeline-type-badge", text: String(day.type || "").toUpperCase() })
            );
            blockEl.addEventListener("click", () => {
                state.activeFeastDayIndex = index;
                renderFeastTimelineDetails(day);
                renderFeastTimeline();
            });
            return blockEl;
        });

        setChildren(timelineContainer, blocks);

        if (state.activeFeastDayIndex !== null && feastCycle.days[state.activeFeastDayIndex]) {
            renderFeastTimelineDetails(feastCycle.days[state.activeFeastDayIndex]);
        } else if (detailsPane) {
            setChildren(detailsPane, createEl("div", { className: "details-placeholder" },
                createEl("span", { className: "timeline-finger-icon", text: "👈" }),
                " Click a timeline block above to inspect fixed vs. relative components."
            ));
        }
    }

    function renderFeastTimelineDetails(day) {
        const detailsPane = document.getElementById("feast-details-pane");
        if (!detailsPane) return;

        const jumpBtn = createEl("button", {
            className: "btn btn-primary btn-sm",
            id: "btn-feast-jump-resolve",
            attrs: { "data-date": day.date },
            text: `📅 Resolve Service for ${day.date}`
        });
        jumpBtn.addEventListener("click", () => {
            switchTab("tab-calendar");
            resolveDate(day.date);
        });

        setChildren(detailsPane, createEl("div", { className: "feast-details-content glass-container" },
            createEl("div", { className: "details-header" },
                createEl("span", { className: `details-badge ${day.type}`, text: String(day.type || "").toUpperCase() }),
                createEl("h4", { text: day.name || "" }),
                createEl("div", { className: "details-meta" },
                    "Date: ", createEl("strong", { text: day.date || "" }),
                    " | Rank: ", createEl("strong", { text: day.rank || "" }),
                    " | Tone: ", createEl("strong", { text: String(day.tone_override || "") })
                )
            ),
            createEl("div", { className: "details-split-view" },
                createEl("div", { className: "details-col fixed-col" },
                    createEl("h5", { text: "🛡️ Fixed (Festal) Stichera & Canons" }),
                    createEl("p", {
                        className: "fixed-desc",
                        text: "These texts belong directly to the feast and remain constant throughout the cycle:"
                    }),
                    createEl("div", { className: "fixed-content-box", text: day.fixed_text || "" })
                ),
                createEl("div", { className: "details-col relative-col" },
                    createEl("h5", { text: "🔄 Relative (Weekday/Tone) Variables" }),
                    createEl("p", {
                        className: "relative-desc",
                        text: "These elements adapt to the specific day of the week, Tone of the week, and other saint intersections:"
                    }),
                    createEl("div", { className: "relative-content-box", text: day.relative_rule || "" })
                )
            ),
            createEl("div", { className: "details-action-row" }, jumpBtn)
        ));
    }

    /* ==========================================================================
       IDE-STYLE REFERENCE PANEL LAYOUT SYSTEM
       ========================================================================== */
    function updateReferenceLayout() {
        const mainPanel = document.getElementById("main-document-panel");
        const refPanel = document.getElementById("reference-panel");
        const refResize = document.getElementById("reference-resize");
        const btnToggleRef = document.getElementById("btn-toggle-reference");

        if (!mainPanel || !refPanel || !refResize || !btnToggleRef) return;

        const isOpen = state.referenceOpen;
        localStorage.setItem("cantor-reference-open", isOpen);

        if (isOpen) {
            refPanel.classList.remove("collapsed");
            refResize.style.display = "block";
            btnToggleRef.textContent = "Reference ▶";
            btnToggleRef.title = "Hide Service Rubrics Panel";
            btnToggleRef.classList.add("active");

            const savedPercent = localStorage.getItem("cantor-reference-percent") || "40";
            const percent = parseFloat(savedPercent);

            mainPanel.style.width = (100 - percent) + "%";
            mainPanel.style.maxWidth = (100 - percent) + "%";
            refPanel.style.width = percent + "%";
            refPanel.style.maxWidth = percent + "%";
        } else {
            refPanel.classList.add("collapsed");
            refResize.style.display = "none";
            btnToggleRef.textContent = "◀ Reference";
            btnToggleRef.title = "Show Service Rubrics Panel";
            btnToggleRef.classList.remove("active");

            mainPanel.style.width = "100%";
            mainPanel.style.maxWidth = "100%";
        }
    }

    function initReferencePanel() {
        const btnToggleRef = document.getElementById("btn-toggle-reference");
        const btnCloseRef = document.getElementById("btn-close-reference");

        if (btnToggleRef) {
            btnToggleRef.addEventListener("click", () => {
                state.referenceOpen = !state.referenceOpen;
                updateReferenceLayout();
            });
        }

        if (btnCloseRef) {
            btnCloseRef.addEventListener("click", () => {
                state.referenceOpen = false;
                updateReferenceLayout();
            });
        }

        updateReferenceLayout();
    }

    function initReferenceResize() {
        const sidebarResize = document.getElementById("main-sidebar-resize");
        const contextCol = document.querySelector(".context-col");

        const refResize = document.getElementById("reference-resize");
        const contentWrapper = document.querySelector(".document-content-wrapper");
        const mainPanel = document.getElementById("main-document-panel");
        const refPanel = document.getElementById("reference-panel");

        if (!sidebarResize || !contextCol) return;

        const savedSidebarWidth = localStorage.getItem("cantor-sidebar-width");
        if (savedSidebarWidth) {
            contextCol.style.width = savedSidebarWidth + "px";
            contextCol.style.maxWidth = "none";
            contextCol.style.minWidth = "200px";
        }

        sidebarResize.addEventListener("mousedown", (e) => {
            e.preventDefault();
            document.body.classList.add("dragging-active");
            sidebarResize.classList.add("dragging");

            const startX = e.clientX;
            const startWidth = contextCol.getBoundingClientRect().width;

            function onMouseMove(moveEvent) {
                const deltaX = moveEvent.clientX - startX;
                let newWidth = startWidth + deltaX;
                if (newWidth < 200) newWidth = 200;
                if (newWidth > 600) newWidth = 600;
                contextCol.style.width = newWidth + "px";
                contextCol.style.maxWidth = "none";
                contextCol.style.minWidth = "200px";
            }

            function onMouseUp() {
                document.body.classList.remove("dragging-active");
                sidebarResize.classList.remove("dragging");
                const finalWidth = contextCol.getBoundingClientRect().width;
                localStorage.setItem("cantor-sidebar-width", Math.round(finalWidth));
                document.removeEventListener("mousemove", onMouseMove);
                document.removeEventListener("mouseup", onMouseUp);
            }

            document.addEventListener("mousemove", onMouseMove);
            document.addEventListener("mouseup", onMouseUp);
        });

        if (refResize && contentWrapper && mainPanel && refPanel) {
            refResize.addEventListener("mousedown", (e) => {
                if (!state.referenceOpen) return;

                e.preventDefault();
                document.body.classList.add("dragging-active");
                refResize.classList.add("dragging");

                const startX = e.clientX;
                const containerWidth = contentWrapper.getBoundingClientRect().width;
                const startMainWidth = mainPanel.getBoundingClientRect().width;

                function onMouseMove(moveEvent) {
                    const deltaX = moveEvent.clientX - startX;
                    const newMainWidth = startMainWidth + deltaX;
                    let mainPercent = (newMainWidth / containerWidth) * 100;
                    if (mainPercent < 50) mainPercent = 50;
                    if (mainPercent > 80) mainPercent = 80;
                    const refPercent = 100 - mainPercent;

                    mainPanel.style.width = mainPercent + "%";
                    mainPanel.style.maxWidth = mainPercent + "%";
                    refPanel.style.width = refPercent + "%";
                    refPanel.style.maxWidth = refPercent + "%";
                }

                function onMouseUp() {
                    document.body.classList.remove("dragging-active");
                    refResize.classList.remove("dragging");
                    const finalRefPercent = (refPanel.getBoundingClientRect().width / contentWrapper.getBoundingClientRect().width) * 100;
                    localStorage.setItem("cantor-reference-percent", finalRefPercent.toFixed(2));
                    document.removeEventListener("mousemove", onMouseMove);
                    document.removeEventListener("mouseup", onMouseUp);
                }

                document.addEventListener("mousemove", onMouseMove);
                document.addEventListener("mouseup", onMouseUp);
            });
        }
    }

    /* ==========================================================================
       PARISH PROFILE MANAGER SYSTEM
       ========================================================================== */
    function initProfiles() {
        const optProfile = document.getElementById("opt-profile");
        const btnSaveProfile = document.getElementById("btn-save-profile");
        const btnDeleteProfile = document.getElementById("btn-delete-profile");

        if (!optProfile || !btnSaveProfile || !btnDeleteProfile) return;

        function renderProfileDropdown() {
            const opts = [createEl("option", { value: "default", text: "Default Profile" })];
            Object.keys(state.profiles).forEach(pName => {
                opts.push(createEl("option", { value: pName, text: pName }));
            });
            setChildren(optProfile, opts);
            optProfile.value = state.activeProfile;
        }

        btnSaveProfile.addEventListener("click", () => {
            const pName = prompt("Enter a name for this Parish Profile (e.g. St. Nicholas - Julian):");
            if (!pName) return;
            const cleanName = pName.trim();
            if (!cleanName || cleanName === "default") {
                showToast("Invalid profile name.");
                return;
            }

            state.profiles[cleanName] = {
                paschalion: state.paschalion,
                calendarRegime: state.calendarRegime,
                version: state.version,
                splitRecensions: state.splitRecensions,
                ordinariesRecension: state.ordinariesRecension,
                propersRecension: state.propersRecension,
                strictCorpusMode: state.strictCorpusMode,
                calendarSource: state.calendarSource,
                templeFeast: state.templeFeast,
                templeName: state.templeName,
                templeType: state.templeType,
                eparchyPreset: state.eparchyPreset,
                popeName: state.popeName,
                popeSedeVacante: state.popeSedeVacante,
                patriarchName: state.patriarchName,
                patriarchSedeVacante: state.patriarchSedeVacante,
                metropolitanName: state.metropolitanName,
                metropolitanSedeVacante: state.metropolitanSedeVacante,
                bishopName: state.bishopName,
                bishopSedeVacante: state.bishopSedeVacante,
                digestMode: state.digestMode,
                includeCeremonial: state.includeCeremonial
            };

            localStorage.setItem("cantor-profiles", JSON.stringify(state.profiles));
            state.activeProfile = cleanName;
            localStorage.setItem("cantor-active-profile", cleanName);

            renderProfileDropdown();
            showToast(`Profile "${cleanName}" saved.`);
        });

        btnDeleteProfile.addEventListener("click", () => {
            if (state.activeProfile === "default") {
                showToast("Cannot delete the Default Profile.");
                return;
            }
            if (!confirm(`Are you sure you want to delete the profile "${state.activeProfile}"?`)) {
                return;
            }

            const oldName = state.activeProfile;
            delete state.profiles[oldName];
            localStorage.setItem("cantor-profiles", JSON.stringify(state.profiles));
            state.activeProfile = "default";
            localStorage.setItem("cantor-active-profile", "default");

            renderProfileDropdown();
            applyProfileSettings("default");
            showToast(`Profile "${oldName}" deleted.`);
        });

        optProfile.addEventListener("change", (e) => {
            const pName = e.target.value;
            state.activeProfile = pName;
            localStorage.setItem("cantor-active-profile", pName);
            applyProfileSettings(pName);
        });

        function applyProfileSettings(pName) {
            let config = {
                paschalion: "gregorian",
                calendarRegime: "typikon_2010",
                version: "royal_doors",
                splitRecensions: false,
                ordinariesRecension: "royal_doors",
                propersRecension: "royal_doors",
                strictCorpusMode: false,
                calendarSource: "default",
                templeFeast: "",
                templeName: "St. Nicholas",
                templeType: "saint",
                eparchyPreset: "stamford",
                popeName: "Francis",
                popeSedeVacante: false,
                patriarchName: "Sviatoslav",
                patriarchSedeVacante: false,
                metropolitanName: "Borys",
                metropolitanSedeVacante: false,
                bishopName: "Paul",
                bishopSedeVacante: false,
                digestMode: "full",
                includeCeremonial: false
            };

            if (pName !== "default" && state.profiles[pName]) {
                config = Object.assign({}, config, state.profiles[pName]);
            }

            if (config.version === "lviv") {
                config.version = "royal_doors";
            }

            state.paschalion = config.paschalion;
            state.calendarRegime = config.calendarRegime || "typikon_2010";
            state.version = config.version;
            state.splitRecensions = config.splitRecensions === true;
            state.ordinariesRecension = state.splitRecensions ? (config.ordinariesRecension || config.version) : config.version;
            state.propersRecension = state.splitRecensions ? (config.propersRecension || config.version) : config.version;
            state.strictCorpusMode = config.strictCorpusMode === true;
            state.calendarSource = config.calendarSource || "default";
            state.templeFeast = config.templeFeast || "";
            state.templeName = config.templeName || "St. Nicholas";
            state.templeType = config.templeType || "saint";
            state.eparchyPreset = config.eparchyPreset || "stamford";
            state.popeName = config.popeName || "Francis";
            state.popeSedeVacante = config.popeSedeVacante === true;
            state.patriarchName = config.patriarchName || "Sviatoslav";
            state.patriarchSedeVacante = config.patriarchSedeVacante === true;
            state.metropolitanName = config.metropolitanName || "Borys";
            state.metropolitanSedeVacante = config.metropolitanSedeVacante === true;
            state.bishopName = config.bishopName || "Paul";
            state.bishopSedeVacante = config.bishopSedeVacante === true;
            state.digestMode = config.digestMode || "full";
            state.includeCeremonial = config.includeCeremonial === true;

            localStorage.setItem("cantor-opt-paschalion", config.paschalion);
            localStorage.setItem("cantor-opt-calendar-regime", state.calendarRegime);
            localStorage.setItem("cantor-opt-version", config.version);
            localStorage.setItem("cantor-opt-split-recension", String(state.splitRecensions));
            localStorage.setItem("cantor-opt-ordinaries-recension", state.ordinariesRecension);
            localStorage.setItem("cantor-opt-propers-recension", state.propersRecension);
            localStorage.setItem("cantor-opt-strict-corpus", String(state.strictCorpusMode));
            localStorage.setItem("cantor-opt-calendar-source", state.calendarSource);
            localStorage.setItem("cantor-opt-temple-feast", state.templeFeast);
            localStorage.setItem("cantor-opt-temple-name", state.templeName);
            localStorage.setItem("cantor-opt-temple-type", state.templeType);
            localStorage.setItem("cantor-opt-eparchy-preset", state.eparchyPreset);
            localStorage.setItem("cantor-inp-pope-name", state.popeName);
            localStorage.setItem("cantor-chk-sede-pope", String(state.popeSedeVacante));
            localStorage.setItem("cantor-inp-patriarch-name", state.patriarchName);
            localStorage.setItem("cantor-chk-sede-patriarch", String(state.patriarchSedeVacante));
            localStorage.setItem("cantor-inp-metro-name", state.metropolitanName);
            localStorage.setItem("cantor-chk-sede-metro", String(state.metropolitanSedeVacante));
            localStorage.setItem("cantor-inp-bishop-name", state.bishopName);
            localStorage.setItem("cantor-chk-sede-bishop", String(state.bishopSedeVacante));
            localStorage.setItem("cantor-opt-digest-mode", state.digestMode);
            localStorage.setItem("cantor-opt-include-ceremonial", state.includeCeremonial);

            const optPaschalionGreg = document.getElementById("opt-paschalion-gregorian");
            const optPaschalionJul = document.getElementById("opt-paschalion-julian");
            const optVersion = document.getElementById("opt-version");
            const optCalendarSource = document.getElementById("opt-calendar-source");
            const optTempleFeast = document.getElementById("opt-temple-feast");
            const optTempleType = document.getElementById("opt-temple-type");
            const optTempleName = document.getElementById("opt-temple-name");
            const optEparchyPreset = document.getElementById("opt-eparchy-preset");
            const inpPopeName = document.getElementById("inp-pope-name");
            const chkSedePope = document.getElementById("chk-sede-pope");
            const inpPatriarchName = document.getElementById("inp-patriarch-name");
            const chkSedePatriarch = document.getElementById("chk-sede-patriarch");
            const inpMetroName = document.getElementById("inp-metro-name");
            const chkSedeMetro = document.getElementById("chk-sede-metro");
            const inpBishopName = document.getElementById("inp-bishop-name");
            const chkSedeBishop = document.getElementById("chk-sede-bishop");
            const optDigestFull = document.getElementById("opt-digest-full");
            const optDigestQuick = document.getElementById("opt-digest-quick");
            const optIncludeCeremonial = document.getElementById("opt-include-ceremonial");

            if (optPaschalionGreg && optPaschalionJul) {
                if (config.paschalion === "julian") optPaschalionJul.checked = true;
                else optPaschalionGreg.checked = true;
            }
            if (optVersion) optVersion.value = config.version;
            if (optCalendarSource) optCalendarSource.value = state.calendarSource;
            if (optTempleFeast) optTempleFeast.value = state.templeFeast;
            if (optTempleType) optTempleType.value = state.templeType;
            if (optTempleName) optTempleName.value = state.templeName;
            if (optEparchyPreset) optEparchyPreset.value = state.eparchyPreset;
            if (inpPopeName) inpPopeName.value = state.popeName;
            if (chkSedePope) chkSedePope.checked = state.popeSedeVacante;
            if (inpPatriarchName) inpPatriarchName.value = state.patriarchName;
            if (chkSedePatriarch) chkSedePatriarch.checked = state.patriarchSedeVacante;
            if (inpMetroName) inpMetroName.value = state.metropolitanName;
            if (chkSedeMetro) chkSedeMetro.checked = state.metropolitanSedeVacante;
            if (inpBishopName) inpBishopName.value = state.bishopName;
            if (chkSedeBishop) chkSedeBishop.checked = state.bishopSedeVacante;
            if (optDigestFull && optDigestQuick) {
                if (config.digestMode === "quick") optDigestQuick.checked = true;
                else optDigestFull.checked = true;
            }
            if (optIncludeCeremonial) {
                optIncludeCeremonial.checked = state.includeCeremonial;
            }

            syncRecensionToolbarControls();
            updateRecensionBadge();

            if (state.selectedDate) {
                resolveDate(state.selectedDate);
            }
        }

        renderProfileDropdown();
    }

    /* ==========================================================================
       FONT SCALER & TYPOGRAPHY SYSTEM
       ========================================================================== */
    function initFontScaler() {
        const btnFontDec = document.getElementById("btn-font-dec");
        const btnFontInc = document.getElementById("btn-font-inc");
        const btnFontReset = document.getElementById("btn-font-reset");
        const modalFontDec = document.getElementById("modal-font-dec");
        const modalFontInc = document.getElementById("modal-font-inc");
        const modalFontReset = document.getElementById("modal-font-reset");

        let currentScale = parseFloat(localStorage.getItem("cantor-font-scale") || "1.0");

        function applyScale(scale) {
            currentScale = Math.round(scale * 100) / 100;
            document.documentElement.style.setProperty("--font-scale-modifier", currentScale);
            localStorage.setItem("cantor-font-scale", currentScale);
            const text = `${Math.round(currentScale * 100)}%`;
            if (btnFontReset) btnFontReset.textContent = text;
            if (modalFontReset) modalFontReset.textContent = text;
        }

        const handleDec = () => {
            if (currentScale > 0.75) applyScale(currentScale - 0.1);
        };
        const handleInc = () => {
            if (currentScale < 1.6) applyScale(currentScale + 0.1);
        };
        const handleReset = () => applyScale(1.0);

        if (btnFontDec) btnFontDec.addEventListener("click", handleDec);
        if (btnFontInc) btnFontInc.addEventListener("click", handleInc);
        if (btnFontReset) btnFontReset.addEventListener("click", handleReset);
        if (modalFontDec) modalFontDec.addEventListener("click", handleDec);
        if (modalFontInc) modalFontInc.addEventListener("click", handleInc);
        if (modalFontReset) modalFontReset.addEventListener("click", handleReset);

        applyScale(currentScale);
    }

    /* ==========================================================================
       KLIEROS STAND MODE & SCREEN WAKE LOCK SYSTEM
       ========================================================================== */
    let wakeLockSentinel = null;

    async function toggleStandMode() {
        const isStand = document.body.classList.toggle("stand-mode");
        const standBtn = document.getElementById("btn-stand-mode");
        const mobileStandBtn = document.getElementById("mobile-stand-btn");

        if (isStand) {
            if (standBtn) standBtn.textContent = "🎚️ Exit Stand";
            if (mobileStandBtn) mobileStandBtn.textContent = "✕";

            try {
                if ("wakeLock" in navigator) {
                    wakeLockSentinel = await navigator.wakeLock.request("screen");
                    wakeLockSentinel.addEventListener("release", () => {
                        wakeLockSentinel = null;
                    });
                }
            } catch (err) {
                console.warn("[Stand Mode] Wake lock request failed:", err);
            }

            showToast("Klieros Stand Mode active. Screen sleep disabled.");
        } else {
            if (standBtn) standBtn.textContent = "🎚️ Stand Mode";
            if (mobileStandBtn) mobileStandBtn.textContent = "🎚️";

            if (wakeLockSentinel) {
                try {
                    await wakeLockSentinel.release();
                } catch (e) {}
                wakeLockSentinel = null;
            }

            showToast("Exited Stand Mode.");
        }
    }

    function initStandMode() {
        const standBtn = document.getElementById("btn-stand-mode");
        const mobileStandBtn = document.getElementById("mobile-stand-btn");

        if (standBtn) standBtn.addEventListener("click", toggleStandMode);
        if (mobileStandBtn) mobileStandBtn.addEventListener("click", toggleStandMode);

        window.addEventListener("keydown", (e) => {
            if (e.key === "Escape" && document.body.classList.contains("stand-mode")) {
                toggleStandMode();
            }
        });
    }

    /* ==========================================================================
       LITURGICAL CONTEXT SIDEBAR TOGGLE SYSTEM
       ========================================================================== */
    function initContextToggle() {
        const btnToggleContext = document.getElementById("btn-toggle-context");
        const contextCol = document.querySelector(".context-col");
        const resizeHandle = document.getElementById("main-sidebar-resize");

        if (!btnToggleContext || !contextCol) return;

        let isOpen = localStorage.getItem("cantor-context-open") !== "false";

        function updateContextUI() {
            contextCol.classList.toggle("collapsed", !isOpen);
            if (resizeHandle) {
                resizeHandle.classList.toggle("collapsed", !isOpen);
            }
            btnToggleContext.textContent = isOpen ? "◀ Context" : "▶ Context";
            btnToggleContext.title = isOpen ? "Hide Liturgical Context Panel" : "Show Liturgical Context Panel";
            btnToggleContext.classList.toggle("active", isOpen);
            localStorage.setItem("cantor-context-open", isOpen);
        }

        btnToggleContext.addEventListener("click", () => {
            isOpen = !isOpen;
            updateContextUI();
        });

        updateContextUI();
    }

    // Initialize systems
    initTheme();
    initFontScaler();
    initStandMode();
    initContextToggle();
});
