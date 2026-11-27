# MindExam 测试站

在 Vercel 导入现有 GitHub 仓库 `JunsieChen/mindexam`，选择 `main` 分支和根目录 `mindexam-vercel`。项目使用 Python Function 和静态 PC/H5 页面。为该项目配置 Neon PostgreSQL 的连接串 `DATABASE_URL` 和平台管理员密码 `MINDEXAM_PASSWORD`，然后部署。测试站的考生验证码为 `123456`。

[从现有仓库导入 Vercel](https://vercel.com/new/import?s=https%3A%2F%2Fgithub.com%2FJunsieChen%2Fmindexam&root-directory=mindexam-vercel)

也可用下面的按钮复制一份项目并选择 Neon 集成。

[![Deploy with Vercel](https://vercel.com/button)](https://vercel.com/new/clone?repository-url=https%3A%2F%2Fgithub.com%2FJunsieChen%2Fmindexam%2Ftree%2Fmain%2Fmindexam-vercel&env=MINDEXAM_PASSWORD&stores=%5B%7B%22type%22%3A%22integration%22%2C%22integrationSlug%22%3A%22neon%22%2C%22productSlug%22%3A%22neon%22%7D%5D)

登录入口为 `/pc` 和 `/h5`。首次 API 请求会创建数据库表。部署后，从持有原始 SQLite 文件的电脑向新数据库执行 `python scripts/migrate_content.py`，运行环境需提供 `DATABASE_URL` 并安装根目录 requirements.txt。迁移范围为大纲、题目、试卷和这些内容引用的图片。脚本按原 ID 导入，遇到内容冲突会回滚本次事务。
