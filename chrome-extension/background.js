const state = {
  isCollecting: false,
  jobId: '',
  jobName: '',
  sourceType: 'recommend',
  resumeBuffer: [],
  stats: {
    totalCollected: 0,
    totalSent: 0,
    totalErrors: 0,
    todayCollected: 0,
    todaySent: 0,
    todayGreetings: 0,
    lastResetDate: new Date().toDateString()
  },
  greeting: {
    running: false,
    total: 0,
    done: 0,
    success: 0,
    failed: 0
  },
  sendTimer: null,
  sendInterval: 5000,
  maxBufferSize: 20
};

function resetDailyStats() {
  const today = new Date().toDateString();
  if (state.stats.lastResetDate !== today) {
    state.stats.todayCollected = 0;
    state.stats.todaySent = 0;
    state.stats.todayGreetings = 0;
    state.stats.lastResetDate = today;
    saveState();
  }
}

function saveState() {
  chrome.storage.local.set({
    extState: {
      isCollecting: state.isCollecting,
      jobId: state.jobId,
      jobName: state.jobName,
      sourceType: state.sourceType,
      stats: state.stats,
      greeting: state.greeting
    }
  });
}

function loadState() {
  return new Promise((resolve) => {
    chrome.storage.local.get(['extState'], (result) => {
      if (result.extState) {
        Object.assign(state, result.extState);
      }
      resetDailyStats();
      resolve();
    });
  });
}

function updateBadge() {
  const count = state.resumeBuffer.length;
  if (count > 0) {
    chrome.action.setBadgeText({ text: String(count) });
    chrome.action.setBadgeBackgroundColor({ color: '#4CAF50' });
  } else if (state.isCollecting) {
    chrome.action.setBadgeText({ text: 'ON' });
    chrome.action.setBadgeBackgroundColor({ color: '#2196F3' });
  } else {
    chrome.action.setBadgeText({ text: '' });
  }
}

async function sendBufferToBackend() {
  if (state.resumeBuffer.length === 0) return;

  const batch = state.resumeBuffer.splice(0, state.maxBufferSize);
  const resumes = batch.map(item => item.resume);

  try {
    const tokenResult = await chrome.storage.local.get(['authToken', 'backendUrl']);
    const baseUrl = (tokenResult.backendUrl || 'http://localhost:8000').replace(/\/+$/, '');

    const response = await fetch(baseUrl + '/api/resumes/batch', {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
        ...(tokenResult.authToken ? { 'Authorization': 'Bearer ' + tokenResult.authToken } : {})
      },
      body: JSON.stringify({
        resumes: resumes,
        jobId: state.jobId,
        jobName: state.jobName,
        source: state.sourceType,
        timestamp: new Date().toISOString()
      })
    });

    if (response.ok) {
      state.stats.totalSent += batch.length;
      state.stats.todaySent += batch.length;
    } else {
      state.resumeBuffer.push(...batch);
      state.stats.totalErrors++;
    }
  } catch (e) {
    state.resumeBuffer.push(...batch);
    state.stats.totalErrors++;
  }

  saveState();
  updateBadge();
}

function startSendTimer() {
  stopSendTimer();
  state.sendTimer = setInterval(() => {
    sendBufferToBackend();
  }, state.sendInterval);
}

function stopSendTimer() {
  if (state.sendTimer) {
    clearInterval(state.sendTimer);
    state.sendTimer = null;
  }
}

function broadcastConfigToTabs() {
  chrome.tabs.query({ url: ['https://*.51job.com/*'] }, (tabs) => {
    tabs.forEach(tab => {
      chrome.tabs.sendMessage(tab.id, {
        action: 'set_config',
        jobData: {},
        mandatoryRules: {},
        sourceType: state.sourceType,
        jobId: state.jobId,
        jobName: state.jobName
      }).catch(() => { });
    });
  });
}

chrome.runtime.onInstalled.addListener(() => {
  chrome.storage.local.set({
    backendUrl: 'http://localhost:8000',
    sourceType: 'recommend'
  });
  chrome.sidePanel.setOptions({
    enabled: true,
    path: 'sidepanel.html'
  });
});

chrome.runtime.onMessage.addListener((message, sender, sendResponse) => {
  switch (message.action) {
    case 'start_collection':
      state.isCollecting = true;
      state.jobId = message.jobId || '';
      state.jobName = message.jobName || '';
      state.sourceType = message.sourceType || 'recommend';
      state.resumeBuffer = [];
      saveState();
      updateBadge();
      startSendTimer();
      broadcastConfigToTabs();
      sendResponse({ success: true, state: getStateSnapshot() });
      break;

    case 'stop_collection':
      state.isCollecting = false;
      stopSendTimer();
      sendBufferToBackend().then(() => {
        saveState();
        updateBadge();
        sendResponse({ success: true, state: getStateSnapshot() });
      });
      return true;

    case 'get_status':
      sendResponse({ success: true, state: getStateSnapshot() });
      break;

    case 'resume_data':
      if (state.isCollecting && message.data && message.data.length > 0) {
        state.resumeBuffer.push(...message.data);
        state.stats.totalCollected += message.data.length;
        state.stats.todayCollected += message.data.length;
        saveState();
        updateBadge();

        if (state.resumeBuffer.length >= state.maxBufferSize) {
          sendBufferToBackend();
        }
      }
      sendResponse({ success: true, buffered: state.resumeBuffer.length });
      break;

    case 'job_data':
      if (message.data && message.data.length > 0) {
        chrome.storage.local.set({ lastJobs: message.data });
      }
      sendResponse({ success: true });
      break;

    case 'set_backend_url':
      chrome.storage.local.set({ backendUrl: message.url });
      sendResponse({ success: true });
      break;

    case 'get_settings':
      chrome.storage.local.get(['backendUrl', 'sourceType', 'authToken', 'username'], (result) => {
        sendResponse({
          success: true,
          settings: {
            backendUrl: result.backendUrl || 'http://localhost:8000',
            sourceType: result.sourceType || 'recommend',
            isLoggedIn: !!result.authToken,
            username: result.username || ''
          }
        });
      });
      return true;

    case 'start_greeting':
      if (state.greeting.running) {
        sendResponse({ success: false, error: '已在运行中' });
        return false;
      }
      state.greeting.running = true;
      state.greeting.total = 0;
      state.greeting.done = 0;
      state.greeting.success = 0;
      state.greeting.failed = 0;
      saveState();
      runGreetingLoop();
      sendResponse({ success: true, greeting: { ...state.greeting } });
      break;

    case 'stop_greeting':
      state.greeting.running = false;
      saveState();
      sendResponse({ success: true, greeting: { ...state.greeting } });
      break;

    case 'greeting_status':
      sendResponse({ success: true, greeting: { ...state.greeting } });
      break;

    default:
      sendResponse({ success: false, error: 'Unknown action' });
  }
  return false;
});

function getStateSnapshot() {
  return {
    isCollecting: state.isCollecting,
    jobId: state.jobId,
    jobName: state.jobName,
    sourceType: state.sourceType,
    bufferedCount: state.resumeBuffer.length,
    stats: { ...state.stats },
    greeting: { ...state.greeting }
  };
}

async function runGreetingLoop() {
  var baseUrl = await new Promise(function (resolve) {
    chrome.storage.local.get(['backendUrl'], function (r) {
      resolve((r.backendUrl || 'http://localhost:8000').replace(/\/+$/, ''));
    });
  });

  var SEARCH_URL = 'https://mall.51job.com/Revision/online/talent/search';

  function delay(ms) {
    return new Promise(function (r) { setTimeout(r, ms); });
  }

  function randomDelay() {
    return delay(2000 + Math.random() * 3000);
  }

  function waitForTabReady(tabId) {
    return new Promise(function (resolve) {
      var done = false;
      function onUpdated(updatedTabId, changeInfo) {
        if (updatedTabId === tabId && changeInfo.status === 'complete' && !done) {
          done = true;
          chrome.tabs.onUpdated.removeListener(onUpdated);
          setTimeout(resolve, 3000);
        }
      }
      chrome.tabs.onUpdated.addListener(onUpdated);
    });
  }

  function navigateToSearchPage(tabId) {
    return new Promise(function (resolve) {
      chrome.tabs.update(tabId, { url: SEARCH_URL }, function () {
        waitForTabReady(tabId).then(resolve);
      });
    });
  }

  var searchTab = null;

  while (state.greeting.running) {
    try {
      var tokenResult = await new Promise(function (resolve) {
        chrome.storage.local.get(['authToken'], function (r) { resolve(r); });
      });
      var authHeaders = { 'Content-Type': 'application/json' };
      if (tokenResult.authToken) {
        authHeaders['Authorization'] = 'Bearer ' + tokenResult.authToken;
      }

      var pendingRes = await fetch(baseUrl + '/api/greeting-queue/pending?limit=5', {
        headers: authHeaders
      });
      var pendingData = await pendingRes.json();
      var items = pendingData.data || [];

      if (items.length === 0) {
        state.greeting.running = false;
        saveState();
        break;
      }

      state.greeting.total = state.greeting.done + items.length;
      saveState();

      if (!searchTab) {
        searchTab = await new Promise(function (resolve) {
          chrome.tabs.query({ url: ['https://*.51job.com/*'] }, function (tabs) {
            if (tabs.length > 0) {
              resolve(tabs[0]);
            } else {
              chrome.tabs.create({ url: SEARCH_URL }, function (tab) {
                waitForTabReady(tab.id).then(function () { resolve(tab); });
              });
            }
          });
        });
      }

      for (var i = 0; i < items.length; i++) {
        if (!state.greeting.running) break;

        var item = items[i];
        try {
          await navigateToSearchPage(searchTab.id);

          await delay(1000);

          var result = await new Promise(function (resolve) {
            chrome.tabs.sendMessage(searchTab.id, {
              action: 'execute_greeting',
              data: { encrypt_user_id: item.encrypt_user_id, message: item.message }
            }, function (response) {
              if (chrome.runtime.lastError) {
                resolve({ success: false, error_msg: chrome.runtime.lastError.message });
              } else {
                resolve(response && response.result ? response.result : { success: false, error_msg: 'no response' });
              }
            });
          });

          await fetch(baseUrl + '/api/greeting-queue/report', {
            method: 'POST',
            headers: authHeaders,
            body: JSON.stringify({ id: item.id, success: result.success, error_msg: result.error_msg || '' })
          });

          if (result.success) {
            state.greeting.success++;
            state.stats.todayGreetings++;
          } else {
            state.greeting.failed++;
          }
        } catch (e) {
          try {
            await fetch(baseUrl + '/api/greeting-queue/report', {
              method: 'POST',
              headers: authHeaders,
              body: JSON.stringify({ id: item.id, success: false, error_msg: String(e) })
            });
          } catch (_) {}
          state.greeting.failed++;
        }

        state.greeting.done++;
        saveState();

        if (i < items.length - 1 && state.greeting.running) {
          await randomDelay();
        }
      }

      if (state.greeting.running) {
        await delay(2000);
      }
    } catch (e) {
      console.error('[JobFilter] Greeting loop error:', e);
      await delay(5000);
    }
  }

  state.greeting.running = false;
  saveState();
}

loadState().then(() => {
  updateBadge();
  if (state.isCollecting) {
    startSendTimer();
  }
});
