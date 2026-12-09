const EMPTY_COUNTERS = {
    messages: 0,
    notifications: 0,
    friend_requests: 0,
    new_posts: 0,
    new_views: 0,
    total: 0
};

const BADGE_TARGETS = {
    messages: 'message_count',
    notifications: 'profile_notification_count',
    friend_requests: 'new_friend_count',
    new_posts: 'new_post_count',
    new_views: 'profile_view_count'
};

const CHANNEL_SELECTORS = {
    messages: '[data-badge="messages"]',
    notifications: '[data-badge="notifications"]',
    friend_requests: '[data-badge="friend_requests"]',
    new_posts: '[data-badge="new_posts"]',
    new_views: '[data-badge="new_views"]'
};

function formatCount(value) {
    const count = Number(value) || 0;
    if (count <= 0) {
        return '';
    }
    return count > 99 ? '99+' : String(count);
}

function writeCount(element, value) {
    const text = formatCount(value);
    element.textContent = text;
    element.hidden = text === '';
}

function escapeHtml(value) {
    return String(value ?? '')
        .replace(/&/g, '&amp;')
        .replace(/</g, '&lt;')
        .replace(/>/g, '&gt;')
        .replace(/"/g, '&quot;')
        .replace(/'/g, '&#39;');
}

class NotificationCenter {
    constructor() {
        this.counters = {...EMPTY_COUNTERS};
        this.latest = [];
        this.socket = null;
        this.reconnectAttempts = 0;
        this.reconnectDelay = 1000;
        this.lastSignature = '';
    }

    start() {
        if (!window.isAuthenticated) {
            return;
        }
        this.collectElements();
        this.bindEvents();
        this.connect();
        this.render();
    }

    collectElements() {
        this.trigger = document.querySelector('[data-notification-center]');
        this.panel = document.querySelector('[data-notification-panel]');
        this.list = document.querySelector('[data-notification-list]');
        this.emptyState = document.querySelector('[data-notification-empty]');
        this.totalBadge = document.querySelector('[data-notification-total]');
        this.toggleLabel = document.querySelector('[data-notification-label]');
        this.menuBadges = document.querySelectorAll('[data-menu-badge]');
    }

    bindEvents() {
        document.addEventListener('visibilitychange', () => {
            if (!document.hidden) {
                this.requestUpdate();
            }
        });
        window.addEventListener('focus', () => this.requestUpdate());
    }

    connect() {
        if (!window.isAuthenticated) {
            return;
        }
        if (this.socket && (this.socket.readyState === WebSocket.OPEN || this.socket.readyState === WebSocket.CONNECTING)) {
            return;
        }
        const scheme = window.location.protocol === 'https:' ? 'wss://' : 'ws://';
        let socket;
        try {
            socket = new WebSocket(`${scheme}${window.location.host}/ws/counters/`);
        } catch (error) {
            return;
        }
        this.socket = socket;

        socket.onopen = () => {
            this.reconnectAttempts = 0;
            this.reconnectDelay = 1000;
        };

        socket.onmessage = (event) => {
            let payload;
            try {
                payload = JSON.parse(event.data);
            } catch (error) {
                return;
            }
            if (!payload || payload.type !== 'counters' || !payload.counters) {
                return;
            }
            this.latest = Array.isArray(payload.counters.latest_notifications)
                ? payload.counters.latest_notifications
                : this.latest;
            this.counters = Object.assign({}, EMPTY_COUNTERS, payload.counters);
            this.render();
        };

        socket.onclose = () => this.scheduleReconnect();
        socket.onerror = () => socket.close();
    }

    scheduleReconnect() {
        if (!window.isAuthenticated || this.reconnectAttempts >= 6) {
            return;
        }
        this.reconnectAttempts += 1;
        const delay = this.reconnectDelay;
        this.reconnectDelay = Math.min(this.reconnectDelay * 2, 30000);
        window.setTimeout(() => this.connect(), delay);
    }

    requestUpdate() {
        if (this.socket && this.socket.readyState === WebSocket.OPEN) {
            this.socket.send(JSON.stringify({action: 'refresh'}));
            return;
        }
        if (this.reconnectAttempts === 0) {
            this.connect();
        }
    }

    render() {
        const signature = JSON.stringify([this.counters, this.latest]);
        if (signature === this.lastSignature) {
            return;
        }
        this.lastSignature = signature;
        this.renderBadges();
        this.renderBell();
        this.renderPanel();
        this.renderTitle();
    }

    renderBadges() {
        Object.entries(BADGE_TARGETS).forEach(([key, id]) => {
            const element = document.getElementById(id);
            if (element) {
                writeCount(element, this.counters[key]);
            }
        });
        Object.entries(CHANNEL_SELECTORS).forEach(([key, selector]) => {
            document.querySelectorAll(selector).forEach((element) => {
                writeCount(element, this.counters[key]);
            });
        });
        this.menuBadges.forEach((element) => {
            const key = element.getAttribute('data-menu-badge');
            writeCount(element, this.counters[key]);
        });
    }

    renderBell() {
        const total = Number(this.counters.total) || 0;
        if (this.totalBadge) {
            writeCount(this.totalBadge, total);
        }
        if (this.trigger) {
            this.trigger.classList.toggle('app-bell-active', total > 0);
            this.trigger.setAttribute('aria-label', total > 0 ? `Notifications, ${total} unread` : 'Notifications');
        }
        if (this.toggleLabel) {
            this.toggleLabel.textContent = total > 0 ? `Notifications (${total})` : 'Notifications';
        }
    }

    renderTitle() {
        const marker = '(*) ';
        const total = Number(this.counters.total) || 0;
        let title = document.title.startsWith(marker) ? document.title.slice(marker.length) : document.title;
        document.title = total > 0 ? marker + title : title;
    }

    renderPanel() {
        if (!this.list) {
            return;
        }
        const items = this.latest || [];
        this.list.innerHTML = '';
        if (this.emptyState) {
            this.emptyState.hidden = items.length > 0;
        }
        if (items.length === 0) {
            return;
        }
        const fragment = document.createDocumentFragment();
        items.forEach((item) => {
            const node = document.createElement('li');
            node.className = 'app-bell-item-row';
            const initial = escapeHtml((item.sender_name || 'S').charAt(0).toUpperCase());
            const avatar = item.sender_avatar
                ? `<img src="${escapeHtml(item.sender_avatar)}" class="app-avatar" alt="">`
                : `<span class="app-avatar">${initial}</span>`;
            node.innerHTML = `
                <a class="app-bell-item" href="/notifications/">
                    ${avatar}
                    <span class="app-bell-item-body">
                        <span class="app-bell-item-title">${escapeHtml(item.title || 'Notification')}</span>
                        <span class="app-bell-item-text">${escapeHtml(item.message || '')}</span>
                    </span>
                    <span class="app-bell-item-time">${escapeHtml(item.time_since || '')}</span>
                </a>`;
            fragment.appendChild(node);
        });
        this.list.appendChild(fragment);
    }
}

document.addEventListener('DOMContentLoaded', () => {
    window.appNotificationCenter = new NotificationCenter();
    window.appNotificationCenter.start();
});

export default NotificationCenter;
