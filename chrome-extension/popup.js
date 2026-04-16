(function () {
  'use strict';

  const $ = (id) => document.getElementById(id);

  let isCollecting = false;
  let isLoggedIn = false;

  function loadSettings() {
    chrome.storage.local.get(['backendUrl', 'sourceType', 'authToken', 'username'], (result) => {
      $('backendUrl').value = result.backendUrl || 'http://localhost:8000';
      $('sourceType').value = result.sourceType || 'recommend';

      if (result.authToken) {
        isLoggedIn = true;
        $('loginForm').classList.add('hidden');
        $('userInfo').classList.remove('hidden');
        $('displayName').textContent = result.username || '已登录';
        checkConnection();
      } else {
        isLoggedIn = false;
        $('loginForm').classList.remove('hidden');
        $('userInfo').classList.add('hidden');
        $('connectionStatus').className = 'status-dot disconnected';
      }
    });
  }

  function checkConnection() {
    const baseUrl = $('backendUrl').value.replace(/\/+$/, '');
    fetch(baseUrl + '/api/settings', {
      method: 'GET',
      headers: { 'Content-Type': 'application/json' }
    })
      .then(res => {
        if (res.ok) {
          $('connectionStatus').className = 'status-dot connected';
        } else {
          $('connectionStatus').className = 'status-dot disconnected';
        }
      })
      .catch(() => {
        $('connectionStatus').className = 'status-dot disconnected';
      });
  }

  function updateStatusDisplay(statusState) {
    if (!statusState) return;

    isCollecting = statusState.isCollecting;

    const collectStatusEl = $('collectStatus');
    if (isCollecting) {
      collectStatusEl.textContent = '采集中';
      collectStatusEl.className = 'status-value collecting';
      $('toggleCollectBtn').textContent = '停止采集';
      $('toggleCollectBtn').className = 'btn btn-danger btn-full';
    } else {
      collectStatusEl.textContent = '已停止';
      collectStatusEl.className = 'status-value stopped';
      $('toggleCollectBtn').textContent = '开始采集';
      $('toggleCollectBtn').className = 'btn btn-primary btn-full';
    }

    $('currentJob').textContent = statusState.jobName || '未选择';
    $('collectedCount').textContent = statusState.stats?.totalCollected || 0;
    $('sentCount').textContent = statusState.stats?.totalSent || 0;
    $('bufferCount').textContent = statusState.bufferedCount || 0;
    $('errorCount').textContent = statusState.stats?.totalErrors || 0;
    $('todayCollected').textContent = statusState.stats?.todayCollected || 0;
    $('todaySent').textContent = statusState.stats?.todaySent || 0;
    $('todayGreetings').textContent = statusState.stats?.todayGreetings || 0;
  }

  function fetchStatus() {
    chrome.runtime.sendMessage({ action: 'get_status' }, (response) => {
      if (response && response.success) {
        updateStatusDisplay(response.state);
      }
    });
  }

  function fetchJobs() {
    chrome.storage.local.get(['lastJobs'], (result) => {
      const jobs = result.lastJobs || [];
      const select = $('jobSelect');
      select.innerHTML = '<option value="">-- 选择岗位 --</option>';
      jobs.forEach(job => {
        const option = document.createElement('option');
        option.value = job.jobId || job.id || '';
        option.textContent = job.jobName || job.name || '未命名岗位';
        select.appendChild(option);
      });
    });
  }

  function startCollection() {
    const jobId = $('jobSelect').value;
    const jobName = $('jobSelect').selectedOptions[0]?.textContent || '';
    const sourceType = $('sourceType').value;

    if (!jobId) {
      alert('请先选择一个岗位');
      return;
    }

    chrome.runtime.sendMessage({
      action: 'start_collection',
      jobId: jobId,
      jobName: jobName,
      sourceType: sourceType
    }, (response) => {
      if (response && response.success) {
        updateStatusDisplay(response.state);
        chrome.storage.local.set({ sourceType: sourceType });
      }
    });
  }

  function stopCollection() {
    chrome.runtime.sendMessage({ action: 'stop_collection' }, (response) => {
      if (response && response.success) {
        updateStatusDisplay(response.state);
      }
    });
  }

  function login() {
    const username = $('username').value.trim();
    const password = $('password').value.trim();
    const baseUrl = $('backendUrl').value.replace(/\/+$/, '');

    if (!username || !password) {
      alert('请输入用户名和密码');
      return;
    }

    const loginBtn = $('loginBtn');
    loginBtn.disabled = true;
    loginBtn.textContent = '登录中...';

    fetch(baseUrl + '/auth/login', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ username, password })
    })
      .then(res => {
        if (!res.ok) throw new Error('登录失败');
        return res.json();
      })
      .then(data => {
        const token = data.token || data.access_token || '';
        chrome.storage.local.set({
          authToken: token,
          username: username
        }, () => {
          isLoggedIn = true;
          $('loginForm').classList.add('hidden');
          $('userInfo').classList.remove('hidden');
          $('displayName').textContent = username;
          $('connectionStatus').className = 'status-dot connected';
          loginBtn.disabled = false;
          loginBtn.textContent = '登录';
        });
      })
      .catch(err => {
        alert('登录失败: ' + err.message);
        loginBtn.disabled = false;
        loginBtn.textContent = '登录';
      });
  }

  function logout() {
    chrome.storage.local.remove(['authToken', 'username'], () => {
      isLoggedIn = false;
      $('loginForm').classList.remove('hidden');
      $('userInfo').classList.add('hidden');
      $('username').value = '';
      $('password').value = '';
      $('connectionStatus').className = 'status-dot disconnected';
    });
  }

  function saveBackendUrl() {
    const url = $('backendUrl').value.trim();
    if (!url) {
      alert('请输入后端地址');
      return;
    }
    chrome.storage.local.set({ backendUrl: url }, () => {
      checkConnection();
    });
  }

  // Event listeners
  $('saveBackendBtn').addEventListener('click', saveBackendUrl);
  $('loginBtn').addEventListener('click', login);
  $('logoutBtn').addEventListener('click', logout);
  $('toggleCollectBtn').addEventListener('click', () => {
    if (isCollecting) {
      stopCollection();
    } else {
      startCollection();
    }
  });
  $('backendUrl').addEventListener('change', saveBackendUrl);
  $('password').addEventListener('keypress', (e) => {
    if (e.key === 'Enter') login();
  });

  // Initialize
  loadSettings();
  fetchJobs();
  fetchStatus();

  // Refresh status every 3 seconds
  setInterval(fetchStatus, 3000);
})();
