function setupTabs() {
  const buttons = document.querySelectorAll('.tab');
  for (const btn of buttons) {
    btn.addEventListener('click', () => {
      for (const b of buttons) b.classList.remove('active');
      for (const v of document.querySelectorAll('.view')) v.classList.remove('active');
      btn.classList.add('active');
      document.getElementById('tab-' + btn.dataset.tab).classList.add('active');
    });
  }
}

function makeAssetCard(item) {
  const card = document.createElement('div');
  card.className = 'asset-card';
  const badgeClass = item.installed ? 'ok' : 'warn';
  const badgeText = item.installed ? 'Installed Locally' : `Available (${item.zip_mb} MB)`;
  card.innerHTML = `
    <div style="display:flex;justify-content:space-between;align-items:center;gap:6px;">
      <strong>${item.canonical_id}${item.asset_id !== item.canonical_id ? ' (' + item.asset_id + ')' : ''}</strong>
      <span class="badge ${badgeClass}">${badgeText}</span>
    </div>
    <div class="sub">${item.title}</div>
    <div class="sub">Release: <code>${item.release_tag}</code></div>
    <div><code>${item.fetch_command}</code></div>
  `;
  if (item.preview_urls && item.preview_urls.length) {
    const strip = document.createElement('div');
    strip.className = 'preview-strip';
    for (const url of item.preview_urls.slice(0, 2)) {
      const img = document.createElement('img');
      img.src = url;
      img.alt = `${item.canonical_id} preview`;
      img.loading = 'lazy';
      strip.appendChild(img);
    }
    card.appendChild(strip);
  }
  return card;
}

function fillSelect(sel, items, valFn, textFn) {
  sel.innerHTML = '';
  for (const item of items) {
    const opt = document.createElement('option');
    opt.value = valFn(item);
    opt.textContent = textFn(item);
    sel.appendChild(opt);
  }
}

async function bootStudio() {
  setupTabs();

  const health = await (await fetch('/api/health')).json();
  const hb = document.getElementById('healthBadge');
  hb.textContent = `v${health.version} · Loopback · Local Render OFF`;
  hb.classList.add('ok');

  // 1. Asset status & previews
  const assetStatus = await (await fetch('/api/assets/status')).json();
  document.getElementById('assetSummary').textContent =
    `Assets root: ${assetStatus.assets_root || '(not configured — pass --assets-root <dir>)'} · ` +
    `Environments installed: ${assetStatus.environments_installed}/${assetStatus.environments_total} · ` +
    `Characters installed: ${assetStatus.characters_installed}/${assetStatus.characters_total}`;

  const envGrid = document.getElementById('envAssetGrid');
  for (const e of assetStatus.environments) envGrid.appendChild(makeAssetCard(e));
  const charGrid = document.getElementById('charAssetGrid');
  for (const c of assetStatus.characters) charGrid.appendChild(makeAssetCard(c));

  // 2. Populate condition A/B selectors
  const envData = await (await fetch('/api/environments')).json();
  for (const id of ['envA', 'envB']) {
    fillSelect(
      document.getElementById(id),
      envData.environments,
      e => e.canonical_id,
      e => `${e.canonical_id} (${e.env_id}) — ${e.title} [${e.native_fps} FPS]`
    );
  }
  for (const id of ['propA', 'propB']) {
    fillSelect(
      document.getElementById(id),
      envData.common_props,
      p => p.asset,
      p => `${p.asset} — ${p.title}`
    );
  }
  // Default Condition B prop to second prop so a diff works on first click
  const propB = document.getElementById('propB');
  if (propB.options.length > 1) propB.selectedIndex = 1;

  // 3. Characters catalog
  const charData = await (await fetch('/api/characters')).json();
  document.getElementById('charOut').textContent = JSON.stringify(charData, null, 2);

  function readCond(suffix) {
    return {
      environment: document.getElementById('env' + suffix).value,
      seed: 42,
      fps: Number(document.getElementById('fpsA').value),
      door_position: Number(document.getElementById('door' + suffix).value),
      camera: { preset: document.getElementById('cam' + suffix).value, resolution: [3840, 2160] },
      lighting: { preset: 'standard', temperature_k: Number(document.getElementById('temp' + suffix).value) },
      props: [{ id: 'target_object', asset: document.getElementById('prop' + suffix).value, anchor: 'PROP_ANCHOR_01' }],
    };
  }

  document.getElementById('resolveABtn').addEventListener('click', async () => {
    const res = await fetch('/api/environments/resolve-condition', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(readCond('A')),
    });
    document.getElementById('diffChips').innerHTML = '';
    document.getElementById('diffOut').textContent = JSON.stringify(await res.json(), null, 2);
  });

  document.getElementById('diffBtn').addEventListener('click', async () => {
    const expected = document.getElementById('expChanged').value
      .split(',').map(s => s.trim()).filter(Boolean);
    const res = await fetch('/api/environments/diff-conditions', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        condition_a: readCond('A'),
        condition_b: readCond('B'),
        expected_changed: expected,
      }),
    });
    const data = await res.json();
    const chips = document.getElementById('diffChips');
    chips.innerHTML = '';
    if (data.isolation) {
      const iso = data.isolation;
      const statusChip = document.createElement('span');
      statusChip.className = 'badge ' + (iso.ok ? 'ok' : 'bad');
      statusChip.textContent = iso.ok ? 'Isolation PASS' : 'Unexpected Side-Effect Detected';
      chips.appendChild(statusChip);
      for (const k of (iso.changed_keys || [])) {
        const c = document.createElement('span');
        c.className = 'badge warn';
        c.textContent = 'Changed: ' + k;
        chips.appendChild(c);
      }
      for (const k of (iso.unchanged_keys || [])) {
        const c = document.createElement('span');
        c.className = 'badge ok';
        c.textContent = 'Held Constant: ' + k;
        chips.appendChild(c);
      }
    }
    document.getElementById('diffOut').textContent = JSON.stringify(data, null, 2);
  });

  document.getElementById('planBatchBtn').addEventListener('click', async () => {
    const payload = {
      actors: document.getElementById('batchActors').value.split(',').map(s => s.trim()).filter(Boolean),
      environments: document.getElementById('batchEnvs').value.split(',').map(s => s.trim()).filter(Boolean),
      props: document.getElementById('batchProps').value.split(',').map(s => s.trim()).filter(Boolean),
      profile: document.getElementById('batchProfile').value,
      engine: document.getElementById('batchEngine').value,
      fps: Number(document.getElementById('batchFps').value),
      seed: Number(document.getElementById('batchSeed').value),
    };
    const res = await fetch('/api/batch/plan', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(payload),
    });
    const data = await res.json();
    document.getElementById('batchScriptOut').textContent = data.render_batch_sh || data.error || '';
    document.getElementById('batchManifestOut').textContent = JSON.stringify(data.manifest || data, null, 2);
  });
}

bootStudio().catch(err => {
  const hb = document.getElementById('healthBadge');
  hb.textContent = 'Error: ' + err;
  hb.classList.add('bad');
});
