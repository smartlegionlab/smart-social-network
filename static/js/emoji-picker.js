(function () {
    'use strict';

    var RECENT_KEY = 'smart-social-recent-emojis';
    var MAX_RECENT = 16;
    var active = null;

    function readEmojis() {
        var source = document.getElementById('emoji-picker-data');
        if (!source) {
            return [];
        }
        return Array.prototype.map.call(source.querySelectorAll('[data-emoji]'), function (node) {
            return {
                code: node.getAttribute('data-emoji'),
                description: (node.getAttribute('data-search') || '').toLowerCase()
            };
        });
    }

    function loadRecent() {
        try {
            var stored = JSON.parse(window.localStorage.getItem(RECENT_KEY));
            return Array.isArray(stored) ? stored : [];
        } catch (error) {
            return [];
        }
    }

    function saveRecent(codes) {
        try {
            window.localStorage.setItem(RECENT_KEY, JSON.stringify(codes.slice(0, MAX_RECENT)));
        } catch (error) {
            return;
        }
    }

    function remember(code) {
        var codes = loadRecent().filter(function (item) {
            return item !== code;
        });
        codes.unshift(code);
        saveRecent(codes);
    }

    function insertEmoji(target, code) {
        if (!target) {
            return;
        }
        var start = typeof target.selectionStart === 'number' ? target.selectionStart : target.value.length;
        var end = typeof target.selectionEnd === 'number' ? target.selectionEnd : target.value.length;

        if (typeof target.setRangeText === 'function') {
            target.setRangeText(code, start, end, 'end');
        } else {
            target.value = target.value.slice(0, start) + code + target.value.slice(end);
        }

        target.dispatchEvent(new Event('input', {bubbles: true}));
        target.focus();
    }

    function createSection(title) {
        var section = document.createElement('div');
        section.className = 'app-emoji-section';
        section.hidden = true;

        var label = document.createElement('div');
        label.className = 'app-emoji-title';
        label.textContent = title;

        var grid = document.createElement('div');
        grid.className = 'app-emoji-grid';

        section.appendChild(label);
        section.appendChild(grid);
        return {root: section, grid: grid};
    }

    function buildPopover(button, target, emojis) {
        var popover = document.createElement('div');
        popover.className = 'app-emoji-popover';
        popover.setAttribute('role', 'dialog');
        popover.setAttribute('aria-label', 'Emoji picker');

        var head = document.createElement('div');
        head.className = 'app-emoji-head';

        var search = document.createElement('input');
        search.type = 'search';
        search.className = 'uk-input uk-form-small';
        search.placeholder = 'Search emoji';
        search.setAttribute('aria-label', 'Search emoji');

        var close = document.createElement('button');
        close.type = 'button';
        close.className = 'app-emoji-close';
        close.setAttribute('aria-label', 'Close');
        close.innerHTML = '&times;';

        head.appendChild(search);
        head.appendChild(close);

        var scroll = document.createElement('div');
        scroll.className = 'app-emoji-scroll';

        var recent = createSection('Recent');
        var all = createSection('All emoji');
        all.root.hidden = false;

        scroll.appendChild(recent.root);
        scroll.appendChild(all.root);

        var empty = document.createElement('div');
        empty.className = 'app-emoji-empty';
        empty.textContent = 'Nothing found';
        empty.hidden = true;

        popover.appendChild(head);
        popover.appendChild(scroll);
        popover.appendChild(empty);

        function renderGrid(container, items) {
            container.innerHTML = '';
            items.forEach(function (emoji) {
                var item = document.createElement('button');
                item.type = 'button';
                item.className = 'app-emoji-item';
                item.textContent = emoji.code;
                item.dataset.code = emoji.code;
                if (emoji.description) {
                    item.title = emoji.description;
                    item.setAttribute('aria-label', emoji.description);
                }
                container.appendChild(item);
            });
        }

        function render(query) {
            var normalized = (query || '').trim().toLowerCase();
            if (!normalized) {
                var recentCodes = loadRecent();
                var recentItems = recentCodes.map(function (code) {
                    var found = emojis.find(function (emoji) {
                        return emoji.code === code;
                    });
                    return found || {code: code, description: ''};
                });
                renderGrid(recent.grid, recentItems);
                recent.root.hidden = recentItems.length === 0;
                renderGrid(all.grid, emojis);
                empty.hidden = true;
                return;
            }

            var matches = emojis.filter(function (emoji) {
                return emoji.description.indexOf(normalized) !== -1 || emoji.code.indexOf(normalized) !== -1;
            });
            recent.root.hidden = true;
            renderGrid(all.grid, matches);
            empty.hidden = matches.length > 0;
        }

        popover.addEventListener('click', function (event) {
            var item = event.target.closest('.app-emoji-item');
            if (!item) {
                return;
            }
            insertEmoji(target, item.dataset.code);
            remember(item.dataset.code);
            render(search.value);
        });

        search.addEventListener('input', function () {
            render(search.value);
        });

        close.addEventListener('click', function () {
            closePicker();
        });

        popover.addEventListener('keydown', function (event) {
            if (event.key === 'Escape') {
                event.preventDefault();
                closePicker();
                button.focus();
            }
        });

        return {
            element: popover,
            search: search,
            render: render
        };
    }

    function position(popover, button) {
        var rect = button.getBoundingClientRect();
        popover.style.left = '0px';
        popover.style.top = '0px';

        var width = popover.offsetWidth;
        var height = popover.offsetHeight;
        var left = Math.min(rect.left, window.innerWidth - width - 12);
        left = Math.max(12, left);

        var top = rect.bottom + 8;
        if (top + height > window.innerHeight - 12) {
            top = Math.max(12, rect.top - height - 8);
        }

        popover.style.left = left + 'px';
        popover.style.top = top + 'px';
    }

    function closePicker() {
        if (!active) {
            return;
        }
        active.popover.remove();
        active.button.setAttribute('aria-expanded', 'false');
        active = null;
    }

    function openPicker(button, target, emojis) {
        if (active && active.button === button) {
            closePicker();
            return;
        }
        closePicker();

        var picker = buildPopover(button, target, emojis);
        document.body.appendChild(picker.element);
        picker.render('');
        position(picker.element, button);
        button.setAttribute('aria-expanded', 'true');
        picker.search.focus();

        active = {button: button, popover: picker.element};
    }

    function init() {
        var emojis = readEmojis();
        if (!emojis.length) {
            return;
        }

        document.querySelectorAll('[data-emoji-picker]').forEach(function (button) {
            var selector = button.getAttribute('data-target');
            var target = selector ? document.querySelector(selector) : null;
            if (!target) {
                return;
            }
            button.setAttribute('aria-expanded', 'false');
            button.addEventListener('click', function (event) {
                event.preventDefault();
                openPicker(button, target, emojis);
            });
        });

        document.addEventListener('mousedown', function (event) {
            if (!active) {
                return;
            }
            if (active.popover.contains(event.target) || active.button.contains(event.target)) {
                return;
            }
            closePicker();
        });

        document.addEventListener('keydown', function (event) {
            if (event.key === 'Escape' && active) {
                closePicker();
            }
        });

        window.addEventListener('resize', function () {
            if (active) {
                position(active.popover, active.button);
            }
        });

        window.addEventListener('scroll', function () {
            if (active) {
                position(active.popover, active.button);
            }
        }, true);
    }

    document.addEventListener('DOMContentLoaded', init);
})();
