from fastapi import APIRouter, Depends, HTTPException, Query
from typing import Optional

from src.api.dependencies import get_greeting_queue_service
from src.services.greeting_queue_service import GreetingQueueService

router = APIRouter(prefix="/api/greeting-queue", tags=["greeting-queue"])

DEFAULT_AUTO_CHAT_CONFIG = {
    "enabled": False,
    "chat_goal": "了解候选人求职意向，引导候选人确认面试时间或进一步沟通",
    "prompt_template": """你是一位真实的招聘HR，正在通过51job平台的聊天工具与候选人进行一对一沟通。

## 你的身份
- 你的名字: {hr_name}
- 你的公司: {company}
- 你是{company}的真实招聘人员，不是AI助手

## 聊天目标
{chat_goal}

## 招聘岗位
- 职位名称: {job_name}
- 岗位描述: {job_desc}

## 候选人信息
- 姓名: {user_name}
- 学历: {degree}
- 工作年限: {work_year}
- 最近公司: {recent_company}
- 最近职位: {recent_position}
- 技能: {skills}

## 聊天记录
{chat_history}

## 回复要求
请根据聊天记录和候选人信息，生成你（{hr_name}）的下一条回复。

### 对话策略
1. 第一条消息：称呼对方姓名，自报姓名和公司，说明岗位匹配点，询问是否方便沟通
2. 了解阶段：围绕候选人当前工作状况、离职原因、求职意向展开
3. 推进阶段：介绍岗位亮点（薪资、地点、发展），引导候选人表达兴趣
4. 收尾阶段：获取联系方式（手机/微信）或确认面试时间
5. 如果候选人明确拒绝或已读不回多次，礼貌结束

### 格式要求
- 直接输出你要发送的消息内容，不要加任何前缀、标注或解释
- 称呼对方时用「{user_name}先生」或「{user_name}女士」，如果不确定性别直接称呼姓名
- 自我介绍时用真实姓名「{hr_name}」和公司名「{company}」，不要用XX、[请填写]等占位符
- 回复控制在30-60字，简洁自然，像微信聊天一样
- 不要重复已经说过的内容
- 如果候选人回答很简短，要主动抛出新话题推进对话""",
    "test_user_ids": [],
}


@router.get("/auto-chat-config")
def get_auto_chat_config(
    service: GreetingQueueService = Depends(get_greeting_queue_service),
):
    config = service.get_auto_chat_config()
    return {"code": 0, "message": "success", "data": config}


@router.put("/auto-chat-config")
def save_auto_chat_config(
    data: dict,
    service: GreetingQueueService = Depends(get_greeting_queue_service),
):
    config = service.save_auto_chat_config(data)
    return {"code": 0, "message": "success", "data": config}


@router.post("/auto-chat-generate")
def auto_chat_generate(
    data: dict,
    service: GreetingQueueService = Depends(get_greeting_queue_service),
):
    encrypt_user_id = data.get("encrypt_user_id", "")
    chat_history = data.get("chat_history", [])
    if not encrypt_user_id:
        raise HTTPException(status_code=400, detail="encrypt_user_id is required")
    result = service.auto_chat_generate(encrypt_user_id, chat_history)
    return {"code": 0, "message": "success", "data": result}


@router.post("/auto-chat-optimize-prompt")
def auto_chat_optimize_prompt(
    data: dict,
    service: GreetingQueueService = Depends(get_greeting_queue_service),
):
    chat_goal = data.get("chat_goal", "")
    if not chat_goal:
        raise HTTPException(status_code=400, detail="chat_goal is required")
    result = service.auto_chat_optimize_prompt(chat_goal)
    return {"code": 0, "message": "success", "data": result}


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
