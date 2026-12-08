import altair as alt
import streamlit as st
import pandas as pd
from market import show_market

from assess import (
    load_data,
    find_similar,
    estimate_price,
    calculate_ratio,
    classify_risk,
    find_similar_rent,
    estimate_rent,
    calculate_rent_ratio,
    evaluate_confidence
)


st.set_page_config(
    page_title="전세사기 예방 도우미",
    layout="wide"
)

st.markdown("""<style>[data-testid=stMetric]{border:1px solid #dce5ef;border-radius:12px;padding:14px;background:#fff} .block-container{padding-top:2rem;max-width:1250px} [data-testid=stSidebar]{border-right:1px solid #dce5ef}</style>""", unsafe_allow_html=True)
st.title("전세사기 예방 도우미")
st.caption("국토교통부 실거래가 데이터 기반")


# 데이터 불러오기
@st.cache_data
def get_data():
    return load_data()


df = get_data()

# 추정 근거 표시 함수
def show_confidence(confidence, label):

    st.subheader(label + " 추정 근거")

    if confidence is None:

        st.warning("추정 근거를 평가하기에 데이터가 부족합니다.")
        return

    col1, col2 = st.columns(2)

    col1.metric(
        "추정 근거 점수",
        f"{confidence['score']} / 100"
    )

    col2.metric(
        "추정 근거 등급",
        confidence["grade"]
    )

    st.progress(confidence["score"] / 100)

    if confidence["grade"] == "높음":

        st.success("비교 거래의 추정 근거가 상대적으로 충분합니다.")

    elif confidence["grade"] == "보통":

        st.warning("추정 결과에 일정 수준의 불확실성이 있습니다.")

    else:

        st.warning("추정 근거가 제한적이므로 결과 해석에 주의하세요.")

    with st.expander("세부 평가 기준 확인"):

        st.write(
            "비교 거래 건수:",
            confidence["count"], "건"
        )

        st.write(
            "검색 방식:",
            confidence["method"]
        )

        st.write(
            f"최근 6개월 거래 비중: "
            f"{confidence['recent_ratio']:.1f}%"
        )

        st.write(
            f"가격 변동계수: "
            f"{confidence['cv']:.1f}%"
        )

        score_df = pd.DataFrame({
            "평가 항목": [
                "거래 건수",
                "위치 유사성",
                "거래 최신성",
                "가격 일관성"
            ],
            "획득 점수": [
                confidence["count_score"],
                confidence["location_score"],
                confidence["recent_score"],
                confidence["variation_score"]
            ],
            "최대 점수": [30, 30, 20, 20]
        })

        st.dataframe(
            score_df,
            hide_index=True
        )

    st.caption(
        "추정 근거 점수는 프로젝트 자체 평가 기준이며, "
        "실제 가격 추정의 정확도나 계약의 안전 확률을 "
        "의미하지 않습니다."
    )


# 전세사기 예방 체크리스트 표시
def show_checklist():

    st.divider()
    st.header("전세사기 예방 체크리스트")

    st.warning(
        "전세가율이 낮더라도 안전한 계약이라는 의미는 아닙니다. "
        "아래 사항을 반드시 직접 확인하세요."
    )

    st.subheader("STEP 01. 계약 전 확인 사항")

    st.markdown("""
- ☐ **등기부등본 확인**  
  소유권, 근저당권, 압류, 가압류 등 권리관계 확인

- ☐ **선순위 채권 및 보증금 확인**  
  선순위 근저당권과 다른 임차인의 선순위 보증금 확인

- ☐ **임대인의 세금 체납 여부 확인**  
  국세 및 지방세 체납 여부 확인

- ☐ **건축물대장 확인**  
  위반건축물 여부 및 실제 주택 용도 확인

- ☐ **전세보증금 반환보증 가입 가능 여부 확인**  
  HUG, HF, SGI 등의 가입 조건 확인
    """)

    st.subheader("STEP 02. 계약 체결 시 확인 사항")

    st.markdown("""
- ☐ **임대인 신분 및 소유자 일치 여부 확인**  
  신분증과 등기부등본상의 소유자 비교

- ☐ **공인중개사 정상 등록 여부 확인**  
  중개사무소 등록 및 공제증서 확인

- ☐ **계약서 특약사항 작성**  
  잔금일 다음 날까지 새로운 담보권 설정 금지 등

- ☐ **보증금 지급 계좌 확인**  
  원칙적으로 등기부상 소유자 명의 계좌로 지급
    """)

    st.subheader("STEP 03. 계약 체결 후 확인 사항")

    st.markdown("""
- ☐ **주택임대차계약 신고 및 확정일자 확보**  
  신고 대상이면 법정 기한 내 신고

- ☐ **잔금 지급 전후 등기부등본 재확인**  
  계약 이후 새로운 권리관계가 발생했는지 확인

- ☐ **주택 인도 및 전입신고**  
  대항력 및 우선변제권 확보에 필요한 요건 확인

- ☐ **전세보증금 반환보증 가입**  
  가입 가능 여부 확인에 그치지 않고 실제 가입 완료
    """)

    st.subheader("관련 기관 및 확인 사이트")

    st.markdown("""
- [인터넷등기소](https://www.iros.go.kr) - 등기부등본 열람
- [정부24](https://www.gov.kr) - 건축물대장 및 전입신고
- [주택도시보증공사(HUG)](https://www.khug.or.kr) - 전세보증금 반환보증
- [한국주택금융공사(HF)](https://www.hf.go.kr) - 전세지킴보증
- [SGI서울보증](https://www.sgic.co.kr) - 전세금보장신용보험
- [국세청 홈택스](https://www.hometax.go.kr) - 국세 관련 정보
- [위택스](https://www.wetax.go.kr) - 지방세 관련 정보
    """)

    st.caption(
        "본 체크리스트는 전세사기 예방을 위한 참고 자료이며, "
        "모든 항목을 확인하더라도 계약의 안전성을 "
        "완전히 보장하지는 않습니다."
    )




TRADE_LABELS = {"dong":"법정동", "jibun":"지번", "building":"건물명", "area_m2":"전용면적 (㎡)", "price_manwon":"매매가격 (만원)", "unit_price":"㎡당 매매가격 (만원)", "deal_date":"거래일", "deposit_manwon":"보증금 (만원)", "unit_deposit":"㎡당 보증금 (만원)"}

def show_gauge(ratio):
    # 120% 이상은 끝에 표시하되 실제 수치는 그대로 표시
    pos = min(max(float(ratio), 0), 120) / 120 * 100
    st.markdown(f"""<div style='padding:18px 4px 8px'><div style='position:relative;height:18px;border-radius:6px;background:linear-gradient(to right,#419b73 0% 58.333%,#d9b54b 58.333% 75%,#e18a42 75% 83.333%,#c85b58 83.333% 100%)'><span style='position:absolute;left:{pos}%;top:-7px;height:32px;width:4px;background:#172e4e;transform:translateX(-50%)'></span></div><div style='position:relative;height:24px;font-size:12px'><span style='position:absolute;left:0'>0%</span><span style='position:absolute;left:58.33%;transform:translateX(-50%)'>70%</span><span style='position:absolute;left:75%;transform:translateX(-50%)'>90%</span><span style='position:absolute;left:83.33%;transform:translateX(-50%)'>100%</span><span style='position:absolute;right:0'>120%+</span></div></div>""", unsafe_allow_html=True)
    st.caption("전세가율 기준: 70% 미만 상대적 낮음 / 70~90% 미만 주의 / 90~100% 미만 위험 / 100% 이상 고위험. 안전 확률이 아닙니다.")

with st.sidebar:
    st.header("주택 정보 입력")
    st.caption("조회 지역: 서울특별시 서대문구")
    with st.form("property_form"):
        dong = st.selectbox("법정동", sorted(df["dong"].dropna().unique()))
        jibun = st.text_input("지번", placeholder="예: 537-25")
        house_type = st.selectbox("주택 유형", sorted(df["house_type"].dropna().unique()))
        area = st.number_input("전용면적 (㎡)", min_value=1.0, value=25.0)
        deposit = st.number_input("전세보증금 (만원)", min_value=1, value=16000)
        submitted = st.form_submit_button("전세 위험도 분석", type="primary", use_container_width=True)
    st.caption(f"전체 거래 데이터: {len(df):,}건")
    st.caption("분석 결과는 마지막으로 제출한 주택 정보를 기준으로 유지됩니다.")

if submitted:
    st.session_state["property_input"] = (dong, jibun, house_type, area, deposit)

risk_tab, market_tab, checklist_tab, about_tab = st.tabs(["전세 위험도 분석", "지역별 시세", "예방 체크리스트", "서비스 안내"])

with risk_tab:
    if "property_input" not in st.session_state:
        st.info("왼쪽에서 주택 정보를 입력하고 전세 위험도 분석 버튼을 눌러 주세요.")
    else:
        dong, jibun, house_type, area, deposit = st.session_state["property_input"]
        st.caption(f"마지막 분석: {dong} {jibun} · {house_type} · {area:g}㎡ · 보증금 {deposit:,}만원")
        # 1. 매매 거래 분석
        result, method = find_similar(
            df, dong, jibun.strip(), house_type, area
        )

        estimated_price = estimate_price(result, area)

        ratio = calculate_ratio(
            deposit, estimated_price
        )

        risk = classify_risk(ratio)


        # 2. 전세 거래 분석
        rent_result, rent_method = find_similar_rent(
            df, dong, jibun.strip(), house_type, area
        )

        estimated_rent = estimate_rent(
            rent_result, area
        )

        rent_ratio = calculate_rent_ratio(
            deposit, estimated_rent
        )
        # 매매가격 추정 근거 평가
        sale_confidence = evaluate_confidence(
            result,
            method,
            "unit_price"
        )

        # 전세 시세 추정 근거 평가
        rent_confidence = evaluate_confidence(
            rent_result,
            rent_method,
            "unit_deposit"
        )


        # 3. 깡통전세 위험 징후 분석
        st.divider()
        st.header("1. 전세 위험도 분석")

        st.write("검색 방식:", method)
        st.write("비교 매매 거래:", len(result), "건")

        if ratio is None:

            st.warning(
                "비교 가능한 매매 거래가 부족하거나 "
                "유효한 매매가격을 추정할 수 없습니다."
            )

        else:

            col1, col2, col3, col4 = st.columns(4)

            col1.metric(
                "추정 매매가격",
                f"{estimated_price:,.0f}만원"
            )

            col2.metric(
                "전세보증금",
                f"{deposit:,}만원"
            )

            col3.metric(
                "예상 전세가율",
                f"{ratio:.1f}%"
            )

            col4.metric(
                "위험 등급",
                risk
            )

            if ratio < 70:

                st.success(
                    "전세가율 기준으로 상대적으로 "
                    "낮은 위험 구간입니다."
                )

            elif ratio < 90:

                st.warning(
                    "주택 가격 하락 및 권리관계에 대한 "
                    "추가적인 검토가 필요합니다."
                )

            elif ratio < 100:

                st.error(
                    "전세보증금이 추정 매매가격에 근접합니다. "
                    "보증금 회수 위험에 주의하세요."
                )

            else:

                st.error(
                    "전세보증금이 추정 매매가격 이상입니다. "
                    "깡통전세 위험 징후가 있습니다."
                )

        if ratio is not None:
            show_gauge(ratio)
            if method == "동일 지번 거래":
                st.caption("과거 동일 지번 검증 MAPE: 6.56% (개별 주택의 오차 범위 아님)")
            else:
                st.warning("같은 법정동 유사 거래의 과거 검증 MAPE는 48.33%였습니다. 가격 추정에 특히 주의하세요. 개별 주택의 오차 범위는 아닙니다.")
        show_confidence(sale_confidence, "매매가격")
        # 4. 주변 전세 시세 분석
        st.divider()
        st.header("2. 주변 전세 시세 분석")

        st.write("검색 방식:", rent_method)

        st.write(
            "비교 전세 거래:", len(rent_result), "건"
        )

        if rent_ratio is None:

            st.warning(
                "비교 가능한 전세 거래가 부족하거나 "
                "전세 시세를 추정할 수 없습니다."
            )

        else:

            col1, col2, col3 = st.columns(3)

            col1.metric(
                "추정 전세 시세",
                f"{estimated_rent:,.0f}만원"
            )

            col2.metric(
                "계약 예정 보증금",
                f"{deposit:,}만원"
            )

            col3.metric(
                "주변 전세 시세 대비",
                f"{rent_ratio:.1f}%"
            )

            difference = rent_ratio - 100

            if difference > 0:

                st.info(
                    f"계약 예정 보증금이 주변 추정 전세 "
                    f"시세보다 {difference:.1f}% 높습니다."
                )

            elif difference < 0:

                st.info(
                    f"계약 예정 보증금이 주변 추정 전세 "
                    f"시세보다 {abs(difference):.1f}% 낮습니다."
                )

            else:

                st.info(
                    "계약 예정 보증금이 주변 추정 전세 "
                    "시세와 일치합니다."
                )

            st.caption(
                "주변 전세 시세보다 낮은 보증금이라고 해서 "
                "안전한 계약이라는 의미는 아닙니다."
            )

        show_confidence(rent_confidence, "전세 시세")
        # 5. 가격 비교 그래프
        st.divider()
        st.header("3. 가격 비교")

        chart_data = {
            "계약 예정 보증금": deposit
        }

        if estimated_price is not None:
            chart_data["추정 매매가격"] = estimated_price

        if estimated_rent is not None:
            chart_data["추정 전세 시세"] = estimated_rent

        chart_df = pd.DataFrame(
            {
                "구분": list(chart_data.keys()),
                "금액 (만원)": list(chart_data.values())
            }
        )

        base = alt.Chart(chart_df).encode(
            x=alt.X(
                "구분:N",
                sort=[
                    "계약 예정 보증금",
                    "추정 매매가격",
                    "추정 전세 시세"
                ],
                title=None,
                axis=alt.Axis(labelAngle=0)
            ),
            y=alt.Y(
                "금액 (만원):Q",
                title="금액 (만원)",
                scale=alt.Scale(zero=True)
            )
        )

        bars = base.mark_bar(
            size=55,
            cornerRadiusTopLeft=5,
            cornerRadiusTopRight=5
        ).encode(
            color=alt.Color(
                "구분:N",
                scale=alt.Scale(
                    domain=[
                        "계약 예정 보증금",
                        "추정 매매가격",
                        "추정 전세 시세"
                    ],
                    range=[
                        "#E6A23C",
                        "#285B9D",
                        "#36A89B"
                    ]
                ),
                legend=None
            ),
            tooltip=["구분", "금액 (만원)"]
        )

        labels = base.mark_text(
            dy=-12,
            fontSize=14,
            fontWeight="bold"
        ).encode(
            text=alt.Text(
                "금액 (만원):Q",
                format=",.0f"
            )
        )

        chart = (bars + labels).properties(
            width=500,
            height=300
        ).configure_view(
            stroke=None
        )

        st.altair_chart(
            chart,
            use_container_width=False
        )


        # 6. 분석 근거
        st.divider()
        st.header("4. 분석 근거 및 실거래 목록")

        with st.expander("실거래 목록 및 계산식 보기"):
            sale_tab, rent_tab = st.tabs(
                ["유사 매매 거래", "유사 전세 거래"]
            )

            with sale_tab:

                st.write("검색 방식:", method)
                st.write("비교 거래 건수:", len(result))

                if estimated_price is not None:

                    median_price = result["unit_price"].median()

                    st.write(
                        f"㎡당 매매가격 중앙값: "
                        f"{median_price:,.1f}만원"
                    )

                    st.write(
                        f"추정 매매가격 = "
                        f"{median_price:,.1f} × {area}㎡"
                    )

                if not result.empty:

                    st.dataframe(
                        result[
                            [
                                "dong",
                                "jibun",
                                "building",
                                "area_m2",
                                "price_manwon",
                                "unit_price",
                                "deal_date"
                            ]
                        ].rename(columns=TRADE_LABELS),
                        hide_index=True
                    )

                else:

                    st.info("검색된 매매 거래가 없습니다.")


            with rent_tab:

                st.write("검색 방식:", rent_method)
                st.write("비교 거래 건수:", len(rent_result))

                if estimated_rent is not None:

                    median_deposit = (
                        rent_result["unit_deposit"].median()
                    )

                    st.write(
                        f"㎡당 전세보증금 중앙값: "
                        f"{median_deposit:,.1f}만원"
                    )

                    st.write(
                        f"추정 전세 시세 = "
                        f"{median_deposit:,.1f} × {area}㎡"
                    )

                if not rent_result.empty:

                    st.dataframe(
                        rent_result[
                            [
                                "dong",
                                "jibun",
                                "building",
                                "area_m2",
                                "deposit_manwon",
                                "unit_deposit",
                                "deal_date"
                            ]
                        ].rename(columns=TRADE_LABELS),
                        hide_index=True
                    )

                else:

                    st.info("검색된 전세 거래가 없습니다.")


        st.warning("실거래 기반 참고 추정입니다. 선순위 채권, 임대인의 상환능력 및 경매 낙찰가격은 반영되지 않습니다. 계약 안전성을 보장하지 않습니다.")

with market_tab:
    show_market(df)

with checklist_tab:
    show_checklist()

with about_tab:
    st.header("서비스 및 분석 방법 안내")
    st.write("국토교통부 실거래가 데이터 기반 · 서울특별시 서대문구")
    st.write(f"전체 데이터: {len(df):,}건")
    st.markdown("**가격 추정 방법**: 동일 법정동, 동일 주택 유형, 전용면적 ±5㎡의 거래를 검색하고 동일 지번 거래가 3건 이상이면 우선 사용합니다. ㎡당 가격 중앙값에 입력 면적을 곱합니다.")
    st.markdown("**예상 전세가율** = 계약 예정 보증금 ÷ 추정 매매가격 × 100")
    st.subheader("매매가격 알고리즘 검증")
    st.caption("2025.11.30 ~ 2026.11.30 · 과거 거래일 기준 검증 · 1,330건")
    st.dataframe(pd.DataFrame({"지표":["추정 성공률 (%)","MAE (만원)","MAPE (%)","평균 부호 있는 오차율 (%)"],"기존 알고리즘":[89.85,13009.35,38.23,15.54],"개선 시도":[89.85,12666.61,40.77,20.97]}),hide_index=True)
    st.write("상대 오차 및 과대 추정 경향을 고려해 기존 알고리즘을 유지했습니다. 동일 지번 MAPE 6.56%, 같은 법정동 MAPE 48.33%였습니다.")
    st.warning("전체 MAPE 38.23%로 오차가 큽니다. 검증은 독립적인 최종 시험이 아니며, 거래일 기준으로 공개 시점의 차이를 반영하지 못합니다. 전세사기 여부를 직접 검증한 결과가 아닙니다.")
    st.caption("추정 근거 점수와 위험 구간은 프로젝트 자체 기준이며 안전 확률이 아닙니다. 추정 근거 점수의 타당성 및 전세 시세 정확도는 별도로 검증하지 않았습니다.")
