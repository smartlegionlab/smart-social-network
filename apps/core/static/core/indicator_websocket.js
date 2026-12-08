class IndicatorSocket {
    constructor(url) {
        if (IndicatorSocket.instance) {
            return IndicatorSocket.instance;
        }
        this.url = url;
        this.socket = null;
        this.reconnectAttempts = 0;
        this.maxReconnectAttempts = 5;
        this.reconnectDelay = 1000;
        this.indicatorMap = {
            unread_messages: 'message_count',
            new_views: 'profile_view_count',
            friend_requests: 'new_friend_count',
            new_posts: 'new_post_count',
            notifications: 'profile_notification_count'
        };
        if (window.isAuthenticated) {
            this.connect();
        }
        IndicatorSocket.instance = this;
    }

    connect() {
        if (this.socket && this.socket.readyState === WebSocket.OPEN) {
            return;
        }
        this.socket = new WebSocket(this.url);
        this.socket.onopen = () => {
            this.reconnectAttempts = 0;
            this.reconnectDelay = 1000;
        };
        this.socket.onmessage = (event) => this.handleMessage(event);
        this.socket.onclose = (event) => this.handleClose(event);
        this.socket.onerror = () => this.socket.close();
    }

    handleMessage(event) {
        let data;
        try {
            data = JSON.parse(event.data);
        } catch (error) {
            return;
        }
        if (data.has_unread_messages !== undefined) {
            this.updateUI('unread_messages', data.has_unread_messages);
        }
        if (data.has_new_views !== undefined) {
            this.updateUI('new_views', data.has_new_views);
        }
        if (data.has_friend_requests !== undefined) {
            this.updateUI('friend_requests', data.has_friend_requests);
        }
        if (data.has_new_posts !== undefined) {
            this.updateUI('new_posts', data.has_new_posts);
        }
        if (data.has_notifications !== undefined) {
            this.updateUI('notifications', data.has_notifications);
        }
    }

    updateUI(type, isActive) {
        const badgeId = this.indicatorMap[type];
        if (!badgeId) {
            return;
        }
        const badge = document.getElementById(badgeId);
        if (!badge) {
            return;
        }
        badge.textContent = isActive ? '1' : '';
    }

    handleClose(event) {
        if (event.code !== 1000) {
            this.handleReconnect();
        }
    }

    handleReconnect() {
        if (!window.isAuthenticated || this.reconnectAttempts >= this.maxReconnectAttempts) {
            return;
        }
        this.reconnectAttempts += 1;
        setTimeout(() => this.connect(), this.reconnectDelay);
        this.reconnectDelay *= 2;
    }
}

const indicatorProtocol = window.location.protocol === 'https:' ? 'wss:' : 'ws:';
const websocketInstance = window.isAuthenticated
    ? new IndicatorSocket(`${indicatorProtocol}//${window.location.host}/ws/counters/`)
    : null;

export default websocketInstance;
