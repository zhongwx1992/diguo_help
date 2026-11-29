import re
import sys
from time import sleep
import pyautogui
from package.screen import search_and_click_image,image_center_location,get_click_type_path,GAME_CENTER_LOCATION
from task_timer import print_status


class RoleSwitchRequested(BaseException):
    """重登录后发现允许切换的新角色，通知顶层重新加载配置。"""

    def __init__(self, role_name):
        self.role_name = role_name
        super().__init__(f"请求切换到角色: {role_name}")


def login_staus():
    """
    Purpose: 检测登录状态
    """
    return_to_login_location = image_center_location( get_click_type_path('return_to_login'),confidence=0.8) 

    if return_to_login_location!= (None, None):
        print("返回登录")
        search_and_click_image(click_type='return_to_login',clicks=2, interval=0.2, duration=0.2)
        return True
    else:    
        return False    



def login_again(role_server=968):
    """
    Purpose: 重新登录
    """
    ## 直接刷新网页 

    refresh_web_location = (94,97) 
    pyautogui.moveTo(refresh_web_location, duration=0.2)
    pyautogui.click()
    sleep(10)

    ## 检查是否有开服公告，有说明网页刷出来了，可以开始进入下一步，如果没有，那就继续重新刷网页 
    max_retries = 5
    retries = 0
    sleep_time = 10
    start_page_location = image_center_location( get_click_type_path('start_page'),confidence=0.8)     
    while start_page_location == (None, None) and retries < max_retries:
        retries += 1
        pyautogui.moveTo(refresh_web_location, duration=0.2)
        pyautogui.click()
        sleep(sleep_time)
        sleep_time += 3
        start_page_location = image_center_location( get_click_type_path('start_page'),confidence=0.8) 

    close_start_page_location = image_center_location( get_click_type_path('close_start_page'),confidence=0.8) 

    while close_start_page_location != (None, None):
        pyautogui.moveTo(close_start_page_location, duration=0.2)
        pyautogui.click()
        sleep(0.2)
        close_start_page_location = image_center_location( get_click_type_path('close_start_page'),confidence=0.8) 


    search_and_click_image(click_type='server_list',clicks=2, interval=0.2, duration=0.2)

    # server_list_location = image_center_location( get_click_type_path('server_list'),confidence=0.8) 
    # if server_list_location != (None, None):
    #     pyautogui.moveTo(server_list_location, duration=0.2)
    #     pyautogui.click()
    #     sleep(0.5)

    # 选大区
    role_server_path = f'chrome_automation_project/diguo/login/severs/{role_server}.png'    
    role_server_location = image_center_location( role_server_path,confidence=0.8) 

    if role_server_location == (None, None):
        ### 直接点击开始！
        print_status(f"未识别到大区 {role_server}，跳过选择大区") 

    else:
        pyautogui.moveTo(role_server_location, duration=0.2)
        pyautogui.click()
        sleep(0.5)
    # 增加识别是否选对了大区

    # 点击开始游戏
    search_and_click_image(click_type='start_game',clicks=2, interval=0.2, duration=0.2)
    sleep(2)
    
    exit_welcome_page_location = image_center_location( get_click_type_path('exit_welcome_page'),confidence=0.8) 
    
    while exit_welcome_page_location == (None, None):
        sleep(2)
        exit_welcome_page_location = image_center_location( get_click_type_path('exit_welcome_page'),confidence=0.8) 

    
    while exit_welcome_page_location != (None, None):
        pyautogui.moveTo(exit_welcome_page_location, duration=0.2)
        pyautogui.click()
        sleep(3)
        exit_welcome_page_location = image_center_location( get_click_type_path('exit_welcome_page'),confidence=0.8) 

    return 1 


# 登录全局配置：启动时由 main 从 role_config.py 的 login_info 分组写入
LOGIN_CONFIG = {
    'is_login_again': False,
    'login_interval': 60 * 10,
    'role_server': 968,
    'max_relogin_count': 2,  # 重新登录次数上限，未设置时默认最多 2 次
}

# 当前已执行的重新登录次数（整个进程生命周期内累加，不重置）
_relogin_count = 0

# 由 main 注入，重登录完成后校验当前角色，避免 login_service 反向依赖业务模块
_role_validator = None


def set_role_validator(validator):
    """注册重登录后的角色校验回调；None 表示未启用。"""
    global _role_validator
    _role_validator = validator


def verify_role_after_relogin():
    """重登录后执行角色校验；未注册回调时保持独立调试行为。"""
    if _role_validator is not None:
        _role_validator()


def set_login_config(**kwargs):
    """
    Purpose: 用 role_config.py 中的 login_info 更新全局登录配置
    :param kwargs: 只接收 LOGIN_CONFIG 中已知的键，其余（如账号密码）忽略
    """
    for key in LOGIN_CONFIG:
        if key in kwargs:
            LOGIN_CONFIG[key] = kwargs[key]


def return_login_exit(is_login_again=None, login_interval=None, role_server=None):
    """
    Purpose: 检测到返回登录图片时终止整个程序或按次数上限自动重登
    参数为 None 时使用全局登录配置（来源于 role_config.py 的 login_info）
    """
    global _relogin_count

    if is_login_again is None:
        is_login_again = LOGIN_CONFIG['is_login_again']
    if login_interval is None:
        login_interval = LOGIN_CONFIG['login_interval']
    if role_server is None:
        role_server = LOGIN_CONFIG['role_server']
    max_relogin_count = LOGIN_CONFIG['max_relogin_count']

    return_to_login_location = image_center_location(get_click_type_path('return_to_login'), confidence=0.8)
    if return_to_login_location != (None, None):
        print("检测到返回登录界面.是否重新登录?:", is_login_again)
        if is_login_again:
            if _relogin_count >= max_relogin_count:
                print(f"已达重新登录次数上限 {max_relogin_count} 次，程序退出")
                print_status("程序退出前任务状态")
                sys.exit(0)

            _relogin_count += 1
            print(f"第 {_relogin_count}/{max_relogin_count} 次重新登录，等待 {login_interval}s...")
            sleep(login_interval)
            login_again(role_server)
            verify_role_after_relogin()
        else:
            print_status("程序退出前任务状态")
            sys.exit(0)
    return 1


def refresh_web():
    """
    Purpose: 刷新网页
    """
    refresh_web_location = (94,97) 
    pyautogui.moveTo(refresh_web_location, duration=0.2)
    pyautogui.click()
    sleep(15)


if __name__ == "__main__":

    # 检查有没有出现重新登录按钮，有则重新登录


    # 刷新页面
    # refresh_web_location = (94,97) 
    # pyautogui.moveTo(refresh_web_location, duration=0.2)
    # pyautogui.click()
    # sleep(15)

    # 708 707 968
    login_again(role_server=964)



    # #刷新后 检测是否在开始游戏界面    
    # start_game_button = image_center_location( get_click_type_path('start_game_button'),confidence=0.8)
    # if start_game_button != (None, None):
    #     search_and_click_image(click_type='close_notice',clicks=2, interval=0.2, duration=0.2)
    #     sleep(1)        
    #     search_and_click_image(click_type='server_list',clicks=2, interval=0.2, duration=0.2)
    #     sleep(1)
    #     search_and_click_image(click_type='h705',clicks=2, interval=0.2, duration=0.2)
    #     sleep(1)
    #     search_and_click_image(click_type='start_game_button',clicks=2, interval=0.2, duration=0.2)
        
    #     if login_staus():
    #     #这里可能会登录失败，返回token过期，需要重新登录

    #     #判断一下，然后进入游戏
    #         print("登录失败，重新登录")

    