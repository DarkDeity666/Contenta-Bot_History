const state = {
  scope: 'today',
  videos: [],
  todayVideos: [],
  sheetAttempt: 1,
  videoAttempt: 1,
  currentEntry: null,
  currentPlan: null
};

async function fetchJson(url, opts = {}) {
  const res = await fetch(url, opts);
  return await res.json();
}

function setLoading(show, text = '') {
  const box = document.getElementById('loadingBanner');
  const txt = document.getElementById('loadingText');
  if (!box) return;
  box.classList.toggle('hidden', !show);
  if (text && txt) txt.textContent = text;
}

// ---------------- Navigation ----------------
function switchTab(tabId) {
  document.querySelectorAll('.nav-pill').forEach(b => b.classList.toggle('active', b.dataset.tab === tabId));
  document.querySelectorAll('.tab-pane').forEach(p => p.classList.toggle('active', p.id === tabId));
  if (tabId === 'tab-videos') loadVideos();
  if (tabId === 'tab-upload') checkYouTubeStatus();
}
document.querySelectorAll('.nav-pill').forEach(b => b.addEventListener('click', () => switchTab(b.dataset.tab)));

// ---------------- Flow.google.com Account Controls ----------------
async function loadFlowAccounts() {
  const data = await fetchJson('/api/flow/accounts');
  const sel = document.getElementById('selectFlowAccount');
  if (!sel) return;
  const prev = sel.value;
  sel.innerHTML = (data.accounts || []).map(a =>
    `<option value="${a.name}">${a.label}${a.has_session ? ' (Saved)' : ''}${a.credits ? ` · ${a.credits} cr` : ''}</option>`
  ).join('');
  if (prev && [...sel.options].some(o => o.value === prev)) sel.value = prev;
}

document.getElementById('btnFlowLogin')?.addEventListener('click', async () => {
  const custom = document.getElementById('newFlowAccount').value.trim();
  const acc = custom || document.getElementById('selectFlowAccount').value || 'test';
  const chip = document.getElementById('flowChip');
  if (chip) { chip.className = 'badge warn'; chip.textContent = `Opening ${acc}...`; }
  const data = await fetchJson('/api/flow/login', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ account: acc })
  });
  await loadFlowAccounts();
  document.getElementById('selectFlowAccount').value = data.account || acc;
  if (data.success) {
    if (chip) { chip.className = 'badge warn'; chip.textContent = `Sign in in Edge (${data.account})`; }
  } else {
    alert(data.error || 'Failed to launch Flow window');
  }
});

async function checkFlowStatus() {
  const acc = document.getElementById('selectFlowAccount')?.value || 'test';
  const chip = document.getElementById('flowChip');
  if (!chip) return;
  const st = await fetchJson(`/api/flow/status?account=${encodeURIComponent(acc)}`);
  if (st.authenticated) {
    chip.className = 'badge ready';
    chip.textContent = `Ready (${acc})${st.credits ? ` · ${st.credits} cr` : ''}`;
  } else {
    chip.className = 'badge warn';
    chip.textContent = st.status === 'browser_not_open' ? 'Edge Closed (Click Login)' : 'Needs Google Login';
  }
  loadFlowAccounts();
}
document.getElementById('btnFlowCheck')?.addEventListener('click', checkFlowStatus);

// ---------------- Live Script Parser Counter ----------------
document.getElementById('inputScript')?.addEventListener('input', () => {
  const raw = document.getElementById('inputScript').value || '';
  const words = raw.trim() ? raw.trim().split(/\s+/).length : 0;
  const sec = Math.round(words / 2.4);
  const el = document.getElementById('scriptStats');
  if (el) el.textContent = `${words} words · ~${sec}s runtime`;
});

// ---------------- Step 1 & Step 2: Build / Regenerate 3D Retro Sheet ----------------
async function buildSheet(attempt = 1) {
  const script_text = (document.getElementById('inputScript').value || '').trim();
  if (!script_text) return alert('Please paste your history script first.');
  const enhance_note = (document.getElementById('sheetImproveNote')?.value || '').trim();
  const flow_account = document.getElementById('selectFlowAccount')?.value || 'test';

  state.sheetAttempt = attempt;
  document.getElementById('btnPrepareSheet').disabled = true;
  document.getElementById('btnDislikeSheet').disabled = true;
  setLoading(
    true,
    attempt === 1
      ? `Researching historical era online & generating your retro 3D character via Flow Nano Banana 2.1 (${flow_account}, 0 credits)...`
      : `Regenerating improved retro 3D character (v${attempt}) via Flow Nano Banana 2.1 (0 credits)...`
  );

  const data = await fetchJson('/api/studio/prepare-sheet', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ script_text, flow_account, attempt, enhance_note, use_flow_sheet: true })
  });

  setLoading(false);
  document.getElementById('btnPrepareSheet').disabled = false;
  document.getElementById('btnDislikeSheet').disabled = false;

  if (!data.success) return alert(data.error || 'Sheet generation failed');

  const p = data.plan;
  state.currentPlan = p;
  document.getElementById('stepSheetCard').classList.remove('hidden');
  document.getElementById('stepPreviewCard').classList.add('hidden');
  document.getElementById('sheetImg').src = data.sheet_url;
  document.getElementById('sheetAttemptBadge').textContent = `Sheet v${attempt} · ${p.clips.length} Scenes`;
  document.getElementById('sheetTitlePreview').textContent = p.title;
  document.getElementById('sheetEraPreview').textContent = `${p.era_summary} · (~${p.estimated_flow_credits} Flow credits)`;

  const rBox = document.getElementById('sheetResearchBox');
  if (p.research_notes) {
    rBox.classList.remove('hidden');
    rBox.textContent = `Web Visual Research: ${p.research_notes}`;
  } else {
    rBox.classList.add('hidden');
  }

  document.getElementById('sheetBeatsList').innerHTML = p.clips.map(c => `
    <div class="scene-pill">
      <div style="color:#c4b5fd; font-weight:600; font-size:11px;">Scene ${c.clip_index}</div>
      <div>"${c.spoken_text}"</div>
    </div>
  `).join('');

  document.getElementById('stepSheetCard').scrollIntoView({ behavior: 'smooth', block: 'nearest' });
}

document.getElementById('btnPrepareSheet')?.addEventListener('click', () => buildSheet(1));
document.getElementById('btnDislikeSheet')?.addEventListener('click', () => buildSheet(state.sheetAttempt + 1));

// ---------------- Step 3: Flow Video + Single Human Voice + Seamless Transitions ----------------
async function runVideoPipeline(enhanceAttempt = 1, forceRegen = false) {
  const script_text = (document.getElementById('inputScript').value || '').trim();
  const flow_account = document.getElementById('selectFlowAccount').value || 'test';
  const enhance_note = (document.getElementById('videoImproveNote')?.value || '').trim();

  if (!script_text) return alert('Paste your script first.');

  state.videoAttempt = enhanceAttempt;
  document.getElementById('btnLikeSheet').disabled = true;
  document.getElementById('btnDislikeVideo').disabled = true;
  setLoading(
    true,
    forceRegen
      ? `Enhancing video (v${enhanceAttempt}) on flow.google.com, adding human-paced voiceover, and smoothly syncing transitions...`
      : `Generating animations on flow.google.com (${flow_account}), synthesizing human-paced narration + SFX, and smoothly editing transitions...`
  );

  const data = await fetchJson('/api/studio/render-script', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({
      script_text,
      flow_account,
      mode: 'flow',
      enhance_attempt: enhanceAttempt,
      force_regen_clips: forceRegen,
      enhance_note
    })
  });

  setLoading(false);
  document.getElementById('btnLikeSheet').disabled = false;
  document.getElementById('btnDislikeVideo').disabled = false;

  if (!data.success) {
    alert(`Flow pipeline paused (${data.flow_status || 'error'}): ${data.error}`);
    return;
  }

  const e = data.entry;
  state.currentEntry = e;
  document.getElementById('stepPreviewCard').classList.remove('hidden');
  document.getElementById('publishUnlockBox').classList.add('hidden');
  document.getElementById('previewPublishStatus').textContent = '';

  document.getElementById('previewVideoPlayer').src = data.video_url;
  document.getElementById('previewTitle').value = e.youtube_title || e.title;
  document.getElementById('previewDesc').value = e.description || '';
  document.getElementById('btnDownloadVideo').href = data.video_url;
  document.getElementById('videoMetaBadge').textContent = `v${enhanceAttempt} · ${e.duration}s · ${e.size_mb} MB`;

  document.getElementById('stepPreviewCard').scrollIntoView({ behavior: 'smooth', block: 'nearest' });
  loadVideos();
}

document.getElementById('btnLikeSheet')?.addEventListener('click', () => runVideoPipeline(1, false));
document.getElementById('btnDislikeVideo')?.addEventListener('click', () => runVideoPipeline(state.videoAttempt + 1, true));

document.getElementById('btnLikeVideo')?.addEventListener('click', () => {
  document.getElementById('publishUnlockBox').classList.remove('hidden');
  document.getElementById('publishUnlockBox').scrollIntoView({ behavior: 'smooth', block: 'nearest' });
});

// Direct Publish from Preview Window
document.getElementById('btnPublishNow')?.addEventListener('click', async () => {
  if (!state.currentEntry) return;
  const st = document.getElementById('previewPublishStatus');
  const btn = document.getElementById('btnPublishNow');
  btn.disabled = true;
  st.textContent = 'Uploading to YouTube...';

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

  st.innerHTML = data.success
    ? `<span style="color:var(--green)">✅ Published! <a href="${data.video_url}" target="_blank" style="color:#fff;">${data.video_url}</a></span>`
    : `<span style="color:var(--red)">❌ ${data.error}</span>`;
  loadVideos();
});

// ---------------- Today's 5 Shorts Vault ----------------
async function loadVideos() {
  const [vaultData, todayData] = await Promise.all([
    fetchJson(`/api/videos?scope=${state.scope}`),
    fetchJson('/api/videos?scope=today')
  ]);
  state.videos = vaultData.videos || [];
  state.todayVideos = todayData.videos || [];

  const q = todayData.quota || { used: state.todayVideos.length, max: 5 };
  document.getElementById('quotaBadge').textContent = `Today: ${q.used} / ${q.max} Shorts`;

  const bToday = document.getElementById('btnScopeToday');
  const bArch = document.getElementById('btnScopeArchive');
  if (bToday && bArch) {
    bToday.className = state.scope === 'today' ? 'btn-primary btn-sm' : 'btn-outline btn-sm';
    bArch.className = state.scope === 'archive' ? 'btn-primary btn-sm' : 'btn-outline btn-sm';
    bToday.textContent = `Today's Batch (${state.todayVideos.length})`;
  }

  const grid = document.getElementById('videoGrid');
  if (grid) {
    grid.innerHTML = state.videos.length
      ? state.videos.map(v => `
          <div class="video-card">
            <video src="${v.url}" controls preload="metadata"></video>
            <div style="font-weight:600; font-size:13.5px;">#${v.index} · ${v.title}</div>
            <div style="font-size:12px; color:var(--muted);">
              ${v.duration}s · ${v.size_mb} MB ${v.uploaded_video_id ? '· ✅ Uploaded' : ''}
            </div>
            <div style="display:flex; gap:8px; margin-top:auto;">
              <button class="btn-primary btn-sm" onclick="openInPreview('${v.video_filename}')" style="flex:1;">Open Preview</button>
              <a href="${v.url}" download class="btn-outline btn-sm">Save</a>
            </div>
          </div>`).join('')
      : `<div class="card" style="color:var(--muted);">No Shorts in ${state.scope === 'today' ? "Today's Batch" : 'Archive'} yet.</div>`;
  }
}

window.openInPreview = (filename) => {
  const v = state.videos.find(x => x.video_filename === filename);
  if (!v) return;
  state.currentEntry = v;
  switchTab('tab-create');
  document.getElementById('stepPreviewCard').classList.remove('hidden');
  document.getElementById('publishUnlockBox').classList.add('hidden');
  document.getElementById('previewVideoPlayer').src = v.url;
  document.getElementById('previewTitle').value = v.youtube_title || v.title;
  document.getElementById('previewDesc').value = v.description || '';
  document.getElementById('btnDownloadVideo').href = v.url;
  document.getElementById('stepPreviewCard').scrollIntoView({ behavior: 'smooth' });
};

document.getElementById('btnRefreshVideos')?.addEventListener('click', loadVideos);
document.getElementById('btnScopeToday')?.addEventListener('click', () => { state.scope = 'today'; loadVideos(); });
document.getElementById('btnScopeArchive')?.addEventListener('click', () => { state.scope = 'archive'; loadVideos(); });

// ---------------- YouTube OAuth ----------------
async function checkYouTubeStatus() {
  const data = await fetchJson('/api/youtube/status');
  const dot = document.getElementById('ytStatusDot');
  const bdot = document.getElementById('ytBannerDot');
  const label = document.getElementById('ytStatusLabel');
  const bTitle = document.getElementById('ytBannerTitle');
  if (data.authenticated && data.channel) {
    if (dot) dot.className = 'dot online';
    if (bdot) bdot.className = 'dot online';
    if (label) label.textContent = data.channel.title;
    if (bTitle) bTitle.textContent = `Connected: ${data.channel.title}`;
  } else {
    if (dot) dot.className = 'dot';
    if (bdot) bdot.className = 'dot';
    if (label) label.textContent = 'YouTube Disconnected';
    if (bTitle) bTitle.textContent = 'YouTube Channel Not Connected';
  }
}

async function startYouTubeOAuth() {
  const data = await fetchJson('/api/youtube/auth', { method: 'POST' });
  if (data.success && data.auth_url) window.open(data.auth_url, '_blank');
  else alert(data.error || 'Could not initiate YouTube auth');
}
document.getElementById('btnAuthYtAction')?.addEventListener('click', startYouTubeOAuth);
document.getElementById('btnQuickYtAuth')?.addEventListener('click', startYouTubeOAuth);
document.getElementById('btnLogoutYt')?.addEventListener('click', async () => {
  await fetchJson('/api/youtube/logout', { method: 'POST' });
  checkYouTubeStatus();
});

document.getElementById('btnUploadSecretFile')?.addEventListener('click', () => {
  document.getElementById('clientSecretFileInput').click();
});
document.getElementById('clientSecretFileInput')?.addEventListener('change', async (e) => {
  const file = e.target.files[0];
  if (!file) return;
  await fetchJson('/api/youtube/save-secret', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: await file.text()
  });
  checkYouTubeStatus();
});

loadFlowAccounts().then(checkFlowStatus);
checkYouTubeStatus();
loadVideos();
