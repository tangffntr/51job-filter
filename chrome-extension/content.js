(function () {
  'use strict';

  if (window.__jobfilter_loaded) return;
  window.__jobfilter_loaded = true;

  var MAX_BUFFER = 20;

  window.__jf_resume_buffer = [];
  window.__jf_collector_state = null;

  window.addEventListener('message', function (event) {
    if (event.source !== window) return;
    if (!event.data || event.data.source !== 'jf-inject') return;

    var type = event.data.type;
    var data = event.data.data;

    if (type === 'resume_response') {
      var jsonObj = (typeof data === 'string') ? JSON.parse(data) : data;

      if (window.__jf_collector_state && window.__jf_collector_state.active) {
        window.__jf_collector_state.onPageData(jsonObj);
      } else if (window.__jf_resume_buffer.length < MAX_BUFFER) {
        window.__jf_resume_buffer.push(jsonObj);
      }
    }

    if (type === 'job_response') {
      var jobObj = (typeof data === 'string') ? JSON.parse(data) : data;
      window.JFResumeHandler.processJobResponse(event.data.url, JSON.stringify(jobObj));
    }
  });

  // ============================================================
  // 二、初始化隔离世界拦截器（备用）
  // ============================================================

  window.JFInterceptor.init(
    window.JFResumeHandler.processResumeResponse,
    window.JFResumeHandler.processJobResponse
  );

  // ============================================================
  // 三、消息监听（接收来自 sidepanel / background 的指令）
  // ============================================================

  chrome.runtime.onMessage.addListener(function (message, sender, sendResponse) {

    if (message.action === 'set_config') {
      window.__jf_current_job = message.jobData || {};
      window.__jf_mandatory_rules = message.mandatoryRules || {};
      window.__jf_source_type = message.sourceType || 'recommend';
      window.__jf_job_id = message.jobId || '';
      window.__jf_job_name = message.jobName || '';
      sendResponse({ success: true });
    }

    if (message.action === 'collect_jobs') {
      window.JFJobCollector.collectJobs().then(function (result) {
        sendResponse({ success: true, result: result });
      }).catch(function (err) {
        sendResponse({ success: false, error: err.message });
      });
      return true;
    }

    if (message.action === 'collect_resumes') {
      window.JFResumeCollector.startCollection(
        message.jobId,
        message.jobName,
        message.jobData || {}
      ).then(function (result) {
        sendResponse({ success: true, result: result });
      }).catch(function (err) {
        sendResponse({ success: false, error: err.message });
      });
      return true;
    }

    if (message.action === 'get_buffer_info') {
      sendResponse({
        success: true,
        bufferSize: (window.__jf_resume_buffer || []).length,
        collectorActive: !!(window.__jf_collector_state && window.__jf_collector_state.active)
      });
    }

    if (message.action === 'execute_greeting') {
      if (window.JFGreetingExecutor) {
        window.JFGreetingExecutor.executeGreeting(message.data || {}).then(function (result) {
          sendResponse({ success: true, result: result });
        }).catch(function (err) {
          sendResponse({ success: false, error: err.message });
        });
        return true;
      } else {
        sendResponse({ success: false, error: 'JFGreetingExecutor not loaded' });
      }
    }

    return false;
  });

  console.log('[JobFilter] Content script loaded on', window.location.hostname);
})();
