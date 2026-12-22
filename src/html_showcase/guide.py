"""Interactive terminal front end to the same state used by the host assistant."""
from pathlib import Path
from .projects import project
from .library import read_json
from .designs import DESIGNS


def guide(args):
    root=Path(args.project_dir).expanduser().resolve()

    def call(name,**kw):
        return project(name,dict(project_dir=str(root),**kw))

    def confirm(stage, message):
        if stage in state["approved"]:
            return True
        if state["mode"] in ("quick","autonomous") or (stage=="outline" and state["mode"]=="design"):
            return True
        if input(message+" [y/N] ").strip().lower() not in ("y","yes","确认","好","是"):
            print("进度已保存。下次用同一目录继续。")
            return False
        call("approve_stage",stage=stage)
        return True

    if not (root/"project.json").exists():
        source=read_json(args.deck) if args.deck else None
        title=source["title"] if source else input("这次演示的主题是什么？ ").strip()
        opts=dict(title=title,mode=args.mode,profile=args.profile)
        if source:
            opts.update(data=source,base_dir=str(Path(args.deck).expanduser().resolve().parent),
                        brief={k:source[k] for k in ("audience","goal") if source.get(k)})
        elif args.mode=="design":
            raise ValueError("设计模式需要 --deck 原稿.json")
        call("start_project",**opts)
    state=call("resume_project")
    if args.profile and (state.get("profile") or {}).get("name")!=args.profile:
        raise ValueError("已有项目保持原配置，请用 project apply_profile 显式切换")
    if state.get("profile"):
        print("当前配置",state["profile"]["name"],state["profile"]["version"])
    if state["deck_file_changed"]:
        check=call("verify_changes")
        print("外部修改",check["global_fields"],check["pages"],"违反锁定",check["violations"])
        if check["violations"] or input("应用这些改动并重新确认？ [y/N] ").lower()!="y":
            return 0
        call("verify_changes",apply=True)
    while True:
        state=call("resume_project")
        if not state["questions"]:
            break
        print("回车采用建议，- 跳过，* 全部按建议，q 保存退出。")
        for q in state["questions"]:
            print(q["question"],"建议",q["recommended"])
            print("  ".join(f"{i}. {v}" for i,v in enumerate(q["options"],1)))
            value=input("> ").strip()
            if value=="q":
                return 0
            if value=="*":
                call("update_brief",defaults=True)
                break
            if value=="-":
                call("update_brief",skip=[q["key"]])
                continue
            if q["key"]=="minutes" and value and (not value.isdigit() or not 1<=int(value)<=1440):
                print("请用正整数填写分钟数。")
                break
            if value.isdigit() and 1<=int(value)<=len(q["options"]):
                value=q["options"][int(value)-1]
            call("update_brief",brief={q["key"]:value or q["recommended"]})
    print(root/"BRIEF.md")
    if not state["data"]:
        arc=state["narrative"]
        print("推荐结构",arc["name"],arc["structure"],arc["reason"])
        print("输入真实提纲，每行一个标题，可用中文冒号补充要点。空行结束。")
        lines=[]
        while True:
            line=input("> ").strip()
            if not line:
                break
            lines.append(line)
        if not lines:
            return 0
        call("create_storyboard",outline=lines,narrative=arc["name"])
        state=call("resume_project")
    print((root/"STORYBOARD.md").read_text(encoding="utf8"))
    if not confirm("outline","确认大纲？"):
        return 0
    if "design" not in state["approved"]:
        if not state["proposal"]:
            call("propose_design")
        print(root/"previews/options.html")
        if state["mode"] not in ("quick","autonomous"):
            print("可选风格",", ".join(DESIGNS))
            design=input("输入风格标识，回车保留当前推荐，q 保存退出 > ").strip()
            if design=="q":
                return 0
            if design:
                call("propose_design",design=design)
        print(root/"previews/design.html")
        if not confirm("design","确认设计？"):
            return 0
    if "final" not in state["approved"]:
        reviewed=call("review_project")
        print(reviewed["preview"],root/"reviews/review.json",sep="\n")
        if not confirm("final","确认成品并生成本地交付包？"):
            return 0
    print(call("deliver_project",audit=True)["packages"])
    return 0
