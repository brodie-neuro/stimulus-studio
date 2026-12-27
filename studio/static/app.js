async function bootStudio() {
  const health = await (await fetch('/api/health')).json();
  document.getElementById('healthBadge').textContent = `v${health.version} · Localhost`;

  const envData = await (await fetch('/api/environments')).json();
  const envSel = document.getElementById('envSelect');
  for (const e of envData.environments) {
    const opt = document.createElement('option');
    opt.value = e.canonical_id;
    opt.textContent = `${e.canonical_id} (${e.env_id}) — ${e.title} [${e.native_fps} FPS]`;
    envSel.appendChild(opt);
  }
  const propSel = document.getElementById('propSelect');
  for (const p of envData.common_props) {
    const opt = document.createElement('option');
    opt.value = p.asset;
    opt.textContent = `${p.asset} — ${p.title} (${p.license})`;
    propSel.appendChild(opt);
  }

  const charData = await (await fetch('/api/characters')).json();
  document.getElementById('charOut').textContent = JSON.stringify(charData, null, 2);

  document.getElementById('resolveBtn').addEventListener('click', async () => {
    const payload = {
      environment: envSel.value,
      seed: 42,
      fps: Number(document.getElementById('condFps').value),
      door_position: Number(document.getElementById('doorPos').value),
      camera: { preset: document.getElementById('camPreset').value, resolution: [3840, 2160] },
      lighting: { preset: 'standard', temperature_k: Number(document.getElementById('tempK').value) },
      props: [{ id: 'target_object', asset: propSel.value, anchor: 'PROP_ANCHOR_01' }],
    };
    const res = await fetch('/api/environments/resolve-condition', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(payload),
    });
    document.getElementById('condOut').textContent = JSON.stringify(await res.json(), null, 2);
  });

  document.getElementById('dryRunBtn').addEventListener('click', async () => {
    const payload = {
      actors: document.getElementById('dryActors').value.split(',').map(s => s.trim()).filter(Boolean),
      environments: document.getElementById('dryEnvs').value.split(',').map(s => s.trim()).filter(Boolean),
      props: document.getElementById('dryProps').value.split(',').map(s => s.trim()).filter(Boolean),
      fps: Number(document.getElementById('dryFps').value),
      seed: Number(document.getElementById('drySeed').value),
    };
    const res = await fetch('/api/experiment/dry-run', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(payload),
    });
    const data = await res.json();
    document.getElementById('dryOut').textContent = JSON.stringify({
      ok: data.ok,
      error: data.error,
      conditions: data.recipe?.condition_count,
      matched_pairs: data.recipe?.matched_pair_count,
      timing_basis: data.recipe?.timing_basis,
      fps_validation: data.recipe?.fps_validation,
      recipe_sha256: data.recipe?.recipe_sha256,
    }, null, 2);
  });
}
bootStudio().catch(err => {
  document.getElementById('healthBadge').textContent = 'Error: ' + err;
});
