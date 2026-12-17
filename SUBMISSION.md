# 小项目三 · 提交清单

**课程**：深圳大学《Python 程序设计》　**报告人**：黄杨辰弘（2025681086）
**任务**：19-1 Blog + 19-5 Protected Blog（Django 5.2）

## 1. GitHub 地址（Public，已验证可打开）

```
https://github.com/szu-maze-runner/project3-django-blog
```

- 仓库为公开（`private=false`），仓库页与 `README.md` 匿名访问均 HTTP 200。
- 根目录 `README.md` 说明项目功能、代码结构、依赖、数据获取方法与运行步骤。
- `requirements.txt` 为依赖清单；`data/demo_posts.json` + `scripts/setup_demo.py`
  提供演示数据与获取方法（`db.sqlite3` 不入库，可完全重建）。
- Git 历史保留多笔真实提交：脚手架 → 模型/视图/模板 → 测试 → 数据与证据 → 文档 → 报告。

## 2. 实验报告

- 桌面：`2025681086_黄杨辰弘_小项目三_实验报告.pdf`
- 仓库：`report/2025681086_黄杨辰弘_小项目三_实验报告.pdf`、`report/main.tex`、
  同名 `.md`；使用畅课平台 LaTeX 模板（XeLaTeX，字体 SimSun）。
- 共 8 页 = 封面 1 + 正文 6 + 批阅页 1，正文 6 页，未超过 8 页限制。
- 结构：Objectives / Overview / Implementations / Results / Discussion，
  含任务与方法、本人贡献与环境参数、结果证据（截图 + 测试/核验表）、分析与反思。

## 3. 复现命令

```bash
python -m pip install -r requirements.txt
python scripts/setup_demo.py
python manage.py runserver
python manage.py test blogs        # 27/27 OK
python scripts/verify.py           # 35/35 PASS
```

## 4. 结果速查

| 项目 | 结果 |
| --- | --- |
| Django 系统检查 | 0 issues |
| 单元测试 | 27/27 OK |
| 端到端核验 | 35/35 PASS，24 个真实 HTTP 请求 |
| 演示数据 | 3 用户（含 1 superuser）、6 篇文章，按 `date_added` 升序 |
| 权限边界 | 匿名写入 302 到登录；非作者编辑 GET/POST 均 404 且数据不变 |
| 证据文件 | `figs/*.png`、`results/check_report.*`、`results/http_matrix.csv`、`results/test_output.txt` |
