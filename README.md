# 가계부 대시보드 (Expense Dashboard)

구글 스프레드시트와 연동하여 수입/지출 내역을 시각화하는 Streamlit 대시보드입니다.

## 기능

- **데이터 연동**: 구글 스프레드시트의 데이터를 실시간으로 불러옵니다.
- **기간 필터링**: 월별 선택 또는 직접 날짜 지정이 가능합니다.
- **카테고리별 분석**: 지출 카테고리별 비율을 파이 차트로 보여줍니다.
- **월별 추이**: 월별 수입/지출 흐름을 막대 그래프로 확인합니다.
- **상세 내역**: 필터링된 상세 거래 내역을 테이블로 제공합니다.

## 설치 방법

1. 저장소를 클론합니다.
   ```bash
   git clone <repository-url>
   cd expense-dashboard
   ```

2. 가상환경을 생성하고 패키지를 설치합니다.
   ```bash
   python -m venv venv
   source venv/bin/activate  # Mac/Linux
   # venv\Scripts\activate  # Windows
   pip install -r requirements.txt
   ```

## 설정 (구글 시트 연동)

1. 구글 클라우드 콘솔에서 서비스 계정을 생성하고 키 파일(`json`)을 다운로드 받습니다.
2. 다운로드 받은 키 파일 이름을 `spreadsheet-automation.json`으로 변경하여 프로젝트 루트 폴더에 둡니다.
3. 구글 시트의 [공유] 설정에서 서비스 계정 이메일(`client_email` in json)을 추가합니다.

## 실행

```bash
streamlit run app.py
```

## 주의사항

- `spreadsheet-automation.json` 파일은 보안상 깃허브에 업로드되지 않도록 `.gitignore`에 포함되어 있습니다.

