/**
 * 雷达图绘制模块
 * 绘制 6 轴因子贡献雷达图（SVG）
 */

const FACTOR_LABELS_CN = {
  'bed_size': '床位规模',
  'talent_structure': '人才结构',
  'workload': '工作强度',
  'risk_factor': '风险系数',
  'turnover_rate': '离职率',
  'night_shift': '夜班频次'
};

const FACTOR_COLORS = {
  'bed_size': '#667eea',
  'talent_structure': '#f5576c',
  'workload': '#00f2fe',
  'risk_factor': '#fee140',
  'turnover_rate': '#a8edea',
  'night_shift': '#d299c2'
};

/**
 * 绘制雷达图 SVG
 * @param {string} deptName - 科室名称
 * @param {Object} shapleyValues - Shapley 值字典 {factor_name: value}
 * @param {number} maxValue - 最大值（用于归一化）
 * @returns {string} SVG 字符串
 */
function drawRadarChart(deptName, shapleyValues, maxValue) {
  const factors = Object.keys(shapleyValues);
  const numFactors = factors.length;
  const centerX = 200;
  const centerY = 180;
  const radius = 120;

  // 计算每个轴的端点
  const points = [];
  for (let i = 0; i < numFactors; i++) {
    const angle = (Math.PI * 2 * i) / numFactors - Math.PI / 2;
    points.push({
      x: centerX + radius * Math.cos(angle),
      y: centerY + radius * Math.sin(angle),
      factor: factors[i],
      value: shapleyValues[factors[i]]
    });
  }

  // 生成网格多边形（3层）
  const grids = [0.25, 0.5, 0.75, 1.0].map(scale => {
    return points.map((p, i) => {
      const angle = (Math.PI * 2 * i) / numFactors - Math.PI / 2;
      return {
        x: centerX + radius * scale * Math.cos(angle),
        y: centerY + radius * scale * Math.sin(angle)
      };
    });
  });

  // 生成数据多边形
  const dataPoints = points.map(p => {
    const scale = maxValue > 0 ? Math.min(p.value / maxValue, 1) : 0;
    const angle = (Math.PI * 2 * points.indexOf(p)) / numFactors - Math.PI / 2;
    return {
      x: centerX + radius * scale * Math.cos(angle),
      y: centerY + radius * scale * Math.sin(angle)
    };
  });

  // 构建 SVG
  let svg = `<svg class="radar-svg" viewBox="0 0 400 360" xmlns="http://www.w3.org/2000/svg">
    <defs>
      <linearGradient id="dataGradient" x1="0%" y1="0%" x2="100%" y2="100%">
        <stop offset="0%" style="stop-color:#667eea;stop-opacity:0.6"/>
        <stop offset="100%" style="stop-color:#764ba2;stop-opacity:0.6"/>
      </linearGradient>
      <filter id="glow">
        <feGaussianBlur stdDeviation="3" result="coloredBlur"/>
        <feMerge>
          <feMergeNode in="coloredBlur"/>
          <feMergeNode in="SourceGraphic"/>
        </feMerge>
      </filter>
    </defs>

    <!-- 标题 -->
    <text x="200" y="25" text-anchor="middle" fill="#fff" font-size="16" font-weight="bold">
      ${deptName} - 因子贡献雷达图
    </text>

    <!-- 网格 -->
`;

  // 绘制网格
  grids.forEach((grid, idx) => {
    const pointsStr = grid.map(p => `${p.x},${p.y}`).join(' ');
    const opacity = 0.1 + idx * 0.05;
    svg += `    <polygon points="${pointsStr}" fill="none" stroke="rgba(255,255,255,${opacity})" stroke-width="1"/>\n`;
  });

  // 绘制轴线
  points.forEach(p => {
    svg += `    <line x1="${centerX}" y1="${centerY}" x2="${p.x}" y2="${p.y}" stroke="rgba(255,255,255,0.2)" stroke-width="1"/>\n`;
  });

  // 绘制数据多边形
  const dataPointsStr = dataPoints.map(p => `${p.x},${p.y}`).join(' ');
  svg += `    <polygon points="${dataPointsStr}" fill="url(#dataGradient)" stroke="#667eea" stroke-width="2" filter="url(#glow)"/>\n`;

  // 绘制数据点
  dataPoints.forEach((p, i) => {
    svg += `    <circle cx="${p.x}" cy="${p.y}" r="4" fill="#fff" stroke="#667eea" stroke-width="2"/>\n`;
  });

  // 绘制标签
  points.forEach(p => {
    const label = FACTOR_LABELS_CN[p.factor] || p.factor;
    const labelX = p.x > centerX + 10 ? p.x + 15 : p.x < centerX - 10 ? p.x - 15 : p.x;
    const anchor = p.x > centerX + 10 ? 'start' : p.x < centerX - 10 ? 'end' : 'middle';
    const value = p.value.toFixed(4);

    svg += `    <text x="${labelX}" y="${p.y - 5}" text-anchor="${anchor}" fill="#d0d0d0" font-size="11">
      ${label}
    </text>\n`;
    svg += `    <text x="${labelX}" y="${p.y + 10}" text-anchor="${anchor}" fill="#667eea" font-size="10" font-weight="bold">
      ${value}
    </text>\n`;
  });

  svg += `  </svg>`;
  return svg;
}

/**
 * 在指定容器中渲染雷达图
 * @param {string} containerId - 容器元素 ID
 * @param {string} deptName - 科室名称
 * @param {Object} shapleyValues - Shapley 值字典
 */
function renderRadarChart(containerId, deptName, shapleyValues) {
  const container = document.getElementById(containerId);
  if (!container) return;

  const values = Object.values(shapleyValues);
  const maxValue = Math.max(...values, 0.001);

  container.innerHTML = drawRadarChart(deptName, shapleyValues, maxValue);
}

// 导出给全局使用
window.renderRadarChart = renderRadarChart;
window.drawRadarChart = drawRadarChart;
window.FACTOR_LABELS_CN = FACTOR_LABELS_CN;
window.FACTOR_COLORS = FACTOR_COLORS;