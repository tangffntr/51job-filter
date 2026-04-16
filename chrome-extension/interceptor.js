/**
 * JobFilter - 51job 简历助手
 * 网络请求拦截模块
 * 
 * 拦截 Fetch API 和 XMLHttpRequest，捕获 51job 的简历/岗位 API 响应
 */
(function () {
  'use strict';

  /** 需要拦截的简历相关 API URL 关键字 */
  var RESUME_URL_PATTERNS = ['resumeRecommend/list', 'resumeSearch/list'];
  /** 需要拦截的岗位详情 API URL 关键字 */
  var JOB_URL_PATTERNS = ['mall-portal/job/opr/get_info'];

  /**
   * 判断 URL 是否匹配简历 API
   * @param {string} url - 请求 URL
   * @returns {boolean}
   */
  function shouldInterceptResume(url) {
    for (var i = 0; i < RESUME_URL_PATTERNS.length; i++) {
      if (url.indexOf(RESUME_URL_PATTERNS[i]) !== -1) return true;
    }
    return false;
  }

  /**
   * 判断 URL 是否匹配岗位详情 API
   * @param {string} url - 请求 URL
   * @returns {boolean}
   */
  function shouldInterceptJob(url) {
    for (var i = 0; i < JOB_URL_PATTERNS.length; i++) {
      if (url.indexOf(JOB_URL_PATTERNS[i]) !== -1) return true;
    }
    return false;
  }

  /**
   * 初始化网络请求拦截
   * @param {Function} onResumeResponse - 简历响应回调 (url, jsonText)
   * @param {Function} onJobResponse - 岗位响应回调 (url, jsonText)
   */
  function initInterceptors(onResumeResponse, onJobResponse) {
    interceptFetch(onResumeResponse, onJobResponse);
    interceptXHR(onResumeResponse, onJobResponse);
  }

  /**
   * 拦截 Fetch API
   */
  function interceptFetch(onResumeResponse, onJobResponse) {
    var originalFetch = window.fetch;
    window.fetch = function () {
      var args = Array.prototype.slice.call(arguments);
      var url = '';

      if (typeof args[0] === 'string') {
        url = args[0];
      } else if (args[0] instanceof Request) {
        url = args[0].url;
      }

      return originalFetch.apply(this, args).then(function (response) {
        if (shouldInterceptResume(url) || shouldInterceptJob(url)) {
          var clone = response.clone();
          clone.text().then(function (text) {
            if (shouldInterceptResume(url)) {
              onResumeResponse(url, text);
            } else if (shouldInterceptJob(url)) {
              onJobResponse(url, text);
            }
          }).catch(function () { });
        }
        return response;
      });
    };
  }

  /**
   * 拦截 XMLHttpRequest
   */
  function interceptXHR(onResumeResponse, onJobResponse) {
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
            if (shouldInterceptResume(url)) {
              onResumeResponse(url, responseText);
            } else if (shouldInterceptJob(url)) {
              onJobResponse(url, responseText);
            }
          } catch (e) {
            console.error('[JobFilter] XHR 拦截出错:', e);
          }
        }
        if (originalOnReadyStateChange) {
          return originalOnReadyStateChange.apply(this, arguments);
        }
      };

      return originalXHRSend.apply(this, arguments);
    };
  }

  // 导出到全局
  window.JFInterceptor = {
    init: initInterceptors,
    shouldInterceptResume: shouldInterceptResume,
    shouldInterceptJob: shouldInterceptJob
  };
})();
