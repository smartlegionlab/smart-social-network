(function () {
    'use strict';

    var MAX_RESULTS = 10;
    var MIN_QUERY = 1;

    function normalize(value) {
        return String(value || '').trim().toLowerCase();
    }

    function CityPicker(root) {
        this.root = root;
        this.field = root.querySelector('[data-city-field]');
        this.list = root.querySelector('[data-city-list]');
        this.clearButton = root.querySelector('[data-city-clear]');
        this.native = root.parentElement.querySelector('[data-city-native]');
        this.items = [];
        this.activeIndex = -1;
        this.init();
    }

    CityPicker.prototype.init = function () {
        if (!this.field || !this.list || !this.native) {
            return;
        }
        this.items = Array.prototype.map.call(this.native.options, function (option) {
            return {
                value: option.value,
                label: option.textContent.trim(),
                search: normalize(option.textContent)
            };
        });

        var selected = this.items.find(function (item) {
            return item.value === this.native.value;
        }, this);
        if (selected && selected.value) {
            this.field.value = selected.label;
        }

        this.field.addEventListener('input', this.onInput.bind(this));
        this.field.addEventListener('keydown', this.onKeyDown.bind(this));
        this.field.addEventListener('focus', this.onFocus.bind(this));
        this.field.addEventListener('blur', this.onBlur.bind(this));

        if (this.clearButton) {
            this.clearButton.addEventListener('mousedown', function (event) {
                event.preventDefault();
            });
            this.clearButton.addEventListener('click', this.onClear.bind(this));
        }

        this.list.addEventListener('mousedown', function (event) {
            event.preventDefault();
        });
        this.list.addEventListener('click', this.onListClick.bind(this));
        this.updateClearVisibility();
    };

    CityPicker.prototype.onFocus = function () {
        if (this.field.value.trim() === '') {
            this.render(this.items.slice(0, MAX_RESULTS));
        }
    };

    CityPicker.prototype.onInput = function () {
        var query = normalize(this.field.value);
        if (query.length < MIN_QUERY) {
            this.render(this.items.slice(0, MAX_RESULTS));
            this.updateClearVisibility();
            return;
        }
        var matches = this.items.filter(function (item) {
            return item.search.indexOf(query) !== -1;
        });
        matches.sort(function (first, second) {
            var firstStarts = first.search.indexOf(query) === 0 ? 0 : 1;
            var secondStarts = second.search.indexOf(query) === 0 ? 0 : 1;
            if (firstStarts !== secondStarts) {
                return firstStarts - secondStarts;
            }
            return first.label.localeCompare(second.label, 'ru');
        });
        this.render(matches.slice(0, MAX_RESULTS));
        this.updateClearVisibility();
    };

    CityPicker.prototype.onKeyDown = function (event) {
        var options = this.list.querySelectorAll('[data-city-option]');
        if (event.key === 'ArrowDown' || event.key === 'ArrowUp') {
            event.preventDefault();
            if (!options.length) {
                return;
            }
            var step = event.key === 'ArrowDown' ? 1 : -1;
            this.activeIndex = (this.activeIndex + step + options.length) % options.length;
            this.highlight(options);
            return;
        }
        if (event.key === 'Enter') {
            if (this.activeIndex >= 0 && options[this.activeIndex]) {
                event.preventDefault();
                this.select(options[this.activeIndex].getAttribute('data-value'));
            }
            return;
        }
        if (event.key === 'Escape') {
            this.close();
        }
    };

    CityPicker.prototype.onBlur = function () {
        var self = this;
        window.setTimeout(function () {
            self.close();
            self.syncFieldWithValue();
            self.updateClearVisibility();
        }, 120);
    };

    CityPicker.prototype.onListClick = function (event) {
        var option = event.target.closest('[data-city-option]');
        if (!option) {
            return;
        }
        this.select(option.getAttribute('data-value'));
    };

    CityPicker.prototype.onClear = function () {
        this.native.value = '';
        this.field.value = '';
        this.activeIndex = -1;
        this.close();
        this.updateClearVisibility();
        this.field.focus();
    };

    CityPicker.prototype.select = function (value) {
        this.native.value = value;
        var item = this.items.find(function (entry) {
            return entry.value === value;
        });
        this.field.value = item ? item.label : '';
        this.close();
        this.updateClearVisibility();
    };

    CityPicker.prototype.highlight = function (options) {
        Array.prototype.forEach.call(options, function (option, index) {
            option.classList.toggle('app-city-picker-active', index === this.activeIndex);
        }, this);
        var active = options[this.activeIndex];
        if (active) {
            active.scrollIntoView({block: 'nearest'});
        }
    };

    CityPicker.prototype.render = function (items) {
        this.activeIndex = -1;
        this.list.innerHTML = '';
        if (!items.length) {
            var empty = document.createElement('li');
            empty.className = 'app-city-picker-empty';
            empty.textContent = 'Nothing found';
            this.list.appendChild(empty);
            this.list.hidden = false;
            this.field.setAttribute('aria-expanded', 'true');
            return;
        }
        var fragment = document.createDocumentFragment();
        items.forEach(function (item) {
            var option = document.createElement('li');
            option.className = 'app-city-picker-option';
            option.setAttribute('role', 'option');
            option.setAttribute('data-city-option', '');
            option.setAttribute('data-value', item.value);
            option.textContent = item.label;
            fragment.appendChild(option);
        });
        this.list.appendChild(fragment);
        this.list.hidden = false;
        this.field.setAttribute('aria-expanded', 'true');
    };

    CityPicker.prototype.close = function () {
        this.list.hidden = true;
        this.list.innerHTML = '';
        this.activeIndex = -1;
        this.field.setAttribute('aria-expanded', 'false');
    };

    CityPicker.prototype.syncFieldWithValue = function () {
        var self = this;
        var item = this.items.find(function (entry) {
            return entry.value === self.native.value;
        });
        if (item && item.value) {
            this.field.value = item.label;
            return;
        }
        if (!this.native.value) {
            this.field.value = '';
        }
    };

    CityPicker.prototype.updateClearVisibility = function () {
        if (!this.clearButton) {
            return;
        }
        this.clearButton.hidden = !this.native.value;
    };

    function bootstrap() {
        Array.prototype.forEach.call(document.querySelectorAll('[data-city-picker]'), function (root) {
            if (root.dataset.cityPickerReady) {
                return;
            }
            root.dataset.cityPickerReady = '1';
            new CityPicker(root);
        });
    }

    if (document.readyState === 'loading') {
        document.addEventListener('DOMContentLoaded', bootstrap);
    } else {
        bootstrap();
    }
}());
