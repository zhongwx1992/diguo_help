# -*- coding: utf-8 -*-
"""
消息通知模块：把任务进度推送到飞书群机器人（后续可扩展微信等渠道）。

设计原则：
- best-effort：任何发送失败只打日志，绝不抛出异常、绝不影响游戏自动化主流程。
- 防骚扰：同一事件在 cooldown_seconds 内只发一次，避免日常循环刷屏。
- 配置驱动：全部配置来自 role_config.py 的 notify 分组，由 set_notify_config 写入。

当前支持的事件（event 参数）：
    rebel_done   叛军打满（连续取消 10 次判定完成）
    daily_done   一轮日常任务全部完成
    （后续可扩展 relogin / exit 等）
"""
import re
import time
from datetime import datetime


# 飞书自定义机器人 webhook 的合法格式：
# https://open.feishu.cn/open-apis/bot/v2/hook/<token>
_FEISHU_WEBHOOK_RE = re.compile(
    r'^https://open\.feishu\.cn/open-apis/bot/v2/hook/[A-Za-z0-9_\-]+$'
)
# 常见占位符关键词：命中即视为"未正确填写"
_PLACEHOLDER_KEYWORDS = (
    '替换为你的webhook', '替换', '你的webhook', 'your_webhook', 'your-webhook',
    'yourwebhook', 'xxxx', 'xxx', 'todo', 'example', 'placeholder', '占位',
    '请填写', '请输入',
)

# webhook 校验失败的警告只打一次，避免日常循环刷屏
_webhook_invalid_warned = False


# 全局通知配置：启动时由 main 从 role_config.py 的 notify 分组写入
NOTIFY_CONFIG = {
    'enabled': False,             # 总开关，False 时所有通知静默跳过
    'channel': ['feishu'],        # 通知渠道，可多选：feishu / wechat(后续)
    'feishu_webhook': '',         # 飞书自定义机器人 webhook 地址
    'notify_events': [],          # 要通知的事件白名单；空列表 = 全部事件都通知
    'cooldown_seconds': 30 * 60,  # 同一事件冷却时间（秒），默认 30 分钟
    'role': '',                   # 当前角色名，用于消息里标注
}

# 各事件上次发送时间戳，用于冷却去重
_last_sent_ts = {}


def set_notify_config(**kwargs):
    """
    Purpose: 用 role_config.py 中的 notify 分组更新全局通知配置
    :param kwargs: 只接收 NOTIFY_CONFIG 中已知的键，其余忽略
    """
    global _webhook_invalid_warned
    for key in NOTIFY_CONFIG:
        if key in kwargs:
            NOTIFY_CONFIG[key] = kwargs[key]
    # 配置变更后重置一次性警告标记，让新配置有机会重新校验
    _webhook_invalid_warned = False


def _is_valid_feishu_webhook(webhook) -> bool:
    """
    校验飞书 webhook 是否为"已正确填写"的合法地址。
    空值 / None / 占位符 / 非字符串 / 格式不符 均返回 False。
    任何异常都吞掉，返回 False，绝不影响主流程。
    """
    global _webhook_invalid_warned
    try:
        if not isinstance(webhook, str):
            return False
        url = webhook.strip()
        if not url:
            return False
        # 命中占位符关键词 → 视为未填写
        low = url.lower()
        for kw in _PLACEHOLDER_KEYWORDS:
            if kw.lower() in low:
                return False
        # 格式校验
        if not _FEISHU_WEBHOOK_RE.match(url):
            return False
        return True
    except Exception:
        return False


def _cooldown_pass(event: str) -> bool:
    """同一事件在冷却期内返回 False（跳过发送），通过时刷新时间戳"""
    cd = NOTIFY_CONFIG.get('cooldown_seconds', 30 * 60)
    if cd <= 0:
        return True
    now = time.time()
    last = _last_sent_ts.get(event, 0)
    if now - last < cd:
        return False
    _last_sent_ts[event] = now
    return True


def _build_text(title: str, message: str) -> str:
    now_str = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
    role = NOTIFY_CONFIG.get('role') or ''
    lines = []
    if title:
        lines.append(title)
    body = message
    if role:
        body = f"[{role}] {body}"
    lines.append(body)
    lines.append(f"—— {now_str}")
    return "\n".join(lines)


def _send_feishu(webhook, text: str) -> bool:
    """发送飞书消息。webhook 未填/占位符/格式错时静默跳过（仅首次打警告），绝不抛异常。"""
    global _webhook_invalid_warned
    if not _is_valid_feishu_webhook(webhook):
        if not _webhook_invalid_warned:
            _webhook_invalid_warned = True
            # 只打一次警告，不泄露完整 webhook
            preview = (webhook[:30] + '...') if isinstance(webhook, str) and webhook else str(webhook)
            print(f"[notify] ⚠️ feishu_webhook 未正确配置（当前值: {preview}），飞书通知已跳过。"
                  f"请在 role_config.py 的 notify.feishu_webhook 填入真实机器人地址")
        return False
    try:
        import requests  # 延迟导入，避免通知依赖影响主程序启动
        resp = requests.post(
            webhook,
            json={'msg_type': 'text', 'content': {'text': text}},
            timeout=5,
        )
        ok = resp.status_code == 200
        if not ok:
            print(f"[notify] 飞书返回非 200: {resp.status_code} {resp.text[:200]}")
        return ok
    except Exception as e:
        print(f"[notify] 飞书发送异常: {e}")
        return False


def is_feishu_ready() -> bool:
    """对外查询：当前飞书 webhook 是否已正确配置（供启动时诊断打印）。永不抛异常。"""
    try:
        return _is_valid_feishu_webhook(NOTIFY_CONFIG.get('feishu_webhook'))
    except Exception:
        return False


def notify(message: str, title: str = '', event: str = None):
    """
    发送一条通知（best-effort，永不抛异常）。

    :param message: 消息正文
    :param title:   标题，飞书纯文本里作为首行展示
    :param event:   事件名，用于冷却去重和事件白名单过滤；None 表示不走白名单/冷却
    """
    try:
        if not NOTIFY_CONFIG.get('enabled'):
            return

        # 事件白名单过滤：配置了白名单且当前事件不在其中 → 跳过
        events = NOTIFY_CONFIG.get('notify_events') or []
        if event and events and event not in events:
            return

        # 冷却去重（仅对命名事件生效）
        if event and not _cooldown_pass(event):
            return

        text = _build_text(title, message)
        channels = NOTIFY_CONFIG.get('channel') or []
        for ch in channels:
            try:
                if ch == 'feishu':
                    _send_feishu(NOTIFY_CONFIG.get('feishu_webhook', ''), text)
                # 其它渠道（微信等）后续在此扩展
                else:
                    print(f"[notify] 未知渠道: {ch}")
            except Exception as e:
                print(f"[notify] 渠道 {ch} 发送失败: {e}")
    except Exception as e:
        # 最外层兜底：通知模块任何异常都不能影响游戏自动化主流程
        print(f"[notify] 通知模块异常: {e}")
