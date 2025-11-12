/**
 * 主JavaScript文件，包含通用的交互功能
 */

// DOM加载完成后执行
document.addEventListener('DOMContentLoaded', function() {
    // 初始化所有的提示消息
    initAlerts();
    
    // 初始化表单提交
    initForms();
    
    // 初始化日期时间选择器
    initDateTimePickers();
    
    // 初始化删除确认
    initDeleteConfirmations();
    
    // 初始化平滑滚动
    initSmoothScroll();
});

/**
 * 初始化提示消息，自动隐藏
 */
function initAlerts() {
    const alerts = document.querySelectorAll('.alert');
    alerts.forEach(alert => {
        // 3秒后自动隐藏成功消息
        if (alert.classList.contains('alert-success')) {
            setTimeout(() => {
                alert.style.opacity = '0';
                alert.style.transition = 'opacity 0.5s ease';
                setTimeout(() => {
                    alert.remove();
                }, 500);
            }, 3000);
        }
    });
}

/**
 * 初始化表单提交功能
 */
function initForms() {
    const forms = document.querySelectorAll('form');
    forms.forEach(form => {
        // 直接在DOMContentLoaded时就确保CSRF令牌存在
        ensureCsrfToken(form);
        
        form.addEventListener('submit', function(e) {
            // 再次确保CSRF令牌存在
            ensureCsrfToken(this);
            
            // 表单验证
            if (!validateForm(this)) {
                e.preventDefault();
                return false;
            }
            
            // 添加加载状态
            const submitButtons = this.querySelectorAll('button[type="submit"]');
            submitButtons.forEach(button => {
                button.disabled = true;
                button.innerHTML = '<span class="loading"></span> 处理中...';
            });
        });
    });
}

/**
 * 确保表单包含CSRF令牌
 */
function ensureCsrfToken(form) {
    if (!form.querySelector('input[name="csrf_token"]') && document.querySelector('meta[name="csrf-token"]')) {
        const csrfToken = document.querySelector('meta[name="csrf-token"]').getAttribute('content');
        const csrfInput = document.createElement('input');
        csrfInput.type = 'hidden';
        csrfInput.name = 'csrf_token';
        csrfInput.value = csrfToken;
        form.appendChild(csrfInput);
        console.log('CSRF令牌已添加到表单');
    }
}

/**
 * 验证表单
 */
function validateForm(form) {
    let isValid = true;
    
    // 获取所有必填字段
    const requiredFields = form.querySelectorAll('[required]');
    requiredFields.forEach(field => {
        if (!field.value.trim()) {
            isValid = false;
            showFieldError(field, '此字段为必填项');
        } else {
            hideFieldError(field);
        }
    });
    
    // 验证电子邮件格式
    const emailFields = form.querySelectorAll('input[type="email"]');
    emailFields.forEach(field => {
        const emailPattern = /^[^\s@]+@[^\s@]+\.[^\s@]+$/;
        if (field.value && !emailPattern.test(field.value)) {
            isValid = false;
            showFieldError(field, '请输入有效的电子邮件地址');
        }
    });
    
    // 验证密码匹配
    const passwordField = form.querySelector('input[name="password"]');
    const confirmPasswordField = form.querySelector('input[name="confirm_password"]');
    if (passwordField && confirmPasswordField) {
        if (passwordField.value !== confirmPasswordField.value) {
            isValid = false;
            showFieldError(confirmPasswordField, '两次输入的密码不一致');
        }
    }
    
    // 验证日期时间
    const startTimeField = form.querySelector('input[name="start_time"]');
    const endTimeField = form.querySelector('input[name="end_time"]');
    if (startTimeField && endTimeField && startTimeField.value && endTimeField.value) {
        const startTime = new Date(startTimeField.value);
        const endTime = new Date(endTimeField.value);
        if (startTime >= endTime) {
            isValid = false;
            showFieldError(endTimeField, '结束时间必须晚于开始时间');
        }
    }
    
    return isValid;
}

/**
 * 显示字段错误
 */
function showFieldError(field, message) {
    // 移除现有的错误消息
    hideFieldError(field);
    
    // 创建错误消息元素
    const errorElement = document.createElement('div');
    errorElement.className = 'text-danger text-sm mt-1';
    errorElement.textContent = message;
    errorElement.dataset.errorFor = field.name;
    
    // 添加到字段后面
    field.parentNode.appendChild(errorElement);
    
    // 添加错误样式到字段
    field.classList.add('border-danger');
}

/**
 * 隐藏字段错误
 */
function hideFieldError(field) {
    // 移除错误样式
    field.classList.remove('border-danger');
    
    // 移除错误消息
    const errorElement = field.parentNode.querySelector(`[data-error-for="${field.name}"]`);
    if (errorElement) {
        errorElement.remove();
    }
}

/**
 * 初始化日期时间选择器
 */
function initDateTimePickers() {
    const dateTimeInputs = document.querySelectorAll('input[type="datetime-local"]');
    dateTimeInputs.forEach(input => {
        // 设置最小值为当前时间
        const now = new Date();
        const formattedNow = now.toISOString().slice(0, 16); // YYYY-MM-DDTHH:MM
        input.min = formattedNow;
        
        // 如果是编辑表单且已有值，不做处理
        if (!input.value) {
            input.value = formattedNow;
        }
    });
    
    // 结束时间自动设置为开始时间后1小时
    const startTimeInput = document.querySelector('input[name="start_time"]');
    const endTimeInput = document.querySelector('input[name="end_time"]');
    if (startTimeInput && endTimeInput) {
        startTimeInput.addEventListener('change', function() {
            if (this.value) {
                const start = new Date(this.value);
                const end = new Date(start.getTime() + 60 * 60 * 1000); // 加1小时
                const formattedEnd = end.toISOString().slice(0, 16);
                
                // 如果结束时间早于开始时间，更新结束时间
                if (!endTimeInput.value || new Date(endTimeInput.value) <= start) {
                    endTimeInput.value = formattedEnd;
                }
            }
        });
    }
}

/**
 * 初始化删除确认
 */
function initDeleteConfirmations() {
    const deleteButtons = document.querySelectorAll('.btn-danger[data-confirm]');
    deleteButtons.forEach(button => {
        button.addEventListener('click', function(e) {
            const confirmationText = this.getAttribute('data-confirm') || '确定要删除此项吗？';
            if (!confirm(confirmationText)) {
                e.preventDefault();
                e.stopPropagation();
                return false;
            }
            
            // 添加加载状态
            this.disabled = true;
            this.innerHTML = '<span class="loading"></span> 删除中...';
        });
    });
    
    // 表单删除按钮
    const deleteForms = document.querySelectorAll('form.delete-form');
    deleteForms.forEach(form => {
        form.addEventListener('submit', function(e) {
            const confirmationText = this.getAttribute('data-confirm') || '确定要删除此项吗？';
            if (!confirm(confirmationText)) {
                e.preventDefault();
                return false;
            }
        });
    });
}

/**
 * 初始化平滑滚动
 */
function initSmoothScroll() {
    document.querySelectorAll('a[href^="#"]').forEach(anchor => {
        anchor.addEventListener('click', function(e) {
            e.preventDefault();
            
            const targetId = this.getAttribute('href');
            if (targetId === '#') return;
            
            const targetElement = document.querySelector(targetId);
            if (targetElement) {
                targetElement.scrollIntoView({ 
                    behavior: 'smooth',
                    block: 'start'
                });
            }
        });
    });
}

/**
 * 显示加载指示器
 */
function showLoading(element) {
    const originalContent = element.innerHTML;
    element.dataset.originalContent = originalContent;
    element.innerHTML = '<span class="loading"></span> 加载中...';
    element.disabled = true;
}

/**
 * 隐藏加载指示器
 */
function hideLoading(element) {
    if (element.dataset.originalContent) {
        element.innerHTML = element.dataset.originalContent;
        delete element.dataset.originalContent;
    }
    element.disabled = false;
}

/**
 * 显示通知消息
 */
function showNotification(message, type = 'success') {
    // 创建通知元素
    const notification = document.createElement('div');
    notification.className = `alert alert-${type} fixed-bottom right-4 mb-4 p-4 shadow-lg transform transition-all duration-300 translate-y-16 opacity-0`;
    notification.textContent = message;
    
    // 添加到页面
    document.body.appendChild(notification);
    
    // 显示动画
    setTimeout(() => {
        notification.classList.remove('translate-y-16', 'opacity-0');
    }, 100);
    
    // 自动隐藏
    setTimeout(() => {
        notification.classList.add('translate-y-16', 'opacity-0');
        setTimeout(() => {
            notification.remove();
        }, 300);
    }, 3000);
}

/**
 * 格式化日期时间
 */
function formatDateTime(dateTimeString) {
    const date = new Date(dateTimeString);
    return date.toLocaleString('zh-CN', {
        year: 'numeric',
        month: '2-digit',
        day: '2-digit',
        hour: '2-digit',
        minute: '2-digit'
    });
}

/**
 * 格式化日期
 */
function formatDate(dateString) {
    const date = new Date(dateString);
    return date.toLocaleDateString('zh-CN', {
        year: 'numeric',
        month: '2-digit',
        day: '2-digit'
    });
}

/**
 * 格式化时间
 */
function formatTime(dateString) {
    const date = new Date(dateString);
    return date.toLocaleTimeString('zh-CN', {
        hour: '2-digit',
        minute: '2-digit'
    });
}

/**
 * 获取文件扩展名
 */
function getFileExtension(filename) {
    return filename.split('.').pop().toLowerCase();
}

/**
 * 获取文件图标类名
 */
function getFileIconClass(filename) {
    const ext = getFileExtension(filename);
    const iconMap = {
        'pdf': 'fa-file-pdf',
        'doc': 'fa-file-word',
        'docx': 'fa-file-word',
        'xls': 'fa-file-excel',
        'xlsx': 'fa-file-excel',
        'ppt': 'fa-file-powerpoint',
        'pptx': 'fa-file-powerpoint',
        'txt': 'fa-file-text',
        'jpg': 'fa-file-image',
        'jpeg': 'fa-file-image',
        'png': 'fa-file-image',
        'gif': 'fa-file-image',
        'zip': 'fa-file-archive',
        'rar': 'fa-file-archive'
    };
    return iconMap[ext] || 'fa-file';
}

/**
 * 计算相对时间
 */
function getRelativeTime(dateString) {
    const date = new Date(dateString);
    const now = new Date();
    const diffMs = now - date;
    const diffMins = Math.floor(diffMs / 60000);
    const diffHours = Math.floor(diffMins / 60);
    const diffDays = Math.floor(diffHours / 24);
    
    if (diffMins < 1) return '刚刚';
    if (diffMins < 60) return `${diffMins}分钟前`;
    if (diffHours < 24) return `${diffHours}小时前`;
    if (diffDays < 7) return `${diffDays}天前`;
    
    return formatDate(dateString);
}