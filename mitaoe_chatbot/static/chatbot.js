/* MITAOE Chatbot — Frontend Logic */

const API_BASE = window.location.origin;

let sessionId = localStorage.getItem('mitaoe_session') || generateId();
let userType = 'unknown';
let currentConvId = null;
let pendingFeedbackId = null;
let currentRating = 0;
let isLoading = false;

localStorage.setItem('mitaoe_session', sessionId);

function generateId() {
  return 'sess_' + Math.random().toString(36).slice(2, 12);
}

/* ── User Type ───────────────────────────────────── */
function setUserType(btn, type) {
  document.querySelectorAll('.type-btn').forEach(b => b.classList.remove('active'));
  btn.classList.add('active');
  userType = type;
}

/* ── Quick ask from pills ────────────────────────── */
function quickAsk(text) {
  document.getElementById('userInput').value = text;
  sendMessage();
}

/* ── Auto resize textarea ────────────────────────── */
function autoResize(el) {
  el.style.height = 'auto';
  el.style.height = Math.min(el.scrollHeight, 120) + 'px';
}

/* ── Handle Enter key ────────────────────────────── */
function handleKey(e) {
  if (e.key === 'Enter' && !e.shiftKey) {
    e.preventDefault();
    sendMessage();
  }
}

/* ── Main send function ──────────────────────────── */
async function sendMessage() {
  if (isLoading) return;

  const input = document.getElementById('userInput');
  const msg = input.value.trim();
  if (!msg) return;

  input.value = '';
  input.style.height = 'auto';
  setLoading(true);

  appendMessage('user', msg);
  showTyping(true);

  try {
    const res = await fetch(`${API_BASE}/api/chat`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ message: msg, session_id: sessionId, user_type: userType })
    });

    if (!res.ok) throw new Error(`Server error ${res.status}`);
    const data = await res.json();

    showTyping(false);
    currentConvId = data.conversation_id;

    updateAgentBadge(data.agent_name, data.category);
    appendBotMessage(data.response, data.agent_name, data.category, data.conversation_id);

  } catch (err) {
    showTyping(false);
    appendErrorMessage();
    console.error('Chat error:', err);
  } finally {
    setLoading(false);
  }
}

/* ── Append user message bubble ──────────────────── */
function appendMessage(role, text) {
  const messages = document.getElementById('messages');
  const div = document.createElement('div');
  div.className = `message ${role === 'user' ? 'user-message' : 'bot-message'}`;
  div.innerHTML = `
    <div class="avatar ${role === 'user' ? 'user-avatar' : 'bot-avatar'}">${role === 'user' ? '🧑' : '🤖'}</div>
    <div class="bubble">${escapeHtml(text)}</div>
  `;
  messages.appendChild(div);
  scrollToBottom();
}

/* ── Append bot message with markdown + feedback ─── */
function appendBotMessage(text, agentName, category, convId) {
  const messages = document.getElementById('messages');
  const div = document.createElement('div');
  div.className = 'message bot-message';

  const categoryIcon = {
    admission: '🎓', existing_student: '🎒', parent: '👨‍👩‍👧',
    career: '💼', syllabus: '📚', fees: '💰', general: '🏫'
  }[category] || '🤖';

  div.innerHTML = `
    <div class="avatar bot-avatar">🤖</div>
    <div class="bubble">
      <div class="agent-tag">${categoryIcon} ${agentName}</div>
      <div class="response-text">${renderMarkdown(text)}</div>
      <div class="feedback-row">
        <button class="fb-btn" onclick="openFeedback(${convId}, this)" title="Rate this response">👍 Helpful?</button>
        <button class="fb-btn" onclick="copyToClipboard(this, \`${escapeHtml(text).replace(/`/g, '\\`')}\`)" title="Copy">📋 Copy</button>
      </div>
    </div>
  `;
  messages.appendChild(div);
  scrollToBottom();
}

function appendErrorMessage() {
  const messages = document.getElementById('messages');
  const div = document.createElement('div');
  div.className = 'message bot-message';
  div.innerHTML = `
    <div class="avatar bot-avatar">🤖</div>
    <div class="bubble" style="border-color:#fca5a5; background:#fff5f5;">
      <p>⚠️ I'm having trouble connecting right now. Please try again in a moment.</p>
      <p style="font-size:0.82rem; color:#999; margin-top:6px;">If this persists, contact: <strong>info@mitaoe.ac.in</strong></p>
    </div>
  `;
  messages.appendChild(div);
  scrollToBottom();
}

/* ── Agent badge update ──────────────────────────── */
function updateAgentBadge(agentName, category) {
  const badge = document.getElementById('agentBadge');
  const icons = {
    admission: '🎓', existing_student: '🎒', parent: '👨‍👩‍👧',
    career: '💼', syllabus: '📚', fees: '💰', general: '🏫'
  };
  badge.textContent = `${icons[category] || '🤖'} ${agentName}`;
  badge.classList.remove('hidden');
}

/* ── Typing indicator ────────────────────────────── */
function showTyping(show) {
  document.getElementById('typingIndicator').style.display = show ? 'flex' : 'none';
  if (show) scrollToBottom();
}

/* ── Loading state ───────────────────────────────── */
function setLoading(loading) {
  isLoading = loading;
  const btn = document.getElementById('sendBtn');
  const input = document.getElementById('userInput');
  btn.disabled = loading;
  input.disabled = loading;
}

/* ── Scroll ──────────────────────────────────────── */
function scrollToBottom() {
  const messages = document.getElementById('messages');
  requestAnimationFrame(() => {
    messages.scrollTop = messages.scrollHeight;
  });
}

/* ── Feedback Modal ──────────────────────────────── */
function openFeedback(convId, btn) {
  pendingFeedbackId = convId;
  currentRating = 0;
  document.getElementById('feedbackComment').value = '';
  document.querySelectorAll('#starRating span').forEach(s => s.classList.remove('active'));
  document.getElementById('feedbackModal').style.display = 'flex';
  btn.textContent = '✅ Thanks!';
  btn.disabled = true;
}

function closeFeedback() {
  document.getElementById('feedbackModal').style.display = 'none';
  pendingFeedbackId = null;
}

function setRating(n) {
  currentRating = n;
  document.querySelectorAll('#starRating span').forEach((s, i) => {
    s.classList.toggle('active', i < n);
    s.style.filter = i < n ? 'none' : 'grayscale(0.7)';
  });
}

async function submitFeedback() {
  if (!currentRating) { alert('Please select a rating'); return; }
  const comment = document.getElementById('feedbackComment').value.trim();
  try {
    await fetch(`${API_BASE}/api/feedback`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        session_id: sessionId,
        conversation_id: pendingFeedbackId,
        rating: currentRating,
        comment: comment || null
      })
    });
  } catch (e) { /* silent fail */ }
  closeFeedback();
}

/* ── Copy to clipboard ───────────────────────────── */
function copyToClipboard(btn, text) {
  navigator.clipboard.writeText(text).then(() => {
    const orig = btn.textContent;
    btn.textContent = '✅ Copied!';
    setTimeout(() => { btn.textContent = orig; }, 2000);
  });
}

/* ── Markdown renderer (lightweight) ────────────── */
function renderMarkdown(text) {
  return text
    // Tables (GitHub markdown)
    .replace(/\|(.+)\|\n\|[-| :]+\|\n((?:\|.+\|\n?)*)/g, (_, header, rows) => {
      const ths = header.split('|').map(c => c.trim()).filter(Boolean)
        .map(c => `<th>${c}</th>`).join('');
      const trs = rows.trim().split('\n').map(row => {
        const tds = row.split('|').map(c => c.trim()).filter(Boolean)
          .map(c => `<td>${c}</td>`).join('');
        return `<tr>${tds}</tr>`;
      }).join('');
      return `<table><thead><tr>${ths}</tr></thead><tbody>${trs}</tbody></table>`;
    })
    // Headings
    .replace(/^### (.+)$/gm, '<h3>$1</h3>')
    .replace(/^## (.+)$/gm, '<h3>$1</h3>')
    // Bold & italic
    .replace(/\*\*\*(.+?)\*\*\*/g, '<strong><em>$1</em></strong>')
    .replace(/\*\*(.+?)\*\*/g, '<strong>$1</strong>')
    .replace(/\*(.+?)\*/g, '<em>$1</em>')
    // Code
    .replace(/`(.+?)`/g, '<code>$1</code>')
    // Unordered lists
    .replace(/^[\-\*] (.+)$/gm, '<li>$1</li>')
    .replace(/(<li>.*<\/li>)/s, (m) => `<ul>${m}</ul>`)
    // Line breaks
    .replace(/\n\n+/g, '</p><p>')
    .replace(/\n/g, '<br/>')
    // Wrap in paragraph
    .replace(/^(.+)$/, '<p>$1</p>');
}

/* ── HTML escaping ───────────────────────────────── */
function escapeHtml(text) {
  return text
    .replace(/&/g, '&amp;')
    .replace(/</g, '&lt;')
    .replace(/>/g, '&gt;')
    .replace(/"/g, '&quot;')
    .replace(/'/g, '&#39;');
}

/* ── Init ────────────────────────────────────────── */
document.addEventListener('DOMContentLoaded', () => {
  document.getElementById('userInput').focus();
});
