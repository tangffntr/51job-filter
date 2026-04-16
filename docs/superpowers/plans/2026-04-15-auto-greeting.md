# 自动打招呼功能 Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** 实现自动打招呼功能——Web前端选择简历加入招呼队列，Chrome插件从后端拉取队列并自动在51job搜索人才页执行打招呼（含自定义消息）。

**Architecture:** 后端新增 `greeting_queue` 表管理待打招呼队列，`greeting_templates` 配置项管理按岗位招呼语。前端简历管理页支持添加到队列，招呼设置页重写为招呼语配置+队列管理。Chrome插件新增 `greeting-executor.js` content script，通过搜索 encrypt_user_id 定位用户卡片后模拟浏览器操作打招呼。

**Tech Stack:** FastAPI (后端), Vue 3 + Tailwind (前端), Chrome Extension Manifest V3 (插件), 51job 搜索人才页 DOM 操作

---

### Task 1: 数据库 — 新增 GreetingQueue 模型

**Files:**
- Modify: `src/infrastructure/database.py`

- [ ] **Step 1: 在 database.py 中新增 GreetingQueue 模型**

在 `Greeting` 类之后、`Setting` 类之前添加：

```python
class GreetingQueue(Base):
    __tablename__ = "greeting_queue"

    id = Column(Integer, primary_key=True, autoincrement=True)
    encrypt_user_id = Column(String(100), nullable=False, index=True)
    user_name = Column(String(100), default="")
    job_id = Column(String(100), default="", index=True)
    job_name = Column(String(200), default="")
    message = Column(Text, default="")
    status = Column(String(20), default="pending", index=True)
    error_msg = Column(Text, default="")
    greeting_time = Column(String(50), default=None)
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc).replace(tzinfo=None))
    updated_at = Column(DateTime, default=lambda: datetime.now(timezone.utc).replace(tzinfo=None),
                        onupdate=lambda: datetime.now(timezone.utc).replace(tzinfo=None))
```

- [ ] **Step 2: 验证表创建**

Run:
```bash
python -c "from src.infrastructure.database import create_db_engine; create_db_engine(); print('OK')"
```

Expected: OK，且 `data/jobfilter.db` 中新增 `greeting_queue` 表

---

### Task 2: 后端 — GreetingQueue Service

**Files:**
- Create: `src/services/greeting_queue_service.py`
- Modify: `src/api/dependencies.py`

- [ ] **Step 1: 创建 greeting_queue_service.py**

```python
from typing import Optional, Dict, Any, List
from sqlalchemy.orm import Session
from sqlalchemy import func
from datetime import datetime, timezone

from src.infrastructure.database import GreetingQueue, Greeting, Resume, Setting


class GreetingQueueService:
    def __init__(self, db: Session):
        self.db = db

    def add_to_queue(self, items: List[dict]) -> Dict[str, Any]:
        added = 0
        skipped = 0
        for item in items:
            encrypt_user_id = item.get("encrypt_user_id", "")
            job_id = item.get("job_id", "")
            if not encrypt_user_id or not job_id:
                skipped += 1
                continue
            existing = self.db.query(GreetingQueue).filter(
                GreetingQueue.encrypt_user_id == encrypt_user_id,
                GreetingQueue.job_id == job_id,
                GreetingQueue.status.in_(["pending", "sending"]),
            ).first()
            if existing:
                skipped += 1
                continue
            row = GreetingQueue(
                encrypt_user_id=encrypt_user_id,
                user_name=item.get("user_name", ""),
                job_id=job_id,
                job_name=item.get("job_name", ""),
                message=item.get("message", ""),
            )
            self.db.add(row)
            added += 1
        self.db.commit()
        return {"added": added, "skipped": skipped}

    def get_queue(
        self,
        status: Optional[str] = None,
        job_id: Optional[str] = None,
        page: int = 1,
        page_size: int = 20,
    ) -> Dict[str, Any]:
        query = self.db.query(GreetingQueue)
        if status:
            query = query.filter(GreetingQueue.status == status)
        if job_id:
            query = query.filter(GreetingQueue.job_id == job_id)
        total = query.count()
        status_counts = {}
        for s in ["pending", "sending", "success", "failed"]:
            status_counts[s] = self.db.query(func.count(GreetingQueue.id)).filter(
                GreetingQueue.status == s
            ).scalar() or 0
        items = query.order_by(GreetingQueue.created_at.desc()).offset(
            (page - 1) * page_size
        ).limit(page_size).all()
        return {
            "items": [self._to_dict(q) for q in items],
            "total": total,
            "page": page,
            "page_size": page_size,
            "pages": (total + page_size - 1) // page_size if page_size > 0 else 0,
            "status_counts": status_counts,
        }

    def delete_queue_item(self, item_id: int) -> bool:
        q = self.db.query(GreetingQueue).filter(GreetingQueue.id == item_id).first()
        if q:
            self.db.delete(q)
            self.db.commit()
            return True
        return False

    def clear_queue(self, status: Optional[str] = None) -> int:
        query = self.db.query(GreetingQueue)
        if status:
            query = query.filter(GreetingQueue.status == status)
        count = query.count()
        query.delete(synchronize_session=False)
        self.db.commit()
        return count

    def get_pending(self, limit: int = 50) -> List[dict]:
        rows = self.db.query(GreetingQueue).filter(
            GreetingQueue.status == "pending"
        ).order_by(GreetingQueue.created_at.asc()).limit(limit).all()
        for row in rows:
            row.status = "sending"
        self.db.commit()
        return [self._to_dict(q) for q in rows]

    def report_result(self, item_id: int, success: bool, error_msg: str = "") -> bool:
        q = self.db.query(GreetingQueue).filter(GreetingQueue.id == item_id).first()
        if not q:
            return False
        q.status = "success" if success else "failed"
        q.error_msg = error_msg or ""
        q.greeting_time = datetime.now(timezone.utc).replace(tzinfo=None).isoformat()
        q.updated_at = datetime.now(timezone.utc).replace(tzinfo=None)
        if success:
            g = Greeting(
                encrypt_user_id=q.encrypt_user_id,
                user_name=q.user_name,
                job_id=q.job_id,
                job_name=q.job_name,
                message=q.message,
                status="success",
                greeting_time=q.greeting_time,
            )
            self.db.add(g)
            resume = self.db.query(Resume).filter(
                Resume.encrypt_user_id == q.encrypt_user_id,
                Resume.job_id == q.job_id,
            ).first()
            if resume:
                resume.greeted = True
                resume.greeting_time = q.greeting_time
        self.db.commit()
        return True

    def get_greeting_templates(self) -> dict:
        setting = self.db.query(Setting).filter(Setting.key == "greeting_templates").first()
        return setting.value if setting else {"default": "", "by_job": {}}

    def save_greeting_templates(self, templates: dict) -> dict:
        setting = self.db.query(Setting).filter(Setting.key == "greeting_templates").first()
        if setting:
            setting.value = templates
        else:
            setting = Setting(key="greeting_templates", value=templates)
            self.db.add(setting)
        self.db.commit()
        return templates

    @staticmethod
    def _to_dict(q: GreetingQueue) -> dict:
        return {
            "id": q.id,
            "encrypt_user_id": q.encrypt_user_id,
            "user_name": q.user_name,
            "job_id": q.job_id,
            "job_name": q.job_name,
            "message": q.message,
            "status": q.status,
            "error_msg": q.error_msg or "",
            "greeting_time": q.greeting_time,
            "created_at": q.created_at.isoformat() if q.created_at else None,
        }
```

- [ ] **Step 2: 在 dependencies.py 中注册依赖**

在 `src/api/dependencies.py` 中新增 `get_greeting_queue_service` 依赖注入函数，参照已有的 `get_greeting_service` 模式。

- [ ] **Step 3: 验证导入**

Run:
```bash
python -c "from src.services.greeting_queue_service import GreetingQueueService; print('OK')"
```

---

### Task 3: 后端 — GreetingQueue API 路由

**Files:**
- Create: `src/api/routes/greeting_queue.py`
- Modify: `src/main.py` (注册路由)

- [ ] **Step 1: 创建 greeting_queue.py 路由**

```python
from fastapi import APIRouter, Depends, HTTPException, Query
from typing import Optional

from src.api.dependencies import get_greeting_queue_service
from src.services.greeting_queue_service import GreetingQueueService

router = APIRouter(prefix="/api/greeting-queue", tags=["greeting-queue"])


@router.post("")
def add_to_queue(
    data: dict,
    service: GreetingQueueService = Depends(get_greeting_queue_service),
):
    items = data.get("items", [])
    if not items:
        raise HTTPException(status_code=400, detail="items is required")
    result = service.add_to_queue(items)
    return {"code": 0, "message": "success", "data": result}


@router.get("")
def get_queue(
    status: Optional[str] = Query(None),
    job_id: Optional[str] = Query(None),
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    service: GreetingQueueService = Depends(get_greeting_queue_service),
):
    result = service.get_queue(status=status, job_id=job_id, page=page, page_size=page_size)
    return {"code": 0, "message": "success", "data": result}


@router.delete("/{item_id}")
def delete_queue_item(
    item_id: int,
    service: GreetingQueueService = Depends(get_greeting_queue_service),
):
    if not service.delete_queue_item(item_id):
        raise HTTPException(status_code=404, detail="Not found")
    return {"code": 0, "message": "success"}


@router.post("/clear")
def clear_queue(
    data: dict = None,
    service: GreetingQueueService = Depends(get_greeting_queue_service),
):
    status = (data or {}).get("status")
    count = service.clear_queue(status)
    return {"code": 0, "message": "success", "data": {"cleared": count}}


@router.get("/pending")
def get_pending(
    limit: int = Query(50, ge=1, le=200),
    service: GreetingQueueService = Depends(get_greeting_queue_service),
):
    items = service.get_pending(limit)
    return {"code": 0, "message": "success", "data": items}


@router.post("/report")
def report_result(
    data: dict,
    service: GreetingQueueService = Depends(get_greeting_queue_service),
):
    item_id = data.get("id")
    success = data.get("success", False)
    error_msg = data.get("error_msg", "")
    if not item_id:
        raise HTTPException(status_code=400, detail="id is required")
    if not service.report_result(item_id, success, error_msg):
        raise HTTPException(status_code=404, detail="Not found")
    return {"code": 0, "message": "success"}


@router.get("/templates")
def get_templates(
    service: GreetingQueueService = Depends(get_greeting_queue_service),
):
    templates = service.get_greeting_templates()
    return {"code": 0, "message": "success", "data": templates}


@router.put("/templates")
def save_templates(
    data: dict,
    service: GreetingQueueService = Depends(get_greeting_queue_service),
):
    templates = service.save_greeting_templates(data)
    return {"code": 0, "message": "success", "data": templates}
```

- [ ] **Step 2: 在 main.py 注册路由**

在 `src/main.py` 的路由注册区域添加：
```python
from src.api.routes.greeting_queue import router as greeting_queue_router
app.include_router(greeting_queue_router)
```

- [ ] **Step 3: 验证后端启动**

Run:
```bash
python -c "from src.main import app; print('Routes:', [r.path for r in app.routes if hasattr(r,'path') and 'greeting-queue' in r.path])"
```

Expected: 包含所有 `/api/greeting-queue/*` 路由

---

### Task 4: 前端 — Types & API

**Files:**
- Modify: `web-ui/src/types/index.ts`
- Create: `web-ui/src/api/greetingQueue.ts`

- [ ] **Step 1: 在 types/index.ts 新增类型**

```typescript
export interface GreetingQueueItem {
  id: number
  encrypt_user_id: string
  user_name: string
  job_id: string
  job_name: string
  message: string
  status: 'pending' | 'sending' | 'success' | 'failed'
  error_msg: string
  greeting_time: string | null
  created_at: string | null
}

export interface GreetingQueueList {
  items: GreetingQueueItem[]
  total: number
  page: number
  page_size: number
  pages: number
  status_counts: Record<string, number>
}

export interface GreetingTemplates {
  default: string
  by_job: Record<string, string>
}
```

- [ ] **Step 2: 创建 api/greetingQueue.ts**

```typescript
import { http } from '../lib/http'
import type { GreetingQueueList, GreetingTemplates, ApiResponse } from '../types'

export function addToQueue(items: Array<{
  encrypt_user_id: string
  user_name: string
  job_id: string
  job_name: string
  message: string
}>) {
  return http.post<ApiResponse<{ added: number; skipped: number }>>('/api/greeting-queue', { items })
}

export function getGreetingQueue(params?: {
  status?: string
  job_id?: string
  page?: number
  page_size?: number
}) {
  const query: Record<string, string> = {}
  if (params?.status) query.status = params.status
  if (params?.job_id) query.job_id = params.job_id
  if (params?.page) query.page = String(params.page)
  if (params?.page_size) query.page_size = String(params.page_size)
  return http.get<ApiResponse<GreetingQueueList>>('/api/greeting-queue', query)
    .then(res => res.data)
}

export function deleteQueueItem(id: number) {
  return http.delete(`/api/greeting-queue/${id}`)
}

export function clearQueue(status?: string) {
  return http.post<ApiResponse<{ cleared: number }>>('/api/greeting-queue/clear', status ? { status } : {})
}

export function getGreetingTemplates() {
  return http.get<ApiResponse<GreetingTemplates>>('/api/greeting-queue/templates')
    .then(res => res.data)
}

export function saveGreetingTemplates(data: GreetingTemplates) {
  return http.put<ApiResponse<GreetingTemplates>>('/api/greeting-queue/templates', data)
    .then(res => res.data)
}
```

---

### Task 5: 前端 — GreetingsView 重写（招呼语配置 + 队列管理）

**Files:**
- Rewrite: `web-ui/src/views/GreetingsView.vue`

将 GreetingsView 重写为两个 Tab：

**Tab1：招呼语配置**
- 顶部：全局默认招呼语 textarea
- 左侧：岗位列表（从 `/api/jobs` 加载）
- 右侧：选中岗位的专属招呼语 textarea（留空使用默认）
- 保存按钮

**Tab2：招呼队列**
- 状态筛选（全部/待发送/发送中/成功/失败）
- 表格：姓名、岗位、招呼语（截断）、状态（badge）、错误信息、时间
- 删除、清空已完成按钮
- 分页

- [ ] **Step 1: 重写 GreetingsView.vue**

参考 `ScoringSettingsView.vue` 的 Tab 布局风格，`MandatoryRulesTab.vue` 的左右列表布局风格。

调用 API：
- `getJobs()` 获取岗位列表
- `getGreetingTemplates()` / `saveGreetingTemplates()` 管理招呼语
- `getGreetingQueue()` / `deleteQueueItem()` / `clearQueue()` 管理队列

- [ ] **Step 2: 验证 build**

Run: `cd web-ui && npm run build`
Expected: 通过

---

### Task 6: 前端 — ResumesView 添加「添加到招呼队列」

**Files:**
- Modify: `web-ui/src/views/ResumesView.vue`

- [ ] **Step 1: 在批量操作区添加「添加到招呼队列」按钮**

在 `selectedIds.length > 0` 区域，在「AI打分」「批量删除」按钮旁新增「添加到招呼队列」按钮。

- [ ] **Step 2: 实现添加逻辑**

```typescript
async function handleAddToGreetingQueue() {
  if (selectedIds.value.length === 0) return
  // 获取选中的简历（含 encrypt_user_id, user_name, job_id, job_name）
  const selected = resumes.value.filter(r => selectedIds.value.includes(r.id))
  // 按 job_id 分组，获取对应招呼语
  const templates = await getGreetingTemplates()
  const items = selected.map(r => ({
    encrypt_user_id: r.encrypt_user_id,
    user_name: r.user_name || '',
    job_id: r.job_id || '',
    job_name: r.job_name || '',
    message: templates.by_job[r.job_id] || templates.default || '',
  }))
  // 弹窗确认
  const jobs = [...new Set(items.map(i => i.job_name))]
  const msg = `确认将 ${items.length} 位候选人添加到招呼队列？\n涉及岗位: ${jobs.join(', ')}`
  if (!confirm(msg)) return
  const res = await addToQueue(items)
  alert(`已添加 ${res.data.added} 条，跳过 ${res.data.skipped} 条（已在队列中）`)
  selectedIds.value = []
}
```

- [ ] **Step 3: 验证 build**

Run: `cd web-ui && npm run build`

---

### Task 7: Chrome 插件 — greeting-executor.js (Content Script)

**Files:**
- Create: `chrome-extension/greeting-executor.js`

这个文件注入到51job页面，负责执行单个打招呼操作。关键区别：**不在推荐页按索引定位，而是通过搜索人才页搜索 encrypt_user_id 定位用户卡片**。

- [ ] **Step 1: 创建 greeting-executor.js**

核心逻辑参考原项目 `GreetingExecutor._send_to_single_candidate()` 和 `_send_custom_message()`，但使用纯 DOM API（非 DrissionPage）：

```javascript
(function () {
  'use strict';

  window.JFGreetingExecutor = {
    executeGreeting: function (data) {
      // data: { encrypt_user_id, message }
      // 1. 搜索 encrypt_user_id
      // 2. 等待搜索结果加载
      // 3. 找到用户卡片
      // 4. 点击"打个招呼"按钮
      // 5. 如果有 message，执行自定义消息流程
      //    a. 等待"继续聊聊"按钮
      //    b. 点击"继续聊聊"
      //    c. 等待输入框 #drop-area
      //    d. 输入消息
      //    e. 点击发送
      // 返回 Promise({ success, error_msg })
    },

    searchByUserId: function (encryptUserId) {
      // 在搜索人才页搜索框输入 encryptUserId
      // 触发搜索
      // 等待结果加载
    },

    findCardByUserId: function (encryptUserId) {
      // 在搜索结果中匹配 encryptUserId
    },

    clickGreetButton: function (card) {
      // 找到 .long-btn text=打个招呼
      // 点击
    },

    sendCustomMessage: function (card, message) {
      // 等待"继续聊聊" -> 点击
      // 等待 #drop-area -> 输入消息
      // 找 .send-box button -> 点击发送
    }
  };
})();
```

实现要点：
- 搜索人才页 URL: `https://mall.51job.com/Revision/online/talent/search`
- 搜索输入框选择器需要实际调试确认（先用 `.search-input` 或类似选择器）
- 搜索结果卡片 `.card-item`，需要从中匹配 `encrypt_user_id`（可能需要从卡片链接或 data 属性提取）
- 打招呼按钮：`card.querySelector('.long-btn')` + 文本匹配"打个招呼"
- 自定义消息流程完全参考原项目 DOM 操作逻辑

- [ ] **Step 2: 在 content.js 中注册消息监听**

在 `content.js` 的 `chrome.runtime.onMessage.addListener` 中新增：

```javascript
if (message.action === 'execute_greeting') {
  window.JFGreetingExecutor.executeGreeting(message.data).then(function (result) {
    sendResponse({ success: true, result: result });
  }).catch(function (err) {
    sendResponse({ success: false, error: err.message });
  });
  return true;
}
```

- [ ] **Step 3: 在 manifest.json 注册 greeting-executor.js**

在 content_scripts 的第二个配置中，在 `resume-collector.js` 之后、`content.js` 之前添加 `"greeting-executor.js"`。

---

### Task 8: Chrome 插件 — background.js 打招呼流程控制

**Files:**
- Modify: `chrome-extension/background.js`

- [ ] **Step 1: 新增打招呼状态管理**

```javascript
// 在 state 对象中新增
greeting: {
  running: false,
  total: 0,
  done: 0,
  success: 0,
  failed: 0
}
```

- [ ] **Step 2: 新增消息处理**

在 `chrome.runtime.onMessage.addListener` 中新增：

```javascript
case 'start_greeting':
  // 从后端 GET /api/greeting-queue/pending 拉取队列
  // 找到51job tab或创建新tab导航到搜索人才页
  // 逐个发送 execute_greeting 到 tab
  // 每个完成后 POST /api/greeting-queue/report 回报结果
  // 全部完成后更新状态

case 'stop_greeting':
  state.greeting.running = false

case 'greeting_status':
  sendResponse({ success: true, greeting: state.greeting })
```

核心循环逻辑（伪代码）：
```
pending = fetch GET /api/greeting-queue/pending
for each item in pending:
  if !running: break
  result = chrome.tabs.sendMessage(tab.id, { action: 'execute_greeting', data: item })
  fetch POST /api/greeting-queue/report { id, success, error_msg }
  sleep random(2-5s)
```

---

### Task 9: Chrome 插件 — sidepanel UI 更新

**Files:**
- Modify: `chrome-extension/sidepanel.html`
- Modify: `chrome-extension/sidepanel.js`
- Modify: `chrome-extension/sidepanel.css`

- [ ] **Step 1: 在 sidepanel.html 新增打招呼区域**

在「采集控制」section 和「运行状态」section 之间新增：

```html
<section class="section section-greeting">
  <h2 class="section-title">自动打招呼</h2>
  <div class="form-row">
    <button id="startGreetingBtn" class="btn btn-primary btn-full">开始打招呼</button>
  </div>
  <div id="greetingProgress" class="hidden">
    <div class="progress-bar">
      <div id="greetingProgressBar" class="progress-fill"></div>
    </div>
    <div class="greeting-stats">
      <span>进度: <strong id="greetingDone">0</strong>/<strong id="greetingTotal">0</strong></span>
      <span>成功: <strong id="greetingSuccess">0</strong></span>
      <span>失败: <strong id="greetingFailed">0</strong></span>
    </div>
    <div class="form-row">
      <button id="stopGreetingBtn" class="btn btn-outline btn-full">停止</button>
    </div>
  </div>
</section>
```

- [ ] **Step 2: 在 sidepanel.js 新增打招呼逻辑**

```javascript
function startGreeting() {
  chrome.runtime.sendMessage({ action: 'start_greeting' }, (response) => {
    if (response && response.success) {
      $('greetingProgress').classList.remove('hidden');
      $('startGreetingBtn').classList.add('hidden');
      updateGreetingProgress(response.greeting);
    }
  });
}

function stopGreeting() {
  chrome.runtime.sendMessage({ action: 'stop_greeting' });
}

function updateGreetingProgress(g) {
  if (!g) return;
  $('greetingTotal').textContent = g.total;
  $('greetingDone').textContent = g.done;
  $('greetingSuccess').textContent = g.success;
  $('greetingFailed').textContent = g.failed;
  var pct = g.total > 0 ? (g.done / g.total * 100) : 0;
  $('greetingProgressBar').style.width = pct + '%';
  if (!g.running) {
    $('startGreetingBtn').classList.remove('hidden');
    $('greetingProgress').classList.add('hidden');
  }
}
```

- [ ] **Step 3: 在 sidepanel.css 中新增进度条样式**

```css
.progress-bar { width: 100%; height: 8px; background: #e5e7eb; border-radius: 4px; overflow: hidden; }
.progress-fill { height: 100%; background: #2563eb; transition: width 0.3s; }
.greeting-stats { display: flex; gap: 12px; font-size: 12px; margin-top: 8px; }
```

---

### Task 10: 集成测试 & 修复

- [ ] **Step 1: 后端 API 测试**

Run:
```bash
python -c "
from src.infrastructure.database import create_db_engine, get_session_factory
from src.services.greeting_queue_service import GreetingQueueService
engine = create_db_engine()
Session = get_session_factory(engine)
db = Session()
svc = GreetingQueueService(db)
# Test add
r = svc.add_to_queue([{'encrypt_user_id': 'test123', 'user_name': 'Test', 'job_id': 'j1', 'job_name': 'Job1', 'message': 'Hi'}])
print('add:', r)
# Test get
q = svc.get_queue()
print('queue:', q['total'], 'items')
# Test templates
t = svc.save_greeting_templates({'default': 'Hello', 'by_job': {}})
print('templates:', t)
db.close()
"
```

- [ ] **Step 2: 前端完整 build**

Run: `cd web-ui && npm run build`
Expected: 通过，无 TypeScript 错误

- [ ] **Step 3: 端到端手动测试**

1. 启动后端，打开 Web 控制台
2. 在招呼设置页配置招呼语
3. 在简历管理页勾选简历，点击「添加到招呼队列」
4. 切换到招呼队列 Tab，确认数据正确
5. 安装 Chrome 插件，打开 51job 页面
6. 在插件侧边栏点击「开始打招呼」
7. 观察是否自动搜索用户并发送打招呼

---

### 实现注意事项

1. **51job 搜索人才页 DOM 选择器**：Task 7 中的选择器（搜索框、结果卡片、encrypt_user_id 匹配方式）需要实际在浏览器中调试确认，计划中的选择器是初步估计
2. **搜索 encrypt_user_id 的方式**：可能需要通过 51job 的搜索 API 直接搜索，而非在页面搜索框中输入。需要调研 `https://mallapi.51job.com/mall-portal/resumeSearch/list` API 的参数
3. **速率限制**：每个打招呼之间必须随机延迟 2-5 秒，避免被检测为机器人
4. **错误恢复**：如果插件崩溃或页面关闭，队列中的 `sending` 状态项需要超时恢复为 `pending`（建议在 `get_pending` 中处理超过 5 分钟仍为 sending 的记录）
