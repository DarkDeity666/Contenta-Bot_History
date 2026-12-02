const state = {
  activeTab: 'tab-create',
  scope: 'today',
  videos: [],
  todayVideos: []
};

const SAMPLES = {
  cleo: {
    title: 'Cleopatra Lived Closer to the Moon Landing Than the Great Pyramid',
    script: `Cleopatra lived closer to the first Moon landing than to the building of the Great Pyramid. Here is how that can be true. The Great Pyramid at Giza was built for Pharaoh Khufu around 4,500 years ago. Cleopatra VII lived much later, ruling Egypt in the first century BCE. And Apollo 11 landed on the Moon in 1969. Count the years: more time separates Cleopatra from the pyramid builders than separates Cleopatra from the Moon landing. By the time she was queen, the pyramids had already stood for thousands of years. They were ancient monuments even to her. Cleopatra's world was also very different from the Egypt of the pyramid age. She lived during the rise of Rome, spoke Greek as part of the Ptolemaic ruling dynasty, and became Egypt's last active pharaoh. So when we picture Cleopatra beside the pyramids, remember: she wasn't living in the same era as the people who built them. To her, those giant monuments were already deep history.`
  },
  molasses: {
    title: 'The Deadly 1919 Boston Wave of Molasses',
    script: `A wave of molasses rushed through Boston, and it was deadly. On January 15, 1919, a large storage tank burst in the city's North End. It released about 2.3 million gallons of molasses into nearby streets. The surge damaged buildings, swept away structures, and trapped people and horses in the thick liquid and debris. Rescuers arrived quickly, but moving through the molasses was difficult. The disaster killed 21 people and injured around 150. It became known as the Great Molasses Flood. The company that owned the tank argued that sabotage had caused the explosion. Victims' families challenged that explanation. After years of legal proceedings and testimony, the court found the company responsible. The tank had been poorly built and inadequately inspected.`
  },
  tunguska: {
    title: 'The Asteroid That Flattened a Siberian Forest Without a Crater',
    script: `An explosion over Siberia flattened a forest and left no crater. So what hit the ground? On the morning of June 30, 1908, people in a remote part of Siberia saw a brilliant fireball cross the sky. Then came a tremendous blast. Witnesses far from the site reported a flash and a shockwave; closer to the explosion, people and buildings were knocked down. The blast flattened millions of trees across a huge area. But when researchers finally reached the region, they found no impact crater and no confirmed large fragment from the object. That's because the leading explanation is that a space rock broke apart high in the atmosphere. Its blast wave and heat did the damage before it could reach the ground.`
  }
};

async function fetchJson(url, opts = {}) {
  const res = await fetch(url, opts);
  return await res.json();
}

function switchTab(tabId) {
  state.activeTab = tabId;
  document.querySelectorAll('.nav-item').forEach(b => b.classList.toggle('active', b.dataset.tab === tabId));
  document.querySelectorAll('.tab-pane').forEach(p => p.classList.toggle('active', p.id === tabId));
  if (tabId === 'tab-videos' || tabId === 'tab-upload') loadVideos();
  if (tabId === 'tab-upload') checkYouTubeStatus();
}

document.querySelectorAll('.nav-item').forEach(b => b.addEventListener('click', () => switchTab(b.dataset.tab)));
document.getElementById('btnConnectYt')?.addEventListener('click', () => switchTab('tab-upload'));

// Sample loaders
document.getElementById('btnSampleCleo')?.addEventListener('click', () => {
  document.getElementById('inputTitle').value = SAMPLES.cleo.title;
  document.getElementById('inputScript').value = SAMPLES.cleo.script;
});
document.getElementById('btnSampleMolasses')?.addEventListener('click', () => {
  document.getElementById('inputTitle').value = SAMPLES.molasses.title;
  document.getElementById('inputScript').value = SAMPLES.molasses.script;
});
document.getElementById('btnSampleTunguska')?.addEventListener('click', () => {
  document.getElementById('inputTitle').value = SAMPLES.tunguska.title;
  document.getElementById('inputScript').value = SAMPLES.tunguska.script;
});

// Preview 3D Plan
document.getElementById('btnPreviewPlan')?.addEventListener('click', async () => {
  const title = document.getElementById('inputTitle').value;
  const script_text = document.getElementById('inputScript').value;
  const box = document.getElementById('shotPlanBox');
  box.classList.remove('hidden');
  box.innerHTML = 'Planning 3D diorama scenes...';
  const data = await fetchJson('/api/studio/preview-plan', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ title, script_text })
  });
  if (!data.success) {
    box.innerHTML = `<span style="color:var(--danger)">${data.error}</span>`;
    return;
  }
  box.innerHTML = `
    <div style="font-size:13px; margin-bottom:8px;">
      <strong>${data.shots.length} 3D Shots Directed</strong> · Self-Learning Memory Runs: ${data.memory.runs} (Avg QA ${data.memory.avg_qa_score}/100)
      · Suggested YouTube Title: <code>${data.seo.youtube_title}</code>
    </div>
    <div style="display:grid; grid-template-columns: repeat(auto-fill, minmax(230px, 1fr)); gap:8px; max-height:240px; overflow-y:auto;">
      ${data.shots.map(s => `
        <div style="background:var(--bg-input); border:1px solid var(--border-color); border-radius:8px; padding:8px; font-size:12px;">
          <div style="color:var(--primary); font-weight:600;">Shot ${s.id} (${s.startSec}s - ${s.endSec}s)</div>
          <div style="color:var(--text-muted); font-size:11px;">Env: <strong>${s.scene}</strong> | Look: ${s.look} | ${s.transition}</div>
          <div style="margin-top:4px; line-height:1.3;">"${s.clause}"</div>
        </div>
      `).join('')}
    </div>`;
});

// Generate full 3D Short
document.getElementById('btnRenderShort')?.addEventListener('click', async () => {
  const btn = document.getElementById('btnRenderShort');
  const status = document.getElementById('renderStatusMsg');
  const resBox = document.getElementById('renderResultBox');
  const title = document.getElementById('inputTitle').value;
  const script_text = document.getElementById('inputScript').value;
  const voice_preset = document.getElementById('selectVoice').value;

  btn.disabled = true;
  status.textContent = 'Synthesizing voice + Nafay SFX + rendering Three.js GPU frames + running QA...';
  resBox.classList.add('hidden');

  const data = await fetchJson('/api/studio/render-script', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ title, script_text, voice_preset })
  });
  btn.disabled = false;

  if (!data.success) {
    status.innerHTML = `<span style="color:var(--danger)">Failed: ${data.error}</span>`;
    return;
  }

  status.innerHTML = `<span style="color:var(--success)">Done in ${data.duration}s audio | ${data.shots_count} shots | QA ${data.qa.score}/100 | ${data.qa.lufs} LUFS</span>`;
  resBox.classList.remove('hidden');
  resBox.innerHTML = `
    <div style="display:flex; gap:18px; flex-wrap:wrap; align-items:flex-start;">
      <video src="${data.video_url}" controls style="width:220px; border-radius:12px; border:1px solid var(--border-color);"></video>
      <div style="flex:1; min-width:260px;">
        <h3 style="margin-bottom:6px;">${data.youtube_title}</h3>
        <p style="font-size:13px; color:var(--text-muted); margin-bottom:10px;">
          QA Score: <strong>${data.qa.score}/100</strong> · Loudness: <strong>${data.qa.lufs} LUFS</strong> · Peak: <strong>${data.qa.true_peak} dBTP</strong> · Black: ${data.qa.black.length} · Frozen: ${data.qa.frozen.length}
        </p>
        <div style="display:flex; gap:10px;">
          <a href="${data.video_url}" download class="btn-outline btn-sm">Download MP4</a>
          <button class="btn-primary btn-sm" onclick="prepareUpload('${data.video_filename}')">Send to YouTube Upload</button>
        </div>
      </div>
    </div>`;
});

window.prepareUpload = async (filename) => {
  state.scope = 'today';
  switchTab('tab-upload');
  await loadVideos();
  const sel = document.getElementById('uploadVideoSelect');
  sel.value = filename;
  sel.dispatchEvent(new Event('change'));
};

async function loadVideos() {
  const [vaultData, todayData] = await Promise.all([
    fetchJson(`/api/videos?scope=${state.scope}`),
    fetchJson('/api/videos?scope=today')
  ]);
  state.videos = vaultData.videos || [];
  state.todayVideos = todayData.videos || [];

  const bToday = document.getElementById('btnScopeToday');
  const bArch = document.getElementById('btnScopeArchive');
  if (bToday && bArch) {
    bToday.className = state.scope === 'today' ? 'btn-primary btn-sm' : 'btn-outline btn-sm';
    bArch.className = state.scope === 'archive' ? 'btn-primary btn-sm' : 'btn-outline btn-sm';
    bToday.textContent = `Today's Batch (${state.todayVideos.length})`;
  }

  const grid = document.getElementById('videoGrid');
  if (grid) {
    if (state.videos.length === 0) {
      grid.innerHTML = `<div class="card" style="padding:20px; color:var(--text-muted);">No videos found in <strong>${state.scope === 'today' ? "Today's Batch" : 'Old Archive'}</strong> yet.</div>`;
    } else {
      grid.innerHTML = state.videos.map(v => `
        <div class="card" style="padding:14px;">
          <video src="${v.url}" style="width:100%; border-radius:8px; margin-bottom:10px;" controls preload="metadata"></video>
          <div style="font-weight:600; font-size:14px; margin-bottom:4px;">${v.index ? `#${v.index} · ` : ''}${v.title}</div>
          <div style="font-size:12px; color:var(--text-muted); margin-bottom:6px;">
            ${v.size_mb} MB ${v.qa_score !== null ? `· QA ${v.qa_score}/100 · ${v.lufs} LUFS` : ''} ${v.uploaded_video_id ? '· ✅ Uploaded' : ''}
          </div>
          <div style="font-size:11px; color:var(--text-muted); margin-bottom:10px; line-height:1.35;">
            <strong>YT Title:</strong> ${v.suggested_title || v.title}
          </div>
          <div style="display:flex; gap:8px;">
            <button class="btn-primary btn-sm" onclick="prepareUpload('${v.filename}')">Upload to YT</button>
            <a href="${v.url}" download class="btn-outline btn-sm">Save</a>
          </div>
        </div>`).join('');
    }
  }
  const sel = document.getElementById('uploadVideoSelect');
  if (sel) {
    if (state.todayVideos.length === 0) {
      sel.innerHTML = `<option value="">-- No videos in Today's Batch yet --</option>`;
    } else {
      sel.innerHTML = state.todayVideos.map(v => `<option value="${v.filename}">${v.index ? `#${v.index} ` : ''}${v.title} (${v.size_mb} MB)${v.uploaded_video_id ? ' ✅' : ''}</option>`).join('');
      syncUploadForm();
    }
  }
}

function syncUploadForm() {
  const fn = document.getElementById('uploadVideoSelect')?.value;
  const v = state.todayVideos.find(x => x.filename === fn) || state.videos.find(x => x.filename === fn);
  if (!v) return;
  document.getElementById('uploadTitle').value = v.suggested_title || v.title;
  document.getElementById('uploadDesc').value = v.suggested_desc || '';
  document.getElementById('uploadTags').value = (v.tags || []).join(', ');
}
document.getElementById('uploadVideoSelect')?.addEventListener('change', syncUploadForm);
document.getElementById('btnRefreshVideos')?.addEventListener('click', loadVideos);
document.getElementById('btnScopeToday')?.addEventListener('click', () => { state.scope = 'today'; loadVideos(); });
document.getElementById('btnScopeArchive')?.addEventListener('click', () => { state.scope = 'archive'; loadVideos(); });

// YouTube OAuth & Upload
async function checkYouTubeStatus() {
  const data = await fetchJson('/api/youtube/status');
  const dot = document.getElementById('ytStatusDot');
  const bdot = document.getElementById('ytBannerDot');
  const label = document.getElementById('ytStatusLabel');
  const bTitle = document.getElementById('ytBannerTitle');
  if (data.authenticated && data.channel) {
    if (dot) dot.className = 'status-dot online';
    if (bdot) bdot.className = 'status-dot online';
    if (label) label.textContent = data.channel.title;
    if (bTitle) bTitle.textContent = `Connected: ${data.channel.title}`;
  } else {
    if (dot) dot.className = 'status-dot offline';
    if (bdot) bdot.className = 'status-dot offline';
    if (label) label.textContent = 'YouTube Disconnected';
    if (bTitle) bTitle.textContent = 'YouTube Channel Not Connected';
  }
}

document.getElementById('btnAuthYtAction')?.addEventListener('click', async () => {
  const data = await fetchJson('/api/youtube/auth', { method: 'POST' });
  if (data.success && data.auth_url) window.open(data.auth_url, '_blank');
  else alert(data.error || 'Could not initiate YouTube auth');
});

document.getElementById('btnUploadSecretFile')?.addEventListener('click', () => {
  document.getElementById('clientSecretFileInput').click();
});
document.getElementById('clientSecretFileInput')?.addEventListener('change', async (e) => {
  const file = e.target.files[0];
  if (!file) return;
  const txt = await file.text();
  await fetchJson('/api/youtube/save-secret', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: txt
  });
  checkYouTubeStatus();
});

document.getElementById('btnPublishOne')?.addEventListener('click', async () => {
  const fb = document.getElementById('publishFeedback');
  fb.textContent = 'Uploading video to YouTube...';
  const tags = document.getElementById('uploadTags').value.split(',').map(s => s.trim()).filter(Boolean);
  const data = await fetchJson('/api/upload/execute', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({
      video_filename: document.getElementById('uploadVideoSelect').value,
      title: document.getElementById('uploadTitle').value,
      description: document.getElementById('uploadDesc').value,
      tags,
      privacy: document.getElementById('uploadPrivacy').value
    })
  });
  if (data.success) {
    fb.innerHTML = `<span style="color:var(--success)">Published! <a href="${data.video_url}" target="_blank">${data.video_url}</a></span>`;
    loadVideos();
  } else {
    fb.innerHTML = `<span style="color:var(--danger)">Error: ${data.error}</span>`;
  }
});

document.getElementById('btnPublishAllToday')?.addEventListener('click', async () => {
  const fb = document.getElementById('publishFeedback');
  const pending = state.todayVideos.filter(v => !v.uploaded_video_id);
  if (pending.length === 0) {
    fb.innerHTML = '<span style="color:var(--success)">All today\'s videos have already been uploaded!</span>';
    return;
  }
  const privacy = document.getElementById('uploadPrivacy').value;
  let results = [];
  for (let i = 0; i < pending.length; i++) {
    const v = pending[i];
    fb.innerHTML = `Uploading today's video ${i + 1}/${pending.length}: <strong>${v.title}</strong>...`;
    const data = await fetchJson('/api/upload/execute', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        video_filename: v.filename,
        title: v.suggested_title || v.title,
        description: v.suggested_desc || '',
        tags: v.tags || [],
        privacy
      })
    });
    if (data.success) {
      results.push(`✅ #${v.index || i + 1} ${v.title}: <a href="${data.video_url}" target="_blank">${data.video_id}</a>`);
    } else {
      results.push(`❌ #${v.index || i + 1} ${v.title}: ${data.error}`);
      break;
    }
  }
  fb.innerHTML = results.join('<br/>');
  loadVideos();
});

checkYouTubeStatus();
loadVideos();
