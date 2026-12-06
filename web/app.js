const state = {
  scope: 'today',
  videos: [],
  manualClips: [],
  folderTitle: '',
  currentEntry: null
};

async function safeParseResponse(res) {
  const txt = await res.text();
  try {
    return JSON.parse(txt);
  } catch (e) {
    const clean = txt.replace(/<[^>]*>/g, ' ').trim().slice(0, 180);
    const hint = res.status === 404
      ? ' (Old studio server process may still be running — close terminal and run start_servers.py again!)'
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

// ---------------- 1. MERGE PAGE ----------------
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
  if (stats) stats.textContent = `${words} words`;
});

function renderSelectedParts() {
  const listEl = document.getElementById('manualClipsList');
  const clearBtn = document.getElementById('btnClearFolder');
  const mergeBtn = document.getElementById('btnStartMerge');
  const hint = document.getElementById('folderStatusHint');
  const files = state.manualClips;
  if (!listEl || !mergeBtn || !hint) return;

  if (!files.length) {
    listEl.classList.add('hidden');
    clearBtn?.classList.add('hidden');
    mergeBtn.disabled = true;
    hint.textContent = 'Pick the folder containing your video parts — sorted automatically in numeric Part order.';
    listEl.innerHTML = '';
    return;
  }

  listEl.classList.remove('hidden');
  clearBtn?.classList.remove('hidden');
  mergeBtn.disabled = false;
  const folderPrefix = state.folderTitle ? `Folder "${state.folderTitle}" · ` : '';
  hint.textContent = `${folderPrefix}${files.length} part(s) queued in order`;

  listEl.innerHTML = files.map((f, i) => `
    <div class="manual-clip-row">
      <span><strong style="color:#6ee7b7;">#${i + 1}</strong> ${escapeHtml(f.name)} <span style="color:var(--muted);">(${(f.size / (1024 * 1024)).toFixed(1)} MB)</span></span>
      <div style="display:flex; gap:4px;">
        <button type="button" class="btn-outline btn-sm" onclick="movePart(${i}, -1)" ${i === 0 ? 'disabled' : ''}>↑</button>
        <button type="button" class="btn-outline btn-sm" onclick="movePart(${i}, 1)" ${i === files.length - 1 ? 'disabled' : ''}>↓</button>
      </div>
    </div>
  `).join('');
}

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
    alert('No video files (.mp4/.mov/.mkv/.webm) found in that folder.');
    return;
  }
  state.manualClips = sorted;
  const rel = sorted[0]?.webkitRelativePath || '';
  state.folderTitle = rel.includes('/') ? rel.split('/')[0].replace(/[_-]+/g, ' ').trim() : '';
  renderSelectedParts();
});

document.getElementById('btnClearFolder')?.addEventListener('click', () => {
  state.manualClips = [];
  state.folderTitle = '';
  const inp = document.getElementById('manualFolderInput');
  if (inp) inp.value = '';
  renderSelectedParts();
});

document.getElementById('btnStartMerge')?.addEventListener('click', async () => {
  if (!state.manualClips.length) return alert('Select a folder with video parts first.');
  const script_text = (document.getElementById('inputScript')?.value || '').trim();
  const btn = document.getElementById('btnStartMerge');
  btn.disabled = true;
  setLoading(true, `Merging ${state.manualClips.length} parts, covering Gemini logo, and searching web for title & description...`);

  const form = new FormData();
  form.append('script_text', script_text);
  form.append('title', state.folderTitle || '');
  form.append('cover_logo', 'true');
  form.append('logo_position', 'bottom_right');
  form.append('logo_shape', 'circle');
  state.manualClips.forEach(file => form.append('clips', file, file.name));

  let data;
  try {
    const res = await fetch('/api/studio/merge-uploaded-clips', { method: 'POST', body: form });
    data = await safeParseResponse(res);
  } catch (err) {
    data = { success: false, error: String(err) };
  }

  setLoading(false);
  btn.disabled = false;
  if (!data.success) return alert(data.error || 'Merge failed');

  openPreviewEntry({ ...data.entry, url: data.video_url });
  await loadVideos();
});

// ---------------- 2. PREVIEW PAGE ----------------
function openPreviewEntry(entry) {
  state.currentEntry = entry;
  document.getElementById('previewEmptyState')?.classList.add('hidden');
  document.getElementById('previewStage')?.classList.remove('hidden');
  document.getElementById('previewPublishStatus').textContent = '';

  const videoEl = document.getElementById('previewVideoPlayer');
  if (videoEl) videoEl.src = entry.url || `/media/${entry.video_filename}`;
  document.getElementById('previewTitle').value = entry.youtube_title || entry.title || '';
  document.getElementById('previewDesc').value = entry.description || '';
  document.getElementById('btnDownloadVideo').href = entry.url || `/media/${entry.video_filename}`;
  document.getElementById('previewMetaStats').textContent = `${entry.used_flow_clips || 1} part(s) merged · ${entry.duration}s · ${entry.size_mb} MB · Gemini corner covered with Channel Logo`;

  switchTab('tab-preview');
}

document.getElementById('btnSearchWebMeta')?.addEventListener('click', async () => {
  const btn = document.getElementById('btnSearchWebMeta');
  const script_text = (document.getElementById('inputScript')?.value || '').trim();
  const title = (document.getElementById('previewTitle')?.value || state.currentEntry?.title || '').trim();
  btn.disabled = true;
  const orig = btn.textContent;
  btn.textContent = '⏳ Searching web...';
  const data = await fetchJson('/api/studio/generate-metadata', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({
      script_text: script_text || document.getElementById('previewDesc')?.value || '',
      title,
      script_id: state.currentEntry?.script_id || ''
    })
  });
  btn.disabled = false;
  btn.textContent = orig;
  if (!data.success) return alert(data.error || 'Search failed');
  document.getElementById('previewTitle').value = data.youtube_title || title;
  document.getElementById('previewDesc').value = data.description || '';
  if (state.currentEntry && Array.isArray(data.tags)) {
    state.currentEntry.tags = data.tags;
  }
});

document.getElementById('btnUploadToYt')?.addEventListener('click', async () => {
  if (!state.currentEntry) return alert('Merge or select a video first.');
  const st = document.getElementById('previewPublishStatus');
  const btn = document.getElementById('btnUploadToYt');
  btn.disabled = true;
  st.textContent = 'Uploading video with title & description to YouTube...';

  const data = await fetchJson('/api/upload/execute', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({
      video_filename: state.currentEntry.video_filename,
      title: document.getElementById('previewTitle').value,
      description: document.getElementById('previewDesc').value,
      tags: state.currentEntry.tags || [],
      privacy: document.getElementById('previewPrivacy').value
    })
  });
  btn.disabled = false;

  if (data.success) {
    st.innerHTML = `<span style="color:var(--green); font-weight:600;">✅ Uploaded to YouTube! <a href="${data.video_url}" target="_blank" style="color:#fff; text-decoration:underline;">${data.video_url}</a></span>`;
    await loadVideos();
  } else {
    st.innerHTML = `<span style="color:var(--red);">❌ ${escapeHtml(data.error || 'Upload failed — connect YouTube first')}</span>`;
  }
});

// ---------------- 3. UPLOAD VAULT & YOUTUBE AUTH ----------------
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
      if (pBadge) { pBadge.textContent = `YT: ${data.channel.title}`; pBadge.className = 'badge ready'; }
      if (pBtn) pBtn.textContent = '🔄 Switch YouTube';
    } else {
      if (dot) dot.className = 'dot';
      if (bdot) bdot.className = 'dot';
      if (label) label.textContent = 'YouTube Disconnected';
      if (bTitle) bTitle.textContent = 'YouTube Channel Not Connected';
      if (pBadge) { pBadge.textContent = 'YouTube: Not Connected'; pBadge.className = 'badge warn'; }
      if (pBtn) pBtn.textContent = '📺 Connect YouTube';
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
    alert(data.error || 'Could not start YouTube connection');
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
  const vaultData = await fetchJson(`/api/videos?scope=${state.scope}`);
  state.videos = vaultData.videos || [];

  const bToday = document.getElementById('btnScopeToday');
  const bArch = document.getElementById('btnScopeArchive');
  if (bToday && bArch) {
    bToday.className = state.scope === 'today' ? 'btn-primary btn-sm' : 'btn-outline btn-sm';
    bArch.className = state.scope === 'archive' ? 'btn-primary btn-sm' : 'btn-outline btn-sm';
  }

  const grid = document.getElementById('videoGrid');
  if (grid) {
    grid.innerHTML = state.videos.length
      ? state.videos.map(v => `
          <div class="video-card">
            <video src="${v.url}" controls preload="metadata"></video>
            <div style="font-weight:600; font-size:13.5px;">${escapeHtml(v.youtube_title || v.title)}</div>
            <div style="font-size:12px; color:var(--muted);">
              ${v.duration}s · ${v.size_mb} MB ${v.uploaded_video_id ? '· ✅ Uploaded' : '· Ready to Upload'}
            </div>
            <div style="display:flex; gap:8px; margin-top:auto;">
              <button type="button" class="btn-primary btn-sm" onclick="openVideoFromVault('${escapeHtml(v.video_filename)}')" style="flex:1;">Open in Preview</button>
              ${v.uploaded_video_id
                ? `<a href="https://youtube.com/shorts/${v.uploaded_video_id}" target="_blank" class="btn-like btn-sm">▶ Watch</a>`
                : `<a href="${v.url}" download class="btn-outline btn-sm">⬇ Save</a>`}
            </div>
          </div>`).join('')
      : `<div class="card" style="color:var(--muted);">No merged videos here yet.</div>`;
  }
}

window.openVideoFromVault = (filename) => {
  const v = state.videos.find(x => x.video_filename === filename);
  if (v) openPreviewEntry(v);
};

document.getElementById('btnRefreshVideos')?.addEventListener('click', loadVideos);
document.getElementById('btnScopeToday')?.addEventListener('click', () => { state.scope = 'today'; loadVideos(); });
document.getElementById('btnScopeArchive')?.addEventListener('click', () => { state.scope = 'archive'; loadVideos(); });

checkYouTubeStatus();
loadVideos();
