/* AatmaKosh Unified Interaction Module */

document.addEventListener("DOMContentLoaded", () => {
    initWikiLinkHoverCards();
    initComposeAutocomplete();
    initDraftAutosave();
    initIntentBox();
});

/* --- WikiLink Hover Cards --- */
function initWikiLinkHoverCards() {
    const wikilinks = document.querySelectorAll("a.wikilink");
    if (wikilinks.length === 0) return;

    // Create a global hover card element if it doesn't exist
    let hoverCard = document.getElementById("wikilink-hover-card");
    if (!hoverCard) {
        hoverCard = document.createElement("div");
        hoverCard.id = "wikilink-hover-card";
        hoverCard.className = "hover-card";
        document.body.appendChild(hoverCard);
    }

    let hideTimeout;

    wikilinks.forEach(link => {
        const slug = link.dataset.slug;
        if (!slug) return;

        link.addEventListener("mouseenter", (e) => {
            clearTimeout(hideTimeout);
            
            // Fetch preview data
            fetch(`/api/hover-card/${slug}`)
                .then(res => {
                    if (!res.ok) throw new Error("Not found");
                    return res.json();
                })
                .then(data => {
                    // Update card content
                    hoverCard.innerHTML = `
                        <div class="hover-card-title">${data.title}</div>
                        <div class="hover-card-meta">
                            <span class="meta-pill" style="background-color: var(--color-${data.type.toLowerCase()}, var(--color-default))">${data.type}</span>
                            <span>Confidence: ${(data.confidence * 100).toFixed(0)}%</span>
                            <span>Status: ${data.status}</span>
                        </div>
                        <div class="hover-card-body">${data.preview}</div>
                    `;
                    
                    // Position card
                    const rect = link.getBoundingClientRect();
                    const x = rect.left + window.scrollX;
                    const y = rect.bottom + window.scrollY + 8;
                    
                    hoverCard.style.left = `${x}px`;
                    hoverCard.style.top = `${y}px`;
                    hoverCard.style.opacity = "1";
                })
                .catch(err => {
                    // Fail silently or show simplified slug card
                    hoverCard.innerHTML = `
                        <div class="hover-card-title">${slug.replace(/-/g, ' ')}</div>
                        <div class="hover-card-body">Click to explore or create this connection.</div>
                    `;
                    const rect = link.getBoundingClientRect();
                    hoverCard.style.left = `${rect.left + window.scrollX}px`;
                    hoverCard.style.top = `${rect.bottom + window.scrollY + 8}px`;
                    hoverCard.style.opacity = "1";
                });
        });

        link.addEventListener("mouseleave", () => {
            hideTimeout = setTimeout(() => {
                hoverCard.style.opacity = "0";
            }, 300);
        });
    });

    hoverCard.addEventListener("mouseenter", () => {
        clearTimeout(hideTimeout);
    });

    hoverCard.addEventListener("mouseleave", () => {
        hoverCard.style.opacity = "0";
    });
}

/* --- Compose Editor Autocomplete Helper --- */
function initComposeAutocomplete() {
    const editor = document.getElementById("body-content-editor");
    if (!editor) return;

    // Create dropdown container
    let dropdown = document.getElementById("editor-autocomplete-dropdown");
    if (!dropdown) {
        dropdown = document.createElement("ul");
        dropdown.id = "editor-autocomplete-dropdown";
        dropdown.className = "autocomplete-list";
        dropdown.style.display = "none";
        // Append near editor container
        editor.parentNode.appendChild(dropdown);
    }

    let activeIndex = -1;
    let suggestions = [];
    let queryStartIndex = -1;

    editor.addEventListener("input", (e) => {
        const cursor = editor.selectionStart;
        const textBeforeCursor = editor.value.substring(0, cursor);
        
        // Find last unclosed [[
        const lastWikiOpen = textBeforeCursor.lastIndexOf("[[");
        const lastWikiClose = textBeforeCursor.lastIndexOf("]]");
        
        if (lastWikiOpen !== -1 && lastWikiOpen > lastWikiClose) {
            queryStartIndex = lastWikiOpen;
            const query = textBeforeCursor.substring(lastWikiOpen + 2);
            
            // Extract type scope if present (e.g. [[Supports:free-will -> free-will)
            let searchQuery = query;
            const colonIndex = query.indexOf(":");
            if (colonIndex !== -1) {
                searchQuery = query.substring(colonIndex + 1);
            }
            
            fetchAutocomplete(searchQuery);
        } else {
            hideDropdown();
        }
    });

    // Handle keys: Up, Down, Enter, Escape
    editor.addEventListener("keydown", (e) => {
        if (dropdown.style.display === "none") return;

        const items = dropdown.querySelectorAll(".autocomplete-item");

        if (e.key === "ArrowDown") {
            e.preventDefault();
            activeIndex = (activeIndex + 1) % items.length;
            highlightItem(items);
        } else if (e.key === "ArrowUp") {
            e.preventDefault();
            activeIndex = (activeIndex - 1 + items.length) % items.length;
            highlightItem(items);
        } else if (e.key === "Enter") {
            if (activeIndex !== -1) {
                e.preventDefault();
                selectItem(suggestions[activeIndex]);
            }
        } else if (e.key === "Escape") {
            e.preventDefault();
            hideDropdown();
        }
    });

    function fetchAutocomplete(q) {
        // Strip out display text pipes if user typing e.g. [[slug|label
        const pipeIndex = q.indexOf("|");
        const cleanQuery = pipeIndex !== -1 ? q.substring(0, pipeIndex) : q;
        
        fetch(`/api/autocomplete?q=${encodeURIComponent(cleanQuery)}`)
            .then(res => res.json())
            .then(data => {
                suggestions = data;
                renderDropdown(data);
            });
    }

    function renderDropdown(items) {
        if (items.length === 0) {
            hideDropdown();
            return;
        }

        dropdown.innerHTML = "";
        items.forEach((item, index) => {
            const li = document.createElement("li");
            li.className = "autocomplete-item";
            li.innerHTML = `
                <span>${item.title}</span>
                <span class="autocomplete-type">${item.type}</span>
            `;
            li.addEventListener("click", () => {
                selectItem(item);
            });
            dropdown.appendChild(li);
        });

        // Position dropdown right below cursor or container
        dropdown.style.display = "block";
        activeIndex = -1;
    }

    function highlightItem(items) {
        items.forEach((item, idx) => {
            if (idx === activeIndex) {
                item.classList.add("active");
                item.scrollIntoView({ block: "nearest" });
            } else {
                item.classList.remove("active");
            }
        });
    }

    function selectItem(item) {
        const cursor = editor.selectionStart;
        const textBeforeOpen = editor.value.substring(0, queryStartIndex);
        const textAfterCursor = editor.value.substring(cursor);
        
        // Preserve link prefix if typing [[Supports:something
        const currentWikiText = editor.value.substring(queryStartIndex + 2, cursor);
        const colonIndex = currentWikiText.indexOf(":");
        let prefix = "";
        if (colonIndex !== -1) {
            prefix = currentWikiText.substring(0, colonIndex + 1);
        }

        const inserted = `[[${prefix}${item.slug}]]`;
        editor.value = textBeforeOpen + inserted + textAfterCursor;
        
        // Put cursor right after the inserted wikilink
        const newCursorPos = queryStartIndex + inserted.length;
        editor.setSelectionRange(newCursorPos, newCursorPos);
        editor.focus();
        
        hideDropdown();
    }

    function hideDropdown() {
        dropdown.style.display = "none";
        activeIndex = -1;
        suggestions = [];
    }
}

/* --- Asynchronous Draft Autosave --- */
function initDraftAutosave() {
    const editor = document.getElementById("body-content-editor");
    if (!editor) return;

    const entryId = editor.dataset.entryId || "new_entry";
    const autosaveKey = `aatmakosh_draft_${entryId}`;
    const restoreBtnContainer = document.getElementById("restore-draft-container");

    // Load saved draft alert if it exists and is newer
    const savedDraft = localStorage.getItem(autosaveKey);
    if (savedDraft && savedDraft !== editor.value) {
        if (restoreBtnContainer) {
            restoreBtnContainer.style.display = "block";
            const restoreBtn = document.getElementById("btn-restore-draft");
            restoreBtn.addEventListener("click", (e) => {
                e.preventDefault();
                editor.value = savedDraft;
                restoreBtnContainer.style.display = "none";
                flashUI("Draft restored.");
            });
            const discardBtn = document.getElementById("btn-discard-draft");
            discardBtn.addEventListener("click", (e) => {
                e.preventDefault();
                localStorage.removeItem(autosaveKey);
                restoreBtnContainer.style.display = "none";
            });
        }
    }

    // Every key press saves content buffer
    editor.addEventListener("input", () => {
        localStorage.setItem(autosaveKey, editor.value);
    });

    // Clear draft storage on form submit
    const form = editor.closest("form");
    if (form) {
        form.addEventListener("submit", () => {
            localStorage.removeItem(autosaveKey);
        });
    }
}

/* --- Unified Intent Box Handler --- */
function initIntentBox() {
    const intentBox = document.getElementById("unified-intent-box");
    if (!intentBox) return;

    intentBox.addEventListener("keydown", (e) => {
        if (e.key === "Enter") {
            const query = intentBox.value.trim();
            if (!query) return;

            e.preventDefault();

            // Check if it is a shortcut command
            if (query.startsWith("/")) {
                const cmd = query.substring(1).toLowerCase();
                if (cmd === "new" || cmd === "compose") {
                    window.location.href = "/entry/new";
                } else if (cmd === "timeline") {
                    window.location.href = "/timeline";
                } else if (cmd === "calendar") {
                    window.location.href = "/calendar";
                } else if (cmd === "index" || cmd === "master-index") {
                    window.location.href = "/index";
                } else if (cmd === "graph" || cmd === "network") {
                    window.location.href = "/graph";
                } else if (cmd === "random" || cmd === "serendipity") {
                    window.location.href = "/random";
                } else if (cmd === "chapters" || cmd === "epochs") {
                    window.location.href = "/chapters";
                } else if (cmd === "tags") {
                    window.location.href = "/tags";
                } else {
                    // Direct command unrecognized, treat as search
                    window.location.href = `/search?q=${encodeURIComponent(query)}`;
                }
            } else {
                // Treat standard entry as search
                window.location.href = `/search?q=${encodeURIComponent(query)}`;
            }
        }
    });
}

function flashUI(msg) {
    const alertBox = document.createElement("div");
    alertBox.className = "flash-message";
    alertBox.style.position = "fixed";
    alertBox.style.bottom = "2rem";
    alertBox.style.right = "2rem";
    alertBox.style.zIndex = "2000";
    alertBox.style.boxShadow = "0 4px 12px rgba(0,0,0,0.1)";
    alertBox.textContent = msg;
    document.body.appendChild(alertBox);
    setTimeout(() => {
        alertBox.style.opacity = "0";
        alertBox.style.transition = "opacity 0.5s ease";
        setTimeout(() => alertBox.remove(), 500);
    }, 2000);
}
