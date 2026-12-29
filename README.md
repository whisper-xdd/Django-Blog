# 拾页 · Django 校园博客

这个项目完成练习 19-1（Blog）和 19-5（Protected Blog）。访客在首页就能阅读所有文章。注册后可以写文章，只有文章作者可以编辑自己的内容。项目使用 Django 模板和 SQLite，本地运行无需额外的数据库服务或外部数据集。

<img src="docs/home.png" alt="访客首页按发布时间从早到晚显示三篇校园手记" width="620">

## 在本地运行

在包含 `manage.py` 的目录中执行下列命令。实测环境为 Windows 11、Python 3.13.9、Django 5.2.20 和 SQLite 3.51.0。依赖版本见 [requirements.txt](requirements.txt)。

### Windows PowerShell

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe manage.py migrate
.\.venv\Scripts\python.exe manage.py createsuperuser
.\.venv\Scripts\python.exe manage.py runserver
```

### macOS 或 Linux

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python manage.py migrate
python manage.py createsuperuser
python manage.py runserver
```

按提示自行设置管理员用户名和密码。然后访问 [首页](http://127.0.0.1:8000/) 或 [管理后台](http://127.0.0.1:8000/admin/)。用 Ctrl+C 停止开发服务器。后续启动只需在相同环境下执行 `manage.py runserver`。

首次迁移后首页为空。数据库 `db.sqlite3` 和开发用的随机密钥文件 `.local-key` 只保存在本机。仓库不提供预设密码或账号。配置面向本地练习，默认开启调试，允许本机地址。

## 重现一次完整操作

1. 使用刚创建的超级用户（示例名 `editor`）登录管理后台，进入“博客”下的“文章”。点击“增加文章”，分别录入并保存下表中的前两篇。作者和发布时间自动填写。
2. 打开独立的浏览器隐私窗口访问首页，确认两篇文章按发布时间从早到晚出现。未登录时打开 `/posts/new/` 应跳转到登录页。
3. 注册普通账号 `linqi`，点击“写文章”，录入第三篇。保存后，只有该篇文章旁边显示“编辑”。打开编辑页，确认表单带有原文，在末尾追加“看台上的同学也停下来拍照。”并保存。
4. 记下该篇编辑页地址。退出后刷新首页，仍可读到修改后的全文。再注册账号 `xiaoyu`，打开之前记下的编辑页，预期得到 403。返回首页，第三篇的作者、时间和正文应与上一步一致。

| 录入位置 | 标题 | 初始正文 |
| --- | --- | --- |
| 后台 | 清晨的杜鹃山 | 七点上山，石阶上还有露水。走到半山腰时，树叶间刚好露出一小片海。 |
| 后台 | 图书馆的临窗座位 | 午后的阳光从百叶窗穿过，在书页上留下一排细线。我把这页折了个角。 |
| 前台 | 操场边的晚霞 | 跑完第三圈，天边的云从橙色变成了粉色。 |

## 代码结构

| 文件或目录 | 职责 |
| --- | --- |
| `Blog/settings.py`、`Blog/urls.py` | SQLite、本地配置、后台和账号路由，挂载应用路由 |
| `blogs/models.py`、`blogs/migrations/` | 定义文章、作者外键、默认排序和建表迁移 |
| `blogs/views.py`、`blogs/urls.py` | 首页、注册、新建与编辑流程，检查访问者身份及文章归属 |
| `blogs/forms.py` | 限定标题与正文两个输入，标题最多 200 个字符，两项都必填 |
| `blogs/admin.py` | 管理后台列表、搜索、作者绑定和编辑权限 |
| `blogs/templates/`、`blogs/static/blogs/` | 页面模板、403 提示、样式和本地图形 |
| `blogs/tests.py` | 账号、阅读、写作和后台的 15 项自动化测试 |

## 路由与权限

| 路径 | 用途 | 访问条件 |
| --- | --- | --- |
| `/` | 按 `date_added`、`pk` 升序展示所有文章的全文 | 所有人 |
| `/accounts/signup/`、`/accounts/login/` | 注册并登录、已有用户登录 | 访客 |
| `/accounts/logout/` | 退出登录 | POST 表单 |
| `/posts/new/` | 新建文章 | 已登录用户 |
| `/posts/<pk>/edit/` | 读取表单、更新文章 | 当前用户是作者 |
| `/admin/` | 后台管理 | 具备后台权限的用户 |

创建时视图把 `request.user` 绑定到文章。编辑时先查找记录，再比较 `post.owner_id` 和当前用户主键，验证通过后才构造表单。已登录用户访问不存在的文章时收到 404，访问他人的编辑页时收到 403。有效提交跳回首页对应文章，刷新页面不会重复创建记录。当前版本不提供文章删除入口。

## 运行测试

以下命令使用虚拟环境的 Python。Windows 可将 `python` 换成 `.\.venv\Scripts\python.exe`。无需预先创建管理员或录入文章，Django 会建立独立的临时测试数据库。

```bash
python manage.py check
python manage.py makemigrations --check --dry-run
python manage.py test blogs -v 2
```

预期结果为系统检查无问题、没有未生成的迁移、15 项测试全部通过。测试包括同一时间的排序、匿名跳转、作者编辑、非作者 GET 和 POST、空白内容、标题长度边界以及后台权限。

### 对照首页的数据库查询次数

录入上表的三篇文章后运行 `python manage.py shell`，再粘贴以下代码。两个查询都读取同一批文章及作者，使用独立的查询集，比较输出和 SQL 次数。

```python
from django.db import connection
from django.test.utils import CaptureQueriesContext
from blogs.models import BlogPost

def measure(queryset):
    with CaptureQueriesContext(connection) as log:
        rows = [(p.pk, p.owner.username, p.title, p.text) for p in queryset]
    return rows, len(log)

plain, count_plain = measure(BlogPost.objects.all())
joined, count_joined = measure(BlogPost.objects.select_related("owner"))
print(len(plain), plain == joined, count_plain, count_joined)
```

三篇文章的预期输出为 `3 True 4 1`。普通查询逐篇读取作者，首页用 `select_related("owner")` 在一次查询中取回文章与作者。这个实验只统计 SQL 条数，未测量页面加载时间。首页目前展示所有全文，文章增加后可按时间和主键分页。
