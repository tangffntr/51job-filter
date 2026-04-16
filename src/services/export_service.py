import io
from typing import List, Dict, Any, Optional
import openpyxl
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from fastapi.responses import StreamingResponse


HEADER_STYLE = Font(bold=True, color="FFFFFF", size=11)
HEADER_FILL = PatternFill(start_color="4472C4", end_color="4472C4", fill_type="solid")
HEADER_ALIGNMENT = Alignment(horizontal="center", vertical="center")
THIN_BORDER = Border(
    left=Side(style="thin"),
    right=Side(style="thin"),
    top=Side(style="thin"),
    bottom=Side(style="thin"),
)


def _style_header(ws, row: int, max_col: int):
    for col in range(1, max_col + 1):
        cell = ws.cell(row=row, column=col)
        cell.font = HEADER_STYLE
        cell.fill = HEADER_FILL
        cell.alignment = HEADER_ALIGNMENT
        cell.border = THIN_BORDER


def _style_data(ws, start_row: int, end_row: int, max_col: int):
    for row in range(start_row, end_row + 1):
        for col in range(1, max_col + 1):
            cell = ws.cell(row=row, column=col)
            cell.border = THIN_BORDER
            cell.alignment = Alignment(vertical="center", wrap_text=True)


RESUME_FIELDS = [
    ("id", "ID"),
    ("user_name", "姓名"),
    ("sex", "性别"),
    ("age", "年龄"),
    ("work_year", "工作年限"),
    ("degree", "学历"),
    ("school", "学校"),
    ("major", "专业"),
    ("area", "当前所在地"),
    ("expect_area", "期望工作地"),
    ("expect_func", "期望职位"),
    ("expect_salary", "期望薪资"),
    ("recent_company", "最近公司"),
    ("recent_position", "最近职位"),
    ("recent_industry", "最近行业"),
    ("job_name", "岗位名称"),
    ("source", "来源"),
    ("score.total_score", "总分"),
    ("score.grade", "等级"),
    ("score.grade_desc", "等级说明"),
    ("greeted", "已打招呼"),
    ("greeting_time", "打招呼时间"),
    ("created_at", "创建时间"),
]


def export_resumes_to_excel(resumes_list: List[Dict[str, Any]], job_name: str = "全部岗位") -> StreamingResponse:
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "简历列表"
    headers = [f for _, f in RESUME_FIELDS]
    for col, header in enumerate(headers, 1):
        ws.cell(row=1, column=col, value=header)
    _style_header(ws, 1, len(headers))
    for row_idx, resume in enumerate(resumes_list, 2):
        for col_idx, (field, _) in enumerate(RESUME_FIELDS, 1):
            value = resume
            for part in field.split("."):
                if isinstance(value, dict):
                    value = value.get(part, "")
                else:
                    value = ""
            if field == "greeted":
                value = "是" if value else "否"
            ws.cell(row=row_idx, column=col_idx, value=value)
    _style_data(ws, 2, len(resumes_list) + 1, len(headers))
    for col_idx in range(1, len(headers) + 1):
        ws.column_dimensions[openpyxl.utils.get_column_letter(col_idx)].width = 18
    ws2 = wb.create_sheet("评分详情")
    score_headers = ["ID", "姓名", "岗位匹配(28)", "工作经验(28)", "硬技能(20)", "学历(10)", "期望薪资(6)", "地域(5)", "年龄(3)", "总分", "等级"]
    for col, header in enumerate(score_headers, 1):
        ws2.cell(row=1, column=col, value=header)
    _style_header(ws2, 1, len(score_headers))
    for row_idx, resume in enumerate(resumes_list, 2):
        score = resume.get("score", {})
        values = [
            resume.get("id", ""),
            resume.get("user_name", ""),
            score.get("job_title_score", 0),
            score.get("work_exp_score", 0),
            score.get("skills_score", 0),
            score.get("degree_score", 0),
            score.get("salary_score", 0),
            score.get("location_score", 0),
            score.get("age_score", 0),
            score.get("total_score", 0),
            score.get("grade", ""),
        ]
        for col_idx, val in enumerate(values, 1):
            ws2.cell(row=row_idx, column=col_idx, value=val)
    _style_data(ws2, 2, len(resumes_list) + 1, len(score_headers))
    for col_idx in range(1, len(score_headers) + 1):
        ws2.column_dimensions[openpyxl.utils.get_column_letter(col_idx)].width = 18
    buffer = io.BytesIO()
    wb.save(buffer)
    buffer.seek(0)
    return StreamingResponse(
        buffer,
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        headers={"Content-Disposition": f"attachment; filename=resumes_{job_name}.xlsx"},
    )


def export_greetings_to_excel(greetings_list: List[Dict[str, Any]]) -> StreamingResponse:
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "打招呼记录"
    headers = ["ID", "姓名", "岗位ID", "岗位名称", "消息内容", "状态", "打招呼时间", "创建时间"]
    for col, header in enumerate(headers, 1):
        ws.cell(row=1, column=col, value=header)
    _style_header(ws, 1, len(headers))
    for row_idx, g in enumerate(greetings_list, 2):
        values = [
            g.get("id", ""),
            g.get("user_name", ""),
            g.get("job_id", ""),
            g.get("job_name", ""),
            g.get("message", ""),
            g.get("status", ""),
            g.get("greeting_time", ""),
            g.get("created_at", ""),
        ]
        for col_idx, val in enumerate(values, 1):
            ws.cell(row=row_idx, column=col_idx, value=val)
    _style_data(ws, 2, len(greetings_list) + 1, len(headers))
    for col_idx in range(1, len(headers) + 1):
        ws.column_dimensions[openpyxl.utils.get_column_letter(col_idx)].width = 22
    buffer = io.BytesIO()
    wb.save(buffer)
    buffer.seek(0)
    return StreamingResponse(
        buffer,
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        headers={"Content-Disposition": "attachment; filename=greetings.xlsx"},
    )
