"""平台端菜单树（与前端路由 key 一一对应）"""

MENU_GROUPS = [
    {
        "group": "工作台",
        "items": [{"key": "dashboard", "name": "数据看板", "path": "/dashboard", "icon": "dashboard"}],
    },
    {
        "group": "考务建设",
        "items": [
            {"key": "syllabus", "name": "考核大纲", "path": "/syllabus", "icon": "syllabus"},
            {"key": "questions", "name": "题库管理", "path": "/questions", "icon": "questions"},
            {"key": "papers", "name": "试卷管理", "path": "/papers", "icon": "papers"},
            {"key": "exams", "name": "考试管理", "path": "/exams", "icon": "exams"},
        ],
    },
    {
        "group": "基础数据",
        "items": [
            {"key": "students", "name": "学生管理", "path": "/students", "icon": "students"},
            {"key": "orgs", "name": "机构管理", "path": "/orgs", "icon": "orgs"},
            {"key": "accounts", "name": "账号管理", "path": "/accounts", "icon": "accounts"},
            {"key": "roles", "name": "角色管理", "path": "/roles", "icon": "roles"},
        ],
    },
    {
        "group": "系统配置",
        "items": [{"key": "dicts", "name": "字典管理", "path": "/dicts", "icon": "dicts"}],
    },
]

ALL_MENU_KEYS = [i["key"] for g in MENU_GROUPS for i in g["items"]]


def filter_menus(perms: list[str]) -> list[dict]:
    result = []
    for group in MENU_GROUPS:
        items = [i for i in group["items"] if i["key"] in perms]
        if items:
            result.append({"group": group["group"], "items": items})
    return result


def first_menu(perms: list[str]) -> dict | None:
    for group in MENU_GROUPS:
        for item in group["items"]:
            if item["key"] in perms:
                return item
    return None
