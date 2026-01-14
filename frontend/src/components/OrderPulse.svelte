<script>
  import { onMount } from 'svelte';

  let canvasElement;
  let ctx;
  let particles = [];
  let animationFrame;
  let width = 800;
  let height = 100;

  // Real data stats
  let buyCount = 0;
  let sellCount = 0;
  let buyVolume = 0;
  let sellVolume = 0;
  let orderQueue = [];

  const MAX_PARTICLES = 80;

  class Particle {
    constructor(order) {
      this.reset(order);
    }

    reset(order) {
      const isBuy = order ? order.side === 'buy' : Math.random() > 0.5;
      const size = order ? Math.min(order.size / 50, 8) : Math.random() * 4 + 2;
      
      this.x = isBuy ? -10 : width + 10; // Start from edge
      this.y = height / 2 + (Math.random() - 0.5) * 50;
      this.isBuy = isBuy;
      this.size = Math.max(2, size);
      this.speedX = (this.isBuy ? 1 : -1) * (Math.random() * 1.5 + 1);
      this.speedY = (Math.random() - 0.5) * 0.3;
      this.opacity = Math.min(0.8, 0.3 + (this.size / 10));
      this.pulse = Math.random() * Math.PI * 2;
      this.alive = true;
      
      // Store order info for tooltip potential
      this.order = order;
    }

    update() {
      this.x += this.speedX;
      this.y += this.speedY;
      this.pulse += 0.05;

      // Kill particle when it crosses center significantly
      if (this.isBuy && this.x > width + 20) this.alive = false;
      if (!this.isBuy && this.x < -20) this.alive = false;

      // Gentle y boundary
      if (this.y > height - 15 || this.y < 15) {
        this.speedY *= -0.8;
      }
    }

    draw(context) {
      if (!this.alive) return;
      
      const pulseSize = this.size + Math.sin(this.pulse) * 0.5;
      
      // Outer glow
      context.beginPath();
      context.arc(this.x, this.y, pulseSize * 2.5, 0, Math.PI * 2);
      context.fillStyle = this.isBuy 
        ? `rgba(0, 212, 170, ${this.opacity * 0.15})`
        : `rgba(255, 73, 118, ${this.opacity * 0.15})`;
      context.fill();

      // Inner glow
      context.beginPath();
      context.arc(this.x, this.y, pulseSize * 1.5, 0, Math.PI * 2);
      context.fillStyle = this.isBuy 
        ? `rgba(0, 212, 170, ${this.opacity * 0.3})`
        : `rgba(255, 73, 118, ${this.opacity * 0.3})`;
      context.fill();

      // Core
      context.beginPath();
      context.arc(this.x, this.y, pulseSize, 0, Math.PI * 2);
      context.fillStyle = this.isBuy 
        ? `rgba(0, 212, 170, ${this.opacity})`
        : `rgba(255, 73, 118, ${this.opacity})`;
      context.fill();
    }
  }

  async function fetchOrderFlow() {
    try {
      const res = await fetch('/api/order-flow?limit=500');
      const json = await res.json();
      
      if (json.data && json.data.length > 0) {
        // Calculate stats
        const buys = json.data.filter(o => o.side === 'buy');
        const sells = json.data.filter(o => o.side === 'sell');
        
        buyCount = buys.length;
        sellCount = sells.length;
        buyVolume = buys.reduce((sum, o) => sum + o.value, 0);
        sellVolume = sells.reduce((sum, o) => sum + o.value, 0);
        
        // Queue orders for particle spawning (sample for performance)
        const sampled = json.data
          .sort(() => Math.random() - 0.5)
          .slice(0, 100);
        
        orderQueue = sampled;
      }
    } catch (e) {
      console.error('Failed to fetch order flow:', e);
    }
  }

  function spawnParticle() {
    if (particles.length >= MAX_PARTICLES) {
      // Remove dead particles
      particles = particles.filter(p => p.alive);
    }
    
    if (particles.length < MAX_PARTICLES) {
      let order = orderQueue.pop();
      
      // If queue empty, create random order based on real ratios
      if (!order) {
        const buyRatio = buyCount / (buyCount + sellCount) || 0.5;
        order = {
          side: Math.random() < buyRatio ? 'buy' : 'sell',
          size: Math.random() * 200 + 20
        };
      }
      
      particles.push(new Particle(order));
    }
  }

  onMount(() => {
    ctx = canvasElement.getContext('2d');
    
    const handleResize = () => {
      if (!canvasElement.parentElement) return;
      const rect = canvasElement.parentElement.getBoundingClientRect();
      width = rect.width || 800;
      height = rect.height || 100;
      canvasElement.width = width * window.devicePixelRatio;
      canvasElement.height = height * window.devicePixelRatio;
      ctx.scale(window.devicePixelRatio, window.devicePixelRatio);
    };

    handleResize();
    window.addEventListener('resize', handleResize);

    // Fetch real data
    fetchOrderFlow();
    
    // Refresh data periodically
    const dataInterval = setInterval(fetchOrderFlow, 10000);

    let lastSpawn = 0;
    const spawnInterval = 150; // ms between spawns

    function animate(time) {
      ctx.clearRect(0, 0, width, height);

      // Spawn new particles
      if (time - lastSpawn > spawnInterval) {
        spawnParticle();
        lastSpawn = time;
      }

      // Center line
      ctx.beginPath();
      ctx.moveTo(0, height / 2);
      ctx.lineTo(width, height / 2);
      ctx.strokeStyle = 'rgba(255, 255, 255, 0.03)';
      ctx.lineWidth = 1;
      ctx.stroke();

      // Animated wave
      ctx.beginPath();
      for (let x = 0; x < width; x += 2) {
        const y = height / 2 + Math.sin(x * 0.015 + time * 0.001) * 3;
        if (x === 0) ctx.moveTo(x, y);
        else ctx.lineTo(x, y);
      }
      ctx.strokeStyle = 'rgba(255, 255, 255, 0.05)';
      ctx.stroke();

      // Update and draw particles
      particles.forEach(p => {
        p.update();
        p.draw(ctx);
      });

      // Remove dead particles periodically
      if (time % 1000 < 20) {
        particles = particles.filter(p => p.alive);
      }

      // Stats display
      const buyPct = buyCount + sellCount > 0 
        ? ((buyCount / (buyCount + sellCount)) * 100).toFixed(1)
        : '50.0';
      const sellPct = (100 - parseFloat(buyPct)).toFixed(1);

      ctx.font = '10px "Space Mono"';
      
      // Buy side
      ctx.textAlign = 'left';
      ctx.fillStyle = 'rgba(0, 212, 170, 0.7)';
      ctx.fillText(`BUY ${buyPct}%`, 10, 15);
      ctx.fillStyle = 'rgba(0, 212, 170, 0.4)';
      ctx.font = '8px "Space Mono"';
      ctx.fillText(`$${(buyVolume / 1000000).toFixed(1)}M`, 10, height - 8);

      // Sell side  
      ctx.font = '10px "Space Mono"';
      ctx.textAlign = 'right';
      ctx.fillStyle = 'rgba(255, 73, 118, 0.7)';
      ctx.fillText(`${sellPct}% SELL`, width - 10, 15);
      ctx.fillStyle = 'rgba(255, 73, 118, 0.4)';
      ctx.font = '8px "Space Mono"';
      ctx.fillText(`$${(sellVolume / 1000000).toFixed(1)}M`, width - 10, height - 8);

      // Center label
      ctx.textAlign = 'center';
      ctx.fillStyle = 'rgba(255, 255, 255, 0.2)';
      ctx.font = '8px "Space Mono"';
      ctx.fillText('ORDER FLOW', width / 2, height - 8);

      animationFrame = requestAnimationFrame(animate);
    }

    animationFrame = requestAnimationFrame(animate);

    return () => {
      window.removeEventListener('resize', handleResize);
      clearInterval(dataInterval);
      if (animationFrame) {
        cancelAnimationFrame(animationFrame);
      }
    };
  });
</script>

<canvas bind:this={canvasElement}></canvas>

<style>
  canvas {
    width: 100%;
    height: 100%;
    display: block;
  }
</style>