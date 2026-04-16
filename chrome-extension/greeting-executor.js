(function () {
  'use strict';

  window.JFGreetingExecutor = {

    executeGreeting: function (data) {
      var encryptUserId = data.encrypt_user_id || '';
      var message = data.message || '';

      return new Promise(function (resolve) {
        if (!encryptUserId) {
          resolve({ success: false, error_msg: 'missing encrypt_user_id' });
          return;
        }

        inputKeywordAndSearch(encryptUserId).then(function () {
          return waitForCards(15000);
        }).then(function (found) {
          if (!found) {
            resolve({ success: false, error_msg: '搜索后未找到用户卡片' });
            return;
          }
          doGreet(message, resolve);
        }).catch(function (err) {
          resolve({ success: false, error_msg: err.message || String(err) });
        });
      });
    }
  };

  function inputKeywordAndSearch(keyword) {
    return new Promise(function (resolve, reject) {
      var clearBtn = document.querySelector('.clear-text');
      if (clearBtn) {
        clearBtn.click();
      }

      setTimeout(function () {
        var searchBox = document.querySelector('.center-search');
        if (!searchBox) {
          reject(new Error('未找到搜索框容器 .center-search'));
          return;
        }

        var inputs = searchBox.querySelectorAll('input');
        var input = null;
        if (inputs.length > 0) {
          input = inputs[inputs.length - 1];
        }

        if (!input) {
          reject(new Error('未找到搜索输入框'));
          return;
        }

        input.focus();
        input.value = '';

        setTimeout(function () {
          document.execCommand('insertText', false, keyword);

          setTimeout(function () {
            input.dispatchEvent(new KeyboardEvent('keydown', {
              key: 'Enter', code: 'Enter', keyCode: 13, which: 13, bubbles: true, cancelable: true
            }));
            input.dispatchEvent(new KeyboardEvent('keyup', {
              key: 'Enter', code: 'Enter', keyCode: 13, which: 13, bubbles: true, cancelable: true
            }));

            setTimeout(function () {
              resolve();
            }, 1500);
          }, 500);
        }, 300);
      }, 2000);
    });
  }

  function waitForCards(timeout) {
    return new Promise(function (resolve) {
      var elapsed = 0;
      var interval = 500;
      function check() {
        elapsed += interval;
        var cards = document.querySelectorAll('.card-item');
        if (cards.length > 0) {
          resolve(true);
        } else if (elapsed >= timeout) {
          resolve(false);
        } else {
          setTimeout(check, interval);
        }
      }
      check();
    });
  }

  function doGreet(message, resolve) {
    var card = document.querySelector('.card-item');
    if (!card) {
      resolve({ success: false, error_msg: '未找到卡片' });
      return;
    }

    card.scrollIntoView({ block: 'center' });

    setTimeout(function () {
      var greetBtn = null;
      var btns = card.querySelectorAll('.long-btn');
      for (var i = 0; i < btns.length; i++) {
        var txt = (btns[i].textContent || '').trim();
        if (txt.indexOf('打个招呼') !== -1) {
          greetBtn = btns[i];
          break;
        }
      }

      if (!greetBtn) {
        resolve({ success: false, error_msg: '未找到打招呼按钮（可能已发送过）' });
        return;
      }

      greetBtn.click();

      if (!message) {
        setTimeout(function () {
          resolve({ success: true });
        }, 1500);
        return;
      }

      var chatBtn = null;
      var attempts = 0;
      var maxAttempts = 20;

      function findChatBtn() {
        attempts++;
        var allBtns = card.querySelectorAll('.long-btn');
        for (var j = 0; j < allBtns.length; j++) {
          var t = (allBtns[j].textContent || '').trim();
          if (t.indexOf('继续聊聊') !== -1) {
            chatBtn = allBtns[j];
            return true;
          }
        }
        return false;
      }

      function tryFindChatBtn() {
        if (findChatBtn() || attempts >= maxAttempts) {
          if (!chatBtn) {
            resolve({ success: false, error_msg: '等待继续聊聊按钮超时' });
            return;
          }
          chatBtn.click();

          setTimeout(function () {
            var inputDiv = document.getElementById('drop-area');
            if (!inputDiv) {
              resolve({ success: false, error_msg: '未找到聊天输入框' });
              return;
            }
            inputDiv.focus();
            inputDiv.innerText = message;
            inputDiv.dispatchEvent(new Event('input', { bubbles: true }));
            inputDiv.dispatchEvent(new Event('change', { bubbles: true }));

            setTimeout(function () {
              var sendBox = document.querySelector('.send-box');
              if (!sendBox) {
                resolve({ success: false, error_msg: '未找到发送按钮容器' });
                return;
              }
              var sendBtn = sendBox.querySelector('button');
              if (!sendBtn) {
                resolve({ success: false, error_msg: '未找到发送按钮' });
                return;
              }
              sendBtn.click();
              setTimeout(function () {
                resolve({ success: true });
              }, 1000);
            }, 500);
          }, 2000);
        } else {
          setTimeout(tryFindChatBtn, 500);
        }
      }

      tryFindChatBtn();
    }, 500);
  }
})();
