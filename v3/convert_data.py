#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
数据转换脚本 - 将分工 CSV 转为快速查询文本格式
处理复杂表头结构
"""
import pandas as pd
from pathlib import Path

SOURCE_DIR = Path("G:/AI/Project/PolyQAv2/v2/data/source")
TARGET_DIR = Path("G:/AI/Project/PolyQAv2/v2/data")

(TARGET_DIR / "quick").mkdir(parents=True, exist_ok=True)

print("=" * 50)
print("数据转换脚本 - 分工文件转纯文本")
print("=" * 50)

# ============================================================
# 1. 处理运营分工 - 跳过第一行合并表头
# ============================================================
print("\n[1/4] 处理 运营分工.csv ...")

try:
    # 跳过第一行（合并单元格表头），使用第二行作为列名
    df_yy = pd.read_csv(SOURCE_DIR / "运营分工.csv", encoding='utf-8-sig', skiprows=1)
    print(f"  读取到 {len(df_yy)} 行数据")
    print(f"  列名：{list(df_yy.columns)}")

    # 按运营负责人分组（使用第 9 列 '运营'）
    allocation_by_person = {}

    for idx, row in df_yy.iterrows():
        # 获取运营负责人 - 第 9 列（索引 8）
        person_raw = row.iloc[8] if len(row) > 8 else None
        person = str(person_raw).strip() if pd.notna(person_raw) and str(person_raw).strip() else None

        # 跳过汇总行
        if person in ['合计', '人均', None, '']:
            continue

        if not person:
            continue

        project = row.iloc[1] if len(row) > 1 else ''  # 项目列（第 2 列）
        item_name = row.iloc[2] if len(row) > 2 else ''  # 立项名（第 3 列）
        status = row.iloc[7] if len(row) > 7 else ''  # 建设情况（第 8 列）

        if person not in allocation_by_person:
            allocation_by_person[person] = []

        allocation_by_person[person].append({
            'project': str(project) if pd.notna(project) else '',
            'item_name': str(item_name) if pd.notna(item_name) else '',
            'status': str(status) if pd.notna(status) else ''
        })

    print(f"  识别到 {len(allocation_by_person)} 个负责人")

    # 生成分工查询文本
    output_lines = []
    output_lines.append("=" * 60)
    output_lines.append("人员分工索引 - 运营部")
    output_lines.append("=" * 60)
    output_lines.append("")
    output_lines.append("格式说明：")
    output_lines.append("  [姓名] - 负责的项目列表")
    output_lines.append("  * 项目名称 | 状态")
    output_lines.append("")
    output_lines.append("-" * 60)

    for person in sorted(allocation_by_person.keys()):
        projects = allocation_by_person[person]
        # 过滤掉空项目（项目名为空或只有空格）
        valid_projects = [p for p in projects if p['project'] and p['project'].strip() and p['project'] != 'nan']

        if not valid_projects:
            continue  # 跳过没有任何有效项目的负责人

        output_lines.append("")
        output_lines.append(f"[{person}] - 负责 {len(valid_projects)} 个项目")
        output_lines.append("-" * 40)
        for p in valid_projects:
            line = f"  * {p['project']}"
            if p['item_name'] and p['item_name'] != 'nan':
                line += f" ({p['item_name']})"
            if p['status'] and p['status'] != 'nan':
                line += f" | {p['status']}"
            output_lines.append(line)

    with open(TARGET_DIR / "quick" / "work_allocation_yy.txt", "w", encoding='utf-8') as f:
        f.write("\n".join(output_lines))

    print(f"  生成 work_allocation_yy.txt ({len(allocation_by_person)} 人)")

except Exception as e:
    print(f"  错误：{e}")
    import traceback
    traceback.print_exc()

# ============================================================
# 2. 处理会计分工
# ============================================================
print("\n[2/4] 处理 会计分工.csv ...")

try:
    df_kj = pd.read_csv(SOURCE_DIR / "会计分工.csv", encoding='utf-8-sig', skiprows=1)
    print(f"  读取到 {len(df_kj)} 行数据")

    allocation_by_person_kj = {}

    for idx, row in df_kj.iterrows():
        # 获取会计负责人 - 第 8 列（索引 7）
        person_raw = row.iloc[7] if len(row) > 7 else None
        person = str(person_raw).strip() if pd.notna(person_raw) and str(person_raw).strip() else None

        # 跳过汇总行和备注行
        if person in ['备注', '合计', '人均', None, '']:
            continue

        project = row.iloc[1] if len(row) > 1 else ''  # 项目列（第 2 列）
        status_col_idx = len(row) - 1  # 最后一列作为状态参考
        status = row.iloc[status_col_idx] if len(row) > status_col_idx else ''

        if person not in allocation_by_person_kj:
            allocation_by_person_kj[person] = []

        allocation_by_person_kj[person].append({
            'project': str(project) if pd.notna(project) else '',
            'status': str(status) if pd.notna(status) else ''
        })

    # 追加到分工文件
    output_lines = []
    output_lines.append("")
    output_lines.append("=" * 60)
    output_lines.append("人员分工索引 - 财务部")
    output_lines.append("=" * 60)
    output_lines.append("")

    for person in sorted(allocation_by_person_kj.keys()):
        projects = allocation_by_person_kj[person]
        # 过滤掉空项目
        valid_projects = [p for p in projects if p['project'] and p['project'].strip() and p['project'] != 'nan']

        if not valid_projects:
            continue  # 跳过没有任何有效项目的负责人

        output_lines.append(f"\n[{person}] - 负责 {len(valid_projects)} 个项目")
        output_lines.append("-" * 40)
        for p in valid_projects:
            line = f"  * {p['project']}"
            if p['status'] and p['status'] != 'nan':
                line += f" | {p['status']}"
            output_lines.append(line)

    with open(TARGET_DIR / "quick" / "work_allocation_yy.txt", "a", encoding='utf-8') as f:
        f.write("\n".join(output_lines))

    print(f"  追加财务部数据 ({len(allocation_by_person_kj)} 人)")

except Exception as e:
    print(f"  错误：{e}")

# ============================================================
# 3. 处理财务部工作（带任务状态）
# ============================================================
print("\n[3/4] 处理 财务部工作.csv ...")

try:
    # 标准 CSV 格式，无需 skiprows
    df_cw = pd.read_csv(SOURCE_DIR / "财务部工作.csv", encoding='utf-8-sig')
    print(f"  读取到 {len(df_cw)} 行数据")
    print(f"  列名：{list(df_cw.columns)}")

    tasks_by_person = {}

    for idx, row in df_cw.iterrows():
        person = row.get('牵头人', '')
        if pd.isna(person) or not str(person).strip():
            continue

        person = str(person).strip()
        project = row.get('项目', '')
        task = row.get('事项', '')
        progress = row.get('最新进度', '')
        status = row.get('完成情况', '')

        # 获取两个时间列（使用列索引避免编码问题）
        # 第 3 列=要求完成时间（年初计划），第 4 列=计划完成时间（最新计划）
        due_date_raw = str(row.iloc[3]) if len(row) > 3 else ''
        plan_date_raw = str(row.iloc[4]) if len(row) > 4 else ''

        # 清理和判断
        due_date = due_date_raw.strip() if due_date_raw and due_date_raw.strip() and due_date_raw != 'nan' else ''
        plan_date = plan_date_raw.strip() if plan_date_raw and plan_date_raw.strip() and plan_date_raw != 'nan' else ''

        # 优先使用计划完成时间（最新计划），如果没有则用要求完成时间（年初计划）
        deadline = plan_date if plan_date else due_date

        if person not in tasks_by_person:
            tasks_by_person[person] = {'items': [], 'completed': [], 'pending': []}

        item = {
            'seq': row.get('序号', idx + 1),
            'project': str(project) if pd.notna(project) else '',
            'task': str(task) if pd.notna(task) else '',
            'progress': str(progress) if pd.notna(progress) else '',
            'status': str(status) if pd.notna(status) else '',
            'deadline': deadline,
            'due_date': due_date,      # 要求完成时间（年初计划）
            'plan_date': plan_date     # 计划完成时间（最新计划）
        }

        tasks_by_person[person]['items'].append(item)

        # 判断是否完成
        is_completed = status and '已完成' in status

        if is_completed:
            tasks_by_person[person]['completed'].append(item)
        else:
            tasks_by_person[person]['pending'].append(item)

    # 生成待办任务文本
    task_lines = []
    task_lines.append("=" * 60)
    task_lines.append("待办任务索引 - 财务部")
    task_lines.append("=" * 60)
    task_lines.append("")
    task_lines.append("格式说明：")
    task_lines.append("  [姓名] - 任务列表")
    task_lines.append("  任务 | 截止时间 | 状态 | 最新进展")
    task_lines.append("")
    task_lines.append("-" * 60)

    # 先列未完成
    task_lines.append("")
    task_lines.append("【未完成的任务】")
    task_lines.append("")

    for person in sorted(tasks_by_person.keys()):
        pending = tasks_by_person[person]['pending']
        if not pending:
            continue

        task_lines.append(f"[{person} - 未完成 {len(pending)} 项]")
        task_lines.append("-" * 40)
        for item in pending:
            line = f"  {item['seq']}. {item['task']}"
            if item['project'] and item['project'] != 'nan':
                line += f" ({item['project']})"
            # 添加截止时间（默认使用最新计划时间）
            if item['plan_date']:
                line += f" [截止：{item['plan_date']}]"
            elif item['due_date']:
                line += f" [截止：{item['due_date']}]"
            if item['status'] and item['status'] != 'nan':
                line += f" | {item['status']}"
            if item['progress'] and item['progress'] != 'nan':
                progress_text = item['progress'][:50] + "..." if len(item['progress']) > 50 else item['progress']
                line += f" - {progress_text}"
            task_lines.append(line)
        task_lines.append("")

    # 再列已完成
    task_lines.append("")
    task_lines.append("【已完成的任务】")
    task_lines.append("")

    for person in sorted(tasks_by_person.keys()):
        completed = tasks_by_person[person]['completed']
        if not completed:
            continue

        task_lines.append(f"[{person} - 已完成 {len(completed)} 项]")
        for item in completed[:3]:
            task_line = f"  [完成] {item['task']}"
            if item['project'] and item['project'] != 'nan':
                task_line += f" ({item['project']})"
            task_lines.append(task_line)
        if len(completed) > 3:
            task_lines.append(f"  ... 还有 {len(completed) - 3} 项")
        task_lines.append("")

    with open(TARGET_DIR / "quick" / "tasks_pending_cw.txt", "w", encoding='utf-8') as f:
        f.write("\n".join(task_lines))

    print(f"  生成 tasks_pending_cw.txt ({len(tasks_by_person)} 人)")

except Exception as e:
    print(f"  错误：{e}")
    import traceback
    traceback.print_exc()

# ============================================================
# 4. 生成综合索引文件
# ============================================================
print("\n[4/4] 生成综合索引...")

index_lines = []
index_lines.append("# 快速查询库索引")
index_lines.append("")
index_lines.append("## 分工查询")
index_lines.append("- quick/work_allocation_yy.txt - 运营部 + 财务部分工")
index_lines.append("")
index_lines.append("## 任务查询")
index_lines.append("- quick/tasks_pending_cw.txt - 财务部待办任务")
index_lines.append("")
index_lines.append("## 使用说明")
index_lines.append("")
index_lines.append("### 分工查询类问题（读取 work_allocation_yy.txt）")
index_lines.append("- XX 负责哪些工作？")
index_lines.append("- 运营部分工情况")
index_lines.append("- 财务部谁在管 XX 项目？")
index_lines.append("")
index_lines.append("### 任务查询类问题（读取 tasks_pending_cw.txt）")
index_lines.append("- XX 还有哪些任务没完成？")
index_lines.append("- 运营部待办工作有哪些？")
index_lines.append("")

with open(TARGET_DIR / "quick" / "INDEX.txt", "w", encoding='utf-8') as f:
    f.write("\n".join(index_lines))

print("  生成 INDEX.txt")

# ============================================================
# 完成
# ============================================================
print("\n" + "=" * 50)
print("转换完成！")
print("=" * 50)
print("\n生成的文件:")
for f in TARGET_DIR.glob("quick/*.txt"):
    size = f.stat().st_size
    print(f"  - {f.name} ({size} bytes)")
