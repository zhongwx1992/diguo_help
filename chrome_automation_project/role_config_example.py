# -*- coding: utf-8 -*-
"""
角色配置模板（示例文件，供参考 / 可直接复制使用）

使用方式：
    1. 复制本文件为 role_config.py
       cp role_config_example.py role_config.py
    2. 在 role_config.py 中填写你自己的真实配置（角色名、参数、账号密码等）
    3. 运行 main.py，启动时会自动识别当前登录的角色并匹配 ROLE_CONFIG

说明：
    - role_config.py 已被 .gitignore 忽略，不会提交到 github，
      用于存放你个人的真实配置，避免信息泄漏。
    - 本示例文件 role_config_example.py 会提交到仓库，方便他人了解配置格式。

配置结构：
    每个角色是一个字典，按功能拆成多个分组（group）：
        rebel   叛军配置
        ship    跑船配置
        study   才艺学习配置
        honors  荣誉购买配置
        login_info  登录配置（账号、密码、大区号、重新登录间隔、是否自动重新登录、重登次数上限、
                    重登录后是否允许切换到其他已配置角色；allow_role_switch 缺省为 False）
        notify      通知配置（飞书机器人 webhook、通知事件白名单、冷却防刷屏）
    说明：account / password 仅作占位，请在 role_config.py 中填写真实值，勿提交到仓库。
          feishu_webhook 同理需替换为你自己的机器人地址。
"""

# ========== 角色配置表 ==========
ROLE_CONFIG = {
    '刷叛军弓兵才艺开船': {
        'rebel': {
            "send_rebel_list": [25, 26, 27, 28, 29],
            "num": 3,
            "is_attack_rebel": True,
        },
        'ship': {
            "is_active": True,
            "ship_interval": 23 * 60,
            "materials": '橙',
        },
        'study': {
            "study_active": True,
            "study_type": ['书房'],
        },
        'honors': {
            "buy_bamboo_slip": True,
            "buy_red_book_debris": True,
        },
        'login_info': {
            "account": "your_account",
            "password": "your_password",
            "role_server": 968,
            "role_server_name": "危机四伏",
            "login_interval": 60*10,
            "is_login_again": True,
            "max_relogin_count": 2,
            "allow_role_switch": True
        },
        'notify': {
            "enabled": True,                               # 通知总开关，False 关闭所有通知
            "channel": ["feishu"],                         # 通知渠道，可多选：feishu
            # 飞书群机器人地址：只替换 <...> 里的 token，前缀保持不变
            # 获取方式：飞书群 → 群设置 → 群机器人 → 添加机器人 → 自定义机器人 → 复制 webhook
            "feishu_webhook": "https://open.feishu.cn/open-apis/bot/v2/hook/<替换为你的机器人token>",
            "notify_events": ["rebel_done", "daily_done"], # 要通知的事件，空列表=全部事件
            "cooldown_seconds": 30 * 60                    # 同一事件冷却时间（秒），默认30分钟防刷屏
        }
    },
    '刷叛军骑兵才艺不开船': {
        'rebel': {
            "send_rebel_list": [28, 29],
            "num": 4,
            "is_attack_rebel": True,
        },
        'ship': {
            "is_active": True,
            "ship_interval": 23 * 60,
            "materials": '橙',
        },
        'study': {
            "study_active": True,
            "study_type": ['棋室'],
        },
        'honors': {
            "buy_bamboo_slip": True,
            "buy_red_book_debris": False,
        },
        'login_info': {
            "account": "your_account",
            "password": "your_password",
            "role_server": 964,
            "role_server_name": "至尊海王",
            "login_interval": 60*10,
            "is_login_again": True,
            "max_relogin_count": 2,
            "allow_role_switch": True
        },
        'notify': {
            "enabled": True,
            "channel": ["feishu"],
            "feishu_webhook": "https://open.feishu.cn/open-apis/bot/v2/hook/你的webhook",
            "notify_events": ["rebel_done", "daily_done"],
            "cooldown_seconds": 30 * 60
        }
    },
    '不刷叛军骑兵才艺开船': {
        'rebel': {
            "send_rebel_list": [28, 29],
            "num": 4,
            "is_attack_rebel": True,
        },
        'ship': {
            "is_active": False,
            "ship_interval": 23 * 60,
            "materials": '橙',
        },
        'study': {
            "study_active": True,
            "study_type": ['棋室'],
        },
        'honors': {
            "buy_bamboo_slip": True,
            "buy_red_book_debris": False,
        },
        'login_info': {
            "account": "your_account",
            "password": "your_password",
            "role_server": 964,
            "role_server_name": "至尊海王",
            "login_interval": 15*60,
            "is_login_again": True,
            "max_relogin_count": 2,
            "allow_role_switch": True
        },
        'notify': {
            "enabled": True,
            "channel": ["feishu"],
            "feishu_webhook": "https://open.feishu.cn/open-apis/bot/v2/hook/你的webhook",
            "notify_events": ["rebel_done", "daily_done"],
            "cooldown_seconds": 30 * 60
        }
    }
}