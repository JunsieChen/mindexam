"""初始化演示数据：python -m app.seed"""

from datetime import datetime, timedelta

from .database import Base, SessionLocal, engine
from .menus import ALL_MENU_KEYS
from .models import (
    Account,
    Category,
    DictItem,
    DictType,
    EntryApplication,
    Exam,
    ExamRecord,
    Org,
    Paper,
    PaperQuestion,
    Question,
    QuestionCategory,
    Role,
    Student,
    Syllabus,
)
from .security import hash_password

PWD = "12345678"


def seed():
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    try:
        if db.query(Account).count() > 0:
            print("数据已存在，跳过初始化")
            return

        orgs = [
            Org(name="第一机构", status="enabled"),
            Org(name="第二机构", status="enabled"),
            Org(name="第三机构", status="disabled"),
        ]
        db.add_all(orgs)
        db.flush()

        super_role = Role(name="超级管理员", status="enabled", menu_perms=ALL_MENU_KEYS, all_orgs=True)
        ops_role = Role(
            name="运营管理员",
            status="enabled",
            menu_perms=["dashboard", "exams", "students", "orgs"],
            all_orgs=False,
        )
        guest_role = Role(name="访客角色", status="disabled", menu_perms=["dashboard"], all_orgs=True)
        db.add_all([super_role, ops_role, guest_role])
        db.flush()

        from .models import RoleOrg

        db.add(RoleOrg(role_id=ops_role.id, org_id=orgs[0].id))
        db.add(RoleOrg(role_id=ops_role.id, org_id=orgs[1].id))

        db.add_all(
            [
                Account(
                    username="admin",
                    name="平台管理员",
                    role_id=super_role.id,
                    status="enabled",
                    password_hash=hash_password(PWD),
                ),
                Account(
                    username="shuju01",
                    name="李运营",
                    role_id=ops_role.id,
                    status="enabled",
                    password_hash=hash_password(PWD),
                ),
                Account(
                    username="guest",
                    name="访客账号",
                    role_id=guest_role.id,
                    status="disabled",
                    password_hash=hash_password(PWD),
                ),
            ]
        )

        students = [
            Student(name="张晓明", phone="13800138000", org_id=orgs[0].id),
            Student(name="李静", phone="13800138001", org_id=orgs[1].id),
            Student(name="王强", phone="13800138002", org_id=orgs[0].id),
            Student(name="赵敏", phone="13800138003", org_id=orgs[1].id),
            Student(name="陈晨", phone="13800138004", org_id=orgs[0].id),
        ]
        db.add_all(students)
        db.flush()

        # 大纲
        s1 = Syllabus(name="护理学基础", level=3, status="enabled")
        db.add(s1)
        db.flush()
        c1 = Category(syllabus_id=s1.id, name="基础护理", level=1, sort=1)
        c2 = Category(syllabus_id=s1.id, name="内科护理", level=1, sort=2)
        db.add_all([c1, c2])
        db.flush()
        c11 = Category(syllabus_id=s1.id, parent_id=c1.id, name="生命体征", level=2, sort=1)
        c12 = Category(syllabus_id=s1.id, parent_id=c1.id, name="给药护理", level=2, sort=2)
        c21 = Category(syllabus_id=s1.id, parent_id=c2.id, name="呼吸系统", level=2, sort=1)
        db.add_all([c11, c12, c21])
        db.flush()
        c111 = Category(syllabus_id=s1.id, parent_id=c11.id, name="体温测量", level=3, sort=1)
        c112 = Category(syllabus_id=s1.id, parent_id=c11.id, name="血压测量", level=3, sort=2)
        c121 = Category(syllabus_id=s1.id, parent_id=c12.id, name="口服给药", level=3, sort=1)
        c211 = Category(syllabus_id=s1.id, parent_id=c21.id, name="氧疗护理", level=3, sort=1)
        db.add_all([c111, c112, c121, c211])
        db.flush()

        s2 = Syllabus(name="临床医学基础", level=2, status="draft")
        db.add(s2)
        db.flush()
        d1 = Category(syllabus_id=s2.id, name="诊断学", level=1, sort=1)
        db.add(d1)
        db.flush()
        db.add(Category(syllabus_id=s2.id, parent_id=d1.id, name="体格检查", level=2, sort=1))
        db.flush()

        def add_q(qtype, stem, options, answer, cat, analysis="", status="enabled"):
            q = Question(
                type=qtype,
                stem=stem,
                options=[{"key": chr(65 + i), "content": c} for i, c in enumerate(options)],
                answer=answer,
                analysis=analysis,
                status=status,
            )
            db.add(q)
            db.flush()
            db.add(QuestionCategory(question_id=q.id, syllabus_id=s1.id, category_id=cat.id))
            return q

        qs = [
            add_q("single", "测量成人腋下体温时，体温计应放置的时间是？", ["3分钟", "5分钟", "10分钟", "15分钟"], ["C"], c111, "腋温测量需夹紧体温计测量10分钟。"),
            add_q("single", "正常成人安静状态下收缩压的范围是？", ["60-80mmHg", "90-139mmHg", "140-159mmHg", "160mmHg以上"], ["B"], c112, "正常成人收缩压 90-139mmHg，舒张压 60-89mmHg。"),
            add_q("single", "口服给药时，下列做法正确的是？", ["发药后离开患者", "核对患者床号姓名", "让患者自行取药", "药物可随意更换"], ["B"], c121, "发药前需核对床号、姓名、药名、剂量、时间、用法。"),
            add_q("single", "给患者吸氧时，氧流量一般调节为？", ["1-2L/min", "2-4L/min", "6-8L/min", "10L/min以上"], ["B"], c211, "一般缺氧患者氧流量为 2-4L/min。"),
            add_q("single", "关于无菌操作，下列说法错误的是？", ["操作前洗手戴口罩", "无菌物品疑有污染应更换", "无菌持物钳可夹取油纱布", "无菌包打开后有效期24小时"], ["C"], c121, "无菌持物钳不可夹取油纱布，以免污染。"),
            add_q("single", "高热患者首选的降温措施是？", ["立即药物降温", "物理降温", "酒精擦浴全程", "加盖厚被"], ["B"], c111, "高热患者优先采用物理降温。"),
            add_q("multiple", "下列属于生命体征的有？", ["体温", "脉搏", "呼吸", "血压"], ["A", "B", "C", "D"], c11 if False else c111, "生命体征包括体温、脉搏、呼吸、血压。"),
            add_q("multiple", "口服给药“三查八对”中需核对的内容包括？", ["床号姓名", "药名剂量", "药物颜色", "用法时间"], ["A", "B", "D"], c121, "三查八对不包含药物颜色。"),
            add_q("multiple", "氧疗过程中需观察的内容有？", ["缺氧症状改善", "氧流量", "患者面色", "家属情绪"], ["A", "B", "C"], c211, "氧疗观察要点包括症状、流量及患者面色等。"),
            add_q("judge", "测量血压前应让患者安静休息5分钟以上。", ["正确", "错误"], ["A"], c112, "测量前安静休息至少5分钟。"),
            add_q("judge", "无菌物品一经打开，可连续使用48小时。", ["正确", "错误"], ["B"], c121, "无菌包打开后有效期为24小时。"),
            add_q("judge", "脉搏短绌常见于心房颤动患者。", ["正确", "错误"], ["A"], c111, "房颤患者可出现脉搏短绌。"),
            add_q("single", "吸氧时湿化瓶内应加入？", ["生理盐水", "蒸馏水或冷开水", "酒精", "葡萄糖"], ["B"], c211, "湿化瓶内加蒸馏水或冷开水至1/3-1/2。"),
            add_q("single", "为患者测血压时，袖带下缘应距肘窝？", ["1-2cm", "2-3cm", "3-4cm", "5cm"], ["B"], c112, "袖带下缘距肘窝2-3cm。"),
            add_q("judge", "给药前需确认患者身份，可采用姓名+床号双重核对。", ["正确", "错误"], ["A"], c121, "双重身份核对是给药安全的基本要求。"),
        ]

        paper = Paper(
            name="护理学基础模拟卷",
            syllabus_id=s1.id,
            status="enabled",
            mode="manual",
            category_ids=[c11.id, c12.id, c21.id],
            type_config={"single": {"count": 6, "score": 2}, "multiple": {"count": 3, "score": 3}, "judge": {"count": 3, "score": 2}},
        )
        db.add(paper)
        db.flush()
        use = [qs[i] for i in [0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11]]
        for idx, q in enumerate(use):
            score = 2 if q.type in ("single", "judge") else 3
            db.add(PaperQuestion(paper_id=paper.id, question_id=q.id, qtype=q.type, score=score, sort=idx))

        now = datetime.now().replace(microsecond=0)
        exams = [
            Exam(
                name="护理学基础模拟考试",
                paper_id=paper.id,
                start_time=now - timedelta(minutes=20),
                end_time=now + timedelta(minutes=100),
                org_scope_all=True,
                entry_type="roster",
                late_minutes=60,
                score_publish="immediate",
                anti_switch=True,
                switch_threshold=3,
                switch_rule="warn",
                random_question=False,
                random_option=False,
                description="请提前15分钟入场，考试过程中请勿切换页面。",
                published=True,
            ),
            Exam(
                name="护理学基础补考",
                paper_id=paper.id,
                start_time=now + timedelta(days=1),
                end_time=now + timedelta(days=1, hours=2),
                org_scope_all=False,
                entry_type="open",
                late_minutes=30,
                score_publish="after_end",
                description="开放入场，欢迎参加。",
                published=True,
            ),
            Exam(
                name="护理学基础上月考试",
                paper_id=paper.id,
                start_time=now - timedelta(days=3),
                end_time=now - timedelta(days=3) + timedelta(hours=2),
                org_scope_all=True,
                entry_type="roster",
                late_minutes=15,
                score_publish="after_end",
                published=True,
            ),
        ]
        from .models import ExamOrg

        db.add_all(exams)
        db.flush()
        db.add(ExamOrg(exam_id=exams[1].id, org_id=orgs[0].id))
        db.add(ExamOrg(exam_id=exams[1].id, org_id=orgs[1].id))

        db.add(
            EntryApplication(
                exam_id=exams[0].id,
                phone="18600000000",
                name="名单外考生",
                org_name="第一机构",
                status="pending",
            )
        )
        record = ExamRecord(
            exam_id=exams[0].id,
            phone="13800138001",
            name="李静",
            org_name="第二机构",
            started_at=now - timedelta(minutes=5),
            submitted_at=now - timedelta(minutes=1),
            score=16,
            total_score=30,
            correct_count=7,
            total_count=12,
            duration_seconds=240,
            submit_type="normal",
            answers={str(use[0].id): ["C"], str(use[1].id): ["B"]},
            marked=[],
            question_order=[q.id for q in use],
            option_orders={},
        )
        db.add(record)

        # 字典
        dt1 = DictType(name="所属机构", code="org_type", category="business")
        dt2 = DictType(name="试卷状态", code="paper_status", category="system")
        dt3 = DictType(name="题目来源", code="question_source", category="business")
        db.add_all([dt1, dt2, dt3])
        db.flush()
        db.add_all(
            [
                DictItem(type_id=dt1.id, label="第一机构", value="org_1", sort=1),
                DictItem(type_id=dt1.id, label="第二机构", value="org_2", sort=2),
                DictItem(type_id=dt2.id, label="草稿", value="draft", sort=1),
                DictItem(type_id=dt2.id, label="已启用", value="enabled", sort=2),
                DictItem(type_id=dt2.id, label="已停用", value="disabled", sort=3),
                DictItem(type_id=dt3.id, label="内部命题", value="internal", sort=1),
                DictItem(type_id=dt3.id, label="外部题库", value="external", sort=2),
            ]
        )

        db.commit()
        print("初始化完成：admin / 12345678，shuju01 / 12345678，guest / 12345678（已停用）")
        print("考生端手机号：13800138000（张晓明）等，验证码见发送接口返回")
    finally:
        db.close()


if __name__ == "__main__":
    seed()
