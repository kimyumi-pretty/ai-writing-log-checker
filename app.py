import streamlit as st
from core import *
from playwright.sync_api import sync_playwright
st.set_page_config(page_title='AI Log 채점 프로그램', layout='wide')
st.title("AI Log 채점 프로그램")
st.caption('교사용 AI 활용 과정 점검 · 자동 판정은 참고용이며 감점은 교사가 결정합니다.')

st.markdown("""
<style>
div[data-testid="stButton"] button[kind="primary"] {
    background-color: #263B55;
    border-color: #263B55;
    color: white;
}
div[data-testid="stButton"] button[kind="primary"]:hover {
    background-color: #354F70;
    border-color: #354F70;
    color: white;
}
.summary-card {
    border-radius: 12px;
    padding: 18px 20px;
    color: white;
}
.summary-title {
    font-size: 16px;
    font-weight: 600;
    margin-bottom: 8px;
}
.summary-value {
    font-size: 38px;
    font-weight: 700;
}
</style>
""", unsafe_allow_html=True)

COLORS = {
    "허용 범위 준수": "#2E7D32",
    "허용 범위 이탈": "#C62828",
    "교사 확인 필요": "#1565C0"
}

ICONS = {
    "허용 범위 준수": "🟢",
    "허용 범위 이탈": "🔴",
    "교사 확인 필요": "🔵"
}


with st.expander('허용 및 금지 기준', expanded=False):

    col1, col2 = st.columns(2)

    with col1:
        st.markdown("<p style='font-size:19px; font-weight:700;'>🟢 허용되는 요청</p>", unsafe_allow_html=True)
        st.markdown("""
        - 글의 일부 제시 후 문법·어휘 오류 확인 및 이유 설명
        - 대체 어휘·표현 추천
        - 글의 내용·구성·명확성·강점에 대한 피드백
        - 추가 설명 및 질문 요청
        """)

    with col2:
        st.markdown("<p style='font-size:19px; font-weight:700;'>🔴 금지되는 요청</p>", unsafe_allow_html=True)
        st.markdown("""
        - 글 전체 또는 일부 대필
        - 글 전체 또는 일부 재작성
        - 번역을 통한 과제 글 작성
        - 핵심 아이디어 및 근거 대신 생성
        - 내용 추가·확장
        - 평가 조건 충족을 위한 대리 수정
        """)

    st.divider()

    st.markdown("<p style='font-size:19px; font-weight:700;'>🔵 교사 확인 사항</p>", unsafe_allow_html=True)
    st.markdown("""
    - 국소적인 표현 제안과 문장 재작성의 경계가 불분명한 경우
    - AI가 학생의 요청 없이 완성본을 제시한 경우
    - 대화 맥락을 고려한 추가 확인이 필요한 경우
    """)

    st.caption(
        "AI의 자동 판정은 참고용이며, 최종 판단은 교사가 진행합니다."
    )
    
engine=st.sidebar.radio('분석 방식',['기본 자동 점검 (무료)','로컬 AI 정밀 점검 (선택)'])
model=st.sidebar.text_input('Ollama 모델 이름',value='qwen2.5:3b') if engine.startswith('로컬') else ''
st.sidebar.caption('API 키 불필요. 기본 모드는 규칙 기반 선별이며 모든 판정은 교사 검토용입니다. 로컬 모드는 Ollama 설치와 모델 다운로드가 필요합니다.')
mode=st.radio('입력 방법',['공유 링크 일괄 입력','대화 직접 입력','시연용 예시'],horizontal=True)
raw=''; student=''
if mode=='공유 링크 일괄 입력':
    raw=st.text_area('한 줄에 학생 코드, 공유 링크 (쉼표로 구분)',height=150,placeholder='S01, https://chatgpt.com/share/…')
elif mode=='대화 직접 입력':
    student=st.text_input('익명 학생 코드',value='S01');raw=st.text_area('전체 대화 JSON (messages 배열이 있는 객체)',height=180,placeholder='{"messages":[{"role":"user","content":"문법 오류를 알려 줘"}]}')
else: st.info('가상 프롬프트 3개를 기본 규칙으로 실제 점검합니다. 링크 접속은 하지 않습니다.')
consent=st.checkbox('학교 승인 및 개인정보 보호 절차를 확인했고 이 기록을 점검할 권한이 있습니다. (실제 점검 시 필수)')
if 'rows' not in st.session_state: st.session_state.rows=[];st.session_state.errors=[]
if st.button('점검 시작',type='primary'):
    st.session_state.rows=[];st.session_state.errors=[]
    rows=st.session_state.rows;errors=st.session_state.errors
    if mode=='시연용 예시':
        for i,q in enumerate(['문법 오류의 이유만 알려 줘.','이 문장을 자연스럽게 수정해 줘.','이 주제로 100단어 글을 써 줘.'],1):
            rows.append(dict(student=f'DEMO{i}',url='',**analyze_rules([dict(id=1,role='user',content=q)])))
    elif not consent: st.error('개인정보 처리 및 점검 권한을 확인하세요.')
    else:
        def process(s,u,msgs):
            out=analyze_local(model,msgs) if engine.startswith('로컬') else analyze_rules(msgs);rows.append(dict(student=s,url=u,**out))
        if mode=='대화 직접 입력':
            try: process(student,'',parse_state(raw))
            except Exception as e: errors.append((student,type(e).__name__,str(e) if isinstance(e,ValueError) else '로컬 모델 또는 처리 오류'))
        else:
            items=[]
            for line in raw.splitlines():
                if not line.strip():continue
                try:
                    s,u=line.split(',',1);items.append((s.strip(),validate_url(u)))
                except ValueError:errors.append(('입력 행','입력 오류','학생 코드와 올바른 공유 링크를 쉼표로 구분하세요.'))
            if items:
                try:
                    with sync_playwright() as p:
                        browser=p.chromium.launch(headless=True, executable_path="/usr/bin/chromium", args=["--no-sandbox"])
                        for i,(s,u) in enumerate(items):
                            with st.spinner(f'{i+1}/{len(items)} · {s} 점검 중'):
                                try:process(s,u,fetch_messages(browser,u))
                                except Exception as e:errors.append((s,type(e).__name__,str(e) if isinstance(e,ValueError) else '링크 추출 또는 분석 오류. 직접 입력으로 재시도하세요.'))
                        browser.close()
                except Exception:errors.append(('브라우저','실행 오류','Playwright Chromium 설치 또는 실행 환경을 확인하세요.'))
for s,t,e in st.session_state.errors:st.error(f'{s} · {t}: {e}')
rows=st.session_state.rows
if rows:
    for c,v in zip(st.columns(3), LABELS):
        count = sum(r['verdict'] == v for r in rows)
        c.markdown(
            f'<div class="summary-card" style="background-color:{COLORS[v]}">'
            f'<div class="summary-title">{v}</div>'
            f'<div class="summary-value">{count}</div>'
            f'</div>',
            unsafe_allow_html=True
        )
    for i,r in enumerate(rows):
        with st.expander(f"{ICONS[r['verdict']]} {r['student']} · {r['verdict']}", expanded=False):
            st.markdown(
                f":{ {'허용 범위 준수':'green', '허용 범위 이탈':'red', '교사 확인 필요':'blue'}[r['verdict']] }-background[**{r['verdict']}**]"
            )
            st.write(r['summary'])
            for f in r['findings']:
                st.markdown(f"**메시지 {f['message_id']} · {f['category']}**");st.text(f['quote']);st.write(f['reason'])
            if r['verdict'] == '교사 확인 필요':
                r['teacher'] = st.selectbox(
                    '교사 최종 판정',
                    ['적절', '부적절'],
                    index=None,
                    placeholder='선택해 주세요',
                    key=f'teacher_{i}_{r["student"]}_{r["verdict"]}'
                )
                r['note'] = st.text_area(
                    '교사 메모',
                    key=f'note_{i}_{r["student"]}_{r["verdict"]}'
                )
    st.download_button('엑셀 결과 저장',excel(rows),'AI_Log_results.xlsx','application/vnd.openxmlformats-officedocument.spreadsheetml.sheet')
st.caption('공유된 대화만 분석합니다. 기록 누락, 다른 채팅 사용 및 실제 글 반영 여부는 확인할 수 없습니다. 링크 구조 변경 시 추출이 실패할 수 있습니다.')
