<script>
  import { onMount, createEventDispatcher } from 'svelte';
  import * as d3 from 'd3';

  const dispatch = createEventDispatcher();

  let mapContainer;
  let terminals = $state([]);
  let pipelines = $state([]);
  let platforms = $state([]);
  let vessels = $state([]);
  let pipelineFlows = $state([]);
  let countries = $state(null);
  let width = $state(1200);
  let height = $state(800);

  // Country name mapping (Natural Earth uses numeric IDs)
  const COUNTRY_NAMES = {
    '578': 'Norway',
    '826': 'United Kingdom', 
    '276': 'Germany',
    '250': 'France',
    '56': 'Belgium',
    '528': 'Netherlands',
    '208': 'Denmark',
    '752': 'Sweden',
    '246': 'Finland',
    '616': 'Poland',
    '203': 'Czechia',
    '40': 'Austria',
    '756': 'Switzerland',
    '380': 'Italy',
    '724': 'Spain',
    '620': 'Portugal',
    '372': 'Ireland'
  };

  // Projection centered on Norway/North Sea
  let projection = $derived(
    d3.geoMercator()
      .center([8, 58])
      .scale(width * 1.8)
      .translate([width / 2, height / 2])
  );

  let geoPath = $derived(d3.geoPath().projection(projection));

  onMount(async () => {
    await Promise.all([
      loadCountries(),
      loadTerminals(),
      loadPipelines(),
      loadPlatforms(),
      loadVessels(),
      loadPipelineFlows()
    ]);

    handleResize();
    window.addEventListener('resize', handleResize);

    const vesselInterval = setInterval(loadVessels, 10000);

    return () => {
      window.removeEventListener('resize', handleResize);
      clearInterval(vesselInterval);
    };
  });

  function handleResize() {
    if (mapContainer) {
      const rect = mapContainer.getBoundingClientRect();
      width = rect.width;
      height = rect.height;
    }
  }

  async function loadCountries() {
    try {
      // Use 10m resolution for detailed coastlines
      const response = await fetch('https://cdn.jsdelivr.net/npm/world-atlas@2/countries-110m.json');
      const world = await response.json();
      const topojson = await import('https://cdn.jsdelivr.net/npm/topojson-client@3/+esm');
      countries = topojson.feature(world, world.objects.countries);
    } catch (e) {
      console.error('Failed to load countries:', e);
    }
  }

  async function loadTerminals() {
    try {
      const res = await fetch('/api/terminals');
      const data = await res.json();
      terminals = data.terminals || [];
    } catch (e) {
      console.error('Failed to load terminals:', e);
    }
  }

  async function loadPipelines() {
    try {
      const res = await fetch('/api/pipelines');
      const data = await res.json();
      pipelines = data.pipelines || [];
    } catch (e) {
      console.error('Failed to load pipelines:', e);
    }
  }

  async function loadPlatforms() {
    try {
      const res = await fetch('/api/platforms');
      const data = await res.json();
      platforms = data.platforms || [];
    } catch (e) {
      console.error('Failed to load platforms:', e);
    }
  }

  async function loadVessels() {
    try {
      const res = await fetch('/api/vessels');
      const data = await res.json();
      vessels = data.vessels || [];
    } catch (e) {
      console.error('Failed to load vessels:', e);
    }
  }

  async function loadPipelineFlows() {
    try {
      const res = await fetch('/api/pipelines/flow');
      const data = await res.json();
      pipelineFlows = data.flows || [];
    } catch (e) {
      console.error('Failed to load pipeline flows:', e);
    }
  }

  function projectPoint(lon, lat) {
    const coords = projection([lon, lat]);
    return coords ? { x: coords[0], y: coords[1] } : null;
  }

  function generatePipelinePath(waypoints) {
    if (!waypoints || waypoints.length < 2) return '';
    
    const points = waypoints
      .map(wp => projectPoint(wp.lon, wp.lat))
      .filter(p => p);
    
    if (points.length < 2) return '';

    const lineGenerator = d3.line()
      .x(d => d.x)
      .y(d => d.y)
      .curve(d3.curveCatmullRom.alpha(0.5));

    return lineGenerator(points);
  }

  function getFlowForPipeline(pipelineId) {
    return pipelineFlows.find(f => f.pipeline_id === pipelineId);
  }

  function handleEntityClick(type, entity) {
    dispatch('select', { type, ...entity });
  }

  function getCountryName(id) {
    return COUNTRY_NAMES[id] || '';
  }

  function isNorway(id) {
    return id === '578';
  }
</script>

<div class="map-container" bind:this={mapContainer}>
  <svg viewBox="0 0 {width} {height}">
    <defs>
      <!-- Glow filter -->
      <filter id="glow" x="-50%" y="-50%" width="200%" height="200%">
        <feGaussianBlur stdDeviation="4" result="coloredBlur"/>
        <feMerge>
          <feMergeNode in="coloredBlur"/>
          <feMergeNode in="SourceGraphic"/>
        </feMerge>
      </filter>

      <!-- Vessel glow -->
      <filter id="vessel-glow" x="-100%" y="-100%" width="300%" height="300%">
        <feGaussianBlur stdDeviation="6" result="coloredBlur"/>
        <feMerge>
          <feMergeNode in="coloredBlur"/>
          <feMergeNode in="SourceGraphic"/>
        </feMerge>
      </filter>

      <!-- Land glow for Norway -->
      <filter id="norway-glow" x="-20%" y="-20%" width="140%" height="140%">
        <feGaussianBlur stdDeviation="8" result="coloredBlur"/>
        <feMerge>
          <feMergeNode in="coloredBlur"/>
          <feMergeNode in="SourceGraphic"/>
        </feMerge>
      </filter>

      <!-- Flow animation gradient -->
      {#each pipelines as pipeline}
        <linearGradient id="flow-gradient-{pipeline.id}" x1="0%" y1="0%" x2="100%" y2="0%">
          <stop offset="0%" stop-color="{pipeline.color}" stop-opacity="0.1"/>
          <stop offset="50%" stop-color="{pipeline.color}" stop-opacity="0.8"/>
          <stop offset="100%" stop-color="{pipeline.color}" stop-opacity="0.1"/>
        </linearGradient>
      {/each}

      <!-- Ocean gradient -->
      <radialGradient id="ocean-gradient" cx="30%" cy="30%">
        <stop offset="0%" stop-color="#0d1a2d"/>
        <stop offset="100%" stop-color="#060b12"/>
      </radialGradient>

      <!-- Ocean pattern -->
      <pattern id="ocean-grid" width="60" height="60" patternUnits="userSpaceOnUse">
        <path d="M 60 0 L 0 0 0 60" fill="none" stroke="rgba(0, 153, 255, 0.04)" stroke-width="0.5"/>
      </pattern>

      <!-- Graticule pattern -->
      <pattern id="graticule" width="100" height="100" patternUnits="userSpaceOnUse">
        <circle cx="50" cy="50" r="1" fill="rgba(0, 153, 255, 0.1)"/>
      </pattern>
    </defs>

    <!-- Ocean background -->
    <rect width="100%" height="100%" fill="url(#ocean-gradient)"/>
    <rect width="100%" height="100%" fill="url(#ocean-grid)"/>

    <!-- Countries / Land masses -->
    {#if countries}
      <g class="countries">
        {#each countries.features as feature}
          {@const countryPath = geoPath(feature)}
          {@const countryName = getCountryName(feature.id)}
          {@const norway = isNorway(feature.id)}
          {#if countryPath}
            <!-- Land fill -->
            <path
              d={countryPath}
              fill={norway ? '#1a2a3a' : '#141e28'}
              stroke="rgba(0, 153, 255, 0.15)"
              stroke-width={norway ? '1.5' : '0.5'}
              class="country"
              class:norway={norway}
            />
            {#if norway}
              <!-- Norway highlight glow -->
              <path
                d={countryPath}
                fill="none"
                stroke="rgba(0, 153, 255, 0.3)"
                stroke-width="3"
                filter="url(#norway-glow)"
                opacity="0.5"
              />
            {/if}
          {/if}
        {/each}
      </g>
    {/if}

    <!-- Depth contours in ocean -->
    <g class="depth-contours" opacity="0.15">
      <ellipse cx="{width * 0.35}" cy="{height * 0.45}" rx="280" ry="180" 
               fill="none" stroke="rgba(0, 153, 255, 0.4)" stroke-width="1" stroke-dasharray="4 4"/>
      <ellipse cx="{width * 0.35}" cy="{height * 0.45}" rx="220" ry="130" 
               fill="none" stroke="rgba(0, 153, 255, 0.3)" stroke-width="1" stroke-dasharray="4 4"/>
      <ellipse cx="{width * 0.35}" cy="{height * 0.45}" rx="150" ry="80" 
               fill="none" stroke="rgba(0, 153, 255, 0.2)" stroke-width="1" stroke-dasharray="4 4"/>
    </g>

    <!-- Pipelines (background glow) -->
    {#each pipelines as pipeline}
      {@const pathD = generatePipelinePath(pipeline.waypoints)}
      {#if pathD}
        <path
          d={pathD}
          fill="none"
          stroke={pipeline.color}
          stroke-width="10"
          opacity="0.15"
          filter="url(#glow)"
        />
      {/if}
    {/each}

    <!-- Pipelines (main line) -->
    {#each pipelines as pipeline}
      {@const pathD = generatePipelinePath(pipeline.waypoints)}
      {@const flow = getFlowForPipeline(pipeline.id)}
      {#if pathD}
        <g class="pipeline-group">
          <!-- Base line -->
          <path
            d={pathD}
            fill="none"
            stroke={pipeline.color}
            stroke-width="3"
            opacity="0.7"
            class="pipeline-base"
          />
          
          <!-- Animated flow -->
          <path
            d={pathD}
            fill="none"
            stroke="url(#flow-gradient-{pipeline.id})"
            stroke-width="3"
            stroke-dasharray="20 30"
            class="pipeline-flow"
            style="--flow-speed: {flow ? 3 - (flow.utilization_pct / 50) : 2}s"
          />

          <!-- Clickable area -->
          <path
            d={pathD}
            fill="none"
            stroke="transparent"
            stroke-width="20"
            class="pipeline-hitarea"
            onclick={() => handleEntityClick('pipeline', pipeline)}
          />
        </g>
      {/if}
    {/each}

    <!-- Platforms -->
    {#each platforms as platform}
      {@const pos = projectPoint(platform.lon, platform.lat)}
      {#if pos}
        <g class="platform-marker" 
           onclick={() => handleEntityClick('platform', platform)}>
          <circle
            cx={pos.x}
            cy={pos.y}
            r="12"
            fill="none"
            stroke={platform.type === 'oil' ? '#ff6b35' : platform.type === 'gas' ? '#00d4aa' : '#4ecdc4'}
            stroke-width="1"
            opacity="0.4"
            class="platform-ring"
          />
          <circle
            cx={pos.x}
            cy={pos.y}
            r="4"
            fill={platform.type === 'oil' ? '#ff6b35' : platform.type === 'gas' ? '#00d4aa' : '#4ecdc4'}
          />
          <text
            x={pos.x + 15}
            y={pos.y + 4}
            fill="rgba(197, 205, 216, 0.6)"
            font-size="9"
            font-family="'JetBrains Mono', monospace"
            class="platform-label"
          >
            {platform.name}
          </text>
        </g>
      {/if}
    {/each}

    <!-- Terminals -->
    {#each terminals as terminal}
      {@const pos = projectPoint(terminal.lon, terminal.lat)}
      {#if pos}
        <g class="terminal-marker"
           onclick={() => handleEntityClick('terminal', terminal)}>
          <circle
            cx={pos.x}
            cy={pos.y}
            r="20"
            fill="none"
            stroke={terminal.color}
            stroke-width="2"
            opacity="0.3"
            class="terminal-pulse"
          />
          <circle
            cx={pos.x}
            cy={pos.y}
            r="12"
            fill={terminal.color}
            opacity="0.2"
            filter="url(#glow)"
          />
          <circle
            cx={pos.x}
            cy={pos.y}
            r="6"
            fill={terminal.color}
          />
          {#if terminal.type === 'lng_export'}
            <rect
              x={pos.x - 3}
              y={pos.y - 3}
              width="6"
              height="6"
              fill="#0a0e14"
            />
          {/if}
          <text
            x={pos.x}
            y={pos.y - 18}
            fill="rgba(255, 255, 255, 0.8)"
            font-size="10"
            font-family="'JetBrains Mono', monospace"
            text-anchor="middle"
            font-weight="500"
          >
            {terminal.name.split(' ')[0]}
          </text>
        </g>
      {/if}
    {/each}

    <!-- LNG Vessels -->
    {#each vessels as vessel}
      {#if vessel.position}
        {@const pos = projectPoint(vessel.position.lon, vessel.position.lat)}
        {#if pos}
          <g class="vessel-marker"
             onclick={() => handleEntityClick('vessel', vessel)}>
            
            <!-- Wake/Trail effect -->
            <g transform="translate({pos.x}, {pos.y}) rotate({vessel.position.heading})">
              <!-- Wake lines -->
              <path
                d="M -3 10 Q -8 25 -12 45"
                fill="none"
                stroke="rgba(0, 212, 170, 0.3)"
                stroke-width="2"
                class="vessel-wake"
              />
              <path
                d="M 3 10 Q 8 25 12 45"
                fill="none"
                stroke="rgba(0, 212, 170, 0.3)"
                stroke-width="2"
                class="vessel-wake"
              />
              <!-- Center wake -->
              <path
                d="M 0 10 L 0 50"
                fill="none"
                stroke="rgba(0, 212, 170, 0.15)"
                stroke-width="3"
                stroke-dasharray="4 6"
                class="vessel-wake-center"
              />
              <!-- Wake foam -->
              <ellipse
                cx="0"
                cy="14"
                rx="5"
                ry="3"
                fill="rgba(255, 255, 255, 0.15)"
              />
            </g>

            <!-- Glow under vessel -->
            <circle
              cx={pos.x}
              cy={pos.y}
              r="12"
              fill={vessel.position.status === 'laden' ? '#00d4aa' : '#4ecdc4'}
              opacity="0.15"
              filter="url(#vessel-glow)"
            />
            
            <!-- Vessel shape - proper ship with pointed bow -->
            <g transform="translate({pos.x}, {pos.y}) rotate({vessel.position.heading})">
              <!-- Ship hull -->
              <path
                d="M 0 -12 
                   L 4 -6 
                   L 5 0 
                   L 5 8 
                   L 3 11 
                   L -3 11 
                   L -5 8 
                   L -5 0 
                   L -4 -6 
                   Z"
                fill={vessel.position.status === 'laden' ? '#00d4aa' : '#4ecdc4'}
                stroke="rgba(255,255,255,0.4)"
                stroke-width="0.5"
              />
              <!-- Bridge/superstructure -->
              <rect
                x="-3"
                y="2"
                width="6"
                height="5"
                fill={vessel.position.status === 'laden' ? '#00a080' : '#3ba8a8'}
                rx="1"
              />
              <!-- Bow marker (small triangle at front) -->
              <path
                d="M 0 -12 L 2 -8 L -2 -8 Z"
                fill="rgba(255,255,255,0.6)"
              />
            </g>
            
            <!-- Status indicator -->
            <circle
              cx={pos.x + 10}
              cy={pos.y - 10}
              r="4"
              fill={vessel.position.status === 'laden' ? '#00d4aa' : '#666'}
              stroke="rgba(0,0,0,0.5)"
              stroke-width="1"
            />
            {#if vessel.position.status === 'laden'}
              <!-- Cargo indicator dot -->
              <circle
                cx={pos.x + 10}
                cy={pos.y - 10}
                r="2"
                fill="#fff"
                opacity="0.6"
              />
            {/if}
          </g>
        {/if}
      {/if}
    {/each}
  </svg>

  <!-- Map legend -->
  <div class="map-legend">
    <div class="legend-title">INFRASTRUCTURE</div>
    <div class="legend-item">
      <span class="legend-symbol pipeline"></span>
      <span>Gas Pipeline</span>
    </div>
    <div class="legend-item">
      <span class="legend-symbol terminal"></span>
      <span>Terminal</span>
    </div>
    <div class="legend-item">
      <span class="legend-symbol platform-gas"></span>
      <span>Gas Platform</span>
    </div>
    <div class="legend-item">
      <span class="legend-symbol platform-oil"></span>
      <span>Oil Platform</span>
    </div>
    <div class="legend-item">
      <span class="legend-symbol vessel"></span>
      <span>LNG Vessel</span>
    </div>
  </div>
</div>

<style>
  .map-container {
    width: 100%;
    height: 100%;
    position: relative;
    overflow: hidden;
    background: #060b12;
  }

  svg {
    width: 100%;
    height: 100%;
  }

  .country {
    transition: fill 0.3s ease;
  }

  .country.norway {
    fill: #1a2a3a;
  }

  .pipeline-flow {
    animation: flow var(--flow-speed, 2s) linear infinite;
  }

  @keyframes flow {
    0% { stroke-dashoffset: 0; }
    100% { stroke-dashoffset: -50; }
  }

  .pipeline-hitarea {
    cursor: pointer;
  }

  .pipeline-group:hover .pipeline-base {
    opacity: 1;
    stroke-width: 4;
  }

  .terminal-pulse {
    animation: terminal-pulse 3s ease-out infinite;
  }

  @keyframes terminal-pulse {
    0% { r: 8; opacity: 0.6; }
    100% { r: 25; opacity: 0; }
  }

  .platform-ring {
    animation: platform-pulse 4s ease-out infinite;
  }

  @keyframes platform-pulse {
    0% { r: 6; opacity: 0.5; }
    100% { r: 18; opacity: 0; }
  }

  .terminal-marker,
  .platform-marker,
  .vessel-marker {
    cursor: pointer;
  }

  .vessel-wake {
    animation: wake-spread 2s ease-out infinite;
  }

  .vessel-wake-center {
    animation: wake-flow 1s linear infinite;
  }

  @keyframes wake-spread {
    0% { opacity: 0.4; stroke-width: 1; }
    100% { opacity: 0; stroke-width: 3; }
  }

  @keyframes wake-flow {
    0% { stroke-dashoffset: 0; }
    100% { stroke-dashoffset: -10; }
  }

  .platform-label {
    opacity: 0;
    transition: opacity 0.2s ease;
  }

  .platform-marker:hover .platform-label {
    opacity: 1;
  }

  .map-legend {
    position: absolute;
    bottom: 1rem;
    left: 1rem;
    background: rgba(10, 14, 20, 0.95);
    border: 1px solid rgba(0, 153, 255, 0.15);
    padding: 1rem;
    font-size: 0.75rem;
    backdrop-filter: blur(10px);
  }

  .legend-title {
    font-family: 'JetBrains Mono', monospace;
    font-size: 0.6rem;
    letter-spacing: 0.15em;
    color: rgba(197, 205, 216, 0.4);
    margin-bottom: 0.75rem;
  }

  .legend-item {
    display: flex;
    align-items: center;
    gap: 0.5rem;
    margin-bottom: 0.4rem;
    color: rgba(197, 205, 216, 0.7);
  }

  .legend-symbol {
    width: 12px;
    height: 12px;
    display: flex;
    align-items: center;
    justify-content: center;
  }

  .legend-symbol.pipeline {
    height: 3px;
    background: linear-gradient(90deg, #00d4aa, #4ecdc4);
    border-radius: 2px;
  }

  .legend-symbol.terminal {
    width: 10px;
    height: 10px;
    background: #0099ff;
    border-radius: 50%;
  }

  .legend-symbol.platform-gas {
    width: 8px;
    height: 8px;
    background: #00d4aa;
    border-radius: 50%;
  }

  .legend-symbol.platform-oil {
    width: 8px;
    height: 8px;
    background: #ff6b35;
    border-radius: 50%;
  }

  .legend-symbol.vessel {
    width: 0;
    height: 0;
    border-left: 5px solid transparent;
    border-right: 5px solid transparent;
    border-bottom: 10px solid #00d4aa;
  }
</style>