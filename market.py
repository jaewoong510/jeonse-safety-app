import streamlit as st
import pandas as pd


def prepare_market_data(df):
    data = df.copy()
    data['deal_date'] = pd.to_datetime(data['deal_date'], errors='coerce')
    data = data[(data['is_canceled']==0)&(data['area_m2']>0)&data['deal_date'].notna()]
    sale = data[(data['type']=='매매')&(data['price_manwon']>0)].copy()
    rent = data[(data['type']=='전월세')&(data['monthly_rent']==0)&(data['deposit_manwon']>0)].copy()
    sale['unit_price'] = sale['price_manwon']/sale['area_m2']
    rent['unit_deposit'] = rent['deposit_manwon']/rent['area_m2']
    return sale, rent


def summarize(sale, rent, key):
    a = sale.groupby(key).agg(sale_price=('unit_price','median'),sale_count=('unit_price','count'))
    b = rent.groupby(key).agg(rent_price=('unit_deposit','median'),rent_count=('unit_deposit','count'))
    return a.join(b,how='outer').sort_index()


def clean_summary(summary):
    for prefix in ['sale','rent']:
        count = prefix+'_count'
        summary[count] = summary[count].fillna(0).astype(int)
        summary.loc[summary[count]<3,prefix+'_price'] = float('nan')
    return summary


def calculate_dong_market(sale,rent):
    summary = clean_summary(summarize(sale,rent,'dong'))
    summary['rent_ratio'] = summary['rent_price']/summary['sale_price']*100
    return summary


def calculate_monthly_market(sale,rent):
    sale = sale.assign(month=sale['deal_date'].dt.to_period('M'))
    rent = rent.assign(month=rent['deal_date'].dt.to_period('M'))
    monthly = summarize(sale,rent,'month')
    if not monthly.empty:
        monthly = monthly.reindex(pd.period_range(monthly.index.min(),monthly.index.max(),freq='M'))
    monthly = clean_summary(monthly)
    monthly.index = monthly.index.astype(str)
    monthly.index.name = '거래월'
    return monthly


def show_market(df):
    st.header('지역별 부동산 시세 분석')
    st.caption('서울특별시 서대문구 · 국토교통부 실거래 데이터')
    sale,rent = prepare_market_data(df)
    if sale.empty and rent.empty:
        st.warning('분석 가능한 거래가 없습니다.')
        return
    dates = pd.concat([sale['deal_date'],rent['deal_date']])
    latest = dates.max()
    st.caption(f'데이터 거래일 범위: {dates.min():%Y-%m-%d} ~ {latest:%Y-%m-%d}')
    with st.container(border=True):
        c1,c2 = st.columns(2)
        kind = c1.selectbox('분석할 주택 유형',sorted(df['house_type'].dropna().unique()),key='market_house_type')
        period = c2.selectbox('분석 기간',['최근 6개월','최근 12개월','전체 기간'],index=1,key='market_period')
        start = dates.min() if period=='전체 기간' else latest-pd.DateOffset(months=6 if period=='최근 6개월' else 12)
        st.caption(f'분석 기간: {start:%Y-%m-%d} ~ {latest:%Y-%m-%d}')
    sale = sale[(sale['house_type']==kind)&(sale['deal_date']>=start)]
    rent = rent[(rent['house_type']==kind)&(rent['deal_date']>=start)]
    c1,c2=st.columns(2)
    c1.metric('분석 대상 매매 거래',f'{len(sale):,}건')
    c2.metric('분석 대상 전세 거래',f'{len(rent):,}건')
    if sale.empty and rent.empty:
        st.warning('선택한 조건에 해당하는 거래가 없습니다.')
        return
    summary=calculate_dong_market(sale,rent)
    prices={'sale_price':'매매 시세','rent_price':'전세 시세'}
    counts={'sale_count':'매매 거래량','rent_count':'전세 거래량'}
    colors=['#285b9d','#83a9d2']
    with st.container(border=True):
        st.subheader('1. 법정동별 매매·전세 시세')
        st.caption('단위: 만원/㎡ · 단위면적당 가격 중앙값')
        chart=summary[list(prices)].rename(columns=prices)
        if chart.notna().any().any(): st.bar_chart(chart,color=colors,stack=False)
        else: st.info('시세를 추정하기에 거래가 부족합니다.')
    with st.container(border=True):
        st.subheader('2. 법정동별 참고 전세가율')
        chart=summary[['rent_ratio']].dropna().rename(columns={'rent_ratio':'참고 전세가율 (%)'})
        if not chart.empty: st.bar_chart(chart,color='#285b9d')
        else: st.info('전세가율을 계산하기에 거래가 부족합니다.')
        st.caption('전세보증금 중앙값과 매매가격 중앙값의 비율입니다. 개별 주택의 전세가율이나 전세사기 발생 확률이 아닙니다.')
        with st.expander('법정동별 상세 시세 보기'):
            table=summary.rename(columns={'sale_price':'매매 시세 (만원/㎡)','sale_count':'매매 거래 건수','rent_price':'전세 시세 (만원/㎡)','rent_count':'전세 거래 건수','rent_ratio':'참고 전세가율 (%)'}).round(1)
            table.index.name='법정동'
            st.dataframe(table)
        st.caption('거래가 3건 미만인 경우 해당 시세를 표시하지 않습니다.')
    st.subheader('월별 시장 동향')
    dongs=sorted(set(sale['dong'].dropna())|set(rent['dong'].dropna()))
    dong=st.selectbox('월별 시세를 확인할 지역',['서대문구 전체']+dongs,key='market_dong')
    if dong!='서대문구 전체':
        sale=sale[sale['dong']==dong]; rent=rent[rent['dong']==dong]
    monthly=calculate_monthly_market(sale,rent)
    if monthly.empty:
        st.warning('선택한 지역의 거래 데이터가 없습니다.')
        return
    with st.container(border=True):
        st.subheader('3. 월별 매매·전세 시세 추이')
        st.caption('단위: 만원/㎡')
        chart=monthly[list(prices)].rename(columns=prices)
        if chart.notna().any().any(): st.line_chart(chart,color=colors)
        else: st.info('월별 시세를 추정하기에 거래가 부족합니다.')
    with st.container(border=True):
        st.subheader('4. 월별 거래량 변화')
        st.bar_chart(monthly[list(counts)].rename(columns=counts),color=colors,stack=False)
    st.info('월별 시세는 해당 월 거래 주택의 단위면적당 가격 중앙값입니다. 건축연도, 층수, 세부 위치 차이가 반영되지 않아 실제 가격 변화와 다를 수 있습니다.')
    st.caption('첫 달과 최신 월은 일부 기간만 포함할 수 있으며 신고 지연으로 최근 거래량이 적게 나타날 수 있습니다. 신규 및 갱신 전세 계약을 모두 포함합니다.')
