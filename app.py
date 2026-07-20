import html
import json
import os
import uuid

import streamlit as st

DATA_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "todos_data.json")
CATEGORIES = ["업무", "개인", "공부"]
CATEGORY_COLORS = {
    "업무": ("#dbeafe", "#1d4ed8"),
    "개인": ("#dcfce7", "#15803d"),
    "공부": ("#f3e8ff", "#7e22ce"),
}
AUTO_OPTION = "자동 분류"
CATEGORY_OPTIONS = [AUTO_OPTION] + CATEGORIES

KEYWORD_MAP = {
    "업무": [
        "회의", "보고서", "프로젝트", "미팅", "업무", "메일", "이메일", "발표",
        "계약", "출장", "결재", "마감", "고객", "클라이언트", "기획", "회사",
        "사무실", "팀장", "협업", "야근",
    ],
    "공부": [
        "공부", "시험", "강의", "과제", "숙제", "스터디", "독서", "논문",
        "수업", "학교", "학원", "자격증", "토익", "영어", "코딩", "강좌",
        "복습", "예습",
    ],
    "개인": [
        "운동", "병원", "약속", "여행", "쇼핑", "청소", "빨래", "가족",
        "친구", "생일", "취미", "헬스", "장보기", "산책", "휴식",
    ],
}


def classify_category(text):
    lowered = text.lower()
    scores = {category: 0 for category in CATEGORIES}
    for category, keywords in KEYWORD_MAP.items():
        for keyword in keywords:
            if keyword.lower() in lowered:
                scores[category] += 1
    best_category = max(scores, key=scores.get)
    return best_category if scores[best_category] > 0 else "개인"


st.set_page_config(page_title="My Todo", page_icon="✅")


def load_todos():
    if not os.path.exists(DATA_FILE):
        return []
    try:
        with open(DATA_FILE, "r", encoding="utf-8") as f:
            data = json.load(f)
    except (json.JSONDecodeError, OSError):
        return []
    if not isinstance(data, list):
        return []

    todos = []
    for item in data:
        if not isinstance(item, dict):
            continue
        text = str(item.get("text", "")).strip()
        if not text:
            continue
        category = item.get("category")
        if category not in CATEGORIES:
            category = "개인"
        todos.append({
            "id": item.get("id") or str(uuid.uuid4()),
            "text": text,
            "category": category,
            "completed": bool(item.get("completed", False)),
        })
    return todos


def save_todos(todos):
    with open(DATA_FILE, "w", encoding="utf-8") as f:
        json.dump(todos, f, ensure_ascii=False, indent=2)


if "todos" not in st.session_state:
    st.session_state.todos = load_todos()
if "editing_id" not in st.session_state:
    st.session_state.editing_id = None
if "filter" not in st.session_state:
    st.session_state.filter = "전체"


def add_todo(text, category):
    text = text.strip()
    if not text:
        return
    st.session_state.todos.append({
        "id": str(uuid.uuid4()),
        "text": text,
        "category": category,
        "completed": False,
    })
    save_todos(st.session_state.todos)


def delete_todo(todo_id):
    st.session_state.todos = [t for t in st.session_state.todos if t["id"] != todo_id]
    if st.session_state.editing_id == todo_id:
        st.session_state.editing_id = None
    save_todos(st.session_state.todos)


def toggle_complete(todo_id):
    for t in st.session_state.todos:
        if t["id"] == todo_id:
            t["completed"] = not t["completed"]
            break
    save_todos(st.session_state.todos)


def save_edit(todo_id, text, category):
    text = text.strip()
    if not text:
        return
    for t in st.session_state.todos:
        if t["id"] == todo_id:
            t["text"] = text
            t["category"] = category
            break
    st.session_state.editing_id = None
    save_todos(st.session_state.todos)


st.title("할 일 목록")

# 할일 추가 (입력창에서 Enter를 눌러도 추가됨 - st.form 기본 동작)
with st.form("add_form", clear_on_submit=True):
    cols = st.columns([3, 1, 1])
    new_text = cols[0].text_input(
        "할 일", placeholder="할 일을 입력하세요", label_visibility="collapsed"
    )
    new_category_choice = cols[1].selectbox(
        "카테고리", CATEGORY_OPTIONS, index=0, label_visibility="collapsed"
    )
    submitted = cols[2].form_submit_button("추가", use_container_width=True)
    st.caption("카테고리를 '자동 분류'로 두면 할 일 내용의 키워드를 보고 업무/개인/공부 중 하나로 자동 지정합니다.")
    if submitted:
        trimmed = new_text.strip()
        if trimmed:
            if new_category_choice == AUTO_OPTION:
                resolved_category = classify_category(trimmed)
                st.toast(f"'{resolved_category}' 카테고리로 자동 분류되었습니다.")
            else:
                resolved_category = new_category_choice
            add_todo(trimmed, resolved_category)

# 카테고리 필터
filter_options = ["전체"] + CATEGORIES
filter_cols = st.columns(len(filter_options))
for col, option in zip(filter_cols, filter_options):
    is_active = st.session_state.filter == option
    if col.button(
        option,
        key=f"filter_{option}",
        type="primary" if is_active else "secondary",
        use_container_width=True,
    ):
        st.session_state.filter = option
        st.rerun()

# 필터 적용
if st.session_state.filter == "전체":
    filtered = st.session_state.todos
else:
    filtered = [t for t in st.session_state.todos if t["category"] == st.session_state.filter]

# 진행률 표시 (현재 필터 기준)
total = len(filtered)
done = sum(1 for t in filtered if t["completed"])
percent = int(round(done / total * 100)) if total else 0
st.caption(f"{done}/{total} 완료 ({percent}%)")
st.progress(percent / 100)

st.divider()

# 할일 목록
if not filtered:
    st.caption("표시할 할 일이 없습니다.")
else:
    for todo in filtered:
        if st.session_state.editing_id == todo["id"]:
            with st.form(key=f"edit_form_{todo['id']}"):
                cols = st.columns([3, 1, 1])
                edit_text = cols[0].text_input(
                    "수정", value=todo["text"], label_visibility="collapsed"
                )
                edit_category = cols[1].selectbox(
                    "카테고리",
                    CATEGORIES,
                    index=CATEGORIES.index(todo["category"]),
                    label_visibility="collapsed",
                )
                save_clicked = cols[2].form_submit_button("저장", use_container_width=True)
                if save_clicked:
                    save_edit(todo["id"], edit_text, edit_category)
                    st.rerun()
            if st.button("취소", key=f"cancel_{todo['id']}"):
                st.session_state.editing_id = None
                st.rerun()
        else:
            cols = st.columns([0.6, 3, 0.8, 0.8])

            checked = cols[0].checkbox(
                "완료", value=todo["completed"], key=f"check_{todo['id']}", label_visibility="collapsed"
            )
            if checked != todo["completed"]:
                toggle_complete(todo["id"])
                st.rerun()

            bg, fg = CATEGORY_COLORS[todo["category"]]
            safe_text = html.escape(todo["text"])
            if todo["completed"]:
                text_html = f'<span style="text-decoration:line-through;color:#9ca3af;">{safe_text}</span>'
            else:
                text_html = f'<span>{safe_text}</span>'
            badge_html = (
                f'<span style="background:{bg};color:{fg};padding:2px 8px;'
                f'border-radius:999px;font-size:0.75rem;font-weight:600;margin-right:8px;">'
                f'{todo["category"]}</span>'
            )
            cols[1].markdown(badge_html + text_html, unsafe_allow_html=True)

            if cols[2].button("수정", key=f"edit_{todo['id']}", use_container_width=True):
                st.session_state.editing_id = todo["id"]
                st.rerun()
            if cols[3].button("삭제", key=f"delete_{todo['id']}", use_container_width=True):
                delete_todo(todo["id"])
                st.rerun()
