/**
 * JobFilter - 51job 简历助手
 * 简历数据处理模块
 * 
 * 处理拦截到的简历 API 响应：解析、评分、发送
 */
(function () {
  'use strict';

  /**
   * 处理简历列表 API 响应
   * 解析简历数据 -> 本地评分 -> 发送给 background.js
   * 
   * @param {string} url - 请求 URL
   * @param {string} jsonText - API 响应 JSON 文本
   */
  function processResumeResponse(url, jsonText) {
    try {
      var json = JSON.parse(jsonText);
      if (!json || !json.data) return;

      // 使用 parser.js 中的解析函数提取简历信息
      var parsed = window.JFParser.parseResumeList(json);
      if (!parsed.resumes || parsed.resumes.length === 0) return;

      // 使用 scoring.js 中的评分引擎对每份简历进行 7 维评分
      var scorer = new window.JFScoringRules();
      var scoredResumes = parsed.resumes.map(function (resume) {
        var jobData = window.__jf_current_job || {}; // 当前选中的岗位数据
        var scoringResult = scorer.scoreResume(resume, jobData); // 计算评分
        var filterResult = scorer.checkMandatoryFilters(resume, window.__jf_mandatory_rules || {}); // 检查强制过滤条件

        return {
          resume: resume,           // 原始简历数据
          scoring: scoringResult,   // 评分结果（各维度分数 + 总分 + 评级）
          filterPassed: filterResult.passed,   // 是否通过强制过滤
          filterReason: filterResult.reason,   // 未通过的原因
          source: window.__jf_source_type || 'recommend', // 数据来源（推荐/搜索）
          jobId: window.__jf_job_id || '',      // 关联岗位 ID
          jobName: window.__jf_job_name || '',  // 关联岗位名称
          collectedAt: new Date().toISOString() // 采集时间
        };
      });

      // 发送处理后的简历数据到 background.js（后台服务）
      chrome.runtime.sendMessage({
        action: 'resume_data',
        data: scoredResumes,
        pageInfo: parsed.pageInfo,
        url: url
      }, function () {
        if (chrome.runtime.lastError) {
          console.warn('[JobFilter] 发送简历数据失败:', chrome.runtime.lastError.message);
        }
      });
    } catch (e) {
      console.error('[JobFilter] 处理简历响应出错:', e);
    }
  }

  /**
   * 处理岗位详情 API 响应
   * 
   * @param {string} url - 请求 URL
   * @param {string} jsonText - API 响应 JSON 文本
   */
  function processJobResponse(url, jsonText) {
    try {
      var json = JSON.parse(jsonText);
      var parsed = window.JFParser.parseJobList(json);
      if (parsed.jobs && parsed.jobs.length > 0) {
        chrome.runtime.sendMessage({
          action: 'job_data',
          data: parsed.jobs,
          url: url
        }, function () {
          if (chrome.runtime.lastError) {
            console.warn('[JobFilter] 发送岗位数据失败:', chrome.runtime.lastError.message);
          }
        });
      }
    } catch (e) {
      console.error('[JobFilter] 处理岗位响应出错:', e);
    }
  }

  // 导出到全局
  window.JFResumeHandler = {
    processResumeResponse: processResumeResponse,
    processJobResponse: processJobResponse
  };
})();
