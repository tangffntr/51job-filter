(function () {
  'use strict';

  const BackendAPI = (function () {
    var _backendUrl = '';

    function getBackendUrl() {
      return _backendUrl || 'http://localhost:8000';
    }

    function setBackendUrl(url) {
      _backendUrl = url.replace(/\/+$/, '');
    }

    function loadFromStorage() {
      return new Promise(function (resolve) {
        if (typeof chrome !== 'undefined' && chrome.storage) {
          chrome.storage.local.get(['backendUrl'], function (result) {
            if (result.backendUrl) {
              setBackendUrl(result.backendUrl);
            }
            resolve(getBackendUrl());
          });
        } else {
          resolve(getBackendUrl());
        }
      });
    }

    function saveToStorage(url) {
      setBackendUrl(url);
      if (typeof chrome !== 'undefined' && chrome.storage) {
        chrome.storage.local.set({ backendUrl: getBackendUrl() });
      }
    }

    function _request(method, path, body) {
      return loadFromStorage().then(function (baseUrl) {
        var url = baseUrl + path;
        var opts = {
          method: method,
          headers: { 'Content-Type': 'application/json' }
        };

        var token = null;
        if (typeof chrome !== 'undefined' && chrome.storage) {
          return new Promise(function (resolve) {
            chrome.storage.local.get(['authToken'], function (result) {
              if (result.authToken) {
                opts.headers['Authorization'] = 'Bearer ' + result.authToken;
              }
              if (body) {
                opts.body = JSON.stringify(body);
              }
              resolve(fetch(url, opts));
            });
          });
        } else {
          if (body) opts.body = JSON.stringify(body);
          return fetch(url, opts);
        }
      }).then(function (response) {
        if (!response.ok) {
          return response.text().then(function (text) {
            throw new Error('HTTP ' + response.status + ': ' + text);
          });
        }
        return response.json();
      });
    }

    function sendResumes(resumes, jobId, jobName, source) {
      return _request('POST', '/api/resumes/batch', {
        resumes: resumes,
        jobId: jobId,
        jobName: jobName,
        source: source || 'recommend',
        timestamp: new Date().toISOString()
      });
    }

    function sendGreeting(data) {
      return _request('POST', '/api/greetings', data);
    }

    function getJobs() {
      return _request('GET', '/api/jobs');
    }

    function getSettings() {
      return _request('GET', '/api/settings');
    }

    function login(username, password) {
      return loadFromStorage().then(function (baseUrl) {
        return fetch(baseUrl + '/api/auth/login', {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({ username: username, password: password })
        });
      }).then(function (response) {
        if (!response.ok) {
          return response.text().then(function (text) {
            throw new Error('\u767b\u5f55\u5931\u8d25: ' + text);
          });
        }
        return response.json();
      }).then(function (data) {
        if (typeof chrome !== 'undefined' && chrome.storage) {
          chrome.storage.local.set({
            authToken: data.token || data.access_token || '',
            username: username
          });
        }
        return data;
      });
    }

    function logout() {
      if (typeof chrome !== 'undefined' && chrome.storage) {
        chrome.storage.local.remove(['authToken', 'username']);
      }
    }

    function isLoggedIn() {
      return new Promise(function (resolve) {
        if (typeof chrome !== 'undefined' && chrome.storage) {
          chrome.storage.local.get(['authToken'], function (result) {
            resolve(!!result.authToken);
          });
        } else {
          resolve(false);
        }
      });
    }

    return {
      getBackendUrl: getBackendUrl,
      setBackendUrl: setBackendUrl,
      saveToStorage: saveToStorage,
      loadFromStorage: loadFromStorage,
      sendResumes: sendResumes,
      sendGreeting: sendGreeting,
      getJobs: getJobs,
      getSettings: getSettings,
      login: login,
      logout: logout,
      isLoggedIn: isLoggedIn
    };
  })();

  if (typeof window !== 'undefined') {
    window.JFApi = BackendAPI;
  }
  if (typeof module !== 'undefined' && module.exports) {
    module.exports = BackendAPI;
  }
})();
