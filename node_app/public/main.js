/**
 * 主入口模块 - 页面初始化和数据加载
 */

// 默认科室列表（用于下拉框和对比）
const DEFAULT_DEPTS = ['急诊科', '骨科', '心内科', '神经内科', '呼吸内科', '消化内科'];

// 全局状态
let currentDept = '急诊科';
let currentData = null;
let compareMode = false;
let compareDepts = ['急诊科', '骨科'];

/**
 * 页面初始化
 */
async function initPage() {
  // 检查 URL 参数
  const urlParams = new URLSearchParams(window.location.search);
  const deptParam = urlParams.get('dept');
  const compareParam = urlParams.get('compare');

  if (deptParam) {
    currentDept = decodeURIComponent(deptParam);
  }

  if (compareParam) {
    compareMode = true;
    compareDepts = compareParam.split(',').map(d => decodeURIComponent(d));
  }

  // 渲染控件
  renderControls();

  // 加载数据
  await loadData();

  // 设置定时刷新（每 30 秒）
  setInterval(refreshData, 30000);
}

/**
 * 渲染控件（选择框、按钮等）
 */
function renderControls() {
  const controlsEl = document.getElementById('controls');
  if (!controlsEl) return;

  // 模式切换
  const modeToggle = compareMode ? 'checked' : '';

  controlsEl.innerHTML = `
    <div class="control-group">
      <label>模式:</label>
      <select id="mode-select" onchange="toggleMode(this.value)">
        <option value="single" ${!compareMode ? 'selected' : ''}>单科室分析</option>
        <option value="compare" ${compareMode ? 'selected' : ''}>多科室对比</option>
      </select>
    </div>

    <div class="control-group" id="dept-select-group">
      <label>科室:</label>
      <select id="dept-select" onchange="selectDept(this.value)">
        ${DEFAULT_DEPTS.map(d =>
          `<option value="${d}" ${d === currentDept ? 'selected' : ''}>${d}</option>`
        ).join('')}
      </select>
    </div>

    <div class="control-group" id="compare-selects-group" style="display: ${compareMode ? 'flex' : 'none'}">
      <label>对比科室:</label>
      <select id="compare-dept-1" onchange="updateCompareDepts()">
        ${DEFAULT_DEPTS.map(d =>
          `<option value="${d}" ${d === compareDepts[0] ? 'selected' : ''}>${d}</option>`
        ).join('')}
      </select>
      <span style="color: #888;">vs</span>
      <select id="compare-dept-2" onchange="updateCompareDepts()">
        ${DEFAULT_DEPTS.map(d =>
          `<option value="${d}" ${d === compareDepts[1] ? 'selected' : ''}>${d}</option>`
        ).join('')}
      </select>
    </div>

    <button class="primary" onclick="refreshData()">刷新</button>
  `;
}

/**
 * 切换模式
 */
function toggleMode(mode) {
  compareMode = mode === 'compare';
  renderControls();
  loadData();
}

/**
 * 选择科室
 */
function selectDept(dept) {
  currentDept = dept;
  loadData();
}

/**
 * 更新对比科室列表
 */
function updateCompareDepts() {
  const dept1 = document.getElementById('compare-dept-1')?.value;
  const dept2 = document.getElementById('compare-dept-2')?.value;
  if (dept1 && dept2) {
    compareDepts = [dept1, dept2];
    loadData();
  }
}

/**
 * 加载数据
 */
async function loadData() {
  showLoading(true);

  try {
    if (compareMode) {
      await loadCompareData();
    } else {
      await loadSingleDeptData();
    }
  } catch (error) {
    showError(error.message);
  } finally {
    showLoading(false);
  }
}

/**
 * 加载单科室数据
 */
async function loadSingleDeptData() {
  const data = await fetchDeptData(currentDept);
  currentData = data;

  // 更新页面标题
  updateHeader(currentDept, false);

  // 渲染雷达图
  window.renderRadarChart('radar-container', currentDept, data.shapley_values);

  // 渲染因子贡献条形图
  window.renderBarChart('bar-chart-container', data.shapley_values, data.contributions);

  // 渲染统计卡片
  window.renderDeptDetailTable('stats-container', data);

  // 隐藏对比区域
  document.getElementById('comparison-section').style.display = 'none';
  document.getElementById('single-dept-section').style.display = 'block';
}

/**
 * 加载多科室对比数据
 */
async function loadCompareData() {
  const data = await fetchCompareData(compareDepts);
  currentData = data;

  // 更新页面标题
  updateHeader(compareDepts.join(' vs '), true);

  // 渲染对比条形图
  window.renderComparisonBars('bar-chart-container', compareDepts, data.results);

  // 渲染对比表格
  window.renderComparisonTable('comparison-table-container', compareDepts, data.results);

  // 为第一个科室渲染雷达图
  const firstDept = compareDepts[0];
  if (data.results[firstDept]) {
    window.renderRadarChart('radar-container', firstDept, data.results[firstDept].shapley_values);
  }

  // 显示对比区域
  document.getElementById('comparison-section').style.display = 'block';
  document.getElementById('single-dept-section').style.display = 'none';
}

/**
 * 更新页面头部
 */
function updateHeader(title, isCompare) {
  const headerEl = document.getElementById('header');
  if (!headerEl) return;

  headerEl.innerHTML = `
    <h1>${isCompare ? '多科室横向对比' : '科室绩效公平感分析'}</h1>
    <p>${title} - Shapley 值因子贡献分析 | 每30秒自动刷新</p>
  `;
}

/**
 * 显示/隐藏加载状态
 */
function showLoading(show) {
  const loadingEl = document.getElementById('loading');
  if (loadingEl) {
    loadingEl.style.display = show ? 'flex' : 'none';
  }
}

/**
 * 显示错误信息
 */
function showError(message) {
  const mainEl = document.getElementById('main-content');
  if (!mainEl) return;

  mainEl.innerHTML = `
    <div class="error-message">
      <h3>加载失败</h3>
      <p>${message}</p>
      <p style="font-size: 0.85rem; margin-top: 10px; color: #a0a0a0;">
        请确保 API 服务已启动：node dist/api/server.js
      </p>
    </div>
  `;
}

/**
 * 刷新数据
 */
async function refreshData() {
  await loadData();
}

// 页面加载完成后初始化
document.addEventListener('DOMContentLoaded', initPage);

// 导出给全局使用
window.toggleMode = toggleMode;
window.selectDept = selectDept;
window.updateCompareDepts = updateCompareDepts;
window.refreshData = refreshData;