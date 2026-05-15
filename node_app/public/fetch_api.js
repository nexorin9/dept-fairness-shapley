/**
 * API 调用模块
 */

const API_BASE = window.location.port === '3001'
  ? `http://localhost:3001`
  : '';

/**
 * 获取单科室 Shapley 分析数据
 * @param {string} deptName - 科室名称（URL 编码）
 * @returns {Promise<Object>} 分析结果
 */
async function fetchDeptData(deptName) {
  const encoded = encodeURIComponent(deptName);
  const response = await fetch(`${API_BASE}/api/dept?name=${encoded}`);
  if (!response.ok) {
    throw new Error(`API 错误: ${response.status}`);
  }
  return response.json();
}

/**
 * 获取多科室对比数据
 * @param {Array<string>} depts - 科室名称数组
 * @returns {Promise<Object>} 对比结果
 */
async function fetchCompareData(depts) {
  const deptsParam = depts.map(d => encodeURIComponent(d)).join(',');
  const response = await fetch(`${API_BASE}/api/compare?depts=${deptsParam}`);
  if (!response.ok) {
    throw new Error(`API 错误: ${response.status}`);
  }
  return response.json();
}

/**
 * 获取健康检查状态
 * @returns {Promise<Object>} 健康状态
 */
async function fetchHealth() {
  const response = await fetch(`${API_BASE}/api/health`);
  if (!response.ok) {
    throw new Error(`API 错误: ${response.status}`);
  }
  return response.json();
}

/**
 * 通用请求封装（带错误处理）
 */
async function apiRequest(url) {
  try {
    const response = await fetch(url);
    if (!response.ok) {
      const errorData = await response.json().catch(() => ({}));
      throw new Error(errorData.error || `请求失败: ${response.status}`);
    }
    return await response.json();
  } catch (error) {
    console.error('API 请求失败:', error);
    throw error;
  }
}

// 导出给全局使用
window.fetchDeptData = fetchDeptData;
window.fetchCompareData = fetchCompareData;
window.fetchHealth = fetchHealth;
window.apiRequest = apiRequest;