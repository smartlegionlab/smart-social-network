class NotificationManager {
    constructor() {
        this.socket = null;
        this.initialize();
    }

    initialize() {
        if (!window.isAuthenticated) {
            return;
        }
        const wsScheme = window.location.protocol === 'https:' ? 'wss://' : 'ws://';
        this.socket = new WebSocket(`${wsScheme}${window.location.host}/ws/notifications/`);
        this.socket.onmessage = (event) => {
            let data;
            try {
                data = JSON.parse(event.data);
            } catch (error) {
                return;
            }
            this.showNotification(data);
        };
        this.socket.onclose = () => {
            setTimeout(() => this.initialize(), 5000);
        };
    }

    showNotification(notification) {
        if (typeof UIkit === 'undefined') {
            return;
        }
        const title = notification.type.replace(/_/g, ' ');
        let message = `<div class="uk-text-bold uk-text-capitalize">${title}</div>`;
        message += `<div class="uk-margin-small-top">${notification.message}</div>`;
        if (notification.sender && notification.sender.avatar) {
            message += `<div class="uk-flex uk-flex-middle uk-margin-small-top">
                <img src="${notification.sender.avatar}" class="app-avatar app-avatar-sm uk-margin-small-right" alt="">
                <small class="uk-text-muted">${notification.sender.name}</small>
            </div>`;
        }
        UIkit.notification({
            message: message,
            status: 'primary',
            pos: 'bottom-right',
            timeout: 6000
        });
    }
}

document.addEventListener('DOMContentLoaded', () => {
    if (window.isAuthenticated) {
        new NotificationManager();
    }
});
