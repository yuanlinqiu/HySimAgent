'use strict';

(() => {
  const t = (source, values = {}) => globalThis.window?.vicI18n?.t(source, values) ??
    source.replace(/\{(\w+)\}/g, (_, key) => values[key] ?? `{${key}}`);
  const answerPhases = new Set(['partial_answer', 'final_answer']);
  function splitFinalMessage(message) {
    // Some legacy replies put both a draft and the final result in one item.
    // Honor only explicit, unfenced answer delimiters, not English prose or tables.
    let fence = null, offset = 0, boundary = null;
    for (const line of message.text.split('\n')) {
      const marker = line.match(/^ {0,3}(`{3,}|~{3,})(.*)$/);
      if (marker) {
        if (!fence) fence = [marker[1][0], marker[1].length];
        else if (marker[1][0] === fence[0] && marker[1].length >= fence[1] && !marker[2].trim()) fence = null;
      } else if (!fence) {
        const delimiter = line.match(/^ {0,3}(?:Final answer:\s*$|Let's produce final\.)/i);
        if (delimiter && message.text.slice(offset + delimiter[0].length).trim()) {
          boundary = {start: offset, end: offset + delimiter[0].length};
        }
      }
      offset += line.length + 1;
    }
    if (!boundary) return {answer: message};
    const text = message.text.slice(0, boundary.start).trim();
    return {
      process: text ? {...message, id: `${message.id}::process`, phase: 'commentary', text} : null,
      answer: {...message, text: message.text.slice(boundary.end).trimStart()},
    };
  }
  function groupMessages(messages, {running = false} = {}) {
    const groups = [];
    for (const message of messages) {
      if (message.role === 'user') groups.push({id: message.id, user: message, messages: []});
      else if (message.role === 'assistant' && (message.text || '').trim()) {
        if (!groups.length) groups.push({id: `orphan-${message.id}`, user: null, messages: []});
        groups.at(-1).messages.push(message);
      }
    }
    return groups.map((group, index) => {
      const active = running && index === groups.length - 1;
      const last = group.messages.at(-1);
      const invalid = !active && (last?.output_error === 'invalid_tool_text' ||
        /^(?:[A-Za-z_]{1,24})?<tool_call(?:\s[^>]*)?>[\s\S]*<\/tool_call>$/i.test((last?.text || '').trim()));
      // Connection errors do not invalidate an already completed answer.
      // Failed/interrupted turns carry their own persisted outcome.
      const failed = invalid || group.messages.some(m => ['failed', 'interrupted'].includes(m.turn_status || m.status));
      const explicitFinal = group.messages.some(m => m.phase === 'final_answer');
      // Older providers omit phase. Keep their last completed message as the
      // answer only after the turn ends; never guess from its language or tables.
      const inferred = !active && !failed && !explicitFinal && last && !last.phase && last.status === 'completed' ? last.id : null;
      const answers = [], process = [];
      for (const message of group.messages) {
        if (!failed && (message.phase === 'final_answer' || message.id === inferred)) {
          const parts = splitFinalMessage(message);
          if (parts.process) process.push(parts.process);
          answers.push(parts.answer);
        } else if (!failed && answerPhases.has(message.phase)) answers.push(message);
        else process.push(message);
      }
      const finalComplete = answers.some(m => (m.phase === 'final_answer' || m.id === inferred) && m.status === 'completed');
      return {...group, active, stopped: failed, invalid, answers, process, finalComplete};
    });
  }

  function createRenderer({root, renderText}) {
    const document = root.ownerDocument;
    const turns = new Map(), messages = new Map();
    const element = (tag, className) => {
      const node = document.createElement(tag); node.className = className; return node;
    };
    function children(parent, nodes) {
      // Reconcile in place so streaming and reconnects retain disclosure focus
      // and the user's open/closed choice.
      nodes.forEach((node, index) => {
        if (parent.children[index] !== node) parent.insertBefore(node, parent.children[index] || null);
      });
      for (const child of [...parent.children]) if (!nodes.includes(child)) child.remove();
    }
    function messageNode(value) {
      let saved = messages.get(value.id);
      if (!saved) {
        const node = element('article', `chat-message ${value.role}`);
        node.dataset.messageId = value.id;
        saved = {node}; messages.set(value.id, saved);
      }
      saved.node.setAttribute('aria-label', t(value.role === 'user' ? '你' : '流域助手'));
      saved.node.dataset.status = value.status || '';
      const display = value.display_text ?? value.text ?? '';
      if (saved.text !== display) {
        renderText(saved.node, display, value.role); saved.text = display;
      }
      return saved.node;
    }
    function render(values, options) {
      const groups = groupMessages(values, options);
      const nodes = groups.map(group => {
        let entry = turns.get(group.id);
        if (!entry) {
          const node = element('section', 'chat-turn');
          const details = element('details', 'chat-process');
          const summary = element('summary', 'chat-process-summary');
          const title = element('span', 'chat-process-title');
          const count = element('span', 'chat-process-count');
          const status = element('span', 'chat-process-status');
          const content = element('div', 'chat-process-content');
          const answers = element('div', 'chat-answers');
          summary.append(title, count, status); details.append(summary, content);
          details.open = !group.finalComplete;
          entry = {node, details, summary, title, count, status, content, answers, finalComplete: false};
          turns.set(group.id, entry);
        }
        if (group.finalComplete && !entry.finalComplete) entry.details.open = false;
        entry.finalComplete = group.finalComplete;
        entry.details.dataset.status = group.finalComplete ? 'completed' : group.stopped ? 'interrupted' : group.active ? 'running' : 'ended';
        entry.title.textContent = t('处理过程');
        entry.count.textContent = t('{count} 条', {count: group.process.length});
        entry.status.textContent = t(group.invalid ? '回复异常' : group.finalComplete ? '已结束' : group.stopped ? '已停止' : group.active ? '进行中' : '已结束');
        children(entry.content, group.process.map(messageNode));
        children(entry.answers, group.answers.map(messageNode));
        children(entry.node, [
          ...(group.user ? [messageNode(group.user)] : []),
          ...(group.process.length ? [entry.details] : []),
          ...(group.answers.length ? [entry.answers] : []),
        ]);
        return entry.node;
      });
      children(root, nodes);
      const liveTurns = new Set(groups.map(group => group.id));
      const liveMessages = new Set(groups.flatMap(group => [group.user, ...group.process, ...group.answers])
        .filter(Boolean).map(message => message.id));
      for (const id of turns.keys()) if (!liveTurns.has(id)) turns.delete(id);
      for (const id of messages.keys()) if (!liveMessages.has(id)) messages.delete(id);
    }
    function reset() { turns.clear(); messages.clear(); root.replaceChildren(); }
    return {render, reset};
  }
  const api = {groupMessages, createRenderer};
  if (typeof module !== 'undefined' && module.exports) module.exports = api;
  if (typeof window !== 'undefined') window.WorkbenchChatHistory = api;
})();
