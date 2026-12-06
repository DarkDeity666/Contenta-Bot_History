const state = {
  scope: 'pending',
  videos: [],
  allVideos: [],
  manualClips: [],
  folderTitle: '',
  mergeQueue: [],
  knownFilenames: new Set(),
  selectedForUpload: new Set(),
  thumbVariant: 0,
  currentEntry: null
};

async function safeParseResponse(res) {
  const txt = await res.text();
  try {
    return JSON.parse(txt);
  } catch (e) {
    const clean = txt.replace(/<[^>]*>/g, ' ').trim().slice(0, 180);
    const hint = res.status === 404
      ? ' (Old studio server process may still be running — run start_servers.py again.)'
      : '';
    return { success: false, error: `HTTP ${res.status}: ${clean || e.message}${hint}` };
  }
}

async function fetchJson(url, opts = {}) {
  const res = await fetch(url, opts);
  return await safeParseResponse(res);
}

function escapeHtml(str) {
  return String(str || '')
    .replace(/&/g, '&amp;')
    .replace(/</g, '&lt;')
    .replace(/>/g, '&gt;')
    .replace(/"/g, '&quot;');
}

function switchTab(tabId) {
  document.querySelectorAll('.nav-pill').forEach(b => b.classList.toggle('active', b.dataset.tab === tabId));
  document.querySelectorAll('.tab-pane').forEach(p => p.classList.toggle('active', p.id === tabId));
}

document.querySelectorAll('.nav-pill').forEach(btn => {
  btn.addEventListener('click', () => switchTab(btn.dataset.tab));
});

function setLoading(show, text = '') {
  const box = document.getElementById('loadingBanner');
  const txt = document.getElementById('loadingText');
  if (!box) return;
  box.classList.toggle('hidden', !show);
  if (text && txt) txt.textContent = text;
}

// ---------------- 1. MERGE ----------------
function sortFlowPartFiles(files) {
  const validExt = /\.(mp4|mov|mkv|webm)$/i;
  const filtered = Array.from(files).filter(f => {
    const rel = f.webkitRelativePath || f.name || '';
    if (!validExt.test(f.name) || f.size < 20000) return false;
    if (rel.includes('/_edited_flow/') || f.name.startsWith('.')) return false;
    return true;
  });
  const normKey = name => {
    const base = name.replace(/\.[^.]+$/, '').trim().toLowerCase();
    const mPart = base.match(/(?:part|scene|clip|ep|pt)[\s._-]*(\d+)/);
    if (mPart) return `0::${String(Number(mPart[1])).padStart(6, '0')}::${base}`;
    const mLead = base.match(/^(\d+)(?:\D|$)/);
    if (mLead) return `0::${String(Number(mLead[1])).padStart(6, '0')}::${base}`;
    const mDup = base.match(/^(.*?)\s*\((\d+)\)$/);
    if (mDup) return `1::${String(Number(mDup[2])).padStart(6, '0')}::${mDup[1].trim()}`;
    return `2::000000::${base}`;
  };
  return filtered.sort((a, b) => normKey(a.name).localeCompare(normKey(b.name), undefined, { numeric: true }));
}

document.getElementById('inputScript')?.addEventListener('input', () => {
  const raw = (document.getElementById('inputScript')?.value || '').trim();
  const words = raw ? raw.split(/\s+/).length : 0;
  const stats = document.getElementById('scriptStats');
  if (stats) stats.textContent = words ? `${words} words` : 'Auto-detect from audio';
});

function updateMergeButtons() {
  const hasCurrent = state.manualClips.length > 0;
  const totalJobs = state.mergeQueue.length + (hasCurrent ? 1 : 0);
  const addBtn = document.getElementById('btnAddQueue');
  const mergeBtn = document.getElementById('btnStartMerge');
  if (addBtn) addBtn.disabled = !hasCurrent;
  if (mergeBtn) {
    mergeBtn.disabled = totalJobs === 0;
    mergeBtn.textContent = totalJobs > 1 ? `Merge Batch (${totalJobs})` : 'Start Merge';
  }
}

function renderSelectedParts() {
  const listEl = document.getElementById('manualClipsList');
  const clearBtn = document.getElementById('btnClearFolder');
  const hint = document.getElementById('folderStatusHint');
  const files = state.manualClips;
  if (!listEl || !hint) return;

  if (!files.length) {
    listEl.classList.add('hidden');
    clearBtn?.classList.add('hidden');
    hint.textContent = 'Select a folder containing ordered video clips.';
    listEl.innerHTML = '';
    updateMergeButtons();
    return;
  }

  listEl.classList.remove('hidden');
  clearBtn?.classList.remove('hidden');
  const folderPrefix = state.folderTitle ? `${state.folderTitle} — ` : '';
  hint.textContent = `${folderPrefix}${files.length} clip(s) queued in order`;

  listEl.innerHTML = files.map((f, i) => `
    <div class="part-row">
      <span><span class="part-index">${String(i + 1).padStart(2, '0')}</span>${escapeHtml(f.name)} <span class="meta-mono" style="margin-left:6px;">${(f.size / (1024 * 1024)).toFixed(1)} MB</span></span>
      <div style="display:flex; gap:4px;">
        <button type="button" class="btn-outline btn-sm" onclick="movePart(${i}, -1)" ${i === 0 ? 'disabled' : ''}>Up</button>
        <button type="button" class="btn-outline btn-sm" onclick="movePart(${i}, 1)" ${i === files.length - 1 ? 'disabled' : ''}>Down</button>
      </div>
    </div>
  `).join('');
  updateMergeButtons();
}

function renderMergeQueue() {
  const box = document.getElementById('mergeQueueBox');
  const list = document.getElementById('mergeQueueList');
  if (!box || !list) return;
  if (!state.mergeQueue.length) {
    box.classList.add('hidden');
    list.innerHTML = '';
    updateMergeButtons();
    return;
  }
  box.classList.remove('hidden');
  list.innerHTML = state.mergeQueue.map((item, idx) => `
    <div class="queue-row">
      <span>
        <span class="part-index">${String(idx + 1).padStart(2, '0')}</span>
        <strong>${escapeHtml(item.label)}</strong>
        <span class="meta-mono" style="margin-left:8px;">${item.clips.length} parts${item.script_text ? ' · custom script' : ' · auto audio'}</span>
      </span>
      <button type="button" class="btn-outline btn-sm" onclick="removeQueuedVideo(${idx})">Remove</button>
    </div>
  `).join('');
  updateMergeButtons();
}

window.removeQueuedVideo = (idx) => {
  state.mergeQueue.splice(idx, 1);
  renderMergeQueue();
};

window.movePart = (idx, dir) => {
  const next = idx + dir;
  if (next < 0 || next >= state.manualClips.length) return;
  const arr = [...state.manualClips];
  [arr[idx], arr[next]] = [arr[next], arr[idx]];
  state.manualClips = arr;
  renderSelectedParts();
};

document.getElementById('btnChooseFolder')?.addEventListener('click', () => {
  document.getElementById('manualFolderInput')?.click();
});

document.getElementById('manualFolderInput')?.addEventListener('change', (ev) => {
  const sorted = sortFlowPartFiles(ev.target?.files || []);
  if (!sorted.length) {
    alert('No valid video files (.mp4/.mov/.mkv/.webm) found in that folder.');
    return;
  }
  state.manualClips = sorted;
  const rel = sorted[0]?.webkitRelativePath || '';
  state.folderTitle = rel.includes('/') ? rel.split('/')[0].replace(/[_-]+/g, ' ').trim() : '';
  renderSelectedParts();
});

function clearCurrentMergeDraft() {
  state.manualClips = [];
  state.folderTitle = '';
  const inp = document.getElementById('manualFolderInput');
  if (inp) inp.value = '';
  renderSelectedParts();
}

document.getElementById('btnClearFolder')?.addEventListener('click', clearCurrentMergeDraft);

document.getElementById('btnAddQueue')?.addEventListener('click', () => {
  if (!state.manualClips.length) return;
  const scriptEl = document.getElementById('inputScript');
  const script_text = (scriptEl?.value || '').trim();
  const label = state.folderTitle || (script_text ? script_text.split(/\n/)[0].slice(0, 42) : `Video ${state.mergeQueue.length + 1}`);
  state.mergeQueue.push({
    label,
    folderTitle: state.folderTitle || '',
    script_text,
    clips: [...state.manualClips]
  });
  if (scriptEl) scriptEl.value = '';
  const stats = document.getElementById('scriptStats');
  if (stats) stats.textContent = 'Auto-detect from audio';
  clearCurrentMergeDraft();
  renderMergeQueue();
});

document.getElementById('btnStartMerge')?.addEventListener('click', async () => {
  const jobs = [...state.mergeQueue];
  if (state.manualClips.length) {
    const script_text = (document.getElementById('inputScript')?.value || '').trim();
    const label = state.folderTitle || (script_text ? script_text.split(/\n/)[0].slice(0, 42) : `Video ${jobs.length + 1}`);
    jobs.push({
      label,
      folderTitle: state.folderTitle || '',
      script_text,
      clips: [...state.manualClips]
    });
  }
  if (!jobs.length) return alert('Select a folder with video clips first.');

  const btn = document.getElementById('btnStartMerge');
  const addBtn = document.getElementById('btnAddQueue');
  btn.disabled = true;
  if (addBtn) addBtn.disabled = true;

  let firstMerged = null;
  const errors = [];

  for (let i = 0; i < jobs.length; i++) {
    const j = jobs[i];
    setLoading(true, `Processing ${i + 1} of ${jobs.length}: ${j.label} (${j.clips.length} clips) — merging, transcribing audio, rendering thumbnail...`);

    const form = new FormData();
    form.append('script_text', j.script_text || '');
    form.append('title', j.folderTitle || '');
    form.append('cover_logo', 'true');
    form.append('logo_position', 'bottom_right');
    form.append('logo_shape', 'clean');
    j.clips.forEach(file => form.append('clips', file, file.name));

    let data;
    try {
      const res = await fetch('/api/studio/merge-uploaded-clips', { method: 'POST', body: form });
      data = await safeParseResponse(res);
    } catch (err) {
      data = { success: false, error: String(err) };
    }

    if (data.success && data.entry) {
      const mergedEntry = { ...data.entry, url: data.video_url, thumbnail_url: data.thumbnail_url || data.entry.thumbnail_url };
      if (!firstMerged) firstMerged = mergedEntry;
      state.selectedForUpload.add(mergedEntry.video_filename);
    } else {
      errors.push(`${j.label}: ${data.error || 'Merge failed'}`);
    }
  }

  setLoading(false);
  state.mergeQueue = [];
  const scriptEl = document.getElementById('inputScript');
  if (scriptEl && firstMerged) scriptEl.value = '';
  const stats = document.getElementById('scriptStats');
  if (stats && firstMerged) stats.textContent = 'Auto-detect from audio';
  clearCurrentMergeDraft();
  renderMergeQueue();

  await loadVideos();
  if (errors.length) {
    alert(`Some merges failed:\n${errors.join('\n')}`);
  }
  if (firstMerged) {
    openPreviewEntry(firstMerged);
  }
});

// ---------------- 2. PREVIEW & PUBLISH ----------------
function renderPreviewStrip() {
  const wrap = document.getElementById('previewStripWrap');
  const strip = document.getElementById('previewBatchStrip');
  const batchBtn = document.getElementById('btnUploadAllPending');
  if (!wrap || !strip || !batchBtn) return;

  const pending = state.allVideos.filter(v => !v.uploaded_video_id);
  const recentUploaded = state.allVideos.filter(v => Boolean(v.uploaded_video_id)).slice(0, 6);
  const shown = [...pending, ...recentUploaded];

  if (!shown.length) {
    wrap.classList.add('hidden');
    batchBtn.disabled = true;
    batchBtn.textContent = 'Upload Pending (0)';
    return;
  }

  wrap.classList.remove('hidden');
  state.allVideos.forEach(v => {
    if (v.uploaded_video_id) state.selectedForUpload.delete(v.video_filename);
  });
  const checkedPending = pending.filter(v => state.selectedForUpload.has(v.video_filename));
  batchBtn.disabled = checkedPending.length === 0;
  batchBtn.textContent = `Upload Pending (${checkedPending.length})`;

  strip.innerHTML = shown.map(v => {
    const isCur = state.currentEntry?.video_filename === v.video_filename;
    const isDone = Boolean(v.uploaded_video_id);
    const isChecked = !isDone && state.selectedForUpload.has(v.video_filename);
    return `
      <div class="batch-chip ${isCur ? 'active' : ''}" onclick="selectPreviewByFilename('${escapeHtml(v.video_filename)}')">
        <div style="display:flex; justify-content:space-between; align-items:center; gap:6px;">
          ${isDone
            ? '<span class="badge ready">Published</span>'
            : `<label style="display:flex; align-items:center; gap:6px; font-size:11px; color:var(--gold); cursor:pointer;" onclick="event.stopPropagation()">
                 <input type="checkbox" ${isChecked ? 'checked' : ''} onchange="togglePendingCheck('${escapeHtml(v.video_filename)}', this.checked)" />
                 Pending
               </label>`}
          <span class="meta-mono">${v.duration}s</span>
        </div>
        <div style="font-size:12.5px; font-weight:500; line-height:1.35;">${escapeHtml(v.youtube_title || v.title)}</div>
      </div>
    `;
  }).join('');
}

window.togglePendingCheck = (filename, checked) => {
  if (checked) state.selectedForUpload.add(filename);
  else state.selectedForUpload.delete(filename);
  renderPreviewStrip();
};

window.selectPreviewByFilename = (filename) => {
  const found = state.allVideos.find(v => v.video_filename === filename);
  if (found) openPreviewEntry(found);
};

function openPreviewEntry(entry) {
  state.currentEntry = entry;
  state.thumbVariant = 0;
  document.getElementById('previewEmptyState')?.classList.add('hidden');
  document.getElementById('previewStage')?.classList.remove('hidden');

  const videoEl = document.getElementById('previewVideoPlayer');
  if (videoEl) videoEl.src = entry.url || `/media/${entry.video_filename}`;
  const thumbEl = document.getElementById('previewThumbImg');
  if (thumbEl) {
    thumbEl.src = entry.thumbnail_url || '';
    thumbEl.closest('.thumb-preview-card')?.classList.remove('hidden');
  }
  document.getElementById('previewTitle').value = entry.youtube_title || entry.title || '';
  document.getElementById('previewDesc').value = entry.description || '';
  const thumbTxtEl = document.getElementById('previewThumbText');
  if (thumbTxtEl) thumbTxtEl.value = entry.thumbnail_label || entry.title || '';
  document.getElementById('btnDownloadVideo').href = entry.url || `/media/${entry.video_filename}`;
  document.getElementById('previewMetaStats').textContent = `${entry.used_flow_clips || 1} clips · ${entry.duration}s · ${entry.size_mb} MB`;

  const uploadBtn = document.getElementById('btnUploadToYt');
  const delBtn = document.getElementById('btnDeletePreview');
  const statusEl = document.getElementById('previewPublishStatus');
  if (entry.uploaded_video_id) {
    delBtn?.classList.add('hidden');
    if (uploadBtn) {
      uploadBtn.disabled = true;
      uploadBtn.textContent = 'Published';
    }
    if (statusEl) {
      statusEl.innerHTML = `<span style="color:var(--green);">Published: <a href="https://youtube.com/shorts/${entry.uploaded_video_id}" target="_blank" style="color:var(--text); text-decoration:underline;">https://youtube.com/shorts/${entry.uploaded_video_id}</a></span>`;
    }
  } else {
    delBtn?.classList.remove('hidden');
    if (uploadBtn) {
      uploadBtn.disabled = false;
      uploadBtn.textContent = 'Upload Video + Thumbnail';
    }
    if (statusEl) statusEl.textContent = '';
  }

  renderPreviewStrip();
  switchTab('tab-preview');
}

async function persistCurrentMeta() {
  if (!state.currentEntry || state.currentEntry.uploaded_video_id) return;
  const title = document.getElementById('previewTitle')?.value || '';
  const description = document.getElementById('previewDesc')?.value || '';
  const r = await fetchJson('/api/videos/update-meta', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({
      video_filename: state.currentEntry.video_filename,
      title,
      description,
      tags: state.currentEntry.tags || []
    })
  });
  if (r.success && r.entry) {
    state.currentEntry.youtube_title = r.entry.youtube_title;
    state.currentEntry.description = r.entry.description;
    const match = state.allVideos.find(v => v.video_filename === state.currentEntry.video_filename);
    if (match) {
      match.youtube_title = r.entry.youtube_title;
      match.description = r.entry.description;
    }
    renderPreviewStrip();
  }
}

document.getElementById('btnSaveMeta')?.addEventListener('click', async () => {
  await persistCurrentMeta();
  const st = document.getElementById('previewPublishStatus');
  if (st && !state.currentEntry?.uploaded_video_id) {
    st.innerHTML = '<span style="color:var(--green);">Saved metadata edits.</span>';
  }
});
document.getElementById('previewTitle')?.addEventListener('change', persistCurrentMeta);
document.getElementById('previewDesc')?.addEventListener('change', persistCurrentMeta);

async function refreshPreviewThumbnail(advanceFrame = false) {
  if (!state.currentEntry) return;
  const regenBtn = document.getElementById('btnRegenThumb');
  const applyBtn = document.getElementById('btnApplyThumbText');
  if (regenBtn) regenBtn.disabled = true;
  if (applyBtn) applyBtn.disabled = true;
  if (advanceFrame) state.thumbVariant = (state.thumbVariant || 0) + 1;

  const lbl = (document.getElementById('previewThumbText')?.value || '').trim();
  const data = await fetchJson('/api/studio/regenerate-thumbnail', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({
      video_filename: state.currentEntry.video_filename,
      thumbnail_label: lbl,
      draw_text: lbl.length > 0,
      variant: state.thumbVariant || 0
    })
  });
  if (regenBtn) regenBtn.disabled = false;
  if (applyBtn) applyBtn.disabled = false;
  if (!data.success) return alert(data.error || 'Thumbnail generation failed');
  state.currentEntry.thumbnail_filename = data.thumbnail_filename;
  state.currentEntry.thumbnail_label = lbl;
  state.currentEntry.thumbnail_url = data.thumbnail_url;
  const thumbEl = document.getElementById('previewThumbImg');
  if (thumbEl) thumbEl.src = data.thumbnail_url;
}

document.getElementById('btnRegenThumb')?.addEventListener('click', () => refreshPreviewThumbnail(true));
document.getElementById('btnApplyThumbText')?.addEventListener('click', () => refreshPreviewThumbnail(false));

window.deleteVideoByFilename = async (filename) => {
  const data = await fetchJson('/api/videos/delete', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ video_filename: filename })
  });
  if (!data.success) return alert(data.error || 'Delete failed');
  state.selectedForUpload.delete(filename);
  if (state.currentEntry?.video_filename === filename) {
    state.currentEntry = null;
    document.getElementById('previewStage')?.classList.add('hidden');
    document.getElementById('previewEmptyState')?.classList.remove('hidden');
  }
  await loadVideos();
};

document.getElementById('btnDeletePreview')?.addEventListener('click', () => {
  if (state.currentEntry) deleteVideoByFilename(state.currentEntry.video_filename);
});

document.getElementById('btnSearchWebMeta')?.addEventListener('click', async () => {
  const btn = document.getElementById('btnSearchWebMeta');
  const title = (document.getElementById('previewTitle')?.value || state.currentEntry?.title || '').trim();
  const transcriptOrDesc = (state.currentEntry?.transcript_text || document.getElementById('previewDesc')?.value || '').trim();
  btn.disabled = true;
  const orig = btn.textContent;
  btn.textContent = 'Searching...';
  const data = await fetchJson('/api/studio/generate-metadata', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({
      script_text: transcriptOrDesc,
      title,
      script_id: state.currentEntry?.script_id || ''
    })
  });
  btn.disabled = false;
  btn.textContent = orig;
  if (!data.success) return alert(data.error || 'Search failed');
  document.getElementById('previewTitle').value = data.youtube_title || title;
  document.getElementById('previewDesc').value = data.description || '';
  if (data.thumbnail_label) {
    const tEl = document.getElementById('previewThumbText');
    if (tEl) tEl.value = data.thumbnail_label;
  }
  if (state.currentEntry && Array.isArray(data.tags)) state.currentEntry.tags = data.tags;
  await persistCurrentMeta();
});

async function uploadSingleEntry(entry, privacy) {
  if (entry.uploaded_video_id) {
    return { success: false, skipped: true, error: 'Already uploaded' };
  }
  return await fetchJson('/api/upload/execute', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({
      video_filename: entry.video_filename,
      thumbnail_filename: entry.thumbnail_filename || '',
      title: entry.youtube_title || entry.title || '',
      description: entry.description || '',
      tags: entry.tags || [],
      privacy
    })
  });
}

document.getElementById('btnUploadToYt')?.addEventListener('click', async () => {
  if (!state.currentEntry) return alert('Merge or select a video first.');
  if (state.currentEntry.uploaded_video_id) return alert('This video is already published on YouTube.');
  await persistCurrentMeta();
  const st = document.getElementById('previewPublishStatus');
  const btn = document.getElementById('btnUploadToYt');
  btn.disabled = true;
  st.textContent = 'Uploading video and thumbnail to YouTube...';

  const data = await uploadSingleEntry(state.currentEntry, document.getElementById('batchPrivacy')?.value || 'public');
  if (data.success) {
    state.currentEntry.uploaded_video_id = data.video_id;
    state.selectedForUpload.delete(state.currentEntry.video_filename);
    await loadVideos();
    openPreviewEntry(state.currentEntry);
  } else {
    btn.disabled = false;
    st.innerHTML = `<span style="color:var(--red);">${escapeHtml(data.error || 'Upload failed — connect YouTube first.')}</span>`;
  }
});

document.getElementById('btnUploadAllPending')?.addEventListener('click', async () => {
  await persistCurrentMeta();
  const queue = state.allVideos.filter(v => !v.uploaded_video_id && state.selectedForUpload.has(v.video_filename));
  if (!queue.length) return alert('No pending videos selected.');
  const privacy = document.getElementById('batchPrivacy')?.value || 'public';
  const btn = document.getElementById('btnUploadAllPending');
  const statusBox = document.getElementById('batchUploadStatus');
  btn.disabled = true;

  let uploadedCount = 0;
  const failures = [];
  for (let i = 0; i < queue.length; i++) {
    const v = queue[i];
    if (statusBox) {
      statusBox.innerHTML = `<span style="color:var(--gold);">Uploading ${i + 1} of ${queue.length}: ${escapeHtml(v.youtube_title || v.title)}...</span>`;
    }
    const r = await uploadSingleEntry(v, privacy);
    if (r.success) {
      v.uploaded_video_id = r.video_id;
      state.selectedForUpload.delete(v.video_filename);
      uploadedCount++;
    } else if (!r.already_uploaded) {
      failures.push(`${v.youtube_title || v.title}: ${r.error}`);
    }
  }

  await loadVideos();
  if (state.currentEntry) {
    const refreshed = state.allVideos.find(x => x.video_filename === state.currentEntry.video_filename);
    if (refreshed) openPreviewEntry(refreshed);
  }
  if (statusBox) {
    statusBox.innerHTML = failures.length
      ? `<span style="color:var(--gold);">Uploaded ${uploadedCount}/${queue.length}. Errors: ${escapeHtml(failures.join(' | '))}</span>`
      : `<span style="color:var(--green);">Batch complete: uploaded ${uploadedCount} video(s). Published history was skipped safely.</span>`;
  }
});

// ---------------- 3. UPLOADS & OAUTH ----------------
async function checkYouTubeStatus() {
  try {
    const data = await fetchJson('/api/youtube/status');
    const dot = document.getElementById('ytStatusDot');
    const bdot = document.getElementById('ytBannerDot');
    const label = document.getElementById('ytStatusLabel');
    const bTitle = document.getElementById('ytBannerTitle');
    const pBadge = document.getElementById('previewYtBadge');
    const pBtn = document.getElementById('btnPreviewConnectYt');

    if (data.authenticated && data.channel) {
      if (dot) dot.className = 'dot online';
      if (bdot) bdot.className = 'dot online';
      if (label) label.textContent = data.channel.title;
      if (bTitle) bTitle.textContent = `Connected: ${data.channel.title}`;
      if (pBadge) { pBadge.textContent = data.channel.title; pBadge.className = 'badge ready'; }
      if (pBtn) pBtn.textContent = 'Switch Account';
    } else {
      if (dot) dot.className = 'dot';
      if (bdot) bdot.className = 'dot';
      if (label) label.textContent = 'YouTube Disconnected';
      if (bTitle) bTitle.textContent = 'YouTube Channel Not Connected';
      if (pBadge) { pBadge.textContent = 'Not Connected'; pBadge.className = 'badge warn'; }
      if (pBtn) pBtn.textContent = 'Connect YouTube';
    }
  } catch (e) {}
}

async function startYouTubeOAuth() {
  const data = await fetchJson('/api/youtube/auth', { method: 'POST' });
  if (data.auth_url) {
    window.open(data.auth_url, '_blank');
    const poll = setInterval(async () => {
      const s = await fetchJson('/api/youtube/status');
      if (s.authenticated) {
        clearInterval(poll);
        checkYouTubeStatus();
      }
    }, 2500);
    setTimeout(() => clearInterval(poll), 120000);
  } else {
    alert(data.error || 'Could not start YouTube authentication');
  }
}

document.getElementById('btnPreviewConnectYt')?.addEventListener('click', startYouTubeOAuth);
document.getElementById('btnAuthYtAction')?.addEventListener('click', startYouTubeOAuth);
document.getElementById('btnLogoutYt')?.addEventListener('click', async () => {
  await fetchJson('/api/youtube/logout', { method: 'POST' });
  checkYouTubeStatus();
});
document.getElementById('btnUploadSecretFile')?.addEventListener('click', () => {
  document.getElementById('clientSecretFileInput')?.click();
});
document.getElementById('clientSecretFileInput')?.addEventListener('change', async (e) => {
  const file = e.target.files?.[0];
  if (!file) return;
  await fetchJson('/api/youtube/save-secret', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: await file.text()
  });
  checkYouTubeStatus();
});

async function loadVideos() {
  const [scopedRes, allRes] = await Promise.all([
    fetchJson(`/api/videos?scope=${state.scope}`),
    fetchJson('/api/videos?scope=all')
  ]);
  state.videos = scopedRes.videos || [];
  state.allVideos = allRes.videos || [];
  const counts = allRes.counts || { pending: 0, uploaded: 0, total: state.allVideos.length };

  state.allVideos.forEach(v => {
    const fn = v.video_filename;
    if (v.uploaded_video_id) {
      state.selectedForUpload.delete(fn);
      state.knownFilenames.add(fn);
    } else if (!state.knownFilenames.has(fn)) {
      state.knownFilenames.add(fn);
      state.selectedForUpload.add(fn);
    }
  });

  const pPill = document.getElementById('pendingHeaderPill');
  if (pPill) pPill.textContent = `Pending: ${counts.pending}`;
  const navPrev = document.getElementById('navPreviewTab');
  if (navPrev) navPrev.textContent = counts.pending ? `Preview (${counts.pending})` : 'Preview';

  const bPend = document.getElementById('btnScopePending');
  const bUp = document.getElementById('btnScopeUploaded');
  const bAll = document.getElementById('btnScopeAll');
  if (bPend && bUp && bAll) {
    bPend.className = state.scope === 'pending' ? 'btn-primary btn-sm' : 'btn-outline btn-sm';
    bUp.className = state.scope === 'uploaded' ? 'btn-primary btn-sm' : 'btn-outline btn-sm';
    bAll.className = state.scope === 'all' ? 'btn-primary btn-sm' : 'btn-outline btn-sm';
    bPend.textContent = `Pending (${counts.pending})`;
    bUp.textContent = `Published (${counts.uploaded})`;
  }

  renderPreviewStrip();

  const grid = document.getElementById('videoGrid');
  if (grid) {
    grid.innerHTML = state.videos.length
      ? state.videos.map(v => `
          <div class="video-card">
            <video src="${v.url}" controls preload="metadata"></video>
            <div style="font-weight:500; font-size:13px; line-height:1.35;">${escapeHtml(v.youtube_title || v.title)}</div>
            <div class="meta-mono">
              ${v.duration}s · ${v.size_mb} MB · ${v.uploaded_video_id ? 'Published' : 'Pending'}
            </div>
            <div style="display:flex; gap:6px; margin-top:auto;">
              <button type="button" class="btn-primary btn-sm" onclick="openVideoFromVault('${escapeHtml(v.video_filename)}')" style="flex:1;">Open</button>
              ${v.uploaded_video_id
                ? `<a href="https://youtube.com/shorts/${v.uploaded_video_id}" target="_blank" class="btn-link btn-outline btn-sm">Watch</a>`
                : `<button type="button" class="btn-danger btn-sm" onclick="deleteVideoByFilename('${escapeHtml(v.video_filename)}')">Delete</button>`}
            </div>
          </div>`).join('')
      : '<div class="card" style="color:var(--muted); font-size:13px;">No videos in this view.</div>';
  }
}

window.openVideoFromVault = (filename) => {
  const v = state.allVideos.find(x => x.video_filename === filename) || state.videos.find(x => x.video_filename === filename);
  if (v) openPreviewEntry(v);
};

document.getElementById('btnRefreshVideos')?.addEventListener('click', loadVideos);
document.getElementById('btnScopePending')?.addEventListener('click', () => { state.scope = 'pending'; loadVideos(); });
document.getElementById('btnScopeUploaded')?.addEventListener('click', () => { state.scope = 'uploaded'; loadVideos(); });
document.getElementById('btnScopeAll')?.addEventListener('click', () => { state.scope = 'all'; loadVideos(); });

checkYouTubeStatus();
loadVideos();
