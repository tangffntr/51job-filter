(function () {
  'use strict';

  const $ = (id) => document.getElementById(id);

  let isCollecting = false;
  let localJobs = [];
  let selectedJobId = '';

  function loadSettings() {
    chrome.storage.local.get(['backendUrl', 'sourceType', 'authToken', 'username'], (result) => {
      $('backendUrl').value = result.backendUrl || 'http://localhost:8000';
      $('sourceType').value = result.sourceType || 'recommend';

      if (result.authToken) {
        $('loginForm').classList.add('hidden');
        $('userInfo').classList.remove('hidden');
        $('displayName').textContent = result.username || '已登录';
        checkConnection();
      } else {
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
    } else {
      collectStatusEl.textContent = '已停止';
      collectStatusEl.className = 'status-value stopped';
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

  // ---- Job Management ----

  function loadJobs() {
    chrome.storage.local.get(['localJobs'], (result) => {
      localJobs = result.localJobs || [];
      renderJobList();
      updateJobSelect();
    });
  }

  function renderJobList() {
    const container = $('jobList');
    if (localJobs.length === 0) {
      container.innerHTML = '<div class="job-list-empty">暂无岗位，请先采集或添加</div>';
      return;
    }

    container.innerHTML = localJobs.map(job => `
      <div class="job-item ${job.id === selectedJobId ? 'selected' : ''}" data-id="${job.id}">
        <span class="job-item-name" title="${escapeHtml(job.jobName)}">${escapeHtml(job.jobName)}</span>
        <span class="job-item-company" title="${escapeHtml(job.coName || '')}">${escapeHtml(job.coName || '')}</span>
        <div class="job-item-actions">
          <button class="delete-btn" data-id="${job.id}" title="删除">✕</button>
        </div>
      </div>
    `).join('');

    container.querySelectorAll('.job-item').forEach(el => {
      el.addEventListener('click', (e) => {
        if (e.target.classList.contains('delete-btn')) return;
        selectJob(el.dataset.id);
      });
    });

    container.querySelectorAll('.delete-btn').forEach(btn => {
      btn.addEventListener('click', (e) => {
        e.stopPropagation();
        deleteJob(btn.dataset.id);
      });
    });
  }

  function updateJobSelect() {
    const select = $('jobSelect');
    select.innerHTML = '<option value="">-- 选择岗位 --</option>';
    localJobs.forEach(job => {
      const option = document.createElement('option');
      option.value = job.id;
      option.textContent = job.jobName;
      if (job.id === selectedJobId) option.selected = true;
      select.appendChild(option);
    });
  }

  function selectJob(jobId) {
    selectedJobId = jobId;
    const job = localJobs.find(j => j.id === jobId);
    if (job) {
      $('jobSelect').value = jobId;
      renderJobList();
      updateJobSelect();
      chrome.runtime.sendMessage({
        action: 'set_config',
        jobData: {
          ...(job || {}),
          funcType: [{ code: job?.func_code || '', value: job?.func_type || '' }],
          salaryFrom: job?.salary_from || 0,
          salaryTo: job?.salary_to || 0,
          ageFrom: job?.age_from || 0,
          ageTo: job?.age_to || 0,
          keywords: Array.isArray(job?.job_keywords) ? job.job_keywords : (typeof job?.job_keywords === 'string' ? job.job_keywords.split(',').filter(Boolean) : []),
          workArea: { value: job?.work_area || '' },
          degreeFrom: { value: job?.degree_from || '' },
          workYear: { value: job?.work_year || '' }
        },
        jobId: job.job_id || job.id,
        jobName: job.jobName
      });
    }
  }

  function deleteJob(jobId) {
    localJobs = localJobs.filter(j => j.id !== jobId);
    if (selectedJobId === jobId) selectedJobId = '';
    chrome.storage.local.set({ localJobs: localJobs });
    renderJobList();
    updateJobSelect();
  }

  function escapeHtml(str) {
    if (!str) return '';
    return String(str).replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;').replace(/"/g, '&quot;');
  }

  function collectJobsFromPage() {
    const fetchBtn = $('fetchJobsBtn');
    fetchBtn.disabled = true;
    fetchBtn.textContent = '采集中...';

    chrome.tabs.query({ active: true, currentWindow: true }, (tabs) => {
      if (!tabs[0]) {
        alert('请先打开51job岗位管理页面');
        fetchBtn.disabled = false;
        fetchBtn.textContent = '从当前页面采集岗位';
        return;
      }

      chrome.tabs.sendMessage(tabs[0].id, { action: 'collect_jobs' }, (response) => {
        if (chrome.runtime.lastError) {
          alert('请在51job岗位管理页面执行此操作\n\n请先在浏览器中打开: https://mall.51job.com/Revision/online/job-manage');
          fetchBtn.disabled = false;
          fetchBtn.textContent = '从当前页面采集岗位';
          return;
        }

        if (response && response.success && response.result) {
          const result = response.result;
          const jobs = result.jobs || [];

          const parsedJobs = jobs.map((j, idx) => {
            return {
              id: String(Date.now()) + '_' + idx,
              jobName: j.job_name || '未命名岗位',
              coName: j.co_name || '',
              job_id: j.job_id || '',
              func_type: j.func_type || '',
              func_code: j.func_code || '',
              work_area: j.work_area || '',
              degree_from: j.degree_from || '',
              work_year: j.work_year || '',
              salary_from: j.salary_from || 0,
              salary_to: j.salary_to || 0,
              age_from: j.age_from || 0,
              age_to: j.age_to || 0,
              job_info: j.job_info || '',
              job_welfare: j.job_welfare || '',
              job_keywords: j.job_keywords || [],
              work_address: j.work_address || '',
              new_salary: j.new_salary || '',
              salary_factor: j.salary_factor || '',
              chat_hruid: j.chat_hruid || '',
              pskill_detail: j.pskill_detail || '',
              job_welf_detail: j.job_welf_detail || '',
              raw_data: j.raw_data || j
            };
          });

          const baseUrl = $('backendUrl').value.replace(/\/+$/, '');
          let savedCount = 0;
          let failCount = 0;

          Promise.all(parsedJobs.map(job =>
            fetch(baseUrl + '/api/jobs', {
              method: 'POST',
              headers: { 'Content-Type': 'application/json' },
              body: JSON.stringify({
                job_name: job.jobName,
                co_name: job.coName,
                job_id: job.job_id,
                func_type: job.func_type,
                func_code: job.func_code,
                work_area: job.work_area,
                degree_from: job.degree_from,
                work_year: job.work_year,
                salary_from: job.salary_from,
                salary_to: job.salary_to,
                age_from: job.age_from,
                age_to: job.age_to,
                job_info: job.job_info,
                job_welfare: job.job_welfare,
                job_keywords: job.job_keywords,
                work_address: job.work_address,
                new_salary: job.new_salary,
                salary_factor: job.salary_factor,
                chat_hruid: job.chat_hruid,
                pskill_detail: job.pskill_detail,
                job_welf_detail: job.job_welf_detail,
                raw_data: job.raw_data
              })
            }).then(res => {
              if (res.ok) savedCount++;
              else failCount++;
            }).catch(() => failCount++)
          )).then(() => {
            localJobs = parsedJobs;
            chrome.storage.local.set({ localJobs: localJobs });
            renderJobList();
            updateJobSelect();

            alert(`采集完成！\n共采集 ${result.total_collected} 个岗位\n成功保存 ${savedCount} 个，失败 ${failCount} 个`);
            fetchBtn.disabled = false;
            fetchBtn.textContent = '从当前页面采集岗位';
          });
        } else {
          alert('采集失败: ' + (response?.error || '未知错误'));
          fetchBtn.disabled = false;
          fetchBtn.textContent = '从当前页面采集岗位';
        }
      });
    });
  }

  function fetchJobsFromBackend() {
    const baseUrl = $('backendUrl').value.replace(/\/+$/, '');

    fetch(baseUrl + '/api/jobs', {
      method: 'GET',
      headers: { 'Content-Type': 'application/json' }
    })
      .then(res => {
        if (!res.ok) throw new Error('获取岗位列表失败');
        return res.json();
      })
      .then(response => {
        const jobs = response.data || response;
        if (jobs && jobs.length > 0) {
          localJobs = jobs.map(j => ({
            id: String(j.id),
            jobName: j.job_name || j.jobName || '未命名',
            coName: j.co_name || j.coName || '',
            job_id: j.job_id || j.jobId || '',
            func_type: j.func_type || '',
            func_code: j.func_code || '',
            work_area: j.work_area || '',
            degree_from: j.degree_from || '',
            work_year: j.work_year || '',
            salary_from: j.salary_from || 0,
            salary_to: j.salary_to || 0,
            age_from: j.age_from || 0,
            age_to: j.age_to || 0,
            job_keywords: j.job_keywords || '',
            raw_data: j.raw_data || {}
          }));
          chrome.storage.local.set({ localJobs: localJobs });
          renderJobList();
          updateJobSelect();
        } else {
          alert('后端暂无岗位数据，请先采集岗位');
        }
      })
      .catch(err => {
        alert('获取岗位失败: ' + err.message);
      });
  }

  function showAddJobModal() {
    const overlay = document.createElement('div');
    overlay.className = 'modal-overlay';
    overlay.innerHTML = `
      <div class="modal-content">
        <h3>手动添加岗位</h3>
        <input type="text" id="modalJobName" placeholder="岗位名称 *" required>
        <input type="text" id="modalCoName" placeholder="公司名称">
        <input type="text" id="modalFuncType" placeholder="岗位职能类型">
        <input type="text" id="modalWorkArea" placeholder="工作地点">
        <input type="text" id="modalDegree" placeholder="学历要求 (如: 本科)">
        <input type="text" id="modalWorkYear" placeholder="工作年限要求">
        <input type="text" id="modalSalary" placeholder="薪资范围 (如: 8000-12000)">
        <div class="modal-actions">
          <button class="btn btn-outline" id="modalCancel">取消</button>
          <button class="btn btn-primary" id="modalConfirm">添加</button>
        </div>
      </div>
    `;
    document.body.appendChild(overlay);

    overlay.querySelector('#modalCancel').addEventListener('click', () => overlay.remove());
    overlay.querySelector('#modalJobName').focus();
    overlay.querySelector('#modalJobName').addEventListener('keypress', (e) => {
      if (e.key === 'Enter') overlay.querySelector('#modalConfirm').click();
    });

    overlay.querySelector('#modalConfirm').addEventListener('click', () => {
      const jobName = $('modalJobName')?.value.trim();
      if (!jobName) {
        alert('请输入岗位名称');
        return;
      }

      const newJob = {
        id: String(Date.now()),
        jobName: jobName,
        coName: overlay.querySelector('#modalCoName').value.trim(),
        func_type: overlay.querySelector('#modalFuncType').value.trim(),
        work_area: overlay.querySelector('#modalWorkArea').value.trim(),
        degree_from: overlay.querySelector('#modalDegree').value.trim(),
        work_year: overlay.querySelector('#modalWorkYear').value.trim(),
        salary_from: 0,
        salary_to: 0
      };

      const salaryStr = overlay.querySelector('#modalSalary').value.trim();
      const salaryMatch = salaryStr.match(/(\d+)[^\d]+(\d+)/);
      if (salaryMatch) {
        newJob.salary_from = parseInt(salaryMatch[1]);
        newJob.salary_to = parseInt(salaryMatch[2]);
      }

      localJobs.push(newJob);
      chrome.storage.local.set({ localJobs: localJobs });
      renderJobList();
      updateJobSelect();
      overlay.remove();
    });

    overlay.addEventListener('click', (e) => {
      if (e.target === overlay) overlay.remove();
    });
  }

  // ---- Collection ----

  function startCollection() {
    const localJobId = $('jobSelect').value;
    const jobName = $('jobSelect').selectedOptions[0]?.textContent || '';
    const sourceType = $('sourceType').value;

    if (!localJobId) {
      alert('请先选择一个岗位');
      return;
    }

    const job = localJobs.find(j => j.id === localJobId);
    const realJobId = job?.job_id || localJobId;
    chrome.runtime.sendMessage({
      action: 'start_collection',
      jobId: realJobId,
      jobName: jobName,
      sourceType: sourceType,
      jobData: job || {}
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

  // ---- Resume Collection ----

  var RECOMMEND_URL = 'https://mall.51job.com/Revision/online/talentRecommend';

  function startResumeCollection() {
    const localJobId = $('jobSelect').value;
    const jobName = $('jobSelect').selectedOptions[0]?.textContent || '';
    const sourceType = $('sourceType').value;

    if (!localJobId) {
      alert('请先选择一个岗位');
      return;
    }

    const job = localJobs.find(j => j.id === localJobId);
    const realJobId = job?.job_id || localJobId;
    const btn = $('startCollectBtn');
    btn.disabled = true;
    btn.textContent = '准备中...';

    chrome.tabs.query({ active: true, currentWindow: true }, (tabs) => {
      if (!tabs[0]) {
        alert('请先打开一个浏览器标签页');
        btn.disabled = false;
        btn.textContent = '开始采集简历';
        return;
      }

      const tab = tabs[0];
      const tabUrl = tab.url || '';
      const onRecommendPage = tabUrl.indexOf('talentRecommend') !== -1 ||
                              tabUrl.indexOf('resumeRecommend') !== -1;

      function doCollect() {
        btn.textContent = '采集中...';

        chrome.tabs.sendMessage(tab.id, {
          action: 'collect_resumes',
          jobId: realJobId,
          jobName: jobName,
          jobData: {
            ...(job?.raw_data || job || {}),
            funcType: [{ code: job?.func_code || '', value: job?.func_type || '' }],
            salaryFrom: job?.salary_from || 0,
            salaryTo: job?.salary_to || 0,
            ageFrom: job?.age_from || 0,
            ageTo: job?.age_to || 0,
            keywords: Array.isArray(job?.job_keywords) ? job.job_keywords : (typeof job?.job_keywords === 'string' ? job.job_keywords.split(',').filter(Boolean) : []),
            workArea: { value: job?.work_area || '' },
            degreeFrom: { value: job?.degree_from || '' },
            workYear: { value: job?.work_year || '' }
          }
        }, (response) => {
          if (chrome.runtime.lastError) {
            alert('消息发送失败，请刷新推荐页面后重试\n' + chrome.runtime.lastError.message);
            btn.disabled = false;
            btn.textContent = '开始采集简历';
            return;
          }

          if (response && response.success && response.result) {
            saveResumesToBackend(response.result, realJobId, jobName, sourceType, btn);
          } else {
            alert('采集失败: ' + (response?.error || '未知错误'));
            btn.disabled = false;
            btn.textContent = '开始采集简历';
          }
        });
      }

      if (onRecommendPage) {
        btn.textContent = '重新加载页面...';
        chrome.tabs.reload(tab.id, {}, () => {
          waitForTabReady(tab.id, () => doCollect());
        });
      } else {
        btn.textContent = '导航到推荐页...';
        chrome.tabs.update(tab.id, { url: RECOMMEND_URL }, () => {
          waitForTabReady(tab.id, () => doCollect());
        });
      }
    });
  }

  function waitForTabReady(tabId, callback) {
    let listened = false;
    function onUpdated(updatedTabId, changeInfo) {
      if (updatedTabId === tabId && changeInfo.status === 'complete' && !listened) {
        listened = true;
        chrome.tabs.onUpdated.removeListener(onUpdated);
        setTimeout(callback, 5000);
      }
    }
    chrome.tabs.onUpdated.addListener(onUpdated);
  }

  function saveResumesToBackend(result, jobId, jobName, sourceType, btn) {
    const resumes = result.resumes || [];
    if (resumes.length === 0) {
      alert('采集完成但未获取到简历数据');
      btn.disabled = false;
      btn.textContent = '开始采集简历';
      return;
    }

    const baseUrl = $('backendUrl').value.replace(/\/+$/, '');
    let savedCount = 0;
    let failCount = 0;

    const batchSize = 50;
    const batches = [];
    for (let i = 0; i < resumes.length; i += batchSize) {
      batches.push(resumes.slice(i, i + batchSize));
    }

    Promise.all(batches.map(batch =>
      fetch(baseUrl + '/api/resumes/batch', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          resumes: batch,
          job_id: String(jobId),
          job_name: jobName,
          source: sourceType
        })
      }).then(res => {
        if (res.ok) {
          savedCount += batch.length;
        } else {
          failCount += batch.length;
          res.text().then(t => console.error('[JobFilter] save error:', t));
        }
      }).catch(e => {
        failCount += batch.length;
        console.error('[JobFilter] save network error:', e);
      })
    )).then(() => {
      btn.disabled = false;
      btn.textContent = '开始采集简历';
      alert(`采集完成！\n共采集 ${result.total_collected} 份简历\n成功保存 ${savedCount} 份，失败 ${failCount} 份`);
    });
  }

  // ---- Auth ----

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

    fetch(baseUrl + '/api/auth/login', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ username, password })
    })
      .then(res => {
        if (!res.ok) throw new Error('登录失败');
        return res.json();
      })
      .then(data => {
        chrome.storage.local.set({
          authToken: 'authenticated',
          username: username
        }, () => {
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

  function startGreeting() {
    $('startGreetingBtn').disabled = true;
    $('startGreetingBtn').textContent = '启动中...';
    chrome.runtime.sendMessage({ action: 'start_greeting' }, function (resp) {
      if (resp && resp.success) {
        $('greetingIdle').classList.add('hidden');
        $('greetingProgress').classList.remove('hidden');
        updateGreetingProgress(resp.greeting);
      } else {
        alert(resp && resp.error ? resp.error : '启动失败，请先在Web控制台添加招呼队列');
        $('startGreetingBtn').disabled = false;
        $('startGreetingBtn').textContent = '开始打招呼';
      }
    });
  }

  function stopGreeting() {
    chrome.runtime.sendMessage({ action: 'stop_greeting' }, function (resp) {
      if (resp && resp.success) {
        updateGreetingProgress(resp.greeting);
      }
    });
  }

  function updateGreetingProgress(g) {
    if (!g) return;
    $('greetingTotal').textContent = g.total || 0;
    $('greetingDone').textContent = g.done || 0;
    $('greetingSuccess').textContent = g.success || 0;
    $('greetingFailed').textContent = g.failed || 0;
    var pct = g.total > 0 ? Math.round(g.done / g.total * 100) : 0;
    $('greetingProgressBar').style.width = pct + '%';
    if (!g.running) {
      $('greetingIdle').classList.remove('hidden');
      $('greetingProgress').classList.add('hidden');
      $('startGreetingBtn').disabled = false;
      $('startGreetingBtn').textContent = '开始打招呼';
      fetchGreetingPending();
    }
  }

  function fetchGreetingStatus() {
    chrome.runtime.sendMessage({ action: 'greeting_status' }, function (resp) {
      if (resp && resp.success && resp.greeting) {
        var g = resp.greeting;
        if (g.running) {
          $('greetingIdle').classList.add('hidden');
          $('greetingProgress').classList.remove('hidden');
        }
        updateGreetingProgress(g);
      }
    });
  }

  function fetchGreetingPending() {
    var baseUrl = $('backendUrl').value.replace(/\/+$/, '');
    fetch(baseUrl + '/api/greeting-queue?status=pending&page_size=1', {
      method: 'GET',
      headers: { 'Content-Type': 'application/json' }
    }).then(function (res) { return res.json(); }).then(function (data) {
      var d = data.data || {};
      $('greetingPendingCount').textContent = d.total != null ? d.total : '-';
    }).catch(function () {
      $('greetingPendingCount').textContent = '?';
    });
  }

  // ---- Event listeners ----

  $('saveBackendBtn').addEventListener('click', saveBackendUrl);
  $('loginBtn').addEventListener('click', login);
  $('logoutBtn').addEventListener('click', logout);
  $('startCollectBtn').addEventListener('click', startResumeCollection);
  $('startGreetingBtn').addEventListener('click', startGreeting);
  $('stopGreetingBtn').addEventListener('click', stopGreeting);
  $('backendUrl').addEventListener('change', saveBackendUrl);
  $('password').addEventListener('keypress', (e) => {
    if (e.key === 'Enter') login();
  });
  $('fetchJobsBtn').addEventListener('click', collectJobsFromPage);
  $('addJobBtn').addEventListener('click', showAddJobModal);
  $('refreshJobsBtn').addEventListener('click', fetchJobsFromBackend);
  $('jobSelect').addEventListener('change', () => {
    selectJob($('jobSelect').value);
  });

  // ---- Initialize ----

  loadSettings();
  loadJobs();
  fetchStatus();
  fetchGreetingStatus();
  fetchGreetingPending();

  setInterval(fetchStatus, 3000);
  setInterval(fetchGreetingStatus, 2000);
  setInterval(fetchGreetingPending, 10000);
})();
