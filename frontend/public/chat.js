'use strict';

// Chat uses server-side profiles and never handles model credentials.
(() => {
  const t = (source, values = {}) => window.vicI18n?.t(source, values) ??
    source.replace(/\{(\w+)\}/g, (_, key) => values[key] ?? `{${key}}`);
  const chat = { status: 'disconnected', configured: false, online: false, pending: false,
    error: '', model: '', boundModel: '', harnessLabel: '流域助手', messages: new Map(), activity: '', autoConnected: false,
    jobId: null, generation: 0, events: null, profile: '', harness: '', confirmedProfile: '' };
  const input = $('chat-input');
  const body = $('chat-body');
  const send = $('chat-send');
  const hasRunnableDraft = () => !!state.draft && extractionModes(state.result?.report).extraction !== 'd8';
  const history = window.WorkbenchChatHistory.createRenderer({root: $('chat-messages'), renderText});
  const selection = window.WorkbenchChatSelection.createController({$, api,
    onSelect: profile => connection('connect', {profile}), onError: message => toast(message, true)});

  function inline(parent, text) {
    const address = '/api/analysis-files/[0-9a-f]{32}/(?:[0-9a-f]{24}|[0-9a-f]{32})/[A-Za-z0-9](?:[A-Za-z0-9_.-]*[A-Za-z0-9_-])?';
    const permitted = new RegExp('^' + address + '$');
    const token = new RegExp('\\[([^\\]\\n]+)\\]\\(\\x60?(' + address + ')\\x60?\\)|\\x60([^\\x60\\n]+)\\x60|\\*\\*([^*\\n]+)\\*\\*|(?<![A-Za-z0-9_./:-])(' + address + ')(?![A-Za-z0-9_/-])', 'g');
    let offset = 0;
    for (const hit of text.matchAll(token)) {
      parent.append(document.createTextNode(text.slice(offset, hit.index)));
      const url = hit[2] || (hit[3] && permitted.test(hit[3]) ? hit[3] : hit[5]);
      if (url && url.split('/')[3] === chat.jobId) {
        const link = document.createElement('a');
        link.href = url;
        link.target = "_blank";
        link.rel = "noopener";
        link.textContent = hit[1]?.replace(/^\x60(.+)\x60$/, '$1') || url.split('/').at(-1);
        parent.append(link);
      } else if (hit[3]) {
        const code = document.createElement('code');
        code.textContent = hit[3];
        parent.append(code);
      } else if (hit[4]) {
        const strong = document.createElement('strong');
        inline(strong, hit[4]);
        parent.append(strong);
      } else {
        parent.append(document.createTextNode(hit[0]));
      }
      offset = hit.index + hit[0].length;
    }
    parent.append(document.createTextNode(text.slice(offset)));
  }

  function renderText(node, text, role) {
    node.replaceChildren();
    if (role === 'user') { node.textContent = text; return; }
    // Preserve historical message text; render its existing result fields as a table.
    if (text.includes('运行完成') && !text.includes('| ---')) {
      text = text.replace(/(?:^[-*] [^\n]+[：:][^\n]*\n?){2,}/gm, (group) => {
        const rows = group.trim().split('\n').map((line) => {
          const pair = line.replace(/^[-*] /, '').match(/^([^：:]+)[：:]\s*(.*)$/);
          return `| ${pair[1]} | ${pair[2]} |`;
        });
        return '| 项目 | 内容 |\n| --- | --- |\n' + rows.join('\n') + '\n';
      });
    }
    // Render a small Markdown subset with DOM text nodes, never model-supplied HTML.
    let paragraph = null, list = null, code = null, fence = null;
    const lines = text.split('\n');
    const cells = (line) => line.trim().replace(/^\|/, '').replace(/\|$/, '').split(/(?<!\\)\|/).map((cell) => cell.trim().replace(/\\\|/g, '|'));
    for (let index = 0; index < lines.length; index++) {
      const line = lines[index];
      const marker = line.match(/^ {0,3}(`{3,}|~{3,})(.*)$/);
      if (marker && (!code || (marker[1][0] === fence[0] && marker[1].length >= fence[1] && !marker[2].trim()))) {
        paragraph = list = null;
        if (code) { code = fence = null; continue; }
        fence = [marker[1][0], marker[1].length];
        const pre = document.createElement('pre'); code = document.createElement('code');
        pre.append(code); node.append(pre); continue;
      }
      if (code) { code.append(document.createTextNode(line + '\n')); continue; }
      if (!line.trim()) { paragraph = list = null; continue; }
      if (line.includes('|') && index + 1 < lines.length && cells(lines[index + 1]).every((cell) => /^:?-{3,}:?$/.test(cell))) {
        paragraph = list = null;
        const headers = cells(line), wrapper = document.createElement('div'), table = document.createElement('table');
        wrapper.className = 'chat-table-wrap';
        const head = document.createElement('thead'), row = document.createElement('tr');
        for (const label of headers) { const cell = document.createElement('th'); cell.scope = 'col'; inline(cell, label); row.append(cell); }
        head.append(row); table.append(head);
        const tbody = document.createElement('tbody'); index += 2;
        while (index < lines.length && /(?<!\\)\|/.test(lines[index]) &&
               !/^ {0,3}(?:#{1,6}\s|[-*+]\s|\d+[.)]\s|\x60{3,}|~{3,})/.test(lines[index])) {
          const values = cells(lines[index]), tr = document.createElement('tr');
          headers.forEach((_, i) => { const td = document.createElement('td'); inline(td, values[i] || ''); tr.append(td); });
          tbody.append(tr); index++;
        }
        index--; table.append(tbody); wrapper.append(table); node.append(wrapper); continue;
      }
      const heading = line.match(/^#{1,6}\s+(.+)$/);
      if (heading) {
        const h = document.createElement('h3'); inline(h, heading[1]); node.append(h); paragraph = list = null; continue;
      }
      const bullet = line.match(/^\s*(?:([-*])|\d+\.)\s+(.+)$/);
      if (bullet) {
        const tag = bullet[1] ? 'UL' : 'OL';
        if (!list || list.tagName !== tag) { list = document.createElement(tag.toLowerCase()); node.append(list); }
        const item = document.createElement('li'); inline(item, bullet[2]); list.append(item); paragraph = null; continue;
      }
      list = null;
      if (!paragraph) { paragraph = document.createElement('p'); node.append(paragraph); }
      else paragraph.append(document.createTextNode('\n'));
      inline(paragraph, line);
    }
  }

  function nearBottom() { return body.scrollHeight - body.scrollTop - body.clientHeight < 70; }
  function scrollBottom() { body.scrollTop = body.scrollHeight; }
  function renderMessages() {
    history.render([...chat.messages.values()], {running: chat.status === 'running'});
    const visible = [...chat.messages.values()].some(item => (item.text || '').trim());
    $('chat-empty').hidden = visible;
    $('assistant-panel').classList.toggle('has-chat', visible);
  }
  function message(value) {
    const follow = nearBottom();
    chat.messages.set(value.id, { ...value });
    renderMessages();
    if ($('assistant-panel').hidden && value.role === 'assistant' && value.text) $('chat-toggle').querySelector('.chat-notice').hidden = false;
    if (follow) scrollBottom();
  }

  function controls() {
    const follow = nearBottom();
    renderMessages();
    if (follow) scrollBottom();
    const running = chat.status === 'running';
    const ready = !!chat.jobId && chat.online && chat.status === 'ready';
    const connecting = chat.pending || chat.status === 'connecting';
    const status = !chat.online ? '未连接' : running ? '回复中' : connecting ? '连接中' : ready ? '已连接' : chat.configured ? '连接' : '待配置';
    const harness = t(chat.harnessLabel);
    $('chat-status').textContent = t(status);
    $('chat-connect').dataset.status = chat.online ? chat.status : 'disconnected';
    $('chat-connect').disabled = !chat.jobId || running || connecting || !chat.online;
    $('chat-title').textContent = harness;
    $('chat-logo').dataset.harness = chat.harness;
    $('chat-title').title = chat.model ? `${harness} · ${chat.model}` : harness;
    $('chat-connect').title = t(ready ? '重新读取当前模型配置并连接' : '连接 {harness}', {harness});
    $('chat-connect').setAttribute('aria-label', t(ready ? '重新连接 {harness}' : '连接 {harness}', {harness}));
    input.disabled = connecting || (!ready && !running) || !state.configReady;
    selection.update({jobId: chat.jobId, profile: chat.profile,
      harness: chat.harness, boundModel: chat.boundModel,
      busy: running || connecting, online: chat.online, confirmedProfile: chat.confirmedProfile});
    const calibration = state.draft?.purpose === 'calibration';
    const runnable = hasRunnableDraft();
    const configuredPrompt = calibration ? '按当前配置开始率定，或继续提问…' : '按当前配置开始模拟，或继续提问…';
    input.placeholder = t(!chat.jobId ? '选择提取记录后开始对话' : !chat.configured ? '配置 API 后连接' :
      ready || running ? (runnable ? configuredPrompt : '向 {harness} 提问…') : '连接助手后开始对话', {harness});
    send.disabled = !chat.jobId || !chat.online || chat.pending || (!running && (!ready || !state.configReady || !input.value.trim()));
    $('chat-run').hidden = !runnable;
    $('chat-run').firstChild.nodeValue = t(calibration ? '开始率定' : '开始模拟');
    const availability = window.WorkbenchRuns?.readiness();
    $('chat-run').disabled = !runnable || !ready || chat.pending || !state.configReady ||
      (availability?.jobId === chat.jobId && availability.status === 'blocked');
    $('chat-empty').querySelector('h2').textContent = t(chat.jobId ? '你的流域助手' : '选择一条提取记录');
    $('chat-toggle').setAttribute('aria-label', t($('assistant-panel').hidden ? '打开流域对话' : '收起流域对话'));
    send.classList.toggle('stopping', running);
    send.title = t(running ? '停止回复' : '发送消息');
    send.setAttribute('aria-label', send.title);
    $('chat-send-icon').setAttribute('href', running ? '#i-stop' : '#i-up');
    $('chat-error').textContent = chat.error ? t(chat.error) : '';
    $('chat-error').hidden = !chat.error;
    const activity = chat.activity || (running ? '正在生成回复…' : '');
    $('chat-activity').textContent = t(activity);
    $('chat-activity').hidden = !activity;
    $('chat-activity').classList.toggle('busy', running);
    $('chat-messages').setAttribute('aria-busy', String(running));
  }

  async function post(action, data = {}, jobId = chat.jobId) {
    return api(`/api/chat/${action}`, { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ ...data, job_id: jobId }) });
  }

  function snapshot(value) {
    if (value.job_id !== chat.jobId) return;
    chat.status = value.status; chat.configured = value.configured; chat.model = value.model;
    chat.harnessLabel = value.harness_label || '流域助手';
    chat.harness = value.harness || '';
    chat.profile = value.selected_profile || value.profile_override || value.profile || '';
    chat.boundModel = value.configured && value.selected_profile && value.profile === value.selected_profile ? value.model : '';
    chat.confirmedProfile = value.connected && value.configured && !value.error && !value.configuration_changed &&
      ['ready', 'running'].includes(value.status) && value.profile === chat.profile ? value.profile : '';
    // An empty configuration is represented by the connection button, not a permanent help paragraph.
    chat.error = value.error || '';
    chat.activity = '';
    chat.messages.clear();
    for (const item of value.messages) chat.messages.set(item.id, {...item});
    controls(); scrollBottom();
    if (value.configured && value.status === 'disconnected' && !chat.pending && !chat.autoConnected && !$('assistant-panel').hidden) {
      chat.autoConnected = true; connection('connect');
    }
  }

  async function connection(action, data = {}) {
    const generation = chat.generation, key = chat.jobId;
    if (!key || chat.pending || ['running', 'connecting'].includes(chat.status)) return;
    chat.pending = true; chat.error = ''; controls();
    try { const value = await post(action, data, key); if (generation === chat.generation) snapshot(value); }
    catch (error) {
      if (generation === chat.generation) {
        try {
          const current = await api(`/api/chat/status?job_id=${encodeURIComponent(key)}`);
          if (generation === chat.generation) snapshot(current);
        } catch (_) { if (generation === chat.generation) chat.status = 'disconnected'; }
        if (generation === chat.generation) chat.error = error.message;
      }
    }
    finally { if (generation === chat.generation) { chat.pending = false; controls(); } }
    if (generation === chat.generation && chat.status === 'ready' && !$('assistant-panel').hidden) input.focus();
  }

  async function submit() {
    if (send.disabled) return;
    const generation = chat.generation, key = chat.jobId;
    if (chat.status === 'running') {
      chat.pending = true; controls();
      try { await post('interrupt', {}, key); }
      catch (error) { if (generation === chat.generation) chat.error = error.message; }
      finally { if (generation === chat.generation) { chat.pending = false; controls(); } }
      return;
    }
    const text = input.value.trim();
    if (!text) return;
    chat.pending = true; chat.error = ''; controls();
    try {
      await post('message', {text, configuration_revision: state.configurationRevision,
        ui_language: window.vicI18n?.locale || 'zh-CN'}, key);
      if (generation === chat.generation) { input.value = ''; input.style.height = ''; scrollBottom(); }
    } catch (error) {
      if (generation === chat.generation) { chat.error = error.message; loadConfiguration({ id: key, comid: state.selected.comid }); }
    } finally { if (generation === chat.generation) { chat.pending = false; controls(); if (!$('assistant-panel').hidden) input.focus(); } }
  }

  $('chat-connect').addEventListener('click', () => connection('connect'));
  $('chat-run').addEventListener('click', () => {
    if (!hasRunnableDraft()) return;
    input.value = t(state.draft?.purpose === 'calibration' ? '按当前配置开始率定' : '按当前配置开始模拟');
    controls(); submit();
  });
  send.addEventListener('click', submit);
  input.addEventListener('input', () => {
    input.style.height = 'auto'; input.style.height = `${Math.min(180, Math.max(66, input.scrollHeight))}px`; controls();
  });
  input.addEventListener('keydown', (event) => {
    if (event.key === 'Enter' && !event.shiftKey && !event.isComposing && event.keyCode !== 229) {
      event.preventDefault(); if (chat.status !== 'running') submit();
    }
  });

  function subscribe() {
    if (!chat.jobId || chat.events) return;
    const generation = chat.generation;
    const events = new EventSource(`/api/chat/events?job_id=${encodeURIComponent(chat.jobId)}`);
    chat.events = events;
    events.onmessage = ({ data }) => {
    if (generation !== chat.generation) return;
    const event = JSON.parse(data);
    chat.online = true;
    if (event.type === 'snapshot') snapshot(event.snapshot);
    else if (event.type === 'state') {
      chat.status = event.status; chat.model = event.model; chat.error = event.error;
      if (event.harness_label) chat.harnessLabel = event.harness_label;
      if (event.harness) chat.harness = event.harness;
      if (event.status === 'running') chat.activity = '';
    } else if (event.type === 'message') message(event.message);
    else if (event.type === 'delta') {
      const item = chat.messages.get(event.message_id);
      if (item) { message({ ...item, text: item.text + event.text }); chat.activity = ''; }
    } else if (event.type === 'activity') chat.activity = event.text;
    controls();
  };
    events.onerror = () => { if (generation === chat.generation) { chat.online = false; chat.error = 'WSL 服务连接中断'; controls(); } };
  }
  function recordChanged() {
    const key = state.result ? state.job : null;
    if (key === chat.jobId) return;
    chat.events?.close(); chat.events = null; chat.jobId = key; chat.generation++;
    chat.status = 'disconnected'; chat.pending = chat.online = chat.autoConnected = false;
    chat.error = chat.activity = ''; chat.harnessLabel = '流域助手'; input.value = '';
    chat.model = chat.boundModel = chat.profile = chat.harness = chat.confirmedProfile = '';
    chat.messages.clear(); history.reset();
    $('assistant-panel').classList.remove('has-chat'); $('chat-empty').hidden = false;
    $('chat-toggle').querySelector('.chat-notice').hidden = true;
    controls(); if (!$('assistant-panel').hidden) subscribe();
  }
  function toggle(open) {
    $('assistant-panel').hidden = !open;
    $('chat-toggle').setAttribute('aria-expanded', String(open));
    $('chat-toggle').setAttribute('aria-label', t(open ? '收起流域对话' : '打开流域对话'));
    if (open) {
      $('chat-toggle').querySelector('.chat-notice').hidden = true;
      subscribe();
      selection.load();
      if (chat.online && chat.configured && chat.status === 'disconnected') connection('connect');
      if (!input.disabled) input.focus();
    } else $('chat-toggle').focus();
  }
  $('chat-toggle').addEventListener('click', () => toggle($('assistant-panel').hidden));
  $('chat-close').addEventListener('click', () => toggle(false));
  document.addEventListener('keydown', (event) => {
    if (event.key === 'Escape' && !document.querySelector('dialog[open]') && !$('assistant-panel').hidden) toggle(false);
  });
  document.addEventListener('vic:languagechange', controls);
  window.addEventListener('workbench:models-changed', () => selection.invalidate());
  window.addEventListener('recordchange', recordChanged);
  window.addEventListener('configurationchange', controls);
  window.addEventListener('readinesschange', controls);
  window.addEventListener('pagehide', () => chat.events?.close());
  recordChanged();
  controls();
})();
