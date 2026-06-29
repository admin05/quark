r'''
new Env('夸克自动签到')
cron: 0 9 * * *

V2版-目前有效
使用移动端接口修复每日自动签到，移除原有的“登录验证”，参数有效期未知

V1版-已失效
受大佬 @Cp0204 的仓库项目启发改编
源码来自 GitHub 仓库：https://github.com/Cp0204/quark-auto-save
提取“登录验证”“签到”“领取”方法封装到下文中的“Quark”类中

Author: BNDou
Date: 2024-03-15 21:43:06
LastEditTime: 2025-11-18 03:49:26
FilePath: \Auto_Check_In\checkIn_Quark.py
Description:
抓包流程：
    【手机端】
    ①打开抓包，手机端访问抽奖页
    ②找到url为 https://drive-m.quark.cn/1/clouddrive/act/growth/reward 的请求信息
    ③复制整段url，该链接后面必须要有参数: kps sign vcode，粘贴到环境变量
    环境变量名为 COOKIE_QUARK 多账户用 回车 或 && 分开
    user字段是用户名 (可是随意填写，多账户方便区分)
    例如: user=张三; url=https://drive-m.quark.cn/1/clouddrive/act/growth/reward?xxxxxx=xxxxxx&kps=abcdefg&sign=hijklmn&vcode=111111111;
    旧版环境变量格式也兼容，例如: user=张三; kps=abcdefg; sign=hijklmn; vcode=111111111;
'''
import os
import re
import sys
from urllib.parse import parse_qsl, quote, urlsplit

import requests

# 测试用环境变量
# os.environ['COOKIE_QUARK'] = ''

SCRIPT_NAME = '夸克自动签到'
REQUIRED_PARAMS = ('kps', 'sign', 'vcode')


def send_bark(title, content):
    '''
    通过 Bark 推送运行结果。
    环境变量 BARK 可以填写 Bark key，也可以填写 https://api.day.app/<key> 形式的基础地址。
    '''
    bark = os.environ.get('BARK', '').strip()
    if not bark:
        print('⚠️ 未配置 BARK 环境变量，跳过 Bark 推送')
        return False

    if bark.startswith(('http://', 'https://')):
        base_url = bark.rstrip('/')
    else:
        base_url = f'https://api.day.app/{bark}'

    # Bark GET URL 有长度限制，推送摘要即可，完整日志仍保留在控制台。
    content = content.strip()
    if len(content) > 3000:
        content = content[:3000] + '\n...内容过长，已截断，请查看运行日志'

    url = f'{base_url}/{quote(title, safe="")}/{quote(content, safe="")}'
    try:
        response = requests.get(url, timeout=15)
        response.raise_for_status()
        print('✅ Bark 推送成功')
        return True
    except Exception as err:
        print(f'❌ Bark 推送失败: {err}')
        return False


# 获取环境变量
def get_env():
    # 判断 COOKIE_QUARK是否存在于环境变量
    if "COOKIE_QUARK" in os.environ:
        # 读取系统变量以 \n 或 && 分割变量
        cookie_list = re.split('\n|&&', os.environ.get('COOKIE_QUARK'))
    else:
        # 标准日志输出
        msg = '❌未添加COOKIE_QUARK变量'
        print(msg)
        send_bark(f'{SCRIPT_NAME} - 失败', msg)
        # 脚本退出
        sys.exit(0)

    return cookie_list


def describe_error(response_data):
    '''
    提取接口返回的错误信息，避免只显示笼统失败。
    '''
    if not isinstance(response_data, dict):
        return str(response_data)

    parts = []
    for key in ('code', 'status', 'message', 'msg', 'error'):
        value = response_data.get(key)
        if value not in (None, ''):
            parts.append(f'{key}={value}')

    return '，'.join(parts) if parts else '接口未返回 data'


def extract_params(value):
    '''
    从完整 URL 或查询字符串中提取所需参数。
    '''
    if not value:
        return {}

    parsed = urlsplit(value)
    query_string = parsed.query if parsed.query else value

    params = {}
    for key, param_value in parse_qsl(query_string, keep_blank_values=True):
        if key in ('kps', 'sign', 'vcode', 'user'):
            params[key] = param_value

    return params


def parse_account(raw_account):
    '''
    兼容以下格式：
    user=张三; url=https://...?...&kps=xxx&sign=yyy&vcode=zzz;
    user=张三; kps=xxx; sign=yyy; vcode=zzz;
    user=张三&kps=xxx&sign=yyy&vcode=zzz
    '''
    user_data = {}
    raw_account = raw_account.strip()

    for item in raw_account.split(';'):
        item = item.strip()
        if not item or '=' not in item:
            continue

        key, value = item.split('=', 1)
        key = key.strip()
        value = value.strip()

        if key == 'url':
            user_data['url'] = value
            user_data.update(extract_params(value))
        else:
            user_data[key] = value

    # 兼容 Arcadia 中直接填写 user=xx&kps=xx&sign=xx&vcode=xx 的情况。
    if '&' in raw_account:
        for key, value in extract_params(raw_account).items():
            user_data.setdefault(key, value)

    return user_data


class Quark:
    '''
    Quark类封装了签到、领取签到奖励的方法
    '''
    def __init__(self, user_data):
        '''
        初始化方法
        :param user_data: 用户信息，用于后续的请求
        '''
        self.param = user_data

    def convert_bytes(self, b):
        '''
        将字节转换为 MB GB TB
        :param b: 字节数
        :return: 返回 MB GB TB
        '''
        units = ("B", "KB", "MB", "GB", "TB", "PB", "EB", "ZB", "YB")
        i = 0
        while b >= 1024 and i < len(units) - 1:
            b /= 1024
            i += 1
        return f"{b:.2f} {units[i]}"

    def get_growth_info(self):
        '''
        获取用户当前的签到信息
        :return: 返回一个字典，包含用户当前的签到信息
        '''
        url = "https://drive-m.quark.cn/1/clouddrive/capacity/growth/info"
        querystring = {
            "pr": "ucpro",
            "fr": "android",
            "kps": self.param.get('kps'),
            "sign": self.param.get('sign'),
            "vcode": self.param.get('vcode')
        }
        response = requests.get(url=url, params=querystring, timeout=20).json()
        # print(response)
        if response.get("data"):
            return True, response["data"]
        else:
            return False, describe_error(response)

    def get_growth_sign(self):
        '''
        获取用户当前的签到信息
        :return: 返回一个字典，包含用户当前的签到信息
        '''
        url = "https://drive-m.quark.cn/1/clouddrive/capacity/growth/sign"
        querystring = {
            "pr": "ucpro",
            "fr": "android",
            "kps": self.param.get('kps'),
            "sign": self.param.get('sign'),
            "vcode": self.param.get('vcode')
        }
        data = {"sign_cyclic": True}
        response = requests.post(url=url, json=data, params=querystring, timeout=20).json()
        # print(response)
        if response.get("data"):
            return True, response["data"]["sign_daily_reward"]
        else:
            return False, describe_error(response)

    def queryBalance(self):
        '''
        查询抽奖余额
        '''
        url = "https://coral2.quark.cn/currency/v1/queryBalance"
        querystring = {
            "moduleCode": "1f3563d38896438db994f118d4ff53cb",
            "kps": self.param.get('kps'),
        }
        response = requests.get(url=url, params=querystring, timeout=20).json()
        # print(response)
        if response.get("data"):
            return response["data"]["balance"]
        else:
            return response["msg"]

    def do_sign(self):
        '''
        执行签到任务
        :return: 返回一个字符串，包含签到结果
        '''
        log = ""
        missing = [key for key in REQUIRED_PARAMS if not self.param.get(key)]
        if missing:
            return f"❌ 配置异常: 缺少参数 {', '.join(missing)}，请重新检查 COOKIE_QUARK\n"

        # 每日领空间
        ok, growth_info = self.get_growth_info()
        if ok:
            log += (
                f" {'88VIP' if growth_info['88VIP'] else '普通用户'} {self.param.get('user')}\n"
                f"💾 网盘总容量：{self.convert_bytes(growth_info['total_capacity'])}，"
                f"签到累计容量：")
            if "sign_reward" in growth_info['cap_composition']:
                log += f"{self.convert_bytes(growth_info['cap_composition']['sign_reward'])}\n"
            else:
                log += "0 MB\n"
            if growth_info["cap_sign"]["sign_daily"]:
                log += (
                    f"✅ 签到日志: 今日已签到+{self.convert_bytes(growth_info['cap_sign']['sign_daily_reward'])}，"
                    f"连签进度({growth_info['cap_sign']['sign_progress']}/{growth_info['cap_sign']['sign_target']})\n"
                )
            else:
                sign, sign_return = self.get_growth_sign()
                if sign:
                    log += (
                        f"✅ 执行签到: 今日签到+{self.convert_bytes(sign_return)}，"
                        f"连签进度({growth_info['cap_sign']['sign_progress'] + 1}/{growth_info['cap_sign']['sign_target']})\n"
                    )
                else:
                    log += f"❌ 签到异常: {sign_return}\n"
        else:
            log += f"❌ 签到异常: 获取成长信息失败，{growth_info}\n"

        return log


def main():
    '''
    主函数
    :return: 返回一个字符串，包含签到结果
    '''
    msg = ""
    global cookie_quark
    cookie_quark = get_env()

    print("✅ 检测到共", len(cookie_quark), "个夸克账号\n")

    i = 0
    while i < len(cookie_quark):
        user_data = parse_account(cookie_quark[i])
        # print(user_data)

        # 开始任务
        log = f"🙍🏻‍♂️ 第{i + 1}个账号"
        msg += log
        # 登录
        log = Quark(user_data).do_sign()
        msg += log + "\n"

        i += 1

    print(msg)

    status = '失败' if '❌' in msg else '成功'
    send_bark(f'{SCRIPT_NAME} - {status}', msg)

    return msg[:-1]


if __name__ == "__main__":
    print("----------夸克网盘开始签到----------")
    main()
    print("----------夸克网盘签到完毕----------")
