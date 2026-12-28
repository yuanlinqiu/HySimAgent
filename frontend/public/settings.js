'use strict';

(() => {
  const labels = {codex: 'Codex', claude: 'Claude Code', opencode: 'OpenCode', deepseek: 'DeepSeek Harness'};
  const presets = {
    openai: 'https://api.openai.com/v1',
    deepseek: 'https://api.deepseek.com',
  };
  const guideTitles = {'first-run': 'Getting started', connections: 'Model setup', blumenau: 'BLUMENAU case', workbench: 'Using the workbench', results: 'Reading results'};

  function createSettings({byId, request, translate, onChanged}) {
    const el = name => byId('settings-' + name);
    const dialog = el('dialog'), form = el('connection-form');
    const report = (node, message = '', tone = '') => {
      node.textContent = message ? translate(message) : '';
      node.dataset.tone = tone;
    };
    let view = null, busy = false, testId = '', generation = 0;
    let guideGeneration = 0, topics = [], topic = '', activePage = 'connections';
    let opener = null;

    function savedModels(connection) {
      return connection?.models || (connection?.model ? [connection.model] : []);
    }

    function updateKeyHint() {
      const existing = view?.connection;
      const reuse = existing?.has_key && existing.base_url === el('url').value.trim().replace(/\/+$/, '');
      el('key').required = !reuse && !testId;
      el('key-hint').textContent = translate(testId ? 'Key accepted for this test.' : reuse ?
        'Leave blank to use the saved key for this endpoint.' : 'Saving stores the key on the workbench host.');
    }

    function controls() {
      el('fields').disabled = busy;
      el('cancel').disabled = busy;
      el('test').disabled = busy || !view || !!testId;
      el('save').disabled = busy || !testId;
      el('edit').disabled = el('restore').disabled = el('scan').disabled = busy;
    }

    function invalidate() {
      testId = '';
      updateKeyHint();
      controls();
      report(el('status'));
    }

    function summary() {
      const active = view?.profiles?.find(item => item.id === view.default_profile);
      const connection = view?.connection;
      el('endpoint').textContent = connection?.base_url || (active ? translate('Default from configuration file') : '');
      el('default').textContent = connection ? savedModels(connection).join('\n') :
        active ? [active.model || active.id, active.available ? '' : translate('Unavailable')].filter(Boolean).join(' · ') : translate('No model configured');
      el('edit').textContent = translate(view?.connection ? 'Edit API connection' : 'Add API connection');
      el('restore').hidden = !view?.can_restore_default || !form.hidden;
      const list = el('cli-list');
      list.replaceChildren();
      for (const cli of view?.clis || []) {
        const item = document.createElement('li'), state = document.createElement('small');
        state.dataset.installed = String(cli.installed);
        state.textContent = translate(cli.installed ? 'Installed' : 'Not detected');
        item.append(labels[cli.id] || cli.id, state); list.append(item);
      }
      el('summary').hidden = !view || !form.hidden;
      el('cli-section').hidden = !view;
      el('cli-help').hidden = !view || view.clis.some(cli => cli.installed);
      el('edit').hidden = !form.hidden;
      controls();
    }

    function edit() {
      const c = view?.connection;
      el('model').value = savedModels(c).join('\n');
      el('url').value = c?.base_url || '';
      el('provider').value = Object.keys(presets).find(id => presets[id] === el('url').value) || 'custom';
      el('key').value = '';
      form.hidden = false; invalidate(); summary();
    }

    function stopEditing() {
      form.hidden = true; testId = ''; el('key').value = '';
      summary();
    }

    async function load(preserveForm = false) {
      const ticket = ++generation;
      const keepDraft = preserveForm === true && !form.hidden;
      busy = true;
      if (keepDraft) { testId = ''; controls(); }
      else { view = null; stopEditing(); }
      el('retry').hidden = true; report(el('status'), 'Checking local configuration…');
      try {
        const result = await request('/api/settings/connection');
        if (ticket !== generation) return;
        view = result; report(el('status'));
        if (keepDraft) updateKeyHint();
        else if (!view.connection && !view.profiles?.some(row => row.available)) edit();
      } catch (error) {
        if (ticket === generation) { report(el('status'), error.message, 'error'); el('retry').hidden = false; }
      } finally {
        if (ticket === generation) { busy = false; summary(); }
      }
    }

    function post(action, body) {
      return request('/api/settings/connection/' + action, {method: 'POST',
        headers: {'Content-Type': 'application/json'}, body: JSON.stringify(body)});
    }

    async function submit(action) {
      if (busy || !view) return;
      if (action === 'test' && !form.reportValidity()) return;
      if (action === 'save' && !testId) return;
      const ticket = generation;
      busy = true; controls();
      try {
        if (action === 'test') {
          testId = ''; report(el('status'), 'Sending a short request to the selected provider…');
          const models = el('model').value.split(/\r?\n/).map(id => id.trim()).filter(Boolean);
          const payload = {base_url: el('url').value.trim(), models};
          if (el('key').value) payload.api_key = el('key').value;
          const result = await post('test', payload);
          if (ticket !== generation) return;
          if (!result.tested || !result.test_id) throw new Error('Connection test did not complete.');
          testId = result.test_id; el('key').value = ''; updateKeyHint();
          report(el('status'), 'Connection verified. Ready to save.', 'success');
        } else {
          const result = await post(action, action === 'save' ? {test_id: testId} : {});
          onChanged();
          if (ticket !== generation) return;
          view = result; stopEditing();
          report(el('status'), action === 'save' ? 'Saved for new conversations.' : 'Configuration file default restored.', 'success');
        }
      } catch (error) {
        if (ticket === generation) {
          testId = ''; updateKeyHint(); report(el('status'), error.message, 'error');
        }
      } finally {
        if (ticket === generation) { busy = false; controls(); }
      }
    }

    function renderTopics() {
      const node = el('guide-topics');
      node.replaceChildren();
      for (const item of topics) {
        const button = document.createElement('button');
        button.type = 'button'; button.textContent = translate(guideTitles[item.id] || item.title);
        if (item.id === topic) button.setAttribute('aria-current', 'page');
        button.addEventListener('click', () => openGuide(item.id));
        node.append(button);
      }
    }

    async function openGuide(id, anchor = '') {
      const ticket = ++guideGeneration;
      const article = el('guide-article');
      topic = id; renderTopics(); article.replaceChildren();
      report(el('guide-status'), 'Loading guide…');
      try {
        if (!topics.length) {
          const index = await request('/api/settings/guides');
          if (ticket !== guideGeneration) return;
          topics = index.topics; renderTopics();
        }
        const doc = await request('/api/settings/guides/' + encodeURIComponent(id));
        if (ticket !== guideGeneration) return;
        // This endpoint renders only the server's allowlisted, bundled documents.
        article.innerHTML = doc.html;
        report(el('guide-status'));
        const target = anchor && byId('guide-heading-' + anchor);
        if (target && article.contains(target)) target.scrollIntoView({block: 'start'});
        else if (!topics.some(item => item.id === id)) article.scrollIntoView({block: 'start'});
        else el('guide').scrollTop = 0;
      } catch (error) {
        if (ticket === guideGeneration) report(el('guide-status'), error.message, 'error');
      }
    }

    function section(page, guideId) {
      activePage = page;
      for (const name of ['connections', 'guide']) {
        el(name).hidden = name !== page;
        const button = el(name + '-tab');
        if (name === page) button.setAttribute('aria-current','page');
        else button.removeAttribute('aria-current');
      }
      if (page === 'guide') openGuide(guideId || topic || 'first-run');
    }

    function open(source) {
      opener = source; dialog.showModal();
      section('connections'); load();
    }
    byId('open-settings').addEventListener('click', event => open(event.currentTarget));
    el('close').addEventListener('click', () => dialog.close());
    dialog.addEventListener('close', () => {
      ++generation; ++guideGeneration; testId = ''; el('key').value = ''; busy = false;
      opener?.focus();
    });
    el('connections-tab').addEventListener('click', () => section('connections'));
    el('guide-tab').addEventListener('click', () => section('guide'));
    el('cli-guide').addEventListener('click', () => section('guide','connections'));
    el('guide-article').addEventListener('click', event => {
      const link = event.target.closest('a[data-guide-topic]');
      if (link) { event.preventDefault(); openGuide(link.dataset.guideTopic, link.dataset.guideAnchor || ''); }
    });
    el('edit').addEventListener('click', () => { edit(); el('provider').focus(); });
    el('cancel').addEventListener('click', () => { stopEditing(); report(el('status')); el('edit').focus(); });
    el('retry').addEventListener('click', () => load(true));
    el('scan').addEventListener('click', () => load(true));
    el('provider').addEventListener('change', () => {
      const preset = presets[el('provider').value];
      el('url').value = preset || ''; el('key').value = '';
      invalidate();
    });
    el('url').addEventListener('input', () => { el('provider').value = 'custom'; el('key').value = ''; });
    form.addEventListener('input', invalidate);
    form.addEventListener('change', invalidate);
    form.addEventListener('submit', event => { event.preventDefault(); submit('test'); });
    el('save').addEventListener('click', () => submit('save'));
    el('restore').addEventListener('click', () => submit('disable'));
    document.addEventListener('vic:languagechange', () => {
      if (view) { summary(); updateKeyHint(); }
      if (activePage === 'guide') renderTopics();
    });
  }

  if (typeof module !== 'undefined' && module.exports) module.exports = {createSettings};
  if (typeof window !== 'undefined') createSettings({byId: id => document.getElementById(id),
    request: api, translate: source => window.vicI18n.t(source),
    onChanged: () => window.dispatchEvent(new Event('workbench:models-changed'))});
})();
