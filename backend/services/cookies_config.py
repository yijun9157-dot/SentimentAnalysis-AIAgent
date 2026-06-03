"""
Cookie 配置模板
从浏览器导出知乎/小红书 cookie 后填入此文件。

获取方法:
1. Chrome 安装 EditThisCookie 扩展
2. 登录 zhihu.com / xiaohongshu.com
3. 点击扩展 → Export → 复制 JSON
4. 填入下方对应字段
"""

# 知乎 cookie JSON 字符串 (从浏览器导出)
ZHIHU_COOKIES = ""

# 小红书 cookie JSON 字符串 (从浏览器导出)  
XHS_COOKIES = ""

# 是否已配置
ZHIHU_READY = bool(ZHIHU_COOKIES)
XHS_READY = bool(XHS_COOKIES)
