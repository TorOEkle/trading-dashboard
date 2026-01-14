<script>
  import { onMount } from 'svelte';
  import * as d3 from 'd3';

  let svgElement;
  let exchanges = $state([]);
  let flows = $state([]);
  let countries = $state(null);
  let rotation = $state([0, -20]);
  let animationFrame;
  let width = $state(500);
  let height = $state(500);

  // Create projection and path - these need to be recreated when rotation changes
  let projection = $derived(
    d3.geoOrthographic()
      .scale(200)
      .translate([width / 2, height / 2])
      .rotate(rotation)
  );

  let path = $derived(d3.geoPath().projection(projection));
  let graticule = d3.geoGraticule().step([15, 15])();
  let graticulePath = $derived(path(graticule));
  let countriesPath = $derived(countries ? path(countries) : '');

  onMount(async () => {
    await Promise.all([loadWorldMap(), loadExchanges(), loadFlows()]);
    startAnimation();
    
    const handleResize = () => {
      if (svgElement && svgElement.parentElement) {
        const rect = svgElement.parentElement.getBoundingClientRect();
        width = Math.min(rect.width, rect.height) || 500;
        height = width;
      }
    };
    
    handleResize();
    window.addEventListener('resize', handleResize);
    
    return () => {
      window.removeEventListener('resize', handleResize);
      if (animationFrame) {
        cancelAnimationFrame(animationFrame);
      }
    };
  });

  async function loadWorldMap() {
    try {
      // Load world topojson from CDN
      const response = await fetch('https://cdn.jsdelivr.net/npm/world-atlas@2/countries-110m.json');
      const world = await response.json();
      
      // Convert TopoJSON to GeoJSON
      const topojson = await import('https://cdn.jsdelivr.net/npm/topojson-client@3/+esm');
      countries = topojson.feature(world, world.objects.countries);
    } catch (e) {
      console.error('Failed to load world map:', e);
    }
  }

  async function loadExchanges() {
    try {
      const res = await fetch('/api/exchanges');
      const json = await res.json();
      exchanges = json.exchanges || [];
    } catch (e) {
      // Use fallback data
      exchanges = [
        { id: 'NYSE', lat: 40.7069, lon: -74.0089, color: '#FF6B35' },
        { id: 'LSE', lat: 51.5144, lon: -0.0987, color: '#45B7D1' },
        { id: 'TSE', lat: 35.6815, lon: 139.7671, color: '#F7DC6F' },
        { id: 'HKEX', lat: 22.2864, lon: 114.1582, color: '#BB8FCE' },
        { id: 'SGX', lat: 1.2855, lon: 103.8565, color: '#F1948A' },
        { id: 'SSE', lat: 31.2322, lon: 121.4692, color: '#E74C3C' },
        { id: 'EURONEXT', lat: 48.8698, lon: 2.3414, color: '#58D68D' },
        { id: 'NASDAQ', lat: 40.7562, lon: -73.9869, color: '#4ECDC4' },
      ];
    }
  }

  async function loadFlows() {
    try {
      const res = await fetch('/api/exchange-flow?limit=100');
      const json = await res.json();
      flows = json.data || [];
    } catch (e) {
      flows = [];
    }
  }

  function startAnimation() {
    let lastTime = 0;
    const rotationSpeed = 0.006;

    function animate(time) {
      const delta = time - lastTime;
      lastTime = time;

      rotation = [rotation[0] + rotationSpeed * delta, rotation[1]];
      animationFrame = requestAnimationFrame(animate);
    }

    animationFrame = requestAnimationFrame(animate);
  }

  function projectPoint(lon, lat) {
    const coords = projection([lon, lat]);
    if (!coords) return null;
    
    const center = projection.invert([width / 2, height / 2]);
    if (!center) return null;
    
    const distance = d3.geoDistance([lon, lat], center);
    
    return {
      x: coords[0],
      y: coords[1],
      visible: distance < Math.PI / 2
    };
  }

  function generateArcPath(source, dest) {
    const sourceProj = projectPoint(source.lon, source.lat);
    const destProj = projectPoint(dest.lon, dest.lat);

    if (!sourceProj || !destProj || !sourceProj.visible || !destProj.visible) {
      return null;
    }

    const midX = (sourceProj.x + destProj.x) / 2;
    const midY = (sourceProj.y + destProj.y) / 2;
    const dx = destProj.x - sourceProj.x;
    const dy = destProj.y - sourceProj.y;
    const dist = Math.sqrt(dx * dx + dy * dy);
    
    if (dist < 1) return null;
    
    const offset = dist * 0.3;
    const ctrlX = midX - (dy / dist) * offset;
    const ctrlY = midY + (dx / dist) * offset;

    return `M ${sourceProj.x} ${sourceProj.y} Q ${ctrlX} ${ctrlY} ${destProj.x} ${destProj.y}`;
  }
</script>

<div class="globe-container">
  <svg bind:this={svgElement} viewBox="0 0 {width} {height}">
    <defs>
      <!-- Glow filter -->
      <filter id="glow" x="-50%" y="-50%" width="200%" height="200%">
        <feGaussianBlur stdDeviation="3" result="coloredBlur"/>
        <feMerge>
          <feMergeNode in="coloredBlur"/>
          <feMergeNode in="SourceGraphic"/>
        </feMerge>
      </filter>

      <!-- Stronger glow for exchanges -->
      <filter id="glow-strong" x="-100%" y="-100%" width="300%" height="300%">
        <feGaussianBlur stdDeviation="6" result="coloredBlur"/>
        <feMerge>
          <feMergeNode in="coloredBlur"/>
          <feMergeNode in="SourceGraphic"/>
        </feMerge>
      </filter>

      <!-- Radial gradient for ocean -->
      <radialGradient id="ocean-gradient" cx="30%" cy="30%">
        <stop offset="0%" stop-color="#1a2a4a"/>
        <stop offset="100%" stop-color="#0a1525"/>
      </radialGradient>

      <!-- Subtle gradient for land -->
      <linearGradient id="land-gradient" x1="0%" y1="0%" x2="100%" y2="100%">
        <stop offset="0%" stop-color="#2a3a4a"/>
        <stop offset="100%" stop-color="#1a2535"/>
      </linearGradient>

      <!-- Flow gradients -->
      {#each flows.slice(0, 30) as flow, i}
        <linearGradient id="flow-gradient-{i}">
          <stop offset="0%" stop-color="{flow.source.color}" stop-opacity="0.9"/>
          <stop offset="100%" stop-color="{flow.dest.color}" stop-opacity="0.9"/>
        </linearGradient>
      {/each}
    </defs>

    <!-- Ocean / Globe base -->
    <circle 
      cx="{width / 2}" 
      cy="{height / 2}" 
      r="200" 
      fill="url(#ocean-gradient)"
      stroke="rgba(0, 212, 170, 0.15)"
      stroke-width="1.5"
    />

    <!-- Atmosphere glow -->
    <circle 
      cx="{width / 2}" 
      cy="{height / 2}" 
      r="208" 
      fill="none"
      stroke="rgba(0, 212, 170, 0.08)"
      stroke-width="15"
      filter="url(#glow)"
    />

    <!-- Countries / Land masses -->
    {#if countriesPath}
      <path 
        d={countriesPath} 
        fill="#1e2d3d"
        stroke="rgba(0, 212, 170, 0.15)"
        stroke-width="0.5"
      />
    {/if}

    <!-- Graticule (grid lines) -->
    <path 
      d={graticulePath} 
      fill="none" 
      stroke="rgba(255, 255, 255, 0.04)"
      stroke-width="0.5"
    />

    <!-- Flow arcs -->
    {#each flows.slice(0, 30) as flow, i}
      {@const arcPath = generateArcPath(flow.source, flow.dest)}
      {#if arcPath}
        <path
          d={arcPath}
          fill="none"
          stroke="url(#flow-gradient-{i})"
          stroke-width="2"
          stroke-linecap="round"
          opacity="0.7"
          class="flow-arc"
          style="animation-delay: {i * 0.1}s"
        />
      {/if}
    {/each}

    <!-- Exchange points -->
    {#each exchanges as exchange}
      {@const point = projectPoint(exchange.lon, exchange.lat)}
      {#if point && point.visible}
        <g class="exchange-point">
          <!-- Outer pulse ring -->
          <circle
            cx={point.x}
            cy={point.y}
            r="15"
            fill="none"
            stroke={exchange.color}
            stroke-width="1.5"
            opacity="0.4"
            class="pulse-ring"
          />
          <!-- Mid glow -->
          <circle
            cx={point.x}
            cy={point.y}
            r="10"
            fill={exchange.color}
            opacity="0.15"
            filter="url(#glow-strong)"
          />
          <!-- Inner glow -->
          <circle
            cx={point.x}
            cy={point.y}
            r="6"
            fill={exchange.color}
            opacity="0.4"
            filter="url(#glow)"
          />
          <!-- Core point -->
          <circle
            cx={point.x}
            cy={point.y}
            r="4"
            fill={exchange.color}
          />
          <!-- Label -->
          <text
            x={point.x + 12}
            y={point.y + 4}
            fill="rgba(255, 255, 255, 0.8)"
            font-size="10"
            font-weight="500"
            font-family="'Space Mono', monospace"
            filter="url(#glow)"
          >
            {exchange.id}
          </text>
        </g>
      {/if}
    {/each}
  </svg>

  <div class="legend">
    <div class="legend-title">EXCHANGES</div>
    {#each exchanges.slice(0, 6) as exchange}
      <div class="legend-item">
        <span class="legend-dot" style="background: {exchange.color}; box-shadow: 0 0 6px {exchange.color}"></span>
        <span class="legend-text">{exchange.id}</span>
      </div>
    {/each}
  </div>
</div>

<style>
  .globe-container {
    width: 100%;
    height: 100%;
    display: flex;
    align-items: center;
    justify-content: center;
    position: relative;
  }

  svg {
    max-width: 100%;
    max-height: 100%;
    overflow: visible;
  }

  .pulse-ring {
    animation: pulse-ring 3s ease-out infinite;
  }

  @keyframes pulse-ring {
    0% {
      r: 6;
      opacity: 0.6;
    }
    100% {
      r: 25;
      opacity: 0;
    }
  }

  .flow-arc {
    stroke-dasharray: 10 5;
    animation: dash 1.5s linear infinite;
  }

  @keyframes dash {
    to {
      stroke-dashoffset: -30;
    }
  }

  .legend {
    position: absolute;
    bottom: 1rem;
    left: 1rem;
    display: flex;
    flex-direction: column;
    gap: 0.4rem;
    background: rgba(0, 0, 0, 0.3);
    padding: 0.75rem 1rem;
    border-radius: 4px;
    border: 1px solid rgba(255, 255, 255, 0.05);
  }

  .legend-title {
    font-size: 0.6rem;
    letter-spacing: 0.15em;
    color: rgba(255, 255, 255, 0.3);
    margin-bottom: 0.25rem;
  }

  .legend-item {
    display: flex;
    align-items: center;
    gap: 0.5rem;
  }

  .legend-dot {
    width: 8px;
    height: 8px;
    border-radius: 50%;
  }

  .legend-text {
    font-size: 0.7rem;
    color: rgba(255, 255, 255, 0.5);
    letter-spacing: 0.05em;
  }
</style>