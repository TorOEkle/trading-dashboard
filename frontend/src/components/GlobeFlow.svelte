<script>
  import { onMount, onDestroy } from 'svelte';
  import * as d3 from 'd3';

  let svgElement;
  let exchanges = [];
  let flows = [];
  let rotation = [0, -20];
  let animationFrame;
  let width = 500;
  let height = 500;

  const projection = d3.geoOrthographic()
    .scale(200)
    .translate([250, 250])
    .rotate(rotation);

  const path = d3.geoPath().projection(projection);

  onMount(async () => {
    await Promise.all([loadExchanges(), loadFlows()]);
    startAnimation();
    
    const handleResize = () => {
      if (svgElement) {
        const rect = svgElement.parentElement.getBoundingClientRect();
        width = Math.min(rect.width, rect.height);
        height = width;
      }
    };
    
    handleResize();
    window.addEventListener('resize', handleResize);
    
    return () => {
      window.removeEventListener('resize', handleResize);
    };
  });

  onDestroy(() => {
    if (animationFrame) {
      cancelAnimationFrame(animationFrame);
    }
  });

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
    const rotationSpeed = 0.008;

    function animate(time) {
      const delta = time - lastTime;
      lastTime = time;

      rotation[0] += rotationSpeed * delta;
      projection.rotate(rotation);

      // Force Svelte to re-render
      exchanges = [...exchanges];

      animationFrame = requestAnimationFrame(animate);
    }

    animationFrame = requestAnimationFrame(animate);
  }

  function projectPoint(lon, lat) {
    const coords = projection([lon, lat]);
    if (!coords) return null;
    
    // Check if point is on visible side of globe
    const point = [lon, lat];
    const center = projection.invert([width / 2, height / 2]);
    const distance = d3.geoDistance(point, center);
    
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

    // Create curved arc
    const midX = (sourceProj.x + destProj.x) / 2;
    const midY = (sourceProj.y + destProj.y) / 2;
    const dx = destProj.x - sourceProj.x;
    const dy = destProj.y - sourceProj.y;
    const dist = Math.sqrt(dx * dx + dy * dy);
    
    // Perpendicular offset for arc curve
    const offset = dist * 0.3;
    const ctrlX = midX - (dy / dist) * offset;
    const ctrlY = midY + (dx / dist) * offset;

    return `M ${sourceProj.x} ${sourceProj.y} Q ${ctrlX} ${ctrlY} ${destProj.x} ${destProj.y}`;
  }

  // Generate globe graticule
  $: graticule = d3.geoGraticule().step([15, 15])();
  $: graticulePath = path(graticule);
  $: spherePath = path({ type: 'Sphere' });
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

      <!-- Radial gradient for globe -->
      <radialGradient id="globe-gradient" cx="30%" cy="30%">
        <stop offset="0%" stop-color="rgba(30, 40, 60, 0.8)"/>
        <stop offset="100%" stop-color="rgba(10, 15, 25, 0.95)"/>
      </radialGradient>

      <!-- Arc gradient -->
      <linearGradient id="arc-gradient" x1="0%" y1="0%" x2="100%" y2="0%">
        <stop offset="0%" stop-color="#00d4aa" stop-opacity="0.8"/>
        <stop offset="50%" stop-color="#00d4aa" stop-opacity="0.2"/>
        <stop offset="100%" stop-color="#ff4976" stop-opacity="0.8"/>
      </linearGradient>

      <!-- Animated dash for arcs -->
      {#each flows.slice(0, 30) as flow, i}
        <linearGradient id="flow-gradient-{i}">
          <stop offset="0%" stop-color="{flow.source.color}" stop-opacity="0.9"/>
          <stop offset="100%" stop-color="{flow.dest.color}" stop-opacity="0.9"/>
        </linearGradient>
      {/each}
    </defs>

    <!-- Globe sphere -->
    <circle 
      cx="{width / 2}" 
      cy="{height / 2}" 
      r="200" 
      fill="url(#globe-gradient)"
      stroke="rgba(0, 212, 170, 0.1)"
      stroke-width="1"
    />

    <!-- Atmosphere glow -->
    <circle 
      cx="{width / 2}" 
      cy="{height / 2}" 
      r="205" 
      fill="none"
      stroke="rgba(0, 212, 170, 0.05)"
      stroke-width="10"
      filter="url(#glow)"
    />

    <!-- Graticule (grid lines) -->
    <path 
      d={graticulePath} 
      fill="none" 
      stroke="rgba(255, 255, 255, 0.03)"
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
          stroke-width="1.5"
          stroke-linecap="round"
          opacity="0.6"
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
            r="12"
            fill="none"
            stroke={exchange.color}
            stroke-width="1"
            opacity="0.3"
            class="pulse-ring"
          />
          <!-- Inner glow -->
          <circle
            cx={point.x}
            cy={point.y}
            r="6"
            fill={exchange.color}
            opacity="0.3"
            filter="url(#glow)"
          />
          <!-- Core point -->
          <circle
            cx={point.x}
            cy={point.y}
            r="3"
            fill={exchange.color}
          />
          <!-- Label -->
          <text
            x={point.x + 10}
            y={point.y + 4}
            fill="rgba(255, 255, 255, 0.6)"
            font-size="9"
            font-family="'Space Mono', monospace"
          >
            {exchange.id}
          </text>
        </g>
      {/if}
    {/each}
  </svg>

  <div class="legend">
    {#each exchanges.slice(0, 5) as exchange}
      <div class="legend-item">
        <span class="legend-dot" style="background: {exchange.color}"></span>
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
      opacity: 0.5;
    }
    100% {
      r: 20;
      opacity: 0;
    }
  }

  .flow-arc {
    stroke-dasharray: 8 4;
    animation: dash 2s linear infinite;
  }

  @keyframes dash {
    to {
      stroke-dashoffset: -24;
    }
  }

  .legend {
    position: absolute;
    bottom: 1rem;
    left: 1rem;
    display: flex;
    flex-direction: column;
    gap: 0.5rem;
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
    font-size: 0.65rem;
    color: rgba(255, 255, 255, 0.4);
    letter-spacing: 0.1em;
  }
</style>
