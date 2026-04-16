(function () {
  'use strict';

  if (window.__jf_inject_loaded) return;
  window.__jf_inject_loaded = true;

  var RESUME_PATTERNS = ['resumeRecommend/list', 'resumeSearch/list'];
  var JOB_PATTERNS = ['mall-portal/job/opr/get_info'];

  function matchPatterns(url, patterns) {
    for (var i = 0; i < patterns.length; i++) {
      if (url.indexOf(patterns[i]) !== -1) return true;
    }
    return false;
  }

  function postToContentScript(type, url, data) {
    window.postMessage({
      source: 'jf-inject',
      type: type,
      url: url,
      data: data
    }, '*');
  }

  var _resumePending = false;

  // ---- 拦截 Fetch ----

  var originalFetch = window.fetch;
  window.fetch = function () {
    var args = Array.prototype.slice.call(arguments);
    var url = '';
    if (typeof args[0] === 'string') url = args[0];
    else if (args[0] && args[0] instanceof Request) url = args[0].url;

    var isResume = matchPatterns(url, RESUME_PATTERNS);
    var isJob = matchPatterns(url, JOB_PATTERNS);

    if (!isResume && !isJob) {
      return originalFetch.apply(this, args);
    }

    if (isResume && _resumePending) {
      return originalFetch.apply(this, args);
    }
    if (isResume) _resumePending = true;

    return originalFetch.apply(this, args).then(function (response) {
      var clone = response.clone();
      clone.text().then(function (text) {
        _resumePending = false;
        try {
          var json = JSON.parse(text);
          if (isResume) {
            postToContentScript('resume_response', url, json);
          } else if (isJob) {
            postToContentScript('job_response', url, json);
          }
        } catch (e) {}
      }).catch(function () {
        _resumePending = false;
      });
      return response;
    }, function (err) {
      _resumePending = false;
      throw err;
    });
  };

  // ---- 拦截 XHR ----

  var originalXHROpen = window.XMLHttpRequest.prototype.open;
  var originalXHRSend = window.XMLHttpRequest.prototype.send;

  window.XMLHttpRequest.prototype.open = function (method, url) {
    this._jf_url = url;
    return originalXHROpen.apply(this, arguments);
  };

  window.XMLHttpRequest.prototype.send = function () {
    var xhr = this;
    var url = xhr._jf_url || '';

    var originalOnReadyStateChange = xhr.onreadystatechange;
    xhr.onreadystatechange = function () {
      if (xhr.readyState === 4 && xhr.status === 200) {
        try {
          var responseText = xhr.responseText;
          if (matchPatterns(url, RESUME_PATTERNS)) {
            postToContentScript('resume_response', url, responseText);
          } else if (matchPatterns(url, JOB_PATTERNS)) {
            postToContentScript('job_response', url, responseText);
          }
        } catch (e) {}
      }
      if (originalOnReadyStateChange) {
        return originalOnReadyStateChange.apply(this, arguments);
      }
    };

    return originalXHRSend.apply(this, arguments);
  };

  console.log('[JobFilter inject] 主世界拦截器已加载');
})();
