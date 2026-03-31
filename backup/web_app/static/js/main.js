// SEO Agent Web App - Main JavaScript

// Utility functions
const Utils = {
    formatDate: function(dateString) {
        const date = new Date(dateString);
        return date.toLocaleDateString('fr-FR', {
            year: 'numeric',
            month: 'long',
            day: 'numeric',
            hour: '2-digit',
            minute: '2-digit'
        });
    },
    
    formatNumber: function(num) {
        return new Intl.NumberFormat('fr-FR').format(num);
    },
    
    debounce: function(func, wait) {
        let timeout;
        return function executedFunction(...args) {
            const later = () => {
                clearTimeout(timeout);
                func(...args);
            };
            clearTimeout(timeout);
            timeout = setTimeout(later, wait);
        };
    },
    
    showLoading: function(button) {
        const originalText = button.innerHTML;
        button.innerHTML = '<span class="loading-spinner"></span> Loading...';
        button.disabled = true;
        return originalText;
    },
    
    hideLoading: function(button, originalText) {
        button.innerHTML = originalText;
        button.disabled = false;
    }
};

// API client
const API = {
    baseUrl: '',
    
    request: async function(endpoint, options = {}) {
        const url = this.baseUrl + endpoint;
        const defaultOptions = {
            headers: {
                'Content-Type': 'application/json',
            }
        };
        
        const response = await fetch(url, { ...defaultOptions, ...options });
        
        if (!response.ok) {
            const error = await response.json().catch(() => ({}));
            throw new Error(error.error || `HTTP ${response.status}`);
        }
        
        return response.json();
    },
    
    get: function(endpoint) {
        return this.request(endpoint, { method: 'GET' });
    },
    
    post: function(endpoint, data) {
        return this.request(endpoint, {
            method: 'POST',
            body: JSON.stringify(data)
        });
    },
    
    put: function(endpoint, data) {
        return this.request(endpoint, {
            method: 'PUT',
            body: JSON.stringify(data)
        });
    },
    
    delete: function(endpoint) {
        return this.request(endpoint, { method: 'DELETE' });
    }
};

// Notifications manager
const Notifications = {
    pollInterval: 30000, // 30 seconds
    lastCount: 0,
    
    init: function() {
        this.updateCount();
        setInterval(() => this.updateCount(), this.pollInterval);
    },
    
    updateCount: async function() {
        try {
            const response = await API.get('/notifications/api/unread-count');
            const count = response.count;
            
            // Update badge if exists
            const badge = document.getElementById('notification-badge');
            if (badge) {
                badge.textContent = count;
                badge.style.display = count > 0 ? 'inline' : 'none';
            }
            
            // Show notification if new
            if (count > this.lastCount && this.lastCount > 0) {
                this.showToast('New notification received');
            }
            
            this.lastCount = count;
        } catch (error) {
            console.error('Error fetching notification count:', error);
        }
    },
    
    showToast: function(message) {
        // Create toast element
        const toast = document.createElement('div');
        toast.className = 'toast-container position-fixed bottom-0 end-0 p-3';
        toast.innerHTML = `
            <div class="toast" role="alert" aria-live="assertive" aria-atomic="true">
                <div class="toast-header">
                    <i class="fas fa-bell text-primary me-2"></i>
                    <strong class="me-auto">Notification</strong>
                    <button type="button" class="btn-close" data-bs-dismiss="toast" aria-label="Close"></button>
                </div>
                <div class="toast-body">
                    ${message}
                </div>
            </div>
        `;
        
        document.body.appendChild(toast);
        const bsToast = new bootstrap.Toast(toast.querySelector('.toast'));
        bsToast.show();
        
        // Remove after hidden
        toast.addEventListener('hidden.bs.toast', () => {
            toast.remove();
        });
    },
    
    markAsRead: async function(id) {
        try {
            await API.post(`/notifications/${id}/read`, {});
            this.updateCount();
        } catch (error) {
            console.error('Error marking notification as read:', error);
        }
    }
};

// Chart utilities
const Charts = {
    createLineChart: function(canvasId, labels, datasets, options = {}) {
        const ctx = document.getElementById(canvasId).getContext('2d');
        
        return new Chart(ctx, {
            type: 'line',
            data: {
                labels: labels,
                datasets: datasets
            },
            options: {
                responsive: true,
                maintainAspectRatio: false,
                plugins: {
                    legend: {
                        position: 'top',
                    }
                },
                scales: {
                    y: {
                        beginAtZero: true,
                        max: 100
                    }
                },
                ...options
            }
        });
    },
    
    createBarChart: function(canvasId, labels, datasets, options = {}) {
        const ctx = document.getElementById(canvasId).getContext('2d');
        
        return new Chart(ctx, {
            type: 'bar',
            data: {
                labels: labels,
                datasets: datasets
            },
            options: {
                responsive: true,
                maintainAspectRatio: false,
                plugins: {
                    legend: {
                        position: 'top',
                    }
                },
                ...options
            }
        });
    }
};

// Form handlers
const Forms = {
    handleAuditForm: function(formId, endpoint, successCallback) {
        const form = document.getElementById(formId);
        if (!form) return;
        
        form.addEventListener('submit', async (e) => {
            e.preventDefault();
            
            const formData = new FormData(form);
            const data = {};
            
            for (let [key, value] of formData.entries()) {
                if (data[key]) {
                    if (Array.isArray(data[key])) {
                        data[key].push(value);
                    } else {
                        data[key] = [data[key], value];
                    }
                } else {
                    data[key] = value;
                }
            }
            
            const submitBtn = form.querySelector('button[type="submit"]');
            const originalText = Utils.showLoading(submitBtn);
            
            try {
                const response = await API.post(endpoint, data);
                if (successCallback) {
                    successCallback(response);
                }
            } catch (error) {
                alert('Error: ' + error.message);
            } finally {
                Utils.hideLoading(submitBtn, originalText);
            }
        });
    }
};

// Initialize on page load
document.addEventListener('DOMContentLoaded', function() {
    // Initialize notifications
    Notifications.init();
    
    // Initialize tooltips
    const tooltipTriggerList = [].slice.call(document.querySelectorAll('[data-bs-toggle="tooltip"]'));
    tooltipTriggerList.map(function (tooltipTriggerEl) {
        return new bootstrap.Tooltip(tooltipTriggerEl);
    });
    
    // Auto-dismiss alerts after 5 seconds
    const alerts = document.querySelectorAll('.alert');
    alerts.forEach(alert => {
        setTimeout(() => {
            const bsAlert = new bootstrap.Alert(alert);
            bsAlert.close();
        }, 5000);
    });
});

// Export for use in other modules
window.SEOAgent = {
    Utils,
    API,
    Notifications,
    Charts,
    Forms
};