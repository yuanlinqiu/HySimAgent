'use strict';

(() => {
  const t = (source, values = {}) => globalThis.window?.vicI18n?.t(source, values) ??
    source.replace(/\{(\w+)\}/g, (_, key) => values[key] ?? `{${key}}`);
  const labels = {codex: 'Codex', claude: 'Claude Code', opencode: 'OpenCode', deepseek: 'DeepSeek Harness'};

  function createController({$, api, onSelect, onError}) {
    const harness = $('chat-harness'), model = $('chat-model');
    const refresh = $('chat-profiles-refresh');
    let catalog = null, loading = false, refreshPending = false, failed = false, rendered = '';
    const remembered = new Map();
    let state = {jobId: null, profile: '', harness: '', busy: false, online: false, confirmedProfile: '', boundModel: ''};

    function option(value, text, disabled = false) {
      const node = document.createElement('option');
      node.value = value; node.textContent = text; node.disabled = disabled;
      return node;
    }

    function render() {
      const profiles = catalog?.profiles || [];
      const id = state.profile || catalog?.default_profile || '';
      const selected = profiles.find(item => item.id === id);
      const currentHarness = selected?.harness || state.harness;
      const retainedModel = !selected && state.jobId && state.profile && state.boundModel;
      // Only a successful backend snapshot can replace a record's remembered choice.
      if (state.jobId && state.online && !state.busy && selected?.available &&
          state.profile === state.confirmedProfile && selected.id === state.confirmedProfile) {
        if (!remembered.has(state.jobId)) remembered.set(state.jobId, new Map());
        remembered.get(state.jobId).set(selected.harness, selected.id);
      }
      const signature = JSON.stringify([profiles, id, currentHarness, retainedModel, globalThis.window?.vicI18n?.locale]);
      if (signature !== rendered) {
        rendered = signature;
        const groups = [...new Set(profiles.map(item => item.harness).filter(Boolean))];
        harness.replaceChildren(...groups.map(name => option(name, labels[name] || name,
          !profiles.some(item => item.harness === name && item.available))));
        if (!groups.includes(currentHarness)) harness.prepend(option(currentHarness || '',
          retainedModel && currentHarness ? labels[currentHarness] || currentHarness : t('未选择 Harness'), true));
        const models = profiles.filter(item => item.harness === currentHarness);
        model.replaceChildren(...models.map(item => {
          const name = item.model || item.id;
          return option(item.id, item.available ? name : t('{name}（不可用）', {name}), !item.available);
        }));
        if (!selected) model.prepend(option(id, retainedModel ? t('{name}（此对话）', {name: retainedModel}) :
          id ? t('{id}（未登记）', {id}) : t('未配置模型'), true));
      }
      harness.value = currentHarness || '';
      model.value = id;
      const locked = !state.jobId || !state.online || state.busy || loading;
      harness.disabled = locked || failed || !profiles.some(item => item.available);
      model.disabled = locked || failed || !profiles.some(item => item.harness === currentHarness && item.available);
      refresh.disabled = loading || state.busy;
    }

    async function load() {
      if (loading || state.busy) return;
      loading = true; refreshPending = false; failed = false; render();
      try { catalog = await api('/api/harnesses'); }
      catch (failure) { failed = true; onError(failure.message || '无法读取模型配置'); }
      finally { loading = false; render(); }
      if (refreshPending) return load();
    }

    harness.addEventListener('change', () => {
      if (harness.disabled) return;
      const candidates = (catalog?.profiles || []).filter(item => item.harness === harness.value && item.available);
      const current = catalog?.profiles.find(item => item.id === state.profile);
      const currentModel = current?.model || state.boundModel;
      const previous = remembered.get(state.jobId)?.get(harness.value);
      const selected = candidates.find(item => currentModel && item.model === currentModel) ||
        candidates.find(item => item.id === previous) ||
        candidates.find(item => item.id === catalog.default_profile) || candidates[0];
      if (selected) onSelect(selected.id);
    });
    model.addEventListener('change', () => {
      if (!model.disabled && catalog?.profiles.some(item => item.id === model.value && item.available)) onSelect(model.value);
    });
    refresh.addEventListener('click', load);
    render();
    return {
      load,
      invalidate() { refreshPending = true; return load(); },
      update(value) {
        state = {...state, ...value};
        render();
        if (refreshPending) return load();
      },
    };
  }

  const api = {createController};
  if (typeof module !== 'undefined' && module.exports) module.exports = api;
  if (typeof window !== 'undefined') window.WorkbenchChatSelection = api;
})();
