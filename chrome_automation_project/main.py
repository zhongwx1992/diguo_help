
import sys
from math import fabs
from time import sleep
import pyautogui
from pyautogui import ImageNotFoundException
import random
#from package.attacked import get_attacked_locations,ATTACKED_LOCATIONS
from package.screen import PRIMARY_MONITOR_INFO, GAME_CENTER_LOCATION, get_ingore_region,calculate_distance,image_center_location, search_and_click_image,get_click_type_path
from package.region import primary_region_to_screen_region
from change_map import return_to_holy_place,is_in_holy_place
from city_function import get_online_reward,rebuild_main_city,get_dock_order,get_free_honors,get_study_art,get_every_battle,get_strength,get_login_character_info
from pynput import keyboard
from datetime import datetime
from login_service import login_staus,return_login_exit,set_login_config,set_role_validator,RoleSwitchRequested
from notify import notify,set_notify_config,is_feishu_ready
from task_timer import TASK_REBEL_START, TASK_REBEL_FULL, get_last_success, mark_success, print_status, register_status_persistence, set_status_context

# ========== 加载角色配置（优先私有 role_config.py，缺失则回退示例） ==========
try:
    from role_config import ROLE_CONFIG
except ModuleNotFoundError as e:
    # 仅当 role_config.py 本身不存在时才回退；其它错误（语法、内部导入失败等）照常抛出
    if e.name != 'role_config':
        raise
    from role_config_example import ROLE_CONFIG
    print("⚠️ 未找到 role_config.py，已加载示例配置 role_config_example.py")
    print("   请复制 role_config_example.py 为 role_config.py 并填写真实配置")



# 全局变量
DRAG_IGNORE_POSITION = (0,0)
# 游戏基础单元大小
#GAME_UNIT_SIZE = (140,70)
GAME_UNIT_SIZE = (124,80)

# 叛军搜索置信度
REBEL_SEARCH_CONFIDENCE = 0.9
# 叛军搜索区域 ，为了防止出现意外进行了阉割，仅保留了搜索区域，避免误触
# ( 游戏单元的宽度 // 2 + 5, 浏览器标题高度 + 游戏单元的高度 * 2 , 游戏屏幕宽度 - 游戏单元的宽度 * 1.5  )
REBEL_SEARCH_REGION = (70, 318, 1165,440)

DIRECTION_LIST = ['north','northeast','southeast','southwest','northwest','west','east','south']
DIRECTION_LIST_INDEX = random.randint(0, 7)
ATTACKED_LOCATIONS=[]

REBEL_ATTACKED_NUMBER = 0
REBEL_ATTACKED_CANCAL_NUMBER = 0

def rebuild_and_back_to_holy_place(active=True):
    """
    Purpose: 重建城市并回到圣域
    """
    if rebuild_main_city():
        print("检测到被攻击，重建主城，并回圣域")
        return_to_holy_place(active=active)
        return True
    else:
        #print("未检测到被攻击，继续")
        return False

def get_attacked_locations( rebel_location ):
    """
    获取已经攻击过的叛军坐标列表
    """
    global ATTACKED_LOCATIONS
    # 这是获取到的，需要下次点击的位置
    x , y = rebel_location

    if len(ATTACKED_LOCATIONS) > 0:
        # 计算攻击之后位置和之前攻击位置的距离，推算出本次攻击之后，历史攻击过位置的相对坐标
        for index, i in enumerate(ATTACKED_LOCATIONS):
            b_x , b_y = i
            ATTACKED_LOCATIONS[index] = (2 * b_x - x, 2 * b_y - y)

    # 这里加入的，应该是游戏屏幕中心的坐标了，因为这是攻击之后的位置

    ATTACKED_LOCATIONS.append(GAME_CENTER_LOCATION['location'])
    #print("-------------------------")
    #print("本次找到攻击目标：", (x,y))
    print("-------------------------\n" ,"已攻击过目标：", ATTACKED_LOCATIONS, "总数量：", len(ATTACKED_LOCATIONS))
    return ATTACKED_LOCATIONS

def drag_screen(direction: str, x_distance=0, y_distance=0, duration=0.7):
    """
    拖动屏幕
    :param direction: 拖动方向，'west' 向西，'east' 向东，'north' 向北，'south' 向南，
    'northeast' 东北，'southeast' 东南，'northwest' 西北，'southwest' 西南
    :param distance: 拖动距离（像素）
    :param duration: 拖动持续时间（秒）
    :return: 拖动的像素差异 (dx, dy)
    """
    
    x_distance = 4*GAME_UNIT_SIZE[0]
    y_distance = 3*GAME_UNIT_SIZE[1]

    center_x, center_y = GAME_CENTER_LOCATION['location']
    # 移动鼠标到屏幕中心
    pyautogui.moveTo(center_x,center_y, duration=0.2)
    # 计算拖动方向
    dx, dy = 0, 0
    if direction == 'west':
        dx = x_distance
    elif direction == 'east':
        dx = -x_distance
    elif direction == 'north':
        dy = y_distance
    elif direction == 'south':
        dy = -y_distance

    elif direction == 'northeast':
        dx = -x_distance
        dy = y_distance
    elif direction == 'southeast':
        dx = -x_distance
        dy = -y_distance
    elif direction == 'northwest':
        dx = x_distance
        dy = y_distance
    elif direction == 'southwest':
        dx = x_distance
        dy = -y_distance
    

    print("游戏中心坐标：", center_x, center_y) 
    print("拖动前坐标：", pyautogui.position())
    # 执行拖动操作
    pyautogui.mouseDown(button='left')
    pyautogui.dragRel(dx, dy, duration=duration, button='left')
    pyautogui.mouseUp(button='left')
    
    #需要拿这个坐标去做判断
    after_x, after_y = pyautogui.position()

    drag_info = {
        'deta': (dx,dy),
        'after_drag': (after_x,after_y),
        # 其实就是游戏屏幕中心
        'before_drag': (center_x,center_y)  
    }
    global DRAG_IGNORE_POSITION
    DRAG_IGNORE_POSITION = (after_x,after_y)

    return drag_info



# 直接固化坐标，避免每次都计算
def is_ingore_rebel(x=0 , y=0):
    """
    判断输入的坐标是否在禁止区域
    输入的坐标必须非None
    在的话返回 True 不在返回 False
    """
    # 判断坐标是否在滑动坐标前的 禁止区域
    is_drag_ingore = False
    is_game_center_ingore = False
    is_attacked = False
    
    # 判断坐标是否在已经攻击过的区域内
    print(f"禁止攻击区域判断 - 本次攻击坐标：({x},{y})")
    print(f"禁止攻击区域判断 - 已经攻击过的坐标：{ATTACKED_LOCATIONS}")

    if len(ATTACKED_LOCATIONS) > 0:
        for i in ATTACKED_LOCATIONS:
            #判断 x y 是不是在这个忽视区域
            last_ingore = get_ingore_region(i[0],i[1])
            a = last_ingore['a']
            b = last_ingore['b']
            c = last_ingore['c']
            if int(x) < b[0] and int(x) > a[0] and int(y) < c[1] and int(y) > b[1]:
                is_attacked = True
                break


    if DRAG_IGNORE_POSITION != (0,0):
        drag_ingore = get_ingore_region(DRAG_IGNORE_POSITION[0],DRAG_IGNORE_POSITION[1])       
        a = drag_ingore['a']
        b = drag_ingore['b']
        c = drag_ingore['c']
        if int(x) < b[0] and int(x) > a[0] and int(y) < c[1] and int(y) > b[1]:
            is_drag_ingore = True

    # 判断坐标是否在游戏屏幕中心的禁止区域
    a = GAME_CENTER_LOCATION['a']
    b = GAME_CENTER_LOCATION['b']
    c = GAME_CENTER_LOCATION['c']
    # 区域限制
    if int(x) < b[0] and int(x) > a[0] and int(y) < c[1] and int(y) > b[1]:
        #print("坐标在区域内")
        is_game_center_ingore = True
    
    print(f"坐标：({x},{y}) \n 游戏中心坐标：{is_game_center_ingore} \n 滑动坐标前：{is_drag_ingore} \n 已经攻击过：{is_attacked}")
    # 两个都返回false最终才能通过
    if is_game_center_ingore or is_drag_ingore or is_attacked:
        return True
    else:
        return False


# 这个函数现在没用到了
def search_rebel(search_level):
    """
    搜索叛军并返回可直接使用的攻击坐标，因为叛军的寻找是通过等级的小圆圈数字，所以最后需要微调一下y的坐标
    :param search_level: 叛军等级
    :return: (x, y) 可直接用于攻击的坐标，未找到返回None
    """
    level_path = f'chrome_automation_project/diguo/rebel/{search_level}.png'

    rebel_x, rebel_y = image_center_location(level_path, region=primary_region_to_screen_region(REBEL_SEARCH_REGION,PRIMARY_MONITOR_INFO),confidence=REBEL_SEARCH_CONFIDENCE)
    
    if rebel_x is None or rebel_y is None:
        print(f"未找到叛军图像: {search_level}")
        return None
    if is_ingore_rebel(rebel_x,rebel_y):
        print(f"找到的叛军在中心区域内: {search_level}")
        return None

    attack_x = rebel_x
    attack_y = rebel_y - 25
    pyautogui.moveTo(attack_x, attack_y, 1)
    print(f"移动成功，找到叛军: ({attack_x}, {attack_y})")
    return attack_x, attack_y



def is_aim_rebel(search_level):
    """
    输入叛军等级，判断打开的是否是该等级叛军
    :param level: 叛军等级
    :return: True 是该等级叛军， False 不是该等级叛军
    """
    level_path = f'chrome_automation_project/diguo/rebel/info/{search_level}.png'
    location = image_center_location(image_path=level_path,confidence=0.9)        
    aim_reblel = location != (None, None)
    #print("结果: ",location)
    #pyautogui.moveTo(location[0], location[1])
    return aim_reblel


def search_best_rebel(search_level):
    """
    搜索叛军并返回所有匹配的叛军坐标列表
    :param search_level: 叛军等级
    返回距离中心点最近的叛军坐标
    :return: 返回最优攻击坐标，未找到返回 (None,None)
    """
    level_path = f'chrome_automation_project/diguo/rebel/level/{search_level}.png'
    
    try:
        # 尝试获取所有匹配位置
        all_locations = pyautogui.locateAllOnScreen(
            level_path,
            confidence=REBEL_SEARCH_CONFIDENCE,
            region=primary_region_to_screen_region(REBEL_SEARCH_REGION,PRIMARY_MONITOR_INFO)
        )
        rebel_coords = []
        # 遍历所有找到的叛军图像
        for location in all_locations:
            # 获取屏幕坐标
            screen_x, screen_y = pyautogui.center(location)
            # 转换为相对于主显示器的坐标
            primary = PRIMARY_MONITOR_INFO
            primary_x = (screen_x - primary.x) // 2
            primary_y = (screen_y - primary.y) // 2
            # 计算可直接用于攻击的坐标
            attack_x = primary_x
            attack_y = primary_y - 25

            # 检查是否位于 禁止命中区域
            is_ingore = is_ingore_rebel(attack_x,attack_y)
            
            if (attack_x, attack_y) in rebel_coords or is_ingore: 
                print(f" ({attack_x}, {attack_y}) 坐标重复。 {is_ingore} 在禁止区域内")
                continue

            sort_key = calculate_distance((attack_x,attack_y),GAME_CENTER_LOCATION['location'])
            rebel_coords.append((attack_x, attack_y , sort_key))
            # 调试使用
            # pyautogui.moveTo(attack_x, attack_y, 2)
            # print(f"移动成功，找到叛军: ({attack_x}, {attack_y})")

        if rebel_coords == []:
            print(f"未找到符合条件的 {level_path} 叛军")
            return (None,None)
        
        # 按sort_key排序，使距离中心点最近的叛军排在前面
        # print('排序前:', rebel_coords)
        rebel_coords = sorted(rebel_coords, key=lambda x: x[2])
        #(int(rebel_coords[0][0]), int(rebel_coords[0][1]))
        # print('排序后:', rebel_coords)
        return (int(rebel_coords[0][0]), int(rebel_coords[0][1])) 

    except ImageNotFoundException:
        # 完全未找到匹配项时进入此分支
        print(f"未找到: {search_level} 叛军")
        all_locations = None
        return (None,None)
        
    except Exception as e:
        # 其他异常处理（如截图失败、路径错误等）
        print(f"发生未知错误: {str(e)}")
        return (None,None)




def is_back_home():
    """
    Purpose: 检查地图是否还在圣域，如果在就继续，不在返回主城所在位置
    """
    holy_place_region = (620, 230, 120, 50)
    holy_place_path = 'chrome_automation_project/diguo/location/holy_place.png'
    is_in_holy_place = image_center_location(holy_place_path,primary_region_to_screen_region( holy_place_region,PRIMARY_MONITOR_INFO )) != (None, None)

    # 在圣域不用管，出了圣域需要回到主城
    if is_in_holy_place:
        return False
    else:
        print("回到主城")
        global DIRECTION_LIST_INDEX
        DIRECTION_LIST_INDEX = DIRECTION_LIST_INDEX + 1
        search_and_click_image(click_type='back_home', clicks=1, interval=0.2, duration=0.2)
        return True

# 攻击叛军选择将领坐标
GENERALS_SEARCH = [(520,369,310,70), (520,369 + 71 * 1,310,70), (520,369 + 71 * 2,310,70), (520,369 + 71 * 3,310,70)]

def choice_attack_genelral_new(num=1):
    """
    返回值为 True 代表将领就绪
    reload_list 补兵按钮坐标集合
    generals_list 将领坐标集合
    TODO: 多人选择逻辑
    """
    select_path = f'chrome_automation_project/diguo/generals/select.png'
    rest_available_path = f'chrome_automation_project/diguo/generals/available.png'
    unavailable_path = f'chrome_automation_project/diguo/generals/unavaliable.png'
    reload_button_path = 'chrome_automation_project/diguo/generals/reload.png'

    generals_list = [(734,400),(734,470),(734,540),(734,610)]
    ## 补兵按钮
    reload_list = [(790,425),(790,495),(790,565),(790,635)]
    '''
    1号位置四个坐标
    (520,369) (830,369)
    (520,440) (830,440)
    '''    
    # 按顺序找到第一个处于休息状态的将领
    all_rest = []

    while all_rest == []:
        # 检测将领是否就绪
        #####  打开页面之后检测是否有选中将领，不管有没有都取消选中
        is_select = image_center_location(select_path)
        if is_select != (None, None):
            #print("取消默认将领")
            pyautogui.click(x=is_select[0], y=is_select[1],duration=0.2, clicks=1, interval=0.2)
        
        for index, a in enumerate(GENERALS_SEARCH[0:num]):
            rest_location = image_center_location(rest_available_path,primary_region_to_screen_region(a,PRIMARY_MONITOR_INFO))
            if rest_location != (None, None):
                all_rest = [rest_location[0] , rest_location[1], index]
                #print("找到第： ", index + 1 ," 个将领")
                # 找到可用将领之后退出循环
                break

        if all_rest == []:
            print("无可用将领，等待回兵。。。")
            # 攻击之后选择等待将领就绪页面直接消失，这里应该是检测是否还在攻击页面，如果是，就继续，如果不是就结束这个函数
            if not is_attack_page_alive():
                return False
            sleep(3)
        
    pyautogui.click(x=all_rest[0],y=all_rest[1],duration=0.2, clicks=1, interval=0.2)
    return True

# 将领补兵坐标
GENERALS_RELOAD = [(515,405,325,75), (515,480,325,75), (515,550,325,75), (515,625,325,75)]
def reload_rebel(num):
    """
    Purpose: 补兵
    1号位置四个坐标
    (520,369) (830,369)
    (520,440) (830,440)
    """
    # 英雄页面补兵按钮坐标
    reload_list = [(793,459),(793,532),(793,603),(793,676)]

    # 四个将领的搜索区域，目前只给一个
    search_and_click_image(click_type='hero_select', clicks=2, interval=0.2, duration=0.2)
    for reload_location in reload_list[0:num]:
        pyautogui.click(x=reload_location[0], y=reload_location[1],duration=0.2, clicks=1, interval=0.2)
    # 退出补兵将领页面
    while image_center_location( image_path=get_click_type_path('oncall') ) != (None, None):
        search_and_click_image(click_type='backspace', clicks=1, interval=0.2, duration=0.2)
    return 1


def is_attack_page_alive():
    """
    查看攻打叛军页面是否正常还在，如果还在说明攻击失败，那么取消攻击
    :return: True 页面还在， False 完成攻击动作
    """
    sleep(0.5)
    level_path = f'chrome_automation_project/diguo/rebel/info/attack_page.png'
    location = image_center_location(image_path=level_path,confidence=0.8)        
    page_alive = location != (None, None)
    #print("攻击失败：", page_alive)
    return page_alive

def attack_rebel(coords,level,num):
    """
    攻击叛军，这个函数只承担攻击的功能, 给一个坐标，然后过去攻击，可能成功也可能失败
    :param coords: 叛军坐标元组 (x, y) 或 None
    :return: 这里只需要返回攻击状态就可以 
    """
    if coords is None:
        #print("未找到叛军，无法攻击")
        return 0
    
    # 点击进入叛军页面
    pyautogui.click( x=coords[0], y=coords[1] ,button='left', clicks=1, interval=0.2, duration=0.3)
    # 点击就加入攻击过位置
    get_attacked_locations(coords)

    # 错误点击区域地图适配
    region_map = 'chrome_automation_project/diguo/region_map.png'
    is_click_region_map = image_center_location(image_path=region_map,confidence=0.9) != (None, None)        
    if is_click_region_map:
        print("点击错误区域地图，取消攻击")        
        search_and_click_image(click_type='backspace', clicks=1, interval=0.2, duration=0.2)
        drag_screen(direction=DIRECTION_LIST[DIRECTION_LIST_INDEX % 8])
        return 0

    # 叛军身份判断，判断是否是该等级叛军
    if is_aim_rebel(level):
        #print("找到叛军，开始攻击")
        # 添加进攻按钮点击功能
        search_and_click_image(click_type ='reble_info_attack', clicks=1, interval=0.2, duration=0.2)
        # 选择主将
        choice_attack_genelral_new(num)

        # 确认攻击
        search_and_click_image(click_type='rel_attack', clicks=1, interval=0.2, duration=0.2)
        global REBEL_ATTACKED_NUMBER, REBEL_ATTACKED_CANCAL_NUMBER

        if is_attack_page_alive():
            print("攻击错误，取消攻击")
            # is_click_rebel_used_up = image_center_location(get_click_type_path('rebel_used_up'),confidence=0.9) != (None, None)        
            # if is_click_rebel_used_up:
            #     print("点击到了叛军已用完300额度")
            #     REBEL_ATTACKED_NUMBER = 300
            search_and_click_image(click_type='reble_info_cancel', clicks=1, interval=0.2, duration=0.2)
            REBEL_ATTACKED_CANCAL_NUMBER += 1
            print("连续取消攻击叛军",REBEL_ATTACKED_CANCAL_NUMBER,"次")
            if REBEL_ATTACKED_CANCAL_NUMBER >= 10:
                print("连续取消攻击叛军10次，判定叛军已打满")
            return 0
        REBEL_ATTACKED_NUMBER = REBEL_ATTACKED_NUMBER + 1
        REBEL_ATTACKED_CANCAL_NUMBER = 0
        return 1
    else:
        # 找错了，要取消，点击取消按钮
        print("找到的叛军不是目标叛军，取消攻击")
        search_and_click_image(click_type='reble_info_cancel', clicks=1, interval=0.2, duration=0.2)
        return 0



# 清剿叛军逻辑
def cycle_attack(send_rebel_list,num):
    """
    Purpose: 清剿叛军
    : send_rebel_list: 叛军等级列表，可以传入多个等级
    : num 代表打的次数
    """

    return_login_exit()

    rebel_list = sorted(send_rebel_list, reverse=True)
    #print("当前需要清剿的叛军等级：",rebel_list)

    for i in rebel_list:
        location = search_best_rebel(i)
        #print("找到 ", i ," 的叛军坐标：",location)
        if location != (None,None):
            rebel_location_list = ( location, i )
            break
        else:
            rebel_location_list = ((None,None),None)
    
    rebel_locaiton = rebel_location_list[0]
    rebel_level = rebel_location_list[1]

    if rebel_locaiton == (None, None):
        #print("未找到叛军，移动屏幕")
        # 点击到了资源采集
        get_resource = 'chrome_automation_project/diguo/get_resource/get_resource.png'
        is_click_get_resource = image_center_location(image_path=get_resource,confidence=0.9) != (None, None)        
        if is_click_get_resource:
            #print("点击到了资源采集，取消攻击")
            search_and_click_image(click_type='cancel_get_resource', clicks=1, interval=0.2, duration=0.2)
        # 增加异常处理 ，退出攻打叛军页面
        search_and_click_image(click_type='exit', clicks=1, interval=0.2, duration=0.2)
        drag_screen(direction=DIRECTION_LIST[DIRECTION_LIST_INDEX % 8])    
        global ATTACKED_LOCATIONS
        ATTACKED_LOCATIONS=[]
        if rebuild_and_back_to_holy_place(active=True):
            reload_rebel(num)
        sleep(1)
        # 拖动鼠标之后上一个叛军还是会被选中
        #移动后需要 判断是否还在圣域
        is_back_home()  
    else:
        attack_rebel(rebel_locaiton,rebel_level,num)
        



def _run_daily_tasks(is_active=True, materials='橙', study_active=False, study_type=['琴室'], buy_bamboo_slip=False, buy_red_book_debris=False):
    """
    统一入口：执行所有"日常任务"（跑船 + 在线奖励 + 荣誉 + 才艺学习）
    
    每个任务独立 try/except，任一失败不影响其他。
    开关控制：跑船受 is_active 控制，才艺学习受 study_active 控制，
    领奖励/荣誉始终执行（轻量操作）。
    
    :param is_active: 是否执行跑船
    :param materials: 跑船使用的材料颜色，可选 '蓝' '紫' '橙' '红'
    :param study_active: 是否执行才艺学习
    :param study_type: 才艺类型列表
    """
    print(f"【日常任务】开始执行（跑船{'开启' if is_active else '关闭'}，材料 {materials}，才艺学习{'开启' if study_active else '关闭'}）")
    errors = []

    # 1. 跑船（受 is_active 控制）
    if is_active:
        try:
            get_dock_order(is_active=True, materials=materials)
        except Exception as e:
            errors.append(f"跑船: {e}")

    # 2. 领在线奖励（始终尝试，轻量）
    try:
        get_online_reward()
    except Exception as e:
        errors.append(f"在线奖励: {e}")

    # 3. 领荣誉（始终尝试，轻量）
    try:
        get_free_honors(buy_bamboo_slip=buy_bamboo_slip, buy_red_book_debris=buy_red_book_debris)
    except Exception as e:
        errors.append(f"荣誉: {e}")

    # 4. 才艺学习（受 study_active 控制）
    if study_active:
        try:
            get_study_art(is_active=study_active, art_type=study_type)
        except Exception as e:
            errors.append(f"才艺学习: {e}")

    
    # 5. 领体力（始终尝试，轻量）
    try:
        get_strength()
    except Exception as e:
        errors.append(f"领体力: {e}")


    # 6. 扫荡战役（始终尝试，轻量）
    try:
        get_every_battle()
    except Exception as e:
        errors.append(f"扫荡战役: {e}")
    
    if errors:
        for err in errors:
            print(f"【日常任务】出错: {err}")
    else:
        print("【日常任务】✓ 全部完成")
        notify("一轮日常任务全部完成（跑船 / 在线奖励 / 荣誉 / 才艺 / 体力 / 扫荡战役）",
               title="✅ 帝国挂机 - 日常任务完成", event="daily_done")


def continuous_ship_with_reward(interval=1200, ship_active=True, materials='橙', study_active=False, study_type=['琴室'], last_run_time=None, buy_bamboo_slip=False, buy_red_book_debris=False):
    """
    持续日常任务死循环，按 interval 间隔执行
    
    :param interval: 日常任务最小执行间隔秒数
    :param ship_active: 是否执行跑船
    :param materials: 跑船使用的材料颜色
    :param study_active: 是否执行才艺学习
    :param study_type: 才艺类型列表
    :param last_run_time: 上次日常任务执行时间（datetime），用于对齐节奏
    """
    print(f"【日常任务循环】启动，间隔 {interval}s，跑船 {'开启' if ship_active else '关闭'}，按 Ctrl+C 退出")

    try:
        # 进来先对齐节奏：确保两次日常任务至少间隔 interval 秒
        if last_run_time is not None:
            elapsed = (datetime.now() - last_run_time).total_seconds()
            if elapsed < interval:
                remaining = interval - elapsed
                print(f"【日常任务循环】距上次仅 {int(elapsed)}s，先等 {int(remaining)}s 对齐节奏")
                sleep(remaining)

        while True:
            return_login_exit()
            rebuild_and_back_to_holy_place(active=True)

            # 统一执行日常任务
            print(f"【日常任务循环】{datetime.now().strftime('%H:%M:%S')} 执行...")
            _run_daily_tasks(is_active=ship_active, materials=materials, study_active=study_active, study_type=study_type, buy_bamboo_slip=buy_bamboo_slip, buy_red_book_debris=buy_red_book_debris)

            print(f"【日常任务循环】等待 {interval}s 后继续下一轮")
            sleep(interval)
    except KeyboardInterrupt:
        print("【日常任务循环】已手动停止 (Ctrl+C)")
        print_status("程序退出前任务状态")


# 角色配置默认值（与 role_config.py 的分组结构保持一致）
DEFAULT_ROLE_CFG = {
    'rebel':  {'is_attack_rebel': True,  'send_rebel_list': [26, 27], 'num': 4},
    'ship':   {'is_active': False,       'ship_interval': 1200,      'materials': '橙'},
    'study':  {'study_active': False,    'study_type': ['琴室']},
    'honors': {'buy_bamboo_slip': False, 'buy_red_book_debris': False},
    'notify': {'enabled': False, 'channel': ['feishu'], 'feishu_webhook': '', 'notify_events': [], 'cooldown_seconds': 30 * 60},
}


def _merge_cfg(defaults: dict, override: dict) -> dict:
    """按分组深合并配置：未提供的分组/字段用默认值补齐。"""
    merged = {}
    for group, default_vals in defaults.items():
        merged[group] = {**default_vals, **(override.get(group) or {})}
    # 允许 override 里出现 defaults 之外的分组（原样保留）
    for group, vals in override.items():
        if group not in merged and isinstance(vals, dict):
            merged[group] = dict(vals)
    return merged


def _read_role_for_verification(max_retries=3, interval=2):
    """重登录后重新识别角色，识别失败时有限重试。"""
    for attempt in range(1, max_retries + 1):
        try:
            current_role = get_login_character_info(exit_on_failure=False)
        except Exception as e:
            print(f"[角色校验] 第 {attempt}/{max_retries} 次识别异常: {e}")
            current_role = None

        if current_role:
            return current_role
        if attempt < max_retries:
            print(f"[角色校验] 第 {attempt}/{max_retries} 次未获取到角色，{interval}s 后重试")
            sleep(interval)
    return None


def _verify_role_after_relogin(expected_role, allow_role_switch):
    """确认重登录后的角色；允许切换时通知顶层加载新配置。"""
    print("[角色校验] 重新登录完成，开始校验当前角色...")
    current_role = _read_role_for_verification()

    if not current_role:
        print("[角色校验] 连续 3 次未能确认当前角色，程序退出")
        print_status("程序退出前任务状态")
        sys.exit(1)

    if current_role == expected_role:
        print(f"[角色校验] 期望角色: {expected_role}，当前角色: {current_role}，校验通过")
        return

    print(f"[角色校验] 期望角色: {expected_role}，当前角色: {current_role}")
    if current_role not in ROLE_CONFIG:
        print(f"[角色校验] 角色 {current_role} 不在配置中，可选: {list(ROLE_CONFIG.keys())}，程序退出")
        print_status("程序退出前任务状态")
        sys.exit(1)

    if not allow_role_switch:
        print("[角色校验] 当前配置不允许重登录后切换角色，程序退出")
        print_status("程序退出前任务状态")
        sys.exit(1)

    print(f"[角色校验] 允许角色切换，准备加载 {current_role} 的配置")
    raise RoleSwitchRequested(current_role)


def main(role_cfg=None, role_name=None):
    """
    打叛军 + 定时跑船 + 在线奖励 + 才艺学习，叛军打满后进入持续跑船+奖励循环

    :param role_cfg: 分组角色配置（同 role_config.py 结构），缺省字段自动用 DEFAULT_ROLE_CFG 补齐
    """
    cfg = _merge_cfg(DEFAULT_ROLE_CFG, role_cfg or {})

    # ---- 配置解包（后续逻辑只依赖这些局部变量）----
    rebel = cfg['rebel']
    ship = cfg['ship']
    study = cfg['study']
    honors = cfg['honors']

    is_attack_rebel = rebel['is_attack_rebel']
    send_rebel_list = rebel['send_rebel_list']
    num = rebel['num']
    is_active = ship['is_active']
    materials = ship['materials']
    ship_interval = ship['ship_interval']
    study_active = study['study_active']
    study_type = study['study_type']
    buy_bamboo_slip = honors['buy_bamboo_slip']
    buy_red_book_debris = honors['buy_red_book_debris']

    # ---- 登录配置全部来自 role_config.py 的 login_info 分组 ----
    login_info = cfg.get('login_info')
    if login_info:
        set_login_config(**login_info)
    else:
        print("⚠️ role_config.py 中该角色缺少 login_info 分组，使用默认登录配置")

    # 锁定本次运行的角色；重登录后由 login_service 回调校验
    allow_role_switch = bool((login_info or {}).get('allow_role_switch', False))
    if role_name:
        def role_validator():
            _verify_role_after_relogin(role_name, allow_role_switch)
        set_role_validator(role_validator)
        print(f"[角色校验] 已锁定角色 {role_name}，重登录后允许切换角色: {allow_role_switch}")
    else:
        set_role_validator(None)

    # ---- 通知配置全部来自 role_config.py 的 notify 分组 ----
    notify_info = cfg.get('notify')
    if notify_info:
        set_notify_config(role=role_name or '', **notify_info)
        if bool(notify_info.get('enabled')) and not is_feishu_ready():
            print("⚠️ notify 已开启但 feishu_webhook 未正确配置（空值/占位符/格式错误），通知将无法发出，"
                  "请在 role_config.py 的 notify.feishu_webhook 填入真实机器人地址")
    else:
        # 缺 notify 分组：显式关闭，避免残留上一个角色的 enabled 状态
        set_notify_config(role=role_name or '', enabled=False)
        print("⚠️ role_config.py 中该角色缺少 notify 分组，通知功能默认关闭")

    global REBEL_ATTACKED_NUMBER, REBEL_ATTACKED_CANCAL_NUMBER, ATTACKED_LOCATIONS, DRAG_IGNORE_POSITION, DIRECTION_LIST_INDEX

    # ---- 每次调用都重置全局状态，防止重入时计数残留 ----
    REBEL_ATTACKED_NUMBER = 0
    REBEL_ATTACKED_CANCAL_NUMBER = 0
    ATTACKED_LOCATIONS = []
    DRAG_IGNORE_POSITION = (0,0)
    DIRECTION_LIST_INDEX = random.randint(0, 7)

    # 退出摘要读取当前角色、可读配置及实时叛军计数
    set_status_context(role_name, cfg, lambda: REBEL_ATTACKED_NUMBER)

    # 新增is_attack_rebel参数，根据参数值判断是否打叛军
    if is_attack_rebel:
        print(f"【main】启动：打叛军，等级 {send_rebel_list}，将领 {num}，"
              f"跑船 {'开启' if is_active else '关闭'}，才艺学习 {'开启' if study_active else '关闭'}")
    else:
        print(f"【main】启动：不打叛军，等级 {send_rebel_list}，将领 {num}，"
              f"跑船 {'开启' if is_active else '关闭'}，才艺学习 {'开启' if study_active else '关闭'}")

    try:
        # ---------- 需求3：脚本启动先跑一遍日常任务 ----------
        print("【main】首次启动 → 先执行一次日常任务...")
        _run_daily_tasks(is_active=is_active, materials=materials, study_active=study_active, study_type=study_type, buy_bamboo_slip=buy_bamboo_slip, buy_red_book_debris=buy_red_book_debris)
        pre_order_time = datetime.now()  # 首次执行后重置定时器起点

        # ---------- is_attack_rebel=False 时跳过打叛军，直接进日常任务循环 ----------
        if not is_attack_rebel:
            print(f"【main】不打叛军，直接进入日常任务循环（间隔 {ship_interval}s）")
            continuous_ship_with_reward(interval=ship_interval, ship_active=is_active, materials=materials, study_active=study_active, study_type=study_type, last_run_time=pre_order_time, buy_bamboo_slip=buy_bamboo_slip, buy_red_book_debris=buy_red_book_debris)
            return

        # ---------- 打叛军 + 挂机统一大循环（跨天自动回到打叛军） ----------
        _last_rebel_day = datetime.now().date()  # 记录叛军日期基准，跨天自动刷新计数

        while True:
            # 跨天检测：叛军每日刷新，跨天后重置连续取消计数，重新开始打叛军
            today = datetime.now().date()
            if today != _last_rebel_day:
                print(f"【main】检测到跨天（{today}），叛军已刷新，重置连续取消攻击计数")
                _last_rebel_day = today
                REBEL_ATTACKED_CANCAL_NUMBER = 0

            if REBEL_ATTACKED_CANCAL_NUMBER < 10:
                # ---------- 阶段一：打叛军 + 定时跑船 ----------
                # 记录当天叛军开始时间（每天仅一次）
                rebel_start = get_last_success(TASK_REBEL_START)
                if rebel_start is None or rebel_start.date() != today:
                    mark_success(TASK_REBEL_START)
                return_login_exit()
                # 判断是否在世界界面
                if image_center_location(get_click_type_path('to_world')) != (None, None):
                    search_and_click_image(click_type='to_world', clicks=2, interval=0.2, duration=0.2)
                    sleep(1.5)
                # 回圣域
                if not is_in_holy_place():
                    sleep(1)
                    print("不在圣域，返回中...")
                    return_to_holy_place(active=True)
                # 攻打叛军
                cycle_attack(send_rebel_list=send_rebel_list, num=num)
                print("当前时间:", datetime.now().strftime("%Y-%m-%d %H:%M:%S"), "已攻击", REBEL_ATTACKED_NUMBER, "个叛军")

                # 定时任务块：距离上次执行 >= ship_interval 才触发（至少间隔）
                time_diff = datetime.now() - pre_order_time
                if time_diff.total_seconds() >= ship_interval:
                    print(f"【main】定时任务触发（距上次 {int(time_diff.total_seconds())}s）...")
                    _run_daily_tasks(is_active=is_active, materials=materials, study_active=study_active, study_type=study_type, buy_bamboo_slip=buy_bamboo_slip, buy_red_book_debris=buy_red_book_debris)
                    if is_active:
                        DIRECTION_LIST_INDEX = DIRECTION_LIST_INDEX + 1
                    pre_order_time = datetime.now()
            else:
                # ---------- 阶段二：叛军打满 → 挂机一轮（跨天后自动回到阶段一） ----------
                # 记录当天叛军打满时间（每天仅一次）
                rebel_full = get_last_success(TASK_REBEL_FULL)
                if rebel_full is None or rebel_full.date() != today:
                    mark_success(TASK_REBEL_FULL)
                    notify(f"今日叛军已打满（连续取消 10 次判定），进入挂机阶段，今日已攻击 {REBEL_ATTACKED_NUMBER} 个",
                           title="⚔️ 帝国挂机 - 叛军打满", event="rebel_done")
                return_login_exit()
                rebuild_and_back_to_holy_place(active=True)
                print(f"【main】叛军已打满，挂机中（{datetime.now().strftime('%H:%M:%S')}）...")
                _run_daily_tasks(is_active=is_active, materials=materials, study_active=study_active, study_type=study_type, buy_bamboo_slip=buy_bamboo_slip, buy_red_book_debris=buy_red_book_debris)
                print(f"【main】挂机等待 {ship_interval}s 后继续")
                sleep(ship_interval)
    except KeyboardInterrupt:
        print("【main】已手动停止 (Ctrl+C)")
        print_status("程序退出前任务状态")

def run_role_loop(active_role):
    """运行角色主循环；收到切换信号后释放旧调用栈并加载新角色配置。"""
    while True:
        print(f"🎯 切换到角色: {active_role}")
        for group in ['rebel', 'ship', 'study', 'honors', 'login_info', 'notify']:
            print(f"{group}: {ROLE_CONFIG[active_role].get(group, {})}")
        try:
            main(ROLE_CONFIG[active_role], role_name=active_role)
            return
        except RoleSwitchRequested as switch:
            active_role = switch.role_name
            # 校验器已检查配置；这里再兜底，避免无效角色进入主循环
            if active_role not in ROLE_CONFIG:
                print(f"❌ 待切换角色 '{active_role}' 不存在，程序退出")
                return
            print(f"🔄 重新加载角色配置: {active_role}")


if __name__ == '__main__':

    # 中间过程只输出终端；退出时保存一次最终任务摘要
    register_status_persistence()

    # ========== 选择要跑的角色 ==========
    active_role = get_login_character_info()

    if active_role not in ROLE_CONFIG:
        print(f"❌ 角色 '{active_role}' 不存在，可选: {list(ROLE_CONFIG.keys())}")
    else:
        run_role_loop(active_role)

