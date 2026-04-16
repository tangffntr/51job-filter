/**
 * JobFilter - 51job 简历助手
 * 岗位采集模块
 * 
 * 通过 API 直接采集已发布岗位列表和详情
 * Content Script 可以直接读取 document.cookie（非 HttpOnly）
 */
(function () {
  'use strict';

  // ---- 工具函数 ----

  /** 生成 GUID（用于请求追踪） */
  function generateGuid() {
    var chars = '0123456789abcdef';
    var result = '';
    for (var i = 0; i < 32; i++) {
      if (i === 8 || i === 12 || i === 16 || i === 20) result += '-';
      result += chars[Math.floor(Math.random() * 16)];
    }
    return result;
  }

  /** 生成指定长度的十六进制字符串 */
  function generateHex(len) {
    var chars = '0123456789abcdef';
    var r = '';
    for (var i = 0; i < len; i++) r += chars[Math.floor(Math.random() * 16)];
    return r;
  }

  /** 从 Cookie 中获取 Authorization token */
  function getAuthHeader() {
    var match = document.cookie.match(/(^| )Authorization=([^;]+)/);
    return match ? match[2] : '';
  }

  /** 构建 API 请求头 */
  function buildHeaders() {
    var h = {
      'Content-Type': 'application/json;charset=UTF-8',
      'Accept': 'application/json, text/plain, */*',
      'frompageUrl': 'https://mall.51job.com/Revision/online/job',
      'pageUrl': 'https://mall.51job.com/Revision/online/job-manage',
      'terminaltype': '10',
      'traceparent': '00-' + generateHex(32) + '-' + generateHex(16) + '-01',
      'tracestate': 'rum=v2&browser'
    };
    var auth = getAuthHeader();
    if (auth) h['Authorization'] = auth;
    return h;
  }

  /** 构建请求体中的 property 字段 */
  function buildProperty() {
    return JSON.stringify({
      partner: '', fromdomain: 'ehire_web', memType: '09',
      pageUrl: location.href, frompageUrl: 'https://mall.51job.com/Revision/online/job',
      ctmid: 9206804, hruId: '', userType: '0', isCustom: '',
      huihuaId: 'pc-' + Date.now(), isInitiative: '', terminalType: 0,
      guid: generateGuid()
    });
  }

  /** 封装 POST 请求 */
  function apiPost(url, body) {
    return fetch(url, {
      method: 'POST',
      headers: buildHeaders(),
      credentials: 'include',
      body: JSON.stringify(body)
    }).then(function (res) { return res.json(); });
  }

  // ---- 核心采集逻辑 ----

  /**
   * 第一步：获取所有已发布岗位的 jobid 列表（自动分页）
   */
  function fetchAllJobIds() {
    var allJobs = [];
    var pageIndex = 1;
    var totalPages = 1;

    function fetchPage() {
      return apiPost('https://mallapi.51job.com/mall-portal/jobj/list/get_published_list', {
        tab: 0, pageindex: pageIndex, pagesize: 50,
        jobsearch: '', filter_coid: '', filter_divid: '',
        userType: '0', webId: '16',
        statistic_map: '{"from_tab":"0"}',
        property: buildProperty(),
        fromPageUrl: 'https://mall.51job.com/Revision/online/job',
        pageUrl: 'https://mall.51job.com/Revision/online/job-manage',
        timestamp: Math.floor(Date.now() / 1000),
        _t: Math.floor(Date.now() / 1000)
      }).then(function (data) {
        if (data.code !== '0' && data.code !== 0) {
          throw new Error(data.msg || data.message || '获取岗位列表失败');
        }

        var ld = data.data || {};
        var list = ld.joblist || ld.list || [];
        var total = ld.totalcount || ld.totalCount || 0;
        totalPages = ld.totalPage || ld.totalPages || Math.ceil(total / 50) || 1;

        for (var i = 0; i < list.length; i++) {
          var item = list[i];
          allJobs.push({
            id: item.jobid || item.jobId || item.id || '',
            name: item.job_name || item.jobName || item.title || '未命名',
            coName: item.coName || item.co_name || item.companyName || ''
          });
        }

        if (pageIndex < totalPages) {
          pageIndex++;
          return new Promise(function (r) { setTimeout(r, 300); }).then(fetchPage);
        }
        return allJobs;
      });
    }
    return fetchPage();
  }

  /**
   * 第二步：遍历 jobid 列表，获取每个岗位的详细信息
   */
  function fetchAllJobDetails(jobList) {
    var collected = [];
    var successCount = 0;
    var failCount = 0;
    var index = 0;

    function fetchNext() {
      if (index >= jobList.length) {
        return {
          total_collected: collected.length,
          success_count: successCount, fail_count: failCount,
          collection_time: new Date().toLocaleString('zh-CN'),
          jobs: collected
        };
      }

      var job = jobList[index];
      if (!job.id) { failCount++; index++; return fetchNext(); }

      return apiPost('https://mallapi.51job.com/mall-portal/job/opr/get_info', {
        mark: 'EDIT', jobid: job.id, is_relation: '0',
        userType: '0', webId: '16',
        statistic_map: '{"from_tab":"0"}',
        property: buildProperty(),
        fromPageUrl: 'https://mall.51job.com/Revision/online/job',
        pageUrl: 'https://mall.51job.com/Revision/online/job-manage',
        timestamp: Math.floor(Date.now() / 1000),
        _t: Math.floor(Date.now() / 1000)
      }).then(function (data) {
        if (data.code === '0' || data.code === 0) {
          var parsed = window.JFParser.extractJobInfo(data);
          collected.push(parsed || data);
          successCount++;
        } else { failCount++; }
      }).catch(function () { failCount++; })
        .then(function () {
          index++;
          return new Promise(function (r) { setTimeout(r, 200); }).then(fetchNext);
        });
    }
    return fetchNext();
  }

  /**
   * 执行岗位采集
   * @returns {Promise<object>} 采集结果
   */
  function collectJobs() {
    return new Promise(function (resolve, reject) {
      var authMatch = document.cookie.match(/(^| )Authorization=([^;]+)/);
      if (!authMatch || !authMatch[2]) {
        reject(new Error('未找到认证信息，请先登录 51job'));
        return;
      }

      fetchAllJobIds().then(function (jobs) {
        return fetchAllJobDetails(jobs);
      }).then(resolve).catch(reject);
    });
  }

  // 导出
  window.JFJobCollector = {
    collectJobs: collectJobs
  };
})();
