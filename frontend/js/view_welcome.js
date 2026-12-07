/* Screen 1: Christmas Welcome Intro Page */
window.WelcomeView = (() => {
  let snowRaf = null;
  let initialized = false;

  function startSnow(canvas) {
    if (!canvas) return;
    const ctx = canvas.getContext("2d");
    let w = (canvas.width = window.innerWidth);
    let h = (canvas.height = window.innerHeight);

    const flakes = Array.from({ length: 42 }, (_, i) => ({
      x: Math.random() * w,
      y: Math.random() * h,
      r: 1.5 + (i % 4) * 0.9,
      vx: -0.25 + Math.random() * 0.5,
      vy: 0.45 + Math.random() * 0.65,
      alpha: 0.35 + Math.random() * 0.45,
    }));

    function tick() {
      if (window.DessertAppState.state.activeView !== "welcome") {
        snowRaf = null;
        return;
      }
      if (canvas.width !== window.innerWidth || canvas.height !== window.innerHeight) {
        w = canvas.width = window.innerWidth;
        h = canvas.height = window.innerHeight;
      }
      ctx.clearRect(0, 0, w, h);
      flakes.forEach((f) => {
        f.x += f.vx;
        f.y += f.vy;
        if (f.y > h + 8) { f.y = -8; f.x = Math.random() * w; }
        if (f.x > w + 8) f.x = -8;
        if (f.x < -8) f.x = w + 8;
        ctx.beginPath();
        ctx.arc(f.x, f.y, f.r, 0, Math.PI * 2);
        ctx.fillStyle = `rgba(255, 253, 249, ${f.alpha})`;
        ctx.fill();
      });
      snowRaf = requestAnimationFrame(tick);
    }

    if (snowRaf) cancelAnimationFrame(snowRaf);
    snowRaf = requestAnimationFrame(tick);
  }

  function render(container) {
    if (initialized) {
      startSnow(container.querySelector("#welcome-snow-canvas"));
      return;
    }
    initialized = true;
    const ill = window.DessertIllustrations;

    container.innerHTML = `
      <div class="welcome-stage">
        <canvas id="welcome-snow-canvas" class="snow-canvas"></canvas>

        <div class="welcome-deco-layer">
          <div class="deco-item" style="top: 9%; left: 7%; --rot: -10deg;">${ill.christmasTreeCookie(98)}</div>
          <div class="deco-item alt" style="top: 14%; right: 9%; --rot: 12deg;">${ill.gingerbread(90)}</div>
          <div class="deco-item" style="bottom: 12%; left: 10%; --rot: 14deg;">${ill.candyCane(84)}</div>
          <div class="deco-item alt" style="bottom: 13%; right: 11%; --rot: -8deg;">${ill.macaron(86, "#E7A1AA")}</div>
          <div class="deco-item" style="top: 48%; left: 5%; --rot: -14deg;">${ill.croissant(76)}</div>
          <div class="deco-item alt" style="top: 47%; right: 5%; --rot: 11deg;">${ill.macaron(74, "#A7C9B8")}</div>
        </div>

        <div class="welcome-card">
          <div class="welcome-kicker">冬日圣诞特别甜品图鉴 · 全球风味可视分析</div>
          <h1 class="welcome-title">圣诞节来了，想吃甜品了吗？</h1>
          <p class="welcome-subtitle">
            跟随我们，环游世界探索甜品风味。从北欧豆蔻与英式圣诞布丁，到热带椰香与学生宿舍免烤箱甜点，一起拆解全球风味搭配与复刻秘诀。
          </p>
          <div class="welcome-stats-row">
            <span class="welcome-stat-pill">167 道真实世界甜品食谱</span>
            <span class="welcome-stat-pill">44 个国家与地区风味地图</span>
            <span class="welcome-stat-pill">12 大风味 × 39 款宿舍可复刻</span>
          </div>
          <button id="btn-start-journey" class="welcome-cta">
            <span>开启甜品环球之旅</span>
            <span aria-hidden="true">→</span>
          </button>
          <p class="welcome-note">点击按钮后将播放一段轻柔的圣诞八音盒短音效，并平滑进入交互探索主界面</p>
        </div>
      </div>
    `;

    container.querySelector("#btn-start-journey").addEventListener("click", () => {
      window.DessertAudio.playWelcomeChime();
      window.DessertAppState.setView("explore");
    });

    startSnow(container.querySelector("#welcome-snow-canvas"));
  }

  return { render };
})();
