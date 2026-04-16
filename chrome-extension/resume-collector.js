/**
 * JobFilter - 51job 简历助手
 * 推荐简历采集模块
 *
 * 流程：
 *   1. 诊断页面结构，尝试多种选择器找到岗位选项卡
 *   2. 等待岗位选项卡渲染完成（轮询 + MutationObserver）
 *   3. 找到匹配的岗位选项卡并点击
 *   4. 等待点击后的 API 响应（通过 inject.js 拦截 → postMessage → content.js 转发）
 *   5. 消费首屏数据
 *   6. 滚动翻页采集后续数据直到最后一页
 */
(function () {
  'use strict';

  var SCROLL_DELAY = 2000;
  var PAGE_TIMEOUT = 15000;
  var MAX_EMPTY_SCROLLS = 5;
  var JOB_TAB_POLL_INTERVAL = 500;
  var JOB_TAB_POLL_TIMEOUT = 15000;
  var FIRST_DATA_TIMEOUT = 20000;

  var JOB_TAB_SELECTORS = [
    '.job-name',
    '[class*="job-name"]',
    '.job-item',
    '.job-tab',
    '.job-item-name',
    '.recommend-job-item',
    '[class*="jobName"]',
    '[class*="job_name"]'
  ];

  function diagnosePageStructure() {
    console.log('[JobFilter Collector] === 页面诊断 ===');
    console.log('[JobFilter Collector] URL:', window.location.href);
    console.log('[JobFilter Collector] title:', document.title);

    for (var s = 0; s < JOB_TAB_SELECTORS.length; s++) {
      var sel = JOB_TAB_SELECTORS[s];
      var els = document.querySelectorAll(sel);
      console.log('[JobFilter Collector] 选择器 "' + sel + '":', els.length, '个元素',
        els.length > 0 ? Array.prototype.map.call(els, function (e) { return '"' + (e.textContent || '').trim().substring(0, 30) + '"'; }).join(', ') : '');
    }

    var allJobLike = document.querySelectorAll('[class*="job"]');
    console.log('[JobFilter Collector] 所有含"job"的元素 (共' + allJobLike.length + '个):');
    var seen = {};
    for (var j = 0; j < allJobLike.length; j++) {
      var el = allJobLike[j];
      var cls = el.className || '';
      if (typeof cls === 'object') cls = cls.baseVal || '';
      var tag = el.tagName;
      var key = tag + '.' + cls;
      if (!seen[key]) {
        seen[key] = true;
        console.log('[JobFilter Collector]   <' + tag + ' class="' + cls + '"> => "' + (el.textContent || '').trim().substring(0, 40) + '"');
      }
    }

    console.log('[JobFilter Collector] === 诊断结束 ===');
  }

  function findJobTabElements() {
    for (var s = 0; s < JOB_TAB_SELECTORS.length; s++) {
      var els = document.querySelectorAll(JOB_TAB_SELECTORS[s]);
      if (els && els.length > 0) {
        return { elements: els, selector: JOB_TAB_SELECTORS[s] };
      }
    }
    return null;
  }

  function waitForJobTabs(timeout) {
    return new Promise(function (resolve, reject) {
      var elapsed = 0;

      function poll() {
        var result = findJobTabElements();
        if (result) {
          resolve(result);
          return;
        }
        elapsed += JOB_TAB_POLL_INTERVAL;
        if (elapsed >= timeout) {
          diagnosePageStructure();
          reject(new Error('等待岗位选项卡超时（' + (timeout / 1000) + '秒），已输出页面诊断信息到控制台'));
          return;
        }
        setTimeout(poll, JOB_TAB_POLL_INTERVAL);
      }

      poll();
    });
  }

  function findJobElement(jobElements, jobName) {
    var target = null;
    var matchType = '';

    for (var i = 0; i < jobElements.length; i++) {
      var text = (jobElements[i].textContent || '').trim();
      if (text === jobName) {
        target = jobElements[i];
        matchType = 'exact';
        break;
      }
    }

    if (!target) {
      for (var j = 0; j < jobElements.length; j++) {
        var t = (jobElements[j].textContent || '').trim();
        if (t.indexOf(jobName) !== -1 || jobName.indexOf(t) !== -1) {
          target = jobElements[j];
          matchType = 'contains';
          break;
        }
      }
    }

    return { target: target, matchType: matchType };
  }

  function startCollection(jobId, jobName, jobData) {
    return new Promise(function (resolve, reject) {
      console.log('[JobFilter Collector] 开始采集, jobId:', jobId, ', jobName:', jobName);

      var authMatch = document.cookie.match(/(^| )Authorization=([^;]+)/);
      if (!authMatch || !authMatch[2]) {
        reject(new Error('未找到认证信息，请先登录 51job'));
        return;
      }
      if (!jobId) {
        reject(new Error('请先选择岗位'));
        return;
      }

      window.__jf_current_job = jobData || {};
      window.__jf_job_id = jobId;
      window.__jf_job_name = jobName;
      window.__jf_source_type = 'recommend';

      var collectedResumes = [];
      var currentPage = 0;
      var totalPages = 9999;
      var emptyScrollCount = 0;
      var pageTimer = null;
      var firstDataTimer = null;
      var finished = false;

      function finish(err) {
        if (finished) return;
        finished = true;

        if (pageTimer) clearTimeout(pageTimer);
        if (firstDataTimer) clearTimeout(firstDataTimer);
        window.__jf_collector_state = null;

        if (err) {
          console.error('[JobFilter Collector] 采集失败:', err);
          reject(err);
        } else {
          var result = {
            total_collected: collectedResumes.length,
            total_pages: currentPage,
            collection_time: new Date().toLocaleString('zh-CN'),
            resumes: collectedResumes
          };
          console.log('[JobFilter Collector] 采集完成:', result.total_collected, '份简历,', result.total_pages, '页');
          resolve(result);
        }
      }

      function onPageData(json) {
        if (finished) return;
        if (pageTimer) clearTimeout(pageTimer);
        if (firstDataTimer) clearTimeout(firstDataTimer);

        try {
          if (!json || !json.data || (json.code !== '0' && json.code !== 0)) {
            console.warn('[JobFilter Collector] 响应异常, code:', json ? json.code : 'null');
            emptyScrollCount++;
            if (emptyScrollCount >= MAX_EMPTY_SCROLLS) {
              finish(new Error('连续 ' + MAX_EMPTY_SCROLLS + ' 次未获取到有效数据，已停止'));
            } else {
              scheduleNextScroll();
            }
            return;
          }

          var ld = json.data || {};
          var list = ld.list || [];
          totalPages = ld.totalPages || ld.totalPage || 9999;
          currentPage = ld.pageNo || (currentPage + 1);
          emptyScrollCount = 0;

          console.log('[JobFilter Collector] 第', currentPage, '/', totalPages, '页,', list.length, '条简历');

          for (var i = 0; i < list.length; i++) {
            collectedResumes.push(list[i]);
          }

          if (currentPage >= totalPages) {
            finish();
            return;
          }

          scheduleNextScroll();
        } catch (e) {
          console.error('[JobFilter Collector] 处理页面数据出错:', e);
          emptyScrollCount++;
          if (emptyScrollCount >= MAX_EMPTY_SCROLLS) {
            finish(e);
          } else {
            scheduleNextScroll();
          }
        }
      }

      function scheduleNextScroll() {
        if (finished) return;
        setTimeout(doScroll, SCROLL_DELAY);
      }

      function doScroll() {
        if (finished) return;

        var mainContainer = document.querySelector('.main_container');
        if (mainContainer) {
          mainContainer.scrollTop = mainContainer.scrollHeight;
          console.log('[JobFilter Collector] 已滚动 .main_container 到底部');
        } else {
          window.scrollTo(0, document.body.scrollHeight);
          console.log('[JobFilter Collector] 已滚动页面到底部');
        }

        pageTimer = setTimeout(function () {
          if (finished) return;
          emptyScrollCount++;
          console.warn('[JobFilter Collector] 滚动后未收到新数据 (', emptyScrollCount, '/', MAX_EMPTY_SCROLLS, ')');
          if (emptyScrollCount >= MAX_EMPTY_SCROLLS) {
            finish();
          } else {
            scheduleNextScroll();
          }
        }, PAGE_TIMEOUT);
      }

      function registerCollector() {
        window.__jf_collector_state = {
          active: true,
          jobId: jobId,
          jobName: jobName,
          jobData: jobData,
          onPageData: onPageData
        };
      }

      function consumeBuffer() {
        var buffer = window.__jf_resume_buffer || [];
        window.__jf_resume_buffer = [];
        if (buffer.length > 0) {
          console.log('[JobFilter Collector] 消费缓冲区数据:', buffer.length, '条');
          for (var i = 0; i < buffer.length; i++) {
            onPageData(buffer[i]);
          }
          return true;
        }
        return false;
      }

      // Step 1: 等待岗位选项卡出现（尝试多种选择器）
      waitForJobTabs(JOB_TAB_POLL_TIMEOUT).then(function (result) {
        var jobElements = result.elements;
        console.log('[JobFilter Collector] 找到', jobElements.length, '个岗位选项卡 (选择器:', result.selector, ')');

        var available = Array.prototype.map.call(jobElements, function (e) { return (e.textContent || '').trim(); });
        console.log('[JobFilter Collector] 页面上的岗位:', JSON.stringify(available));
        console.log('[JobFilter Collector] 目标岗位:', jobName);

        // Step 2: 查找匹配的岗位
        var match = findJobElement(jobElements, jobName);
        if (!match.target) {
          finish(new Error('未找到匹配的岗位 "' + jobName + '"，页面上有: ' + available.join(', ')));
          return;
        }

        console.log('[JobFilter Collector] 匹配岗位:', match.target.textContent.trim(), '(' + match.matchType + ' match)');

        // Step 3: 先注册 collector（确保点击触发的 API 响应能被捕获）
        registerCollector();

        // 消费缓冲区（页面加载时默认岗位的数据）
        consumeBuffer();

        // Step 4: 点击目标岗位选项卡
        match.target.click();
        console.log('[JobFilter Collector] 已点击岗位选项卡，等待 API 响应...');

        // Step 5: 等待点击后的首屏数据
        if (!finished && collectedResumes.length === 0) {
          firstDataTimer = setTimeout(function () {
            if (finished) return;
            console.log('[JobFilter Collector] 等待首屏数据超时，尝试滚动触发加载');
            doScroll();
          }, FIRST_DATA_TIMEOUT);
        }

      }).catch(function (err) {
        console.warn('[JobFilter Collector]', err.message);
        console.log('[JobFilter Collector] 尝试直接消费缓冲区数据...');

        registerCollector();
        consumeBuffer();

        if (!finished && collectedResumes.length === 0) {
          firstDataTimer = setTimeout(function () {
            if (finished) return;
            finish(new Error('未获取到任何简历数据'));
          }, FIRST_DATA_TIMEOUT);
        }
      });

    });
  }

  window.JFResumeCollector = {
    collectResumesViaScroll: startCollection,
    startCollection: startCollection
  };
})();
