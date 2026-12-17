# Project 3 · Django Blog（19-1 Blog + 19-5 Protected Blog）

**GitHub 仓库（Public，助教与老师可直接打开）**：
<https://github.com/szu-maze-runner/project3-django-blog>

深圳大学《Python 程序设计》课程小项目三。用 Django 5.2 从零建立项目 `Blog` 与应用
`blogs`，实现「按时间顺序的公开博客首页 + 新建/编辑表单」，再把文章绑定到具体用户，
做到「所有人可读、仅注册用户可写、只能编辑自己的文章」。

---

## 1. 任务映射（要求 → 实现 → 代码）

| 讲义要求 | 实现方式 | 位置 |
| --- | --- | --- |
| 19-1 新建 Django 项目 `Blog` | `django-admin startproject Blog` | `manage.py`、`Blog/` |
| 19-1 应用 `blogs` | `manage.py startapp blogs`，`BlogsConfig` 注册 | `blogs/apps.py`、`Blog/settings.py` |
| 19-1 模型 `BlogPost` 含 `title`/`text`/`date_added` | `CharField(200)` / `TextField` / `DateTimeField(default=timezone.now)` | `blogs/models.py`、`blogs/migrations/0001_initial.py` |
| 19-1 创建 superuser 并用 admin 站点发布几篇短文 | fixture 中 `admin` 为 superuser；`scripts/setup_demo.py` 登录后向 `/admin/blogs/blogpost/add/` 真实 POST 两篇短文 | `blogs/admin.py`、`scripts/setup_demo.py`、`results/setup_demo_log.txt` |
| 19-1 首页按时间顺序显示全部文章 | `order_by('date_added','id')` + `select_related('owner')`，模板渲染卡片列表 | `blogs/views.py`、`templates/blogs/index.html` |
| 19-1 新建文章表单 | `BlogPostForm(ModelForm)`，仅 `title`/`text`，`owner` 由 session 写入 | `blogs/forms.py`、`blogs/views.py`、`templates/blogs/new_post.html` |
| 19-1 编辑文章表单（另一张） | `BlogPostEditForm(ModelForm)` 绑定 `instance`，排除 `owner`/`date_added` | 同上、`templates/blogs/edit_post.html` |
| 19-1 填写表单确认可用 | 27 项 Django 测试 + 35 项端到端核验真实提交表单并核对数据库 | `blogs/tests/`、`scripts/verify.py`、`results/` |
| 19-5 每篇文章关联具体用户 | `owner = ForeignKey(AUTH_USER_MODEL, on_delete=CASCADE, related_name='blog_posts')` | `blogs/models.py` |
| 19-5 全部文章公开可读 | `index` / `post_detail` 无登录装饰器；详情页另有公开入口 | `blogs/views.py` |
| 19-5 仅注册用户可新增/编辑 | `@login_required`；注册页用 Django `UserCreationForm` | `blogs/views.py`、`templates/registration/` |
| 19-5 处理编辑表单前校验归属 | **GET 与 POST 都在绑定表单之前**比较 `post.owner_id != request.user.pk` → `Http404` | `blogs/views.py::edit_post` |

---

## 2. 环境与一键复现

Windows 11 / Python 3.11.9 / Django 5.2.20 / Pillow 12.3.0（实测）；SQLite，无需外部服务。

```bash
python -m venv .venv
.venv/Scripts/python.exe -m pip install -r requirements.txt   # Windows
# Linux/macOS: .venv/bin/python -m pip install -r requirements.txt

python scripts/setup_demo.py       # 重建 db.sqlite3；载入 fixture；用 admin 站点发布两篇短文
python manage.py runserver         # 打开 http://127.0.0.1:8000/

python manage.py test blogs       # 27 项 Django 测试
python scripts/verify.py          # 35 项端到端核验（隔离测试库，不改 demo 数据）
python scripts/capture_pages.py   # 用 Chrome/Edge headless 重新生成 figs/*.png
```

`db.sqlite3` 不入库：由 `data/demo_posts.json`（3 个用户 + 4 篇带时间戳的文章）
与 `scripts/setup_demo.py` 完全可复现，这就是「必要数据及获取方法」。

**演示账号**（课程演示数据，非真实凭据）：

| 用户名 | 密码 | 角色 |
| --- | --- | --- |
| `admin` | `BlogAdmin2026!` | 超级用户，可进 `/admin/` |
| `alice` | `BlogAlice2026!` | 普通注册用户 |
| `bob` | `BlogBob2026!` | 普通注册用户 |

也可在 `/accounts/register/` 自行注册新用户，注册后自动登录。

**主要路由**：`/` 首页、`/posts/<id>/` 详情、`/posts/new/` 新建、
`/posts/<id>/edit/` 编辑、`/accounts/login|logout|register/`、`/admin/`。

---

## 3. 代码结构

| 路径 | 职责 |
| --- | --- |
| `Blog/` | 项目配置：`settings.py`（`blogs` 注册、模板目录、`LOGIN_URL`、时区）、`urls.py` |
| `blogs/models.py` | `BlogPost` 模型与按时间排序的 `Meta.ordering` |
| `blogs/forms.py` | 新建/编辑两张独立 `ModelForm`，含空白输入的边界校验 |
| `blogs/views.py` | 公开读取、`@login_required` 写入、编辑前归属校验、注册视图 |
| `blogs/urls.py` | app 自有路由（含 Django 内置 `LoginView`/`LogoutView`） |
| `blogs/admin.py` | admin 注册、列表/过滤/搜索、`date_added` 只读 |
| `blogs/migrations/0001_initial.py` | 真实迁移文件 |
| `templates/blogs/`, `templates/registration/` | 页面模板；作者本人之外不显示「编辑」入口 |
| `blogs/static/blogs/style.css` | 页面样式 |
| `blogs/tests/` | 4 组共 27 项测试：模型、表单、公开视图、受保护视图 |
| `scripts/setup_demo.py` | 数据库重建 + admin 站点发布短文 |
| `scripts/verify.py` | 35 项端到端核验，产出 `results/check_report.*` 与 `results/http_matrix.csv` |
| `scripts/capture_pages.py` | 真实页面 HTML → Chrome/Edge headless 截图证据 |
| `data/demo_posts.json` | 演示用户与文章 fixture |
| `figs/`, `results/` | 截图、测试输出、核验记录、数据库快照日志 |
| `report/` | 实验报告 PDF + XeLaTeX 源 + Markdown |

---

## 4. 结果与证据（真机运行）

- `python manage.py test blogs`：**27/27 OK**，`results/test_output.txt`。
- `python scripts/verify.py`：**35/35 PASS，24 个真实 HTTP 请求**，`results/check_report.txt`、
  `results/check_report.json`、`results/http_matrix.csv`。
- 关键权限结论：匿名 `GET/POST /posts/new/` 与 `/edit/` 均 302 到
  `/accounts/login/?next=...` 且数据库不变；`bob` 编辑 `alice` 的文章 GET/POST 均为
  404 且数据不变；`alice` 编辑自己的文章成功且 `owner`、`date_added` 不变；
  `bob` 仍能公开读取该文章。
- 截图证据 `figs/`：`home_public.png`（6 篇文章按时间升序、作者）、`new_post_form.png`、
  `edit_own_post.png`（表单预填）、`admin_posts.png`（管理站点列表）、`login.png`、
  `register.png`、`post_detail.png`、`terminal_verification.png`（终端验证输出）。

---

## 5. 设计取舍与边界

- `owner` 只从 `request.user` 写入，从不信任表单字段，避免越权伪造作者。
- 归属校验放在 `edit_post` 的表单处理之前（GET/POST 都覆盖），返回 404 而非 403，
  不泄露他人文章是否存在；模板层再隐藏「编辑」链接，形成双重约束。
- `date_added` 有默认值且编辑表单不含该字段、admin 中设为只读，保证时间顺序稳定。
- 使用 Django 内置认证、`UserCreationForm`、CSRF 中间件与密码校验器，未自造登录逻辑。
- 局限：SQLite + `DEBUG=True` 仅用于课程演示；未做分页、富文本、图片上传与部署配置；
  首页采用「由早到晚」的 chronological 升序，如需「最新在前」只需把排序改为降序。

---

## 6. 提交内容

- 公开仓库地址（已写入实验报告）：<https://github.com/szu-maze-runner/project3-django-blog>
- 实验报告：`report/` 下 PDF（正文 5 页，≤8 页限制）、`main.tex`、Markdown 版本；
  桌面副本 `2025681086_黄杨辰弘_小项目三_实验报告.pdf`。
- 仓库保留多笔真实提交记录（骨架 → 模型/视图/模板 → 测试 → 证据 → 文档 → 报告）。
