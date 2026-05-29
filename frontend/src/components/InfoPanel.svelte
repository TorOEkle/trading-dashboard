<script>
  import { onMount } from 'svelte';

  let { entity, onClose } = $props();
  
  let detailData = $state(null);
  let flowHistory = $state([]);
  let productionData = $state(null);
  let loading = $state(true);

  onMount(async () => {
    await loadDetails();
  });

  async function loadDetails() {
    loading = true;
    try {
      if (entity.type === 'pipeline') {
        const res = await fetch(`/api/pipelines/${entity.id}/flow?hours=48`);
        const data = await res.json();
        detailData = data;
        flowHistory = data.history || [];
      } else if (entity.type === 'vessel') {
        const res = await fetch(`/api/vessels/${entity.id}/trail?hours=72`);
        detailData = await res.json();
      } else if (entity.type === 'platform') {
        const res = await fetch(`/api/production?days=7`);
        const data = await res.json();
        productionData = data.production?.find(p => p.platform_id === entity.id);
      }
    } catch (e) {
      console.error('Failed to load details:', e);
    }
    loading = false;
  }

  function getTypeLabel(type) {
    const labels = {
      pipeline: 'SUBSEA PIPELINE',
      terminal: 'PROCESSING TERMINAL',
      platform: 'OFFSHORE PLATFORM',
      vessel: 'LNG CARRIER'
    };
    return labels[type] || type.toUpperCase();
  }

  function getTypeColor(type) {
    const colors = {
      pipeline: '#00d4aa',
      terminal: '#0099ff',
      platform: '#ff6b35',
      vessel: '#4ecdc4'
    };
    return colors[type] || '#888';
  }

  function formatNumber(num) {
    if (num >= 1000) return (num / 1000).toFixed(1) + 'k';
    return num.toFixed(1);
  }

  function getFlowTrend(history) {
    if (!history || history.length < 2) return { direction: 'stable', percent: 0 };
    const recent = history.slice(-6);
    const older = history.slice(-12, -6);
    if (recent.length === 0 || older.length === 0) return { direction: 'stable', percent: 0 };
    
    const recentAvg = recent.reduce((a, b) => a + b.flow_mscm_hour, 0) / recent.length;
    const olderAvg = older.reduce((a, b) => a + b.flow_mscm_hour, 0) / older.length;
    const change = ((recentAvg - olderAvg) / olderAvg) * 100;
    
    return {
      direction: change > 2 ? 'up' : change < -2 ? 'down' : 'stable',
      percent: Math.abs(change).toFixed(1)
    };
  }

  function getPlatformTypeDetails(type) {
    const details = {
      'gas': { label: 'Natural Gas', icon: '🔵', description: 'Gas production facility' },
      'oil': { label: 'Crude Oil', icon: '🟤', description: 'Oil production facility' },
      'oil_gas': { label: 'Oil & Gas', icon: '🟡', description: 'Combined production' },
      'hub': { label: 'Pipeline Hub', icon: '🔗', description: 'Transport junction' }
    };
    return details[type] || { label: type, icon: '⚪', description: '' };
  }

  function getTerminalTypeDetails(type) {
    const details = {
      'lng_export': { label: 'LNG Export', description: 'Liquefaction and export terminal' },
      'lng_import': { label: 'LNG Import', description: 'Regasification terminal' },
      'processing': { label: 'Gas Processing', description: 'NGL extraction and treatment' },
      'receiving': { label: 'Receiving Terminal', description: 'Pipeline gas reception' }
    };
    return details[type] || { label: type, description: '' };
  }

  // Calculate mini sparkline points
  function getSparklinePoints(history, width = 100, height = 30) {
    if (!history || history.length < 2) return '';
    const values = history.slice(-24).map(h => h.flow_mscm_hour);
    const min = Math.min(...values);
    const max = Math.max(...values);
    const range = max - min || 1;
    
    return values.map((v, i) => {
      const x = (i / (values.length - 1)) * width;
      const y = height - ((v - min) / range) * height;
      return `${x},${y}`;
    }).join(' ');
  }
</script>

<aside class="info-panel" style="--accent-color: {getTypeColor(entity.type)}">
  <header>
    <div class="panel-type">{getTypeLabel(entity.type)}</div>
    <button class="close-btn" onclick={onClose}>
      <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
        <path d="M18 6L6 18M6 6l12 12"/>
      </svg>
    </button>
  </header>

  <div class="panel-content">
    <h2 class="entity-name">{entity.name}</h2>

    <!-- ==================== PIPELINE ==================== -->
    {#if entity.type === 'pipeline'}
      <div class="stat-grid">
        <div class="stat">
          <span class="stat-label">Length</span>
          <span class="stat-value highlight">{entity.length_km} <span class="unit">km</span></span>
        </div>
        <div class="stat">
          <span class="stat-label">Diameter</span>
          <span class="stat-value">{entity.diameter_inch}" <span class="unit">({(entity.diameter_inch * 25.4).toFixed(0)} mm)</span></span>
        </div>
        <div class="stat">
          <span class="stat-label">Annual Capacity</span>
          <span class="stat-value">{entity.capacity_bcm_year} <span class="unit">BCM/yr</span></span>
        </div>
        <div class="stat">
          <span class="stat-label">Daily Capacity</span>
          <span class="stat-value">{(entity.capacity_bcm_year / 365 * 1000).toFixed(1)} <span class="unit">MSm³/d</span></span>
        </div>
      </div>

      <div class="route-section">
        <div class="section-title">ROUTE</div>
        <div class="route-display">
          <div class="route-point">
            <span class="route-dot from"></span>
            <span class="route-name">{entity.from_terminal}</span>
            <span class="route-country">Norway</span>
          </div>
          <div class="route-line">
            <svg viewBox="0 0 100 20" preserveAspectRatio="none">
              <path d="M0 10 L100 10" stroke="var(--accent-color)" stroke-width="2" stroke-dasharray="5 3"/>
              <polygon points="95,5 100,10 95,15" fill="var(--accent-color)"/>
            </svg>
          </div>
          <div class="route-point">
            <span class="route-dot to"></span>
            <span class="route-name">{entity.to_terminal}</span>
            <span class="route-country">Europe</span>
          </div>
        </div>
      </div>

      {#if flowHistory.length > 0}
        {@const latest = flowHistory[flowHistory.length - 1]}
        {@const trend = getFlowTrend(flowHistory)}
        <div class="flow-section">
          <div class="section-title">REAL-TIME FLOW</div>
          <div class="flow-display">
            <div class="flow-main">
              <span class="big-number">{latest.flow_mscm_hour.toFixed(1)}</span>
              <span class="unit">MSm³/h</span>
              <span class="trend" class:up={trend.direction === 'up'} class:down={trend.direction === 'down'}>
                {#if trend.direction === 'up'}↑{:else if trend.direction === 'down'}↓{:else}→{/if}
                {trend.percent}%
              </span>
            </div>
            
            <!-- Sparkline -->
            <div class="sparkline">
              <svg viewBox="0 0 100 30" preserveAspectRatio="none">
                <polyline 
                  points={getSparklinePoints(flowHistory)}
                  fill="none" 
                  stroke="var(--accent-color)" 
                  stroke-width="1.5"
                />
              </svg>
              <span class="sparkline-label">24h</span>
            </div>
          </div>
          
          <div class="flow-bar">
            <div class="flow-fill" style="width: {latest.utilization_pct}%"></div>
          </div>
          <div class="flow-stats">
            <span>{latest.utilization_pct.toFixed(0)}% utilization</span>
            <span>{latest.pressure_bar?.toFixed(0) || '—'} bar</span>
            <span>{latest.temperature_c?.toFixed(1) || '—'}°C</span>
          </div>
        </div>

        <div class="metrics-grid">
          <div class="metric">
            <span class="metric-label">Avg Flow (24h)</span>
            <span class="metric-value">{(flowHistory.reduce((a,b) => a + b.flow_mscm_hour, 0) / flowHistory.length).toFixed(1)} MSm³/h</span>
          </div>
          <div class="metric">
            <span class="metric-label">Peak Flow</span>
            <span class="metric-value">{Math.max(...flowHistory.map(h => h.flow_mscm_hour)).toFixed(1)} MSm³/h</span>
          </div>
          <div class="metric">
            <span class="metric-label">Min Flow</span>
            <span class="metric-value">{Math.min(...flowHistory.map(h => h.flow_mscm_hour)).toFixed(1)} MSm³/h</span>
          </div>
          <div class="metric">
            <span class="metric-label">Avg Pressure</span>
            <span class="metric-value">{(flowHistory.reduce((a,b) => a + (b.pressure_bar || 0), 0) / flowHistory.length).toFixed(0)} bar</span>
          </div>
        </div>
      {/if}

    <!-- ==================== TERMINAL ==================== -->
    {:else if entity.type === 'terminal'}
      {@const terminalType = getTerminalTypeDetails(entity.type)}
      
      <div class="terminal-type-badge" class:export={entity.type === 'lng_export'} class:import={entity.type === 'lng_import'}>
        {terminalType.label}
      </div>
      <p class="terminal-description">{terminalType.description}</p>

      <div class="stat-grid">
        <div class="stat">
          <span class="stat-label">Country</span>
          <span class="stat-value">{entity.country}</span>
        </div>
        <div class="stat">
          <span class="stat-label">Operator</span>
          <span class="stat-value">{entity.operator || 'N/A'}</span>
        </div>
        <div class="stat">
          <span class="stat-label">Annual Capacity</span>
          <span class="stat-value highlight">{entity.capacity_bcm_year} <span class="unit">BCM/yr</span></span>
        </div>
        <div class="stat">
          <span class="stat-label">Daily Throughput</span>
          <span class="stat-value">{(entity.capacity_bcm_year / 365 * 1000).toFixed(1)} <span class="unit">MSm³/d</span></span>
        </div>
      </div>

      <div class="location-section">
        <div class="section-title">LOCATION</div>
        <div class="coordinates-display">
          <div class="coord">
            <span class="coord-label">Latitude</span>
            <span class="coord-value">{entity.lat.toFixed(4)}°N</span>
          </div>
          <div class="coord">
            <span class="coord-label">Longitude</span>
            <span class="coord-value">{entity.lon.toFixed(4)}°E</span>
          </div>
        </div>
        <div class="coord-decimal">
          <span class="coord-label">Decimal</span>
          <span class="coord-value mono">{entity.lat.toFixed(6)}, {entity.lon.toFixed(6)}</span>
        </div>
      </div>

      {#if entity.type === 'processing' || entity.type === 'lng_export'}
        <div class="connected-section">
          <div class="section-title">CONNECTED INFRASTRUCTURE</div>
          <div class="connected-hint">Connected to multiple offshore fields and export pipelines</div>
        </div>
      {/if}

    <!-- ==================== PLATFORM ==================== -->
    {:else if entity.type === 'platform'}
      {@const platformType = getPlatformTypeDetails(entity.type)}
      
      <div class="platform-type-display">
        <span class="platform-icon">{platformType.icon}</span>
        <div class="platform-type-info">
          <span class="platform-type-label">{platformType.label}</span>
          <span class="platform-type-desc">{platformType.description}</span>
        </div>
      </div>

      <div class="stat-grid">
        <div class="stat">
          <span class="stat-label">Operator</span>
          <span class="stat-value">{entity.operator}</span>
        </div>
        <div class="stat">
          <span class="stat-label">Field Type</span>
          <span class="stat-value">{entity.type.replace('_', ' & ').toUpperCase()}</span>
        </div>
        <div class="stat full">
          <span class="stat-label">Design Production</span>
          <span class="stat-value highlight">{entity.production_mscm_day} <span class="unit">MSm³/day</span></span>
        </div>
      </div>

      {#if productionData}
        <div class="production-section">
          <div class="section-title">7-DAY PRODUCTION SUMMARY</div>
          
          <div class="production-cards">
            <div class="production-card gas">
              <span class="prod-label">Gas Production</span>
              <span class="prod-value">{productionData.avg_gas_mscm_day?.toFixed(1) || '—'}</span>
              <span class="prod-unit">MSm³/day avg</span>
              <span class="prod-total">Total: {productionData.total_gas_mscm?.toFixed(0) || '—'} MSm³</span>
            </div>
            
            {#if productionData.avg_oil_kbbl_day > 0}
              <div class="production-card oil">
                <span class="prod-label">Oil Production</span>
                <span class="prod-value">{productionData.avg_oil_kbbl_day?.toFixed(1) || '—'}</span>
                <span class="prod-unit">kbbl/day avg</span>
                <span class="prod-total">Total: {productionData.total_oil_kbbl?.toFixed(0) || '—'} kbbl</span>
              </div>
            {/if}
          </div>

          <div class="efficiency-bar">
            <span class="efficiency-label">Production Efficiency</span>
            <div class="efficiency-track">
              <div class="efficiency-fill" style="width: {Math.min(100, (productionData.avg_gas_mscm_day / entity.production_mscm_day) * 100)}%"></div>
            </div>
            <span class="efficiency-value">{((productionData.avg_gas_mscm_day / entity.production_mscm_day) * 100).toFixed(0)}%</span>
          </div>
        </div>
      {/if}

      <div class="location-section">
        <div class="section-title">LOCATION</div>
        <div class="coordinates-display">
          <div class="coord">
            <span class="coord-label">Latitude</span>
            <span class="coord-value">{entity.lat.toFixed(4)}°N</span>
          </div>
          <div class="coord">
            <span class="coord-label">Longitude</span>
            <span class="coord-value">{entity.lon.toFixed(4)}°E</span>
          </div>
        </div>
      </div>

    <!-- ==================== VESSEL ==================== -->
    {:else if entity.type === 'vessel'}
      <div class="vessel-status-bar" class:laden={entity.position?.status === 'laden'}>
        <span class="status-indicator"></span>
        <span class="status-text">{entity.position?.status === 'laden' ? 'LADEN VOYAGE' : 'BALLAST VOYAGE'}</span>
      </div>

      <div class="stat-grid">
        <div class="stat">
          <span class="stat-label">IMO Number</span>
          <span class="stat-value mono">{entity.imo}</span>
        </div>
        <div class="stat">
          <span class="stat-label">Capacity</span>
          <span class="stat-value highlight">{(entity.capacity_m3 / 1000).toFixed(0)}k <span class="unit">m³ LNG</span></span>
        </div>
        {#if entity.position}
          <div class="stat">
            <span class="stat-label">Speed</span>
            <span class="stat-value">{entity.position.speed_knots?.toFixed(1)} <span class="unit">knots</span></span>
          </div>
          <div class="stat">
            <span class="stat-label">Heading</span>
            <span class="stat-value">{entity.position.heading?.toFixed(0)}° <span class="unit">{getCompassDirection(entity.position.heading)}</span></span>
          </div>
        {/if}
      </div>

      {#if entity.position}
        <div class="voyage-section">
          <div class="section-title">CURRENT VOYAGE</div>
          <div class="voyage-route">
            <div class="voyage-point origin">
              <span class="voyage-dot"></span>
              <span class="voyage-name">Hammerfest LNG</span>
              <span class="voyage-country">Norway</span>
            </div>
            <div class="voyage-progress">
              <div class="voyage-line">
                <div class="voyage-ship" style="left: {entity.position.status === 'laden' ? '30%' : '70%'}">
                  <svg viewBox="0 0 20 20" width="16" height="16">
                    <path d="M10 2 L14 8 L14 16 L6 16 L6 8 Z" fill="var(--accent-color)"/>
                  </svg>
                </div>
              </div>
            </div>
            <div class="voyage-point destination">
              <span class="voyage-dot"></span>
              <span class="voyage-name">{entity.position.destination_name}</span>
              <span class="voyage-country">Europe</span>
            </div>
          </div>
        </div>

        <div class="cargo-section">
          <div class="section-title">CARGO STATUS</div>
          <div class="cargo-display">
            <div class="cargo-visual">
              <div class="cargo-tank">
                <div class="cargo-level" style="height: {(entity.position.cargo_volume_m3 / entity.capacity_m3) * 100}%"></div>
              </div>
              <div class="cargo-info">
                <span class="cargo-current">{(entity.position.cargo_volume_m3 / 1000).toFixed(0)}k m³</span>
                <span class="cargo-max">of {(entity.capacity_m3 / 1000).toFixed(0)}k m³</span>
                <span class="cargo-percent">{((entity.position.cargo_volume_m3 / entity.capacity_m3) * 100).toFixed(0)}% full</span>
              </div>
            </div>
          </div>
        </div>

        <div class="position-section">
          <div class="section-title">CURRENT POSITION</div>
          <div class="coordinates-display">
            <div class="coord">
              <span class="coord-label">Latitude</span>
              <span class="coord-value">{entity.position.lat?.toFixed(4)}°N</span>
            </div>
            <div class="coord">
              <span class="coord-label">Longitude</span>
              <span class="coord-value">{entity.position.lon?.toFixed(4)}°E</span>
            </div>
          </div>
        </div>
      {/if}

      {#if detailData?.trail?.length > 0}
        <div class="trail-section">
          <div class="section-title">POSITION HISTORY</div>
          <div class="trail-stats">
            <span class="trail-count">{detailData.trail.length} positions tracked</span>
            <span class="trail-period">Last 72 hours</span>
          </div>
        </div>
      {/if}
    {/if}
  </div>
</aside>

<script context="module">
  function getCompassDirection(heading) {
    const directions = ['N', 'NE', 'E', 'SE', 'S', 'SW', 'W', 'NW'];
    const index = Math.round(heading / 45) % 8;
    return directions[index];
  }
</script>

<style>
  .info-panel {
    position: absolute;
    top: 1rem;
    right: 1rem;
    width: 340px;
    max-height: calc(100vh - 180px);
    overflow-y: auto;
    background: rgba(10, 14, 20, 0.98);
    border: 1px solid rgba(197, 205, 216, 0.1);
    border-left: 3px solid var(--accent-color);
    backdrop-filter: blur(20px);
    z-index: 200;
    animation: slideIn 0.3s ease;
  }

  .info-panel::-webkit-scrollbar {
    width: 4px;
  }

  .info-panel::-webkit-scrollbar-track {
    background: rgba(197, 205, 216, 0.05);
  }

  .info-panel::-webkit-scrollbar-thumb {
    background: rgba(197, 205, 216, 0.2);
    border-radius: 2px;
  }

  @keyframes slideIn {
    from { opacity: 0; transform: translateX(20px); }
    to { opacity: 1; transform: translateX(0); }
  }

  header {
    display: flex;
    justify-content: space-between;
    align-items: center;
    padding: 0.75rem 1rem;
    border-bottom: 1px solid rgba(197, 205, 216, 0.1);
    position: sticky;
    top: 0;
    background: rgba(10, 14, 20, 0.98);
    z-index: 10;
  }

  .panel-type {
    font-family: 'JetBrains Mono', monospace;
    font-size: 0.6rem;
    letter-spacing: 0.2em;
    color: var(--accent-color);
  }

  .close-btn {
    width: 24px;
    height: 24px;
    background: none;
    border: none;
    color: rgba(197, 205, 216, 0.5);
    cursor: pointer;
    padding: 0;
    transition: color 0.2s;
  }

  .close-btn:hover { color: #fff; }
  .close-btn svg { width: 100%; height: 100%; }

  .panel-content { padding: 1rem; }

  .entity-name {
    font-size: 1.15rem;
    font-weight: 600;
    color: #fff;
    margin-bottom: 1rem;
    line-height: 1.3;
  }

  /* Stat Grid */
  .stat-grid {
    display: grid;
    grid-template-columns: 1fr 1fr;
    gap: 0.75rem;
    margin-bottom: 1rem;
  }

  .stat { display: flex; flex-direction: column; gap: 0.2rem; }
  .stat.full { grid-column: 1 / -1; }

  .stat-label {
    font-family: 'JetBrains Mono', monospace;
    font-size: 0.55rem;
    letter-spacing: 0.1em;
    color: rgba(197, 205, 216, 0.4);
    text-transform: uppercase;
  }

  .stat-value {
    font-size: 0.9rem;
    color: rgba(197, 205, 216, 0.9);
  }

  .stat-value.highlight {
    color: var(--accent-color);
    font-weight: 500;
  }

  .stat-value .unit {
    font-size: 0.7rem;
    color: rgba(197, 205, 216, 0.5);
  }

  .stat-value.mono {
    font-family: 'JetBrains Mono', monospace;
  }

  /* Section styling */
  .section-title {
    font-family: 'JetBrains Mono', monospace;
    font-size: 0.55rem;
    letter-spacing: 0.15em;
    color: rgba(197, 205, 216, 0.4);
    margin-bottom: 0.6rem;
    padding-top: 1rem;
    border-top: 1px solid rgba(197, 205, 216, 0.08);
  }

  /* Route Section */
  .route-section { margin-top: 0.5rem; }
  
  .route-display {
    display: flex;
    align-items: center;
    gap: 0.5rem;
    padding: 0.75rem;
    background: rgba(197, 205, 216, 0.03);
    border-radius: 4px;
  }

  .route-point {
    display: flex;
    flex-direction: column;
    align-items: center;
    gap: 0.2rem;
    flex: 1;
  }

  .route-dot {
    width: 10px;
    height: 10px;
    border-radius: 50%;
  }

  .route-dot.from { background: var(--accent-color); }
  .route-dot.to { background: #0099ff; }

  .route-name {
    font-size: 0.75rem;
    font-weight: 500;
    color: rgba(197, 205, 216, 0.9);
    text-align: center;
  }

  .route-country {
    font-size: 0.6rem;
    color: rgba(197, 205, 216, 0.4);
  }

  .route-line {
    flex: 1;
    height: 20px;
  }

  .route-line svg {
    width: 100%;
    height: 100%;
  }

  /* Flow Section */
  .flow-section { margin-top: 0.5rem; }

  .flow-display {
    display: flex;
    justify-content: space-between;
    align-items: flex-end;
    margin-bottom: 0.75rem;
  }

  .flow-main {
    display: flex;
    align-items: baseline;
    gap: 0.4rem;
  }

  .big-number {
    font-family: 'JetBrains Mono', monospace;
    font-size: 2rem;
    font-weight: 300;
    color: var(--accent-color);
    line-height: 1;
  }

  .trend {
    font-family: 'JetBrains Mono', monospace;
    font-size: 0.7rem;
    padding: 0.15rem 0.4rem;
    border-radius: 2px;
    background: rgba(197, 205, 216, 0.1);
    color: rgba(197, 205, 216, 0.6);
  }

  .trend.up { color: #00d4aa; background: rgba(0, 212, 170, 0.15); }
  .trend.down { color: #ff4976; background: rgba(255, 73, 118, 0.15); }

  .sparkline {
    width: 80px;
    height: 30px;
    position: relative;
  }

  .sparkline svg {
    width: 100%;
    height: 100%;
  }

  .sparkline-label {
    position: absolute;
    bottom: -12px;
    right: 0;
    font-size: 0.5rem;
    color: rgba(197, 205, 216, 0.3);
  }

  .flow-bar {
    height: 6px;
    background: rgba(197, 205, 216, 0.1);
    border-radius: 3px;
    overflow: hidden;
    margin-bottom: 0.5rem;
  }

  .flow-fill {
    height: 100%;
    background: linear-gradient(90deg, var(--accent-color), rgba(0, 212, 170, 0.5));
    border-radius: 3px;
    transition: width 0.5s ease;
  }

  .flow-stats {
    display: flex;
    justify-content: space-between;
    font-family: 'JetBrains Mono', monospace;
    font-size: 0.65rem;
    color: rgba(197, 205, 216, 0.5);
  }

  /* Metrics Grid */
  .metrics-grid {
    display: grid;
    grid-template-columns: 1fr 1fr;
    gap: 0.5rem;
    margin-top: 1rem;
  }

  .metric {
    padding: 0.5rem;
    background: rgba(197, 205, 216, 0.03);
    border-radius: 3px;
  }

  .metric-label {
    display: block;
    font-size: 0.55rem;
    color: rgba(197, 205, 216, 0.4);
    margin-bottom: 0.2rem;
  }

  .metric-value {
    font-family: 'JetBrains Mono', monospace;
    font-size: 0.75rem;
    color: rgba(197, 205, 216, 0.8);
  }

  /* Terminal specific */
  .terminal-type-badge {
    display: inline-block;
    padding: 0.3rem 0.6rem;
    background: rgba(0, 153, 255, 0.15);
    color: #0099ff;
    font-family: 'JetBrains Mono', monospace;
    font-size: 0.65rem;
    letter-spacing: 0.1em;
    border-radius: 2px;
    margin-bottom: 0.5rem;
  }

  .terminal-type-badge.export { background: rgba(0, 212, 170, 0.15); color: #00d4aa; }
  .terminal-type-badge.import { background: rgba(255, 107, 53, 0.15); color: #ff6b35; }

  .terminal-description {
    font-size: 0.75rem;
    color: rgba(197, 205, 216, 0.5);
    margin-bottom: 1rem;
  }

  /* Location Section */
  .location-section { margin-top: 0.5rem; }

  .coordinates-display {
    display: grid;
    grid-template-columns: 1fr 1fr;
    gap: 0.5rem;
    margin-bottom: 0.5rem;
  }

  .coord {
    padding: 0.5rem;
    background: rgba(197, 205, 216, 0.03);
    border-radius: 3px;
  }

  .coord-label {
    display: block;
    font-size: 0.5rem;
    color: rgba(197, 205, 216, 0.4);
    text-transform: uppercase;
    letter-spacing: 0.1em;
    margin-bottom: 0.2rem;
  }

  .coord-value {
    font-family: 'JetBrains Mono', monospace;
    font-size: 0.8rem;
    color: rgba(197, 205, 216, 0.8);
  }

  .coord-value.mono {
    font-size: 0.7rem;
  }

  .coord-decimal {
    padding: 0.5rem;
    background: rgba(197, 205, 216, 0.03);
    border-radius: 3px;
  }

  .connected-section { margin-top: 0.5rem; }

  .connected-hint {
    font-size: 0.7rem;
    color: rgba(197, 205, 216, 0.5);
    font-style: italic;
  }

  /* Platform specific */
  .platform-type-display {
    display: flex;
    align-items: center;
    gap: 0.75rem;
    padding: 0.75rem;
    background: rgba(255, 107, 53, 0.08);
    border-radius: 4px;
    margin-bottom: 1rem;
  }

  .platform-icon {
    font-size: 1.5rem;
  }

  .platform-type-info {
    display: flex;
    flex-direction: column;
  }

  .platform-type-label {
    font-weight: 600;
    color: #ff6b35;
    font-size: 0.85rem;
  }

  .platform-type-desc {
    font-size: 0.7rem;
    color: rgba(197, 205, 216, 0.5);
  }

  /* Production Section */
  .production-section { margin-top: 0.5rem; }

  .production-cards {
    display: grid;
    grid-template-columns: 1fr 1fr;
    gap: 0.5rem;
    margin-bottom: 1rem;
  }

  .production-card {
    padding: 0.75rem;
    border-radius: 4px;
    display: flex;
    flex-direction: column;
  }

  .production-card.gas {
    background: rgba(0, 212, 170, 0.1);
    border-left: 3px solid #00d4aa;
  }

  .production-card.oil {
    background: rgba(255, 107, 53, 0.1);
    border-left: 3px solid #ff6b35;
  }

  .prod-label {
    font-size: 0.55rem;
    color: rgba(197, 205, 216, 0.5);
    text-transform: uppercase;
    letter-spacing: 0.05em;
  }

  .prod-value {
    font-family: 'JetBrains Mono', monospace;
    font-size: 1.25rem;
    font-weight: 500;
    color: #fff;
    line-height: 1.2;
  }

  .prod-unit {
    font-size: 0.6rem;
    color: rgba(197, 205, 216, 0.5);
  }

  .prod-total {
    font-size: 0.6rem;
    color: rgba(197, 205, 216, 0.4);
    margin-top: 0.25rem;
  }

  .efficiency-bar {
    display: flex;
    align-items: center;
    gap: 0.5rem;
  }

  .efficiency-label {
    font-size: 0.6rem;
    color: rgba(197, 205, 216, 0.5);
    white-space: nowrap;
  }

  .efficiency-track {
    flex: 1;
    height: 4px;
    background: rgba(197, 205, 216, 0.1);
    border-radius: 2px;
    overflow: hidden;
  }

  .efficiency-fill {
    height: 100%;
    background: linear-gradient(90deg, #00d4aa, #4ecdc4);
    border-radius: 2px;
  }

  .efficiency-value {
    font-family: 'JetBrains Mono', monospace;
    font-size: 0.7rem;
    color: #00d4aa;
    min-width: 35px;
    text-align: right;
  }

  /* Vessel specific */
  .vessel-status-bar {
    display: flex;
    align-items: center;
    gap: 0.5rem;
    padding: 0.5rem 0.75rem;
    background: rgba(102, 102, 102, 0.2);
    border-radius: 4px;
    margin-bottom: 1rem;
  }

  .vessel-status-bar.laden {
    background: rgba(0, 212, 170, 0.15);
  }

  .status-indicator {
    width: 8px;
    height: 8px;
    border-radius: 50%;
    background: #666;
  }

  .vessel-status-bar.laden .status-indicator {
    background: #00d4aa;
    box-shadow: 0 0 8px rgba(0, 212, 170, 0.5);
  }

  .status-text {
    font-family: 'JetBrains Mono', monospace;
    font-size: 0.65rem;
    letter-spacing: 0.1em;
    color: rgba(197, 205, 216, 0.7);
  }

  .vessel-status-bar.laden .status-text {
    color: #00d4aa;
  }

  /* Voyage Section */
  .voyage-section { margin-top: 0.5rem; }

  .voyage-route {
    display: flex;
    flex-direction: column;
    gap: 0.5rem;
  }

  .voyage-point {
    display: flex;
    align-items: center;
    gap: 0.5rem;
  }

  .voyage-dot {
    width: 8px;
    height: 8px;
    border-radius: 50%;
    background: var(--accent-color);
  }

  .voyage-point.destination .voyage-dot {
    background: #0099ff;
  }

  .voyage-name {
    font-size: 0.8rem;
    color: rgba(197, 205, 216, 0.9);
  }

  .voyage-country {
    font-size: 0.65rem;
    color: rgba(197, 205, 216, 0.4);
    margin-left: auto;
  }

  .voyage-progress {
    padding: 0.5rem 0 0.5rem 3px;
  }

  .voyage-line {
    position: relative;
    height: 4px;
    background: rgba(197, 205, 216, 0.1);
    border-radius: 2px;
    margin-left: 1rem;
  }

  .voyage-line::before {
    content: '';
    position: absolute;
    left: 0;
    top: 0;
    height: 100%;
    width: 100%;
    background: linear-gradient(90deg, var(--accent-color), #0099ff);
    opacity: 0.3;
    border-radius: 2px;
  }

  .voyage-ship {
    position: absolute;
    top: 50%;
    transform: translate(-50%, -50%);
    transition: left 0.5s ease;
  }

  /* Cargo Section */
  .cargo-section { margin-top: 0.5rem; }

  .cargo-display {
    padding: 0.75rem;
    background: rgba(197, 205, 216, 0.03);
    border-radius: 4px;
  }

  .cargo-visual {
    display: flex;
    align-items: center;
    gap: 1rem;
  }

  .cargo-tank {
    width: 40px;
    height: 60px;
    background: rgba(197, 205, 216, 0.1);
    border-radius: 4px 4px 8px 8px;
    position: relative;
    overflow: hidden;
  }

  .cargo-level {
    position: absolute;
    bottom: 0;
    left: 0;
    right: 0;
    background: linear-gradient(180deg, #00d4aa, #008866);
    transition: height 0.5s ease;
  }

  .cargo-info {
    display: flex;
    flex-direction: column;
  }

  .cargo-current {
    font-family: 'JetBrains Mono', monospace;
    font-size: 1.25rem;
    font-weight: 500;
    color: #00d4aa;
    line-height: 1;
  }

  .cargo-max {
    font-size: 0.7rem;
    color: rgba(197, 205, 216, 0.5);
  }

  .cargo-percent {
    font-family: 'JetBrains Mono', monospace;
    font-size: 0.7rem;
    color: rgba(197, 205, 216, 0.6);
    margin-top: 0.25rem;
  }

  /* Trail Section */
  .trail-section { margin-top: 0.5rem; }

  .trail-stats {
    display: flex;
    justify-content: space-between;
    font-size: 0.7rem;
    color: rgba(197, 205, 216, 0.5);
  }

  /* Position Section */
  .position-section { margin-top: 0.5rem; }
</style>