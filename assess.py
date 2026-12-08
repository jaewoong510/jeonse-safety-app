
import sqlite3
import pandas as pd
from pathlib import Path


# 데이터베이스 불러오기
def load_data():

    path = Path(__file__).resolve().parent / "data" / "trades.db"

    conn = sqlite3.connect(
        path.as_uri() + "?mode=ro",
        uri=True
    )

    df = pd.read_sql_query("SELECT * FROM trades", conn)

    conn.close()

    return df


# 유사 매매 거래 검색
def find_similar(df, dong, jibun, house_type, area):

    # 기본 조건에 맞는 거래 검색
    candidates = df[
        (df["dong"] == dong) &
        (df["house_type"] == house_type) &
        (df["type"] == "매매") &
        (df["is_canceled"] == 0) &
        (df["price_manwon"] > 0) &
        (df["area_m2"] > 0) &
        (abs(df["area_m2"] - area) <= 5)
    ].copy()

    # 같은 지번의 거래 검색
    same_building = candidates[
        candidates["jibun"] == jibun
    ]

    # 같은 지번의 거래 우선 사용
    if len(same_building) >= 3:
        result = same_building.copy()
        method = "동일 지번 거래"

    else:
        result = candidates.copy()
        method = "같은 법정동의 유사 거래"

    # 제곱미터당 매매가격 계산
    result["unit_price"] = (
        result["price_manwon"] / result["area_m2"]
    )

    # 최신 거래부터 정렬
    result = result.sort_values(
        "deal_date", ascending=False
    )

    return result, method

# 추정 매매가격 계산
def estimate_price(result, area):

    # 비교 거래가 3건 미만이면 계산하지 않음
    if len(result) < 3:
        return None

    # 단위면적당 매매가격의 중앙값
    median_price = result["unit_price"].median()

    # 대상 주택의 매매가격 추정
    estimated_price = median_price * area

    return estimated_price


# 예상 전세가율 계산
def calculate_ratio(deposit, estimated_price):

    if estimated_price is None or estimated_price <= 0:
        return None

    ratio = deposit / estimated_price * 100

    return ratio


# 전세가율 위험 등급 분류
def classify_risk(ratio):

    if ratio is None:
        return "데이터 부족"

    elif ratio < 70:
        return "상대적으로 낮음"

    elif ratio < 90:
        return "주의"

    elif ratio < 100:
        return "고위험"

    else:
        return "매매가 대비 보증금 과다"

# 유사 전세 거래 검색
def find_similar_rent(df, dong, jibun, house_type, area):

    candidates = df[
        (df["dong"] == dong)
        & (df["house_type"] == house_type)
        & (df["type"] == "전월세")
        & (df["monthly_rent"] == 0)
        & (df["is_canceled"] == 0)
        & (df["deposit_manwon"] > 0)
        & (df["area_m2"] > 0)
        & (abs(df["area_m2"] - area) <= 5)
    ].copy()

    # 동일 지번 거래 검색
    same_building = candidates[
        candidates["jibun"] == jibun
    ]

    if jibun and len(same_building) >= 3:

        result = same_building.copy()
        method = "동일 지번 거래"

    else:

        result = candidates.copy()
        method = "같은 법정동의 유사 거래"

    # 단위면적당 전세보증금 계산
    result["unit_deposit"] = (
        result["deposit_manwon"] / result["area_m2"]
    )

    # 최신 거래순 정렬
    result = result.sort_values(
        "deal_date", ascending=False
    )

    return result, method


# 주변 전세 시세 추정
def estimate_rent(result, area):

    if len(result) < 3:
        return None

    median_deposit = result["unit_deposit"].median()

    estimated_rent = median_deposit * area

    return estimated_rent


# 주변 전세 시세 대비 보증금 비율 계산
def calculate_rent_ratio(deposit, estimated_rent):

    if estimated_rent is None or estimated_rent <= 0:
        return None

    return deposit / estimated_rent * 100

# 추정 근거 평가
def evaluate_confidence(
    result, method, price_column, reference_date=None
):

    count = len(result)

    # 비교 거래 부족
    if count < 3:
        return None

    # 1. 거래 건수 점수 (30점)
    if count >= 10:
        count_score = 30
    elif count >= 5:
        count_score = 20
    else:
        count_score = 10

    # 2. 위치 유사성 점수 (30점)
    if method == "동일 지번 거래":
        location_score = 30
    else:
        location_score = 15

    # 3. 거래 최신성 점수 (20점)
    dates = pd.to_datetime(
        result["deal_date"],
        errors="coerce"
    )

    if reference_date is None:
        reference_date = pd.Timestamp.today().normalize()
    else:
        reference_date = pd.Timestamp(reference_date)

    six_months_ago = (
        reference_date - pd.DateOffset(months=6)
    )

    recent_count = (
        (dates >= six_months_ago)
        & (dates <= reference_date)
    ).sum()

    recent_ratio = recent_count / count * 100

    if recent_ratio >= 70:
        recent_score = 20
    elif recent_ratio >= 40:
        recent_score = 10
    else:
        recent_score = 0

    # 4. 가격 일관성 점수 (20점)
    prices = result[price_column]

    mean_price = prices.mean()
    std_price = prices.std(ddof=0)

    if mean_price <= 0 or pd.isna(mean_price):
        return None

    cv = std_price / mean_price * 100

    if pd.isna(cv):
        return None

    if cv <= 10:
        variation_score = 20
    elif cv <= 20:
        variation_score = 15
    elif cv <= 30:
        variation_score = 10
    else:
        variation_score = 0

    # 5. 종합 점수 계산
    total_score = (
        count_score
        + location_score
        + recent_score
        + variation_score
    )

    # 6. 추정 근거 등급
    if total_score >= 80:
        grade = "높음"
    elif total_score >= 60:
        grade = "보통"
    else:
        grade = "낮음"

    # 7. 평가 결과 반환
    return {
        "score": total_score,
        "grade": grade,
        "count": count,
        "method": method,
        "recent_count": recent_count,
        "recent_ratio": recent_ratio,
        "cv": cv,
        "count_score": count_score,
        "location_score": location_score,
        "recent_score": recent_score,
        "variation_score": variation_score
    }
