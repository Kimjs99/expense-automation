import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from datetime import datetime
import gspread
from oauth2client.service_account import ServiceAccountCredentials

# 페이지 설정
st.set_page_config(
    page_title="가계부 대시보드",
    page_icon="💰",
    layout="wide"
)

# 제목
st.title("💰 가계부 대시보드")

# 데이터 로드 함수
@st.cache_data(ttl=600)
def load_data():
    sheet_id = "16AaxkbubgUpAfi7BsbsOtgKVUCOzPiro1q3FYrC6I6E"
    json_key_file = 'spreadsheet-automation.json'
    
    try:
        # 인증 범위 설정
        scope = ['https://spreadsheets.google.com/feeds', 'https://www.googleapis.com/auth/drive']
        
        # 인증 정보 로드 (Streamlit Cloud Secrets 우선 확인)
        if "gcp_service_account" in st.secrets:
            creds = ServiceAccountCredentials.from_json_keyfile_dict(dict(st.secrets["gcp_service_account"]), scope)
        else:
            # 로컬 파일 사용
            creds = ServiceAccountCredentials.from_json_keyfile_name(json_key_file, scope)
            
        client = gspread.authorize(creds)
        
        # 시트 열기 (ID로 접근)
        doc = client.open_by_key(sheet_id)
        
        # 첫 번째 워크시트 선택 (gid=0에 해당)
        sheet = doc.get_worksheet(0) 
        
        # 데이터 가져오기 (모든 레코드)
        data = sheet.get_all_records()
        
        # 데이터프레임 변환
        if not data:
            return None, "데이터가 비어있습니다."
            
        df = pd.DataFrame(data)
        
        return df, None
    except Exception as e:
        return None, str(e)

def preprocess_data(df):
    """데이터 전처리 함수"""
    # 컬럼명 공백 제거
    df.columns = df.columns.str.strip()
    
    # 필수 컬럼 확인 및 매핑
    # 예상 컬럼: 날짜, 내용, 금액, 분류, 수입/지출 구분 등
    # 실제 데이터에 맞게 조정 필요. 여기서는 일반적인 이름으로 가정하고 매핑 시도
    
    # 날짜 컬럼 찾기
    date_col = next((col for col in df.columns if '날짜' in col or 'date' in col.lower()), None)
    if date_col:
        df['Date'] = pd.to_datetime(df[date_col], errors='coerce')
        df = df.dropna(subset=['Date'])
    
    # 금액/수입/지출 처리
    # 케이스 1: '수입', '지출' 컬럼이 따로 있는 경우
    income_col = next((col for col in df.columns if '수입' in col), None)
    expense_col = next((col for col in df.columns if '지출' in col), None)
    
    # 케이스 2: '금액' 컬럼과 '구분'(수입/지출) 컬럼이 있는 경우
    amount_col = next((col for col in df.columns if '금액' in col), None)
    type_col = next((col for col in df.columns if '구분' in col or 'type' in col.lower()), None)
    
    # 분류/카테고리
    category_col = next((col for col in df.columns if '분류' in col or 'category' in col.lower()), None)
    if category_col:
        df['Category'] = df[category_col]
    else:
        df['Category'] = '기타'

    # 내용
    desc_col = next((col for col in df.columns if '내용' in col or 'desc' in col.lower()), None)
    if desc_col:
        df['Description'] = df[desc_col]
    else:
        df['Description'] = '-'

    # 수입/지출 통합
    if income_col and expense_col:
        # 콤마 제거 및 숫자 변환
        for col in [income_col, expense_col]:
            if df[col].dtype == object:
                df[col] = df[col].astype(str).str.replace(',', '').str.replace('nan', '0')
                df[col] = pd.to_numeric(df[col], errors='coerce').fillna(0)
        
        df['Income'] = df[income_col]
        df['Expense'] = df[expense_col]
    elif amount_col and type_col:
        # 금액 전처리
        if df[amount_col].dtype == object:
            df[amount_col] = df[amount_col].astype(str).str.replace(',', '')
            df[amount_col] = pd.to_numeric(df[amount_col], errors='coerce').fillna(0)
            
        df['Income'] = df.apply(lambda x: x[amount_col] if '수입' in str(x[type_col]) else 0, axis=1)
        df['Expense'] = df.apply(lambda x: x[amount_col] if '지출' in str(x[type_col]) else 0, axis=1)
    else:
        # 컬럼을 찾지 못한 경우 기본값 (데모용)
        df['Income'] = 0
        df['Expense'] = 0
        
    return df

# 메인 로직
df, error = load_data()

if error == "PERMISSION_ERROR":
    st.error("🔒 데이터 접근 권한이 없습니다.")
    st.markdown("""
    **해결 방법:**
    1. 구글 시트를 엽니다.
    2. 우측 상단의 **'공유'** 버튼을 클릭합니다.
    3. '일반 액세스'를 **'링크가 있는 모든 사용자'**로 변경합니다.
    4. 새로고침 하세요.
    """)
    st.stop()
elif error:
    st.error(f"데이터 로드 오류: {error}")
    st.stop()

if df is not None:
    # 전처리
    try:
        processed_df = preprocess_data(df.copy())
        
        # 사이드바 필터
        st.sidebar.header("🔍 필터")

        # 최신 정보 반영 버튼
        if st.sidebar.button("🔄 최신 정보 반영"):
            load_data.clear()
            st.rerun()
        
        # 필터 방식 선택
        filter_mode = st.sidebar.radio("기간 선택 방식", ["월별 선택", "직접 지정"])
        
        processed_df['YearMonth'] = processed_df['Date'].dt.strftime('%Y-%m')
        
        if filter_mode == "월별 선택":
            unique_months = sorted(processed_df['YearMonth'].unique(), reverse=True)
            selected_month = st.sidebar.selectbox("월 선택", list(unique_months))
            
            # 선택된 월의 시작일과 종료일 계산
            month_start = pd.to_datetime(selected_month + "-01")
            if selected_month[5:] == '12':
                next_month = str(int(selected_month[:4]) + 1) + "-01"
            else:
                next_month = selected_month[:4] + "-" + str(int(selected_month[5:]) + 1).zfill(2)
            
            month_end = pd.to_datetime(next_month + "-01") - pd.Timedelta(days=1)
            
            mask = (processed_df['Date'] >= month_start) & (processed_df['Date'] <= month_end)
            st.sidebar.info(f"선택된 기간: {selected_month}")
            
        else: # 직접 지정
            min_date = processed_df['Date'].min()
            max_date = processed_df['Date'].max()
            
            start_date = st.sidebar.date_input("시작일", min_date)
            end_date = st.sidebar.date_input("종료일", max_date)
            
            mask = (processed_df['Date'].dt.date >= start_date) & (processed_df['Date'].dt.date <= end_date)
        
        # 카테고리 필터
        categories = ['전체'] + list(processed_df['Category'].unique())
        selected_category = st.sidebar.selectbox("카테고리", categories)
        
        if selected_category != '전체':
            mask = mask & (processed_df['Category'] == selected_category)
            
        filtered_df = processed_df.loc[mask]
        
        # KPI 지표
        total_income = filtered_df['Income'].sum()
        total_expense = filtered_df['Expense'].sum()
        balance = total_income - total_expense
        
        col1, col2, col3 = st.columns(3)
        col1.metric("총 수입", f"{total_income:,.0f}원")
        col2.metric("총 지출", f"{total_expense:,.0f}원", delta=f"-{total_expense:,.0f}원", delta_color="inverse")
        col3.metric("잔액", f"{balance:,.0f}원", delta_color="normal" if balance >= 0 else "inverse")
        
        st.divider()
        
        # 차트 영역
        col_left, col_right = st.columns(2)
        
        with col_left:
            st.subheader("📊 지출 카테고리 비율")
            if total_expense > 0:
                expense_by_cat = filtered_df[filtered_df['Expense'] > 0].groupby('Category')['Expense'].sum().reset_index()
                fig_pie = px.pie(expense_by_cat, values='Expense', names='Category', hole=0.4)
                st.plotly_chart(fig_pie, use_container_width=True)
            else:
                st.info("지출 데이터가 없습니다.")
                
        with col_right:
            st.subheader("📅 월별 수입/지출 추이")
            # 월별 집계
            daily_stats = filtered_df.resample('M', on='Date')[['Income', 'Expense']].sum().reset_index()
            daily_stats['Date'] = daily_stats['Date'].dt.strftime('%Y-%m')
            
            fig_bar = go.Figure()
            fig_bar.add_trace(go.Bar(x=daily_stats['Date'], y=daily_stats['Income'], name='수입', marker_color='green'))
            fig_bar.add_trace(go.Bar(x=daily_stats['Date'], y=daily_stats['Expense'], name='지출', marker_color='red'))
            
            fig_bar.update_layout(barmode='group', xaxis_title='월', yaxis_title='금액')
            st.plotly_chart(fig_bar, use_container_width=True)
            
        # 상세 데이터
        st.subheader("📝 상세 내역")
        display_cols = ['Date', 'Category', 'Description', 'Income', 'Expense']
        st.dataframe(
            filtered_df[display_cols].sort_values('Date', ascending=False),
            use_container_width=True,
            column_config={
                "Date": st.column_config.DateColumn("날짜", format="YYYY-MM-DD"),
                "Income": st.column_config.NumberColumn("수입", format="%d원"),
                "Expense": st.column_config.NumberColumn("지출", format="%d원"),
            }
        )
        
    except Exception as e:
        st.error(f"데이터 처리 중 오류가 발생했습니다: {e}")
        st.write("컬럼 목록:", df.columns.tolist())
else:
    st.info("데이터를 로드하는 중입니다...")
