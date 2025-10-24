// Agent 对话界面 JavaScript

// 全局变量
let currentConversationId = null;
let userId = 1; // 默认用户ID

// DOM 元素
const messagesContainer = document.getElementById('messages-container');
const messageInput = document.getElementById('message-input');
const sendBtn = document.getElementById('send-btn');
const newConvBtn = document.getElementById('new-conversation-btn');
const conversationList = document.getElementById('conversation-list');
const statusIndicator = document.getElementById('status-indicator');
const statusText = document.getElementById('status-text');
const streamModeCheckbox = document.getElementById('stream-mode');

// 初始化
window.addEventListener('DOMContentLoaded', () => {
    checkServerStatus();
    loadConversations();
    setupEventListeners();
});

// 检查服务器状态
async function checkServerStatus() {
    try {
        const response = await fetch('/health');
        if (response.ok) {
            statusIndicator.style.background = '#4caf50';
            statusText.textContent = '服务正常';
        }
    } catch (error) {
        statusIndicator.style.background = '#f44336';
        statusText.textContent = '服务异常';
    }
}

// 设置事件监听器
function setupEventListeners() {
    // 发送按钮点击
    sendBtn.addEventListener('click', sendMessage);
    
    // 回车发送（Ctrl+Enter）
    messageInput.addEventListener('keydown', (e) => {
        if (e.ctrlKey && e.key === 'Enter') {
            e.preventDefault();
            sendMessage();
        }
    });
    
    // 输入框变化时启用/禁用发送按钮
    messageInput.addEventListener('input', () => {
        sendBtn.disabled = !messageInput.value.trim() || !currentConversationId;
    });
    
    // 新建对话按钮
    newConvBtn.addEventListener('click', createNewConversation);
}

// 加载会话列表
async function loadConversations() {
    try {
        const response = await fetch(`/api/v1/conversations?user_id=${userId}&limit=50`);
        const result = await response.json();
        
        if (result.code === 0 && result.data) {
            renderConversationList(result.data);
        } else {
            console.error('加载会话列表失败:', result.message || '未知错误');
        }
    } catch (error) {
        console.error('加载会话列表失败:', error);
    }
}

// 渲染会话列表
function renderConversationList(conversations) {
    if (conversations.length === 0) {
        conversationList.innerHTML = '<div style="padding:20px;text-align:center;color:#999;">暂无对话</div>';
        return;
    }
    
    conversationList.innerHTML = conversations.map(conv => `
        <div class="conversation-item ${conv.id === currentConversationId ? 'active' : ''}" 
             data-id="${conv.id}">
            <div class="conversation-content">
            <div class="title">${escapeHtml(conv.title)}</div>
            <div class="time">${formatTime(conv.updated_at)}</div>
            </div>
            <div class="conversation-actions">
                <button class="btn-delete" onclick="deleteConversation(${conv.id})" title="删除会话">×</button>
            </div>
        </div>
    `).join('');
    
    // 添加点击事件
    document.querySelectorAll('.conversation-item').forEach(item => {
        item.addEventListener('click', () => {
            const convId = parseInt(item.dataset.id);
            loadConversation(convId);
        });
    });
}

// 创建新对话
async function createNewConversation() {
    try {
        const response = await fetch(`/api/v1/conversations?user_id=${userId}`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ title: '新对话' })
        });
        
        const result = await response.json();
        if (result.code === 0 && result.data) {
            const newConv = result.data;
            currentConversationId = newConv.id;
            loadConversations();
            clearMessages();
            sendBtn.disabled = false;
            messageInput.focus();
        } else {
            console.error('创建会话失败:', result.message || '未知错误');
            alert('创建会话失败: ' + (result.message || '未知错误'));
        }
    } catch (error) {
        console.error('创建会话失败:', error);
        alert('创建会话失败');
    }
}

// 加载会话内容
async function loadConversation(conversationId) {
    currentConversationId = conversationId;
    sendBtn.disabled = false;
    
    // 更新会话列表选中状态
    document.querySelectorAll('.conversation-item').forEach(item => {
        item.classList.toggle('active', parseInt(item.dataset.id) === conversationId);
    });
    
    // 清空消息
    clearMessages();
    
    // 加载历史消息
    try {
        const response = await fetch(`/api/v1/messages?conversation_id=${conversationId}&limit=50`);
        const result = await response.json();
        
        if (result.code === 0 && result.data && result.data.length > 0) {
            // 显示历史消息
            result.data.forEach(msg => {
                addMessage(msg.role, msg.content);
            });
        } else {
            // 如果没有历史消息
            addSystemMessage('会话已切换，可以开始对话了。');
        }
    } catch (error) {
        console.error('加载历史消息失败:', error);
        addSystemMessage('会话已切换，可以开始对话了。');
    }
}

// 发送消息
async function sendMessage() {
    const content = messageInput.value.trim();
    if (!content || !currentConversationId) return;
    
    // 禁用输入
    sendBtn.disabled = true;
    messageInput.disabled = true;
    
    // 显示用户消息
    addMessage('user', content);
    messageInput.value = '';
    
    // 判断是否流式输出
    const isStream = streamModeCheckbox.checked;
    
    try {
        if (isStream) {
            await sendMessageStream(content);
        } else {
            await sendMessageNormal(content);
        }
    } catch (error) {
        console.error('发送消息失败:', error);
        addSystemMessage('发送失败: ' + error.message);
    } finally {
        // 恢复输入
        messageInput.disabled = false;
        messageInput.focus();
        sendBtn.disabled = !messageInput.value.trim();
    }
}

// 发送消息（非流式）
async function sendMessageNormal(content) {
    const response = await fetch('/api/v1/chat/send', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
            conversation_id: currentConversationId,
            content: content
        })
    });
    
    const result = await response.json();
    if (result.code === 0 && result.data) {
        const assistantContent = result.data.assistant_message.content;
        addMessage('assistant', assistantContent);
        loadConversations(); // 刷新会话列表
    } else {
        throw new Error(result.message || '发送消息失败');
    }
}

// 发送消息（流式）
async function sendMessageStream(content) {
    const response = await fetch('/api/v1/chat/stream', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
            conversation_id: currentConversationId,
            content: content
        })
    });
    
    if (!response.ok) {
        throw new Error('请求失败');
    }
    
    // 创建助手消息元素
    const messageDiv = createMessageElement('assistant', '');
    const contentDiv = messageDiv.querySelector('.message-content');
    
    // ⚠️ 重要：将消息元素添加到页面上
    messagesContainer.appendChild(messageDiv);
    messagesContainer.scrollTop = messagesContainer.scrollHeight;
    
    // 读取流式响应
    const reader = response.body.getReader();
    const decoder = new TextDecoder();
    
    while (true) {
        const { done, value } = await reader.read();
        if (done) break;
        
        // 解析 SSE 数据
        const chunk = decoder.decode(value);
        const lines = chunk.split('\n');
        
        for (const line of lines) {
            if (line.startsWith('data: ')) {
                const content = line.substring(6);
                contentDiv.textContent += content;
                // 滚动到底部
                messagesContainer.scrollTop = messagesContainer.scrollHeight;
            }
        }
    }
    
    loadConversations(); // 刷新会话列表
}

// 添加消息到界面
function addMessage(role, content) {
    const messageDiv = createMessageElement(role, content);
    messagesContainer.appendChild(messageDiv);
    messagesContainer.scrollTop = messagesContainer.scrollHeight;
}

// 创建消息元素
function createMessageElement(role, content) {
    const messageDiv = document.createElement('div');
    messageDiv.className = `message ${role}`;
    
    const avatar = role === 'user' ? '👤' : '🤖';
    
    messageDiv.innerHTML = `
        <div class="message-avatar">${avatar}</div>
        <div class="message-content">${escapeHtml(content)}</div>
    `;
    
    return messageDiv;
}

// 添加系统消息
function addSystemMessage(content) {
    const messageDiv = document.createElement('div');
    messageDiv.className = 'message system';
    messageDiv.innerHTML = `
        <div class="message-content" style="background:#fff3cd;color:#856404;text-align:center;">
            ${escapeHtml(content)}
        </div>
    `;
    messagesContainer.appendChild(messageDiv);
    messagesContainer.scrollTop = messagesContainer.scrollHeight;
}

// 清空消息
function clearMessages() {
    messagesContainer.innerHTML = '';
}

// 工具函数
function escapeHtml(text) {
    const div = document.createElement('div');
    div.textContent = text;
    return div.innerHTML;
}

// 删除会话
async function deleteConversation(conversationId) {
    // 验证 conversationId 是否有效
    if (!conversationId || conversationId === undefined || conversationId === null) {
        alert('无效的会话ID，无法删除');
        return;
    }

    if (!confirm('确定要删除这个会话吗？删除后无法恢复。')) {
        return;
    }

    try {
        const response = await fetch(`/api/v1/conversations/${conversationId}`, {
            method: 'DELETE'
        });
        
        const result = await response.json();
        if (result.code === 0) {
            // 如果删除的是当前会话，清空当前会话
            if (conversationId === currentConversationId) {
                currentConversationId = null;
                clearMessages();
                sendBtn.disabled = true;
            }
            
            // 重新加载会话列表
            loadConversations();
            alert('会话删除成功');
        } else {
            alert('删除会话失败: ' + (result.message || '未知错误'));
        }
    } catch (error) {
        console.error('删除会话失败:', error);
        alert('删除会话失败');
    }
}

function formatTime(dateString) {
    const date = new Date(dateString);
    const now = new Date();
    const diff = now - date;
    
    if (diff < 60000) return '刚刚';
    if (diff < 3600000) return Math.floor(diff / 60000) + ' 分钟前';
    if (diff < 86400000) return Math.floor(diff / 3600000) + ' 小时前';
    return date.toLocaleDateString('zh-CN');
}

