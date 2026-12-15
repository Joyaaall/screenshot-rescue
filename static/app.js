'use strict';
(() => {
  const $ = id => document.getElementById(id);
  const state = { items: [], results: null, status: null, selected: null, zoom: 1, importing: false, polling: false, searchVersion: 0, libraryVersion: 0, query: '', mode: 'hybrid', elapsed: 0, connected: false };
  const inProgress = item => !['ready', 'failed', 'error'].includes(item.status);
  const failed = item => ['failed', 'error'].includes(item.status);
  const statusLabel = item => failed(item) ? 'Processing failed' : item.status === 'ready' ? 'Ready to find' : item.status === 'queued' ? 'Queued' : 'Processing';
  function node(tag, className, text) { const el = document.createElement(tag); if (className) el.className = className; if (text !== undefined) el.textContent = text; return el; }
  function error(message) { $('errorMessage').textContent = message; $('errorBanner').hidden = false; }
  function notice(message) { $('notice').textContent = message; $('notice').hidden = false; }
  async function api(path, options = {}) {
    let response;
    try { response = await fetch(path, { ...options, headers: { Accept: 'application/json', ...(options.headers || {}) } }); }
    catch { throw new Error('Cannot reach the local server. Check that Screenshot Rescue is running, then refresh.'); }
    let data;
    try { data = await response.json(); } catch { throw new Error(`The server returned an unreadable response (${response.status}).`); }
    if (!response.ok) {
      const detail = data.detail || data.error || data.message;
      throw new Error(typeof detail === 'string' ? detail : `Request failed (${response.status}). Please try again.`);
    }
    return data;
  }
  function assetUrl(value) {
    if (!value || typeof value !== 'string') return '';
    try { const url = new URL(value, location.origin); return url.origin === location.origin && ['http:', 'https:'].includes(url.protocol) ? url.href : ''; } catch { return ''; }
  }
  function importedDate(item) {
    if (!item.created_at) return 'Import date unavailable';
    const date = new Date(item.created_at);
    return Number.isNaN(date.getTime()) ? 'Import date unavailable' : `Imported ${date.toLocaleDateString(undefined, { day: 'numeric', month: 'short', year: 'numeric' })}`;
  }
  function renderStatus(data) {
    state.status = data;
    state.connected = true;
    const textOnly = data.semantic_enabled === false;
    const ready = !textOnly && data.model_status === 'ready';
    const ocrReady = data.ocr_status === 'ready';
    $('localTitle').textContent = textOnly ? (ocrReady ? 'OCR/text search ready' : 'Preparing text extraction') : ready ? 'Local model ready' : data.model_status === 'error' ? 'Model needs attention' : 'Local model loading';
    $('statusDot').className = `status-dot${ready || (textOnly && ocrReady) ? ' ready' : !textOnly && data.model_status === 'error' ? ' error' : ''}`;
    $('modelStatus').textContent = textOnly ? 'OCR-only mode · visual search is unavailable by configuration.' : ready ? `${data.model_name || 'Search model'} · ready` : data.model_status === 'error' ? `Model unavailable: ${data.model_error || 'Unknown model error'}` : `${data.model_name || 'Search model'} is loading. Text search remains available.`;
    $('ocrStatus').textContent = `Text extraction: ${data.ocr_status || 'unknown'}`;
    const visual = $('searchMode').querySelector('option[value="semantic"]');
    visual.disabled = !ready;
    visual.textContent = ready ? 'Visual meaning' : textOnly ? 'Visual meaning · not configured' : data.model_status === 'error' ? 'Visual meaning · unavailable' : 'Visual meaning · loading';
    if (!ready && $('searchMode').value === 'semantic') $('searchMode').value = 'hybrid';
    $('searchHint').textContent = textOnly ? 'Text search is available. Visual search is turned off in this configuration.' : ready ? 'Search by extracted text or visual meaning.' : 'Text search is available; visual search needs the model.';
    $('libraryCount').textContent = Number.isFinite(data.total) ? String(data.total) : String(state.items.length);
    renderProcessing();
  }
  function renderProcessing() {
    const processing = state.items.filter(inProgress).length;
    const count = Math.max(processing, Number(state.status?.processing) || 0);
    const failures = Math.max(state.items.filter(failed).length, Number(state.status?.failed) || 0);
    $('processingPanel').hidden = !count && !state.importing;
    $('processingTitle').textContent = state.importing ? 'Importing your screenshots…' : `${count} screenshot${count === 1 ? '' : 's'} queued or processing`;
    $('processingText').textContent = `Your library updates automatically. ${failures ? `${failures} failed — open a screenshot to retry.` : 'Text and image indexing may finish at different times.'}`;
  }
  function renderGallery() {
    const items = state.results === null ? state.items : state.results;
    const gallery = $('gallery');
    gallery.replaceChildren(); gallery.setAttribute('aria-busy', 'false');
    const searching = state.results !== null;
    $('galleryTitle').textContent = searching ? 'Search results' : 'All screenshots';
    $('resultCount').textContent = searching ? `${items.length} found · ${Math.round(state.elapsed)} ms` : `${items.length} screenshot${items.length === 1 ? '' : 's'}`;
    $('clearSearch').hidden = !searching;
    $('sortLabel').textContent = searching ? 'Most relevant first' : 'Newest imported first';
    $('emptyState').hidden = items.length !== 0;
    $('emptyTitle').textContent = searching ? 'Not quite the right memory.' : 'A fresh start for your camera roll.';
    $('emptyText').textContent = searching ? `No matches for “${state.query}”. Try fewer words, a different search mode, or wait for processing to finish.` : 'Import your first screenshots. We’ll extract the text so the useful things you saved are easy to find again.';
    $('emptyImport').hidden = searching;
    for (const item of items) {
      const card = node('article', 'screenshot-card');
      const open = node('button', 'card-open'); open.type = 'button'; open.setAttribute('aria-label', `Open ${item.filename || 'screenshot'}`);
      open.addEventListener('click', () => openPreview(item.id));
      const picture = node('div', 'card-image');
      const url = assetUrl(item.thumbnail_url || item.original_url);
      if (url) {
        const img = node('img'); img.src = url; img.alt = ''; img.loading = 'lazy'; img.decoding = 'async';
        img.addEventListener('error', () => { img.remove(); picture.prepend(node('span', 'image-unavailable', 'Preview unavailable')); }, { once: true }); picture.append(img);
      } else picture.append(node('span', 'image-unavailable', 'Preview not yet available'));
      picture.append(node('span', `card-status${failed(item) ? ' failed' : ''}`, statusLabel(item)));
      const body = node('div', 'card-body');
      const title = node('h3', '', item.filename || 'Untitled screenshot'); title.title = item.filename || '';
      body.append(title, node('p', '', importedDate(item))); open.append(picture, body);
      const foot = node('div', 'card-foot');
      const dimensions = item.width && item.height ? `${item.width} × ${item.height}` : 'Image';
      foot.append(node('span', '', item.match_type ? `Matched: ${item.match_type}` : dimensions));
      if (failed(item)) { const retry = node('button', 'text-button', 'Retry ↻'); retry.type = 'button'; retry.addEventListener('click', () => retryItem(item.id, retry)); foot.append(retry); }
      card.append(open, foot); gallery.append(card);
    }
  }
  async function loadLibrary() {
    const version = ++state.libraryVersion;
    const data = await api('/api/screenshots');
    if (version !== state.libraryVersion) return;
    state.items = Array.isArray(data.items) ? data.items : [];
    $('libraryCount').textContent = String(data.total ?? state.items.length);
    if (state.results !== null) {
      const fresh = new Map(state.items.map(item => [String(item.id), item]));
      state.results = state.results.filter(item => fresh.has(String(item.id))).map(item => ({ ...item, ...fresh.get(String(item.id)), match_type: item.match_type }));
    }
    renderGallery(); renderProcessing();
    if (state.selected) {
      const current = state.items.find(item => String(item.id) === String(state.selected.id));
      if (current) { state.selected = current; renderPreviewText(); }
    }
  }
  async function refresh() {
    if (state.polling) return;
    state.polling = true;
    try {
      const results = await Promise.allSettled([api('/api/status'), loadLibrary()]);
      if (results[0].status === 'fulfilled') renderStatus(results[0].value);
      const problem = results.find(result => result.status === 'rejected');
      if (problem) throw problem.reason;
    } catch (err) {
      error(err.message);
      $('localTitle').textContent = 'Connection interrupted'; $('statusDot').className = 'status-dot error';
      $('gallery').setAttribute('aria-busy', 'false');
      if (!state.connected) $('resultCount').textContent = 'Could not load library';
    } finally { state.polling = false; }
  }
  async function search() {
    const query = $('searchInput').value.trim();
    if (!query && !$('resultAmount').value.trim()) { clearSearch(); return; }
    const mode = $('searchMode').value;
    if (mode === 'semantic' && state.status?.semantic_enabled === false) { notice('Visual search is turned off in this configuration. Choose Text + meaning or Exact text to search extracted text.'); return; }
    if (mode === 'semantic' && state.status?.model_status !== 'ready') { error('Visual meaning search is available only when the local model is ready. Try exact text for now.'); return; }
    const version = ++state.searchVersion;
    $('searchButton').disabled = true; $('searchButton').textContent = 'Searching…'; $('gallery').setAttribute('aria-busy', 'true');
    try {
      const params = new URLSearchParams({ q: query, mode, amount: $('resultAmount').value });
      const data = await api(`/api/search?${params}`);
      if (version !== state.searchVersion) return;
      state.results = Array.isArray(data.items) ? data.items : []; state.query = query; state.mode = mode; state.elapsed = Number(data.elapsed_ms) || 0;
      $('errorBanner').hidden = true; if (data.warnings?.length) notice(data.warnings.join(' ')); renderGallery();
    } catch (err) { if (version === state.searchVersion) error(err.message); }
    finally { if (version === state.searchVersion) { $('searchButton').disabled = false; $('searchButton').textContent = 'Search ↗'; $('gallery').setAttribute('aria-busy', 'false'); } }
  }
  function clearSearch() {
    ++state.searchVersion; state.results = null; state.query = ''; $('searchInput').value = ''; $('searchButton').disabled = false; $('searchButton').textContent = 'Search ↗'; renderGallery();
  }
  async function importFiles(files) {
    if (!files.length) return;
    if (state.importing) { error('An import is already in progress. Wait for it to finish before adding another batch.'); return; }
    state.importing = true; renderProcessing();
    const data = new FormData(); for (const file of files) data.append('files', file);
    $('importButton').disabled = true; $('sidebarImport').disabled = true; $('emptyImport').disabled = true; $('browseButton').disabled = true;
    try {
      const result = await api('/api/import', { method: 'POST', body: data });
      const duplicates = Number(result.duplicates) || 0;
      const count = Math.max(0, (result.items?.length || 0) - duplicates);
      notice(`${count} screenshot${count === 1 ? '' : 's'} imported.${duplicates ? ` ${duplicates} duplicate${duplicates === 1 ? '' : 's'} skipped.` : ''}${state.results !== null ? ' Your current search is preserved. Clear search to see new imports.' : ' Processing continues in the background.'}`);
      if (result.errors?.length) error(result.errors.map(item => `${item.filename || 'File'}: ${item.error || 'Could not import'}`).join('\n'));
      else $('errorBanner').hidden = true;
      await refresh();
    } catch (err) { error(err.message); }
    finally { state.importing = false; $('fileInput').value = ''; for (const id of ['importButton', 'sidebarImport', 'emptyImport', 'browseButton']) $(id).disabled = false; renderProcessing(); }
  }
  function renderPreviewText() {
    const item = state.selected; if (!item) return;
    $('previewTitle').textContent = item.filename || 'Screenshot';
    $('previewMeta').textContent = `${importedDate(item)}${item.width && item.height ? ` · ${item.width} × ${item.height} px` : ''}`;
    $('previewStatus').textContent = statusLabel(item);
    $('previewText').textContent = item.ocr_text || (inProgress(item) ? 'Text extraction is in progress. This view updates automatically.' : failed(item) ? 'Text could not be extracted. You can retry processing below.' : 'No readable text was found in this image.');
    $('previewError').hidden = !item.error; $('previewError').textContent = item.error || '';
    $('retryButton').hidden = !failed(item); $('copyText').disabled = !item.ocr_text;
  }
  async function openPreview(id) {
    try {
      const item = await api(`/api/screenshots/${encodeURIComponent(id)}`);
      state.selected = item; state.zoom = 1; renderPreviewText();
      const url = assetUrl(item.original_url); const img = $('previewImage');
      img.style.width = '100%'; img.alt = `Original screenshot: ${item.filename || 'untitled'}`;
      if (url) { img.src = url; $('originalLink').href = url; $('originalLink').hidden = false; } else { img.removeAttribute('src'); $('originalLink').hidden = true; }
      $('zoomReset').textContent = '100%'; $('previewDialog').showModal();
      $('imageViewport').scrollTop = 0; $('imageViewport').scrollLeft = 0;
    } catch (err) { error(err.message); }
  }
  async function retryItem(id, button) {
    button.disabled = true;
    try {
      const item = await api(`/api/screenshots/${encodeURIComponent(id)}/retry`, { method: 'POST' });
      if (state.selected && String(state.selected.id) === String(id)) { state.selected = item; renderPreviewText(); }
      notice('Retry requested. Processing status updates automatically.'); await refresh();
    } catch (err) { if ($('previewDialog').open) { $('previewError').textContent = err.message; $('previewError').hidden = false; } else error(err.message); }
    finally { button.disabled = false; }
  }
  function zoom(delta) { state.zoom = delta === 0 ? 1 : Math.min(4, Math.max(.5, state.zoom + delta)); $('previewImage').style.width = `${Math.round(state.zoom * 100)}%`; $('zoomReset').textContent = `${Math.round(state.zoom * 100)}%`; }
  $('searchForm').addEventListener('submit', event => { event.preventDefault(); search(); });
  $('searchMode').addEventListener('change', () => { if (state.results !== null) search(); });
  $('resultAmount').addEventListener('change', () => { if (state.results !== null) search(); });
  document.querySelectorAll('[data-query]').forEach(button => button.addEventListener('click', () => { $('searchInput').value = button.dataset.query; search(); }));
  for (const id of ['importButton', 'sidebarImport', 'browseButton', 'emptyImport']) $(id).addEventListener('click', () => $('fileInput').click());
  $('fileInput').addEventListener('change', event => importFiles(Array.from(event.target.files)));
  $('libraryButton').addEventListener('click', () => { clearSearch(); refresh(); });
  $('clearSearch').addEventListener('click', clearSearch);
  $('refreshButton').addEventListener('click', refresh);
  $('dismissError').addEventListener('click', () => { $('errorBanner').hidden = true; });
  $('searchInput').addEventListener('search', () => { if (!$('searchInput').value) clearSearch(); });
  $('closePreview').addEventListener('click', () => $('previewDialog').close());
  $('previewDialog').addEventListener('close', () => { state.selected = null; });
  $('previewImage').addEventListener('error', () => { if ($('previewDialog').open) { $('previewError').textContent = 'The original image could not be loaded. Try refreshing the library.'; $('previewError').hidden = false; } });
  $('zoomIn').addEventListener('click', () => zoom(.25)); $('zoomOut').addEventListener('click', () => zoom(-.25)); $('zoomReset').addEventListener('click', () => zoom(0));
  $('copyText').addEventListener('click', async () => {
    try { await navigator.clipboard.writeText(state.selected?.ocr_text || ''); $('copyText').textContent = 'Copied'; setTimeout(() => { $('copyText').textContent = 'Copy text'; }, 1800); }
    catch { $('previewError').textContent = 'Clipboard access was denied. Select the text and copy it manually.'; $('previewError').hidden = false; }
  });
  $('retryButton').addEventListener('click', () => { if (state.selected) retryItem(state.selected.id, $('retryButton')); });
  $('deleteButton').addEventListener('click', () => { $('deleteError').hidden = true; $('deleteDialog').showModal(); $('cancelDelete').focus(); });
  $('cancelDelete').addEventListener('click', () => $('deleteDialog').close());
  $('confirmDelete').addEventListener('click', async () => {
    if (!state.selected) return;
    const id = state.selected.id; $('confirmDelete').disabled = true;
    try {
      await api(`/api/screenshots/${encodeURIComponent(id)}`, { method: 'DELETE' });
      // Read the exact library after deletion before reporting success.
      await loadLibrary();
      if (state.items.some(item => String(item.id) === String(id))) throw new Error('The screenshot is still present. Deletion could not be verified.');
      $('deleteDialog').close(); $('previewDialog').close(); notice('Screenshot permanently removed from your library.'); await refresh();
    } catch (err) { $('deleteError').textContent = err.message; $('deleteError').hidden = false; }
    finally { $('confirmDelete').disabled = false; }
  });
  document.addEventListener('keydown', event => {
    const typing = /INPUT|TEXTAREA|SELECT/.test(event.target.tagName) || event.target.isContentEditable;
    if (event.key === '/' && !typing && !$('previewDialog').open && !$('deleteDialog').open && !event.ctrlKey && !event.metaKey) { event.preventDefault(); $('searchInput').focus(); }
  });
  let dragDepth = 0;
  const hasFiles = event => Array.from(event.dataTransfer?.types || []).includes('Files');
  document.addEventListener('dragenter', event => { if (hasFiles(event)) { event.preventDefault(); dragDepth++; $('dragOverlay').hidden = false; } });
  document.addEventListener('dragover', event => { if (hasFiles(event)) { event.preventDefault(); event.dataTransfer.dropEffect = 'copy'; } });
  document.addEventListener('dragleave', event => { if (hasFiles(event)) { dragDepth = Math.max(0, dragDepth - 1); if (!dragDepth) $('dragOverlay').hidden = true; } });
  document.addEventListener('drop', event => { if (hasFiles(event)) { event.preventDefault(); dragDepth = 0; $('dragOverlay').hidden = true; importFiles(Array.from(event.dataTransfer.files)); } });
  window.addEventListener('blur', () => { dragDepth = 0; $('dragOverlay').hidden = true; });
  refresh();
  setInterval(() => { if (!document.hidden) refresh(); }, 4000);
  document.addEventListener('visibilitychange', () => { if (!document.hidden) refresh(); });
})();
