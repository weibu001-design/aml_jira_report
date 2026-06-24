# 项目报告助手

基于 Django 的模块化单体应用，用于生成项目周报、保存 JIRA 严重问题快照并导出 HTML 邮件。

## 本地启动

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe manage.py migrate
.\.venv\Scripts\python.exe manage.py runserver
```

浏览器访问 `http://127.0.0.1:8000/`。系统没有用户时会自动进入 Web 初始化页，创建第一个管理员并登录；已有用户后该入口自动关闭。登录后先创建项目，再通过管理后台配置 JIRA 和邮件模板。

## 架构约定

- `models`：数据结构和单对象约束。
- `views` + `urls`：MVC Controller，只处理请求、权限和响应。
- `templates`：MVC View。
- `services`：发布、同步、导出等业务流程。
- `selectors`：复杂查询和预加载策略。
- JIRA Token 只从环境变量读取，禁止保存到数据库或代码仓库。

开发环境默认 SQLite；生产环境设置 `DJANGO_SETTINGS_MODULE=config.settings.production` 并配置 PostgreSQL 环境变量。
